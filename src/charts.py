"""Builds the five charts used in the README."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from build_database import connect
from chart_style import (
    BLUE, FAVOURABLE, INK_MUTED, INK_PRIMARY, INK_SECONDARY, NEUTRAL, ORANGE,
    UNFAVOURABLE, clean_axes, money, new_figure, save, title_block,
)

CHART_DIR = Path(__file__).resolve().parents[1] / "outputs" / "charts"
MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]


def gross_profit_waterfall(connection) -> None:
    bridge = connection.execute("SELECT * FROM gross_profit_bridge_total").df().iloc[0]

    steps = [
        ("Budget\ngross profit", bridge["budget_gross_profit"], "total"),
        ("Volume", bridge["volume_effect"], "delta"),
        ("Mix", bridge["mix_effect"], "delta"),
        ("Price", bridge["price_effect"], "delta"),
        ("Cost", bridge["cost_effect"], "delta"),
        ("Actual\ngross profit", bridge["actual_gross_profit"], "total"),
    ]

    figure, axes = new_figure(9.6, 5.2)
    running = 0.0
    for index, (label, value, kind) in enumerate(steps):
        if kind == "total":
            axes.bar(index, value, width=0.62, color=NEUTRAL)
            running = value
            top = value
        else:
            colour = FAVOURABLE if value >= 0 else UNFAVOURABLE
            bottom = running if value >= 0 else running + value
            axes.bar(index, abs(value), bottom=bottom, width=0.62, color=colour)
            top = max(running, running + value)
            # connector to the next bar, so the eye follows the running total
            axes.plot(
                [index - 0.31, index + 0.31], [running + value] * 2,
                color=INK_MUTED, linewidth=0.8, zorder=0,
            )
            running += value

        # thousands rather than millions here, because a bridge that rounds to
        # one decimal place stops adding up on screen
        text = f"${value / 1000:,.0f}K" if kind == "total" else f"{value / 1000:+,.0f}K"
        axes.text(
            index, top + bridge["budget_gross_profit"] * 0.02, text,
            ha="center", va="bottom", fontsize=9.5,
            color=INK_PRIMARY if kind == "total" else INK_SECONDARY,
            fontweight="bold" if kind == "total" else "normal",
        )

    axes.set_xticks(range(len(steps)), [label for label, _, _ in steps])
    axes.set_ylim(0, bridge["budget_gross_profit"] * 1.25)
    axes.yaxis.set_major_formatter(lambda value, _: money(value))
    clean_axes(axes)
    axes.legend(
        handles=[
            Patch(color=FAVOURABLE, label="Favourable to gross profit"),
            Patch(color=UNFAVOURABLE, label="Unfavourable to gross profit"),
        ],
        frameon=False, loc="upper right", bbox_to_anchor=(1.0, -0.10), ncol=2,
        fontsize=9.5, labelcolor=INK_SECONDARY,
    )
    title_block(
        axes,
        "Gross profit bridge: budget to actual, first half of 2026",
        "Extra volume added $1.0M of gross profit. Selling that volume in a different mix took more back.",
    )
    save(figure, CHART_DIR / "01_gross_profit_bridge.png")


def revenue_by_month(connection) -> None:
    data = connection.execute("SELECT * FROM monthly_summary ORDER BY month").df()

    figure, axes = new_figure(9.2, 4.6)
    positions = range(len(data))
    width = 0.38
    axes.bar([p - width / 2 - 0.01 for p in positions], data["budget_revenue"], width=width, color=NEUTRAL, label="Budget")
    axes.bar([p + width / 2 + 0.01 for p in positions], data["actual_revenue"], width=width, color=BLUE, label="Actual")

    for position, row in zip(positions, data.itertuples()):
        axes.text(
            position, max(row.budget_revenue, row.actual_revenue) * 1.02,
            f"{row.revenue_variance_pct:+.1f}%",
            ha="center", va="bottom", fontsize=9.5,
            color=UNFAVOURABLE if row.revenue_variance < 0 else FAVOURABLE,
        )

    axes.set_xticks(list(positions), MONTH_LABELS)
    axes.set_ylim(0, data["budget_revenue"].max() * 1.2)
    axes.yaxis.set_major_formatter(lambda value, _: money(value))
    clean_axes(axes)
    axes.legend(frameon=False, loc="lower right", ncol=2, fontsize=9.5, labelcolor=INK_SECONDARY)
    title_block(
        axes,
        "Revenue missed budget in every month of the half",
        "Monthly revenue against plan, with the variance against budget above each pair.",
    )
    save(figure, CHART_DIR / "02_revenue_vs_budget.png")


def margin_by_month(connection) -> None:
    data = connection.execute("SELECT * FROM monthly_summary ORDER BY month").df()

    figure, axes = new_figure(9.2, 4.4)
    positions = list(range(len(data)))
    axes.plot(positions, data["budget_gross_margin_pct"], color=NEUTRAL, linewidth=2,
              marker="o", markersize=5, label="Budget")
    axes.plot(positions, data["actual_gross_margin_pct"], color=BLUE, linewidth=2,
              marker="o", markersize=5, label="Actual")
    axes.fill_between(positions, data["actual_gross_margin_pct"], data["budget_gross_margin_pct"],
                      color=UNFAVOURABLE, alpha=0.10)

    # the gap quoted on the chart is the period margin, not the average of the
    # monthly margins, so it matches the figure in the P&L and the commentary
    pnl = connection.execute(
        "SELECT line_item, budget, actual FROM pnl_summary WHERE line_item IN ('Revenue', 'Gross profit')"
    ).df().set_index("line_item")
    gap = (
        100 * pnl.loc["Gross profit", "budget"] / pnl.loc["Revenue", "budget"]
        - 100 * pnl.loc["Gross profit", "actual"] / pnl.loc["Revenue", "actual"]
    )
    axes.annotate(
        f"{gap:.1f} pp below plan\nall half",
        xy=(positions[2], (data["budget_gross_margin_pct"][2] + data["actual_gross_margin_pct"][2]) / 2),
        xytext=(10, -4), textcoords="offset points",
        fontsize=9.5, color=INK_SECONDARY, va="center",
    )

    axes.set_xticks(positions, MONTH_LABELS)
    axes.set_ylim(data["actual_gross_margin_pct"].min() - 2, data["budget_gross_margin_pct"].max() + 2)
    axes.yaxis.set_major_formatter(lambda value, _: f"{value:.0f}%")
    clean_axes(axes)
    axes.legend(frameon=False, loc="lower right", ncol=2, fontsize=9.5, labelcolor=INK_SECONDARY)
    title_block(
        axes,
        "Gross margin ran below plan every single month",
        "Gross margin as a percentage of revenue, budget against actual.",
    )
    save(figure, CHART_DIR / "03_gross_margin.png")


def product_line_variance(connection) -> None:
    data = connection.execute(
        """
        SELECT r.product_line,
               r.total_variance,
               100.0 * (p.qa - p.qb) / NULLIF(p.qb, 0) AS unit_change_pct
        FROM revenue_bridge AS r
        JOIN product_rates AS p USING (product_line)
        ORDER BY r.total_variance
        """
    ).df()

    figure, axes = new_figure(9.2, 4.4)
    positions = range(len(data))
    colours = [FAVOURABLE if value >= 0 else UNFAVOURABLE for value in data["total_variance"]]
    axes.barh(positions, data["total_variance"], height=0.55, color=colours)

    span = data["total_variance"].abs().max()
    for position, row in zip(positions, data.itertuples()):
        anchor = row.total_variance + (span * 0.03 if row.total_variance >= 0 else -span * 0.03)
        axes.text(
            anchor, position,
            f"{money(row.total_variance)}   units {row.unit_change_pct:+.1f}%",
            va="center", ha="left" if row.total_variance >= 0 else "right",
            fontsize=9.5, color=INK_SECONDARY,
        )

    axes.axvline(0, color=INK_MUTED, linewidth=1)
    axes.set_yticks(list(positions), data["product_line"])
    axes.set_xlim(-span * 1.75, span * 1.75)
    axes.xaxis.set_major_formatter(lambda value, _: money(value))
    clean_axes(axes, horizontal_grid=False)
    axes.legend(
        handles=[
            Patch(color=FAVOURABLE, label="Above budget"),
            Patch(color=UNFAVOURABLE, label="Below budget"),
        ],
        frameon=False, loc="upper right", bbox_to_anchor=(1.0, -0.04), ncol=2,
        fontsize=9.5, labelcolor=INK_SECONDARY,
    )
    title_block(
        axes,
        "Growth came from the cheapest line and the shortfall from the dearest",
        "Revenue variance against budget by product line, with the change in units sold.",
    )
    save(figure, CHART_DIR / "04_product_line_variance.png")


def opex_variance(connection) -> None:
    data = connection.execute("SELECT * FROM opex_by_cost_centre ORDER BY variance").df()

    figure, axes = new_figure(9.2, 4.4)
    positions = range(len(data))
    colours = [FAVOURABLE if value >= 0 else UNFAVOURABLE for value in data["variance"]]
    axes.barh(positions, data["variance"], height=0.55, color=colours)

    span = data["variance"].abs().max()
    for position, row in zip(positions, data.itertuples()):
        anchor = row.variance + (span * 0.04 if row.variance >= 0 else -span * 0.04)
        axes.text(
            anchor, position,
            f"{money(row.variance)}   {row.overspend_pct:+.1f}% vs budget",
            va="center", ha="left" if row.variance >= 0 else "right",
            fontsize=9.5, color=INK_SECONDARY,
        )

    axes.axvline(0, color=INK_MUTED, linewidth=1)
    axes.set_yticks(list(positions), data["cost_centre"])
    axes.set_xlim(-span * 1.9, span * 1.9)
    axes.xaxis.set_major_formatter(lambda value, _: money(value))
    clean_axes(axes, horizontal_grid=False)
    axes.legend(
        handles=[
            Patch(color=FAVOURABLE, label="Underspent (favourable)"),
            Patch(color=UNFAVOURABLE, label="Overspent (unfavourable)"),
        ],
        frameon=False, loc="upper right", bbox_to_anchor=(1.0, -0.04), ncol=2,
        fontsize=9.5, labelcolor=INK_SECONDARY,
    )
    title_block(
        axes,
        "Three cost centres absorbed the whole operating expense overrun",
        "Operating expense variance against budget by cost centre, first half of 2026.",
    )
    save(figure, CHART_DIR / "05_opex_variance.png")


def build_all() -> None:
    connection = connect(read_only=True)
    try:
        gross_profit_waterfall(connection)
        revenue_by_month(connection)
        margin_by_month(connection)
        product_line_variance(connection)
        opex_variance(connection)
    finally:
        connection.close()


if __name__ == "__main__":
    build_all()
