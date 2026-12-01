"""Readers, hashes and the fixed design of PROTOCOL.md, restated for the separate validation.

Nothing here is imported from the study code. Every constant below is copied from PROTOCOL.md
(Evaluation cohort, Methods, Seeds) or from the header of a raw output file.
"""
import csv
import gzip
import hashlib
import io
import json
import os
import zipfile

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP_REL = "../../cache/attributed-qa/ratings.zip"
ZIP_SHA256 = "ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4"
PROTOCOL_SHA256 = "9da0baae4e14d97f30d53b4a9ed71d3e32464bc7492bc3a92c06be8291ce728f"
SEAL_SHA256 = "8630da626dfdeb259213fb77bcca46347c96c3f7a61178c7400257de8cbc7dbe"
DEV_SLICE_SHA256 = "e91b4976f0324c464c0879eb2537c0bb5003de0461798043d09cb9e1965021ce"

DEV_SYSTEM = "RTR-10"
COHORT = [
    "LLM-as-retriever", "Post+auto_ais_reranking", "Post-1", "Post-2", "Post-3", "Post-4", "Post-5",
    "Post-6", "Post-7", "Post-8", "RTR+auto_ais_reranking", "RTR-2", "RTR-4", "RTR-6", "RTR-8",
    "RTR-9", "RTR-11", "RTR-12",
]
PARTIAL_SYSTEMS = {"RTR-1": 301, "RTR-3": 573, "RTR-5": 606, "RTR-7": 709}

# Families of PROTOCOL.md, Evaluation cohort (Bohnet et al., Tables 2 and 3, Section 4.3).
FAMILY_MEMBERS = {
    "RTR/BM25": ["RTR-2", "RTR-4"],
    "RTR/PT_GTR": ["RTR-6", "RTR-8"],
    "RTR/GTR": ["RTR-9", "RTR-11", "RTR-12"],
    "Post/BM25": ["Post-1", "Post-2", "Post-3", "Post-4"],
    "Post/GTR": ["Post-5", "Post-6", "Post-7", "Post-8"],
    "AutoAIS-reranked": ["Post+auto_ais_reranking", "RTR+auto_ais_reranking"],
    "LLM-as-retriever": ["LLM-as-retriever"],
}
FAMILY_OF = {s: fam for fam, members in FAMILY_MEMBERS.items() for s in members}

N_GRID = [50, 75, 100, 150, 200, 300, 500]
TRIALS = 3000
UNLABELED_TOTAL = 3000
ALPHA = 0.05
SEED = 4291
K_MAIN = 10
K_SWEEP = [2, 5, 10, 20]
K_SWEEP_N = 100
K_ALL = [2, 5, 7, 10, 20]


