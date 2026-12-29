"""From user lists and GH Archive hourly files to Table 1 of Kreitmeir and Raschky (2023), arXiv 2304.09339 v1.

Steps: (1) read the user lists of the treated and control countries; (2) read the hourly event files of the data
window and keep the events of listed users; (3) count events by user and day; (4) keep the sample users and build the
balanced user-day panel of each panel of Table 1; (5) estimate Y = a_i + b Treat x Post + c Post with errors
clustered by user; (6) the event study of equation 1 (diagnostic).
"""
import datetime as dt
import gzip
import json
import os

import numpy as np
import pandas as pd

import settings as S


class InputMissing(SystemExit):
    pass


# ---------------------------------------------------------------- (1) user lists
def read_users(users_dir, countries):
    frames = []
    for c in countries:
        path = os.path.join(users_dir, f"github_users_merged_{c}.csv")
        if not os.path.exists(path):
            raise InputMissing(f"STOP: user list missing: {path}")
        d = pd.read_csv(path, index_col=0, dtype=str, keep_default_na=False)
        need = ["login", "company", "followers", "repositories", "createdAt"]
        miss = [k for k in need if k not in d.columns]
        if miss:
            raise InputMissing(f"STOP: {path} lacks columns {miss}")
        d = d[d["login"].str.strip() != "login"]          # repeated header lines, if any
        d = d[d["login"].str.strip() != ""]
        d = d.assign(country=c, login=d["login"].str.strip())
        frames.append(d)
    u = pd.concat(frames, ignore_index=True)
    u["key"] = u["login"].str.lower() if S.LOGIN_CASE_INSENSITIVE else u["login"]
    u = u.drop_duplicates(["key", "country"], keep="first")
    n_countries = u.groupby("key")["country"].nunique()
    two = n_countries[n_countries > 1].index
    if S.DROP_LOGINS_IN_TWO_COUNTRIES:
        u = u[~u["key"].isin(two)]
    else:
        u = u.drop_duplicates("key", keep="first")
    u["treat"] = u["country"].isin(S.TREATED).astype(int)
    u["affiliated"] = (u[S.AFFILIATION_FIELD].str.strip() != "").astype(int)
    return u.set_index("key"), len(two)


# ---------------------------------------------------------------- (2) events
def hour_files(first, last):
    d0, d1 = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    day = d0
    while day <= d1:
        for h in range(24):
            yield f"{day.isoformat()}-{h}.json.gz"
        day += dt.timedelta(days=1)


def read_events(gh_dir, keys, first, last):
    """Events of listed users. GH Archive hours are UTC; with DAY_CLOCK local the window is widened by the offset."""
    d0 = dt.date.fromisoformat(first)
    d1 = dt.date.fromisoformat(last)
    if S.DAY_CLOCK == "local":
        d0 -= dt.timedelta(days=1)
    rows = []
    for name in hour_files(d0.isoformat(), d1.isoformat()):
        path = os.path.join(gh_dir, name)
        if not os.path.exists(path):
            if S.DAY_CLOCK == "local" and name.startswith(d0.isoformat()):
                continue                                # the extra day before the window is optional
            raise InputMissing(f"STOP: GH Archive hour file missing: {path}")
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                e = json.loads(line)
                login = e["actor"]["login"]
                k = login.lower() if S.LOGIN_CASE_INSENSITIVE else login
                if k in keys:
                    rows.append((k, e["type"], e["created_at"]))
    ev = pd.DataFrame(rows, columns=["key", "type", "created_at"])
    t = pd.to_datetime(ev["created_at"], utc=True)
    if S.DAY_CLOCK == "local":
        t = t + pd.Timedelta(hours=S.LOCAL_OFFSET_HOURS)
    ev["day"] = t.dt.strftime("%Y-%m-%d")
    return ev[(ev["day"] >= first) & (ev["day"] <= last)]


# ---------------------------------------------------------------- (3) user-day counts
def user_day_counts(ev):
    e = ev.assign(n_events=1,
                  n_release=(ev["type"] == S.RELEASE_TYPE).astype(int),
                  Output=ev["type"].isin(S.OUTPUT_TYPES).astype(int),
                  PushPull=ev["type"].isin(S.PUSHPULL_TYPES).astype(int))
    return e.groupby(["key", "day"])[["n_events", "n_release", "Output", "PushPull"]].sum()


