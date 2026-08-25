-- Budget and actuals side by side at the grain they are planned on:
-- month x country x product line.
--
-- A FULL JOIN rather than an inner join on purpose. If a product ships in a
-- country that was never budgeted, or a budgeted line never sells, that row has
-- to appear with a zero on one side instead of disappearing from the report.

CREATE OR REPLACE TABLE plan_vs_actual AS
SELECT
    COALESCE(b.month, a.month)               AS month,
    COALESCE(b.country, a.country)           AS country,
    COALESCE(b.product_line, a.product_line) AS product_line,

    COALESCE(b.budget_units, 0)              AS budget_units,
    COALESCE(b.budget_unit_price, 0)         AS budget_unit_price,
    COALESCE(b.budget_unit_cost, 0)          AS budget_unit_cost,
    COALESCE(a.actual_units, 0)              AS actual_units,
    COALESCE(a.actual_unit_price, 0)         AS actual_unit_price,
    COALESCE(a.actual_unit_cost, 0)          AS actual_unit_cost,

    COALESCE(b.budget_units * b.budget_unit_price, 0)                                   AS budget_revenue,
    COALESCE(b.budget_units * b.budget_unit_cost, 0)                                    AS budget_cogs,
    COALESCE(b.budget_units * (b.budget_unit_price - b.budget_unit_cost), 0)            AS budget_gross_profit,
    COALESCE(a.actual_units * a.actual_unit_price, 0)                                   AS actual_revenue,
    COALESCE(a.actual_units * a.actual_unit_cost, 0)                                    AS actual_cogs,
    COALESCE(a.actual_units * (a.actual_unit_price - a.actual_unit_cost), 0)            AS actual_gross_profit
FROM stg_budget_sales AS b
FULL JOIN stg_actual_sales AS a
       ON a.month = b.month
      AND a.country = b.country
      AND a.product_line = b.product_line;

-- Monthly totals, the view a controller opens first.
CREATE OR REPLACE VIEW monthly_summary AS
SELECT
    month,
    ROUND(SUM(budget_revenue), 2)                                              AS budget_revenue,
    ROUND(SUM(actual_revenue), 2)                                              AS actual_revenue,
    ROUND(SUM(actual_revenue) - SUM(budget_revenue), 2)                        AS revenue_variance,
    ROUND(100.0 * (SUM(actual_revenue) - SUM(budget_revenue))
          / NULLIF(SUM(budget_revenue), 0), 1)                                 AS revenue_variance_pct,
    ROUND(SUM(budget_gross_profit), 2)                                         AS budget_gross_profit,
    ROUND(SUM(actual_gross_profit), 2)                                         AS actual_gross_profit,
    ROUND(100.0 * SUM(budget_gross_profit) / NULLIF(SUM(budget_revenue), 0), 2) AS budget_gross_margin_pct,
    ROUND(100.0 * SUM(actual_gross_profit) / NULLIF(SUM(actual_revenue), 0), 2) AS actual_gross_margin_pct
FROM plan_vs_actual
GROUP BY month
ORDER BY month;
