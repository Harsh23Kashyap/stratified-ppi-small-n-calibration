# Environment

A uv project that only holds the locked dependencies; the study code lives in `src/` and `scripts/`.

## Set up on a fresh machine

1. Install uv 0.11 (0.11.31 was used) from its official release binary or a package manager, and Python 3.13. If no Python 3.13 is installed, uv can fetch its own build when `UV_PYTHON_DOWNLOADS` is not set to `never`.
2. From the package root, install exactly the locked wheels:

   ```
   uv sync --frozen --no-build --project environment
   ```

   This creates `environment/.venv`. `--frozen` uses `uv.lock` as is, and `--no-build` refuses any source distribution. gdown, which ppi-python lists only for a dataset downloader this study never calls, is overridden out of the install (see `pyproject.toml`).
3. Fetch the data and write the development slice:

   ```
   curl -L -o ratings.zip https://github.com/google-research-datasets/Attributed-QA/raw/main/ratings.zip
   shasum -a 256 ratings.zip   # must print ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4
   environment/.venv/bin/python scripts/extract_dev_slice.py --zip ratings.zip --out-dir data/dev
   ```

   The extractor checks the hash itself and refuses to overwrite an existing slice.
4. Run the tests from the package root (`pytest.ini` puts `src/` on the path):

   ```
   environment/.venv/bin/python -m pytest
   ```

## Running without network or credentials

On macOS the runs use

```
/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' /usr/bin/env -i HOME=/tmp PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 <command>
```

which denies all network access and starts from an empty environment. On Linux, `unshare -rn` with `env -i` does the same. The commands for each run are in `scripts/README.md`.

## Files

- `pyproject.toml`: direct requirements and the gdown override.
- `uv.lock`: every package with its wheel hashes.
- `.python-version`: 3.13.
