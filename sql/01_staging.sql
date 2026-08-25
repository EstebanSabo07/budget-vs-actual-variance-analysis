-- Staging layer: load the four planning extracts and fix types. Nothing else.

CREATE OR REPLACE TABLE stg_budget_sales AS
SELECT
    CAST(month AS DATE)                          AS month,
    country,
    product_line,
    CAST(budget_units AS INTEGER)                AS budget_units,
    CAST(budget_unit_price AS DECIMAL(12, 4))    AS budget_unit_price,
    CAST(budget_unit_cost AS DECIMAL(12, 4))     AS budget_unit_cost
FROM read_csv_auto('data/budget_sales.csv');

CREATE OR REPLACE TABLE stg_actual_sales AS
SELECT
    CAST(month AS DATE)                          AS month,
    country,
    product_line,
    CAST(actual_units AS INTEGER)                AS actual_units,
    CAST(actual_unit_price AS DECIMAL(12, 4))    AS actual_unit_price,
    CAST(actual_unit_cost AS DECIMAL(12, 4))     AS actual_unit_cost
FROM read_csv_auto('data/actual_sales.csv');

CREATE OR REPLACE TABLE stg_budget_opex AS
SELECT
    CAST(month AS DATE)                          AS month,
    cost_centre,
    CAST(budget_amount AS DECIMAL(12, 2))        AS budget_amount
FROM read_csv_auto('data/budget_opex.csv');

CREATE OR REPLACE TABLE stg_actual_opex AS
SELECT
    CAST(month AS DATE)                          AS month,
    cost_centre,
    CAST(actual_amount AS DECIMAL(12, 2))        AS actual_amount
FROM read_csv_auto('data/actual_opex.csv');
