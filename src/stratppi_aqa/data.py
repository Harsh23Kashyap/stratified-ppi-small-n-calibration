"""Load one system's rows from a slice written by scripts/extract_dev_slice.py."""
import csv

import numpy as np


def load_slice(path):
    """Return (y, f): y is 1.0 for a human 'Y', 0.0 for 'N' and NaN when unlabeled; f is the AutoAIS nli_score."""
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rating = row["human_rating"]
            y = 1.0 if rating == "Y" else 0.0 if rating == "N" else np.nan
            rows.append((int(row["source_row"]), y, float(row["nli_score"])))
    rows.sort()
    y = np.array([r[1] for r in rows])
    f = np.array([r[2] for r in rows])
    if not np.all((f >= 0.0) & (f <= 1.0)):
        raise ValueError("nli_score outside [0, 1]")
    return y, f


def pool_indices(y, extra_unlabeled, seed):
    """All labeled rows plus `extra_unlabeled` unlabeled rows chosen once by a seeded permutation (None keeps all)."""
    labeled = np.flatnonzero(~np.isnan(y))
    unlabeled = np.flatnonzero(np.isnan(y))
    if extra_unlabeled is not None:
        rng = np.random.Generator(np.random.PCG64(seed))
        unlabeled = np.sort(rng.permutation(unlabeled)[:extra_unlabeled])
    return np.sort(np.concatenate([labeled, unlabeled]))
