"""
Generates the budget and the actuals for the first half of 2026.

Same fictional company as the receivables project: Vantera Medical, a medical
device distributor selling four product lines in six Latin American countries.

The budget is what the company told its board it would do. The actuals are what
happened. The gap between them is the whole point of the project, so the
generator deliberately builds in a story that a variance analysis can uncover:

  * volume came in ahead of plan, mostly in the cheapest product line
  * average selling prices slipped, because that growth was bought with discounts
  * unit costs rose in one product line after a supplier change
  * two cost centres overspent while the rest held the line

Written out as four CSVs, the shape a planning system usually exports.
"""

from __future__ import annotations

import csv
import random
from datetime import date
from pathlib import Path

SEED = 20260630
MONTHS = [date(2026, month, 1) for month in range(1, 7)]

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

COUNTRIES = ["Costa Rica", "Mexico", "Colombia", "Chile", "Peru", "Panama"]

# product line: (budget units per country per month, budget price, budget unit cost)
PRODUCT_LINES = {
    "Surgical": (140, 880.0, 545.0),
    "Diagnostics": (210, 460.0, 275.0),
    "Patient Monitoring": (95, 1_240.0, 790.0),
    "Consumables": (1_450, 42.0, 27.5),
}

COUNTRY_WEIGHT = {
    "Costa Rica": 0.85, "Mexico": 1.55, "Colombia": 1.10,
    "Chile": 0.95, "Peru": 0.80, "Panama": 0.75,
}

# How actuals drift away from plan, by product line.
# (volume multiplier, price multiplier, unit cost multiplier)
ACTUAL_DRIFT = {
    "Surgical": (0.94, 0.995, 1.005),
    "Diagnostics": (1.02, 0.975, 1.010),
    "Patient Monitoring": (0.88, 1.010, 1.002),
    "Consumables": (1.26, 0.955, 1.085),  # the volume win, the discount, the supplier problem
}

# Annual operating expense budget by cost centre. A distributor at this revenue
# runs an opex base a little under 30% of sales, which leaves the business with
# real operating leverage: a small gross profit miss turns into a large
# operating profit miss, because almost none of this base moves with volume.
COST_CENTRES = {
    "Sales": 2_680_000,
    "Marketing": 1_180_000,
    "Logistics": 1_960_000,
    "Customer Service": 880_000,
    "Finance": 740_000,
    "IT": 610_000,
}

# Cost centres that overspent, and by how much on average.
OPEX_DRIFT = {
    "Sales": 1.05,
    "Marketing": 1.14,
    "Logistics": 1.09,
    "Customer Service": 0.98,
    "Finance": 1.01,
    "IT": 0.96,
}


# Each line has its own shape across the half year: public health tenders land in
# Q2 and pull surgical and monitoring with them, while consumables reorder at a
# fairly steady rate all year. The budget is built on these curves, which is why
# the budgeted margin moves a little from month to month even at standard prices.
SEASONALITY = {
    "Surgical": {1: 0.86, 2: 0.92, 3: 1.03, 4: 1.14, 5: 1.16, 6: 0.95},
    "Diagnostics": {1: 0.94, 2: 0.97, 3: 1.01, 4: 1.05, 5: 1.07, 6: 0.99},
    "Patient Monitoring": {1: 0.80, 2: 0.88, 3: 1.05, 4: 1.20, 5: 1.22, 6: 0.92},
    "Consumables": {1: 0.98, 2: 0.99, 3: 1.01, 4: 1.02, 5: 1.02, 6: 1.00},
}


def seasonality(month: date, product_line: str) -> float:
    return SEASONALITY[product_line][month.month]


def generate(seed: int = SEED):
    rng = random.Random(seed)
    budget_sales, actual_sales = [], []
    budget_opex, actual_opex = [], []

    for month in MONTHS:
        for country in COUNTRIES:
            for product_line, (base_units, price, unit_cost) in PRODUCT_LINES.items():
                planned_units = round(base_units * COUNTRY_WEIGHT[country] * seasonality(month, product_line))
                budget_sales.append(
                    {
                        "month": month.isoformat(),
                        "country": country,
                        "product_line": product_line,
                        "budget_units": planned_units,
                        "budget_unit_price": round(price, 2),
                        "budget_unit_cost": round(unit_cost, 2),
                    }
                )

                volume_drift, price_drift, cost_drift = ACTUAL_DRIFT[product_line]
                actual_sales.append(
                    {
                        "month": month.isoformat(),
                        "country": country,
                        "product_line": product_line,
                        "actual_units": max(round(planned_units * volume_drift * rng.gauss(1, 0.05)), 0),
                        "actual_unit_price": round(price * price_drift * rng.gauss(1, 0.012), 2),
                        "actual_unit_cost": round(unit_cost * cost_drift * rng.gauss(1, 0.008), 2),
                    }
                )

        for cost_centre, annual_budget in COST_CENTRES.items():
            monthly_budget = annual_budget / 12
            budget_opex.append(
                {
                    "month": month.isoformat(),
                    "cost_centre": cost_centre,
                    "budget_amount": round(monthly_budget, 2),
                }
            )
            actual_opex.append(
                {
                    "month": month.isoformat(),
                    "cost_centre": cost_centre,
                    "actual_amount": round(monthly_budget * OPEX_DRIFT[cost_centre] * rng.gauss(1, 0.04), 2),
                }
            )

    return budget_sales, actual_sales, budget_opex, actual_opex


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    budget_sales, actual_sales, budget_opex, actual_opex = generate()
    write_csv(DATA_DIR / "budget_sales.csv", budget_sales)
    write_csv(DATA_DIR / "actual_sales.csv", actual_sales)
    write_csv(DATA_DIR / "budget_opex.csv", budget_opex)
    write_csv(DATA_DIR / "actual_opex.csv", actual_opex)
    print(f"budget_sales: {len(budget_sales):>4} rows")
    print(f"actual_sales: {len(actual_sales):>4} rows")
    print(f"budget_opex:  {len(budget_opex):>4} rows")
    print(f"actual_opex:  {len(actual_opex):>4} rows")
    print(f"written to {DATA_DIR}")


if __name__ == "__main__":
    main()
