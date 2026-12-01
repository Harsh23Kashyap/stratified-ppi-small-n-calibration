"""Compare the validator's own values with the producer's per_system.json and cohort.json.

Tolerances, fixed before the first comparison:
- deterministic floats: relative 1e-9 with an absolute floor of 1e-12;
- coverage: the count of covered trials must be equal;
- counts, booleans, labels and names: equal;
- bootstrap standard errors and anything built from them: within 15 percent relative (PROTOCOL.md);
- family bootstrap interval: each endpoint within 0.002 of the validator's own bootstrap;
- remedy share intervals (bootstrap over systems): each endpoint within 0.01;
- p-values: relative 1e-6, or both below 1e-12.
"""
import common as C
import recompute as RC

REL = 1e-9
ABS = 1e-12
BOOT_REL = 0.15
FAMILY_ABS = 0.002
SHARE_ABS = 0.01


def close(a, b, rel=REL, abs_=ABS):
    return a is not None and b is not None and abs(a - b) <= max(abs_, rel * max(abs(a), abs(b)))


def p_close(a, b):
    return (a < 1e-12 and b < 1e-12) or close(a, b, rel=1e-6, abs_=0.0)


def arm_key(name):
    """'ppi++|K=-|n=50' -> ('ppipp', 0, 50)."""
    arm, k, n = name.split("|")
    arm = "ppipp" if arm == "ppi++" else arm
    k = 0 if k == "K=-" else int(k[2:])
    return arm, k, int(n[2:])


class Tally:
    def __init__(self):
        self.compared = 0
        self.bad = []

    def eq(self, where, ok, mine=None, theirs=None):
        self.compared += 1
        if not ok:
            self.bad.append(f"{where}: validator {mine!r}, producer {theirs!r}")


def compare_arm(t, where, m, v):
    """One arm of one system against the validator's view of the same arm."""
    if v is None:
        t.eq(where, False, None, "present")
        return
    t.eq(where + ".trials", m["trials"] == v["trials"], v["trials"], m["trials"])
    t.eq(where + ".coverage", round(m["coverage"] * C.TRIALS) == v["covered"] and close(m["coverage"], v["coverage"]),
         v["coverage"], m["coverage"])
    t.eq(where + ".coverage_mc_se", close(m["coverage_mc_se"], v["coverage_se"]), v["coverage_se"], m["coverage_mc_se"])
    for f, g in (("mean_width", "mean_width"), ("rmse", "rmse"), ("bias", "bias"), ("calibration_ratio", "ratio"),
                 ("sd_estimate", "sd")):
        t.eq(f"{where}.{f}", close(m[f], v[g]), v[g], m[f])
    t.eq(where + ".true_variance_coverage", round(m["true_variance_coverage"] * C.TRIALS) == v["tv_covered"],
         v["tv_coverage"], m["true_variance_coverage"])
    t.eq(where + ".calibration_ratio_boot_se", close(m["calibration_ratio_boot_se"], v["ratio_se_boot"], rel=BOOT_REL, abs_=0),
         v["ratio_se_boot"], m["calibration_ratio_boot_se"])
    if "mean_zero_strata" in m or "zero_strata_mean" in v:
        t.eq(where + ".mean_zero_strata", close(m.get("mean_zero_strata"), v.get("zero_strata_mean")),
             v.get("zero_strata_mean"), m.get("mean_zero_strata"))


def detect_conventions(raw, prod):
    """Which constant (literal 1.96 or z) and which sd divisor the producer's numbers follow, arm by arm."""
    counts = {}
    for s, rec in prod.items():
        for name, m in rec["arms"].items():
            r = raw[s].get(arm_key(name))
            if r is None:
                continue
            consts = [c for c, val in RC.CONSTANTS.items() if close(m["calibration_ratio"], r["ratio_unit"] / val)]
            ddofs = [d for d in (0, 1) if close(m["sd_estimate"], r["sd"][d])]
            key = (consts[0] if len(consts) == 1 else "none", ddofs[0] if len(ddofs) == 1 else "none")
            counts[key] = counts.get(key, 0) + 1
    return counts


