"""Compare the extracted filter and modeled DR-020. Invoke via run_issue763.sh."""
import csv
import gzip
import itertools
import math
import sys
from copy import copy, deepcopy
from pathlib import Path

from cmomi_nominal import c_nominal
from loop import Data, Loop, Table
import grid
import study
import study_ext as source

BENCH = Path(__file__).resolve().parents[1]
SCALES = study.corners(study.SPREAD)  # nominal, then the independent C1/C2/wiring vertices


def geometry_models(data):
    """Retune the devices at fixed extracted wiring and pump admittance."""
    candidate = copy(data)
    candidate.lf = deepcopy(data.lf)
    length_ratio = 770 / 810
    cap_ratio = c_nominal(40, 48) / c_nominal(40, 40)
    for resistor, caps in candidate.lf.values():
        # First-order rppd at fixed width: R and body capacitance scale with length.
        # Keep the measured frequency dependence of the four two-port parameters.
        resistor.columns = [[complex(y.real / length_ratio, y.imag * length_ratio)
                             for y in column] for column in resistor.columns]
        caps.columns[0] = [y * cap_ratio for y in caps.columns[0]]
    return {"extracted": data, "DR-020-model": candidate}


def check_unloaded(models):
    """Independent geometry check with the eight unloaded RECORD-012 AC results."""
    zero_y = Table([1e3, 1e8], [[0j, 0j]])
    bundles = {"fast": ("ff", "bcs", -40), "typ": ("tt", "typ", 27), "slow": ("ss", "wcs", 125)}
    observed = {}
    for geometry, data in models.items():
        bare = copy(data)
        bare.par = dict.fromkeys(data.par, 0.0)
        for dr, issue in (("dr007", 83), ("dr008", 79)):
            with (BENCH / f"corners/results_resized_issue{issue}_finetrim.csv").open() as fh:
                for r in csv.DictReader(fh):
                    bundle = r["pvt_bundle"]
                    mos, res, temp = bundles[bundle]
                    interval = r["kvco_interval"]
                    code = float(r["trim_code"][:-1])
                    lp = Loop(bare, mos, res, temp, interval, code, float(r["icp_a"]),
                              float(r["kvco_hz_per_v"]), int(r["n_div"]))
                    lp.ycp = zero_y
                    observed[geometry, f"{dr}_{bundle}"] = lp.margins()
    with (BENCH / "corners/issue334-confirm.csv").open() as fh:
        errors = []
        for r in csv.DictReader(fh):
            if r["vctrl_v"] == "unloaded":
                geometry = {"810": "extracted", "770": "DR-020-model"}[r["r1_l_um"]]
                fc, pm = observed.pop((geometry, r["tuple"]))
                errors.append((abs(pm - float(r["pm_deg"])), abs(fc / float(r["fc_hz"]) - 1)))
    pm_err, fc_err = map(max, zip(*errors))
    print(f"Unloaded RECORD-012 controls: max |ΔPM| {pm_err:.4f}°, max |Δfc/fc| {fc_err:.4%}",
          flush=True)
    if observed or len(errors) != 8 or pm_err > 0.01 or fc_err > 0.0001:
        raise ValueError("unloaded geometry control failed")


def reachability(data, band, interval, ref):
    rows = []
    for mos, res, temp in source.PVT:
        status, kvco, n, lo, hi = source.classify(data, mos, res, temp, band, interval, ref)
        if status not in ("ok", "unreachable"):
            raise ValueError(f"{band}/{interval}/{ref} {mos}/{res}/{temp}: {status}")
        if n is not None and not lo <= n * ref * 1e6 <= hi:
            raise ValueError(f"N={n} outside extracted VCO interval")
        rows.append(dict(band=band, interval=interval, fref_mhz=ref, mos=mos, res=res,
                         temp_c=temp, status=status, f_lo_hz=lo, f_hi_hz=hi, n=n,
                         kvco_hz_v=kvco))
    return rows


def extrema(data, cell, code, scales):
    """Keep both limiting witnesses (which may be different pump states or capacitors)."""
    mos, res, temp = (cell[k] for k in ("mos", "res", "temp_c"))
    interval = cell["interval"]
    pm_min, fc_max = math.inf, -math.inf
    for state in ("up", "dn"):
        current = data.icp[mos, temp, code, grid.midpoint(interval), state]
        lp = Loop(data, mos, res, temp, interval, code, current, cell["kvco_hz_v"], cell["n"])
        for factors in scales:
            fc, pm = lp.margins(factors)
            if not (math.isfinite(fc) and math.isfinite(pm)):
                raise ValueError(f"nonfinite margin at {cell}, {code}, {state}, {factors}")
            if pm < pm_min:
                pm_min, pm_state, pm_factors = pm, state, factors
            if fc > fc_max:
                fc_max, fc_state, fc_factors = fc, state, factors
    return dict(pm_deg=pm_min, pm_state=pm_state, pm_caps="/".join(f"{k:.6g}" for k in pm_factors),
                fc_hz=fc_max, fc_state=fc_state, fc_caps="/".join(f"{k:.6g}" for k in fc_factors))


def limits(point_rows):
    pm = min(point_rows, key=lambda r: r["pm_deg"])
    fc = max(point_rows, key=lambda r: r["fc_hz"])

    def witness(r, metric):
        return "/".join(str(r[k]) for k in ("mos", "res", "temp_c", "n", metric + "_state",
                                             metric + "_caps"))
    return dict(code_ua=pm["code_ua"], pm_deg=pm["pm_deg"], pm_at=witness(pm, "pm"),
                fc_hz=fc["fc_hz"], fc_at=witness(fc, "fc"))