def k_cap(n):
    return min(10, n // 10)


def strat_sets():
    """The 21 stratified draw sets per system (PROTOCOL.md, Grid and fixed parameters)."""
    sets = [("proportional", K_MAIN, n) for n in N_GRID]
    sets += [("proportional", 5, 50), ("proportional", 7, 75)]
    sets += [("proportional", k, K_SWEEP_N) for k in (2, 5, 20)]
    sets += [("heuristic", K_MAIN, n) for n in N_GRID]
    sets += [("heuristic", 5, 50), ("heuristic", 7, 75)]
    return sets


# Arm codes of PROTOCOL.md, Seeds.
ARMS = ["classical", "ppipp", "strat_prop", "strat_prop_clip", "strat_prop_welch", "strat_prop_floor",
        "strat_heur", "strat_heur_clip", "strat_heur_welch", "strat_heur_floor"]
SRS_ARMS = ["classical", "ppipp"]
STRAT_ARM_COLUMNS = {"": ("pub_est", "pub_half"), "_clip": ("clip_est", "clip_half"),
                     "_welch": ("pub_est", "welch_half"), "_floor": ("pub_est", "floor_half")}
SCHEME_PREFIX = {"proportional": "strat_prop", "heuristic": "strat_heur"}

SRS_HEADER = ["system", "n", "trial", "classical_est", "classical_half", "ppipp_est", "ppipp_half"]
STRAT_HEADER = ["system", "scheme", "K", "n", "trial", "pub_est", "pub_half", "clip_est", "clip_half",
                "welch_half", "floor_half", "zero_strata"]
SLICE_HEADER = ["source_row", "question", "answer", "human_rating", "nli_score"]


def path(rel):
    return os.path.normpath(os.path.join(PKG, rel))


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(rel_or_abs):
    p = rel_or_abs if os.path.isabs(rel_or_abs) else path(rel_or_abs)
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def read_bytes(rel):
    with open(path(rel), "rb") as f:
        return f.read()


def load_json(rel):
    with open(path(rel), encoding="utf-8") as f:
        return json.load(f)


def load_receipt(rel):
    with gzip.open(path(rel), "rt", encoding="utf-8") as f:
        return json.load(f)


def read_zip_rows(zip_bytes):
    """All rows of ratings.csv as dicts of strings, in file order."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        names = z.namelist()
        with z.open("ratings.csv") as f:
            reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8", newline=""))
            header = next(reader)
            rows = [dict(zip(header, r)) for r in reader]
    return names, header, rows


def parse_slice(data):
    """A slice CSV (bytes) as its header and a list of row lists of strings."""
    reader = csv.reader(io.StringIO(data.decode("utf-8"), newline=""))
    header = next(reader)
    return header, [r for r in reader]


def population(slice_rows):
    """Labels (1 for Y, 0 for N) and nli scores of the labeled rows, in slice order."""
    y, f = [], []
    for r in slice_rows:
        rating = r[3]
        if rating in ("Y", "N"):
            y.append(1.0 if rating == "Y" else 0.0)
            f.append(float(r[4]))
    return np.array(y), np.array(f)


def iter_trial_groups(gz_bytes, key_len):
    """Yield (key, header, trial strings, column strings) for each contiguous block of one draw set.

    key_len is the number of leading columns that name the draw set (2 for simple random draws,
    4 for stratified ones). The trial column follows the key.
    """
    text = gzip.decompress(gz_bytes).decode("utf-8")
    reader = csv.reader(io.StringIO(text, newline=""))
    header = next(reader)
    width = len(header)
    key, trials, cols = None, [], [[] for _ in range(width - key_len - 1)]
    for row in reader:
        if len(row) != width:
            raise ValueError(f"row with {len(row)} fields, expected {width}")
        k = tuple(row[:key_len])
        if k != key:
            if key is not None:
                yield key, header, trials, cols
            key, trials, cols = k, [], [[] for _ in range(width - key_len - 1)]
        trials.append(row[key_len])
        for i, v in enumerate(row[key_len + 1:]):
            cols[i].append(v)
    if key is not None:
        yield key, header, trials, cols


INT_COLUMNS = {"zero_strata"}


def to_float(values):
    return np.array([float(v) if v != "" else np.nan for v in values])


def load_trials(gz_bytes, key_len):
    """Draw sets as {key: {"trial": int array, column: array}} plus the order of blocks.

    A key that appears in two separate blocks is kept as a duplicate in `order`, so that a
    structure check can see it. `repr_bad` counts stored floats that are not the shortest repr
    of their own value, which PROTOCOL.md says they are.
    """
    groups, order, header, repr_bad = {}, [], None, 0
    for key, header, trials, cols in iter_trial_groups(gz_bytes, key_len):
        order.append(key)
        names = header[key_len + 1:]
        block = {"trial": np.array([int(t) for t in trials])}
        for name, vals in zip(names, cols):
            if name in INT_COLUMNS:
                block[name] = np.array([int(v) for v in vals])
                continue
            arr = to_float(vals)
            block[name] = arr
            repr_bad += sum(1 for v, x in zip(vals, arr) if v != "" and repr(float(x)) != v)
        if key in groups:
            groups[key] = {c: np.concatenate([groups[key][c], block[c]]) for c in block}
        else:
            groups[key] = block
    return header, groups, order, repr_bad
