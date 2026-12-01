"""Separate validation of the sealed extension run (PROTOCOL.md, Validation scope).

Run from the package root:

    environment/.venv/bin/python validate/validate_extension.py --out results/extension-validation.json

Reads only PROTOCOL.md's fixed design (restated in common.py), the raw outputs of the run, the
cohort and development slices, ratings.zip, the seal and the receipts. The producer's
per_system.json and cohort.json are read last, only to be compared with the validator's own
values. The output is written in exclusive mode and never replaced.
"""
import argparse
import ast
import json
import os
import platform
import sys
import time

import numpy as np
import scipy

import common as C
import compare_producer as CP
import cohort_stats as CS
import corruptions as X
import inputs_check as I
import recompute as RC
import resimulate as RS
import trial_checks as T

PRODUCER_MODULES = ["stratppi_aqa", "run_extension", "analyse_extension", "extract_cohort"]


# z as the intervals use it, so R = 1 when the half-width equals z x RMSE; sd divisor n - 1.
VALIDATOR_READING = ("z", 1)


def decision_summary(r):
    rem = {k: (v.get("restores_coverage"), v.get("keeps_precision"), v.get("deployable")) for k, v in r["remedies"].items()}
    return {
        "primary": r["primary"]["classification"], "answer": r["answer"],
        "conditions": {k: (v["met"] if isinstance(v, dict) else v) for k, v in r["conditions"].items()},
        "gap_by_n": {n: g["classification"] for n, g in r["gap_by_n"].items()},
        "remedies": rem, "deployable_n50": r["deployable_n50"],
        "holm": {h: v["supported"] for h, v in r["holm"].items()},
        "k_sweep_falls": r["k_sweep_n100"]["systems_falling_every_step"],
        "heuristic_ranks": r["heuristic_shortfall_n50"]["ranks"],
    }


class Bundle:
    """Everything the checks read, held in memory so that corruption tests can work on copies."""

    def __init__(self, run, analysis):
        self.run, self.analysis = run, analysis
        self.zip_bytes = C.read_bytes(C.ZIP_REL)
        self.zip_names, self.zip_header, self.zip_rows = C.read_zip_rows(self.zip_bytes)
        self.by_system = I.zip_systems(self.zip_rows)
        self.counts = I.label_counts(self.by_system)
        self.manifest_bytes = C.read_bytes("data/cohort/manifest.json")
        self.manifest = json.loads(self.manifest_bytes)
        self.config = C.load_json(f"{run}/config.json")
        self.progress = C.read_bytes(f"{run}/progress.jsonl").decode("utf-8").splitlines()
        self.extract_receipt = C.load_receipt("results/extension/receipts/extract-001.json.gz")
        self.slices = {s: C.read_bytes(self.config["systems"][s]["slice"]) for s in self.systems}
        self.srs_bytes = C.read_bytes(f"{run}/srs_trials.csv.gz")
        self.strat_bytes = C.read_bytes(f"{run}/strat_trials.csv.gz")
        self.srs_header, self.srs, self.srs_order, self.srs_repr = C.load_trials(self.srs_bytes, 2)
        self.strat_header, self.strat, self.strat_order, self.strat_repr = C.load_trials(self.strat_bytes, 4)
        self.truth = {s: self.config["systems"][s]["truth"] for s in self.systems}
        self.alloc = {(s, sc, k, n): self.config["systems"][s]["allocations"][f"{sc}|K={k}|n={n}"]["labeled"]
                      for s in self.systems for sc, k, n in C.strat_sets()}

    @property
    def systems(self):
        return [C.DEV_SYSTEM] + C.COHORT

    def expected_slice_sha(self, s):
        if s == C.DEV_SYSTEM:
            return [C.DEV_SLICE_SHA256, self.config["systems"][s]["slice_sha256"]]
        rel = self.config["systems"][s]["slice"]
        return [self.manifest["systems"][s]["sha256"], self.config["systems"][s]["slice_sha256"],
                self.extract_receipt["output_sha256"].get(rel)]


