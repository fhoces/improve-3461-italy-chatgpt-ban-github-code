"""Checks of the build on made-up files, and planted errors that must fail.

    python3 test/test_build.py <made-up inputs folder> <out file>

The made-up inputs come from test/make_fake.py, with their truth files. Printed numbers of the paper live only here
(PRINTED), and only to show that no code file holds them.
"""
import importlib
import os
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(os.path.dirname(HERE), "code")
sys.path.insert(0, CODE)
import settings as S  # noqa: E402
import pipeline as P  # noqa: E402

PRINTED = ["0.024", "-0.012", "18332", "14496", "31983", "8193", "8,193", "4583"]

# Added at the second check: the days of panel A typed here from the paper (page 6, Table 1 header), so that the truth does
# not read them from code/settings.py (a wrong day list there used to move the truth too and pass every check).
PAPER_PANEL_A = {"pre": ["2023-03-27", "2023-03-28"], "post": ["2023-04-03", "2023-04-04"]}


def run_chain(inp):
    users, _ = P.read_users(os.path.join(inp, "users"), S.TREATED + S.CONTROL)
    ev = P.read_events(os.path.join(inp, "gharchive"), set(users.index), S.WINDOW_FIRST, S.WINDOW_LAST)
    counts = P.user_day_counts(ev)
    days = S.PANELS["A"]["pre"] + S.PANELS["A"]["post"]
    keys = P.sample_keys(users, counts, days)
    panel = P.build_panel(users, counts, keys, days)
    return panel[panel["affiliated"] == 1]


def truth_panel(inp):
    tu = pd.read_csv(os.path.join(inp, "truth_users.csv"))
    td = pd.read_csv(os.path.join(inp, "truth_user_day.csv"))
    used = {"italy", "austria", "france"}
    tu["used"] = [sorted(set(str(x).split("|")) & used) for x in tu["listed_in"]]
    tu = tu[(tu["used"].str.len() == 1) & tu["has_event_in_window"] & tu["affiliated"]].copy()
    tu["country"] = tu["used"].str[0]           # the country of the one list it is in
    days = PAPER_PANEL_A["pre"] + PAPER_PANEL_A["post"]
    idx = pd.MultiIndex.from_product([sorted(tu["key"]), days], names=["key", "day"])
    t = td.set_index(["key", "day"]).reindex(idx).fillna(0).reset_index()
    t["Release"] = (t["n_release"] > 0).astype(float)
    t = t.merge(tu[["key", "country"]], on="key")
    t["treat"] = (t["country"] == "italy").astype(float)
    t["post"] = t["day"].isin(PAPER_PANEL_A["post"]).astype(float)
    return t


def compare(built, truth):
    """Checks against the truth: list of (name, ours, truth, passed)."""
    res = []
    res.append(("sample users (affiliated, panel A)", built["key"].nunique(), truth["key"].nunique(),
                built["key"].nunique() == truth["key"].nunique()))
    res.append(("N of panel A (affiliated)", len(built), len(truth), len(built) == len(truth)))
    m = truth.merge(built, on=["key", "day"], how="outer", suffixes=("_t", "_b"), indicator=True)
    res.append(("user-days in both", int((m["_merge"] == "both").sum()), len(truth),
                bool((m["_merge"] == "both").all())))
    for col in ["Release", "Output", "PushPull", "n_events"]:
        a, b = m[col + "_b"].fillna(-9), m[col + "_t"].fillna(-9)
        res.append((f"cell by cell: {col}", int((a != b).sum()), 0, bool((a == b).all())))
    # the main coefficient, from the truth panel by the four means (independent of our regression code)
    g = truth.groupby(["treat", "post"])["Release"].mean()
    did = (g[(1, 1)] - g[(1, 0)]) - (g[(0, 1)] - g[(0, 0)])
    q = built.copy()
    r = P.did(q, S.PANELS["A"]["pre"], S.PANELS["A"]["post"], "Release")
    res.append(("panel A days in code/settings.py equal the paper's", str(S.PANELS["A"]), str(PAPER_PANEL_A),
                S.PANELS["A"] == PAPER_PANEL_A))
    res.append(("main coefficient: ours vs DiD of truth means", round(r["b"], 6), round(did, 6),
                abs(r["b"] - did) < 1e-9))
    # Added at the second check: the clustered standard error, computed independently. With a balanced panel of two pre
    # and two post days and user effects, it equals the robust error of each user's post-minus-pre change regressed on
    # Treat (group variances with ddof 0), times the small-sample factor G/(G-1) x (N-1)/(N-K), K = 2 (frozen note).
    w = truth.pivot_table(index=["key", "treat"], columns="post", values="Release", aggfunc="mean").reset_index()
    ch = w[1.0] - w[0.0]
    dt_, dc_ = ch[w["treat"] == 1], ch[w["treat"] == 0]
    G, N = len(w), len(truth)
    se_ref = np.sqrt((dt_.var(ddof=0) / len(dt_) + dc_.var(ddof=0) / len(dc_)) * G / (G - 1) * (N - 1) / (N - 2))
    res.append(("clustered s.e.: ours vs user-change formula on the truth", round(r["se"], 6), round(se_ref, 6),
                abs(r["se"] - se_ref) < 1e-9))
    return res


