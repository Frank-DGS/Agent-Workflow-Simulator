"""Analytic references for the five-stage network, separate from the DES."""

from itertools import combinations

from theory.queueing import mmc


def exponential_max(means):
    """Expected maximum of independent exponential variables by inclusion-exclusion."""
    total = 0.
    for size in range(1, len(means)+1):
        for group in combinations(means, size):
            total += (-1)**(size+1) / sum(1/x for x in group)
    return total


def references(mode, rate, means, servers, delay):
    """Only for uniform fixed link delay, Poisson input and exponential service."""
    if mode not in ("serial", "parallel") or len(means) != 5 or len(servers) != 5:
        raise ValueError("invalid workflow")
    serial = mode == "serial"
    if min(means) <= 0 or delay < 0 or rate >= min(c/m for c, m in zip(servers, means)):
        raise ValueError("require positive means, nonnegative delays and stable load")
    # No Erlang C prediction for arrivals to Summary after a join.
    sojourns = [mmc(rate, 1/m, c)["response"] if serial or i != 4 else None
                for i, (m, c) in enumerate(zip(means, servers))]
    isolated = sum(means) + 4*delay if serial else (
        means[0] + exponential_max(means[1:4]) + means[4] + 2*delay)
    return sojourns, sum(sojourns) + 4*delay if serial else None, isolated
