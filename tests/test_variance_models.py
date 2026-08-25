"""Checks on the variance models.

The important one is that the bridge closes. A price, volume, mix and cost split
that does not add back to the total variance is not an approximation, it is a
mistake, and it is the kind of mistake that survives review because every
individual number looks reasonable.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from build_database import DB_PATH, connect  # noqa: E402


@pytest.fixture(scope="module")
def db():
    if not DB_PATH.exists():
        pytest.skip("run `python run_pipeline.py` first to build the database")
    connection = connect(read_only=True)
    yield connection
    connection.close()


def test_revenue_bridge_closes(db):
    """price + volume + mix has to equal actual revenue minus budget revenue."""
    difference = db.execute(
        """
        SELECT SUM(price_effect + volume_effect + mix_effect) - SUM(total_variance)
        FROM revenue_bridge
        """
    ).fetchone()[0]
    assert difference == pytest.approx(0, abs=1.0)


def test_gross_profit_bridge_closes(db):
    difference = db.execute(
        """
        SELECT SUM(price_effect + cost_effect + volume_effect + mix_effect) - SUM(total_variance)
        FROM gross_profit_bridge
        """
    ).fetchone()[0]
    assert difference == pytest.approx(0, abs=1.0)


def test_bridge_endpoints_match_the_pnl(db):
    bridge = db.execute("SELECT * FROM gross_profit_bridge_total").fetchone()
    pnl = db.execute(
        "SELECT budget, actual FROM pnl_summary WHERE line_item = 'Gross profit'"
    ).fetchone()
    assert bridge[0] == pytest.approx(pnl[0], abs=1.0)
    assert bridge[5] == pytest.approx(pnl[1], abs=1.0)


def test_volume_effect_uses_budget_mix(db):
    """The volume effect must be the total unit change valued at the budgeted
    average price and margin. If it is not, volume and mix are contaminated."""
    total = db.execute(
        """
        WITH t AS (
            SELECT SUM(qb) AS qb, SUM(qa) AS qa,
                   SUM(budget_revenue - budget_cogs) / SUM(qb) AS budget_margin_per_unit
            FROM product_rates
        )
        SELECT (qa - qb) * budget_margin_per_unit FROM t
        """
    ).fetchone()[0]
    from_bridge = db.execute("SELECT volume_effect FROM gross_profit_bridge_total").fetchone()[0]
    assert from_bridge == pytest.approx(total, abs=1.0)


def test_pnl_lines_are_internally_consistent(db):
    rows = db.execute("SELECT line_item, budget, actual FROM pnl_summary").df().set_index("line_item")
    assert rows.loc["Gross profit", "actual"] == pytest.approx(
        rows.loc["Revenue", "actual"] - rows.loc["Cost of goods sold", "actual"], abs=1.0
    )
    assert rows.loc["Operating profit", "budget"] == pytest.approx(
        rows.loc["Gross profit", "budget"] - rows.loc["Operating expenses", "budget"], abs=1.0
    )


def test_favourable_flag_follows_the_right_direction(db):
    """A cost above budget is unfavourable; revenue above budget is favourable.
    Getting this backwards on one line is the classic variance pack error."""
    wrong = db.execute(
        """
        SELECT COUNT(*) FROM pnl_summary
        WHERE (line_item IN ('Revenue', 'Gross profit', 'Operating profit')
               AND actual > budget AND variance_type <> 'Favourable')
           OR (line_item IN ('Cost of goods sold', 'Operating expenses')
               AND actual > budget AND variance_type <> 'Unfavourable')
        """
    ).fetchone()[0]
    assert wrong == 0


def test_no_budget_or_actual_rows_are_lost_in_the_join(db):
    budget_rows = db.execute("SELECT COUNT(*) FROM stg_budget_sales").fetchone()[0]
    actual_rows = db.execute("SELECT COUNT(*) FROM stg_actual_sales").fetchone()[0]
    joined = db.execute("SELECT COUNT(*) FROM plan_vs_actual").fetchone()[0]
    assert joined >= max(budget_rows, actual_rows)


def test_revenue_equals_units_times_price(db):
    mismatched = db.execute(
        """
        SELECT COUNT(*) FROM plan_vs_actual
        WHERE ABS(actual_revenue - actual_units * actual_unit_price) > 0.01
           OR ABS(budget_revenue - budget_units * budget_unit_price) > 0.01
        """
    ).fetchone()[0]
    assert mismatched == 0


def test_opex_variance_signs_are_consistent(db):
    wrong = db.execute(
        """
        SELECT COUNT(*) FROM opex_by_cost_centre
        WHERE (variance > 0 AND variance_type <> 'Favourable')
           OR (variance < 0 AND variance_type <> 'Unfavourable')
        """
    ).fetchone()[0]
    assert wrong == 0
