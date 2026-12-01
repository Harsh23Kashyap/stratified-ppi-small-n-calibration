"""Add the site's paper-half claims (C41 to C43) and one claim per cohort system (C44 to C61) to claims.json and CLAIMS.md.

Run from anywhere: python3 tools/add_site_claims.py. Rerunning replaces these ids, so the files never hold two copies.
Every number in a new claim is rendered from the cited file here and recomputed by tools/check_claims.py.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PER_SYSTEM = "results/extension/analysis-001/per_system.json"
COHORT = "results/extension/analysis-001/cohort.json"
CONFIG = "results/extension/run-001/config.json"
SECTION = "## Claims added for the site"
LABEL = "separately implemented local validation; clean rerun"

PAPER = [
    {
        "id": "C41",
        "text": "The paper estimates a mean, such as the share of a QA system's answers that humans rate as attributable, from a small set of human labels and a large set scored by an autorater.",
        "label": "locally frozen",
        "placement": "first-screen",
        "evidence": ["GAP.md#Demonstrated", "PROTOCOL.md#Design"],
        "display_values": [],
        "checks": [
            {"source": "GAP.md#Demonstrated", "contains": "The paper estimates a mean, such as the share of a QA system's answers that humans rate as attributable, from a small set of human labels and a large set scored by an autorater."},
            {"source": "PROTOCOL.md#Design", "contains": "the target is their mean label"},
        ],
    },
    {
        "id": "C42",
        "text": "Its method, StratPPI, cuts the items into strata by autorater score, runs a power-tuned PPI estimate inside each stratum, and adds the stratum estimates with known weights, which the paper proves gives valid intervals as the sample grows.",
        "label": "locally frozen",
        "placement": "first-screen",
        "evidence": ["GAP.md#Demonstrated", "PROTOCOL.md#Design"],
        "display_values": [],
        "checks": [
            {"source": "GAP.md#Demonstrated", "contains": "runs a power-tuned PPI estimate inside each stratum, and adds the stratum estimates with known weights w_k"},
            {"source": "GAP.md#Demonstrated", "contains": "The theory is asymptotic."},
            {"source": "PROTOCOL.md#Design", "contains": "StratPPI cuts K equal-mass strata at the quantiles of the population's scores"},
        ],
    },
    {
        "id": "C43",
        "text": "On AttributedQA, the paper's Figure 2 uses K = 10 equal-mass strata on the autorater score and 1,000 human labels, and reports mean interval width and its reduction against the classical interval.",
        "label": "locally frozen",
        "placement": "disclosure",
        "evidence": ["GAP.md#Demonstrated", "PROTOCOL.md#Design"],
        "display_values": ["2", "10", "1,000"],
        "checks": [
            {"value": "2", "source": "GAP.md#Demonstrated", "match": "The real-data study (Figure 2)"},
            {"value": "10", "source": "GAP.md#Demonstrated", "match": "K = 10 equal-mass strata on the autorater score"},
            {"value": "1,000", "source": "GAP.md#Demonstrated", "match": "AttributedQA (1,000 human labels)"},
            {"source": "GAP.md#Demonstrated", "contains": "It reports mean interval width, percent reduction"},
            {"source": "PROTOCOL.md#Design", "contains": "the paper's own design (labels drawn without replacement from a fixed pool, target unknown) served only to reproduce widths"},
        ],
    },
]


def fmt(value, digits):
    return f"{value:.{digits}f}"


def system_claim(cid, name, sysrec, gap):
    ppi = sysrec["arms"]["ppi++|K=-|n=50"]
    strat = sysrec["arms"]["strat_prop|K=10|n=50"]
    v = {
        "truth": fmt(sysrec["truth"], 3), "rp": fmt(ppi["calibration_ratio"], 3), "rs": fmt(strat["calibration_ratio"], 3),
        "gap": fmt(gap, 3), "ws": fmt(strat["mean_width"], 4), "wp": fmt(ppi["mean_width"], 4),
        "es": fmt(strat["rmse"], 4), "ep": fmt(ppi["rmse"], 4),
    }
    text = (f"On {name} (human-rated attribution rate {v['truth']}), at 50 labels the width calibration ratio is {v['rp']} for PPI++ "
            f"and {v['rs']} for the stratified interval, a gap of {v['gap']}; the stratified interval averages {v['ws']} wide and "
            f"PPI++'s {v['wp']}, with root mean squared errors of {v['es']} and {v['ep']}.")
    base = f"{PER_SYSTEM}#/{name}"
    checks = [
        {"source": f"{base}/role", "equals": "cohort"},
        {"value": "50", "source": f"{CONFIG}#/n_grid/0"},
        {"value": v["truth"], "source": f"{base}/truth", "digits": 3},
        {"value": v["rp"], "source": f"{base}/arms/ppi++|K=-|n=50/calibration_ratio", "digits": 3},
        {"value": v["rs"], "source": f"{base}/arms/strat_prop|K=10|n=50/calibration_ratio", "digits": 3},
        {"value": v["gap"], "source": f"{COHORT}#/primary/per_system/{name}", "digits": 3},
        {"value": v["ws"], "source": f"{base}/arms/strat_prop|K=10|n=50/mean_width", "digits": 4},
        {"value": v["wp"], "source": f"{base}/arms/ppi++|K=-|n=50/mean_width", "digits": 4},
        {"value": v["es"], "source": f"{base}/arms/strat_prop|K=10|n=50/rmse", "digits": 4},
        {"value": v["ep"], "source": f"{base}/arms/ppi++|K=-|n=50/rmse", "digits": 4},
    ]
    display = ["50", v["truth"], v["rp"], v["rs"], v["gap"], v["ws"], v["wp"], v["es"], v["ep"]]
    claim = {"id": cid, "text": text, "label": LABEL, "placement": "disclosure",
             "evidence": [base, f"{COHORT}#/primary/per_system/{name}", f"{CONFIG}#/n_grid"],
             "display_values": display, "checks": checks, "system": name}
    return claim, v


def main():
    claims_path = os.path.join(ROOT, "claims.json")
    with open(claims_path, encoding="utf-8") as f:
        doc = json.load(f)
    with open(os.path.join(ROOT, PER_SYSTEM), encoding="utf-8") as f:
        per_system = json.load(f)
    with open(os.path.join(ROOT, COHORT), encoding="utf-8") as f:
        gaps = json.load(f)["primary"]["per_system"]
    cohort = sorted(name for name, rec in per_system.items() if rec["role"] == "cohort")
    assert len(cohort) == 18 and set(cohort) == set(gaps), "cohort systems differ between per_system.json and cohort.json"
    new = list(PAPER)
    for i, name in enumerate(cohort):
        claim, _ = system_claim(f"C{44 + i}", name, per_system[name], gaps[name])
        new.append(claim)
    ids = {c["id"] for c in new}
    doc["claims"] = [c for c in doc["claims"] if c["id"] not in ids] + new
    with open(claims_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2, ensure_ascii=False)
        f.write("\n")

    md_path = os.path.join(ROOT, "CLAIMS.md")
    with open(md_path, encoding="utf-8") as f:
        md = f.read()
    md = md.split("\n" + SECTION)[0].rstrip("\n") + "\n"
    lines = ["", SECTION, "",
             "Stage 14 added these for the two halves of the site. C41 to C43 describe the paper from GAP.md and the sealed design. "
             "C44 to C61 give each of the 18 cohort systems at 50 labels for the application, from `per_system.json` and the per-system gaps in `cohort.json`; "
             "they hold no coverage values and no RTR-10 values, so they may sit in the application disclosure.", ""]
    for c in new:
        lines += [f"`{c['id']}` {c['placement']}, {c['label']}. Evidence: " + "; ".join(f"`{e}`" for e in c["evidence"]) + ".", "", f"> {c['text']}", ""]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md + "\n".join(lines))
    print(f"claims.json now holds {len(doc['claims'])} claims; added or replaced {len(new)}")


if __name__ == "__main__":
    main()
