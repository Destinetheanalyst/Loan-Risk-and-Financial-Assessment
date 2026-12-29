# Data dictionary

File: `data/processed/financial_loan_clean.csv` (35 columns; the 19 used by the dashboard are on its `Data` sheet). Other original columns (member_id, address, application_type, emp_title, installment, total_acc, dates, etc.) are retained unchanged.

| Field | Type | Description |
|---|---|---|
| `id` | Original | Unique loan identifier |
| `grade` | Original | Lender-assigned risk grade, A (best) to G (worst) |
| `term` | Cleaned | Loan term as text: '36 months' or '60 months' (source had a leading space) |
| `purpose` | Cleaned | Stated loan purpose, sentence case |
| `verification_status` | Original | Whether income was verified |
| `home_ownership` | Cleaned | MORTGAGE / RENT / OWN / OTHER ('NONE' merged into OTHER) |
| `emp_length` | Original | Employment length bucket, '< 1 year' to '10+ years' |
| `address_state` | Original | Borrower state |
| `loan_status` | Original | Fully Paid, Charged Off or Current |
| `resolved` | Derived | Yes if Fully Paid or Charged Off; No if Current (outcome unknown) |
| `loan_amount` | Original | Principal funded ($) |
| `total_payment` | Original | Cash received to date ($). Outcome field: never use as a model input |
| `int_rate` | Original | Interest rate as a fraction (0.1229 = 12.29%) |
| `dti` | Original | Debt-to-income ratio as a fraction; capped at 30% in this data |
| `annual_income` | Original | Self-reported annual income ($); contains a $6M outlier |
| `dti_band` | Derived | DTI bucket: Under 10%, 10-15%, 15-20%, 20-25%, 25-30% |
| `income_band` | Derived | Income bucket: Under $30K ... $100K+ |
| `loan_size_band` | Derived | Loan amount bucket: Up to $5K ... Over $20K |
| `date_inconsistent` | Derived | Yes if last_payment_date is earlier than issue_date (40% of loans) |
| `charged_off` | Derived (CSV only) | 1 if Charged Off else 0 |
| `net_cash_return` | Derived (CSV only) | total_payment - loan_amount |
| `loan_status_group` | Derived (CSV only) | Original dashboard grouping: Good = Fully Paid + Current, Bad = Charged Off |
| `term_months` | Derived (CSV only) | 36 or 60 as an integer |
| `emp_length_years` | Derived (CSV only) | 0 to 10, numeric employment length |
