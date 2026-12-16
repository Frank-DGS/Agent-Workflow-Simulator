"""E2–E5 simulation grids. One task is one configuration and replication."""

from dataclasses import dataclass, replace
from hashlib import sha256
from time import perf_counter

import numpy as np
import pandas as pd

from simulator.allocation import allocate, allocations, capacity
from simulator.batch import network, snapshot
from simulator.workflow import workflow_metrics, NODES


@dataclass(frozen=True)
class Case:
    family: str
    case: int
    rate: float
    means: tuple
    servers: tuple = (1, 1, 1, 1, 1)
    mode: str = "parallel"
    delay: float = 0.
    service: str = "exponential"

    @property
    def bound(self):
        return capacity(self.servers, self.means)

    @property
    def vector(self):
        return "-".join(map(str, self.servers))


def scenarios(cfg):
    means = tuple(cfg["means"])
    for i, rate in enumerate(cfg["e2_rates"]):
        for delay in cfg["delays"]:
            for mode in ("serial", "parallel"):
                yield Case("E2", i, rate, means, mode=mode, delay=delay)
    for count in cfg["code_counts"]:
        servers = (1, 1, count, 1, 1)
        rates = {ratio*capacity(servers, means) for ratio in cfg["load_ratios"]}
        for rate in sorted(rates.union(cfg["absolute_rates"])):
            yield Case("E3", round(rate*1000), rate, means, servers)
    for i, rate in enumerate(cfg["sensitivity_rates"]):
        for service in cfg["services"]:
            for mode in ("serial", "parallel"):
                yield Case("E5", i, rate, means, mode=mode, service=service)


def designs(cfg):
    for i, (mode, rate, budget, swap) in enumerate(cfg["allocation_cases"]):
        means = list(cfg["means"])
        if swap:
            means[1], means[2] = means[2], means[1]
        yield Case("E4", i, rate, tuple(means), mode=mode), budget


def sampling(case, cfg, phase):
    if case.rate >= case.bound:
        return 0., cfg["snapshots"][-1], False
    if phase == "search":
        warm, length = cfg["search_window"]
    else:
        warm, length = next((w, n) for limit, w, n in cfg["windows"]
                            if case.rate/case.bound <= limit)
    if phase == "evaluation":
        if case.family == "E4":
            warm, length = cfg["allocation_window"]
        if case.service == "lognormal2" and case.rate/case.bound >= .8:
            warm, length = cfg["tail_window"]
    return warm/case.rate, (warm+length)/case.rate, phase != "search" and case.rate/case.bound >= .8


def task(args):
    case, cfg, raw, phase, rep = args
    seed = cfg["seeds"][phase]
    key = [seed, int(case.family[1]), case.case, rep]
    begin, end, double = sampling(case, cfg, phase)
    transient = case.rate >= case.bound
    sigma = {"exponential": None, "constant": 0., "lognormal1": np.sqrt(np.log(2)),
             "lognormal2": np.sqrt(np.log(5))}[case.service]
    tic = perf_counter()
    trace = network(case.rate, case.means, key, case.servers, case.mode, case.delay,
                    end+begin if double else end, transient=transient, sigma=sigma)
    v = trace.visits
    base = dict(family=case.family, case=case.case, phase=phase, rep=rep, seed=seed,
                servers=case.vector, mode=case.mode, rate=case.rate, delay=case.delay,
                service=case.service, capacity=case.bound, load=case.rate/case.bound,
                begin=begin, end=end, simulated=len(trace.demand))
    if transient:
        rows = []
        previous = 0
        for horizon in cfg["snapshots"]:
            rows.append({**base, **snapshot(trace, horizon, previous), "end": horizon})
            previous = horizon
    else:
        stats, nodes = workflow_metrics(trace, begin, end)
        for name, node in nodes.items():
            for metric in ("wait", "queue", "utilization", "queue_area", "busy_area",
                           "arrivals", "departures", "little_q"):
                stats[name+"_"+metric] = node[metric]
        if double:
            a, f = v.arrival[:, 0], v.finish[:, 4]
            later = (2*begin <= a) & (a < end+begin)
            stats["later_response"] = (f-a)[later].mean()
            # Sum of the five time-weighted waiting queues over each fifth.
            from simulator.metrics import area
            edges = np.linspace(begin, end, 6)
            for i, (l, r) in enumerate(zip(edges, edges[1:])):
                stats[f"part{i}"] = area(v.arrival, v.start, l, r)/(r-l)
        rows = [{**base, **stats}]
    elapsed = perf_counter()-tic
    filename = (f"{phase}_{case.family}_{case.case}_{case.mode}_{case.vector}_"
                f"{case.service}_{case.delay}_{rep}.npz")
    # Lossless sufficient trace: other event times follow by adding work and delays.
    path = raw / filename
    np.savez(path, arrival=v.arrival[:, 0], demand=trace.demand, start=v.start)
    digest = sha256(path.read_bytes()).hexdigest()
    for row in rows:
        row.update(trace=filename, sha256=digest, seconds=elapsed)
    return rows


