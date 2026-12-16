"""Two fixed logical DAGs. Matrix entry [request_id, node_id] identifies a visit."""

from dataclasses import dataclass
import math
from typing import NamedTuple

import numpy as np
import simpy

from simulator.engine import Agent, Trace
from simulator.metrics import area, measure

NODES = ("Planner", "Search", "Code", "Data", "Summary")
TOOLS = (1, 2, 3)
EDGES = {
    "serial": ((0, 1), (1, 2), (2, 3), (3, 4)),
    "parallel": ((0, 1), (0, 2), (0, 3), (1, 4), (2, 4), (3, 4)),
}


def link_delays(mode, delay):
    """Uniform seconds or a complete per-edge mapping, e.g. Planner->Search."""
    if mode not in EDGES:
        raise ValueError("unknown topology")
    names = {edge: f"{NODES[edge[0]]}->{NODES[edge[1]]}" for edge in EDGES[mode]}
    if isinstance(delay, dict):
        if set(delay) != set(names.values()):
            raise ValueError(f"expected links {list(names.values())}")
        links = {edge: delay[name] for edge, name in names.items()}
    else:
        links = dict.fromkeys(names, delay)
    if not all(math.isfinite(d) and d >= 0 for d in links.values()):
        raise ValueError("delays must be finite and nonnegative")
    return links


class _Request(NamedTuple):
    arrival: list
    start: list
    finish: list
    demand: tuple
    returned: list


@dataclass(frozen=True)
class WorkflowTrace:
    mode: str
    servers: tuple
    visits: Trace  # arrival, start, finish each have shape (requests, 5)
    demand: np.ndarray
    returned: np.ndarray | None  # three result delivery times, indexed by parent


def simulate_workflow(requests, mode, servers, delay=0., *, end=None):
    """Consume (arrival_time, five_demands) pairs. Infinite streams require end.

    Continue admitting background jobs until all pre-end parents have finished.
    A finite input describes the entire supplied schedule.
    """
    links = link_delays(mode, delay)
    if len(servers) != 5 or any(type(c) is not int or c < 1 for c in servers):
        raise ValueError("expected five positive integer capacities")
    if end is not None and not 0 < end < math.inf:
        raise ValueError("end must be positive and finite")
    env = simpy.Environment()
    nodes = [Agent(env, c) for c in servers]
    records = []
    pending = 0

    def visit(row, i):
        row.arrival[i] = env.now
        row.start[i], row.finish[i] = yield from nodes[i].serve(row.demand[i])

    def branch(row, i):
        yield env.timeout(links[0, i])
        yield from visit(row, i)
        yield env.timeout(links[i, 4])
        row.returned[i-1] = env.now

    def parent(row, tracked):
        nonlocal pending
        yield from visit(row, 0)
        if mode == "serial":
            for edge in EDGES[mode]:
                yield env.timeout(links[edge])
                yield from visit(row, edge[1])
        else:
            # The barrier and all three child processes belong to this parent only.
            children = [env.process(branch(row, i)) for i in TOOLS]
            yield env.all_of(children)
            yield from visit(row, 4)
        if tracked:
            pending -= 1

    def source():
        nonlocal pending
        for at, work in requests:
            if not env.now <= at < math.inf:
                raise ValueError("arrivals must be sorted, finite and nonnegative")
            yield env.timeout(float(at) - env.now)
            tracked = end is None or at < end
            if not tracked and not pending:
                break
            if len(work) != 5 or not all(0 <= d < math.inf for d in work):
                raise ValueError("expected five finite nonnegative demands")
            row = _Request([None]*5, [None]*5, [None]*5, tuple(map(float, work)), [None]*3)
            records.append(row)
            pending += int(tracked)
            env.process(parent(row, tracked))

    env.process(source())
    env.run()
    if not records:
        raise ValueError("no requests before end")
    arrival, start, finish, demand, returns = zip(*records)
    visits = Trace(*(np.asarray(x, dtype=float) for x in (arrival, start, finish)))
    if pending or not np.isfinite(visits.finish).all():
        raise RuntimeError("incomplete workflow")
    return WorkflowTrace(mode, tuple(servers), visits, np.asarray(demand),
                         np.asarray(returns) if mode == "parallel" else None)


def workflow_metrics(trace, begin, end):
    """Parent cohort latencies and independent per-node window metrics."""
    v = trace.visits
    a, f = v.arrival[:, 0], v.finish[:, 4]
    selected = (begin <= a) & (a < end)
    if not 0 <= begin < end < np.inf or not selected.any():
        raise ValueError("invalid window or empty cohort")
    elapsed = (f - a)[selected]
    p50, p95, p99 = np.quantile(elapsed, [.5, .95, .99])
    h = end - begin
    departures = int(((begin <= f) & (f < end)).sum())
    initial = int(((a < begin) & (f >= begin)).sum())
    remaining = int(((a < end) & (f >= end)).sum())
    if initial + len(elapsed) != remaining + departures:
        raise RuntimeError("parent flow imbalance")
    population = area(a, f, begin, end)/h
    out = dict(arrivals=len(elapsed), departures=departures, initial=initial,
               remaining=remaining, throughput=departures/h, response=elapsed.mean(),
               population=population, little_n=population-elapsed.sum()/h,
               p50=p50, p95=p95, p99=p99)
    if trace.returned is not None:
        reached = trace.returned[selected]
        gaps = reached.max(axis=1, keepdims=True) - reached
        slow = gaps == 0
        weight = slow / slow.sum(axis=1, keepdims=True)
        out["sync_gap"] = gaps.mean()
        out["tool_span"] = (v.arrival[selected, 4]-v.finish[selected, 0]).mean()
        for i in TOOLS:
            out[f"{NODES[i]}_gap"] = gaps[:, i-1].mean()
            out[f"{NODES[i]}_slow"] = weight[:, i-1].mean()
    stages = {}
    for i, name in enumerate(NODES):
        stage = Trace(v.arrival[:, i], v.start[:, i], v.finish[:, i])
        stages[name] = measure(stage, trace.servers[i], begin, end, allow_empty=True)
    return out, stages
