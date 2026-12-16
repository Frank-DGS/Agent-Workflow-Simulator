from itertools import islice

import numpy as np
import pytest

from simulator.workflow import simulate_workflow, workflow_metrics
from simulator.workload import workflow_requests


@pytest.mark.parametrize("mode,finish", [("serial", 17.), ("parallel", 11.)])
def test_fixed_path(mode, finish):
    trace = simulate_workflow([(0, [1, 2, 3, 4, 5])], mode, [1]*5, .5)
    assert trace.visits.finish[0, 4] == finish
    np.testing.assert_array_equal(trace.visits.start, trace.visits.arrival)
    out, nodes = workflow_metrics(trace, 0, 20)
    assert out["response"] == finish
    assert out["departures"] == 1
    assert all(n["departures"] == 1 for n in nodes.values())
    if mode == "parallel":
        np.testing.assert_array_equal(trace.returned, [[4, 5, 6]])
        assert out["sync_gap"] == 1
        assert out["tool_span"] == 5
        assert out["Data_slow"] == 1


def test_return_link_determines_critical_path_and_ties():
    links = {"Planner->Search": 0, "Planner->Code": 1, "Planner->Data": 0,
             "Search->Summary": 5, "Code->Summary": 3, "Data->Summary": 0}
    t = simulate_workflow([(0, [1, 1, 2, 4, 1])], "parallel", [1]*5, links)
    np.testing.assert_array_equal(t.returned, [[7, 7, 5]])
    out, _ = workflow_metrics(t, 0, 10)
    assert out["Search_slow"] == out["Code_slow"] == .5
    assert out["Data_gap"] == 2
    assert out["response"] == 8


def test_crossing_parents_release_and_background_competition():
    # Parent 1 overtakes 0 and occupies Summary at time 11.
    jobs = [(0, [1, 1, 10, 1, 1]), (2, [1, 1, 1, 1, 12]), (20, [1]*5)]
    t = simulate_workflow(jobs, "parallel", [1, 1, 2, 1, 1], end=2)
    np.testing.assert_array_equal(t.visits.arrival[:, 4], [11, 4])
    np.testing.assert_array_equal(t.visits.finish[:, 4], [17, 16])
    assert t.visits.start[1, 0] == 2
    assert t.visits.start[1, 1] == 3
    assert t.visits.start[1, 2] == 3


def test_parent_window_and_node_cohorts():
    t = simulate_workflow([(0, [1]*5), (1, [1]*5), (5, [1]*5)],
                          "parallel", [1]*5)
    out, nodes = workflow_metrics(t, 1, 4)
    assert out["initial"] == out["remaining"] == 1
    assert out["arrivals"] == out["departures"] == 1
    assert out["response"] == 3
    assert nodes["Summary"]["arrivals"] == 2
    assert nodes["Planner"]["arrivals"] == 1


def test_same_seed_paired_workload_by_parent_id():
    def source():
        return workflow_requests(1., [.2, .5, 1., .25, .5], [92, 1])
    for mode in ("serial", "parallel"):
        t = simulate_workflow(source(), mode, [2]*5, end=100)
        expected = list(islice(source(), len(t.demand)))
        np.testing.assert_array_equal(t.visits.arrival[:, 0], [a for a, _ in expected])
        np.testing.assert_array_equal(t.demand, [d for _, d in expected])
        np.testing.assert_allclose(t.visits.finish-t.visits.start, t.demand)
        assert (t.visits.start >= t.visits.arrival).all()


@pytest.mark.parametrize("mode,delay,servers", [
    ("other", 0, [1]*5), ("serial", -1, [1]*5), ("parallel", {}, [1]*5),
    ("parallel", 0, [1]*4), ("parallel", 0, [0]*5)])
def test_bad_topology(mode, delay, servers):
    with pytest.raises(ValueError):
        simulate_workflow([(0, [1]*5)], mode, servers, delay)


def test_analytic_anchors():
    from theory.workflow import references
    args = ([.2, .5, 1., .25, .5], [1]*5, 0.)
    assert references("serial", 0, *args)[1] == pytest.approx(2.45)
    stages, total, isolated = references("parallel", .5, *args)
    assert total is None and stages[4] is None
    assert isolated == pytest.approx(.7+167/140)
    assert stages[2] == 2
    with pytest.raises(ValueError):
        references("parallel", 1, *args)


@pytest.mark.parametrize("mode", ["serial", "parallel"])
def test_reconstructed_network(mode):
    from experiments.workflow_validation import verify_schedule
    trace = simulate_workflow(workflow_requests(.9, [1]*5, [88]), mode,
                              [2, 1, 3, 2, 1], .02, end=200)
    verify_schedule(trace, .02)
    trace.visits.start[0, 4] += 1
    with pytest.raises(AssertionError):
        verify_schedule(trace, .02)


def test_no_summary_arrivals_in_short_window():
    t = simulate_workflow([(0, [1]*5)], "serial", [1]*5)
    out, nodes = workflow_metrics(t, 0, .5)
    assert out["response"] == 5 and out["departures"] == 0
    assert nodes["Summary"]["arrivals"] == 0
    assert np.isnan(nodes["Summary"]["response"])
    assert nodes["Planner"]["utilization"] == 1


def test_paired_grid_roundtrip(tmp_path):
    import pandas as pd
    import yaml
    from experiments.run import run
    from experiments.analyze import analyze
    from experiments.verify import verify

    cfg = dict(experiment="workflow_validation", seed=29, means=[.2, .5, 1, .25, .5],
               repetitions=2, warmup=10, observations=150,
               cases=[dict(rate=.4, delay=.02, servers=[1]*5)])
    file = tmp_path / "input.yaml"
    file.write_text(yaml.safe_dump(cfg))
    target = tmp_path / "run"
    run(file, target, 1)
    analyze(target)
    verify(target)
    summary = pd.read_csv(target / "processed/summary.csv")
    joined = summary[summary["mode"] == "parallel"].set_index("metric")
    assert np.isnan(joined.loc["Summary_response", "theory"])
    assert np.isnan(joined.loc["response", "theory"])
    assert joined.loc["response", "isolated_limit"] == pytest.approx(.74+167/140)
    assert joined.loc[["Search_slow", "Data_slow", "Code_slow"], "mean"].sum() == pytest.approx(1)
    runs = pd.read_csv(target / "raw/runs.csv")
    runs.iloc[:-1].to_csv(target / "raw/runs.csv", index=False)
    with pytest.raises(ValueError, match="grid"):
        analyze(target)
