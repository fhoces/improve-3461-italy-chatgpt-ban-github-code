"""Made-up inputs in the layout of the real ones. No value, name or login of any real user.

    python3 test/make_fake.py <out folder> [seed]

Writes github_users_merged_<country>.csv in the folder users under <out>, for italy, austria, france, spain (the layout of the scraper the
paper names: an unnamed index column, login, name, location, company, followers, following, repositories, createdAt,
updatedAt) and <out>/gharchive/YYYY-MM-DD-H.json.gz, one file per UTC hour from 27 March to 11 April 2023, one JSON
event per line in the GH Archive layout. Also writes the truth the tests compare with: <out>/truth_users.csv and
<out>/truth_user_day.csv, computed here from the generator's own event list.

Features the tests rely on: users listed twice in one country; users listed in two countries; about 2 percent of list
logins in another letter case than their events; listed users with no event; events by actors not in any list; events
around midnight local time (UTC+2); some days with two releases by one user; a planted drop in releases of affiliated
Italian users on 3 and 4 April 2023.
"""
import datetime as dt
import gzip
import json
import os
import sys

import numpy as np
import pandas as pd

LISTED = {"italy": 1200, "austria": 500, "france": 2700, "spain": 1800}
CITIES = {"italy": ["Milan, Italy", "Rome", "Torino", "Bologna, Italy", "Napoli", ""],
          "austria": ["Vienna, Austria", "Graz", "Linz, Austria", "Wien", ""],
          "france": ["Paris, France", "Lyon", "Toulouse, France", "Nantes", "Bordeaux", ""],
          "spain": ["Madrid, Spain", "Barcelona", "Valencia", "Sevilla, Spain", ""]}
FIRST, LAST = dt.date(2023, 3, 27), dt.date(2023, 4, 11)
BAN_DAYS = {"2023-04-03", "2023-04-04"}
PLANTED_MULT = 0.45                        # releases of affiliated Italian users on BAN_DAYS
OTHER_TYPES = ["PushEvent", "CreateEvent", "PullRequestEvent", "IssueCommentEvent", "WatchEvent", "IssuesEvent",
               "PullRequestReviewCommentEvent", "ForkEvent", "DeleteEvent", "CommitCommentEvent",
               "PullRequestReviewEvent", "GollumEvent", "MemberEvent", "PublicEvent"]
OTHER_P = np.array([48, 12, 10, 9, 7, 4, 3, 2, 2, 0.5, 2, 0.2, 0.2, 0.1])
OTHER_P = OTHER_P / OTHER_P.sum()
SYL = ["ma", "ro", "lu", "ka", "te", "ni", "so", "vi", "de", "ri", "pa", "le", "go", "za", "fe", "bi"]


def made_up_login(rng, i):
    s = "".join(rng.choice(SYL, size=rng.integers(2, 4)))
    s = s.capitalize() if rng.random() < 0.35 else s
    return f"{s}{'-' if rng.random() < 0.3 else ''}{i}"