def large_n_recovery(seed=7, n=200_000, beta=-0.02, p0=0.05):
    """Estimator check on an in-memory panel with a known effect."""
    rng = np.random.default_rng(seed)
    treat = rng.random(n) < 0.25
    pi = np.clip(rng.beta(2, 38, n), 0, 1)
    rows = []
    days = S.PANELS["A"]["pre"] + S.PANELS["A"]["post"]
    for d in days:
        post = d in S.PANELS["A"]["post"]
        p = pi + (0.004 if post else 0) + (beta if post else 0) * treat
        rows.append(pd.DataFrame({"key": np.arange(n), "day": d, "treat": treat.astype(int),
                                  "Release": (rng.random(n) < np.clip(p, 0, 1)).astype(float)}))
    q = pd.concat(rows, ignore_index=True)
    r = P.did(q, S.PANELS["A"]["pre"], S.PANELS["A"]["post"], "Release")
    return ("large made-up panel: planted effect recovered within 3 s.e.", f"{r['b']:.5f} ({r['se']:.5f})", beta,
            abs(r["b"] - beta) < 3 * r["se"])


PLANTS = {
    "(i) Release as a count": {"RELEASE_AS_INDICATOR": False},
    "(ii) day from local time": {"DAY_CLOCK": "local"},
    "(iii) unbalanced panel (users without events dropped)": {"BALANCED_PANEL": False},
    "(iv) Spain added to the control": {"CONTROL": ["austria", "france", "spain"]},
    "(v) case-sensitive login join": {"LOGIN_CASE_INSENSITIVE": False},
}


def main(inp, outfile):
    lines, ok_all = [], True
    truth = truth_panel(inp)
    base = compare(run_chain(inp), truth)
    for name, a, b, ok in base:
        lines.append(f"{'PASS' if ok else 'FAIL'}\tbaseline: {name}\t{a}\t{b}")
        ok_all &= ok
    name, a, b, ok = large_n_recovery()
    lines.append(f"{'PASS' if ok else 'FAIL'}\t{name}\t{a}\t{b}")
    ok_all &= ok
    for pname, over in PLANTS.items():
        importlib.reload(S)
        for k, v in over.items():
            setattr(S, k, v)
        try:
            res = compare(run_chain(inp), truth)
            failed = [r[0] for r in res if not r[3]]
        except Exception as e:                      # a crash also counts as caught
            failed = [f"error: {type(e).__name__}"]
        caught = len(failed) > 0
        lines.append(f"{'PASS' if caught else 'FAIL'}\tplanted {pname} caught by: {'; '.join(failed[:3]) or 'nothing'}")
        ok_all &= caught
    importlib.reload(S)
    # no printed target in code/ or in the generator
    hits = []
    for folder, files in [(CODE, os.listdir(CODE)), (HERE, ["make_fake.py"])]:
        for f in files:
            if f.endswith(".py"):
                s = open(os.path.join(folder, f)).read()
                hits += [f"{f}:{t}" for t in PRINTED if t in s]
    lines.append(f"{'PASS' if not hits else 'FAIL'}\tno printed target in code/ or the generator\t{hits or 'none'}")
    ok_all &= not hits
    with open(outfile, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
