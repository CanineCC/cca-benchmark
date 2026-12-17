#!/usr/bin/env python3
"""noise_stats.py — recompute a CCA measurement (METHOD.md 3.0) from a run's published files.

Open, dependency-light (Python 3 stdlib only). From the panel's verdicts on a seeded sample, the population of findings
and the lines of every drawn repository, it recomputes FALSE ALARMS PER 1,000 LINES (per language and scope, per
dimension, pooled), its PRIMARY interval (a cluster bootstrap that resamples repositories and re-estimates every
dimension stratum), the repository-weighted average and leave-one-out range (G3d), the exposure checks (§6) and the
concentration analysis (§8). From the known-answer cases it recomputes RECALL as k of n per arm, language, scope and
dimension. Run it on our published files, or on your own tool's, and compare.

    python3 noise_stats.py --verdicts V.csv --population P.csv --lines L.csv [--cases C.csv] [--audit A.csv]
                           [--by-dimension] [--bar X] [--resamples N]

Files (CSV, header row; see verdicts.schema.json):
    verdicts    repo, language, dimension, scope, id, site, verdict      one row per SAMPLED unit
                verdict: false | true | uncertain | unjudged   (uncertain counts as true; unjudged leaves the sample)
    population  repo, language, dimension, scope, units                   units the tool published per repo x dimension
    lines       repo, language, lines                                     every drawn repository, once, zero findings or not
    cases       case, unit, language, arm, dimension, scope, found        one row per (case, mapped dimension); a case with
                no mapped rule has an empty dimension and scope and found 0, and is missed in BOTH scopes
    audit       id, panel, auditor[, reason]                              the published random audit of panel verdicts

The judged-false share of each stratum is an intermediate quantity: printed per dimension with --by-dimension, never as
a headline. No merged scored+advisory figure is computed.
"""
import argparse
import csv
import math
import random
import sys
from collections import defaultdict

SCOPES = ("scored", "advisory")
VERDICTS = {"false", "true", "uncertain", "unjudged"}
RESAMPLES = 10000
SEED = 20260725  # fixed so the interval is itself reproducible
MIN_JUDGED, MIN_REPOS, MIN_REPOS_PER_LANGUAGE = 300, 10, 3
DOMINATION, UNJUDGED_CEILING = 0.5, 0.05
MAD_Z, MAD_FLOOR, OUTLIER_SHARE = 3.5, 10, 0.5


class Bad(Exception):
    pass


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


def need(row, cols, path):
    missing = [c for c in cols if not row.get(c)]
    if missing:
        raise Bad(f"{path}: row {row} lacks {', '.join(missing)}")


# ── loading, with the consistency checks a published run must pass ────────────────────────────────────────────────────
def load(args):
    lines, lang_of = {}, {}
    for r in read(args.lines):
        need(r, ("repo", "language", "lines"), args.lines)
        if r["repo"] in lines:
            raise Bad(f"{args.lines}: {r['repo']} listed twice (each repository counts once)")
        lines[r["repo"]], lang_of[r["repo"]] = int(r["lines"]), r["language"]

    scope_of = {}

    def scope(dim, s, path):
        if s not in SCOPES:
            raise Bad(f"{path}: scope '{s}' for {dim} is not scored|advisory")
        if scope_of.setdefault(dim, s) != s:
            raise Bad(f"{path}: {dim} is both {scope_of[dim]} and {s} (a dimension has one scope per run)")

    def repo(r, path):
        if r["repo"] not in lines:
            raise Bad(f"{path}: {r['repo']} has no row in the lines file")
        if r["language"] != lang_of[r["repo"]]:
            raise Bad(f"{path}: {r['repo']} is {lang_of[r['repo']]} in the lines file, {r['language']} here")

    pop = defaultdict(dict)  # repo -> dim -> units
    for r in read(args.population):
        need(r, ("repo", "language", "dimension", "scope", "units"), args.population)
        repo(r, args.population)
        scope(r["dimension"], r["scope"], args.population)
        st = (r["language"], r["dimension"])
        pop[r["repo"]][st] = pop[r["repo"]].get(st, 0) + int(r["units"])

    judged = defaultdict(lambda: defaultdict(lambda: [0, 0]))  # repo -> dim -> [decided, false]
    sampled = defaultdict(lambda: defaultdict(int))
    unjudged = defaultdict(lambda: defaultdict(int))
    ids = set()
    for r in read(args.verdicts):
        need(r, ("repo", "language", "dimension", "scope", "id", "verdict"), args.verdicts)
        repo(r, args.verdicts)
        scope(r["dimension"], r["scope"], args.verdicts)
        key = (r["repo"], r["id"], r.get("site", ""))
        if key in ids:
            raise Bad(f"{args.verdicts}: unit {key} appears twice")
        ids.add(key)
        v = r["verdict"]
        if v not in VERDICTS:
            raise Bad(f"{args.verdicts}: verdict '{v}' is not one of {sorted(VERDICTS)}")
        st = (r["language"], r["dimension"])
        sampled[r["repo"]][st] += 1
        if v == "unjudged":
            unjudged[r["repo"]][st] += 1
            continue
        cell = judged[r["repo"]][st]
        cell[0] += 1
        cell[1] += v == "false"
    for rp, dims in sampled.items():
        for d, k in dims.items():
            if k > pop[rp].get(d, 0):
                raise Bad(f"{rp} {d[1]}: {k} units sampled but the population holds {pop[rp].get(d, 0)}")
    return lines, lang_of, scope_of, pop, judged, sampled, unjudged


