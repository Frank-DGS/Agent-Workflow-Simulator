"""Independent SimPy replay of phase-3 traces, including all E2 serial λ=0.5 baselines."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from simulator.workflow import simulate_workflow


def check(job):
    folder, row, length = job
    with np.load(folder / "raw" / row["trace"]) as data:
        a, work, start = (data[name] for name in ("arrival", "demand", "start"))
    servers = list(map(int, row["servers"].split("-")))
    t = simulate_workflow(zip(a[:length], work[:length]), row["mode"], servers, row["delay"])
    # A later parent may overtake downstream. Compare only events before the
    # first omitted external arrival, or all events for a complete replay.
    cutoff = a[length] if len(a) > length else np.inf
    expected = start[:length]
    mask = (expected < cutoff) | (t.visits.start < cutoff)
    np.testing.assert_allclose(t.visits.start[mask], expected[mask], rtol=0, atol=1e-8)
    return dict(trace=row["trace"], checked_starts=int(mask.sum()),
                complete=len(a) <= length)


def run(folder, workers):
    runs = pd.read_csv(folder/"raw/runs.csv").drop_duplicates("trace")
    jobs = []
    for row in runs.to_dict("records"):
        full = (row["family"] == "E2" and row["mode"] == "serial"
                and row["rate"] == .5 and row["delay"] == 0)
        if full or (row["phase"] == "evaluation" and row["rep"] == 0):
            jobs.append((folder, row, row["simulated"] if full else 1000))
    if not jobs:
        raise ValueError("no evaluation traces selected")
    with ProcessPoolExecutor(workers) as pool:
        results = pd.DataFrame(pool.map(check, jobs))
    results.to_csv(folder/"processed/simpy_check.csv", index=False)
    print(f"{len(results)} traces, {results.complete.sum()} complete, "
          f"{results.checked_starts.sum()} service starts verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    run(args.folder, args.workers)
