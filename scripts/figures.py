"""Render comparable test results on common scales."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

MAIN = ["baseline", "frequency", "character", "context"]
NAMES = ["Levenshtein", "Damerau + frequency", "Character n-gram", "Context n-gram"]


def draw():
    results = pd.read_csv("results/metrics.csv")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True, layout="constrained")
    for ax, dataset, title in zip(axes, ["synthetic", "natural_krcs"], ["Synthetic typos", "Natural KRCS typos"]):
        rows = results[results["set"].eq(dataset)].set_index("model").loc[MAIN]
        y = np.arange(len(MAIN))
        for delta, column, color, label in [(-0.18, "top1", "#603aaf", "Top-1"), (0.18, "top3", "#b790ee", "Top-3")]:
            bars = ax.barh(y + delta, rows[column] * 100, height=0.32, color=color, label=label)
            ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)
        ax.set(yticks=y, yticklabels=NAMES, xlim=(0, 107), xlabel="Oracle rank accuracy (%)",
               title=f"{title} (n = {rows.iloc[0]['n']})")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", alpha=0.15)
    axes[0].invert_yaxis()
    axes[1].legend(frameon=False, loc="lower right")
    fig.savefig("results/comparison.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    draw()
