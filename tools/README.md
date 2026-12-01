# tools

`check_claims.py` checks `claims.json` against the files it cites. For each claim it resolves every evidence pointer, recomputes every displayed number from its source (with the rounding stated in the check), runs the word-level assertions, and confirms that the numbers in the text and the `display_values` are the same set, so the toolkit's site scan will find each one. It also runs the checks behind each evidence label, compares every cited file with the sha256 recorded under `sources`, and requires CLAIMS.md to quote each claim text verbatim. It uses the Python standard library only and imports no study code.

```
python3 tools/check_claims.py
PYTHONDONTWRITEBYTECODE=1 environment/.venv/bin/python -m pytest tools/test_check_claims.py
```

The first command exits 0 only when every claim passes. The second plants 13 kinds of error in copies of `claims.json` (a changed number, an unlisted number, an unknown label, a pointer or heading that does not resolve, a false assertion, a failing label check, a changed source hash, a duplicate id, a text out of step with CLAIMS.md and others) and checks that each one is rejected. It is outside the sealed suite in `tests/`.

If a cited file changes on purpose, re-check the claims that cite it, then update its sha256 under `sources`.

`add_site_claims.py` writes the claims the website added in stage 14: C41 to C43 describe the paper from GAP.md and the sealed design, and C44 to C61 give each of the 18 cohort systems at 50 labels for the explorer, from `per_system.json` and the per-system gaps in `cohort.json`. Rerunning it replaces those ids in `claims.json` and their section in CLAIMS.md, so the files never hold two copies. Run `check_claims.py` after it.

`check_export.py` checks a comparison downloaded from the site's explorer: the data hash against `website/dist/data.json` (or `website/public/data.json`), the claim ids against `claims.json`, and every value against `per_system.json` and `cohort.json`. With `--self-test` it also plants five errors (a changed value, a stale data hash, an unknown claim id, the claim of another system, a system outside the cohort) and expects each to be rejected. Standard library only.

```
python3 tools/check_export.py <export.json> --self-test
```
