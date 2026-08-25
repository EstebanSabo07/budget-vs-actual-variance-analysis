-- Operating expenses by cost centre, and the P&L that sits on top of everything.
--
-- Sign convention: a favourable variance is one that helps operating profit. For
-- revenue that means actual above budget; for a cost it means actual below
-- budget. Mixing the two up is the most common way a variance pack ends up
-- saying the opposite of what it means, so the flag is derived once, here.

CREATE OR REPLACE TABLE opex_variance AS
SELECT
    COALESCE(b.month, a.month)             AS month,
    COALESCE(b.cost_centre, a.cost_centre) AS cost_centre,
    COALESCE(b.budget_amount, 0)           AS budget_amount,
    COALESCE(a.actual_amount, 0)           AS actual_amount,
    ROUND(COALESCE(b.budget_amount, 0) - COALESCE(a.actual_amount, 0), 2) AS variance,
    CASE WHEN COALESCE(a.actual_amount, 0) <= COALESCE(b.budget_amount, 0)
         THEN 'Favourable' ELSE 'Unfavourable' END AS variance_type
FROM stg_budget_opex AS b
FULL JOIN stg_actual_opex AS a
       ON a.month = b.month AND a.cost_centre = b.cost_centre;

CREATE OR REPLACE VIEW opex_by_cost_centre AS
SELECT
    cost_centre,
    ROUND(SUM(budget_amount), 2)                                       AS budget_amount,
    ROUND(SUM(actual_amount), 2)                                       AS actual_amount,
    ROUND(SUM(budget_amount) - SUM(actual_amount), 2)                  AS variance,
    ROUND(100.0 * (SUM(actual_amount) - SUM(budget_amount))
          / NULLIF(SUM(budget_amount), 0), 1)                          AS overspend_pct,
    CASE WHEN SUM(actual_amount) <= SUM(budget_amount)
         THEN 'Favourable' ELSE 'Unfavourable' END                     AS variance_type
FROM opex_variance
GROUP BY cost_centre
ORDER BY variance;

-- Full P&L for the period, budget against actual, with the variance a reader
-- can add up down the column.
CREATE OR REPLACE VIEW pnl_summary AS
WITH sales AS (
    SELECT
        SUM(budget_revenue)      AS budget_revenue,
        SUM(actual_revenue)      AS actual_revenue,
        SUM(budget_cogs)         AS budget_cogs,
        SUM(actual_cogs)         AS actual_cogs
    FROM plan_vs_actual
),
opex AS (
    SELECT SUM(budget_amount) AS budget_opex, SUM(actual_amount) AS actual_opex
    FROM opex_variance
),
lines AS (
    SELECT 1 AS line_order, 'Revenue' AS line_item,
           budget_revenue AS budget, actual_revenue AS actual, 1 AS favourable_when_higher FROM sales
    UNION ALL
    SELECT 2, 'Cost of goods sold', budget_cogs, actual_cogs, 0 FROM sales
    UNION ALL
    SELECT 3, 'Gross profit', budget_revenue - budget_cogs, actual_revenue - actual_cogs, 1 FROM sales
    UNION ALL
    SELECT 4, 'Operating expenses', budget_opex, actual_opex, 0 FROM opex
    UNION ALL
    SELECT 5, 'Operating profit',
           (SELECT budget_revenue - budget_cogs FROM sales) - (SELECT budget_opex FROM opex),
           (SELECT actual_revenue - actual_cogs FROM sales) - (SELECT actual_opex FROM opex),
           1
)
SELECT
    line_item,
    ROUND(budget, 2)                                        AS budget,
    ROUND(actual, 2)                                        AS actual,
    ROUND(CASE WHEN favourable_when_higher = 1
               THEN actual - budget ELSE budget - actual END, 2) AS variance,
    ROUND(100.0 * (actual - budget) / NULLIF(budget, 0), 1) AS actual_vs_budget_pct,
    CASE WHEN (favourable_when_higher = 1 AND actual >= budget)
           OR (favourable_when_higher = 0 AND actual <= budget)
         THEN 'Favourable' ELSE 'Unfavourable' END          AS variance_type
FROM lines
ORDER BY line_order;
