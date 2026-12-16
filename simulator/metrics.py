"""Time averages via clipped residence intervals, independent of theory."""

import numpy as np


def area(first, last, begin, end):
    """Integral of the number of intervals [first, last) active over [begin,end)."""
    return float(np.maximum(0, np.minimum(last, end) - np.maximum(first, begin)).sum())


def measure(trace, servers, begin, end, *, allow_empty=False):
    if not 0 <= begin < end < np.inf:
        raise ValueError("invalid observation window")
    a, s, f = trace.arrival, trace.start, trace.finish
    selected = (begin <= a) & (a < end)
    count = int(selected.sum())
    if not count and not allow_empty:
        raise ValueError("no observed arrivals; extend the window")
    h = end - begin
    wait = (s - a)[selected]
    response = (f - a)[selected]
    departures = int(((begin <= f) & (f < end)).sum())
    initial = int(((a < begin) & (f >= begin)).sum())
    remaining = int(((a < end) & (f >= end)).sum())
    queue_area = area(a, s, begin, end)
    busy_area = area(s, f, begin, end)
    if initial + count - departures != remaining or busy_area > servers * h + 1e-8:
        raise RuntimeError("conservation or capacity violated")

    # A sparse window can have departures but no new arrivals at a downstream node.
    if count:
        p50, p95, p99 = np.quantile(response, [.5, .95, .99], method="linear")
    else:
        p50 = p95 = p99 = np.nan
    return dict(
        begin=begin, end=end, arrivals=count, departures=departures,
        initial=initial, remaining=remaining, throughput=departures/h,
        queue_area=queue_area, busy_area=busy_area,
        queue=queue_area/h, utilization=busy_area/(servers*h),
        population=(queue_area+busy_area)/h, wait_probability=(wait > 0).mean() if count else np.nan,
        wait=wait.mean() if count else np.nan, response=response.mean() if count else np.nan, p50=p50, p95=p95, p99=p99,
        little_q=(queue_area-wait.sum())/h,
        little_n=(queue_area+busy_area-response.sum())/h,
    )
