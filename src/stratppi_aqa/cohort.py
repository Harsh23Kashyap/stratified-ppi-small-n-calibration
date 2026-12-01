"""The evaluation cohort rule of PROTOCOL.md, the system families and the per-system slices."""
import csv
import hashlib
import os
import re

RATINGS_SHA256 = "ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4"
DEV_SYSTEM = "RTR-10"
LABELS_REQUIRED = 1000
EXPECTED_SIZE = 18
FIELDS = ["source_row", "question", "answer", "human_rating", "nli_score"]


def read_ratings(text_stream):
    """Rows of ratings.csv; source_row is the 0-based data row, as in data/dev/rtr10.csv."""
    rows = []
    for i, row in enumerate(csv.DictReader(text_stream)):
        rows.append({"source_row": i, "system_name": row["system_name"], "question": row["question"],
                     "answer": row["answer"], "human_rating": row["human_rating"], "nli_score": row["nli_score"]})
    return rows


def label_counts(rows):
    counts = {}
    for r in rows:
        counts.setdefault(r["system_name"], 0)
        if r["human_rating"] in ("Y", "N"):
            counts[r["system_name"]] += 1
    return counts


def select(rows):
    """Every system with exactly 1,000 human labels except the development system, sorted by name."""
    return sorted(s for s, c in label_counts(rows).items() if c == LABELS_REQUIRED and s != DEV_SYSTEM)


def family(name):
    """Retriever and architecture family from Bohnet et al. (2022), Tables 2 and 3 and Section 4.3."""
    m = re.fullmatch(r"RTR-(\d+)", name)
    if m:
        i = int(m.group(1))
        return "RTR/" + ("BM25" if i <= 4 else "PT_GTR" if i <= 8 else "GTR")
    m = re.fullmatch(r"Post-(\d+)", name)
    if m:
        return "Post/" + ("BM25" if int(m.group(1)) <= 4 else "GTR")
    if "auto_ais" in name:
        return "AutoAIS-reranked"
    return name


def slice_name(name):
    return re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_").lower() + ".csv"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check_scores(rows, systems):
    """Every labeled row of a cohort system has an nli_score in [0, 1]; returns the problems found."""
    problems = []
    for r in rows:
        if r["system_name"] in systems and r["human_rating"] in ("Y", "N"):
            try:
                ok = 0.0 <= float(r["nli_score"]) <= 1.0
            except ValueError:
                ok = False
            if not ok:
                problems.append(f"{r['system_name']} row {r['source_row']}: nli_score {r['nli_score']!r}")
    return problems


def write_slices(rows, systems, out_dir):
    """One CSV per system in the format of data/dev/rtr10.csv, each opened in exclusive mode."""
    names = {s: slice_name(s) for s in systems}
    if len(set(names.values())) != len(names):
        raise ValueError("two systems map to the same slice file name")
    by_system = {s: [] for s in systems}
    for r in rows:
        if r["system_name"] in by_system:
            by_system[r["system_name"]].append(r)
    out = {}
    for s in systems:
        path = os.path.join(out_dir, names[s])
        with open(path, "x", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(by_system[s])
        labeled = sum(1 for r in by_system[s] if r["human_rating"] in ("Y", "N"))
        out[s] = {"file": names[s], "sha256": sha256(path), "rows": len(by_system[s]), "labeled": labeled, "family": family(s)}
    return out
