"""Bind a divider comparison measurement to its batch job and generated inputs."""

import csv
import json
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / "tools"
sys.path.insert(0, str(TOOLS))
from stage_pinned_pdk import read_staged_manifest, sha256  # noqa: E402


class ComparisonInputs:
    def __init__(self, inputs, pdk_manifest, *, dut_path=None):
        self.includes = read_staged_manifest(pdk_manifest)
        if not self.includes or self.includes != read_staged_manifest(inputs / "staged_pdk.sha256.csv"):
            raise ValueError(f"{inputs}: staged PDK differs from the common manifest {pdk_manifest}")
        dut_hash = sha256(dut_path or inputs / "decks/divider_chain.spice")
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
            if unit.get("resumed"):
                continue
            # Failed units publish waveforms too, so check their files as well.
            check_downloads(unit, run)
            if unit["status"] == "pass":
                uid = unit["id"]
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


def check_downloads(unit, run):
    """Reject a downloaded log or waveform that is not the one the worker hashed."""
    uid = unit["id"]
    records = [("report", unit)]
    path = run / uid / "unit.json"
    if path.is_file():
        record = json.loads(path.read_text())
        records += [(path.name, record["result"]), (path.name, record)]
    for name, stream in (("stdout.bin", "stdout"), ("stderr.bin", "stderr"), ("waves.txt", None)):
        file = run / uid / name
        if not file.is_file():
            continue
        digest = sha256(file)
        for source, record in records:
            expected = (record.get(f"{stream}_sha256") if stream
                        else (record.get("output_sha256") or {}).get(name))
            if expected not in (None, digest):
                raise ValueError(f"{file}: bytes differ from the {stream or name} digest in the {source}")


def shard_jobs(path):
    """Map each unit to the job assigned to its shard."""
    receipt = json.loads(path.read_text())
    jobs = {}
    for shard in receipt["shards"]:
        for uid in receipt["deck_slices"][shard["index"]]:
            if uid in jobs:
                raise ValueError(f"{path}: duplicate shard assignment for {uid}")
            jobs[uid] = shard.get("job_id")
    return jobs


def batch_jobs(report, run, *, receipt_prefix=""):
    """Match each newly run unit to its single-job receipt or shard in the launch map.

    A retry's receipt and shard map cover only what it dispatched. Resumed
    units take their job from their original evidence (verify_retained()), so
    a fully cached retry needs no launch identity.
    """
    if report.get("backend") != "batch":
        raise ValueError(f"{run}: expected a batch report")
    units = [unit["id"] for unit in report["units"]]
    if len(set(units)) != len(units):
        raise ValueError(f"{run}: duplicate units in batch report")
    fresh = {unit["id"] for unit in report["units"] if not unit.get("resumed")}
    if not fresh:
        return {}
    remote = report["environment"].get("remote", {})
    if not remote:
        raise ValueError(f"{run}: expected a batch report with launch identity")
    if remote.get("split"):
        jobs = shard_jobs(run / f"{receipt_prefix}batch-shards.json")
        # A capacity retry's report also lists the earlier, collected shards.
        assignments = [(uid, shard.get("job_id")) for shard in remote["shards"]
                       for uid in shard["unit_ids"] if uid in fresh]
        dispatched = {uid: job for uid, job in jobs.items() if uid in fresh}
        if (not set(jobs) <= set(units) or len(assignments) != len(fresh)
                or set(dispatched) != fresh or dispatched != dict(assignments)
                or not all(dispatched.values())):
            raise ValueError(f"{run}: batch report and shard map disagree")
        return dispatched
    receipt = json.loads((run / f"{receipt_prefix}batch-receipt.json").read_text())
    job = remote.get("job_id")
    if not job or job != receipt.get("job_id"):
        raise ValueError(f"{run}: batch report and launch receipt must identify the same job")
    if receipt.get("deck_inputs") is not None:
        missing = fresh - receipt["deck_inputs"].keys()
        if missing:
            raise ValueError(f"{run}: report units absent from the launch receipt: {sorted(missing)}")
    return dict.fromkeys(fresh, job)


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
