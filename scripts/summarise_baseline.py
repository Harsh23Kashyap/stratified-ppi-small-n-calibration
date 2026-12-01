"""Print the baseline comparison as markdown tables, for the Verdict section of BASELINE_FIDELITY.md."""
import argparse
import json
import os

METHODS = ("ppi++", "stratppi_prop", "stratppi_heur")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--published", default="results/baseline/published-figure2-attributedqa.json")
    args = ap.parse_args()
    summary = json.load(open(os.path.join(args.run, "summary.json")))
    comparison = json.load(open(os.path.join(args.run, "comparison.json")))
    pub = json.load(open(args.published))["panels"]
    pub_red, pub_cls = pub["reduction"]["series"], pub["width"]["series"]["classical"]
    config = json.load(open(os.path.join(args.run, "config.json")))

    print("| Configuration | Classical widths | Reductions | Ordering | Within tolerance | Largest deviation (points, at n) |")
    print("|---|---|---|---|---|---|")
    for cfg, rec in comparison.items():
        worst = ", ".join(f"{m} {rec['largest_deviation'][m]['deviation']:+.1f} at {rec['largest_deviation'][m]['n']}" for m in METHODS if m in rec["largest_deviation"])
        yes = lambda b: "yes" if b else "no"
        print(f"| {cfg} | {yes(rec['classical_width_within_tolerance'])} | {yes(rec['reductions_within_tolerance'])} | {yes(rec['ordering_kept'])} | {yes(rec['within_tolerance'])} | {worst} |")

    for cfg in comparison:
        pool = config["configs"][cfg]["pool"]
        print(f"\n{cfg} (pool {pool}): ours / published, percent reduction")
        print("\n| n | Classical width | PPI++ | StratPPI prop. | StratPPI heur. |")
        print("|---:|---:|---:|---:|---:|")
        for n in config["n_grid"]:
            n = str(n)
            cls = summary[pool]["classical"][n]["mean_width"]
            cells = [f"{cls:.4f} / {pub_cls[n]:.4f}"]
            for m in METHODS:
                src = summary[pool]["ppi++"] if m == "ppi++" else summary[cfg][m]
                cells.append(f"{src[n]['reduction_mean_per_trial']:.1f} / {pub_red[m][n]:.1f}")
            print(f"| {n} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