# ── the estimate of §2.1 ─────────────────────────────────────────────────────────────────────────────────────────────
def shares(repos, judged, dims):
    """Judged-false share per dimension over the given repositories (with multiplicity), or None where none decided."""
    acc = {d: [0, 0] for d in dims}
    for r in repos:
        for d, (n, f) in judged.get(r, {}).items():
            if d in acc:
                acc[d][0] += n
                acc[d][1] += f
    return {d: (f / n if n else None) for d, (n, f) in acc.items()}


def estimate(repos, D, fallback=None):
    """(estimated false alarms, lines, units, per-dimension estimated false alarms) over a multiset of repositories."""
    pop, judged, lines, dims = D["pop"], D["judged"], D["lines"], D["dims"]
    p = shares(repos, judged, dims)
    N = {d: 0 for d in dims}
    for r in repos:
        for d, u in pop.get(r, {}).items():
            if d in N:
                N[d] += u
    per_dim = {}
    for d in dims:
        share = p[d] if p[d] is not None else (fallback or {}).get(d)
        per_dim[d] = N[d] * share if share is not None else 0.0
    return sum(per_dim.values()), sum(lines[r] for r in repos), sum(N.values()), per_dim


def per_kloc(fa, ln):
    return fa / (ln / 1000) if ln else float("nan")


def bootstrap(groups, D, fallback, resamples, seed):
    """Primary interval: resample repositories with replacement within each group (a language), re-estimate everything."""
    rng = random.Random(seed)
    total, by_dim = [], defaultdict(list)
    for _ in range(resamples):
        rep = []
        for g in groups:
            rep.extend(g[rng.randrange(len(g))] for _ in range(len(g)))
        fa, ln, _, pd = estimate(rep, D, fallback)
        total.append(per_kloc(fa, ln))
        agg = defaultdict(float)
        for (_, name), v in pd.items():
            agg[name] += v
        for name, v in agg.items():
            by_dim[name].append(per_kloc(v, ln))

    def ci(xs):
        xs = sorted(x for x in xs if not math.isnan(x))
        if not xs:
            return (float("nan"), float("nan"))
        return xs[int(0.025 * len(xs))], xs[min(len(xs) - 1, int(0.975 * len(xs)))]
    return ci(total), {d: ci(v) for d, v in by_dim.items()}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


def check(ok, text):
    print(f"    [{'PASS' if ok else 'FAIL'}] {text}")
    return ok


def fmt(x, nd=3):
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{nd}f}"


