"""Replicate-level intervals, paired comparisons and trace integrity checks."""

from hashlib import sha256

import numpy as np
import pandas as pd
from scipy.stats import t

from experiments.study import designs, scenarios
from simulator.workflow import NODES

GROUP = ["family", "case", "mode", "servers", "rate", "delay", "service", "capacity", "load", "end"]
METRICS = ["response", "p50", "p95", "p99", "throughput", "population", "little_n",
           "sync_gap", "tool_span", "Search_slow", "Code_slow", "Data_slow",
           "remaining", "unfinished", "later_response", *[f"part{i}" for i in range(5)]]
METRICS += [f"{name}_{metric}" for name in NODES
            for metric in ("queue", "wait", "utilization", "backlog", "growth")]


def validate(cfg, runs):
    keys = ["phase", *GROUP]
    if runs.duplicated(keys+["rep"]).any():
        raise ValueError("duplicate replication")
    if not (runs.seed == runs.phase.map(cfg["seeds"])).all():
        raise ValueError("seed mismatch")
    for phase, subset in runs.groupby("phase"):
        n = cfg["repetitions"][phase]
        if not subset.rep.between(0, n-1).all() or not subset.groupby(GROUP).size().eq(n).all():
            raise ValueError("incomplete replications")
    for case in scenarios(cfg):
        group = runs[(runs.family == case.family) & (runs.case == case.case)
                     & (runs.servers == case.vector) & (runs["mode"] == case.mode)
                     & (runs.service == case.service) & (runs.delay == case.delay)]
        if group.empty or not group.rate.eq(case.rate).all():
            raise ValueError(f"missing scenario {case}")
    if not cfg["pilot"] and cfg["seeds"]["evaluation"] == cfg["seeds"]["search"]:
        raise ValueError("search and evaluation must use different seeds")
    stable = runs.load < 1
    if runs.loc[stable, ["response", "p99"]].isna().any().any() or runs.loc[~stable, "response"].notna().any():
        raise ValueError("incorrect steady-state classification")
    if not (runs.initial.fillna(0)+runs.arrivals-runs.departures == runs.remaining).all():
        raise ValueError("parent flow mismatch")
    if not runs[[n+"_utilization" for n in NODES]].apply(lambda x: x.between(0, 1+1e-9)).all().all():
        raise ValueError("invalid utilization")
    parallel = runs.loc[stable & (runs["mode"] == "parallel")]
    np.testing.assert_allclose(parallel[["Search_slow", "Code_slow", "Data_slow"]].sum(axis=1), 1)
    if (~stable).any():
        windows = runs.loc[~stable].groupby("trace").end.apply(lambda x: sorted(x))
        if any(values != cfg["snapshots"] for values in windows):
            raise ValueError("incomplete transient windows")


def summarize(runs):
    grouped = runs.groupby(GROUP)[METRICS]
    mean = grouped.mean()
    n = grouped.size()
    half = grouped.std().mul(t.ppf(.975, n-1)/np.sqrt(n), axis=0)
    return pd.concat([n.rename("repeats"), mean, half.add_suffix("_half")], axis=1).reset_index()


def difference(x):
    return x.mean(), t.ppf(.975, len(x)-1)*x.std(ddof=1)/np.sqrt(len(x))


def paired(runs, seed):
    rng = np.random.default_rng([seed, 5000])
    rows = []
    for key, data in runs[runs.family.isin(["E2", "E5"])].groupby(["family", "rate", "delay", "service"]):
        serial, parallel = [data[data["mode"] == m].set_index("rep").sort_index()
                            for m in ("serial", "parallel")]
        if not serial.arrivals.equals(parallel.arrivals):
            raise ValueError("inconsistent pairs")
        a, b = serial.response.to_numpy(), parallel.response.to_numpy()
        picks = rng.integers(0, len(a), size=(5000, len(a)))
        ratios = a[picks].mean(axis=1)/b[picks].mean(axis=1)
        lo, hi = np.quantile(ratios, [.025, .975])
        row = dict(zip(["family", "rate", "delay", "service"], key))
        row.update(speedup=a.mean()/b.mean(), low=lo, high=hi)
        for metric in ("response", "p50", "p95", "p99", "throughput"):
            row[metric+"_diff"], row[metric+"_half"] = difference(serial[metric]-parallel[metric])
        rows.append(row)
    return pd.DataFrame(rows)


def compare_choices(folder, cfg, runs, summary):
    choices = pd.read_csv(folder/"raw/choices.csv")
    candidates = pd.read_csv(folder/"raw/candidates.csv")
    search = runs[runs.phase == "search"]
    evaluated = runs[(runs.phase == "evaluation") & (runs.family == "E4")]
    table = summary[summary.family == "E4"].merge(choices, on=["case", "servers", "capacity"])
    for case, budget in designs(cfg):
        from math import comb
        all_vectors = candidates[candidates.case == case.case]
        stable = all_vectors[all_vectors.stable].set_index("servers")
        if len(all_vectors) != comb(budget-1, 4):
            raise ValueError("incomplete enumeration")
        chosen = choices[choices.case == case.case].set_index("strategy")
        scores = search[search.case == case.case].groupby("servers")[["response", "p95", "p99"]].mean()
        np.testing.assert_allclose(scores.sort_index(), stable[scores.columns].sort_index())
        for name in scores:
            if scores[name].idxmin() != chosen.loc["min_"+name, "servers"]:
                raise ValueError("winner mismatch")
        holdout = evaluated[(evaluated.case == case.case) & (evaluated.load < 1)]
        if not set(chosen.servers).issubset(evaluated[evaluated.case == case.case].servers):
            raise ValueError("missing holdout")
        if not holdout.groupby("rep").arrivals.nunique().eq(1).all():
            raise ValueError("inconsistent holdout cohorts")
        for metric in scores:
            values = holdout.pivot(index="rep", columns="servers", values=metric)
            baseline = values[chosen.loc["min_"+metric, "servers"]]
            for vector in values:
                mask = (table.case == case.case) & (table.servers == vector)
                delta, half = difference(values[vector]-baseline)
                table.loc[mask, metric+"_minus_selected"] = delta
                table.loc[mask, metric+"_diff_half"] = half
    return table


def analyze(folder, cfg, runs):
    validate(cfg, runs)
    out = folder/"processed"
    out.mkdir(exist_ok=True)
    observed = runs[runs.phase != "search"]
    summary = summarize(observed)
    summary[summary.load < 1].dropna(axis=1, how="all").to_csv(out/"steady.csv", index=False)
    summary[summary.load >= 1].dropna(axis=1, how="all").to_csv(out/"transient.csv", index=False)
    ratios = paired(observed, cfg["seeds"]["evaluation"])
    ratios.to_csv(out/"paired.csv", index=False)
    if cfg["pilot"]:
        return
    choices = compare_choices(folder, cfg, runs, summary)
    choices.dropna(axis=1, how="all").to_csv(out/"allocation.csv", index=False)
    from experiments.study_figures import draw
    draw(folder, summary, ratios, choices)


def verify(folder, cfg, runs):
    validate(cfg, runs)
    distinct = runs.drop_duplicates("trace")
    for row in distinct.itertuples():
        path = folder/"raw"/row.trace
        if sha256(path.read_bytes()).hexdigest() != row.sha256:
            raise ValueError(f"trace digest mismatch: {path}")
    print(f"Verified {len(distinct)} trace digests, seeds, replication grids and flow balances")
