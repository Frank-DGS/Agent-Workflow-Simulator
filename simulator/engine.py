"""Single-node SimPy DES. Row index is the request ID, even after overtaking."""

from dataclasses import dataclass

import numpy as np
import simpy


@dataclass(frozen=True)
class Trace:
    arrival: np.ndarray
    start: np.ndarray
    finish: np.ndarray


class Agent:
    """One shared, non-preemptive FCFS queue with identical servers."""

    def __init__(self, env, servers):
        self.env = env
        self.resource = simpy.Resource(env, capacity=servers)

    def serve(self, duration):
        with self.resource.request() as ticket:
            yield ticket
            start = self.env.now
            yield self.env.timeout(duration)
            return start, self.env.now


def simulate(arrivals, demands, servers):
    times = np.asarray(arrivals, dtype=float)
    work = np.asarray(demands, dtype=float)
    if type(servers) is not int or servers < 1:
        raise ValueError("servers must be a positive integer")
    if (times.ndim != 1 or times.shape != work.shape or
            not np.isfinite(times).all() or not np.isfinite(work).all() or
            (times < 0).any() or (np.diff(times) < 0).any() or (work < 0).any()):
        raise ValueError("expected sorted arrivals and matching nonnegative demands")

    env = simpy.Environment()
    node = Agent(env, servers)
    trace = Trace(times, np.full_like(times, np.nan), np.full_like(times, np.nan))

    def request(i):
        trace.start[i], trace.finish[i] = yield from node.serve(float(work[i]))

    def source():
        for i, at in enumerate(times):
            yield env.timeout(float(at) - env.now)
            env.process(request(i))

    env.process(source())
    # FCFS at one isolated node prevents later arrivals delaying this cohort.
    env.run()
    if not np.isfinite(trace.finish).all():
        raise RuntimeError("incomplete request")
    return trace
