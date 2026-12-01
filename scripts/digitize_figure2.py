"""Read the published AttributedQA curves off the Figure 2 raster of arXiv 2406.04291v2.

The input is the AttributedQA row cropped from the figure's embedded raster (rows 939 to 1822
of the 3809 x 2763 image). Axis positions come from the tick marks found in the raster, the
curves from pixels of the exact matplotlib line colours, and the legend boxes are masked.
Each value is a local linear fit of the line's centre over a few pixel columns around n.
"""
import argparse
import hashlib
import json
import sys

import numpy as np
from PIL import Image

N_GRID = list(range(50, 526, 25))
COLOURS = {"ppi++": (255, 127, 14), "stratppi_prop": (44, 160, 44), "stratppi_heur": (214, 39, 40), "classical": (31, 119, 180)}

# Pixel calibration of the crop, measured from its frame lines and tick marks.
PANELS = {
    "width": {
        "frame_x": (290, 1320), "inner_x": (296, 1315), "inner_y": (57, 742),
        "xticks": {100: 400.0, 200: 616.0, 300: 832.0, 400: 1048.0, 500: 1264.0},
        "yticks": {0.25: 146.0, 0.20: 290.0, 0.15: 434.0, 0.10: 578.0, 0.05: 721.0},
        "legend": (778, 1296, 74, 362),
        "series": ["classical", "ppi++", "stratppi_prop", "stratppi_heur"],
    },
    "reduction": {
        "frame_x": (1521, 2550), "inner_x": (1527, 2545), "inner_y": (57, 742),
        "xticks": {100: 1631.0, 200: 1847.0, 300: 2063.0, 400: 2279.0, 500: 2494.0},
        "yticks": {50: 69.0, 40: 245.0, 30: 421.0, 20: 596.0},
        "legend": (2009, 2527, 74, 294),
        "series": ["ppi++", "stratppi_prop", "stratppi_heur"],
    },
}


def linear_map(ticks):
    values = np.array(list(ticks.keys()), dtype=float)
    pixels = np.array(list(ticks.values()), dtype=float)
    slope, intercept = np.polyfit(pixels, values, 1)
    residual = float(np.max(np.abs(slope * pixels + intercept - values)))
    return slope, intercept, residual


def line_mask(img, colour, panel):
    x0, x1 = panel["inner_x"]
    y0, y1 = panel["inner_y"]
    dist = np.sqrt(((img.astype(float) - np.array(colour)) ** 2).sum(axis=2))
    mask = dist < 30
    keep = np.zeros_like(mask)
    keep[y0:y1 + 1, x0:x1 + 1] = True
    lx0, lx1, ly0, ly1 = panel["legend"]
    keep[ly0:ly1 + 1, lx0:lx1 + 1] = False
    return mask & keep


def read_value(mask, x_target, panel, half_window=10):
    x0, x1 = panel["inner_x"]
    for hw in (half_window, 2 * half_window, 3 * half_window):
        lo, hi = max(x0, int(round(x_target - hw))), min(x1, int(round(x_target + hw)))
        if x_target - hw < x0:
            hi = min(x1, x0 + 2 * hw)
        if x_target + hw > x1:
            lo = max(x0, x1 - 2 * hw)
        xs, ys = [], []
        for x in range(lo, hi + 1):
            rows = np.where(mask[:, x])[0]
            if rows.size:
                xs.append(x)
                ys.append(float(np.median(rows)))
        if len(xs) >= 4 and (max(xs) - min(xs)) >= hw:
            slope, intercept = np.polyfit(xs, ys, 1)
            return slope * x_target + intercept, {"columns": len(xs), "window": [lo, hi]}
    return None, {"columns": 0, "window": None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default="private/figures/figure2-attributedqa-row.png")
    ap.add_argument("--full-image", default="private/figures/figure2.png")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    img = np.asarray(Image.open(args.image).convert("RGB")).astype(np.int16)
    full = np.asarray(Image.open(args.full_image).convert("RGB")).astype(np.int16)
    if not np.array_equal(full[939:939 + img.shape[0]], img):
        sys.exit("the crop is not rows 939 onward of the full Figure 2 raster")

    record = {
        "source": "arXiv 2406.04291v2, Figure 2, AttributedQA row (embedded raster)",
        "image": args.image,
        "image_sha256": hashlib.sha256(open(args.image, "rb").read()).hexdigest(),
        "full_image": args.full_image,
        "full_image_sha256": hashlib.sha256(open(args.full_image, "rb").read()).hexdigest(),
        "crop_rows_in_full_image": [939, 939 + img.shape[0] - 1],
        "method": "exact line colour within RGB distance 30, legend masked, median row per column, linear fit over a window of about 21 columns (widened to 41 or 61 when a dash gap leaves too few columns)",
        "panels": {},
    }
    for pname, panel in PANELS.items():
        xs, xi, xres = linear_map(panel["xticks"])
        ys, yi, yres = linear_map(panel["yticks"])
        px_per_n = 1.0 / xs
        entry = {"x_tick_fit_max_residual": xres, "y_tick_fit_max_residual": yres,
                 "pixels_per_n": px_per_n, "pixels_per_y_unit": 1.0 / abs(ys), "series": {}}
        for series in panel["series"]:
            mask = line_mask(img, COLOURS[series], panel)
            values = {}
            for n in N_GRID:
                x_target = (n - xi) / xs
                y_px, info = read_value(mask, x_target, panel)
                values[str(n)] = None if y_px is None else round(float(ys * y_px + yi), 4)
            entry["series"][series] = values
        record["panels"][pname] = entry

    with open(args.out, "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({p: record["panels"][p]["series"] for p in record["panels"]}, indent=1))


if __name__ == "__main__":
    main()
