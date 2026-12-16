"""Equal-cost integer allocations; ties use the documented node order."""

from itertools import combinations


def capacity(counts, means):
    return min(c/m for c, m in zip(counts, means, strict=True))


def allocations(budget, n=5):
    if budget < n:
        raise ValueError("insufficient budget")
    for cuts in combinations(range(1, budget), n-1):
        yield tuple(y-x for x, y in zip((0,)+cuts, cuts+(budget,)))


def allocate(strategy, budget, means):
    n = len(means)
    if budget < n or min(means) <= 0:
        raise ValueError("invalid budget or service demands")
    if strategy == "uniform":
        return tuple(budget//n + (i < budget % n) for i in range(n))
    if strategy == "proportional":
        quotas = [(budget-n)*m/sum(means) for m in means]
        result = [1+int(q) for q in quotas]
        order = sorted(range(n), key=lambda i: -(quotas[i] % 1))
        for i in order[:budget-sum(result)]:
            result[i] += 1
    elif strategy == "greedy":
        result = [1]*n
        for _ in range(budget-n):
            i = min(range(n), key=lambda j: result[j]/means[j])
            result[i] += 1
    else:
        raise ValueError(strategy)
    return tuple(result)
