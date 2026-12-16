import pytest

from theory.queueing import mmc


def test_mm1():
    assert mmc(1, 2, 1) == pytest.approx(dict(
        utilization=.5, wait_probability=.5, wait=.5, response=1,
        queue=.5, population=1, throughput=1))


def test_two_servers_by_balance():
    # Offered load 1: p0=1/3, p1=1/3, tail=1/3.
    result = mmc(1, 1, 2)
    assert result["wait_probability"] == pytest.approx(1/3)
    assert result["response"] == pytest.approx(4/3)
    assert result["queue"] == pytest.approx(1/3)


def test_limits():
    assert mmc(0, 4, 2)["response"] == .25
    assert 0 < mmc(999, 1, 1000)["wait_probability"] < 1


@pytest.mark.parametrize("args", [(2, 1, 2), (3, 1, 2), (-1, 1, 1),
                                  (1, 0, 1), (1, 2, 0), (1, 2, 1.5)])
def test_invalid_or_unstable(args):
    with pytest.raises(ValueError):
        mmc(*args)
