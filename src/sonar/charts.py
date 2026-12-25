"""One picture for the README."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, SOFT, OLD, NEW = "#07313f", "#4d6a72", "#c2542f", "#0b7f8a"


def refresh(result: dict, out: Path) -> None:
    rows = sorted(result["refresh"].items(), key=lambda kv: kv[1][0])
    fig, ax = plt.subplots(figsize=(8.4, 4.3), dpi=150)
    for i, (_, (far, near, _n)) in enumerate(rows):
        ax.plot([near * 100, far * 100], [i, i], color="#c9d8da", lw=3, zorder=1, solid_capstyle="round")
        for v, colour, side in ((near, NEW, -1), (far, OLD, 1)):
            ax.scatter(v * 100, i, s=90, color=colour, edgecolor="white", linewidth=1.5, zorder=2)
            ax.annotate(f"{v:.0%}", (v * 100, i), (10 * side, 0), textcoords="offset points", ha="left" if side > 0 else "right", va="center", color=INK, fontsize=10)
    for colour, label in ((NEW, "Plan refreshed last quarter"), (OLD, "Plan made a year before")):
        ax.scatter([], [], s=90, color=colour, label=label)
    ax.legend(frameon=False, loc="lower right", labelcolor=INK)
    ax.set(yticks=range(len(rows)), yticklabels=[r[0] for r in rows], xlim=(-4, 80), xticks=[0, 20, 40, 60, 80])
    ax.set_xticklabels([f"{v}%" for v in (0, 20, 40, 60, 80)])
    ax.set_xlabel(f"Average miss since {result['test_from'][:4]}", color=SOFT)
    ax.set_title("Refreshing the plan each quarter cut the miss at every company", loc="left", color=INK, fontsize=12, fontweight="bold")
    ax.grid(axis="x", color="#e4eced", lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, colors=INK)
    ax.spines[:].set_visible(False)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
