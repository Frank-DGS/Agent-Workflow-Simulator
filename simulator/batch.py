"""FCFS event schedules in topological order for the two feed-forward DAGs."""

import heapq
import numpy as np

from simulator.engine import Trace
from simulator.metrics import area
from simulator.workflow import WorkflowTrace, NODES


def schedule(arrivals, demand, servers, mode, delay):
    """One row per parent. Independent stations can be evaluated in DAG order."""
    if mode not in ("serial", "parallel") or delay < 0:
        raise ValueError("invalid topology or delay")
    if len(servers) != 5 or any(type(c) is not int or c < 1 for c in servers):
        raise ValueError("need five positive server counts")
    if demand.shape != (len(arrivals), 5) or not len(arrivals):
        raise ValueError("expected nonempty N x 5 service requirements")
    if (not np.isfinite(demand).all() or np.any(demand < 0)
            or not np.isfinite(arrivals).all() or np.any(arrivals < 0)):
        raise ValueError("invalid times")
    a, s, f = [np.empty(demand.shape, order="F") for _ in range(3)]
    returned = None
    for i, c in enumerate(servers):
        if i == 0:
            a[:, i] = arrivals
        elif mode == "serial":
            a[:, i] = f[:, i-1] + delay
        elif i < 4:
            a[:, i] = f[:, 0] + delay
        else:
            returned = f[:, 1:4] + delay
            a[:, i] = returned.max(axis=1)
        order = np.argsort(a[:, i], kind="stable")
        free = [0.] * c
        starts = []
        for at, work in zip(a[order, i].tolist(), demand[order, i].tolist()):
            start = max(free[0], at)
            heapq.heapreplace(free, start + work)
            starts.append(start)
        s[order, i] = starts
        f[:, i] = s[:, i] + demand[:, i]
    return WorkflowTrace(mode, tuple(servers), Trace(a, s, f), demand, returned)


def inputs(rate, means, key, horizon, sigma=None):
    """Replay the same 4096-request chunks as workflow_requests."""
    arrival, *services = [np.random.default_rng([*key, stream]) for stream in range(6)]
    times = []
    clock = 0.
    while clock < horizon:
        t = clock + arrival.exponential(1/rate, 4096).cumsum()
        times.append(t[t < horizon])
        clock = t[-1]
    a = np.concatenate(times)
    columns = []
    for i, (rng, mean) in enumerate(zip(services, means)):
        if sigma is None or i in (0, 4):
            work = rng.exponential(mean, len(a))
        else:
            work = rng.lognormal(np.log(mean)-sigma**2/2, sigma, len(a))
        columns.append(work)
    return a, np.column_stack(columns)


def network(rate, means, key, servers, mode, delay, end, *, transient=False, sigma=None):
    if rate <= 0 or end <= 0 or len(means) != 5 or min(means) <= 0:
        raise ValueError("invalid workload or window")
    horizon = end if transient else end + 128/rate
    while True:
        a, work = inputs(rate, means, key, horizon, sigma)
        trace = schedule(a, work, servers, mode, delay)
        if transient:
            return trace
        # Later arrivals cannot change the trajectory before horizon.
        last = trace.visits.finish[a < end, 4].max()
        if last <= horizon:
            return trace
        horizon = last + 128/rate


def snapshot(trace, end, previous=0.):
    """Left limits and time averages from an initially empty finite run."""
    v = trace.visits
    count = int((v.arrival[:, 0] < end).sum())
    departures = int((v.finish[:, 4] < end).sum())
    row = dict(arrivals=count, departures=departures, throughput=departures/end,
               remaining=count-departures, unfinished=(count-departures)/count)
    for i, name in enumerate(NODES):
        a, s, f = v.arrival[:, i], v.start[:, i], v.finish[:, i]
        def waiting(t):
            return int(((a < t) & (s >= t)).sum())
        row[name+"_backlog"] = waiting(end)
        row[name+"_growth"] = (waiting(end)-waiting(previous))/(end-previous)
        row[name+"_queue"] = area(a, s, 0, end)/end
        row[name+"_utilization"] = area(s, f, 0, end)/(trace.servers[i]*end)
    return row
