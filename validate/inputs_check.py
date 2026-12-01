"""Data identity checks: ratings.zip, the cohort rule, slices, targets, strata, allocations, seal and receipts."""
import json
import re

import numpy as np

import common as C
import design_rules as D


def zip_systems(rows):
    """Per system: rows in file order as (index, question, answer, human_rating, nli_score) strings."""
    out = {}
    for r in rows:
        out.setdefault(r["system_name"], []).append(
            (r[""], r["question"], r["answer"], r["human_rating"], r["nli_score"]))
    return out


def label_counts(by_system):
    return {s: sum(1 for r in rows if r[3] in ("Y", "N")) for s, rows in by_system.items()}


def cohort_rule(counts):
    """PROTOCOL.md: every system with exactly 1,000 human labels, except RTR-10."""
    return sorted(s for s, c in counts.items() if c == 1000 and s != C.DEV_SYSTEM)


def check_zip(zip_bytes, names, header, rows, by_system):
    out = []
    digest = C.sha256_bytes(zip_bytes)
    out.append(("zip: sha256 is the pinned value", digest == C.ZIP_SHA256, digest))
    out.append(("zip: one member, ratings.csv", names == ["ratings.csv"], str(names)))
    want = ["", "question", "answer", "passage", "nli_score", "human_rating", "auto_ais", "system_name", "attribution"]
    out.append(("zip: ratings.csv header", header == want, str(header)))
    sizes = sorted({len(v) for v in by_system.values()})
    counts = label_counts(by_system)
    total_labels = sum(counts.values())
    out.append(("zip: 83,030 rows, 23 systems of 3,610 rows",
                len(rows) == 83030 and len(by_system) == 23 and sizes == [3610],
                f"{len(rows)} rows, {len(by_system)} systems, sizes {sizes}"))
    out.append(("zip: 21,189 human labels in all", total_labels == 21189, str(total_labels)))
    partial = {s: counts[s] for s in C.PARTIAL_SYSTEMS if s in counts}
    out.append(("zip: the four partially labeled systems have 301, 573, 606 and 709 labels",
                partial == C.PARTIAL_SYSTEMS, json.dumps(partial)))
    scores_ok = all(r[4] != "" and 0.0 <= float(r[4]) <= 1.0 for v in by_system.values() for r in v)
    out.append(("zip: every row has an nli_score in [0, 1]", scores_ok, ""))
    return out


def check_membership(rule_members, manifest, config):
    out = []
    out.append(("membership: the rule applied to ratings.zip gives the 18 systems named in PROTOCOL.md",
                rule_members == sorted(C.COHORT), f"{len(rule_members)} systems: {rule_members}"))
    man = sorted(manifest.get("systems", {}))
    out.append(("membership: manifest lists exactly the rule's systems", man == rule_members,
                f"{len(man)} in manifest"))
    cfg = config.get("systems", {})
    roles = {s: v.get("role") for s, v in cfg.items()}
    want_roles = {s: "cohort" for s in rule_members}
    want_roles[C.DEV_SYSTEM] = "development"
    out.append(("membership: config.json holds the 18 cohort systems and RTR-10 as development, nothing else",
                roles == want_roles, f"{len(roles)} systems in config"))
    fam_man = {s: manifest["systems"][s].get("family") for s in man}
    fam_cfg = {s: cfg[s].get("family") for s in cfg if cfg[s].get("role") == "cohort"}
    want_fam = {s: C.FAMILY_OF.get(s) for s in rule_members}
    out.append(("membership: families follow the rule of PROTOCOL.md (7 families)",
                fam_man == want_fam and fam_cfg == want_fam and len(set(want_fam.values())) == 7,
                f"{len(set(fam_man.values()))} families in manifest"))
    return out


def check_shared_questions(by_system, counts):
    complete = sorted(s for s, c in counts.items() if c == 1000)
    ref = None
    same = True
    for s in complete:
        qs = sorted(r[1] for r in by_system[s] if r[3] in ("Y", "N"))
        if ref is None:
            ref = qs
        elif qs != ref:
            same = False
    return [("split: the 19 complete systems share one set of 1,000 labeled questions",
             same and len(complete) == 19, f"{len(complete)} complete systems")]


