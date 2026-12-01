"""Planted failures for tools/check_claims.py. Each edit to a copy of claims.json must be rejected.

    PYTHONDONTWRITEBYTECODE=1 environment/.venv/bin/python -m pytest tools/test_check_claims.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_claims as cc  # noqa: E402


def shipped():
    with open(os.path.join(cc.ROOT, "claims.json"), encoding="utf-8") as f:
        return json.load(f)


def report(doc):
    lines, failed, _, _ = cc.check_document(doc)
    return lines, failed


def failing_ids(doc):
    lines, _ = report(doc)
    return {line.split(":", 1)[0] for line in lines}


def claim(doc, cid):
    return next(c for c in doc["claims"] if c["id"] == cid)


def test_shipped_claims_pass():
    lines, failed, total, checks = cc.check_document(shipped())
    assert failed == 0, lines
    assert total == 61 and checks > total


def test_changed_number_is_rejected():
    doc = shipped()
    c = claim(doc, "C5")
    c["text"] = c["text"].replace("0.214", "0.215")
    c["display_values"] = ["0.215" if v == "0.214" else v for v in c["display_values"]]
    for chk in c["checks"]:
        if chk.get("value") == "0.214":
            chk["value"] = "0.215"
    lines, _ = report(doc)
    assert any(line.startswith("C5: check failed") for line in lines)


def test_number_in_text_without_display_value_is_rejected():
    doc = shipped()
    claim(doc, "C3")["text"] += " It used 7 strata."
    lines, _ = report(doc)
    assert any(line.startswith("C3: numbers in the text without a display value") for line in lines)


def test_display_value_missing_from_text_is_rejected():
    doc = shipped()
    claim(doc, "C3")["display_values"].append("99")
    assert failing_ids(doc) == {"C3"}


def test_display_value_without_a_check_is_rejected():
    doc = shipped()
    c = claim(doc, "C3")
    c["checks"] = [chk for chk in c["checks"] if chk.get("value") != "13.1"]
    assert failing_ids(doc) == {"C3"}


def test_unknown_label_is_rejected():
    doc = shipped()
    claim(doc, "C2")["label"] = "verified"
    assert failing_ids(doc) == {"C2"}


def test_unresolvable_pointer_is_rejected():
    doc = shipped()
    claim(doc, "C2")["evidence"].append("results/extension/analysis-001/cohort.json#/no_such_key")
    assert failing_ids(doc) == {"C2"}


def test_missing_markdown_heading_is_rejected():
    doc = shipped()
    claim(doc, "C1")["evidence"].append("PROTOCOL.md#No such heading")
    assert failing_ids(doc) == {"C1"}


def test_false_assertion_is_rejected():
    doc = shipped()
    for chk in claim(doc, "C12")["checks"]:
        if chk["source"].endswith("/gap_by_n/300/classification"):
            chk["equals"] = "tie"
    assert failing_ids(doc) == {"C12"}


def test_check_source_outside_evidence_is_rejected():
    doc = shipped()
    c = claim(doc, "C3")
    c["evidence"] = [e for e in c["evidence"] if not e.startswith("results/extension/run-001/config.json")]
    assert failing_ids(doc) == {"C3"}


def test_failing_label_check_rejects_every_claim_with_that_label():
    doc = shipped()
    doc["label_checks"]["clean rerun"][1]["equals"] = False
    with_label = {c["id"] for c in doc["claims"] if "clean rerun" in c["label"]}
    assert len(with_label) > 1 and failing_ids(doc) == with_label


def test_changed_source_hash_is_rejected():
    doc = shipped()
    doc["sources"]["GAP.md"] = "0" * 64
    assert failing_ids(doc) == {"sources"}


def test_duplicate_id_is_rejected():
    doc = shipped()
    claim(doc, "C4")["id"] = "C3"
    assert failing_ids(doc) == {"C3"}


def test_text_out_of_step_with_claims_md_is_rejected():
    doc = shipped()
    c = claim(doc, "C40")
    c["text"] = c["text"].replace("separate context", "independent context")
    lines, failed = report(doc)
    assert failed == 2
    assert any(line.startswith("C40: text is not quoted verbatim") for line in lines)
    assert any(line.startswith("CLAIMS.md quotes a sentence") for line in lines)
