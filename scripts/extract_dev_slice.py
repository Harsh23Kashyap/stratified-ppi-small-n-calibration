"""Write the development slice: the RTR-10 rows of AttributedQA ratings.csv, and nothing else.

Rows of other systems are read only to compare their system_name with the development system;
no other field of theirs is kept or summarised.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import sys
import zipfile

RATINGS_SHA256 = "ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4"
DEV_SYSTEM = "RTR-10"
FIELDS = ["source_row", "question", "answer", "human_rating", "nli_score"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True, help="ratings.zip from google-research-datasets/Attributed-QA")
    ap.add_argument("--out-dir", default="data/dev")
    args = ap.parse_args()

    digest = sha256(args.zip)
    if digest != RATINGS_SHA256:
        sys.exit(f"ratings.zip sha256 {digest} does not match the pinned {RATINGS_SHA256}")

    os.makedirs(args.out_dir, exist_ok=True)
    out_csv = os.path.join(args.out_dir, "rtr10.csv")
    kept, total = [], 0
    with zipfile.ZipFile(args.zip) as zf:
        member = [m for m in zf.namelist() if m.endswith("ratings.csv")]
        if len(member) != 1:
            sys.exit(f"expected one ratings.csv in the archive, found {member}")
        with zf.open(member[0]) as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", newline=""))
            for i, row in enumerate(reader):
                total += 1
                if row["system_name"] == DEV_SYSTEM:
                    kept.append({"source_row": i, "question": row["question"], "answer": row["answer"],
                                 "human_rating": row["human_rating"], "nli_score": row["nli_score"]})

    with open(out_csv, "x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(kept)

    labeled = sum(1 for r in kept if r["human_rating"] in ("Y", "N"))
    other_values = sorted({r["human_rating"] for r in kept} - {"Y", "N"})
    manifest = {
        "input": {"file": "ratings.zip", "member": member[0], "sha256": digest,
                  "url": "https://github.com/google-research-datasets/Attributed-QA/raw/main/ratings.zip",
                  "repository_commit": "01f114b203ac98e9374471d26dba5e5e07f93409"},
        "rule": f"system_name == '{DEV_SYSTEM}'",
        "rows_in_input": total,
        "rows_kept": len(kept),
        "rows_with_human_label": labeled,
        "rows_without_human_label": len(kept) - labeled,
        "human_rating_values_other_than_Y_N": other_values,
        "output": {"file": out_csv, "sha256": sha256(out_csv), "columns": FIELDS},
    }
    with open(os.path.join(args.out_dir, "rtr10.manifest.json"), "x") as f:
        json.dump(manifest, f, indent=1)
        f.write("\n")
    print(json.dumps({k: manifest[k] for k in ("rows_in_input", "rows_kept", "rows_with_human_label", "rows_without_human_label", "human_rating_values_other_than_Y_N")}))


if __name__ == "__main__":
    main()
