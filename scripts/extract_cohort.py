"""Write the evaluation cohort's slices, after the seal only (PROTOCOL.md, Evaluation cohort).

The cohort is every AttributedQA system with exactly 1,000 human labels except RTR-10. Prints
names, families and label counts; no label value or score statistic.
"""
import argparse
import io
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from stratppi_aqa import cohort, runguard  # noqa: E402

REQUIRED = ["PROTOCOL.md", "scripts/extract_cohort.py", "src/stratppi_aqa/cohort.py", "src/stratppi_aqa/runguard.py"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True, help="ratings.zip from google-research-datasets/Attributed-QA")
    ap.add_argument("--out-dir", default="data/cohort")
    ap.add_argument("--seal", default="results/freeze.json")
    args = ap.parse_args()
    seal = runguard.require_seal(ROOT, args.seal, REQUIRED)

    zip_path = args.zip if os.path.isabs(args.zip) else os.path.join(ROOT, args.zip)
    digest = runguard.sha256(zip_path)
    if digest != cohort.RATINGS_SHA256:
        sys.exit(f"ratings.zip sha256 {digest} does not match the pinned {cohort.RATINGS_SHA256}")
    with zipfile.ZipFile(zip_path) as zf:
        member = [m for m in zf.namelist() if m.endswith("ratings.csv")]
        if len(member) != 1:
            sys.exit(f"expected one ratings.csv in the archive, found {member}")
        with zf.open(member[0]) as raw:
            rows = cohort.read_ratings(io.TextIOWrapper(raw, encoding="utf-8", newline=""))

    systems = cohort.select(rows)
    if len(systems) != cohort.EXPECTED_SIZE:
        sys.exit(f"the rule selects {len(systems)} systems, not the {cohort.EXPECTED_SIZE} recorded before the seal; stop and write an amendment")
    bad = cohort.check_scores(rows, set(systems))
    if bad:
        sys.exit("labeled rows without a usable nli_score:\n  " + "\n  ".join(bad[:20]))

    out_dir = args.out_dir if os.path.isabs(args.out_dir) else os.path.join(ROOT, args.out_dir)
    runguard.new_dir(out_dir)
    slices = cohort.write_slices(rows, systems, out_dir)
    labeled_questions = {s: frozenset(r["question"] for r in rows if r["system_name"] == s and r["human_rating"] in ("Y", "N"))
                         for s in systems}
    manifest = {
        "input": {"file": "ratings.zip", "member": member[0], "sha256": digest,
                  "url": "https://github.com/google-research-datasets/Attributed-QA/raw/main/ratings.zip",
                  "repository_commit": "01f114b203ac98e9374471d26dba5e5e07f93409"},
        "rule": f"every system with exactly {cohort.LABELS_REQUIRED} human labels (Y or N) except {cohort.DEV_SYSTEM}",
        "rows_in_input": len(rows),
        "label_counts_all_systems": dict(sorted(cohort.label_counts(rows).items())),
        "same_labeled_questions": len(set(labeled_questions.values())) == 1,
        "seal": seal,
        "systems": slices,
    }
    with open(os.path.join(out_dir, "manifest.json"), "x") as f:
        json.dump(manifest, f, indent=1)
        f.write("\n")
    print(json.dumps({s: {"family": rec["family"], "labeled": rec["labeled"], "rows": rec["rows"]} for s, rec in slices.items()}, indent=1))


if __name__ == "__main__":
    main()