def compare_per_system(mine, prod, truth, disc):
    """mine: {system: {(arm, K, n): metrics}}; prod: per_system.json."""
    t = Tally()
    t.eq("systems", sorted(prod) == sorted([C.DEV_SYSTEM] + C.COHORT), sorted(prod))
    for s, rec in prod.items():
        t.eq(f"{s}.truth", rec.get("truth") == truth.get(s), truth.get(s), rec.get("truth"))
        role = "development" if s == C.DEV_SYSTEM else "cohort"
        t.eq(f"{s}.role", rec.get("role") == role, role, rec.get("role"))
        if s != C.DEV_SYSTEM:
            t.eq(f"{s}.family", rec.get("family") == C.FAMILY_OF.get(s), C.FAMILY_OF.get(s), rec.get("family"))
        defined = {k for k, m in mine[s].items() if m is not None}
        theirs = {arm_key(name) for name in rec["arms"]}
        t.eq(f"{s}.arm set", theirs == defined, len(defined), len(theirs))
        for name, m in rec["arms"].items():
            compare_arm(t, f"{s}.{name}", m, mine[s].get(arm_key(name)))
        mine_pairs = {(k[1], k[2], k[3], k[4]) for k in disc if k[0] == s}
        their_pairs = set()
        for name, m in rec.get("paired", {}).items():
            other_name, rest = name.split(" vs ")
            pub_arm, k, n = arm_key(rest)
            scheme = "proportional" if pub_arm == "strat_prop" else "heuristic"
            suffix = other_name[len(pub_arm):]
            key = (s, scheme, k, n, suffix)
            their_pairs.add((scheme, k, n, suffix))
            v = disc.get(key)
            where = f"{s}.paired.{name}"
            if v is None:
                t.eq(where, False, None, "present")
                continue
            t.eq(where + ".remedy_only", m["remedy_only"] == v["other_only"], v["other_only"], m["remedy_only"])
            t.eq(where + ".published_only", m["published_only"] == v["published_only"], v["published_only"], m["published_only"])
            t.eq(where + ".p_mcnemar", p_close(m["p_mcnemar"], v["p_exact"]), v["p_exact"], m["p_mcnemar"])
            t.eq(where + ".below_floor", m["below_floor"] == v["below_floor"], v["below_floor"], m["below_floor"])
        t.eq(f"{s}.paired set", their_pairs == mine_pairs, len(mine_pairs), len(their_pairs))
    return t


def compare_interval(t, where, mine, theirs, tol=ABS, rel=REL):
    ok = theirs is not None and len(theirs) == 2 and all(close(a, b, rel=rel, abs_=tol) for a, b in zip(mine, theirs))
    t.eq(where, ok, mine, theirs)


