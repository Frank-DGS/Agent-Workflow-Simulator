"""Figures for the frozen phase-3 design (times in seconds)."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from simulator.workflow import NODES

COLORS = ["#116975", "#bf4b22", "#553890", "#bf851c", "#3777ac"]


def panel(title, subtitle):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.4), layout="constrained")
    fig.suptitle(title+"\n"+subtitle, fontsize=13, weight="medium")
    for ax in axes.flat:
        ax.grid(axis="y", color="#dde4ec", lw=.7)
        ax.set_axisbelow(True)
    return fig, axes.flat


def save(fig, folder, name):
    for ext in ["png", "pdf"]:
        fig.savefig(folder/f"{name}.{ext}", dpi=200)
    plt.close(fig)


def line(ax, x, y, label, index, error=None):
    ax.errorbar(x, y, yerr=error, color=COLORS[index], marker="os^Dv"[index],
                lw=1.65, ms=4.5, capsize=3, label=label)


def draw(folder, summary, paired, choices):
    out = folder/"figures"
    out.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "pdf.fonttype": 42})
    n = int(summary.repeats.iloc[0])
    fig, (a, b, c, d) = panel("E2   |   Workflow structure under load",
                              f"One server per node   ·   exponential service   ·   {n} pairs   ·   95% intervals")
    for i, mode in enumerate(["serial", "parallel"]):
        g = summary[(summary.family == "E2") & (summary["mode"] == mode) & (summary.delay == 0)].sort_values("rate")
        for ax, metric, label in [(a, "response", "Mean response (s)"), (b, "p99", "P99 response (s)")]:
            line(ax, g.rate, g[metric], mode.title(), i, g[metric+"_half"])
            ax.set_ylabel(label+"   ·   0 ms")
    for i, (delay, data) in enumerate(paired[paired.family == "E2"].groupby("delay")):
        errs = [data.speedup-data.low, data.high-data.speedup]
        line(c, data.rate, data.speedup, f"{1000*delay:g} ms / edge", i, errs)
    c.set_ylabel("Speedup   ·   ratio of means")
    for i, name in enumerate(["Search", "Code", "Data"]):
        line(d, g.rate, g[name+"_slow"], name, i, g[name+"_slow_half"])
    d.set_ylabel("Last result share   ·   0 ms")
    for ax in (a, b, c, d):
        ax.set_xlabel("External rate (requests/s)")
        ax.legend(frameon=False, fontsize=9)
    save(fig, out, "e2_workflow")

    fig, (a, b, c, d) = panel("E3   |   Bottleneck migration after scaling Code",
                              f"Parallel   ·   0 ms   ·   {n} runs   ·   finite-window panels at 10,000 s")
    e3 = summary[summary.family == "E3"]
    for i, (vector, data) in enumerate(e3.groupby("servers")):
        steady = data[data.load < 1].sort_values("rate")
        finite = data[data.end == 10000].query("load >= 1").sort_values("rate")
        label = f"Code × {vector.split('-')[2]}"
        for j, name in enumerate(NODES):
            line((a, b)[i], steady.rate, steady[name+"_queue"], name, j,
                 steady[name+"_queue_half"])
        (a, b)[i].set_ylabel(f"Mean queue (requests)  ·  {label}")
        line(c, finite.rate, finite.throughput, label, i, finite.throughput_half)
        line(d, finite.rate, 100*finite.unfinished, label, i, 100*finite.unfinished_half)
    c.set_ylabel("Throughput (requests/s)")
    d.set_ylabel("Unfinished (%)")
    for ax in (a, b, c, d):
        ax.set_xlabel("External rate (requests/s)")
        ax.legend(frameon=False, fontsize=8, ncol=2)
    save(fig, out, "e3_migration")

    fig, (a, b, c, d) = panel("E4   |   Resource allocation on independent evaluation streams",
                              f"Parallel   ·   baseline means   ·   {n} runs   ·   95% t intervals")
    subset = choices[choices.case.isin([3, 4, 5]) & (choices.load < 1)]
    strategies = ["uniform", "proportional", "greedy", "min_response"]
    labels = ["Uniform", "Proportional", "Greedy", "Mean-selected"]
    for ax, metric, label in [(a, "response", "Mean (s)"), (b, "p99", "P99 (s)")]:
        for i, strategy in enumerate(strategies):
            data = subset[subset.strategy == strategy].sort_values("rate")
            x = (data.rate-.8)/.8 + .19*(i-1.5)
            ax.bar(x, data[metric], .18, yerr=data[metric+"_half"], capsize=2,
                   label=labels[i], color=COLORS[i])
        ax.set_xticks(range(3), ["0.8", "1.6", "2.4*"])
        ax.set(xlabel="Rate (requests/s)   ·   * uniform overloaded", ylabel=label+"   ·   budget 10")
    a.set_ylim(top=a.get_ylim()[1]*1.20)
    a.legend(frameon=False, fontsize=8, ncol=2, loc="upper left")
    allocations = summary[(summary.family == "E4") & (summary.case == 6)].sort_values("response")
    for ax, metric, text in [(c, "response", "Mean (s)"), (d, "p99", "P99 (s)")]:
        line(ax, np.arange(len(allocations))+1, allocations[metric], "Capacity = 2/s", 0,
             allocations[metric+"_half"])
        ax.set(xlabel="Allocation rank by held-out mean   ·   budget 8", ylabel=text+"   ·   λ = 1.6/s")
        ax.legend(frameon=False, fontsize=8)
    save(fig, out, "e4_allocation")

    fig, axes = panel("E5   |   Sensitivity to tool service distributions",
                      f"One server per node   ·   0 ms   ·   fixed means   ·   {n} runs with 95% intervals")
    for ax, (rate, metric) in zip(axes, [(r, m) for r in (.5, .8) for m in ("response", "p99")]):
        for i, mode in enumerate(["serial", "parallel"]):
            data = summary[(summary.family == "E5") & (summary.rate == rate) & (summary["mode"] == mode)]
            g = data.set_index("service").loc[["constant", "exponential", "lognormal1", "lognormal2"]]
            ax.bar(np.arange(4)+.36*(i-.5), g[metric], .35, yerr=g[metric+"_half"],
                   color=COLORS[i], label=mode.title(), capsize=3)
        ax.set_xticks(range(4), ["Fixed", "Exp", "LN CV=1", "LN CV=2"])
        ax.set_ylabel(f"{metric.title()} (s)   ·   λ = {rate}/s")
        ax.legend(frameon=False, fontsize=8)
    save(fig, out, "e5_variance")
