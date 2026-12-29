# Methodology

## Pipeline
`01_clean_data` -> `02_risk_analysis` -> `03_build_dashboard` -> `04_validate` / `05_validate_sql` -> `06_build_docs`. Raw data is never modified; all 38,576 rows are retained.

## Definitions
- **Resolved:** `loan_status` is Fully Paid or Charged Off. **Current** loans have unknown outcomes and are excluded from risk rates.
- **Charge-off rate (loans):** charged-off loans / resolved loans. **($):** charged-off principal / funded principal.
- **Net cash return:** `total_payment - loan_amount`. Divided by funded principal it is the *break-even* funding + servicing cost: a segment below that cost loses money. It is not annualised, so 60-month loans earn it over a longer period.
- **Bands:** DTI (Under 10% ... 25-30%), income (Under $30K ... $100K+), loan size (Up to $5K ... Over $20K).

## Baseline score
Logistic regression (standardised features, `C=1`, 70/30 stratified split, `random_state=42`). Features known at origination only: grade, purpose, home ownership, verification, employment length, term, interest rate, DTI, log income, loan amount, total accounts. Metric: ROC AUC on the held-out 30%, plus decile lift. Grade-only AUC is 0.659; all features 0.698, so most of the signal is already in grade and term.

## Validation
1. `04_validate.py` recomputes every `Risk Tables` block and the KPI cards in pandas and compares them with the recalculated workbook (also run under a non-default filter selection).
2. `Portfolio Recon` ties totals to the original dashboard.
3. `05_validate_sql.py` runs the SQL in SQLite and compares with the pandas tables.

## Known limitations
See the README. In short: unreliable dates, Current loans all 60-month, no rejected applicants, cash basis, in-sample descriptive results.