def passes(row, ceiling):
    return row["pm_deg"] >= 45 and row["fc_hz"] < ceiling


def choose(settings, ceiling):
    # Prefer a passing code, then maximize the smaller of the two fractional margins.
    # TRIMS_UA order breaks an exact tie in favor of the lower bias.
    return max(settings, key=lambda r: (passes(r, ceiling),
                                        min(r["pm_deg"] / 45 - 1, 1 - r["fc_hz"] / ceiling)))


def baseline_key(row):
    return (row["band"], row["interval"], float(row["fref_mhz"]), float(row["code_ua"]),
            row["mos"], row["res"], int(row["temp_c"]))


def check_baseline(reference, cell, code, nominal, spread):
    """Compare every reachable corner and trim to the source's rounded per-PVT data."""
    r = reference.pop(baseline_key(dict(cell, code_ua=code)))
    for result, pm, fc in ((nominal, "pm_nom_deg", "fc_nom_khz"),
                           (spread, "pm_min_deg", "fc_max_khz")):
        if (int(r["n"]) != cell["n"] or round(result["pm_deg"], 3) != float(r[pm])
                or round(result["fc_hz"] / 1e3, 1) != float(r[fc])):
            raise ValueError(f"baseline disagrees with published row {r}")


def evaluate_codes(geometry, model, cells, reference):
    """Reduce both pump polarities and every reachable corner before selecting a trim."""
    settings = {"zero": [], "proxy": []}
    pvt = []
    for code in grid.TRIMS_UA:
        points = {"zero": [], "proxy": []}
        for cell in cells:
            base = {k: cell[k] for k in ("band", "interval", "fref_mhz", "mos", "res", "temp_c", "n")}
            nominal = extrema(model, cell, code, SCALES[:1])
            proxy = extrema(model, cell, code, SCALES)
            if geometry == "extracted":
                check_baseline(reference, cell, code, nominal, proxy)
            for case, result in (("zero", nominal), ("proxy", proxy)):
                row = dict(geometry=geometry, **base, code_ua=code, spread=case, **result)
                points[case].append(row)
                pvt.append(row)
        for case, rows in points.items():
            settings[case].append(limits(rows))
    return settings, pvt


def check_interior(model, cells, best):
    """Check the chosen passing code at all 5³ factor combinations at each reachable corner."""
    axis = [1 + k * study.SPREAD for k in (-1, -0.5, 0, 0.5, 1)]
    scales = list(itertools.product(axis, repeat=3))
    for cell in cells:
        result = extrema(model, cell, best["code_ua"], scales)
        if result["pm_deg"] < best["pm_deg"] or result["fc_hz"] > best["fc_hz"]:
            raise ValueError(f"interior exceeds the reported limits at {cell}: {result}")


def evaluate_tuple(models, cells, reference):
    first = cells[0]
    reach = [r for r in cells if r["status"] == "ok"]
    ceiling = first["fref_mhz"] * 1e5
    pvt, tuples = [], []
    for geometry, model in models.items():
        settings = {"zero": [], "proxy": []}
        if reach:
            settings, rows = evaluate_codes(geometry, model, reach, reference)
            pvt.extend(rows)
        for case, codes in settings.items():
            row = dict(geometry=geometry, band=first["band"], interval=first["interval"],
                       fref_mhz=first["fref_mhz"], spread=case, reachable=len(reach),
                       untested=0, ceiling_hz=ceiling)
            if codes:
                best = choose(codes, ceiling)
                verdict = "pass" if passes(best, ceiling) else "fail"
                if case == "proxy" and verdict == "pass":
                    check_interior(model, reach, best)
            else:
                best = dict.fromkeys(("code_ua", "pm_deg", "pm_at", "fc_hz", "fc_at"))
                verdict = "unreachable"
            tuples.append(dict(row, verdict=verdict, **best))
    return tuples, pvt


def run(work, out):
    data = Data(work / "out2")
    curves, repeated = source.vco_curves("asis", work)
    if len(curves) != 450 or repeated != (48, 0.0):
        raise ValueError("extracted VCO curve coverage or repeat controls changed")
    data.fvco = {k: f * 1e6 for k, (f, status, _) in curves.items() if status == "ok"}
    err = data.check_composition()
    if err > 1e-3:
        raise ValueError(f"baseline disagrees with full filter AC by {err:.3%}")
    with gzip.open(grid.EXP / "corners/20261229-085824-c34f860/pvt.csv.gz", "rt") as fh:
        reference = {baseline_key(r): r for r in csv.DictReader(fh)}
    print(f"Baseline full AC composition error {err:.5%}", flush=True)
    models = geometry_models(data)
    check_unloaded(models)
    coverage, pvt, tuples = [], [], []
    for band, interval, ref in itertools.product(grid.BANDS, grid.INTERVALS, source.FREFS):
        cells = reachability(data, band, interval, ref)
        coverage.extend(cells)
        results, points = evaluate_tuple(models, cells, reference)
        tuples.extend(results)
        pvt.extend(points)

    if reference:
        raise ValueError(f"missing {len(reference)} published baseline PVT results")
    out.mkdir(parents=True, exist_ok=True)
    study.write_csv(out / "reachability.csv.gz", coverage, compress=True)
    study.write_csv(out / "corners.csv.gz", pvt, compress=True)
    study.write_csv(out / "tuples.csv", tuples)
    for geometry, case in itertools.product(models, ("zero", "proxy")):
        rows = [r for r in tuples if (r["geometry"], r["spread"]) == (geometry, case)]
        print(geometry, case, {s: sum(r["verdict"] == s for r in rows)
                               for s in ("pass", "fail", "unreachable")})


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
