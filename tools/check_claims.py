"""Check claims.json against the files it cites.

Run from anywhere; paths are relative to the package root:

    python3 tools/check_claims.py              # checks claims.json
    python3 tools/check_claims.py other.json

A claim passes when its keys, label and placement are valid, every evidence file exists and every
JSON pointer or markdown heading in it resolves, the numbers in its text and its display_values are
the same set, every display value is reproduced by at least one check, every assertion holds, and
the checks listed under "label_checks" for each of its labels pass. The sha256 recorded under
"sources" must match each cited file, and CLAIMS.md must quote every claim text verbatim on a
"> " line and quote nothing else. Exit 0 only when every claim passes.
"""
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABELS = {
    "proposed", "unrun", "authored diagnostic", "released-output replay", "actual local execution",
    "locally frozen", "separately implemented local validation", "clean rerun", "fresh reproduced",
    "locally QA checked", "awaiting personal execution", "awaiting deployment",
}
PLACEMENTS = {"first-screen", "disclosure", "methods-and-limits"}
REQUIRED = ("id", "text", "label", "placement", "evidence", "display_values", "checks")
# The toolkit's site scan uses this pattern, so a number counts here exactly as it will on the page.
NUMBER = re.compile(r"(?<![\w.#-])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(%)?(?![\w-])")
ASSERTIONS = ("equals", "at_least", "below", "contains")
CHECK_ERRORS = (KeyError, IndexError, ValueError, TypeError, AttributeError)


def number_tokens(text):
    out = []
    for m in NUMBER.finditer(text):
        whole = m.group(1).replace(",", "")
        out.append(f"{whole}.{m.group(2)}" if m.group(2) else whole)
    return out


def normal(value):
    return str(value).replace(",", "")


def split_ref(ref):
    path, _, frag = ref.partition("#")
    return path, frag


def json_pointer(doc, pointer):
    if pointer == "":
        return doc
    if not pointer.startswith("/"):
        raise KeyError(f"JSON pointer must start with '/': {pointer!r}")
    node = doc
    for raw in pointer[1:].split("/"):
        part = raw.replace("~1", "/").replace("~0", "~")
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def markdown_section(text, heading):
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^(#+)\s*(.*?)\s*$", line)
        if m and m.group(2).lower() == heading.lower():
            level, body = len(m.group(1)), []
            for nxt in lines[i + 1:]:
                n = re.match(r"^(#+)\s", nxt)
                if n and len(n.group(1)) <= level:
                    break
                body.append(nxt)
            return "\n".join(body)
    raise KeyError(f"heading not found: {heading!r}")


class Sources:
    def __init__(self):
        self.cache = {}

    def load(self, path):
        if path not in self.cache:
            with open(os.path.join(ROOT, path), encoding="utf-8") as f:
                raw = f.read()
            self.cache[path] = json.loads(raw) if path.endswith(".json") else raw
        return self.cache[path]

    def resolve(self, ref):
        path, frag = split_ref(ref)
        doc = self.load(path)
        if path.endswith(".json"):
            return json_pointer(doc, frag)
        return markdown_section(doc, frag) if frag else doc


def aggregate(node, check):
    op = check.get("op")
    if op is None:
        return node
    if op == "len":
        return len(node)
    items = list(node.values()) if isinstance(node, dict) else list(node)
    for key, want in check.get("where", {}).items():
        allowed = want if isinstance(want, list) else [want]
        items = [it for it in items if it.get(key) in allowed]
    if op == "count":
        return len(items)
    values = [json_pointer(it, check.get("each", "")) for it in items]
    if check.get("flatten"):
        values = [v for sub in values for v in sub]
    if op == "abs_max":
        return max(abs(v) for v in values)
    if op in ("min", "max", "sum"):
        return {"min": min, "max": max, "sum": sum}[op](values)
    raise ValueError(f"unknown op {op!r}")


def render(number, check):
    if isinstance(number, bool) or not isinstance(number, (int, float)):
        raise TypeError(f"expected a number, got {number!r}")
    v = number * check.get("scale", 1)
    digits = check.get("digits")
    if digits is None:
        return str(int(v)) if float(v).is_integer() else repr(v)
    return f"{v:.{digits}f}"


def run_check(src, check):
    got = aggregate(src.resolve(check["source"]), check)
    if "value" in check:
        want = normal(check["value"])
        if isinstance(got, str):
            match = check.get("match", check["value"])
            if match not in got:
                return False, f"{check['source']}: {match!r} not found"
            if "digits" in check or "scale" in check:
                shown = [render(float(t), check) for t in number_tokens(match)]
            else:
                shown = number_tokens(match)
            return want in shown, f"{check['source']}: {match!r} gives {shown}, want {want}"
        shown = render(got, check)
        return shown == want, f"{check['source']}: {got!r} renders as {shown}, want {want}"
    kind = [k for k in ASSERTIONS if k in check]
    if len(kind) != 1:
        return False, f"{check['source']}: a check needs a value or exactly one of {ASSERTIONS}"
    k = kind[0]
    ok = {
        "equals": lambda: got == check["equals"],
        "at_least": lambda: got >= check["at_least"],
        "below": lambda: got < check["below"],
        "contains": lambda: check["contains"] in got,
    }[k]()
    return ok, f"{check['source']}: {k} {check[k]!r} against {str(got)[:120]!r}"


def sha256(path):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, path), "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def safe_check(src, chk):
    try:
        return run_check(src, chk)
    except CHECK_ERRORS as e:
        return False, f"{chk.get('source')}: {e}"