def main(out, seed=1):
    rng = np.random.default_rng(seed)
    os.makedirs(os.path.join(out, "users"), exist_ok=True)
    os.makedirs(os.path.join(out, "gharchive"), exist_ok=True)

    # people: one row per person; country, affiliation, activity
    people, i = [], 0
    for c, n in LISTED.items():
        for _ in range(n):
            aff = rng.random() < 0.55
            people.append(dict(pid=i, login=made_up_login(rng, i), country=c, affiliated=aff,
                               active=rng.random() < 0.6, rate=rng.gamma(1.2, 2.0),
                               prel=rng.beta(1.2, 40) * (1.2 if aff else 1.0),
                               company=((f"@{rng.choice(SYL)}{rng.choice(SYL)}" if rng.random() < 0.5 else
                                         f"{rng.choice(SYL).capitalize()}{rng.choice(SYL)} Srl") if aff else "")))
            i += 1
    people = pd.DataFrame(people)
    # second listing in another country for a few people (their events exist; they leave the sample)
    two = people.sample(60, random_state=seed)
    # list login in another case for about 2 percent
    case_flip = set(people.sample(frac=0.02, random_state=seed + 1)["pid"])

    # user lists
    for c in LISTED:
        rows = []
        for _, p in people[people["country"] == c].iterrows():
            login = p["login"].swapcase() if p["pid"] in case_flip else p["login"]
            rows.append(dict(login=login,
                             name="" if rng.random() < 0.3 else f"{rng.choice(SYL).capitalize()}{rng.choice(SYL)} "
                                                                  f"{rng.choice(SYL).capitalize()}{rng.choice(SYL)}",
                             location=rng.choice(CITIES[c]) or c.capitalize(),
                             company=p["company"],
                             followers=int(rng.negative_binomial(1, 0.03)),
                             following=int(rng.negative_binomial(1, 0.05)),
                             repositories=int(rng.negative_binomial(1, 0.04)),
                             createdAt=(dt.datetime(2008, 3, 1) + dt.timedelta(days=int(rng.integers(0, 5400)),
                                        seconds=int(rng.integers(0, 86400)))).strftime("%Y-%m-%dT%H:%M:%SZ"),
                             updatedAt=(dt.datetime(2023, 3, 1) + dt.timedelta(days=int(rng.integers(0, 40)),
                                        seconds=int(rng.integers(0, 86400)))).strftime("%Y-%m-%dT%H:%M:%SZ")))
        for _, p in two[two["country"] != c].iterrows():
            if rng.random() < 1 / 3:
                rows.append(dict(rows[0], login=p["login"], company=p["company"]))
        rep = [dict(r) for r in rows[: max(1, len(rows) // 50)]]      # listed twice in one country
        rows = rows + rep
        order = rng.permutation(len(rows))
        d = pd.DataFrame([rows[k] for k in order])
        d.index = range(len(d))
        d.to_csv(os.path.join(out, "users", f"github_users_merged_{c}.csv"))

    listed = {}
    for c in LISTED:
        d = pd.read_csv(os.path.join(out, "users", f"github_users_merged_{c}.csv"), dtype=str, keep_default_na=False)
        for k in d["login"].str.lower().unique():
            listed.setdefault(k, set()).add(c)

    # events, by local time (UTC+2), kept when their UTC time is inside the window
    ev = []
    t0 = dt.datetime(2023, 3, 27)
    hours_w = np.array([1, 1, 0.5, 0.3, 0.3, 0.4, 1, 2, 4, 6, 7, 7, 6, 6, 7, 7, 6, 5, 4, 3, 3, 3, 2, 1.5])
    hours_w = hours_w / hours_w.sum()
    for _, p in people.iterrows():
        if not p["active"]:
            continue
        for dd in range(-1, (LAST - FIRST).days + 2):
            local_day = FIRST + dt.timedelta(days=dd)
            wk = local_day.weekday() < 5
            n = rng.poisson(p["rate"] * (1.0 if wk else 0.35))
            hrs = rng.choice(24, size=n, p=hours_w)
            types = rng.choice(OTHER_TYPES, size=n, p=OTHER_P)
            for h, ty in zip(hrs, types):
                ev.append((p["pid"], ty, local_day, int(h)))
            pr = p["prel"] * (1.0 if wk else 0.4)
            # the planted drop is set on UTC days; releases are placed in local hours 9 to 18 (UTC 7 to 16)
            if (p["country"] == "italy" and p["affiliated"] and local_day.isoformat() in BAN_DAYS):
                pr *= PLANTED_MULT
            if rng.random() < pr:
                for _ in range(1 if rng.random() < 0.75 else 2):
                    ev.append((p["pid"], "ReleaseEvent", local_day, int(rng.integers(9, 19))))
    # actors in no list
    for j in range(3000):
        login = f"zz{rng.choice(SYL)}{j}"
        for _ in range(int(rng.poisson(20))):
            ev.append((-1 - j, str(rng.choice(OTHER_TYPES + ["ReleaseEvent"])),
                       FIRST + dt.timedelta(days=int(rng.integers(0, 16))), int(rng.integers(0, 24))))
    ev = pd.DataFrame(ev, columns=["pid", "type", "local_day", "local_hour"])
    sec = rng.integers(0, 3600, size=len(ev))
    utc = [dt.datetime.combine(d, dt.time(h)) - dt.timedelta(hours=2) + dt.timedelta(seconds=int(s))
           for d, h, s in zip(ev["local_day"], ev["local_hour"], sec)]
    ev["utc"] = utc
    ev = ev[(ev["utc"] >= t0) & (ev["utc"] < dt.datetime(2023, 4, 12))].copy()
    logins = dict(zip(people["pid"], people["login"]))
    ev["login"] = [logins.get(p, f"zzactor{-p}") for p in ev["pid"]]
    ev = ev.sort_values("utc")

    # hourly files
    ev["fname"] = [f"{u.date().isoformat()}-{u.hour}.json.gz" for u in ev["utc"]]
    day = FIRST
    eid = 27000000000
    while day <= LAST:
        for h in range(24):
            name = f"{day.isoformat()}-{h}.json.gz"
            sub = ev[ev["fname"] == name]
            with gzip.open(os.path.join(out, "gharchive", name), "wt", encoding="utf-8") as f:
                for _, e in sub.iterrows():
                    eid += 1
                    aid = 10_000_000 + abs(int(e["pid"]))
                    rec = {"id": str(eid), "type": e["type"],
                           "actor": {"id": aid, "login": e["login"], "display_login": e["login"], "gravatar_id": "",
                                     "url": f"https://api.github.com/user/{aid}",
                                     "avatar_url": f"https://avatars.githubusercontent.com/u/{aid}?"},
                           "repo": {"id": aid * 3, "name": f"{e['login']}/proj{aid % 7}",
                                    "url": f"https://api.github.com/repos/{e['login']}/proj{aid % 7}"},
                           "payload": {"action": "published"} if e["type"] == "ReleaseEvent" else {},
                           "public": True, "created_at": e["utc"].strftime("%Y-%m-%dT%H:%M:%SZ")}
                    f.write(json.dumps(rec) + "\n")
        day += dt.timedelta(days=1)

    # truth, from the generator's own records (UTC days)
    lp = ev[ev["pid"] >= 0].copy()
    lp["key"] = lp["login"].str.lower()
    lp["day"] = [u.date().isoformat() for u in lp["utc"]]
    out_types = ["PushEvent", "PullRequestEvent", "PullRequestReviewCommentEvent", "CommitCommentEvent",
                 "CreateEvent", "IssuesEvent"]
    g = lp.groupby(["key", "day"])["type"]
    truth = pd.DataFrame({"n_events": g.size(),
                          "n_release": g.apply(lambda s: int((s == "ReleaseEvent").sum())),
                          "Output": g.apply(lambda s: int(s.isin(out_types).sum())),
                          "PushPull": g.apply(lambda s: int(s.isin(["PushEvent", "PullRequestEvent"]).sum()))})
    truth.reset_index().to_csv(os.path.join(out, "truth_user_day.csv"), index=False)
    tu = people.assign(key=people["login"].str.lower())
    active_keys = set(lp["key"])
    tu["listed_in"] = ["|".join(sorted(listed.get(k, []))) for k in tu["key"]]
    tu["has_event_in_window"] = tu["key"].isin(active_keys)
    tu[["key", "country", "affiliated", "listed_in", "has_event_in_window"]].to_csv(
        os.path.join(out, "truth_users.csv"), index=False)
    print(f"made-up inputs in {out}: {len(people)} people, {len(ev)} events")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
