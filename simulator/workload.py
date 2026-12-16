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
