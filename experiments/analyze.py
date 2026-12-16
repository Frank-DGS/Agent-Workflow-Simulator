"""Aggregate E1 replications and produce figures from a finished run."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t
import yaml

from experiments.run import jobs
from theory.queueing import mmc

LABELS = {"response": "Response time (s)", "wait": "Queueing time (s)",
          "queue": "Queue length (requests)", "utilization": "Utilization (fraction)"}


def summarize(runs):
    rows = []
    for scenario, group in runs.groupby("scenario"):
        first = group.iloc[0]
        n = len(group)
        if n < 2 or group.rep.nunique() != n:
            raise ValueError("missing or repeated replications")
        reference = mmc(first.rate, first.mu, int(first.servers))
        metrics = {**reference, "little_q": 0, "little_n": 0,
                   "p50": np.nan, "p95": np.nan, "p99": np.nan}
        for name, target in metrics.items():
            samples = group[name]
            if not np.isfinite(samples).all():
                raise ValueError(f"invalid {name} in scenario {scenario}")
            mean = samples.mean()
            half = t.ppf(.975, n-1) * samples.std(ddof=1) / np.sqrt(n)
            rows.append(dict(scenario=scenario, servers=int(first.servers), mu=first.mu,
                             rho=first.rho, rate=first.rate, metric=name, repeats=n,
                             theory=target, mean=mean, low=mean-half, high=mean+half,
                             half_width=half, abs_error=abs(mean-target),
                             rel_error=abs(mean-target)/target if target > 0 else np.nan,
                             covered=abs(mean-target) <= half if np.isfinite(target) else None))
    return pd.DataFrame(rows)


def draw(summary, folder):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "pdf.fonttype": 42})
    n = summary.repeats.iloc[0]
    colors = ["#006b76", "#cb5128", "#635199", "#986508"]
    for c, group in summary.groupby("servers"):
        fig, axes = plt.subplots(2, 2, figsize=(10, 7))
        handles = [Line2D([], [], color="#374152", label="Theory")]
        for i, (mu, data) in enumerate(group.groupby("mu")):
            color = colors[i % len(colors)]
            marker = ["o", "s", "^", "D"][i % 4]
            handles.append(Line2D([], [], color=color, marker=marker, ls="",
                                  mfc="none", label=f"DES  μ = {mu:g} /s"))
            for ax, (name, label) in zip(axes.flat, LABELS.items()):
                sub = data[data.metric == name].sort_values("rho")
                x = np.linspace(sub.rho.min(), sub.rho.max(), 151)
                y = [mmc(u*mu*c, mu, int(c))[name] for u in x]
                if i == 0 or name in ("response", "wait"):
                    if len(sub) == 1:
                        ax.axhline(y[0], color="#374152", lw=1.5)
                    else:
                        ax.plot(x, y, color="#374152", lw=1.5)
                ax.errorbar(sub.rho, sub["mean"], yerr=sub.half_width, fmt=marker,
                            color=color, mfc="none", ms=9 if i == 0 else 5, capsize=4)
                ax.set(xlabel="Offered load  ρ", ylabel=label, xticks=sorted(sub.rho))
                ax.set_ylim(bottom=0)
                ax.grid(axis="y", alpha=.2)
        fig.suptitle(f"M/M/{c}    |    FCFS    •    {n} independent runs per point    •    95% t intervals",
                     fontsize=14, y=.97)
        fig.legend(handles=handles, loc="upper center", ncol=len(handles),
                   bbox_to_anchor=(.5, .93), frameon=False)
        fig.tight_layout(rect=(.03, .02, .98, .88), h_pad=2)
        for ext in ("pdf", "png"):
            fig.savefig(folder / f"mm{c}.{ext}", dpi=200)
        plt.close(fig)

    errors = summary.pivot(index=["servers", "mu", "rho"], columns="metric",
                           values="rel_error")[list(LABELS)] * 100
    fig, ax = plt.subplots(figsize=(8, max(4, .36*len(errors)+2)))
    im = ax.imshow(errors, cmap="Blues", vmin=0, aspect="auto")
    for (r, col), val in np.ndenumerate(errors.to_numpy()):
        ax.text(col, r, f"{val:.2f}", ha="center", va="center",
                color="white" if val > im.norm.vmax*.6 else "#123047")
    ax.set_xticks(range(4), ["Response", "Wait", "Queue length", "Utilization"])
    ax.set_yticks(range(len(errors)), [f"{c}   /   {m:g}   /   {u:g}" for c, m, u in errors.index])
    ax.set_ylabel("Servers / μ (per s) / ρ")
    ax.set_title(f"E1   |   Absolute relative error (%)    •    {n} runs per point", pad=14)
    fig.colorbar(im, ax=ax, label="Absolute relative error (%)")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(folder / f"errors.{ext}", dpi=200)
    plt.close(fig)


def analyze(folder):
    raw = folder / "raw"
    runs = pd.read_csv(raw / "runs.csv", float_precision="round_trip")
    config = yaml.safe_load((folder / "config.yaml").read_text())
    if config["experiment"] == "study":
        from experiments import study_analysis
        return study_analysis.analyze(folder, config, runs)
    if config["experiment"] == "workflow_validation":
        from experiments.workflow_validation import summarize as network_summary
        processed = folder / "processed"
        processed.mkdir(exist_ok=True)
        network_summary(config, runs).to_csv(processed / "summary.csv", index=False)
        return
    expected = [(s, c, mu, rho, r, cfg["seed"]) for cfg, _, s, c, mu, rho, r in jobs(config, raw)]
    keys = ["scenario", "servers", "mu", "rho", "rep", "seed"]
    if sorted(runs[keys].itertuples(index=False, name=None)) != sorted(expected):
        raise ValueError("runs do not match the configured grid")
    summary = summarize(runs)
    processed, figures = folder / "processed", folder / "figures"
    processed.mkdir(exist_ok=True)
    figures.mkdir(exist_ok=True)
    summary.to_csv(processed / "summary.csv", index=False)
    draw(summary, figures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    analyze(parser.parse_args().folder)
