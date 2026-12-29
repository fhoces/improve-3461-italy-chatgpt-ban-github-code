"""One command for the whole chain.

    python3 code/run_all.py <inputs folder> [<out folder>]

<inputs folder> holds users/github_users_merged_<country>.csv and gharchive/YYYY-MM-DD-H.json.gz (UTC hours) for
every hour from 27 March to 11 April 2023. <out folder> defaults to ./out.
Writes table1.tsv, main.txt, event_study.tsv, sample_counts.tsv, checks.txt, choices.tsv and user_day_counts.csv.gz
(the last one holds user logins: keep it private when the inputs are real).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np            # noqa: E402
import settings as S          # noqa: E402
import pipeline as P          # noqa: E402

CHOICES = [
    ("TREATED / CONTROL", f"{S.TREATED} / {S.CONTROL}", "page 4, section 3.1"),
    ("WINDOW", f"{S.WINDOW_FIRST} to {S.WINDOW_LAST}", "page 4, section 3.1"),
    ("LOGIN_CASE_INSENSITIVE", S.LOGIN_CASE_INSENSITIVE, "page 5 (join by login); not stated"),
    ("DROP_LOGINS_IN_TWO_COUNTRIES", S.DROP_LOGINS_IN_TWO_COUNTRIES, "not stated"),
    ("AFFILIATION_FIELD", S.AFFILIATION_FIELD + " not blank", "page 5"),
    ("SAMPLE_RULE", S.SAMPLE_RULE, "not stated (how the sample users were kept from the lists)"),
    ("DAY_CLOCK", S.DAY_CLOCK, "Figure B.1 and footnote 8 (UTC)"),
    ("RELEASE_AS_INDICATOR", S.RELEASE_AS_INDICATOR, "page 5"),
    ("OUTPUT_TYPES", "+".join(S.OUTPUT_TYPES), "page 5"),
    ("PUSHPULL_TYPES", "+".join(S.PUSHPULL_TYPES), "page 5"),
    ("EVENTS_LOG_SHIFT", S.EVENTS_LOG_SHIFT, "page 5 says log; shift not stated (Table A.1)"),
    ("BALANCED_PANEL", S.BALANCED_PANEL, "Table 1, N = 4 x users"),
    ("PANELS", str(S.PANELS), "Table 1 headers, page 6, footnote 7"),
    ("MODEL", "user effects + Treat x Post + Post", "Table 1 and its note"),
    ("CLUSTER / SMALL_SAMPLE", f"{S.CLUSTER} / {S.SMALL_SAMPLE}", "Table 1 note; factor not stated"),
    ("PERCENT_BASE", S.PERCENT_BASE, "page 7"),
    ("EVENT_DAYS", str(S.EVENT_DAYS), "equation 1 and Figure 1 note"),
]


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.getcwd(), "out")
    os.makedirs(out, exist_ok=True)

    users, n_two = P.read_users(os.path.join(inp, "users"), S.TREATED + S.CONTROL)
    ev = P.read_events(os.path.join(inp, "gharchive"), set(users.index), S.WINDOW_FIRST, S.WINDOW_LAST)
    counts = P.user_day_counts(ev)
    counts.reset_index().to_csv(os.path.join(out, "user_day_counts.csv.gz"), index=False)
    all_days = sorted({d for p in S.PANELS.values() for d in p["pre"] + p["post"]})
    keys = P.sample_keys(users, counts, all_days)
    sample = users.loc[keys]

    checks, rows = [], []
    with open(os.path.join(out, "sample_counts.tsv"), "w") as f:
        f.write("group\taffiliated\tusers\n")
        for (t, a), n in sample.groupby(["treat", "affiliated"]).size().items():
            f.write(f"{'treatment' if t else 'control'}\t{a}\t{n}\n")
        f.write(f"listed_users_after_dedupe\t-\t{len(users)}\nlogins_in_two_countries_dropped\t-\t{n_two}\n")

    for pname, pdays in S.PANELS.items():
        days = pdays["pre"] + pdays["post"]
        panel = P.build_panel(users, counts, keys, days)
        for aff in (1, 0):
            sub = panel[panel["affiliated"] == aff]
            for y in ["Events", "Release", "Output", "PushPull"]:
                r = P.did(sub, pdays["pre"], pdays["post"], y)
                rows.append((pname, aff, y, r))
                if y == "Release":
                    ok = abs(r["b"] - r["did_of_means"]) < 1e-10
                    checks.append((f"panel {pname} aff={aff}: regression b equals DiD of the four means",
                                   f"{r['b']:.12f}", f"{r['did_of_means']:.12f}", ok))
                    if S.BALANCED_PANEL:
                        ok = r["N"] == len(days) * r["users"]
                        checks.append((f"panel {pname} aff={aff}: N = days x users (balanced)",
                                       r["N"], f"{len(days)} x {r['users']}", ok))

    with open(os.path.join(out, "table1.tsv"), "w") as f:
        f.write("panel\taffiliated\toutcome\ttreat_x_post\tse\tpost\tse_post\tN\tusers\tmean_base\tpercent\n")
        for pname, aff, y, r in rows:
            f.write(f"{pname}\t{aff}\t{y}\t{r['b']:.5f}\t{r['se']:.5f}\t{r['b_post']:.5f}\t{r['se_post']:.5f}\t"
                    f"{r['N']}\t{r['users']}\t{r['base']:.5f}\t{r['pct']:.1f}\n")

    m = [r for p, a, y, r in rows if p == S.MAIN["panel"] and a == int(S.MAIN["affiliated"]) and y == S.MAIN["outcome"]][0]
    with open(os.path.join(out, "main.txt"), "w") as f:
        f.write("Main output: Table 1, panel A, users with affiliation, Release, Treat x Post\n")
        f.write(f"coefficient {m['b']:.4f} (clustered s.e. {m['se']:.4f}), N = {m['N']}, users = {m['users']}\n")
        f.write(f"mean of Release in the sample {m['base']:.4f}; change {m['pct']:.1f} percent\n")

    panel_es = P.build_panel(users, counts, keys, [d for d in S.EVENT_DAYS.values()])
    es, n_es = P.event_study(panel_es[panel_es["affiliated"] == 1], "Release")
    with open(os.path.join(out, "event_study.tsv"), "w") as f:
        f.write("tau\tday\tcoef\tse\n")
        for t, b, se in es:
            f.write(f"{t}\t{S.EVENT_DAYS[t]}\t{b:.5f}\t{se:.5f}\n")

    with open(os.path.join(out, "checks.txt"), "w") as f:
        for name, a, b, ok in checks:
            f.write(f"{'PASS' if ok else 'FAIL'}\t{name}\t{a}\t{b}\n")
    with open(os.path.join(out, "choices.tsv"), "w") as f:
        f.write("switch\tvalue\tplace in the paper\n")
        for c in CHOICES:
            f.write("\t".join(str(x) for x in c) + "\n")
    print(open(os.path.join(out, "main.txt")).read().strip())
    print(f"internal checks: {sum(c[3] for c in checks)} of {len(checks)} pass")
    return 0 if all(c[3] for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
