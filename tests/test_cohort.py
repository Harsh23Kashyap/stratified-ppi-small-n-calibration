import io
import os

import numpy as np
import pytest

from stratppi_aqa import cohort, data


def test_rule_selects_the_18_complete_systems_without_rtr10(ratings_text):
    rows = cohort.read_ratings(io.StringIO(ratings_text()))
    counts = cohort.label_counts(rows)
    chosen = cohort.select(rows)
    assert len(chosen) == cohort.EXPECTED_SIZE
    assert chosen == sorted(chosen)
    assert "RTR-10" not in chosen
    assert all(counts[s] == 1000 for s in chosen)
    assert sorted(s for s, c in counts.items() if c < 1000) == ["RTR-1", "RTR-3", "RTR-5", "RTR-7"]
    assert rows[0]["source_row"] == 0 and rows[-1]["source_row"] == len(rows) - 1


def test_families(ratings_text):
    expected = {"RTR-2": "RTR/BM25", "RTR-4": "RTR/BM25", "RTR-6": "RTR/PT_GTR", "RTR-8": "RTR/PT_GTR", "RTR-9": "RTR/GTR",
                "RTR-10": "RTR/GTR", "RTR-12": "RTR/GTR", "Post-1": "Post/BM25", "Post-4": "Post/BM25", "Post-5": "Post/GTR",
                "Post-8": "Post/GTR", "Post+auto_ais_reranking": "AutoAIS-reranked", "RTR+auto_ais_reranking": "AutoAIS-reranked",
                "LLM-as-retriever": "LLM-as-retriever"}
    for name, fam in expected.items():
        assert cohort.family(name) == fam
    rows = cohort.read_ratings(io.StringIO(ratings_text()))
    assert len({cohort.family(s) for s in cohort.select(rows)}) == 7


def test_slices_load_and_are_write_once(tmp_path, ratings_text):
    rows = cohort.read_ratings(io.StringIO(ratings_text()))
    chosen = cohort.select(rows)
    out = cohort.write_slices(rows, chosen, str(tmp_path))
    assert len({rec["file"] for rec in out.values()}) == len(chosen)
    for rec in out.values():
        path = os.path.join(tmp_path, rec["file"])
        y, _ = data.load_slice(path)
        assert int(np.sum(~np.isnan(y))) == rec["labeled"] == 1000
        assert len(y) == rec["rows"] and rec["sha256"] == cohort.sha256(path)
    with pytest.raises(FileExistsError):
        cohort.write_slices(rows, chosen[:1], str(tmp_path))


def test_unusable_scores_are_reported(ratings_text):
    rows = cohort.read_ratings(io.StringIO(ratings_text()))
    chosen = set(cohort.select(rows))
    assert cohort.check_scores(rows, chosen) == []
    target = next(r for r in rows if r["system_name"] == "Post-2" and r["human_rating"] in ("Y", "N"))
    target["nli_score"] = ""
    assert len(cohort.check_scores(rows, chosen)) == 1
