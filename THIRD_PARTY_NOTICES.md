# Third-party notices

Notices for the site and for the study code's dependencies. This package's own code is MIT (`LICENSE`).

## Design reference: Unslop

The website's visual review (`website/UNSLOP_REVIEW.md`) and the direction in `website/UI-SPEC.md` follow the Unslop checklist by Damir Sokolovsky (https://x.com/heydamir, https://heydamir.design/unslop), read at commit 620163e, licensed under Creative Commons Attribution 4.0 International (CC BY 4.0). No Unslop file is copied into this package; the review applies its list of signs to this site and names the signs it checked.

## Fonts shipped with the site

- Newsreader, Copyright 2020 The Newsreader Project Authors (https://github.com/productiontype/Newsreader), SIL Open Font License 1.1, bundled from the npm package `@fontsource-variable/newsreader` 5.3.0. License text: `website/public/licenses/newsreader/LICENSE` (copied into `website/dist/licenses/` by the build).
- Atkinson Hyperlegible Next, Copyright 2020-2024 The Atkinson Hyperlegible Next Project Authors (https://github.com/googlefonts/atkinson-hyperlegible-next), SIL Open Font License 1.1, bundled from the npm package `@fontsource/atkinson-hyperlegible-next` 5.3.0. License text: `website/public/licenses/atkinson-hyperlegible-next/LICENSE`.

## Build tools (not shipped in the site)

- Vite (MIT) and TypeScript (Apache License 2.0), installed under `website/node_modules` from `website/package-lock.json`. The built pages in `website/dist/` contain the site's own code and the fonts above.

## Data and reference code used by the study

- AttributedQA human ratings and AutoAIS scores (`ratings.zip`, https://github.com/google-research-datasets/Attributed-QA), Apache License 2.0; the repository README's citation block lists CC BY 4.0.
- ppi_py (https://github.com/aangelopoulos/ppi_py), MIT, "Copyright (c) 2023 Anastasios Angelopoulos", used through the `ppi-python` 0.2.3 wheel for the classical and PPI++ intervals.

## Python dependencies (installed from wheels, not copied)

`environment/uv.lock` pins every package below. Licenses are as recorded in each wheel's metadata on 1 Dec 2026.

- ppi-python 0.2.3: MIT (repository LICENSE, "Copyright (c) 2023 Anastasios Angelopoulos")
- numpy 2.5.5: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
- scipy 1.18.1: BSD
- pandas 3.1.2, statsmodels 0.15.0, scikit-learn 1.9.1, joblib 1.6.0, threadpoolctl 3.8.0, cloudpickle 3.1.3, python-dateutil 4.0.0: BSD-3-Clause
- numba 0.68.1, patsy 1.0.3: BSD
- llvmlite 0.50.0: BSD-2-Clause AND Apache-2.0 WITH LLVM-exception
- wrapt 2.5.2, Pygments 2.21.0: BSD-2-Clause
- packaging 26.4: Apache-2.0 OR BSD-2-Clause
- tzdata 2026.6: Apache-2.0
- typing_extensions 4.16.0: PSF-2.0
- pillow 13.0.0: MIT-CMU
- formulaic 1.2.2, interface_meta 2.0.1, narwhals 2.30.0, pytest 9.2.0, pluggy 1.7.0, iniconfig 2.3.1: MIT

## Code read but not copied

- GLIDE, commit c90f04de, Apache License 2.0: read as a second implementation of stratified PPI++. No file or excerpt is copied.
- hongfu001/OpenPPI has no license file, so nothing from it is used or copied.
