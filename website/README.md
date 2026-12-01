# Website

Static site for the study. It shows the paper half (what the paper set out to do, its method, our reproduction of its Figure 2) and our half (the extension on 18 AttributedQA systems and an explorer for each system). Every result sentence is a claim quoted from `../claims.json`.

## Build and check

```
npm ci
npm run build      # writes public/data.json from validated results, type-checks, builds dist/
npm run check      # compares every field of dist/data.json back to claims.json and results/
npm run preview    # serves dist/ on 127.0.0.1
```

`SITE_BASE` sets the base path at build time (default `./`, so relative paths work under any folder).

QA, from the toolkit: `cd ../../../toolkit/qa && node qa.mjs <package_dir>`. Its settings are in `qa.config.json`.

## Files

- `UI-SPEC.md`: the design written before the code. `palette.json`: every text and line colour pair, light and dark. `design-entry.json`: the registry entry. `UNSLOP_REVIEW.md`: the visual review against the Unslop signs.
- `build/project_data.py`: refuses to write `public/data.json` unless the validation passed, its input hashes match and the clean rerun matched. The explorer's values come from `per_system.json` and `cohort.json` and must each be a display value of their claim.
- `build/check_projection.py`: rebuilds that projection and compares it field by field.
- `src/main.ts`: page structure and the explorer. `src/site.css`: the design. `src/data.ts`, `src/prefs.ts`, `src/playback.ts`, `src/export.ts`, `src/base.css`: loading with Retry, storage-safe preferences, finite playback, the export with provenance, layout defaults.
- `claims-allow.txt`: the structural numbers that are not results (gauge step numbers, the paper's year and arXiv id, license versions).
- `public/licenses/`: the font licenses, shipped with the site.

## Export checker

The explorer downloads a JSON comparison of two systems (or one system and the mean of the 18). From the package root:

```
python3 tools/check_export.py <export.json>
python3 tools/check_export.py <export.json> --self-test
```

The first checks the data hash, the claim ids and every value against the results; the second also plants five errors and expects each to be rejected.
