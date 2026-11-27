#!/usr/bin/env python3
"""Generate README-ready SVG charts from the committed experiment CSV files."""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
PLOTS = ROOT / "plots"
PLOTS.mkdir(exist_ok=True)


def read_csv(name: str) -> list[dict[str, str]]:
    path = RESULTS / name
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def save_bar(labels: list[str], values: list[float], title: str, ylabel: str,
             filename: str, value_format: str = "{:.4f}") -> None:
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    bars = ax.bar(labels, values)
    ax.set_title(title, pad=12, weight="bold")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    for bar, value in zip(bars, values):
        ax.annotate(value_format.format(value),
                    (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 5), textcoords="offset points",
                    ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    fig.savefig(PLOTS / filename, format="svg", bbox_inches="tight")
    plt.close(fig)


def save_grouped(labels: list[str], series: dict[str, list[float]], title: str,
                 ylabel: str, filename: str) -> None:
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    width = 0.34
    x = list(range(len(labels)))
    names = list(series)
    offsets = [-width / 2, width / 2]
    for idx, name in enumerate(names):
        bars = ax.bar([v + offsets[idx] for v in x], series[name],
                      width=width, label=name)
        for bar, value in zip(bars, series[name]):
            ax.annotate(f"{value:.4f}",
                        (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                        xytext=(0, 4), textcoords="offset points",
                        ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x, labels)
    ax.set_title(title, pad=12, weight="bold")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(PLOTS / filename, format="svg", bbox_inches="tight")
    plt.close(fig)


# Simulator: bus transactions by protocol and layout.
sim = read_csv("simulator_results.csv")
labels = [f"{r['protocol']}\n{r['layout']}" for r in sim]
values = [float(r["bus_transactions"]) for r in sim]
save_bar(labels, values, "Simulated bus transactions by protocol and layout",
         "Bus transactions", "simulator_transactions.svg", "{:.0f}")

# Direct two-thread comparison.
direct = read_csv("false_sharing_direct.csv")
save_bar([r["layout"].title() for r in direct],
         [float(r["time_seconds"]) for r in direct],
         "Direct false-sharing benchmark (2 threads)",
         "Execution time (seconds)", "false_sharing_direct.svg")

# Integrated false-sharing comparison.
integrated = read_csv("integrated_false_sharing.csv")
thread_counts = ["1 thread", "2 threads", "4 threads"]
series = {}
for layout in ("adjacent", "padded"):
    series[layout.title()] = [
        float(next(r["time_seconds"] for r in integrated
                   if r["layout"] == layout and r["threads"] == str(t)))
        for t in (1, 2, 4)
    ]
save_grouped(thread_counts, series,
              "Integrated false-sharing benchmark",
              "Execution time (seconds)", "integrated_false_sharing.svg")

# Integrated memory-sweep comparison.
mem = read_csv("integrated_memory_sweep.csv")
save_bar([f"{r['threads']} thread(s)" for r in mem],
         [float(r["time_seconds"]) for r in mem],
         "Integrated memory sweep (512 MB, 4 passes)",
         "Execution time (seconds)", "integrated_memory_sweep.svg")

# Standalone NUMA sweep observations; this is not a remote NUMA comparison.
numa = read_csv("numa_sweep.csv")
labels = ["Normal\n2 threads", "Normal\n1 thread", "Node 0 bound\n2 threads"]
save_bar(labels, [float(r["time_seconds"]) for r in numa],
         "NUMA sweep observations (only node 0 available)",
         "Execution time (seconds)", "numa_sweep_observations.svg")

print(f"Generated SVG plots in {PLOTS}")
