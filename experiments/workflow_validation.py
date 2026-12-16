"""Paired network checks for phase 2, not the full RQ1 sweep."""

import heapq
import math

import numpy as np

from simulator.workflow import NODES, simulate_workflow, workflow_metrics
from simulator.workload import workflow_requests
from theory.workflow import references


def jobs(config, raw):
    if config["repetitions"] < 2 or config["warmup"] < 0 or config["observations"] < 1:
        raise ValueError("invalid sampling plan")
    for scenario, case in enumerate(config["cases"]):
        if not (0 < case["rate"] < math.inf and 0 <= case["delay"] < math.inf):
            raise ValueError("invalid rate or delay")
        for mode in ("serial", "parallel"):
            references(mode, case["rate"], config["means"], case["servers"], case["delay"])
            for rep in range(config["repetitions"]):
                yield config, raw, scenario, mode, rep


def verify_schedule(trace, delay):
    """Reconstruct the DAG in topological order for continuous random arrivals."""
    v = trace.visits
    finished = np.empty_like(v.finish)
    for i, c in enumerate(trace.servers):
        if i == 0:
            arrivals = v.arrival[:, 0]
        elif trace.mode == "serial":
            arrivals = finished[:, i-1] + delay
        elif i < 4:
            arrivals = finished[:, 0] + delay
        else:
            returns = finished[:, 1:4] + delay
            np.testing.assert_allclose(trace.returned, returns, rtol=0, atol=1e-8)
            arrivals = returns.max(axis=1)
        np.testing.assert_allclose(v.arrival[:, i], arrivals, rtol=0, atol=1e-8)
        free = [0.] * c
        starts = np.empty(len(arrivals))
        for j in np.argsort(arrivals, kind="stable"):
            starts[j] = max(free[0], arrivals[j])
            finished[j, i] = starts[j] + trace.demand[j, i]
            heapq.heapreplace(free, finished[j, i])
        np.testing.assert_allclose(v.start[:, i], starts, rtol=0, atol=1e-8)
        np.testing.assert_allclose(v.finish[:, i], finished[:, i], rtol=0, atol=1e-8)


def run_one(job):
    config, raw, scenario, mode, rep = job
    case = config["cases"][scenario]
    rate, servers, delay = case["rate"], case["servers"], case["delay"]
    begin = config["warmup"]/rate
    end = begin + config["observations"]/rate
    key = [config["seed"], 2, scenario, rep]
    stream = workflow_requests(rate, config["means"], key)
    trace = simulate_workflow(stream, mode, servers, delay, end=end)
    verify_schedule(trace, delay)
    overall, nodes = workflow_metrics(trace, begin, end)
    filename = f"s{scenario:02d}_{mode}_r{rep:03d}.npz"
    v = trace.visits
    data = dict(arrival=v.arrival, start=v.start, finish=v.finish, demand=trace.demand)
    if trace.returned is not None:
        data["returned"] = trace.returned
    np.savez_compressed(raw / filename, **data)
    row = dict(scenario=scenario, mode=mode, rate=rate, delay=delay, rep=rep,
               seed=config["seed"], trace=filename, begin=begin, end=end,
               simulated=len(trace.demand), **overall)
    for name in NODES:
        row.update({f"{name}_{metric}": value for metric, value in nodes[name].items()
                    if metric not in ("begin", "end")})
    return row


def validate_grid(config, runs):
    expected = [(s, m, r, cfg["seed"], cfg["cases"][s]["rate"],
                 cfg["cases"][s]["delay"]) for cfg, _, s, m, r in jobs(config, None)]
    keys = ["scenario", "mode", "rep", "seed", "rate", "delay"]
    if sorted(runs[keys].itertuples(index=False, name=None)) != sorted(expected):
        raise ValueError("network grid incomplete or inconsistent")
    if not runs.groupby(["scenario", "rep"]).arrivals.nunique().eq(1).all():
        raise ValueError("unpaired arrival counts")


def summarize(config, runs):
    import pandas as pd
    from scipy.stats import t

    validate_grid(config, runs)
    rows = []
    for (scenario, mode), group in runs.groupby(["scenario", "mode"]):
        case = config["cases"][scenario]
        stage, total, isolated = references(mode, case["rate"], config["means"],
                                             case["servers"], case["delay"])
        targets = {f"{name}_response": target for name, target in zip(NODES, stage)}
        targets.update(response=total, throughput=case["rate"], p50=None, p95=None, p99=None)
        if mode == "parallel":
            targets.update(sync_gap=None, tool_span=None, Search_slow=None,
                           Code_slow=None, Data_slow=None)
        for metric, target in targets.items():
            values = group[metric]
            if not np.isfinite(values).all():
                raise ValueError(f"missing observations for {metric}")
            mean = values.mean()
            half = t.ppf(.975, len(values)-1) * values.std() / math.sqrt(len(values))
            rows.append(dict(scenario=scenario, mode=mode, rate=case["rate"],
                             delay=case["delay"], metric=metric, repeats=len(values),
                             mean=mean, low=mean-half, high=mean+half, theory=target,
                             isolated_limit=isolated if metric == "response" else None,
                             rel_error=abs(mean-target)/target if target else None))
    return pd.DataFrame(rows)


def verify(folder, config, runs):
    from itertools import islice

    from simulator.engine import Trace
    from simulator.workflow import WorkflowTrace

    validate_grid(config, runs)
    for row in runs.itertuples():
        case = config["cases"][row.scenario]
        with np.load(folder / "raw" / row.trace) as data:
            v = Trace(data["arrival"], data["start"], data["finish"])
            trace = WorkflowTrace(row.mode, case["servers"], v,
                                  data["demand"], data.get("returned"))
        stream = workflow_requests(row.rate, config["means"], [row.seed, 2, row.scenario, row.rep])
        arrivals, demands = zip(*islice(stream, row.simulated))
        np.testing.assert_array_equal(v.arrival[:, 0], arrivals)
        np.testing.assert_array_equal(trace.demand, demands)
        # No ungenerated background arrival may precede the last tracked completion.
        last = v.finish[v.arrival[:, 0] < row.end, 4].max()
        if next(stream)[0] < max(last, row.end):
            raise ValueError("incomplete background stream")
        verify_schedule(trace, row.delay)
        stats, stages = workflow_metrics(trace, row.begin, row.end)
        for name, metrics in stages.items():
            stats.update({f"{name}_{key}": value for key, value in metrics.items()
                          if key not in ("begin", "end")})
        for key, value in stats.items():
            np.testing.assert_allclose(value, getattr(row, key), rtol=1e-12, atol=1e-12)
    print(f"Verified inputs, background, five stages and metrics for {len(runs)} workflows")
