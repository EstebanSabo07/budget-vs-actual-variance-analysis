# Budget vs Actual: Variance Analysis and Commentary

Vantera Medical is a (fictional) distributor of medical devices selling four product
lines in six Latin American countries. It closed the first half of 2026 having sold
**17.7% more units than it budgeted** and still **missed its revenue plan by 2.7%**, with
operating profit **44% below budget**.

This project takes the budget and the actuals and answers the question a controller has
to answer before the review meeting:

> **We sold more and earned less. Where exactly did the money go, and what should we do
> about it?**

The short version: volume was worth an extra $961K of gross profit, and the mix that
volume arrived in gave $1,039K of it back.

---

## The half in one table

| | Budget | Actual | Variance | vs budget |
|---|---:|---:|---:|---:|
| Revenue | $14,468,988 | $14,084,975 | -$384,013 | -2.7% |
| Cost of goods sold | $9,040,100 | $9,129,980 | -$89,880 | +1.0% |
| **Gross profit** | **$5,428,888** | **$4,954,996** | **-$473,892** | **-8.7%** |
| Operating expenses | $4,025,000 | $4,173,239 | -$148,239 | +3.7% |
| **Operating profit** | **$1,403,888** | **$781,757** | **-$622,131** | **-44.3%** |

Gross margin came in at 35.2% against a planned 37.5%, 2.3 percentage points below plan.

## What the analysis found

**Volume was never the problem.**
The company sold 80,662 units against a plan of 68,526. If units were the measure, this
was a good half.

**Almost all of the extra volume arrived in the cheapest line.**
Consumables sold 24.2% above plan and grew from 76.4% to 80.7% of units. Patient
Monitoring, which earns $450 of gross profit per unit against $14.50 for a consumable, came in 11.8%
short, and Surgical 6.6% short. Selling more units of the wrong thing is what a mix
variance measures, and here it is the single largest number in the bridge.

![Gross profit bridge](outputs/charts/01_gross_profit_bridge.png)

**The growth was bought.**
The average selling price on Consumables ran 4.7% below the budgeted price, which is what
a discount to win volume looks like after the fact. Unit cost on the same line ran 8.5%
above standard following a supplier change. Price and cost together took $397K.

![Revenue vs budget by month](outputs/charts/02_revenue_vs_budget.png)
![Gross margin by month](outputs/charts/03_gross_margin.png)

**This was not a bad month that dragged the half down.**
Revenue missed in all six months and gross margin ran below plan in all six. A shortfall
that consistent is structural, not a timing problem, and it will repeat in the second
half unless something changes.

![Revenue variance by product line](outputs/charts/04_product_line_variance.png)

**Operating leverage turned an 8.7% gross profit miss into a 44.3% operating profit miss.**
The cost base barely moves with volume, so nothing absorbed the shortfall. Operating
expenses ran 3.7% over budget, concentrated in Logistics and Marketing, but at $148K that
is small next to the $474K of gross profit that never arrived. The expense overrun is
worth a conversation. It is not the story.

![Operating expense variance](outputs/charts/05_opex_variance.png)

## What I would recommend

1. **Stop measuring the commercial team on revenue.** On the current plan they can hit the
   revenue number and miss the profit number, which is close to what happened.
   Gross profit per customer is the measure that would have caught this in February.
2. **Quantify the Consumables discounting by customer before the H2 budget is locked.** A
   4.7% price gap across that volume is worth $128K on its own and is currently invisible
   in the plan.
3. **Confirm the 8.5% unit cost movement with procurement.** If the supplier change is
   permanent, the standard cost is wrong, and every H2 margin forecast built on it is
   wrong too.
4. **Rebuild the H2 forecast on the actual mix, not the budgeted mix.** The plan still
   assumes 23.6% of units come from the three high-margin lines. The business is currently
   running at 19.3%.

The full commentary, in the form it would be sent to a leadership team, is in
[`outputs/commentary.md`](outputs/commentary.md). It is generated from the database on
every run, so it cannot quote a number the model does not support.

---

## The method: price, volume and mix

"Revenue was 2.7% below plan" is not an answer, because it does not say whether the
company sold fewer things, charged less for them, or sold a different combination of
them. The decomposition below splits the gap into effects that add back to the total
exactly, so the bridge always closes and every piece can be audited.

For each product line, with `q` units, `p` average price, `c` average unit cost, `b` for
budget and `a` for actual, and `mb` the product's share of budgeted units:

