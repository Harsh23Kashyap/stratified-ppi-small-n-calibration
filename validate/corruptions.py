"""Planted corruptions. Each works on an in-memory copy and must be rejected by the validator's own checks."""
import copy
import csv
import io
import json

import numpy as np

import common as C
import compare_producer as CP
import inputs_check as I
import recompute as RC
import trial_checks as T


def failing(rows):
    return [name for name, ok, _ in rows if not ok]


def serialize_slice(header, rows):
    buf = io.StringIO(newline="")
    w = csv.writer(buf)
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


def copy_group(g):
    return {c: v.copy() for c, v in g.items()}


def arm_mismatch(b, prod_ps, system, arm_name, est, half, bidx, conv):
    """Recompute one arm from (possibly corrupted) trials and compare it with per_system.json."""
    t = CP.Tally()
    m = RC.view_one(RC.metrics(est, half, b.truth[system], bidx), *conv)
    CP.compare_arm(t, f"{system}.{arm_name}", prod_ps[system]["arms"][arm_name], m)
    return t.bad


def controls(b):
    """Unmodified copies must pass, so that a rejection below comes from the planted change alone."""
    out = []
    for s in b.systems:
        h, rows = C.parse_slice(b.slices[s])
        same = serialize_slice(h, rows) == b.slices[s]
        checks, _ = I.check_slice(s, serialize_slice(h, rows), b.by_system[s], b.expected_slice_sha(s))
        out.append((s, same and not failing(checks)))
    bad = [s for s, ok in out if not ok]
    return [("corruption control: every slice re-serialised unchanged passes the slice checks", not bad,
             f"{len(out)} slices, failing: {bad}")]