# ── one false-alarm figure (a language, or pooled) in one scope ──────────────────────────────────────────────────────
def figure(label, langs, scope, S, args):
    lines, lang_of, scope_of, pop, judged, sampled, unjudged = S
    names = sorted(d for d, s in scope_of.items() if s == scope)
    repos_by_lang = defaultdict(list)
    for r in sorted(lines):
        if lang_of[r] in langs:
            repos_by_lang[lang_of[r]].append(r)
    repos = [r for l in sorted(repos_by_lang) for r in repos_by_lang[l]]
    # Strata are (language, dimension): a pooled figure is the sum of every language's own estimate (§2.1).
    dims = [(l, d) for l in sorted(repos_by_lang) for d in names]
    if not names or not repos:
        return None
    D = {"pop": pop, "judged": judged, "lines": lines, "dims": dims}
    full = shares(repos, judged, dims)
    fa, ln, units, per_dim = estimate(repos, D)
    n_judged = sum(judged[r][d][0] for r in repos for d in dims if d in judged.get(r, {}))
    n_sampled = sum(sampled[r][d] for r in repos for d in dims if d in sampled.get(r, {}))
    n_unjudged = sum(unjudged[r][d] for r in repos for d in dims if d in unjudged.get(r, {}))
    N = {d: sum(pop[r].get(d, 0) for r in repos) for d in dims}
    dark = [d for d in dims if N[d] > 0 and full[d] is None]

    print(f"\n=== {label} · {scope} ===")
    if dark:
        print(f"  ★ INCOMPLETE: {len(dark)} stratum/strata published units but none was decided: "
              f"{', '.join(l + ' ' + d for l, d in dark)}")
    point = per_kloc(fa, ln)
    (lo, hi), dim_ci = bootstrap(list(repos_by_lang.values()), D, full, args.resamples, SEED)
    print(f"  false alarms per KLoC : {fmt(point)}   95% CI (cluster bootstrap, PRIMARY) [{fmt(lo)}, {fmt(hi)}]")
    print(f"  estimated false alarms: {fa:.1f} over {ln:,} lines in {len(repos)} repositories")
    print(f"  findings per KLoC     : {fmt(per_kloc(units, ln))}   (context: depends on the code, not a detector figure)")
    print(f"  judged units          : {n_judged} decided, {n_unjudged} unjudged of {n_sampled} sampled")

    # G3d — both averages, leave-one-out, the distribution.
    est_r = {r: sum(pop[r].get(d, 0) * (full[d] or 0.0) for d in dims) for r in repos}
    per_repo = [per_kloc(est_r[r], lines[r]) for r in repos if lines[r]]
    print(f"  repository-weighted   : {fmt(sum(per_repo) / len(per_repo) if per_repo else float('nan'))}"
          f"   (pooled {fmt(point)}; a wide gap means one repository carries the figure)")
    loo = [per_kloc(*estimate([x for x in repos if x != r], D, full)[:2]) for r in repos] if len(repos) > 1 else []
    loo = [x for x in loo if not math.isnan(x)]
    if loo:
        print(f"  leave-one-out range   : {fmt(min(loo))} – {fmt(max(loo))}")
    top_l = max(repos, key=lambda r: lines[r])
    top_f = max(repos, key=lambda r: est_r[r])
    share_l = lines[top_l] / ln if ln else 0.0
    share_f = est_r[top_f] / sum(est_r.values()) if sum(est_r.values()) else 0.0
    if args.by_dimension:
        print("  per repository (lines, estimated false alarms, per KLoC):")
        for r in sorted(repos, key=lambda r: -est_r[r]):
            print(f"    {r:<44} {lines[r]:>9,} {est_r[r]:>8.2f} {fmt(per_kloc(est_r[r], lines[r])):>8}")

    # §6 exposure, §4 G2 unjudged ceiling, G4 bar.
    print("  exposure & gate checks:")
    check(not dark, "every (language, dimension) stratum with units has decided units")
    check(n_judged >= MIN_JUDGED, f">= {MIN_JUDGED} judged units (have {n_judged})")
    check(len(repos) >= MIN_REPOS, f">= {MIN_REPOS} repositories (have {len(repos)})")
    for l, rs in sorted(repos_by_lang.items()):
        check(len(rs) >= MIN_REPOS_PER_LANGUAGE, f">= {MIN_REPOS_PER_LANGUAGE} repositories for {l} (have {len(rs)})")
    check(share_l <= DOMINATION, f"no repository holds > 50% of lines (top '{top_l}' = {share_l * 100:.0f}%)")
    check(share_f <= DOMINATION, f"no repository holds > 50% of estimated false alarms (top '{top_f}' = {share_f * 100:.0f}%)")
    unj = n_unjudged / n_sampled if n_sampled else 0.0
    check(unj <= UNJUDGED_CEILING, f"unjudged <= 5% of the sample (have {unj * 100:.1f}%) — above it the run is VOID")
    if args.bar is not None:
        check(not math.isnan(hi) and hi < args.bar,
              f'"fewer than {args.bar:g} per KLoC": CI upper ({fmt(hi)}) < {args.bar:g}')

    # §8 concentration, over per-dimension false alarms per KLoC (a dimension summed over the figure's languages).
    def tally(name, i):
        return sum(judged[r][st][i] for r in repos for st in judged.get(r, {}) if st[1] == name)
    fa_d = {n: sum(v for (_, nm), v in per_dim.items() if nm == n) for n in names}
    N_d = {n: sum(v for (_, nm), v in N.items() if nm == n) for n in names}
    vals = {n: per_kloc(fa_d[n], ln) for n in names}
    eligible = {n: v for n, v in vals.items() if tally(n, 0) >= MAD_FLOOR}
    if len(eligible) >= 3:
        xs = sorted(vals.values())
        med = xs[len(xs) // 2] if len(xs) % 2 else (xs[len(xs) // 2 - 1] + xs[len(xs) // 2]) / 2
        dev = sorted(abs(x - med) for x in xs)
        mad = dev[len(dev) // 2] if len(dev) % 2 else (dev[len(dev) // 2 - 1] + dev[len(dev) // 2]) / 2
        for d, v in sorted(eligible.items()):
            z = 0.6745 * (v - med) / mad if mad else (float("inf") if v > med else 0.0)
            if z > MAD_Z:
                carry = fa_d[d] / fa if fa else 0.0
                must = " — MUST BE NAMED (carries > 50%)" if carry > OUTLIER_SHARE else ""
                print(f"  concentration: {d} is an outlier (z {z:.1f}, {fmt(v)} per KLoC, {carry * 100:.0f}% of the figure){must}")

    if args.by_dimension:
        print("  per dimension (units, judged, false, judged-false share [intermediate], false alarms per KLoC [95% CI]):")
        for d in names:
            n, f = tally(d, 0), tally(d, 1)
            w = wilson(f, n)
            share = f"{f / n * 100:5.1f}% [{w[0] * 100:.1f}, {w[1] * 100:.1f}]" if n else "  n/a"
            c = dim_ci.get(d, (float("nan"), float("nan")))
            print(f"    {d:<10} {N_d[d]:>7} {n:>5} {f:>4}  {share:<22} {fmt(vals[d])} [{fmt(c[0])}, {fmt(c[1])}]")
    return point


# ── recall (§2.2, G3b) ───────────────────────────────────────────────────────────────────────────────────────────────
def recall(path, resamples):
    rows = read(path)
    cases = {}  # case -> dict
    for r in rows:
        need(r, ("case", "unit", "language", "arm", "found"), path)
        c = cases.setdefault(r["case"], {"unit": r["unit"], "language": r["language"], "arm": r["arm"], "dims": {}})
        if (c["unit"], c["language"], c["arm"]) != (r["unit"], r["language"], r["arm"]):
            raise Bad(f"{path}: case {r['case']} has conflicting unit/language/arm")
        found = r["found"] in ("1", "true", "yes")
        if not r.get("dimension"):
            if found:
                raise Bad(f"{path}: case {r['case']} is found by no mapped dimension yet marked found")
            continue
        if r.get("scope") not in SCOPES:
            raise Bad(f"{path}: case {r['case']} dimension {r['dimension']} has no scored|advisory scope")
        c["dims"][r["dimension"]] = (r["scope"], found)

    def line(label, items):
        by_unit = defaultdict(list)
        for ok in items:
            by_unit[ok[0]].append(ok[1])
        k = sum(1 for _, f in items if f)
        n = len(items)
        units = list(by_unit.values())
        rng = random.Random(SEED)
        est = []
        if len(units) >= 2:
            for _ in range(resamples):
                s = [x for _ in units for x in units[rng.randrange(len(units))]]
                est.append(sum(s) / len(s))
            est.sort()
            b = (est[int(0.025 * len(est))], est[min(len(est) - 1, int(0.975 * len(est)))])
        else:
            b = (float("nan"), float("nan"))
        w = wilson(k, n)
        print(f"  {label:<40} {k:>5} of {n:<5} over {len(units)} units   CI (cluster, PRIMARY) "
              f"[{fmt(b[0])}, {fmt(b[1])}]   Wilson [{fmt(w[0])}, {fmt(w[1])}]")

    print("\n=== recall (k of n; never published as a bare percentage) ===")
    for arm in sorted({c["arm"] for c in cases.values()}):
        for lang in sorted({c["language"] for c in cases.values() if c["arm"] == arm}):
            cs = [c for c in cases.values() if c["arm"] == arm and c["language"] == lang]
            for sc in SCOPES:
                # A case counts in a scope when a rule of that scope answers its concept; a case NO rule answers is
                # missed in BOTH scopes, so a mapping can never remove a case from the denominator.
                items = [(c["unit"], any(s == sc and f for s, f in c["dims"].values()))
                         for c in cs if not c["dims"] or any(s == sc for s, _ in c["dims"].values())]
                if items:
                    line(f"{arm} · {lang} · {sc}", items)
            unmapped = sum(1 for c in cs if not c["dims"])
            if unmapped:
                print(f"  {'':<40} {unmapped} case(s) answered by no rule of the tool: missed in both scopes")
            for d in sorted({d for c in cs for d in c["dims"]}):
                items = [(c["unit"], c["dims"][d][1]) for c in cs if d in c["dims"]]
                line(f"{arm} · {lang} · {d}", items)


def audit(path):
    rows = read(path)
    pf = [r for r in rows if r.get("panel") == "false"]
    pt = [r for r in rows if r.get("panel") in ("true", "uncertain")]
    a = sum(1 for r in pf if r.get("auditor") == "true")
    b = sum(1 for r in pt if r.get("auditor") == "false")
    print(f"\n=== audit of panel verdicts ({len(rows)} units; a tripwire, not a measurement at small sizes) ===")
    for label, k, n in (("panel false, auditor true", a, len(pf)), ("panel true, auditor false", b, len(pt))):
        w = wilson(k, n)
        print(f"  {label:<28} {k} of {n}   Wilson [{fmt(w[0])}, {fmt(w[1])}]")


def main():
    ap = argparse.ArgumentParser(description="Recompute a CCA measurement (METHOD.md 3.0) from a run's files.")
    ap.add_argument("--verdicts", required=True)
    ap.add_argument("--population", required=True)
    ap.add_argument("--lines", required=True)
    ap.add_argument("--cases", help="known-answer cases, for recall")
    ap.add_argument("--audit", help="the random audit of panel verdicts")
    ap.add_argument("--by-dimension", action="store_true", help="per-dimension and per-repository detail")
    ap.add_argument("--bar", type=float, help='test the claim "fewer than X false alarms per KLoC" (G4)')
    ap.add_argument("--resamples", type=int, default=RESAMPLES)
    args = ap.parse_args()
    try:
        S = load(args)
        langs = sorted(set(S[1].values()))
        for sc in SCOPES:
            points = {l: figure(f"language: {l}", {l}, sc, S, args) for l in langs}
            if len(langs) > 1:
                figure("pooled (all languages)", set(langs), sc, S, args)
                if args.bar is not None:
                    worst = max((p for p in points.values() if p is not None and not math.isnan(p)), default=None)
                    if worst is not None:
                        check(worst < 2 * args.bar, f"pooled claim: no language at or above twice the bar ({fmt(worst)})")
        if args.cases:
            recall(args.cases, args.resamples)
        if args.audit:
            audit(args.audit)
    except Bad as e:
        print(f"input error: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
