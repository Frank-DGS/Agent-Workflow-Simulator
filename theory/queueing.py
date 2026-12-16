"""Steady-state reference for one FCFS M/M/c queue."""

import math


def mmc(rate: float, mu: float, servers: int) -> dict[str, float]:
    if type(servers) is not int or servers < 1:
        raise ValueError("servers must be a positive integer")
    if not (math.isfinite(mu) and mu > 0 and 0 <= rate < servers * mu):
        raise ValueError("require finite mu > 0 and 0 <= rate < servers * mu")

    offered = rate / mu
    rho = rate / (servers * mu)
    # Erlang B recursion avoids powers and factorials. Convert B to Erlang C.
    loss = 1.0
    for k in range(1, servers + 1):
        term = offered * loss
        loss = term / (k + term)
    delay = loss / (1 - rho + rho * loss)
    wait = delay / (servers * mu - rate)
    return dict(utilization=rho, wait_probability=delay, wait=wait,
                response=wait + 1 / mu, queue=rate * wait,
                population=rate * (wait + 1 / mu), throughput=rate)
