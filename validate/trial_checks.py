"""Structure and identity checks on the two raw trial files of a run."""
import numpy as np
from scipy.stats import norm

import common as C

Z = float(norm.ppf(1 - C.ALPHA / 2))


def expected_srs_keys(systems):
    return {(s, str(n)) for s in systems for n in C.N_GRID}


def expected_strat_keys(systems):
    return {(s, scheme, str(k), str(n)) for s in systems for scheme, k, n in C.strat_sets()}


def check_blocks(label, groups, order, want_keys):
    """Every draw set present once, as one contiguous block holding trials 0 to 2,999 in order."""
    dup = len(order) - len(set(order))
    missing = sorted(want_keys - set(groups))
    extra = sorted(set(groups) - want_keys)
    bad_seq = [k for k, g in groups.items() if not np.array_equal(g["trial"], np.arange(C.TRIALS))]
    rows = sum(len(g["trial"]) for g in groups.values())
    want_rows = len(want_keys) * C.TRIALS
    ok = dup == 0 and not missing and not extra and not bad_seq and rows == want_rows
    detail = (f"{rows} rows (expected {want_rows}), {len(groups)} draw sets, {dup} split blocks, "
              f"missing {missing[:3]}, extra {extra[:3]}, out-of-sequence {bad_seq[:3]}")
    return [(f"structure {label}: every draw set present with trials 0 to 2,999 in order", ok, detail)]


def check_srs_values(groups):
    out = []
    nonfinite = 0
    neg = 0
    ident_bad = 0
    for (system, n), g in groups.items():
        n = int(n)
        for arm in C.SRS_ARMS:
            est, half = g[f"{arm}_est"], g[f"{arm}_half"]
            nonfinite += int((~np.isfinite(est)).sum() + (~np.isfinite(half)).sum())
            neg += int((half < 0).sum())
        est, half = g["classical_est"], g["classical_half"]
        k = est * n
        want = Z * np.sqrt(est * (1 - est)) / np.sqrt(n)
        ident_bad += int((np.abs(k - np.round(k)) > 1e-9).sum())
        ident_bad += int((~np.isclose(half, want, rtol=1e-12, atol=1e-15)).sum())
    out.append(("values srs: every estimate and half-width finite, no negative half-width",
                nonfinite == 0 and neg == 0, f"{nonfinite} non-finite, {neg} negative"))
    out.append(("identity srs: classical estimate is a count over n and its half-width is z sqrt(p(1-p)/n)",
                ident_bad == 0, f"{ident_bad} rows break it"))
    return out


def welch_allowed(labeled):
    return min(labeled) >= 2


def check_strat_values(groups, allocations):
    """allocations: {(system, scheme, K, n): labeled list} from config.json, rebuilt and checked elsewhere."""
    nonfinite = neg = welch_bad = order_bad = zero_bad = 0
    for key, g in groups.items():
        system, scheme, k, n = key
        lab = allocations[(system, scheme, int(k), int(n))]
        for col in ("pub_est", "pub_half", "clip_est", "clip_half", "floor_half"):
            nonfinite += int((~np.isfinite(g[col])).sum())
        for col in ("pub_half", "clip_half", "floor_half"):
            neg += int((g[col] < 0).sum())
        w = g["welch_half"]
        filled = np.isfinite(w)
        if welch_allowed(lab):
            welch_bad += int((~filled).sum())
        else:
            welch_bad += int(filled.sum())
        order_bad += int((g["floor_half"] < g["pub_half"]).sum())
        order_bad += int((w[filled] < g["pub_half"][filled]).sum())
        singles = sum(1 for x in lab if x == 1)
        z = g["zero_strata"]
        zero_bad += int(((z < singles) | (z > int(k))).sum())
    return [("values strat: every published, clipped and floor value finite, no negative half-width",
             nonfinite == 0 and neg == 0, f"{nonfinite} non-finite, {neg} negative"),
            ("structure strat: the Welch column is filled exactly where every stratum has at least 2 labels",
             welch_bad == 0, f"{welch_bad} rows break it"),
            ("identity strat: floor and Welch half-widths never below the published one on the same row",
             order_bad == 0, f"{order_bad} rows break it"),
            ("identity strat: zero-variance strata count lies between the 1-label strata and K",
             zero_bad == 0, f"{zero_bad} rows break it")]


def check_repr(label, repr_bad):
    return [(f"format {label}: every stored float is the shortest repr of its value (exact round trip)",
             repr_bad == 0, f"{repr_bad} values are not")]