def quoted_in_claims_md():
    with open(os.path.join(ROOT, "CLAIMS.md"), encoding="utf-8") as f:
        return {line[2:].strip() for line in f.read().splitlines() if line.startswith("> ")}


def check_claim(claim, src, recorded, label_failures, quoted):
    problems = [f"lacks {k}" for k in REQUIRED if k not in claim]
    if problems:
        return problems, 0
    if claim["text"] not in quoted:
        problems.append("text is not quoted verbatim in CLAIMS.md")
    labels = [part.strip() for part in claim["label"].split(";")]
    bad = [p for p in labels if p not in LABELS]
    if bad:
        problems.append(f"unknown evidence label {bad}")
    for label in labels:
        problems += [f"label check for {label!r} failed: {d}" for d in label_failures.get(label, [])]
    if claim["placement"] not in PLACEMENTS:
        problems.append(f"unknown placement {claim['placement']!r}")
    files = set()
    for ref in claim["evidence"]:
        path, _ = split_ref(ref)
        if not os.path.exists(os.path.join(ROOT, path)):
            problems.append(f"evidence file missing: {path}")
            continue
        files.add(path)
        if path not in recorded:
            problems.append(f"no recorded sha256 for {path}")
        try:
            src.resolve(ref)
        except CHECK_ERRORS as e:
            problems.append(f"evidence {ref} does not resolve: {e}")
    shown = set()
    for v in claim["display_values"]:
        if number_tokens(str(v)) != [normal(v)]:
            problems.append(f"display value {v!r} is not one number")
        shown.add(normal(v))
    in_text = set(number_tokens(claim["text"]))
    if in_text - shown:
        problems.append(f"numbers in the text without a display value: {sorted(in_text - shown)}")
    if shown - in_text:
        problems.append(f"display values not in the text: {sorted(shown - in_text)}")
    covered = set()
    for chk in claim["checks"]:
        path, _ = split_ref(chk["source"])
        if path not in files:
            problems.append(f"check source {path} is not listed in evidence")
            continue
        ok, detail = safe_check(src, chk)
        if not ok:
            problems.append(f"check failed: {detail}")
        elif "value" in chk:
            covered.add(normal(chk["value"]))
    if shown - covered:
        problems.append(f"display values with no passing check: {sorted(shown - covered)}")
    return problems, len(claim["checks"])


def check_document(doc):
    """Return (report lines, failing count, claim count, check count) for a loaded claims.json."""
    lines, failed, checks = [], 0, 0
    recorded = doc.get("sources", {})
    for rel, digest in sorted(recorded.items()):
        if not os.path.exists(os.path.join(ROOT, rel)):
            lines.append(f"sources: {rel} is missing")
            failed += 1
        elif sha256(rel) != digest:
            lines.append(f"sources: {rel} sha256 differs from the recorded {digest[:12]}")
            failed += 1
    src, seen = Sources(), set()
    label_failures = {}
    for label, label_checks in doc.get("label_checks", {}).items():
        for chk in label_checks:
            path, _ = split_ref(chk["source"])
            ok, detail = (False, f"no recorded sha256 for {path}") if path not in recorded else safe_check(src, chk)
            if not ok:
                label_failures.setdefault(label, []).append(detail)
            checks += 1
    quoted = quoted_in_claims_md()
    for claim in doc.get("claims", []):
        cid = claim.get("id", "?")
        problems, n = check_claim(claim, src, recorded, label_failures, quoted)
        if cid in seen:
            problems.append("duplicate id")
        seen.add(cid)
        checks += n
        if problems:
            failed += 1
            lines += [f"{cid}: {p}" for p in problems]
    for extra in sorted(quoted - {c.get("text") for c in doc.get("claims", [])}):
        lines.append(f"CLAIMS.md quotes a sentence that is not in claims.json: {extra[:80]!r}")
        failed += 1
    return lines, failed, len(doc.get("claims", [])), checks


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "claims.json"
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        doc = json.load(f)
    lines, failed, total, checks = check_document(doc)
    for line in lines:
        print(line)
    print(f"{total} claims, {checks} checks, {failed} failing")
    return 1 if failed or not total else 0


if __name__ == "__main__":
    sys.exit(main())
