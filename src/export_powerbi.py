"""Exports the model to CSV for Power BI, with the DAX measures that go on top.

Power BI Desktop is Windows only, so the model is built here in SQL and handed
over as flat files. Loading the six tables and pasting the measures reproduces
the report with no modelling work repeated.
"""

from __future__ import annotations

from pathlib import Path

from build_database import connect

EXPORT_DIR = Path(__file__).resolve().parents[1] / "outputs" / "powerbi"

TABLES = [
    "dim_month",
    "dim_country",
    "dim_product_line",
    "dim_cost_centre",
    "fact_sales_plan_actual",
    "fact_opex",
    "fact_gross_profit_bridge",
]

RELATIONSHIPS = """Relationships to create in Power BI (one-to-many, single direction,
dimension to fact):

    dim_month[month_key]              1 -> *  fact_sales_plan_actual[month_key]
    dim_month[month_key]              1 -> *  fact_opex[month_key]
    dim_country[country]              1 -> *  fact_sales_plan_actual[country]
    dim_product_line[product_line]    1 -> *  fact_sales_plan_actual[product_line]
    dim_product_line[product_line]    1 -> *  fact_gross_profit_bridge[product_line]
    dim_cost_centre[cost_centre]      1 -> *  fact_opex[cost_centre]

Mark dim_month as the date table on month_key.

Note that fact_gross_profit_bridge is only related to dim_product_line. The bridge
is calculated on the full period at product line grain, so slicing it by month or
by country would return numbers that do not add up to the period bridge. Leaving
the relationship out is deliberate: it makes the wrong slice impossible instead of
merely discouraged.
"""

MEASURES = """// ---------------------------------------------------------------------------
// Vantera Medical - Budget vs Actual
//
// Sign convention: every measure ending in "Variance" is written so that a
// positive number is good for operating profit. On a cost line that means the
// subtraction runs budget minus actual, not the other way round.
// ---------------------------------------------------------------------------

Revenue Actual =
SUM ( fact_sales_plan_actual[actual_revenue] )

Revenue Budget =
SUM ( fact_sales_plan_actual[budget_revenue] )

Revenue Variance =
[Revenue Actual] - [Revenue Budget]

Revenue Variance % =
DIVIDE ( [Revenue Variance], [Revenue Budget] )

COGS Actual =
SUM ( fact_sales_plan_actual[actual_cogs] )

COGS Budget =
SUM ( fact_sales_plan_actual[budget_cogs] )

// budget minus actual, because spending less than planned is favourable
COGS Variance =
[COGS Budget] - [COGS Actual]

Gross Profit Actual =
[Revenue Actual] - [COGS Actual]

Gross Profit Budget =
[Revenue Budget] - [COGS Budget]

Gross Profit Variance =
[Gross Profit Actual] - [Gross Profit Budget]

Gross Margin % Actual =
DIVIDE ( [Gross Profit Actual], [Revenue Actual] )

Gross Margin % Budget =
DIVIDE ( [Gross Profit Budget], [Revenue Budget] )

// Expressed in percentage points, not percent. A margin that falls from 37.5%
// to 35.2% has moved 2.3 points, and calling that a 6% fall is how a variance
// pack loses its reader.
Gross Margin Variance (pp) =
( [Gross Margin % Actual] - [Gross Margin % Budget] ) * 100

Opex Actual =
SUM ( fact_opex[actual_amount] )

Opex Budget =
SUM ( fact_opex[budget_amount] )

Opex Variance =
[Opex Budget] - [Opex Actual]

Operating Profit Actual =
[Gross Profit Actual] - [Opex Actual]

Operating Profit Budget =
[Gross Profit Budget] - [Opex Budget]

Operating Profit Variance =
[Operating Profit Actual] - [Operating Profit Budget]

Units Actual =
SUM ( fact_sales_plan_actual[actual_units] )

Units Budget =
SUM ( fact_sales_plan_actual[budget_units] )

Unit Variance % =
DIVIDE ( [Units Actual] - [Units Budget], [Units Budget] )

// --- bridge measures, for the waterfall visual ----------------------------

Price Effect =
SUM ( fact_gross_profit_bridge[price_effect] )

Cost Effect =
SUM ( fact_gross_profit_bridge[cost_effect] )

Volume Effect =
SUM ( fact_gross_profit_bridge[volume_effect] )

Mix Effect =
SUM ( fact_gross_profit_bridge[mix_effect] )

// The bridge has to close. If this is not zero, the model is wrong, so put it
// on a card during development and delete it before publishing.
Bridge Check =
[Gross Profit Variance] - ( [Price Effect] + [Cost Effect] + [Volume Effect] + [Mix Effect] )

// --- presentation ---------------------------------------------------------

Variance Label =
VAR Value = [Gross Profit Variance]
RETURN
    IF (
        Value >= 0,
        "Favourable " & FORMAT ( Value, "$#,0,K" ),
        "Unfavourable " & FORMAT ( ABS ( Value ), "$#,0,K" )
    )
"""


def export() -> None:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    connection = connect(read_only=True)
    try:
        for table in TABLES:
            target = EXPORT_DIR / f"{table}.csv"
            connection.execute(f"COPY {table} TO '{target}' (HEADER, DELIMITER ',')")
            rows = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"  {target.name} ({rows:,} rows)")
    finally:
        connection.close()

    (EXPORT_DIR / "dax_measures.txt").write_text(MEASURES, encoding="utf-8")
    (EXPORT_DIR / "model_relationships.txt").write_text(RELATIONSHIPS, encoding="utf-8")
    print("  dax_measures.txt")
    print("  model_relationships.txt")


if __name__ == "__main__":
    export()