def input_checks(b):
    out = []
    out += I.check_zip(b.zip_bytes, b.zip_names, b.zip_header, b.zip_rows, b.by_system)
    rule = I.cohort_rule(b.counts)
    out += I.check_membership(rule, b.manifest, b.config)
    out += I.check_shared_questions(b.by_system, b.counts)
    out += I.check_manifest(b.manifest, b.counts, b.config, C.sha256_bytes(b.manifest_bytes))
    out += I.check_config_fixed(b.config)
    with open(C.path("environment/uv.lock"), encoding="utf-8") as f:
        out += I.check_versions(b.config, f.read())
    out += I.check_seal()
    out += I.check_receipts()
    out += I.check_progress(b.progress, b.config)
    dev_slice = b.config["systems"][C.DEV_SYSTEM]["slice"]
    out.append(("split: RTR-10 is read from the sealed development slice and never from data/cohort",
                dev_slice == "data/dev/rtr10.csv" and C.DEV_SYSTEM not in b.manifest["systems"], dev_slice))
    for s in b.systems:
        rows_out, rows = I.check_slice(s, b.slices[s], b.by_system[s], b.expected_slice_sha(s))
        out += rows_out
        out += I.check_target(s, rows, b.truth[s])
        out += I.check_design(s, rows, b.config["systems"][s])
    return out


def trial_structure_checks(b):
    out = []
    out.append(("structure: trial file headers", b.srs_header == C.SRS_HEADER and b.strat_header == C.STRAT_HEADER,
                f"{b.srs_header} / {b.strat_header}"))
    out += T.check_blocks("srs", b.srs, b.srs_order, T.expected_srs_keys(b.systems))
    out += T.check_blocks("strat", b.strat, b.strat_order, T.expected_strat_keys(b.systems))
    out += T.check_srs_values(b.srs)
    out += T.check_strat_values(b.strat, b.alloc)
    out += T.check_repr("srs", b.srs_repr)
    out += T.check_repr("strat", b.strat_repr)
    return out


def coverage_sets(b):
    return {(s, sc, k, n): RC.coverage_vectors(b.strat[(s, sc, str(k), str(n))], b.truth[s])
            for s in b.systems for sc, k, n in C.strat_sets()}


