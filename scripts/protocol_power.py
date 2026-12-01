"""Planning arithmetic for PROTOCOL.md: how often the primary decision rule returns each outcome.

Per-system gaps are drawn as Normal(delta, sigma_b^2 + sigma_mc^2), where sigma_b is the spread
between systems (unknown, so several values) and sigma_mc is the Monte Carlo s.e. of one system's
gap, scaled from the development check's bootstrap s.e. at its trial count. The rule applied is
stratppi_aqa.analysis.classify_gap, the one the analysis uses. Reads no AttributedQA data.
"""
import argparse
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from stratppi_aqa import analysis  # noqa: E402

DELTAS = np.round(np.arange(0.0, 0.1501, 0.0025), 4)
SCENARIOS = [{"sigma_b": sb, "trials": 3000, "systems": 18} for sb in (0.02, 0.04, 0.06, 0.08)] + [
    {"sigma_b": 0.04, "trials": t, "systems": 18} for t in (2000, 5000)] + [
    {"sigma_b": 0.04, "trials": 3000, "systems": m} for m in (12, 30)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev-summary", default="results/dev/run-001/summary.json")
    ap.add_argument("--out", default="results/protocol/power.json")
    ap.add_argument("--reps", type=int, default=20000)
    args = ap.parse_args()
    with open(os.path.join(ROOT, args.dev_summary)) as f:
        dev = json.load(f)
    se_dev = dev["checks"]["ratio_gap_ppi++_minus_prop_n=50"]["se"]
    trials_dev = dev["trials"]
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(4291, spawn_key=(11,))))

    rows = []
    for sc in SCENARIOS:
        sigma_mc = se_dev * np.sqrt(trials_dev / sc["trials"])
        sd = float(np.hypot(sc["sigma_b"], sigma_mc))
        rates = {}
        for delta in DELTAS:
            labels, _ = analysis.classify_gap(rng.normal(delta, sd, size=(args.reps, sc["systems"])))
            rates[f"{delta:.4f}"] = {lab: float(np.mean(labels == lab)) for lab in ("above target", "tie", "inconclusive", "opposite")}
        mde = next((float(d) for d in DELTAS if rates[f"{d:.4f}"]["above target"] >= 0.8), None)
        rows.append({**sc, "sigma_mc": float(sigma_mc), "sd_per_system_gap": sd, "se_of_cohort_mean": sd / np.sqrt(sc["systems"]),
                     "mde_80_percent_power": mde, "p_above_target_at_0": rates["0.0000"]["above target"],
                     "p_tie_at_0": rates["0.0000"]["tie"], "p_above_target_at_0.03": rates["0.0300"]["above target"],
                     "p_above_target_at_0.05": rates["0.0500"]["above target"], "rates": rates})
    out = {"dev_summary": args.dev_summary, "dev_gap_se": se_dev, "dev_trials": trials_dev, "reps": args.reps,
           "rule": "above target: mean >= 0.05 and lower 95% limit >= 0.03; tie: 90% interval inside [-0.03, 0.03]; t over systems",
           "scenarios": rows}
    path = os.path.join(ROOT, args.out)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "x") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    for r in rows:
        print(f"sigma_b {r['sigma_b']:.2f} trials {r['trials']} systems {r['systems']}: se {r['se_of_cohort_mean']:.4f}, "
              f"MDE {r['mde_80_percent_power']}, P(above | 0) {r['p_above_target_at_0']:.4f}, P(tie | 0) {r['p_tie_at_0']:.3f}, "
              f"P(above | 0.03) {r['p_above_target_at_0.03']:.3f}, P(above | 0.05) {r['p_above_target_at_0.05']:.3f}")


if __name__ == "__main__":
    main()
