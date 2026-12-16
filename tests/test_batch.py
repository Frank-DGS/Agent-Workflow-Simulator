import numpy as np
import pytest

from simulator.allocation import allocate, allocations, capacity
from simulator.batch import network, schedule, snapshot
from simulator.workflow import simulate_workflow
from simulator.workload import workflow_requests

MEANS = [.2, .5, 1., .25, .5]


@pytest.mark.parametrize("mode", ["serial", "parallel"])
@pytest.mark.parametrize("servers,rate", [([1]*5, .95), ([2, 1, 3, 2, 2], 1.8)])
def test_batch_simpy_equivalence(mode, servers, rate):
    end = 5200/rate
    key = [9, 1, 123]
    ref = simulate_workflow(workflow_requests(rate, MEANS, key), mode, servers, .02, end=end)
    trace = network(rate, MEANS, key, servers, mode, .02, end)
    n = np.sum(ref.visits.arrival[:, 0] < end)
    np.testing.assert_array_equal(trace.demand[:n], ref.demand[:n])
    for name in ("arrival", "start", "finish"):
        np.testing.assert_allclose(getattr(trace.visits, name)[:n],
                                   getattr(ref.visits, name)[:n], rtol=0, atol=1e-9)


def test_transient_left_limits():
    trace = schedule(np.array([0., 1., 2., 3.]), np.full((4, 5), 2.), [1]*5, "parallel", 0)
    row = snapshot(trace, 3, 2)
    assert row["Planner_backlog"] == 1
    assert row["Planner_growth"] == 0
    assert row["Planner_queue"] == 2/3
    assert row["Planner_utilization"] == row["unfinished"] == 1
    assert row["departures"] == 0 and row["remaining"] == 3


def test_budget():
    assert allocate("proportional", 10, MEANS) == (1, 2, 3, 2, 2)
    assert allocate("uniform", 8, MEANS) == (2, 2, 2, 1, 1)
    assert allocate("greedy", 10, MEANS) == (1, 2, 4, 1, 2)
    for budget, count, best, ties in [(8, 35, 2, 15), (10, 126, 4, 1)]:
        values = [capacity(c, MEANS) for c in allocations(budget)]
        assert (len(values), max(values), values.count(best)) == (count, best, ties)


def test_small_search_and_holdout(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    import pandas as pd
    import yaml
    from pathlib import Path
    from experiments.study import optimize
    config = yaml.safe_load(Path("configs/study.yaml").read_text())
    config.update(repetitions={"search": 2, "evaluation": 3},
                  search_window=[20, 100], allocation_window=[40, 200],
                  allocation_cases=[["parallel", .8, 6, False]])
    with ThreadPoolExecutor(2) as pool:
        search, final = list(optimize(pool, config, tmp_path))
    assert len(search) == 10
    assert not set(search.seed) & set(final.seed)
    assert final.groupby("rep").arrivals.nunique().max() == 1
    choices = pd.read_csv(tmp_path / "choices.csv")
    for metric in ["response", "p95", "p99"]:
        assert choices.set_index("strategy").loc["min_"+metric, "servers"] == (
            search.groupby("servers")[metric].mean().idxmin())
    assert set(choices.servers) == set(final.servers)


def test_tail_and_background():
    from simulator.workflow import workflow_metrics
    for sigma in (0., np.sqrt(np.log(5))):
        trace = network(.8, MEANS, [81, 5], [1]*5, "parallel", 0, 3000, sigma=sigma)
        stats, _ = workflow_metrics(trace, 0, 3000)
        assert stats["remaining"] + stats["departures"] == stats["arrivals"]
        if sigma == 0:
            np.testing.assert_allclose(trace.demand[:, 2], 1)
        else:
            assert trace.demand[:, 2].std() > 1.


def test_pairing_and_bootstrap():
    import pandas as pd
    from experiments.study_analysis import paired
    rows = [dict(family="E2", rate=1, delay=0, service="exponential", mode=mode,
                 rep=i, arrivals=100, response=scale*i, p50=i, p95=i, p99=i, throughput=1)
            for mode, scale in [("serial", 2), ("parallel", 1)] for i in range(1, 6)]
    runs = pd.DataFrame(rows)
    result = paired(runs, 1).iloc[0]
    assert result.low == result.high == result.speedup == 2
    assert result.response_diff == 3
    runs.loc[0, "arrivals"] = 101
    with pytest.raises(ValueError, match="pairs"):
        paired(runs, 1)
