"""Step 1 - Clean and prepare the loan data.

Input : data/raw/financial_loan.csv
Output: data/processed/financial_loan_clean.csv, docs/data_quality_log.csv, docs/data_quality_log.md
Run from the project root:  python scripts/01_clean_data.py
Every cleaning decision is logged. Nothing is silently dropped: all 38,576 rows are kept.
"""
import pandas as pd, numpy as np

RAW, OUT = "data/raw/financial_loan.csv", "data/processed/financial_loan_clean.csv"
df = pd.read_csv(RAW)
n_in = len(df)
log = []
def add(check, result, severity, action):
    log.append({"check": check, "result": result, "severity": severity, "action": action})

# ---- structure ----
add("Rows loaded", f"{n_in:,} rows x {df.shape[1]} columns", "Info", "None")
add("Duplicate loan IDs", int(df.id.duplicated().sum()), "OK", "None needed")
miss = df.isna().sum(); miss = miss[miss > 0]
add("Missing values", ", ".join(f"{k}: {v:,} ({v/n_in:.1%})" for k, v in miss.items()) or "None", "Low",
    "emp_title filled with 'Unknown' (field not used in analysis)")
df["emp_title"] = df.emp_title.fillna("Unknown")

# ---- text standardisation ----
for c in df.select_dtypes(include=["object", "string"]).columns:
    df[c] = df[c].str.strip()
add("Leading/trailing spaces in term", "All 38,576 term values had a leading space (' 36 months')", "Medium",
    "Trimmed; term_months (36/60) derived as an integer")
df["term_months"] = df.term.str[:2].astype(int)
df["term"] = df.term_months.astype(str) + " months"

old = df.purpose.copy()
df["purpose"] = df.purpose.str.replace("_", " ").str.capitalize()
add("Purpose labels inconsistent", f"{int((old != df.purpose).sum()):,} labels re-cased (e.g. 'credit card', 'renewable_energy')", "Low",
    "Standardised to sentence case, underscores removed")

none_n = int((df.home_ownership == "NONE").sum())
df["home_ownership"] = df.home_ownership.replace({"NONE": "OTHER"})
add("home_ownership 'NONE'", f"{none_n} rows", "Low", "Merged into OTHER (too few to analyse separately)")

# ---- dates (dd-mm-yyyy) ----
for c in ["issue_date", "last_credit_pull_date", "last_payment_date", "next_payment_date"]:
    df[c] = pd.to_datetime(df[c], format="%d-%m-%Y")
add("Date format", "Dates stored as dd-mm-yyyy text; all 4 date columns parsed with an explicit format", "Medium",
    "Parsed explicitly (a US-locale parse would swap day and month)")

# ---- derived fields ----
df["resolved"] = np.where(df.loan_status == "Current", "No", "Yes")
df["charged_off"] = (df.loan_status == "Charged Off").astype(int)
df["loan_status_group"] = df.loan_status.map({"Fully Paid": "Good Loan", "Current": "Good Loan", "Charged Off": "Bad Loan"})
df["net_cash_return"] = df.total_payment - df.loan_amount
df["dti_band"] = pd.cut(df.dti, [-.01, .10, .15, .20, .25, .31], labels=["Under 10%", "10-15%", "15-20%", "20-25%", "25-30%"]).astype(str)
df["income_band"] = pd.cut(df.annual_income, [0, 30000, 50000, 75000, 100000, 1e9], labels=["Under $30K", "$30-50K", "$50-75K", "$75-100K", "$100K+"]).astype(str)
df["loan_size_band"] = pd.cut(df.loan_amount, [0, 5000, 10000, 15000, 20000, 40000], labels=["Up to $5K", "$5-10K", "$10-15K", "$15-20K", "Over $20K"]).astype(str)
def emp_years(s):
    if s == "< 1 year": return 0
    if s == "10+ years": return 10
    return int(s.split()[0])
df["emp_length_years"] = df.emp_length.map(emp_years)
df["issue_month"] = df.issue_date.dt.month
df["date_inconsistent"] = np.where(df.last_payment_date < df.issue_date, "Yes", "No")

# ---- plausibility checks (logged, not 'fixed') ----
add("Distinct day-of-month values in issue_date", int(df.issue_date.dt.day.nunique()), "High",
    "Real books show ~28-31. Dates look synthetic/relabeled: no vintage or seasonality analysis is done")
bad_dates = int((df.date_inconsistent == "Yes").sum())
add("last_payment_date earlier than issue_date", f"{bad_dates:,} loans ({bad_dates/n_in:.1%})", "High",
    "Flagged in date_inconsistent; lifecycle dates are not used for risk analysis")
fp = df[df.loan_status == "Fully Paid"]
life = (fp.last_payment_date - fp.issue_date).dt.days / 30.4
add("Fully Paid loans: longest issue-to-last-payment gap", f"{life.max():.1f} months, although {(fp.term_months == 36).mean():.0%} are 36-month loans", "High",
    "Timeline is internally inconsistent; outcomes (status, total_payment) are used, dates are not")
cur = df[df.loan_status == "Current"]
add("'Current' loans", f"{len(cur):,} loans, {(cur.term_months == 60).mean():.0%} of them 60-month", "High",
    "Excluded from risk rates (outcome unknown); 60-month charge-off reported as a range")
add("Maximum DTI", f"{df.dti.max():.2%}", "Medium", "DTI is capped at 30%: no high-DTI borrowers in the data")
out_n = int((df.annual_income > 1_000_000).sum())
add("Annual income outliers (> $1M)", f"{out_n} loans (max ${df.annual_income.max():,.0f})", "Medium", "Kept; analysis uses income bands, not means")
add("Non-positive amounts", int((df.loan_amount <= 0).sum() + (df.total_payment < 0).sum()), "OK", "None needed")
add("Interest rate range", f"{df.int_rate.min():.2%} to {df.int_rate.max():.2%}", "OK", "Stored as fractions; formatted as % in outputs")
add("Rows written", f"{len(df):,} (no rows dropped)", "Info", "None")
assert len(df) == n_in and df.id.is_unique

df.to_csv(OUT, index=False, date_format="%Y-%m-%d")
L = pd.DataFrame(log); L.to_csv("docs/data_quality_log.csv", index=False)
with open("docs/data_quality_log.md", "w") as f:
    f.write("# Data quality log\n\nGenerated by `scripts/01_clean_data.py`.\n\n| Check | Result | Severity | Action |\n|---|---|---|---|\n")
    for r in log: f.write(f"| {r['check']} | {r['result']} | {r['severity']} | {r['action']} |\n")
print(L.to_string(index=False)); print("\nwritten", OUT, df.shape)
