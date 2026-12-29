"""Bind a divider comparison measurement to its batch job and generated inputs."""

import csv
import json
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / "tools"
sys.path.insert(0, str(TOOLS))
from stage_pinned_pdk import read_staged_manifest, sha256  # noqa: E402


class ComparisonInputs:
    def __init__(self, inputs, pdk_manifest):
        self.includes = read_staged_manifest(pdk_manifest)
        if not self.includes or self.includes != read_staged_manifest(inputs / "staged_pdk.sha256.csv"):
            raise ValueError(f"{inputs}: staged PDK differs from the common manifest {pdk_manifest}")
        dut_hash = sha256(inputs / "decks/divider_chain.spice")
        if dut_hash != (inputs / "staged_dut.sha256").read_text().split()[0]:
            raise ValueError(f"{inputs}: divider_chain.spice differs from staged_dut.sha256")
        self.includes["divider_chain.spice"] = dut_hash
        self.inputs = inputs
        self.decks = {}
        self.units = json.loads((inputs / "manifest.json").read_text())

    def verify_deck(self, phase, uid, deck_hash):
        if uid not in self.units or self.units[uid]["phase"] != phase:
            raise ValueError(f"{uid}: unit is absent from the generated {phase} manifest")
        if phase not in self.decks:
            with (self.inputs / f"{phase}.decks.sha256.csv").open(newline="") as stream:
                self.decks[phase] = {r["id"]: r["deck_sha256"] for r in csv.DictReader(stream)}
        expected = self.decks[phase].get(uid)
        # A later refinement request can omit decks rendered by an earlier one.
        if expected is None and (self.inputs / "decks" / f"{uid}.sp").is_file():
            expected = sha256(self.inputs / "decks" / f"{uid}.sp")
        if not deck_hash or expected != deck_hash:
            raise ValueError(f"{uid}: worker deck hash differs from the {phase} deck manifest")

    def verify(self, phase, uid, deck_hash, evidence):
        self.verify_deck(phase, uid, deck_hash)
        if not evidence.get("job_id") or evidence.get("include_sha256") != self.includes:
            raise ValueError(f"{uid}: missing or different worker hashes for the DUT, models or OSDI")

    def verify_job(self, report, run, phase):
        jobs = batch_jobs(report, run)
        evidence = {}
        for unit in report["units"]:
            # A resumed unit was not run by this job; see verify_retained().
            if unit["status"] == "pass" and not unit.get("resumed"):
                uid = unit["id"]
                check_streams(unit, run)
                proof = worker_evidence(unit, jobs[uid], run)
                self.verify(phase, uid, unit["deck_sha256"], proof)
                evidence[uid] = proof
        return evidence

    def verify_retained(self, phase, unit, previous):
        """A resumed unit keeps the evidence collected from the job that ran it.

        The resumed report names only the retrying job, so it cannot attribute
        the cached result. Require an earlier collection of the same result.
        """
        uid = unit["id"]
        if previous is None:
            raise ValueError(f"{uid}: resumed unit carries no original job identity; "
                             "collect the report of the job that ran it first")
        self.verify(phase, uid, unit["deck_sha256"], previous.get("worker_inputs", {}))
        if any(previous.get(field) != unit.get(field) for field in ("deck_sha256", "duration_s")):
            raise ValueError(f"{uid}: resumed unit differs from the originally collected result")


def check_streams(unit, run):
    """Reject a downloaded log that is not the one the worker hashed."""
    uid = unit["id"]
    records = [("report", unit)]
    path = run / uid / "unit.json"
    if path.is_file():
        records.append((path.name, json.loads(path.read_text())["result"]))
    for stream in ("stdout", "stderr"):
        log = run / uid / f"{stream}.bin"
        if not log.is_file():
            continue
        digest = sha256(log)
        for source, record in records:
            if record.get(f"{stream}_sha256") not in (None, digest):
                raise ValueError(f"{log}: bytes differ from the {stream} digest in the {source}")


def batch_jobs(report, run):
    """Match each measured unit to its single-job receipt or shard in the launch map."""
    remote = report["environment"].get("remote", {})
    if report.get("backend") != "batch" or not remote:
        raise ValueError(f"{run}: expected a batch report with launch identity")
    units = [unit["id"] for unit in report["units"]]
    if len(set(units)) != len(units):
        raise ValueError(f"{run}: duplicate units in batch report")
    if remote.get("split"):
        receipt = json.loads((run / "batch-shards.json").read_text())
        jobs = {}
        for shard in receipt["shards"]:
            for uid in receipt["deck_slices"][shard["index"]]:
                if uid in jobs:
                    raise ValueError(f"{run}: duplicate shard assignment for {uid}")
                jobs[uid] = shard.get("job_id")
        assignments = [(uid, shard.get("job_id")) for shard in remote["shards"] for uid in shard["unit_ids"]]
        if (len(assignments) != len(jobs) or jobs != dict(assignments)
                or set(jobs) != set(units) or not all(jobs.values())):
            raise ValueError(f"{run}: batch report and shard map disagree")
        return jobs
    receipt = json.loads((run / "batch-receipt.json").read_text())
    job = remote.get("job_id")
    if not job or job != receipt.get("job_id"):
        raise ValueError(f"{run}: batch report and launch receipt must identify the same job")
    return dict.fromkeys(units, job)


class WorkerHashesUnavailable(ValueError):
    """The archive lacks the worker's input digests for a measured unit."""


def worker_evidence(unit, job, run):
    uid = unit["id"]
    if unit.get("resumed"):
        raise ValueError(f"{uid}: resumed unit carries no original job identity")
    if unit.get("host_resolved") != []:
        raise ValueError(f"{uid}: the worker did not resolve all inputs from the staged decks")
    includes = unit.get("include_sha256")
    source = "report"
    if includes is None:
        path = run / uid / "unit.json"
        if not path.is_file():
            raise WorkerHashesUnavailable(f"{uid}: no worker include hashes in the report or {path}")
        record = json.loads(path.read_text())
        key, result = record["key"], record["result"]
        fields = ("id", "status", "deck_sha256", "duration_s", "engine_version", "host_resolved")
        if (any(result[field] != unit[field] for field in fields)
                or key["deck_sha256"] != unit["deck_sha256"]):
            raise ValueError(f"{path}: worker completion record disagrees with the batch report")
        includes = key["includes"]
        source = "unit.json"
    return {"job_id": job, "source": source, "include_sha256": includes}
