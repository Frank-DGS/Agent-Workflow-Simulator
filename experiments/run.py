"""Run an experiment grid with reproducible, process-independent random streams."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from importlib.metadata import version
from itertools import product
import json
from pathlib import Path
import platform

import numpy as np
import pandas as pd
import yaml

from simulator.engine import simulate
from simulator.metrics import area, measure
from simulator.workload import poisson_workload
from theory.queueing import mmc


def jobs(config, raw):
    if config["experiment"] != "exp1":
        raise ValueError("only exp1 is implemented")
    for name in ("warmup", "observations", "repetitions", "seed"):
        if type(config[name]) is not int or config[name] < (0 if name in ("seed", "warmup") else 1):
            raise ValueError(name)
    if config["repetitions"] < 2:
        raise ValueError("need multiple repetitions for confidence intervals")
    for name in ("servers", "mu", "rho"):
        values = config[name]
        if not values or len(set(values)) != len(values):
            raise ValueError(f"{name} must be nonempty and unique")
    grid = product(config["servers"], config["mu"], config["rho"])
    for scenario, (c, mu, rho) in enumerate(grid):
        if not 0 < rho < 1:
            raise ValueError("E1 requires 0 < rho < 1")
        mmc(c*mu*rho, mu, c)
        for rep in range(config["repetitions"]):
            yield config, raw, scenario, c, mu, rho, rep


def run_one(job):
    config, raw, scenario, c, mu, rho, rep = job
    rate = rho * mu * c
    begin = config["warmup"] / rate
    length = config.get("observations_by_rho", {}).get(rho, config["observations"])
    if type(length) is not int or length < 1:
        raise ValueError("invalid observation count")
    end = begin + length / rate
    double = rho >= config.get("double_warmup_from", 1)
    key = [config["seed"], 1, scenario, rep]
    arrivals, demands = poisson_workload(rate, mu, end + (begin if double else 0), key)
    trace = simulate(arrivals, demands, c)
    filename = f"s{scenario:02d}_r{rep:03d}.npz"
    np.savez_compressed(raw / filename, arrival=arrivals, start=trace.start,
                        finish=trace.finish, demand=demands)
    row = dict(scenario=scenario, servers=c, mu=mu, rho=rho, rate=rate,
               rep=rep, seed=config["seed"], trace=filename)
    row.update(measure(trace, c, begin, end))
    if double:
        later = measure(trace, c, 2*begin, end+begin)
        for metric in ("queue", "response", "p99"):
            row["later_"+metric] = later[metric]
        edges = np.linspace(begin, end, 6)
        for i, (left, right) in enumerate(zip(edges, edges[1:])):
            row[f"queue_part{i}"] = area(arrivals, trace.start, left, right)/(right-left)
    return row


def run(config_path, output, workers):
    source = config_path.read_bytes()
    config = yaml.safe_load(source)
    raw = output / "raw"
    if config["experiment"] == "study":
        from experiments.study import study
    elif config["experiment"] == "workflow_validation":
        from experiments import workflow_validation as workflow
        tasks = list(workflow.jobs(config, raw))
        worker = workflow.run_one
    else:
        tasks = list(jobs(config, raw))
        worker = run_one
    output.mkdir(parents=True, exist_ok=False)
    raw.mkdir()
    (output / "config.yaml").write_bytes(source)
    root = Path(__file__).resolve().parents[1]
    files = [p for d in ("simulator", "theory", "experiments")
             for p in (root / d).glob("*.py")]
    manifest = dict(python=platform.python_version(), platform=platform.platform(),
                    packages={k: version(k) for k in ("simpy", "numpy", "pandas",
                                                       "scipy", "matplotlib", "PyYAML")},
                    rng="PCG64", workers=workers,
                    config_sha256=sha256(source).hexdigest(),
                    source_sha256={str(p.relative_to(root)): sha256(p.read_bytes()).hexdigest()
                                   for p in sorted(files)})
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        if config["experiment"] == "study":
            runs = study(pool, config, raw)
            runs.to_csv(raw / "runs.csv", index=False)
            print(f"{runs.trace.nunique()} runs in {output}")
            return
        runs = pd.DataFrame(pool.map(worker, tasks))
    runs.to_csv(raw / "runs.csv", index=False)
    print(f"{len(runs)} runs, {runs.arrivals.sum()} measured requests in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    run(args.config, args.output, args.workers)
