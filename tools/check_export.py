"""Check a comparison exported from the site's explorer against the shipped data and the study results.

    python3 tools/check_export.py <export.json>               # exit 0 when the export is accepted
    python3 tools/check_export.py <export.json> --self-test   # also plants five errors and expects each to be rejected

Standard library only. Paths are relative to the package root. The export must carry the data hash of the
site build it came from, claim ids that exist in claims.json, and values that are each a display value of the
cited claim and that recompute from results/extension/analysis-001/.
"""
import copy
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PER_SYSTEM = "results/extension/analysis-001/per_system.json"
COHORT = "results/extension/analysis-001/cohort.json"
FIELDS = ("ratio_ppi", "ratio_strat", "gap", "width_ppi", "width_strat", "rmse_ppi", "rmse_strat")
MEAN_CLAIMS = {"ratio_ppi": "C7", "ratio_strat": "C7", "gap": "C5", "width_ppi": "C4", "width_strat": "C4", "rmse_ppi": "C2", "rmse_strat": "C2"}


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def site_data():
    for rel in ("website/dist/data.json", "website/public/data.json"):
        if os.path.exists(os.path.join(ROOT, rel)):
            return rel, load(rel)
    raise FileNotFoundError("no website/dist/data.json or website/public/data.json; run npm run build in website/")


def expected_system(name, per_system, gaps):
    rec = per_system[name]
    ppi, strat = rec["arms"]["ppi++|K=-|n=50"], rec["arms"]["strat_prop|K=10|n=50"]
    return {"truth": f"{rec['truth']:.3f}", "ratio_ppi": f"{ppi['calibration_ratio']:.3f}", "ratio_strat": f"{strat['calibration_ratio']:.3f}",
            "gap": f"{gaps[name]:.3f}", "width_ppi": f"{ppi['mean_width']:.4f}", "width_strat": f"{strat['mean_width']:.4f}",
            "rmse_ppi": f"{ppi['rmse']:.4f}", "rmse_strat": f"{strat['rmse']:.4f}"}


def expected_mean(cohort):
    by_arm = cohort["descriptive"]["by_arm"]
    ppi, strat = by_arm["ppi++|K=-|n=50"], by_arm["strat_prop|K=10|n=50"]
    return {"ratio_ppi": f"{ppi['calibration_ratio']:.3f}", "ratio_strat": f"{strat['calibration_ratio']:.3f}", "gap": f"{cohort['primary']['mean']:.3f}",
            "width_ppi": f"{ppi['mean_width']:.4f}", "width_strat": f"{strat['mean_width']:.4f}", "rmse_ppi": f"{ppi['rmse']:.4f}", "rmse_strat": f"{strat['rmse']:.4f}"}


def check(doc):
    problems = []
    for key in ("schema", "kind", "package_version", "data_sha256", "claim_ids", "exported_at", "n_labels", "selected", "compared_with"):
        if key not in doc:
            problems.append(f"missing key {key}")
    if problems:
        return problems
    rel, data = site_data()
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append(f"{rel} does not hash to its own data_sha256")
    if doc["schema"] != 1 or doc["kind"] != "stratppi-system-comparison":
        problems.append("unexpected schema or kind")
    if doc["package_version"] != data["package_version"]:
        problems.append("package_version differs from the site data")
    if doc["data_sha256"] != data["data_sha256"]:
        problems.append("data_sha256 differs from the site data")
    if doc["n_labels"] != "50":
        problems.append("n_labels is not 50, the only n the explorer shows")
    claims = {c["id"]: c for c in load("claims.json")["claims"]}
    unknown = [c for c in doc["claim_ids"] if c not in claims]
    if unknown:
        problems.append(f"unknown claim ids {unknown}")
    per_system, cohort = load(PER_SYSTEM), load(COHORT)
    gaps = cohort["primary"]["per_system"]
    cohort_names = {n for n, r in per_system.items() if r["role"] == "cohort"}

    def side(label, part, allow_mean):
        name = part.get("system")
        values = part.get("values", {})
        if allow_mean and name == "mean":
            want, cited = expected_mean(cohort), MEAN_CLAIMS
            ids = sorted(set(MEAN_CLAIMS.values()))
            if sorted(part.get("claim_ids", [])) != ids:
                problems.append(f"{label}: claim_ids should be {ids}")
        elif name in cohort_names:
            want = expected_system(name, per_system, gaps)
            cid = part.get("claim_id")
            claim = claims.get(cid, {})
            if claim.get("system") != name:
                problems.append(f"{label}: claim {cid} is not the claim for {name}")
            cited = {f: cid for f in want}
            ids = [cid]
        else:
            problems.append(f"{label}: {name!r} is not one of the 18 cohort systems" + (" or the mean" if allow_mean else ""))
            return
        for cid in ids:
            if cid not in doc["claim_ids"]:
                problems.append(f"{label}: claim {cid} is not listed in claim_ids")
        for field in want:
            if field not in values:
                problems.append(f"{label}: missing value {field}")
                continue
            if values[field] != want[field]:
                problems.append(f"{label}: {field} = {values[field]!r}, results give {want[field]!r}")
            claim = claims.get(cited[field], {})
            if values[field] not in claim.get("display_values", []) or values[field] not in claim.get("text", ""):
                problems.append(f"{label}: {field} = {values[field]!r} is not shown by claim {cited[field]}")
        extra = set(values) - set(want)
        if extra:
            problems.append(f"{label}: unexpected values {sorted(extra)}")

    side("selected", doc["selected"], allow_mean=False)
    side("compared_with", doc["compared_with"], allow_mean=True)
    if doc["selected"].get("system") == doc["compared_with"].get("system"):
        problems.append("selected and compared_with are the same system")
    return problems


def self_test(doc):
    plants = {
        "changed value": lambda d: d["selected"]["values"].__setitem__("gap", "0.999"),
        "stale data hash": lambda d: d.__setitem__("data_sha256", "0" * 64),
        "unknown claim id": lambda d: d["claim_ids"].append("C999"),
        "claim of another system": lambda d: d["selected"].__setitem__("claim_id", "C1"),
        "system outside the cohort": lambda d: d["selected"].__setitem__("system", "RTR-10"),
    }
    failures = 0
    for name, plant in plants.items():
        bad = copy.deepcopy(doc)
        plant(bad)
        rejected = bool(check(bad))
        failures += not rejected
        print(f"self-test {name}: {'rejected' if rejected else 'ACCEPTED (wrong)'}")
    return failures


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    with open(sys.argv[1], encoding="utf-8") as f:
        doc = json.load(f)
    problems = check(doc)
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS", f"({doc.get('selected', {}).get('system')} against {doc.get('compared_with', {}).get('system')})")
    failures = self_test(doc) if "--self-test" in sys.argv[2:] else 0
    return 1 if problems or failures else 0


if __name__ == "__main__":
    sys.exit(main())
