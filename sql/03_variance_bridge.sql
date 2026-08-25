-- Price, volume and mix.
--
-- "Revenue beat budget by 4%" is not an answer, because it does not say whether
-- the company sold more, charged more, or sold a different set of things. This
-- model splits the gap into effects that add back exactly to the total, so the
-- bridge always closes and the split can be audited line by line.
--
-- Notation used below, per product line i:
--     qb, qa  budgeted and actual units
--     pb, pa  budgeted and actual average unit price
--     cb, ca  budgeted and actual average unit cost
--     mb      the product's share of budgeted units (its budgeted mix)
--
-- Revenue effects:
--     price  = (pa - pb) * qa
--     volume = (qa_total - qb_total) * mb * pb
--     mix    = pb * (qa - qa_total * mb)
--
-- The three sum to actual revenue minus budget revenue. Volume answers "what if
-- we had sold this many units in the budgeted mix", and mix picks up the rest:
-- the effect of those units being distributed differently than planned.

CREATE OR REPLACE TABLE product_rates AS
SELECT
    product_line,
    SUM(budget_units)                                                   AS qb,
    SUM(actual_units)                                                   AS qa,
    SUM(budget_revenue)                                                 AS budget_revenue,
    SUM(actual_revenue)                                                 AS actual_revenue,
    SUM(budget_cogs)                                                    AS budget_cogs,
    SUM(actual_cogs)                                                    AS actual_cogs,
    SUM(budget_revenue) / NULLIF(SUM(budget_units), 0)                  AS pb,
    SUM(actual_revenue) / NULLIF(SUM(actual_units), 0)                  AS pa,
    SUM(budget_cogs)    / NULLIF(SUM(budget_units), 0)                  AS cb,
    SUM(actual_cogs)    / NULLIF(SUM(actual_units), 0)                  AS ca
FROM plan_vs_actual
GROUP BY product_line;

CREATE OR REPLACE VIEW revenue_bridge AS
WITH totals AS (
    SELECT
        *,
        SUM(qb) OVER () AS qb_total,
        SUM(qa) OVER () AS qa_total
    FROM product_rates
)
SELECT
    product_line,
    ROUND(budget_revenue, 2)                                           AS budget_revenue,
    ROUND(actual_revenue, 2)                                           AS actual_revenue,
    ROUND(actual_revenue - budget_revenue, 2)                          AS total_variance,
    ROUND((pa - pb) * qa, 2)                                           AS price_effect,
    ROUND((qa_total - qb_total) * (qb / qb_total) * pb, 2)             AS volume_effect,
    ROUND(pb * (qa - qa_total * (qb / qb_total)), 2)                   AS mix_effect
FROM totals
ORDER BY total_variance DESC;

-- The same idea applied to gross profit, which is the number the business
-- actually manages. Four effects instead of three: price and cost move the
-- margin per unit, volume and mix move how many of each unit were sold.
--
--     price  =  (pa - pb) * qa
--     cost   = -(ca - cb) * qa
--     volume =  (qa_total - qb_total) * mb * (pb - cb)
--     mix    =  (pb - cb) * (qa - qa_total * mb)

CREATE OR REPLACE VIEW gross_profit_bridge AS
WITH totals AS (
    SELECT
        *,
        SUM(qb) OVER () AS qb_total,
        SUM(qa) OVER () AS qa_total
    FROM product_rates
)
SELECT
    product_line,
    ROUND(budget_revenue - budget_cogs, 2)                                       AS budget_gross_profit,
    ROUND(actual_revenue - actual_cogs, 2)                                       AS actual_gross_profit,
    ROUND((actual_revenue - actual_cogs) - (budget_revenue - budget_cogs), 2)    AS total_variance,
    ROUND((pa - pb) * qa, 2)                                                     AS price_effect,
    ROUND(-(ca - cb) * qa, 2)                                                    AS cost_effect,
    ROUND((qa_total - qb_total) * (qb / qb_total) * (pb - cb), 2)                AS volume_effect,
    ROUND((pb - cb) * (qa - qa_total * (qb / qb_total)), 2)                      AS mix_effect
FROM totals
ORDER BY total_variance DESC;

-- Company level bridge, the waterfall in the report.
CREATE OR REPLACE VIEW gross_profit_bridge_total AS
SELECT
    ROUND(SUM(budget_gross_profit), 2) AS budget_gross_profit,
    ROUND(SUM(price_effect), 2)        AS price_effect,
    ROUND(SUM(cost_effect), 2)         AS cost_effect,
    ROUND(SUM(volume_effect), 2)       AS volume_effect,
    ROUND(SUM(mix_effect), 2)          AS mix_effect,
    ROUND(SUM(actual_gross_profit), 2) AS actual_gross_profit
FROM gross_profit_bridge;
