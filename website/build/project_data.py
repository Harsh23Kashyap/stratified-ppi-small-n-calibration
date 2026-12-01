"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed.

Every value the page shows is a string taken from a claim's display_values; the application block maps the
explorer's fields onto those strings and is rebuilt from per_system.json and cohort.json by check_projection.py.
"""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
PER_SYSTEM = "results/extension/analysis-001/per_system.json"
COHORT = "results/extension/analysis-001/cohort.json"
PACKAGE_VERSION = "1.0.0"
MEAN_CLAIMS = {"ratio_ppi": "C7", "ratio_strat": "C7", "gap": "C5", "width_ppi": "C4", "width_strat": "C4", "rmse_ppi": "C2", "rmse_strat": "C2"}


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load(rel):
    with open(os.path.join(PKG, rel), encoding="utf-8") as f:
        return json.load(f)


def system_values(rec, gap):
    ppi, strat = rec["arms"]["ppi++|K=-|n=50"], rec["arms"]["strat_prop|K=10|n=50"]
    return {
        "truth": f"{rec['truth']:.3f}", "ratio_ppi": f"{ppi['calibration_ratio']:.3f}", "ratio_strat": f"{strat['calibration_ratio']:.3f}",
        "gap": f"{gap:.3f}", "width_ppi": f"{ppi['mean_width']:.4f}", "width_strat": f"{strat['mean_width']:.4f}",
        "rmse_ppi": f"{ppi['rmse']:.4f}", "rmse_strat": f"{strat['rmse']:.4f}",
    }


def mean_values(cohort):
    by_arm = cohort["descriptive"]["by_arm"]
    ppi, strat = by_arm["ppi++|K=-|n=50"], by_arm["strat_prop|K=10|n=50"]
    return {
        "ratio_ppi": f"{ppi['calibration_ratio']:.3f}", "ratio_strat": f"{strat['calibration_ratio']:.3f}", "gap": f"{cohort['primary']['mean']:.3f}",
        "width_ppi": f"{ppi['mean_width']:.4f}", "width_strat": f"{strat['mean_width']:.4f}", "rmse_ppi": f"{ppi['rmse']:.4f}", "rmse_strat": f"{strat['rmse']:.4f}",
    }


def application(claims):
    per_system, cohort = load(PER_SYSTEM), load(COHORT)
    by_system = {c["system"]: c for c in claims if c.get("system")}
    gaps = cohort["primary"]["per_system"]
    systems = []
    for name in sorted(n for n, r in per_system.items() if r["role"] == "cohort"):
        claim = by_system[name]
        values = system_values(per_system[name], gaps[name])
        missing = [v for v in values.values() if v not in claim["display_values"]]
        assert not missing, f"{name}: values {missing} not in {claim['id']} display_values"
        systems.append({"name": name, "family": per_system[name]["family"], "claim_id": claim["id"], "values": values})
    assert len(systems) == 18, f"expected 18 cohort systems, found {len(systems)}"
    mean = mean_values(cohort)
    by_id = {c["id"]: c for c in claims}
    for field, cid in MEAN_CLAIMS.items():
        assert mean[field] in by_id[cid]["display_values"], f"mean {field} {mean[field]} not in {cid}"
    lo, hi = f"{min(gaps.values()):.3f}", f"{max(gaps.values()):.3f}"
    assert lo in by_id["C7"]["display_values"] and hi in by_id["C7"]["display_values"], "gap range not in C7"
    return {
        "n": "50", "n_claim_id": "C7",
        "systems": systems,
        "mean": {"label": "Mean of the 18 systems", "claim_ids": sorted(set(MEAN_CLAIMS.values()), key=lambda c: int(c[1:])), "fields": MEAN_CLAIMS, "values": mean},
        "gap_range": {"min": lo, "max": hi, "claim_id": "C7"},
        "sources": {PER_SYSTEM: sha256(os.path.join(PKG, PER_SYSTEM)), COHORT: sha256(os.path.join(PKG, COHORT))},
    }


def main():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = load(os.path.join("results", name))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
    rerun = load("results/rerun.json")
    assert rerun["matched"] is True, "clean rerun did not match"
    claims = load("claims.json")["claims"]
    data = {
        "schema": 1, "package_version": PACKAGE_VERSION,
        "claims": [{k: c[k] for k in ("id", "text", "display_values", "placement", "label")} for c in claims],
        "application": application(claims),
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    print("wrote", os.path.relpath(OUT, PKG), data["data_sha256"])


if __name__ == "__main__":
    main()
