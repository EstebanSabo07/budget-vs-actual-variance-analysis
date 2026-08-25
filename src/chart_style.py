"""Shared look for every chart in the project.

One place for colours, fonts and axis styling, so the images in the README read
as a set instead of five charts that happen to sit next to each other.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

SURFACE = "#fcfcfb"
INK_PRIMARY = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRIDLINE = "#e1e0d9"
BASELINE = "#c3c2b7"

# Categorical slots, used in this order and never cycled.
BLUE = "#2a78d6"
ORANGE = "#eb6834"
AQUA = "#1baf7a"

# Reserved for state, never for a series: a favourable variance helps operating
# profit, an unfavourable one hurts it. Always shipped with a written label so
# the meaning never rests on colour alone.
FAVOURABLE = "#0ca30c"
UNFAVOURABLE = "#d03b3b"
NEUTRAL = "#c3c2b7"

plt.rcParams.update(
    {
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "font.family": "sans-serif",
        "font.size": 10,
        "axes.edgecolor": BASELINE,
        "axes.labelcolor": INK_SECONDARY,
        "text.color": INK_PRIMARY,
        "xtick.color": INK_MUTED,
        "ytick.color": INK_MUTED,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "figure.dpi": 160,
    }
)


def new_figure(width: float = 9.0, height: float = 5.0):
    figure, axes = plt.subplots(figsize=(width, height))
    return figure, axes


def title_block(axes, title: str, subtitle: str = "") -> None:
    axes.set_title(title, loc="left", fontsize=13, fontweight="bold", color=INK_PRIMARY, pad=18)
    if subtitle:
        axes.text(
            0, 1.02, subtitle,
            transform=axes.transAxes, fontsize=9.5, color=INK_SECONDARY, va="bottom",
        )


def clean_axes(axes, horizontal_grid: bool = True) -> None:
    for side in ("top", "right"):
        axes.spines[side].set_visible(False)
    axes.spines["left"].set_color(BASELINE)
    axes.spines["bottom"].set_color(BASELINE)
    if horizontal_grid:
        axes.grid(axis="y", color=GRIDLINE, linewidth=0.8)
    else:
        axes.grid(axis="x", color=GRIDLINE, linewidth=0.8)
    axes.set_axisbelow(True)


def money(value: float) -> str:
    """Formats a dollar amount the way a finance reader expects to see it."""
    sign = "-" if value < 0 else ""
    size = abs(value)
    if size >= 1_000_000:
        return f"{sign}${size / 1_000_000:.1f}M"
    if size >= 1_000:
        return f"{sign}${size / 1_000:.0f}K"
    return f"{sign}${size:,.0f}"


def save(figure, path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(path, bbox_inches="tight")
    plt.close(figure)
    print(f"  {path.name}")
