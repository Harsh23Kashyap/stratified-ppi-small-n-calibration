"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(__file__))
import project_data as pd  # noqa: E402

DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def main():
    with open(DIST, encoding="utf-8") as f:
        data = json.load(f)
    claims = pd.load("claims.json")["claims"]
    by_id = {c["id"]: c for c in claims}
    problems = []
    if data.get("schema") != 1 or data.get("package_version") != pd.PACKAGE_VERSION:
        problems.append("schema or package_version differs")
    shipped = {c["id"] for c in data["claims"]}
    if shipped != set(by_id):
        problems.append(f"claim ids differ: missing {sorted(set(by_id) - shipped)}, extra {sorted(shipped - set(by_id))}")
    for c in data["claims"]:
        src = by_id.get(c["id"])
        if src and any(src[k] != c[k] for k in ("text", "display_values", "placement", "label")):
            problems.append(f"claim {c['id']} differs from claims.json")
    want = pd.application(claims)
    got = data.get("application", {})
    for key in sorted(set(want) | set(got)):
        if want.get(key) != got.get(key):
            problems.append(f"application.{key} differs from the value rebuilt from results/")
    for s in got.get("systems", []):
        claim = by_id.get(s["claim_id"], {})
        for field, value in s["values"].items():
            if value not in claim.get("text", ""):
                problems.append(f"{s['name']}.{field} = {value} is not in the text of {s['claim_id']}")
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data.get("data_sha256"):
        problems.append("data_sha256 does not match the projected body")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS", f"({len(data['claims'])} claims, {len(got.get('systems', []))} systems)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