```
price effect   =  (pa - pb) * qa
cost effect    = -(ca - cb) * qa
volume effect  =  (qa_total - qb_total) * mb * (pb - cb)
mix effect     =  (pb - cb) * (qa - qa_total * mb)
```

Volume answers "what would the extra units have been worth in the budgeted mix", and mix
picks up the rest: the effect of those units being distributed differently than planned.
The four effects sum to actual gross profit minus budget gross profit, and a test asserts
it on every run. A bridge that does not close is not an approximation, it is a mistake,
and it is the kind that survives review because each individual number looks plausible.

The same decomposition applied to revenue instead of gross profit drops the cost effect
and leaves the classic three-way price/volume/mix split. Both are in
`sql/03_variance_bridge.sql`.

### Other decisions worth explaining

**Favourable and unfavourable are derived once, in SQL.** A cost above budget is
unfavourable; revenue above budget is favourable. Mixing the two up on a single line is
the most common way a variance pack ends up saying the opposite of what it means, so the
flag lives in the model rather than in each visual, and a test checks it.

**Margin variance is reported in percentage points, not percent.** A margin falling from
37.5% to 35.2% has moved 2.3 points. Calling it a 6.1% fall is technically true and
completely useless to the reader.

**Budget and actual sit on the same row, not stacked in a scenario column.** Variance
measures then subtract two columns instead of filtering the same table twice, which is
easier to read in DAX and considerably cheaper on a large model.

**The bridge table is deliberately not related to the month or country dimensions.** It is
calculated for the whole period at product line grain, so slicing it by month would return
numbers that do not add up. Leaving the relationship out makes the wrong slice impossible
rather than merely discouraged.

## How it is built

```
Budget + actual extracts  ->  DuckDB (5 SQL models)  ->  star schema  ->  Power BI export
                                                     \
                                                      ->  charts + written commentary
```

| Layer | What happens | Files |
|---|---|---|
| Source | Budget and actual sales, budget and actual opex | `data/*.csv` |
| Staging | Types fixed, nothing else | `sql/01_staging.sql` |
| Plan vs actual | Full join at month x country x product line, revenue and COGS derived | `sql/02_plan_vs_actual.sql` |
| Bridge | Price, cost, volume and mix effects for revenue and gross profit | `sql/03_variance_bridge.sql` |
| Opex and P&L | Cost centre variances and the period P&L with favourable flags | `sql/04_opex_and_pnl.sql` |
| Model | Star schema for Power BI | `sql/05_star_schema.sql` |

**Stack:** Python (pandas, matplotlib), SQL on DuckDB, Power BI, pytest, Git.

The Power BI model, the relationship list and 28 DAX measures are exported to
[`outputs/powerbi/`](outputs/powerbi/), including a `Bridge Check` measure that returns
zero when the waterfall reconciles and something else when the model has been broken.

### Checks

```
$ python -m pytest tests/ -q
9 passed
```

The tests cover the revenue bridge closing, the gross profit bridge closing, the bridge
endpoints matching the P&L, the volume effect being valued at the budgeted mix rather
than the actual one, the P&L lines adding up, the favourable flag pointing the right way
on both revenue and cost lines, and no budget or actual rows being dropped by the join.

---

## Running it

```bash
pip install -r requirements.txt
python run_pipeline.py     # data, database, charts, Power BI export, commentary
python -m pytest tests/ -q
```

```
budget-vs-actual-variance-analysis/
├── data/                 budget and actual extracts
├── sql/                  the five models, in the order they run
├── src/                  data generation, database build, charts, exports, commentary
├── tests/                nine checks, including the bridge reconciliation
├── outputs/
│   ├── charts/           the five images used above
│   ├── powerbi/          star schema CSVs, relationships, DAX measures
│   └── commentary.md     the written variance commentary
└── run_pipeline.py
```

## Notes on the data

The company and its numbers are synthetic, generated by `src/generate_data.py` from a
fixed seed. Budgets and actuals are confidential in every company that has them, and a
portfolio project that depends on a private extract cannot be run by the person reading
it. The generator was built to reproduce the situation that makes a variance analysis
worth doing rather than a comfortable one: volume ahead of plan, mix moving against the
margin, a price concession that nobody wrote down, a unit cost change from a supplier
switch, and a cost base that does not flex. Everything downstream of the CSV files is the
same work it would be against a real planning extract.