def execute(pool, cfg, raw, phase, cases):
    count = cfg["repetitions"][phase]
    jobs = [(case, cfg, raw, phase, i) for case in cases for i in range(count)]
    return pd.DataFrame(row for batch in pool.map(task, jobs) for row in batch)


def study(pool, cfg, raw):
    phase = "pilot" if cfg["pilot"] else "evaluation"
    cases = list(scenarios(cfg))
    if cfg["pilot"]:
        for case, budget in designs(cfg):
            for vector in dict.fromkeys(allocate(s, budget, case.means)
                                        for s in ("uniform", "proportional", "greedy")):
                cases.append(replace(case, servers=vector))
    batches = [execute(pool, cfg, raw, phase, cases)]
    if not cfg["pilot"] and cfg["allocation_cases"]:
        batches.extend(optimize(pool, cfg, raw))
    return pd.concat(batches, ignore_index=True)


def optimize(pool, cfg, raw):
    """Screen every stable vector, then freeze winners before held-out evaluation."""
    choices, candidates, searches, evaluation = [], [], [], []
    for case, budget in designs(cfg):
        def record(strategy, vector, elapsed):
            choices.append(dict(case=case.case, budget=budget, strategy=strategy,
                                servers=replace(case, servers=vector).vector,
                                capacity=capacity(vector, case.means), seconds=elapsed))
            return vector

        selected = set()
        for strategy in ("uniform", "proportional", "greedy"):
            tic = perf_counter()
            vector = allocate(strategy, budget, case.means)
            selected.add(record(strategy, vector, perf_counter()-tic))

        tic = perf_counter()
        grid = [replace(case, servers=v) for v in allocations(budget)]
        stable = [x for x in grid if x.rate < x.bound]
        if not stable:
            raise ValueError("no stable candidate")
        best = max(grid, key=lambda x: x.bound)
        selected.add(record("capacity", best.servers, perf_counter()-tic))
        sample = execute(pool, cfg, raw, "search", stable)
        searches.append(sample)
        scores = sample.groupby("servers")[["response", "p95", "p99"]].mean()
        for item in grid:
            candidates.append(dict(case=case.case, servers=item.vector, capacity=item.bound,
                                   stable=item.rate < item.bound,
                                   **(scores.loc[item.vector].to_dict()
                                      if item.rate < item.bound else {})))
        elapsed = perf_counter()-tic
        for name in scores:
            winner = tuple(map(int, scores[name].idxmin().split("-")))
            selected.add(record("min_"+name, winner, elapsed))
        if budget == 8:
            selected.update(x.servers for x in stable if x.bound == best.bound)
        evaluation.extend(replace(case, servers=v) for v in sorted(selected))
    pd.DataFrame(choices).to_csv(raw / "choices.csv", index=False)
    pd.DataFrame(candidates).to_csv(raw / "candidates.csv", index=False)
    yield pd.concat(searches, ignore_index=True)
    yield execute(pool, cfg, raw, "evaluation", evaluation)