def own_imports():
    here = os.path.dirname(os.path.abspath(__file__))
    names = set()
    for f in sorted(os.listdir(here)):
        if f.endswith(".py"):
            tree = ast.parse(open(os.path.join(here, f), encoding="utf-8").read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names.update(a.name.split(".")[0] for a in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names.add(node.module.split(".")[0])
    return sorted(names)


def jsonable(o):
    if isinstance(o, dict):
        return {(k if isinstance(k, str) else "|".join(map(str, k)) if isinstance(k, tuple) else str(k)): jsonable(v)
                for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="results/extension/run-001")
    ap.add_argument("--analysis", default="results/extension/analysis-001")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out_path = C.path(a.out)
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {a.out}")
    started = time.time()

    b = Bundle(a.run, a.analysis)
    checks = []
    checks += input_checks(b)
    checks += trial_structure_checks(b)

    bidx = RC.boot_index()
    raw = RC.system_metrics(b.srs, b.strat, b.truth, b.systems, bidx)
    cov = coverage_sets(b)
    ident_bad = sum(1 for s in b.systems for m in raw[s].values() if m is not None and
                    abs(m["rmse"] ** 2 - (m["bias"] ** 2 + m["sd"][0] ** 2)) > 1e-12)
    checks.append(("identity metrics: RMSE squared equals bias squared plus the variance of the estimates",
                   ident_bad == 0, f"{ident_bad} arms break it"))
    boot_vs_delta = [m["ratio_unit_se_boot"] / (m["ratio_unit"] * m["log_ratio_se_delta"])
                     for s in b.systems for m in raw[s].values() if m is not None]
    checks.append(("recompute: own bootstrap and delta-method s.e. of the ratio agree within 15 percent",
                   max(abs(x - 1) for x in boot_vs_delta) <= 0.15,
                   f"ratio of the two s.e. from {min(boot_vs_delta):.3f} to {max(boot_vs_delta):.3f}"))
    boundary = sum(m["boundary_trials"] for s in b.systems for m in raw[s].values() if m is not None)
    checks.append(("recompute: no interval endpoint lies within 1e-12 of its target, so coverage counts are unambiguous",
                   boundary == 0, f"{boundary} trials"))

    # Every decision under each reading of "1.96" and of the sd divisor; they must agree.
    readings = {(c, d): CS.cohort_analysis(RC.view(raw, c, d), cov) for c in RC.CONSTANTS for d in (1, 0)}
    decisions = {f"{c}, sd divisor {'n - 1' if d else 'n'}": decision_summary(r) for (c, d), r in readings.items()}
    first = next(iter(decisions.values()))
    same = [k for k, v in decisions.items() if v == first]
    checks.append(("robustness: every classification, condition, answer, remedy flag and Holm decision is the same "
                   "whether 1.96 is read literally or as the normal quantile, and with either sd divisor",
                   len(same) == len(decisions), f"{len(same)} of {len(decisions)} readings agree"))
    primary_by_reading = {k: r["primary"]["mean"] for k, r in zip(decisions, readings.values())}

    prod_ps = C.load_json(f"{a.analysis}/per_system.json")
    prod_cohort = C.load_json(f"{a.analysis}/cohort.json")
    conv_counts = CP.detect_conventions(raw, prod_ps)
    found = [k for k in conv_counts if "none" not in k]
    conv = found[0] if len(found) == 1 and len(conv_counts) == 1 else VALIDATOR_READING
    checks.append(("convention: the producer's ratios and sd follow one reading throughout",
                   len(conv_counts) == 1 and len(found) == 1,
                   "; ".join(f"constant {c}, sd divisor {d if d == 'none' else ('n - 1' if d else 'n')}: {k} arms"
                             for (c, d), k in conv_counts.items())))
    checks.append(("convention: that reading is the validator's own (z = 1.959964, divisor n - 1)", conv == VALIDATOR_READING,
                   f"producer reading {conv}"))
    mine = RC.view(raw, *conv)
    cohort = readings[conv]
    t_ps = CP.compare_per_system(mine, prod_ps, b.truth, cohort["discordance"])
    checks.append(("compare per_system.json: every metric, count and paired comparison equals the validator's own value",
                   not t_ps.bad, f"{t_ps.compared} values compared, {len(t_ps.bad)} differ: {t_ps.bad[:8]}"))
    t_co, conventions = CP.compare_cohort(cohort, prod_cohort)
    checks.append(("compare cohort.json: primary endpoint, intervals, conditions, answer, remedies, Holm family and descriptive tables",
                   not t_co.bad, f"{t_co.compared} values compared, {len(t_co.bad)} differ: {t_co.bad[:8]}"))
    checks.append(("compare cohort.json: run and seal recorded", prod_cohort.get("run") == a.run
                   and prod_cohort.get("seal") == b.config.get("seal"), str(prod_cohort.get("run"))))
    primary_label = cohort["primary"]["classification"]
    checks.append(("primary: at least 15 cohort systems have both arms", cohort["primary"]["systems"] >= CS.MIN_SYSTEMS,
                   f"{cohort['primary']['systems']} systems"))
    with_dev = cohort["primary"]["mean_with_rtr10"]
    checks.append(("split: the primary mean is over the 18 cohort systems and excludes RTR-10",
                   with_dev != cohort["primary"]["mean"] and abs(prod_cohort["primary"]["mean"] - cohort["primary"]["mean"]) <= 1e-12,
                   f"18 systems {cohort['primary']['mean']!r}, with RTR-10 {with_dev!r}"))

    worst_self = RS.self_check()
    checks.append(("resimulation: own StratPPI code with one stratum and clipping equals ppi_py PPI++ (200 random cases)",
                   worst_self <= 1e-12, f"largest difference {worst_self:.2e}"))
    resim_rows, resim_worst, resim_systems = [], 0.0, []
    for s in b.systems:
        _, rows = C.parse_slice(b.slices[s])
        y, f = C.population(rows)
        rs = RS.resimulate_system(s, y, f)
        rows_cmp, worst = RS.compare(rs, mine[s])
        for r in rows_cmp:
            r["system"] = s
        resim_rows += rows_cmp
        resim_worst = max(resim_worst, worst)
        resim_systems.append(s)
    n_bad = sum(1 for r in resim_rows if not r["ok"])
    checks.append((f"resimulation: {len(resim_systems)} systems at n = 50, {RS.RESIM_TRIALS} trials, own seeds; coverage and ratio within 4 combined Monte Carlo s.e. of the run",
                   n_bad == 0 and len([s for s in resim_systems if s in C.COHORT]) >= 3,
                   f"{len(resim_rows)} comparisons, {n_bad} outside, largest |z| {resim_worst:.2f}"))

    checks += X.controls(b)
    corruption = X.run_all(b, mine, cohort, prod_ps, prod_cohort, conv)
    checks.append(("corruption: every planted corruption is rejected", all(c["rejected"] for c in corruption),
                   f"{sum(c['rejected'] for c in corruption)} of {len(corruption)} rejected"))

    imports = own_imports()
    forbidden = sorted(set(imports) & set(PRODUCER_MODULES))
    checks.append(("independence: no validator file imports a producer module", not forbidden, f"imports: {imports}"))

    passed = all(ok for _, ok, _ in checks)
    p = cohort["primary"]
    inputs = {rel: C.sha256_file(rel) for rel in [
        "PROTOCOL.md", "results/freeze.json", C.ZIP_REL, "data/cohort/manifest.json", "data/dev/rtr10.csv",
        f"{a.run}/config.json", f"{a.run}/progress.jsonl", f"{a.run}/srs_trials.csv.gz", f"{a.run}/strat_trials.csv.gz",
        "results/extension/receipts/extract-001.json.gz", "results/extension/receipts/run-001.json.gz",
        "results/extension/receipts/analysis-001.json.gz", f"{a.analysis}/per_system.json", f"{a.analysis}/cohort.json"]}
    for s in C.COHORT:
        rel = b.config["systems"][s]["slice"]
        inputs[rel] = C.sha256_file(rel)
    record = {
        "validator": "validate/validate_extension.py",
        "label": "separately implemented local validation",
        "command": "environment/.venv/bin/python validate/validate_extension.py " + " ".join(sys.argv[1:]),
        "inputs": inputs,
        "validator_files": {f"validate/{f}": C.sha256_file(f"validate/{f}")
                            for f in sorted(os.listdir(C.path("validate"))) if f.endswith(".py")},
        "passed": passed,
        "checks": [{"name": n, "ok": bool(ok), "detail": d} for n, ok, d in checks],
        "corruption_tests": corruption,
        "recomputed": jsonable({
            "primary_endpoint": p["mean"],
            "primary": {"systems": p["systems"], "se": p["se"], "ci95": p["ci95"], "ci90": p["ci90"],
                        "classification": primary_label, "mc_only_ci95": p["mc_only_ci95"],
                        "family_bootstrap_ci95": p["family_bootstrap_ci95"], "leave_one_family_out": p["leave_one_family_out"],
                        "per_system_gap": p["per_system"]},
            "answer": cohort["answer"],
            "primary_endpoint_by_reading": primary_by_reading,
            "decisions": first,
            "conditions": cohort["conditions"],
            "gap_by_n": {n: {k: v for k, v in g.items() if k in ("mean", "ci95", "classification", "systems")}
                         for n, g in cohort["gap_by_n"].items()},
            "remedies": cohort["remedies"],
            "deployable_remedies_n50": cohort["deployable_n50"],
            "holm": cohort["holm"],
            "k_sweep_n100": cohort["k_sweep_n100"],
            "heuristic_shortfall_ranks": cohort["heuristic_shortfall_n50"]["ranks"],
            "rtr10_reported_apart": {"gap_n50": p["rtr10_gap"], "gap_mc_se": p["rtr10_mc_se"],
                                     "ppipp": {k: mine[C.DEV_SYSTEM][("ppipp", 0, 50)][k] for k in ("ratio", "coverage")},
                                     "strat_prop_k10": {k: mine[C.DEV_SYSTEM][("strat_prop", 10, 50)][k] for k in ("ratio", "coverage")}},
            "cohort_means_n50": {name: cohort["by_arm"][key] for name, key in (
                ("ppipp", ("ppipp", 0, 50)), ("strat_prop_k10", ("strat_prop", 10, 50)), ("classical", ("classical", 0, 50)))},
        }),
        "comparison_with_producer": {
            "per_system_values_compared": t_ps.compared, "per_system_differences": t_ps.bad,
            "cohort_values_compared": t_co.compared, "cohort_differences": t_co.bad,
            "conventions_found": {"constant": conv[0], "sd_estimate_divisor": "n" if conv[1] == 0 else "n - 1",
                                  "arms_per_reading": {f"{c}|{d}": k for (c, d), k in conv_counts.items()},
                                  "family_bootstrap_reading": conventions["family_bootstrap_reading"],
                                  "family_bootstrap_endpoint_difference": conventions["family_bootstrap_endpoint_difference"],
                                  "reduction_aggregation": conventions["reduction_aggregation"]},
            "tolerances": CP.__doc__.split("Tolerances, fixed before the first comparison:")[1].strip(),
        },
        "resimulation": {"systems": resim_systems, "n": RS.RESIM_N, "trials": RS.RESIM_TRIALS, "seed": RS.RESIM_SEED,
                         "tolerance": "4 combined Monte Carlo s.e.", "largest_abs_z": resim_worst, "rows": resim_rows},
        "independence": {
            "producer_modules": PRODUCER_MODULES, "validator_imports": imports, "producer_modules_imported": forbidden,
            "producer_code_read_while_writing_checks": False,
            "producer_code_read_later": ("After the checks were final the agent read scripts/ and src/stratppi_aqa/, to "
                                         "check them before the clean rerun ran them. The only later edit to the validator "
                                         "is this independence block; results/validation/dev/validate_extension.pre-read.py.txt "
                                         "is the file before it (sha256 e6a81c06eed92fb557e39ae41c390c3e153b0206a0673a92bc54c75da1bcd47c)."),
            "blind_to_claimed_gains": False,
            "note": ("Written by a separate agent from PROTOCOL.md, the raw outputs and the paper; it imports no producer "
                     "module. The agent read CONTINUATION.md and LOCAL_STATUS.json before writing the checks, as its task "
                     "required, and those files state the producer's headline numbers, so it was not blind to them. Metric "
                     "definitions come from PROTOCOL.md; the comparison tolerances in compare_producer.py were fixed before "
                     "the first comparison. Four development attempts came first (results/validation/dev/). The first showed "
                     "that the producer reads PROTOCOL.md's 1.96 as the normal quantile 1.959964 and uses the sd divisor "
                     "n - 1, which PROTOCOL.md leaves open, and that it gives the Welch interval width 0 when every variance "
                     "term is 0 (45 trials of the run, all with every stratum's labels in agreement); it also exposed a "
                     "name-format slip in the validator's own comparison of the deployable list. The validator now computes "
                     "every reading and checks that no decision depends on the choice. Separate context, not independent "
                     "replication."),
        },
        "not_checked": [
            "The individual draws of the run, which are not stored; the re-simulation checks the mechanism instead.",
            "The producer's bootstrap draws: its bootstrap s.e. and intervals are compared with the validator's own bootstrap within the stated tolerances, not reproduced draw for draw.",
            "Seahorse, Galaxy, Chatbot Arena and the four partially labeled AttributedQA systems, which the protocol excludes.",
        ],
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                        "platform": platform.platform()},
        "elapsed_s": round(time.time() - started, 1),
    }
    with open(out_path, "x", encoding="utf-8") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": passed, "checks": len(checks), "failed": [n for n, ok, _ in checks if not ok],
                      "corruption_rejected": f"{sum(c['rejected'] for c in corruption)}/{len(corruption)}",
                      "primary_endpoint": p["mean"], "classification": primary_label}, indent=1))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
