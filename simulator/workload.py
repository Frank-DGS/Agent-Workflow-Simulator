"""Independent arrival and service streams, indexed by request ID."""

import math

import numpy as np


def poisson_workload(rate, mu, end, seed_key):
    if not all(math.isfinite(x) and x > 0 for x in (rate, mu, end)):
        raise ValueError("rates and horizon must be positive and finite")
    arrivals, service = [
        np.random.default_rng(np.random.SeedSequence([*seed_key, stream]))
        for stream in (0, 1)
    ]
    # Draw in chunks until the first arrival outside the half-open window.
    chunks = []
    clock = 0.0
    while clock < end:
        times = clock + arrivals.exponential(1 / rate, size=4096).cumsum()
        chunks.append(times[times < end])
        clock = times[-1]
    times = np.concatenate(chunks)
    return times, service.exponential(1 / mu, size=len(times))


def workflow_requests(rate, means, seed_key):
    """Infinite Poisson stream. One independent exponential stream per node."""
    if len(means) != 5 or not all(0 < x < math.inf for x in (rate, *means)):
        raise ValueError("expected a positive rate and five positive service means")
    arrivals, *service = [
        np.random.default_rng(np.random.SeedSequence([*seed_key, stream]))
        for stream in range(6)
    ]
    clock = 0.
    while True:
        times = clock + arrivals.exponential(1/rate, size=4096).cumsum()
        work = np.column_stack([rng.exponential(m, size=4096)
                                for rng, m in zip(service, means)])
        yield from zip(times, work)
        clock = times[-1]