def check_slice(name, data, zip_rows, expected_sha):
    """A slice must equal its system's rows in ratings.zip, in order, and carry the recorded sha256."""
    out = []
    header, rows = C.parse_slice(data)
    digest = C.sha256_bytes(data)
    out.append((f"slice {name}: sha256 matches manifest, config.json and the extraction receipt",
                all(d == digest for d in expected_sha), digest))
    ok = header == C.SLICE_HEADER and len(rows) == len(zip_rows)
    mismatch = 0
    if ok:
        for r, z in zip(rows, zip_rows):
            if r[0] != z[0] or r[1] != z[1] or r[2] != z[2] or r[3] != z[3] or float(r[4]) != float(z[4]):
                mismatch += 1
    out.append((f"slice {name}: every row equals its row in ratings.zip, in file order",
                ok and mismatch == 0, f"{len(rows)} rows, {mismatch} differ"))
    labeled = sum(1 for r in rows if r[3] in ("Y", "N"))
    out.append((f"slice {name}: 1,000 labeled rows", labeled == 1000, str(labeled)))
    return out, rows


def check_target(name, rows, config_truth):
    y, _ = C.population(rows)
    mean = float(y.sum() / len(y)) if len(y) else float("nan")
    return [(f"target {name}: mean label of the slice equals config.json", mean == config_truth,
             f"recomputed {mean!r}, config {config_truth!r}")]


def check_design(name, rows, sys_cfg):
    """Strata, weights, heuristic sigmas and all 21 allocations rebuilt from the slice's scores."""
    _, f = C.population(rows)
    bad = []
    for k in C.K_ALL:
        st = D.strata(f, k)
        cs = sys_cfg["strata"][str(k)]
        if not np.array_equal(st["cuts"], np.array(cs["cuts"], dtype=float)):
            bad.append(f"K={k} cuts")
        if list(st["members"]) != cs["members"] or list(st["weights"]) != cs["weights"]:
            bad.append(f"K={k} members or weights")
        if not np.allclose(st["sigma"], np.array(cs["heuristic_sigma"], dtype=float), rtol=1e-12, atol=0):
            bad.append(f"K={k} sigma")
    sums_ok = True
    for scheme, k, n in C.strat_sets():
        st = D.strata(f, k)
        lab, unl = D.allocation(scheme, n, st["weights"], st["sigma"])
        a = sys_cfg["allocations"].get(f"{scheme}|K={k}|n={n}")
        if a is None or list(lab) != a["labeled"] or list(unl) != a["unlabeled"]:
            bad.append(f"{scheme} K={k} n={n} allocation")
        if a is not None and (sum(a["labeled"]) != n or sum(a["unlabeled"]) != C.UNLABELED_TOTAL - n
                              or min(a["labeled"]) < 1 or min(a["unlabeled"]) < 1):
            sums_ok = False
    n_sets = len(sys_cfg["allocations"])
    return [(f"design {name}: strata, weights, sigmas and 21 allocations rebuilt from the scores match config.json",
             not bad and n_sets == 21, "; ".join(bad[:6]) or f"{n_sets} draw sets"),
            (f"identity {name}: allocations sum to n and 3,000 - n with at least 1 per stratum",
             sums_ok, "")]


def check_config_fixed(config):
    want = {"mode": "protocol", "trials": C.TRIALS, "alpha": C.ALPHA, "seed": C.SEED, "n_grid": C.N_GRID,
            "k_main": C.K_MAIN, "k_sweep": [2, 5, 20], "k_sweep_n": C.K_SWEEP_N,
            "k_cap_rule": "min(10, floor(n / 10))", "unlabeled_total": C.UNLABELED_TOTAL,
            "minimum_labels_per_stratum": 1, "protocol_sha256": C.PROTOCOL_SHA256}
    diff = {k: config.get(k) for k, v in want.items() if config.get(k) != v}
    sets = sorted(tuple(x) for x in config.get("stratified_sets", []))
    sets_ok = sets == sorted(C.strat_sets())
    invalid = {s: v.get("invalid_K") for s, v in config.get("systems", {}).items() if v.get("invalid_K")}
    return [("config: fixed parameters equal PROTOCOL.md (protocol mode, 3,000 trials, alpha 0.05, seed 4291, grid)",
             not diff, json.dumps(diff)),
            ("config: the 21 stratified draw sets of PROTOCOL.md", sets_ok and len(sets) == 21, f"{len(sets)} sets"),
            ("config: no system lost a draw set to an empty stratum (invalid_K empty)", not invalid, json.dumps(invalid))]