# ---------------------------------------------------------------- (4) sample and panel
def sample_keys(users, counts, all_panel_days):
    if S.SAMPLE_RULE == "all_listed":
        return users.index
    if S.SAMPLE_RULE == "active_in_window":
        active = counts.index.get_level_values("key").unique()
    elif S.SAMPLE_RULE == "active_in_panel_days":
        c = counts[counts.index.get_level_values("day").isin(all_panel_days)]
        active = c.index.get_level_values("key").unique()
    else:
        raise ValueError(S.SAMPLE_RULE)
    return users.index[users.index.isin(active)]


def build_panel(users, counts, keys, days):
    if S.BALANCED_PANEL:
        idx = pd.MultiIndex.from_product([keys, days], names=["key", "day"])
        p = counts.reindex(idx).fillna(0)
    else:
        c = counts[counts.index.get_level_values("key").isin(keys)]
        p = c[c.index.get_level_values("day").isin(days)]
    p = p.reset_index()
    p["Release"] = (p["n_release"] > 0).astype(float) if S.RELEASE_AS_INDICATOR else p["n_release"].astype(float)
    p["Events"] = np.log(p["n_events"] + S.EVENTS_LOG_SHIFT)
    p = p.join(users[["treat", "affiliated", "country"]], on="key")
    return p


# ---------------------------------------------------------------- (5) estimation
def fe_ols_cluster(y, X, groups):
    """OLS with group effects absorbed (within transformation), errors clustered by the same groups."""
    df = pd.DataFrame(X).assign(_y=y, _g=groups)
    cols = list(range(X.shape[1]))
    dm = df.groupby("_g")[cols + ["_y"]].transform("mean")
    Xd = (df[cols] - dm[cols]).to_numpy(float)
    yd = (df["_y"] - dm["_y"]).to_numpy(float)
    XtX_inv = np.linalg.inv(Xd.T @ Xd)
    b = XtX_inv @ Xd.T @ yd
    u = yd - Xd @ b
    sc = pd.DataFrame(Xd * u[:, None]).groupby(groups).sum().to_numpy()
    meat = sc.T @ sc
    V = XtX_inv @ meat @ XtX_inv
    N, K, G = len(y), X.shape[1], len(np.unique(groups))
    if S.SMALL_SAMPLE == "stata_xtreg":
        V *= G / (G - 1) * (N - 1) / (N - K)
    return b, np.sqrt(np.diag(V)), N, G


def did(p, pre, post, outcome):
    q = p[p["day"].isin(pre + post)].copy()
    q["post"] = q["day"].isin(post).astype(float)
    q["tp"] = q["treat"] * q["post"]
    X = q[["tp", "post"]].to_numpy(float)
    b, se, N, G = fe_ols_cluster(q[outcome].to_numpy(float), X, q["key"].to_numpy())
    if S.PERCENT_BASE == "sample":
        base = q[outcome].mean()
    else:
        base = q.loc[(q["treat"] == 1) & (q["post"] == 0), outcome].mean()
    m = q.groupby(["treat", "post"])[outcome].mean()
    did_means = (m[(1, 1)] - m[(1, 0)]) - (m[(0, 1)] - m[(0, 0)])
    return dict(b=b[0], se=se[0], b_post=b[1], se_post=se[1], N=N, users=G, base=base,
                pct=100 * b[0] / base, did_of_means=did_means)


# ---------------------------------------------------------------- (6) event study (diagnostic)
def event_study(p, outcome):
    days = [v for v in S.EVENT_DAYS.values()]
    q = p[p["day"].isin(days)].copy()
    taus = [k for k in S.EVENT_DAYS if k != "ref"]
    cols, names = [], []
    for k in taus:
        cols.append(((q["day"] == S.EVENT_DAYS[k]) & (q["treat"] == 1)).astype(float).to_numpy())
        names.append(f"tau{k}")
    for d in days[1:]:                                  # day effects, first day left out
        cols.append((q["day"] == d).astype(float).to_numpy())
        names.append(f"day_{d}")
    X = np.column_stack(cols)
    b, se, N, G = fe_ols_cluster(q[outcome].to_numpy(float), X, q["key"].to_numpy())
    return [(t, b[i], se[i]) for i, t in enumerate(taus)], N
