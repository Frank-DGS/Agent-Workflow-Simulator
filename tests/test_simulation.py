import numpy as np
import pytest

from simulator.engine import simulate
from simulator.metrics import measure
from simulator.workload import poisson_workload


def test_fcfs():
    trace = simulate([0, 1], [3, 1], 1)
    np.testing.assert_array_equal(trace.start, [0, 3])
    np.testing.assert_array_equal(trace.finish, [3, 4])
    stats = measure(trace, 1, 0, 5)
    assert stats["queue"] == .4
    assert stats["utilization"] == .8
    assert stats["wait"] == 1
    assert stats["little_q"] == stats["little_n"] == 0


def test_simultaneous_and_overtaking():
    trace = simulate([0, 0, 0, 1], [4, 1, 1, 1], 2)
    np.testing.assert_array_equal(trace.start, [0, 0, 1, 2])
    np.testing.assert_array_equal(trace.finish, [4, 1, 2, 3])
    stats = measure(trace, 2, 0, 4)
    assert stats["utilization"] == 7/8
    assert stats["departures"] == 3
    assert stats["remaining"] == 1


def test_half_open_window_and_carry_over():
    trace = simulate([0, 1, 2, 3, 5], [2, 2, 3, 1, 2], 1)
    stats = measure(trace, 1, 2, 5)
    assert stats["initial"] == 2
    assert stats["arrivals"] == stats["departures"] == stats["remaining"] == 2
    assert stats["wait"] == 3
    assert stats["response"] == 5
    assert stats["queue_area"] == 4
    assert stats["busy_area"] == 3
    assert stats["little_q"] == pytest.approx(-2/3)
    assert stats["little_n"] == -1


def test_pre_window_wait_and_empty_cohort():
    trace = simulate([0, 1, 5], [4, 1, 1], 1)
    assert measure(trace, 1, 2, 6)["queue_area"] == 2
    with pytest.raises(ValueError, match="no observed"):
        measure(trace, 1, 2, 4)


def test_independent_replay_and_extension():
    a, d = poisson_workload(2, 1, 3000, [8, 1])
    b, w = poisson_workload(2, 2, 4000, [8, 1])
    np.testing.assert_array_equal(a, b[:len(a)])
    np.testing.assert_array_equal(d, 2*w[:len(d)])
    assert a[-1] < 3000 <= b[len(a)]
    assert not np.array_equal(a, poisson_workload(2, 1, 3000, [8, 2])[0])


@pytest.mark.parametrize("a,d", [([1, 0], [2, 3]), ([1], []), ([1], [-1])])
def test_invalid_input(a, d):
    with pytest.raises(ValueError):
        simulate(a, d, 1)
