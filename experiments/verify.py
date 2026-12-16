"""Rebuild each FCFS schedule independently using a heap of release times."""

import argparse
from hashlib import sha256
import heapq
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from simulator.engine import Trace
from simulator.metrics import measure
from simulator.workload import poisson_workload


def verify(folder):
    manifest = json.loads((folder / "manifest.json").read_text())
    if manifest["config_sha256"] != sha256((folder / "config.yaml").read_bytes()).hexdigest():
        raise ValueError("configuration digest mismatch")
    runs = pd.read_csv(folder / "raw/runs.csv", float_precision="round_trip")
    config = yaml.safe_load((folder / "config.yaml").read_text())
    if config["experiment"] == "study":
        from experiments import study_analysis
        return study_analysis.verify(folder, config, runs)
    if config["experiment"] == "workflow_validation":
        from experiments.workflow_validation import verify as verify_network
        return verify_network(folder, config, runs)
    total = 0
    for row in runs.itertuples():
        end = row.end + (row.begin if pd.notna(getattr(row, "later_queue", None)) else 0)
        key = [row.seed, 1, row.scenario, row.rep]
        a, d = poisson_workload(row.rate, row.mu, end, key)
        with np.load(folder / "raw" / row.trace) as data:
            np.testing.assert_array_equal(a, data["arrival"])
            np.testing.assert_array_equal(d, data["demand"])
            start, finish = data["start"], data["finish"]
        free = [0.0] * row.servers
        expected = np.empty_like(a)
        for i, (arrival, demand) in enumerate(zip(a, d)):
            expected[i] = max(free[0], arrival)
            heapq.heapreplace(free, expected[i] + demand)
        np.testing.assert_allclose(start, expected, rtol=0, atol=1e-9)
        np.testing.assert_allclose(finish, expected + d, rtol=0, atol=1e-9)
        stats = measure(Trace(a, start, finish), row.servers, row.begin, row.end)
        for name, value in stats.items():
            np.testing.assert_allclose(value, getattr(row, name), rtol=1e-12, atol=1e-12)
        total += len(a)
    print(f"Verified inputs, FCFS schedules and metrics for {len(runs)} runs ({total} requests)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    verify(parser.parse_args().folder)