def check_versions(config, lock_text):
    """The versions config.json records are the ones uv.lock pins."""
    got = config.get("versions", {})
    bad = []
    for pkg in ("numpy", "scipy", "ppi-python"):
        m = re.search(rf'name = "{re.escape(pkg)}"\nversion = "([^"]+)"', lock_text)
        if not m or got.get(pkg) != m.group(1):
            bad.append(pkg)
    return [("environment: numpy, scipy and ppi-python versions in config.json equal uv.lock", not bad,
             json.dumps(got))]


def check_manifest(manifest, counts, config, manifest_sha):
    out = []
    inp = manifest.get("input", {})
    out.append(("manifest: input hash, row count and label counts equal ratings.zip",
                inp.get("sha256") == C.ZIP_SHA256 and manifest.get("rows_in_input") == 83030
                and manifest.get("label_counts_all_systems") == counts, ""))
    out.append(("manifest: records the shared set of labeled questions", manifest.get("same_labeled_questions") is True, ""))
    seal = manifest.get("seal", {})
    out.append(("manifest: written under the protocol seal", seal.get("seal_sha256") == C.SEAL_SHA256
                and seal == config.get("seal"), json.dumps(seal)))
    rows_ok = all(v.get("rows") == 3610 and v.get("labeled") == 1000 for v in manifest.get("systems", {}).values())
    out.append(("manifest: every slice has 3,610 rows and 1,000 labels", rows_ok, ""))
    cm = config.get("cohort_manifest", {})
    out.append(("hash: config.json records the manifest's sha256", cm.get("sha256") == manifest_sha, manifest_sha))
    return out


def check_seal():
    seal_bytes = C.read_bytes("results/freeze.json")
    seal = json.loads(seal_bytes)
    changed = [rel for rel, d in seal["files"].items() if C.sha256_file(rel) != d]
    digest = C.sha256_bytes(seal_bytes)
    return [("seal: results/freeze.json has the recorded sha256", digest == C.SEAL_SHA256, digest),
            ("seal: every sealed file is unchanged", not changed and len(seal["files"]) == 39,
             f"{len(seal['files'])} files, changed: {changed}"),
            ("seal: PROTOCOL.md is sealed at the recorded sha256",
             seal["files"].get("PROTOCOL.md") == C.PROTOCOL_SHA256 == C.sha256_file("PROTOCOL.md"), "")]


def check_receipts():
    out = []
    for rel in ("results/extension/receipts/extract-001.json.gz", "results/extension/receipts/run-001.json.gz",
                "results/extension/receipts/analysis-001.json.gz"):
        r = C.load_receipt(rel)
        files = {**r.get("input_sha256", {}), **r.get("output_sha256", {})}
        bad = [p for p, d in files.items() if C.sha256_file(p) != d]
        out.append((f"receipt {rel.split('/')[-1]}: return code 0, no timeout, every input and output hash matches",
                    r.get("returncode") == 0 and r.get("timed_out") is False and not bad and len(files) > 0,
                    f"{len(files)} files, mismatched: {bad}"))
    return out


def check_progress(lines, config):
    recs = [json.loads(l) for l in lines if l.strip()]
    names = [r.get("system") for r in recs[:-1]]
    want = list(config["systems"])
    srs = [r.get("srs_rows") for r in recs[:-1]]
    cum_ok = srs == [7 * C.TRIALS * (i + 1) for i in range(len(srs))]
    last = recs[-1] if recs else {}
    return [("progress: the run finished with 399,000 and 1,197,000 trial rows, one entry per system in order",
             last.get("finished") is True and last.get("srs_rows") == 399000 and last.get("strat_rows") == 1197000
             and names == want and cum_ok, f"{len(recs)} lines")]