def run_all(b, mine, cohort, prod_ps, prod_cohort, conv):
    bidx = RC.boot_index()
    results = []

    def record(name, rejected_by, detail=""):
        results.append({"name": name, "rejected": bool(rejected_by), "rejected_by": rejected_by[:6], "detail": detail})

    want_strat = T.expected_strat_keys(b.systems)
    want_srs = T.expected_srs_keys(b.systems)

    key = (C.COHORT[0], "proportional", "10", "50")
    g = copy_group(b.strat[key])
    for col in g:
        g[col][[10, 11]] = g[col][[11, 10]]
    record("reorder: two trial rows swapped inside one draw set", failing(T.check_blocks("strat", {**b.strat, key: g}, b.strat_order, want_strat)),
           f"{key}, trials 10 and 11")

    record("reorder: one row moved out of its draw set's block",
           failing(T.check_blocks("strat", b.strat, b.strat_order + [key], want_strat)), f"{key} appears in two blocks")

    sa, sb = "Post-1", "RTR-2"
    ga, gb = copy_group(b.srs[(sa, "50")]), copy_group(b.srs[(sb, "50")])
    ga["ppipp_est"][0], gb["ppipp_est"][0] = gb["ppipp_est"][0], ga["ppipp_est"][0]
    bad = arm_mismatch(b, prod_ps, sa, "ppi++|K=-|n=50", ga["ppipp_est"], ga["ppipp_half"], bidx, conv)
    bad += arm_mismatch(b, prod_ps, sb, "ppi++|K=-|n=50", gb["ppipp_est"], gb["ppipp_half"], bidx, conv)
    record("reorder: PPI++ estimates of trial 0 swapped between two systems (swap two scores)",
           ["compare per_system.json"] if bad else [], "; ".join(bad[:3]))

    s1 = "Post-2"
    h, rows = C.parse_slice(b.slices[s1])
    rows2 = [rows[1], rows[0]] + rows[2:]
    bad, _ = I.check_slice(s1, serialize_slice(h, rows2), b.by_system[s1], b.expected_slice_sha(s1))
    record("reorder: first two rows of a slice swapped", failing(bad), s1)

    s2 = "Post-3"
    h, rows = C.parse_slice(b.slices[s2])
    rows2 = [list(r) for r in rows]
    j = next(i for i, r in enumerate(rows2) if r[3] in ("Y", "N"))
    rows2[j][4] = repr(min(1.0, float(rows2[j][4]) + 0.01) if float(rows2[j][4]) < 0.99 else float(rows2[j][4]) - 0.01)
    data = serialize_slice(h, rows2)
    bad, parsed = I.check_slice(s2, data, b.by_system[s2], b.expected_slice_sha(s2))
    bad += I.check_design(s2, parsed, b.config["systems"][s2])
    record("score change: one autorater score changed in a copy of a slice", failing(bad), f"{s2}, row {j}")

    key = (C.COHORT[2], "proportional", "10", "50")
    g = copy_group(b.strat[key])
    g["pub_est"][5] += 0.01
    bad = arm_mismatch(b, prod_ps, key[0], "strat_prop|K=10|n=50", g["pub_est"], g["pub_half"], bidx, conv)
    record("score change: one trial's published StratPPI estimate shifted by 0.01",
           ["compare per_system.json"] if bad else [], "; ".join(bad[:3]))

    rule = I.cohort_rule(b.counts)
    man = copy.deepcopy(b.manifest)
    del man["systems"]["Post-3"]
    cfg = copy.deepcopy(b.config)
    del cfg["systems"]["Post-3"]
    bad = failing(I.check_membership(rule, man, b.config)) + failing(I.check_membership(rule, b.manifest, cfg))
    d17 = float(np.mean([v for s, v in cohort["primary"]["per_system"].items() if s != "Post-3"]))
    if abs(d17 - prod_cohort["primary"]["mean"]) > 1e-12:
        bad.append("primary endpoint recomputed on the reduced cohort differs from cohort.json")
    record("membership: a cohort system dropped (Post-3)", bad, f"mean over 17 systems {d17!r}")

    cfg = copy.deepcopy(b.config)
    cfg["systems"][C.DEV_SYSTEM]["role"] = "cohort"
    bad = failing(I.check_membership(rule, b.manifest, cfg))
    d19 = float(np.mean(list(cohort["primary"]["per_system"].values()) + [cohort["primary"]["rtr10_gap"]]))
    if abs(d19 - prod_cohort["primary"]["mean"]) > 1e-12:
        bad.append("primary endpoint recomputed with RTR-10 differs from cohort.json")
    record("membership: RTR-10 added to the cohort", bad, f"mean over 19 systems {d19!r}")

    man = copy.deepcopy(b.manifest)
    man["systems"]["RTR-7"] = man["systems"].pop("RTR-9")
    counts = dict(b.counts)
    record("membership: a partially labeled system (RTR-7) put in place of RTR-9",
           failing(I.check_membership(rule, man, b.config)) + failing(I.check_manifest(man, counts, b.config, C.sha256_bytes(json.dumps(man).encode()))))

    bad, _ = I.check_slice("Post-6", b.slices["Post-7"], b.by_system["Post-6"], b.expected_slice_sha("Post-6"))
    record("membership: one system's slice replaced by another system's slice", failing(bad), "Post-7 rows under Post-6")

    s8 = "Post-8"
    cfg = copy.deepcopy(b.config["systems"][s8])
    lab = cfg["allocations"]["proportional|K=10|n=50"]["labeled"]
    lab[0] += 1
    lab[-1] -= 1
    h, rows = C.parse_slice(b.slices[s8])
    record("design: one label moved between strata in a config.json allocation", failing(I.check_design(s8, rows, cfg)),
           f"{s8}, proportional K = 10, n = 50")

    s3 = "Post-4"
    h, rows = C.parse_slice(b.slices[s3])
    rows2 = [list(r) for r in rows]
    j = next(i for i, r in enumerate(rows2) if r[3] == "Y")
    rows2[j][3] = "N"
    bad, parsed = I.check_slice(s3, serialize_slice(h, rows2), b.by_system[s3], b.expected_slice_sha(s3))
    bad += I.check_target(s3, parsed, b.truth[s3])
    record("label flip: one human Y changed to N in a copy of a slice", failing(bad), f"{s3}, row {j}")

    s4 = "Post-5"
    zrows = [list(r) for r in b.by_system[s4]]
    j = next(i for i, r in enumerate(zrows) if r[3] == "Y")
    zrows[j][3] = "N"
    bad, _ = I.check_slice(s4, b.slices[s4], [tuple(r) for r in zrows], b.expected_slice_sha(s4))
    record("label flip: one human label flipped on the ratings.zip side", failing(bad), f"{s4}, row {j}")

    key = (C.COHORT[3], "proportional", "10", "50")
    g = copy_group(b.strat[key])
    j = int(np.flatnonzero(g["floor_half"] > g["pub_half"])[0])
    g["pub_half"][j], g["floor_half"][j] = g["floor_half"][j], g["pub_half"][j]
    bad = failing(T.check_strat_values({key: g}, b.alloc))
    if arm_mismatch(b, prod_ps, key[0], "strat_prop|K=10|n=50", g["pub_est"], g["pub_half"], bidx, conv):
        bad.append("compare per_system.json")
    record("half-widths: published and floor half-widths swapped on one row", bad, f"{key}, trial {j}")

    key = (C.COHORT[4], "50")
    g = {c: np.delete(v, 100) for c, v in b.srs[key].items()}
    record("deleted trial row", failing(T.check_blocks("srs", {**b.srs, key: g}, b.srs_order, want_srs)), f"{key}, trial 100")

    key = (C.COHORT[8], "proportional", "10", "50")
    g = copy_group(b.strat[key])
    g["welch_half"][7] = np.nan
    record("structure: Welch half-width blanked where every stratum has 2 labels", failing(T.check_strat_values({key: g}, b.alloc)), str(key))

    ps2 = copy.deepcopy(prod_ps)
    s5 = C.COHORT[5]
    ps2[s5]["arms"]["ppi++|K=-|n=50"]["calibration_ratio"] += 0.02
    t = CP.compare_per_system(mine, ps2, b.truth, cohort["discordance"])
    record("planted per-system gap: one system's PPI++ ratio raised by 0.02 in per_system.json",
           ["compare per_system.json"] if t.bad else [], "; ".join(t.bad[:2]))

    co2 = copy.deepcopy(prod_cohort)
    s6 = C.COHORT[6]
    co2["primary"]["per_system"][s6] += 0.02
    co2["primary"]["mean"] += 0.02 / len(C.COHORT)
    t, _ = CP.compare_cohort(cohort, co2)
    record("planted cohort gap: one system's gap and the primary mean raised in cohort.json",
           ["compare cohort.json"] if t.bad else [], "; ".join(t.bad[:2]))

    co3 = copy.deepcopy(prod_cohort)
    co3["primary"]["classification"] = "tie"
    co3["answer"] = "real precision"
    t, _ = CP.compare_cohort(cohort, co3)
    record("planted classification: primary label and answer changed in cohort.json",
           ["compare cohort.json"] if t.bad else [], "; ".join(t.bad[:2]))

    s7 = C.COHORT[7]
    h, rows = C.parse_slice(b.slices[s7])
    record("target change: one system's target raised by 0.001 in config.json",
           failing(I.check_target(s7, rows, b.truth[s7] + 0.001)), s7)

    raw = bytearray(b.srs_bytes)
    raw[len(raw) // 2] ^= 0x01
    receipt = C.load_receipt("results/extension/receipts/run-001.json.gz")
    want = receipt["output_sha256"][f"{b.run}/srs_trials.csv.gz"]
    bad = [] if C.sha256_bytes(bytes(raw)) == want else ["receipt hash of srs_trials.csv.gz"]
    try:
        C.load_trials(bytes(raw), 2)
    except Exception as exc:
        bad.append(f"gzip read fails: {type(exc).__name__}")
    record("hash: one byte flipped in the stored simple random trial file", bad)
    return results
