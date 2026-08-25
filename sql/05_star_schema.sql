-- Star schema for Power BI.
--
-- The fact table keeps budget and actual on the same row rather than stacking
-- them in a scenario column. Variance measures then subtract two columns
-- instead of filtering the same table twice, which is both easier to read and
-- considerably cheaper on a large model.

CREATE OR REPLACE TABLE dim_product_line AS
SELECT DISTINCT
    product_line,
    CASE product_line
        WHEN 'Consumables' THEN 'High volume'
        WHEN 'Patient Monitoring' THEN 'Capital equipment'
        ELSE 'Core'
    END AS category
FROM plan_vs_actual;

CREATE OR REPLACE TABLE dim_country AS
SELECT DISTINCT
    country,
    CASE country
        WHEN 'Mexico' THEN 'North'
        WHEN 'Costa Rica' THEN 'Central America'
        WHEN 'Panama' THEN 'Central America'
        ELSE 'South'
    END AS region
FROM plan_vs_actual;

CREATE OR REPLACE TABLE dim_cost_centre AS
SELECT DISTINCT
    cost_centre,
    CASE WHEN cost_centre IN ('Sales', 'Marketing') THEN 'Commercial'
         WHEN cost_centre IN ('Logistics', 'Customer Service') THEN 'Operations'
         ELSE 'Support'
    END AS function_group
FROM opex_variance;

CREATE OR REPLACE TABLE dim_month AS
SELECT
    month                       AS month_key,
    strftime(month, '%Y-%m')    AS year_month,
    strftime(month, '%b')       AS month_name,
    EXTRACT(month FROM month)   AS month_number,
    EXTRACT(quarter FROM month) AS quarter
FROM (SELECT DISTINCT month FROM plan_vs_actual)
ORDER BY month;

CREATE OR REPLACE TABLE fact_sales_plan_actual AS
SELECT
    month AS month_key,
    country,
    product_line,
    budget_units,
    actual_units,
    budget_revenue,
    actual_revenue,
    budget_cogs,
    actual_cogs,
    budget_gross_profit,
    actual_gross_profit
FROM plan_vs_actual;

CREATE OR REPLACE TABLE fact_opex AS
SELECT
    month AS month_key,
    cost_centre,
    budget_amount,
    actual_amount
FROM opex_variance;

-- The bridge is small and fully derived, so it ships as its own table rather
-- than being recalculated in DAX where the algebra would be hard to review.
CREATE OR REPLACE TABLE fact_gross_profit_bridge AS
SELECT * FROM gross_profit_bridge;