def compare_cohort(mine, prod):
    t = Tally()
    t.eq("protocol_run", prod.get("protocol_run") is True, True, prod.get("protocol_run"))
    t.eq("mode", prod.get("mode") == "protocol", "protocol", prod.get("mode"))
    t.eq("trials", prod.get("trials") == C.TRIALS, C.TRIALS, prod.get("trials"))
    t.eq("cohort", sorted(prod.get("cohort", [])) == sorted(C.COHORT), len(C.COHORT), len(prod.get("cohort", [])))
    t.eq("development", prod.get("development") == [C.DEV_SYSTEM], [C.DEV_SYSTEM], prod.get("development"))

    for n in C.N_GRID:
        mg, pg = mine["gap_by_n"][n], prod["gap_by_n"][str(n)]
        w = f"gap_by_n.{n}"
        t.eq(w + ".classification", mg["classification"] == pg["classification"], mg["classification"], pg["classification"])
        t.eq(w + ".valid_systems", mg["systems"] == pg["valid_systems"], mg["systems"], pg["valid_systems"])
        for f in ("mean", "se"):
            t.eq(f"{w}.{f}", close(mg[f], pg[f]), mg[f], pg[f])
        compare_interval(t, w + ".ci95", mg["ci95"], pg["ci95"])
        compare_interval(t, w + ".ci90", mg["ci90"], pg["ci90"])
        for s in C.COHORT:
            t.eq(f"{w}.per_system.{s}", close(mg["per_system"][s], pg["per_system"][s]), mg["per_system"][s], pg["per_system"][s])
            t.eq(f"{w}.per_system_mc_se.{s}", close(mg["per_system_mc_se"][s], pg["per_system_mc_se"][s], rel=BOOT_REL, abs_=0),
                 mg["per_system_mc_se"][s], pg["per_system_mc_se"][s])
        t.eq(w + ".mc_only_se", close(mg["mc_only_se"], pg["mc_only_se"], rel=BOOT_REL, abs_=0), mg["mc_only_se"], pg["mc_only_se"])

    mp, pp = mine["primary"], prod["primary"]
    t.eq("primary.n", pp.get("n") == 50, 50, pp.get("n"))
    t.eq("primary.classification", mp["classification"] == pp["classification"], mp["classification"], pp["classification"])
    t.eq("primary.valid_systems", mp["systems"] == pp["valid_systems"], mp["systems"], pp["valid_systems"])
    for f in ("mean", "se"):
        t.eq(f"primary.{f}", close(mp[f], pp[f]), mp[f], pp[f])
    compare_interval(t, "primary.ci95", mp["ci95"], pp["ci95"])
    compare_interval(t, "primary.ci90", mp["ci90"], pp["ci90"])
    half = 1.96 * mp["mc_only_se"]
    compare_interval(t, "primary.mc_only_ci95", mp["mc_only_ci95"], pp["mc_only_ci95"], tol=BOOT_REL * half, rel=0)
    fb = mp["family_bootstrap_ci95"]
    gap_by_reading = {name: max(abs(a - b) for a, b in zip(iv, pp["family_bootstrap_ci95"])) for name, iv in fb.items()}
    match = [name for name, d in gap_by_reading.items() if d <= FAMILY_ABS]
    t.eq("primary.family_bootstrap_ci95", bool(match), fb, pp["family_bootstrap_ci95"])
    for fam, v in mp["leave_one_family_out"].items():
        t.eq(f"primary.leave_one_family_out.{fam}", close(v, pp["leave_one_family_out"].get(fam)), v,
             pp["leave_one_family_out"].get(fam))
    dev = pp.get("development_system", {}).get(C.DEV_SYSTEM, {})
    t.eq("primary.development_system.gap", close(mp["rtr10_gap"], dev.get("gap")), mp["rtr10_gap"], dev.get("gap"))
    t.eq("primary.development_system.mc_se", close(mp["rtr10_mc_se"], dev.get("mc_se"), rel=BOOT_REL, abs_=0),
         mp["rtr10_mc_se"], dev.get("mc_se"))
    t.eq("primary.mean_with_development_system", close(mp["mean_with_rtr10"], pp.get("mean_with_development_system")),
         mp["mean_with_rtr10"], pp.get("mean_with_development_system"))

    mc, pc = mine["conditions"], prod["conditions"]
    pairs = {"a": "a_ratio_at_most_0.90", "b": "b_coverage_at_most_0.93", "d": "d_true_variance_coverage_at_least_0.94",
             "f": "f_coverage_within_1.5_points"}
    for mk, pk in pairs.items():
        a, b = mc[mk], pc[pk]
        for f in ("mean", "se"):
            t.eq(f"conditions.{pk}.{f}", close(a[f], b[f]), a[f], b[f])
        compare_interval(t, f"conditions.{pk}.ci95", a["ci95"], b["ci95"])
        t.eq(f"conditions.{pk}.systems", a["systems"] == b["systems"], a["systems"], b["systems"])
        t.eq(f"conditions.{pk}.met", a["met"] == b["met"], a["met"], b["met"])
    c, pcc = mc["c"], pc["c_gap_within_0.03_at_n500"]
    t.eq("conditions.c.mean", close(c["mean"], pcc["mean"]), c["mean"], pcc["mean"])
    compare_interval(t, "conditions.c.ci95", c["ci95"], pcc["ci95"])
    t.eq("conditions.c.met", c["met"] == pcc["met"], c["met"], pcc["met"])
    g, pg = mc["g"], pc["g_gap_within_0.03_at_every_n"]
    t.eq("conditions.g.per_n", {str(k): v for k, v in g["per_n"].items()} == pg["per_n"], g["per_n"], pg["per_n"])
    t.eq("conditions.g.met", g["met"] == pg["met"], g["met"], pg["met"])
    t.eq("answer", mine["answer"] == prod["answer"], mine["answer"], prod["answer"])

    for key, pr in prod["remedies"].items():
        mr = mine["remedies"].get(key)
        w = f"remedies.{key}"
        if mr is None:
            t.eq(w, False, None, "present")
            continue
        arm, k, n = mr["arm"]
        name = f"{arm}|K={k}|n={n}"
        t.eq(w + ".arm", pr["arm"] == name, name, pr["arm"])
        if "coverage" not in pr:
            t.eq(w + ".systems", pr.get("systems") == mr["systems"] and "coverage_mean" not in mr, mr["systems"], pr.get("systems"))
            continue
        if "coverage_mean" not in mr:
            t.eq(w, False, "not computed", "computed")
            continue
        t.eq(w + ".coverage.mean", close(mr["coverage_mean"], pr["coverage"]["mean"]), mr["coverage_mean"], pr["coverage"]["mean"])
        t.eq(w + ".coverage.se", close(mr["coverage_se"], pr["coverage"]["se"]), mr["coverage_se"], pr["coverage"]["se"])
        compare_interval(t, w + ".coverage.ci95", mr["coverage_ci95"], pr["coverage"]["ci95"])
        t.eq(w + ".coverage.systems", mr["systems"] == pr["coverage"]["systems"], mr["systems"], pr["coverage"]["systems"])
        t.eq(w + ".rmse_share", close(mr["rmse_share"], pr["rmse_gain_retained"]["share"]), mr["rmse_share"],
             pr["rmse_gain_retained"]["share"])
        compare_interval(t, w + ".rmse_share.ci95", mr["rmse_share_ci95"], pr["rmse_gain_retained"]["ci95"], tol=SHARE_ABS, rel=0)
        t.eq(w + ".width_share", close(mr["width_share"], pr["width_gain_retained"]["share"]), mr["width_share"],
             pr["width_gain_retained"]["share"])
        compare_interval(t, w + ".width_share.ci95", mr["width_share_ci95"], pr["width_gain_retained"]["ci95"], tol=SHARE_ABS, rel=0)
        t.eq(w + ".width_relative_to_ppi++", close(mr["width_ratio_to_ppipp"], pr["width_relative_to_ppi++"]),
             mr["width_ratio_to_ppipp"], pr["width_relative_to_ppi++"])
        for mf, pf in (("restores_coverage", "restores_coverage"), ("keeps_precision", "keeps_two_thirds_of_rmse_gain"),
                       ("deployable", "deployable")):
            t.eq(f"{w}.{pf}", mr[mf] == pr[pf], mr[mf], pr[pf])
    t.eq("remedies key set", set(prod["remedies"]) == set(mine["remedies"]), sorted(mine["remedies"]), sorted(prod["remedies"]))
    t.eq("deployable_remedies_n50", sorted(prod.get("deployable_remedies_n50", [])) == mine["deployable_n50"],
         mine["deployable_n50"], prod.get("deployable_remedies_n50"))

    ph = {h["id"]: h for h in prod["holm_family"]}
    t.eq("holm ids", sorted(ph) == sorted(mine["holm"]), sorted(mine["holm"]), sorted(ph))
    for hid, mh in mine["holm"].items():
        h = ph.get(hid, {})
        w = f"holm.{hid}"
        t.eq(w + ".predicted_sign", h.get("predicted_sign") == mh["predicted_sign"], mh["predicted_sign"], h.get("predicted_sign"))
        for f in ("mean", "se"):
            t.eq(f"{w}.{f}", close(mh[f], h.get(f)), mh[f], h.get(f))
        compare_interval(t, w + ".ci95", mh["ci95"], h.get("ci95"))
        t.eq(w + ".systems", mh["systems"] == h.get("systems"), mh["systems"], h.get("systems"))
        t.eq(w + ".p", p_close(mh["p"], h.get("p", -1)), mh["p"], h.get("p"))
        t.eq(w + ".p_holm", p_close(mh["p_holm"], h.get("p_holm", -1)), mh["p_holm"], h.get("p_holm"))
        t.eq(w + ".supported", mh["supported"] == h.get("supported"), mh["supported"], h.get("supported"))

    desc = prod["descriptive"]
    mine_arms = {f"{('ppi++' if a == 'ppipp' else a)}|K={'-' if k == 0 else k}|n={n}": v
                 for (a, k, n), v in mine["by_arm"].items()}
    t.eq("descriptive.by_arm key set", set(desc["by_arm"]) == set(mine_arms), len(mine_arms), len(desc["by_arm"]))
    for name, row in desc["by_arm"].items():
        v = mine_arms.get(name)
        if v is None:
            t.eq(f"descriptive.by_arm.{name}", False, None, "present")
            continue
        for pf, mf in (("mean_width", "mean_width"), ("rmse", "rmse"), ("bias", "bias"), ("coverage", "coverage"),
                       ("calibration_ratio", "ratio"), ("true_variance_coverage", "tv_coverage")):
            t.eq(f"descriptive.by_arm.{name}.{pf}", close(v[mf], row[pf]), v[mf], row[pf])
        t.eq(f"descriptive.by_arm.{name}.systems", v["systems"] == row["systems"], v["systems"], row["systems"])

    agg_used = {"mean_of_system_pct": 0, "pct_of_means": 0}
    for name, row in desc["reductions"].items():
        key = arm_key(name)
        v = mine["reductions"].get(key)
        if v is None:
            t.eq(f"descriptive.reductions.{name}", False, None, "present")
            continue
        for pf, value in row.items():
            mk = pf.replace("width_reduction_vs_", "width_vs_").replace("rmse_reduction_vs_", "rmse_vs_").replace("ppi++", "ppipp")
            cand = v.get(mk, {})
            hit = [agg for agg, x in cand.items() if close(x, value)]
            for agg in hit[:1]:
                agg_used[agg] += 1
            t.eq(f"descriptive.reductions.{name}.{pf}", bool(hit), cand, value)
    t.eq("descriptive.reductions key set", {arm_key(x) for x in desc["reductions"]} == set(mine["reductions"]),
         len(mine["reductions"]), len(desc["reductions"]))

    ks = desc["k_sweep_n100"]
    for k, v in mine["k_sweep_n100"]["mean_ratio"].items():
        t.eq(f"descriptive.k_sweep_n100.mean_ratio.{k}", close(v, ks["mean_ratio"].get(str(k))), v, ks["mean_ratio"].get(str(k)))
    t.eq("descriptive.k_sweep_n100.systems_falling_at_every_step",
         mine["k_sweep_n100"]["systems_falling_every_step"] == ks["systems_falling_at_every_step"],
         mine["k_sweep_n100"]["systems_falling_every_step"], ks["systems_falling_at_every_step"])
    hs = desc["heuristic_shortfall_n50"]
    for s, v in mine["heuristic_shortfall_n50"]["per_system"].items():
        t.eq(f"descriptive.heuristic_shortfall_n50.{s}", close(v, hs["per_system"].get(s)), v, hs["per_system"].get(s))
    t.eq("descriptive.heuristic_shortfall_n50.ranks", mine["heuristic_shortfall_n50"]["ranks"] == hs["rank_of_autoais_reranked"],
         mine["heuristic_shortfall_n50"]["ranks"], hs["rank_of_autoais_reranked"])
    closest = min(gap_by_reading, key=gap_by_reading.get)
    return t, {"family_bootstrap_reading": closest, "family_bootstrap_endpoint_difference": gap_by_reading,
               "reduction_aggregation": agg_used}
