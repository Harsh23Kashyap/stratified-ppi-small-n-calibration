import csv
import io

import numpy as np
import pytest

NAMES = ["LLM-as-retriever", "Post+auto_ais_reranking"] + [f"Post-{i}" for i in range(1, 9)] + [
    "RTR+auto_ais_reranking"] + [f"RTR-{i}" for i in range(1, 13)]
PARTIAL = {"RTR-1": 301, "RTR-3": 573, "RTR-5": 606, "RTR-7": 709}
COLUMNS = ["", "question", "answer", "passage", "nli_score", "human_rating", "auto_ais", "system_name", "attribution"]


def synthetic_ratings_text(seed=0, rows_per_system=1050):
    """A synthetic ratings.csv with the released file's columns, system names and label counts per system."""
    rng = np.random.default_rng(seed)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS)
    writer.writeheader()
    row = 0
    for name in NAMES:
        f = rng.beta(*rng.uniform(1, 4, size=2), size=rows_per_system)
        labeled = PARTIAL.get(name, 1000)
        for i in range(rows_per_system):
            rating = ("Y" if rng.random() < f[i] else "N") if i < labeled else "-"
            writer.writerow({"": row, "question": f"q{i}", "answer": f"a{i}", "passage": "p", "nli_score": f"{f[i]:.8f}",
                             "human_rating": rating, "auto_ais": "", "system_name": name, "attribution": ""})
            row += 1
    return buf.getvalue()


@pytest.fixture
def ratings_text():
    return synthetic_ratings_text
