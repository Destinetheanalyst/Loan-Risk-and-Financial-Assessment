# Loan Risk & Financial Assessment

**Where do charge-offs concentrate in a $417M consumer-loan book, and is pricing compensating for them?**

An end-to-end credit-risk analysis of 38,576 personal loans: data cleaning, SQL, a formula-driven Excel dashboard, a baseline risk score, and a validation suite. It answers where a lender loses money, not just how big the portfolio is.

<img width="1842" height="794" alt="Screenshot 2026-12-26 002529" src="https://github.com/user-attachments/assets/ae203f42-1ed4-46a9-8632-743a6449e7c7" />


## Headline findings

Basis: 37,478 *resolved* loans (Fully Paid or Charged Off), $416.9M funded. The 1,098 "Current" loans are excluded because their outcome is unknown.

1. **The book earns 7.7% on principal, but charge-offs absorb 47% of the profit from loans that repay.** Fully Paid loans netted +$60.2M; Charged Off loans netted -$28.2M. Charged-off loans still returned 57% of principal in cash.
2. **Pricing rises 2.9x from grade A to G, but charge-offs rise 5.8x.** Charge-off rates run 5.7% (A) to 33.1% (G); average rates run 7.3% to 21.3%. Net return peaks at 9.5% in grade D and does not improve for E (9.3%) or F (8.4%).
3. **60-month loans are 35% of funded dollars but 56% of charge-off dollars.** Their charge-off rate is 22.3%-25.0% against 10.7% for 36-month loans. A range is reported because every "Current" loan is 60-month (see Limitations).
4. **Small business is the one purpose that loses money:** 26.7% charge-off, -2.8% net return (-$0.64M). The 60-month small-business loans are the worst large cell: 39.6% charge-off, -8.9% return (-$0.78M, n=500). Even grade B, 36-month small-business loans lose money (-2.4%, n=331).
5. **Larger loans carry more risk for less return.** Loans above $20K are 27% of funded dollars, charge off at 20.0% and return 5.9%, against 8.4%-9.1% for loans up to $15K.
6. **A simple score concentrates the risk, but only moderately.** A logistic regression on origination-time fields reaches a test AUC of 0.70. The riskiest decile charges off at 34.9% against 2.6% for the safest, and the riskiest 20% hold 40% of all charge-offs.

<img width="1445" height="782" alt="01_grade_risk_vs_return" src="https://github.com/user-attachments/assets/84d6261a-b03e-4401-9823-ebf6b454e66c" />


## What the data does *not* support

- **Declining grades F and G would have reduced profit.** They returned 9.4% on principal in cash terms (+$2.19M). Declining only pays off if funding plus servicing costs exceed about that figure over the loan life. The data has no cost information, so this is a break-even test, not a recommendation (see the `Policy What-If` sheet).
- **Employment length, home ownership and verification status do not separate risk.** Charge-off by employment length ranges 12.7%-15.6% with no pattern; "10+ years" is the riskiest bucket. Verified loans charge off *more* than unverified ones (16.5% vs 12.4%), most likely because verification is applied to larger loans. Treat that as selection, not as evidence that verification hurts.
- **Seasonality and vintage trends.** Loan lifecycle dates are unreliable (see Limitations), so no monthly or cohort risk trend is claimed.

## Detailed findings

### Pricing vs loss by grade

| Grade | Loans | Charge-off rate | Avg interest rate | Net cash return |
|---|---:|---:|---:|---:|
| A | 9,654 | 5.7% | 7.3% | 4.5% |
| B | 11,347 | 11.8% | 11.0% | 7.3% |
| C | 7,647 | 16.6% | 13.5% | 8.9% |
| D | 4,966 | 21.6% | 15.7% | 9.5% |
| E | 2,611 | 26.5% | 17.6% | 9.3% |
| F | 957 | 32.5% | 19.6% | 8.4% |
| G | 296 | 33.1% | 21.3% | 12.4% |
| **All** | **37,478** | **14.2%** | **12.0%** | **7.7%** |

Grade G is small (n=296) and noisy. Net return is cash received minus principal funded, before funding cost, servicing and operating cost.

### Term

<img width="1530" height="714" alt="02_term_risk" src="https://github.com/user-attachments/assets/a4411a41-cec6-458f-a128-e30b13a67592" />


In grades A, B, C, D, E, F, 60-month loans charge off at a higher rate than 36-month loans (for example grade B: 18.5% vs 10.2%; grade C: 23.5% vs 14.0%); grade G reverses, but has only 56 36-month loans. Yet 60-month loans earn a lower return (7.2% vs 7.9%) over a longer period, so the per-year gap is wider.

### Purpose

<img width="1445" height="850" alt="03_purpose_net_return" src="https://github.com/user-attachments/assets/36cb2747-647f-4a86-8824-fe7a9e519923" />


Debt consolidation is 47% of volume and sits near the average (15.0% charge-off, 8.3% return). Credit card (10.4%, 10.1%) and wedding (9.5%, 10.3%) are the strongest large segments.

### Loan size and income

<img width="1615" height="714" alt="04_size_income" src="https://github.com/user-attachments/assets/be578c8b-a71e-4c05-8494-fb9b07631f4a" />


Income is a clear secondary signal: charge-off falls from 17.6% under $30K to 10.8% above $100K, and net return rises from 4.9% to 10.7%. DTI shows a moderate gradient (12.3% under 10% DTI to 16.5% at 20-25%); the 25-30% band (n=596) breaks the pattern, and DTI is capped at 30% in this data.

### Geography

NV (21.8%, n=464) and FL (17.8%, n=2,691) charge off well above the 14.2% average; TX (11.6%) and PA (11.8%) are the lowest (states with 300+ resolved loans). State is not an actionable lever without knowing the cause.

### Baseline score

<img width="1445" height="714" alt="05_score_deciles" src="https://github.com/user-attachments/assets/20ed6640-f7bb-4163-8d79-c714d9cb40fd" />


| Feature set | Test AUC |
|---|---:|
| Grade only | 0.659 |
| Grade + term | 0.676 |
| Grade + term + income + DTI + loan size | 0.689 |
| All origination-time features | 0.698 |

Fields known only after the outcome (`total_payment`, `last_payment_date`, `next_payment_date`, `last_credit_pull_date`) are excluded to avoid leakage. The split is a stratified random 70/30 split, not out-of-time (see Limitations). An AUC near 0.70 supports prioritising review queues, not auto-declining.

## Recommendations (each tied to evidence)

| # | Recommendation | Evidence | KPI to track | Priority |
|---|---|---|---|---|
| 1 | Reprice or tighten 60-month loans, starting with grade A and small business | 22%-25% vs 10.7% charge-off; 35% of dollars, 56% of losses; grade A 60-month returns -5.7% (n=380) | 60-month charge-off rate; net return by term | High |
| 2 | Stop or reprice 60-month small-business loans | 39.6% charge-off, -8.9% return, -$0.78M (n=500); 36-month small business only 1.0% | Small-business net return | High |
| 3 | Cap or reprice loans above $20K | 20.0% charge-off, 5.9% return vs 8.4%-9.1% at or below $15K | Return by loan-size band | Medium |
| 4 | Review pricing in grades E and F instead of declining them | Return flat or falling beyond D (9.5%, 9.3%, 8.4%) despite 26%-32% charge-off; F+G still net positive on a cash basis | Return by grade after cost of funds | Medium |
| 5 | Use income and the baseline score to prioritise enhanced underwriting, not to auto-decline | Income gradient 17.6% to 10.8%; top 20% of scores hold 40% of charge-offs; AUC 0.70 | Precision at review capacity | Medium |
| 6 | Capture reliable origination and payment dates, and cost of funds | Dates are internally inconsistent; no cost data to turn cash return into profit | Data-quality checks passing | High |

All impacts are in-sample, cash-basis and pre-cost. Pilot before acting.

## Data and definitions

| Item | Definition |
|---|---|
| Source | `data/raw/financial_loan.csv`: 38,576 loans, 24 columns, one row per loan |
| Resolved loans | Fully Paid + Charged Off (37,478). Excludes 1,098 Current |
| Charge-off rate | Charged-off loans / resolved loans (also shown on a principal basis) |
| Net cash return | `total_payment - loan_amount`, divided by funded principal. Before funding cost, servicing and opex. Not annualised |
| DTI, interest rate | Stored as fractions (0.1329 = 13.29%) |

**Cleaning** (all 38,576 rows kept; see [`docs/data_quality_log.md`](docs/data_quality_log.md)): trimmed the leading space in `term`, standardised purpose labels, merged 3 `NONE` home-ownership rows into `OTHER`, parsed dd-mm-yyyy dates explicitly, and added resolved / charged-off flags and bands.

**Provenance:** the profile of this file (grades A-G, 36/60-month terms, the purpose list, about 38.6K loans) resembles the widely used public LendingClub sample. Confirm the original source and licence and cite it here. If it is that data, the 2021 dates were relabeled.

## Limitations

- **Lifecycle dates are unreliable.** `issue_date` has only 13 distinct day-of-month values, 40.1% of loans have a last payment *before* the issue date, and no Fully Paid loan shows more than about 11 months between issue and last payment although 78% are 36-month loans. This project therefore makes no seasonality, vintage or "growth" claims.
- **"Current" loans are all 60-month.** Excluding them overstates the 60-month charge-off rate. Reported as 22.3% (if every Current loan repays) to 25.0% (excluded).
- **No rejected applicants.** The file holds only funded loans, so nothing here measures approval decisions or selection bias.
- **Cash basis.** No cost of funds, servicing, opex, or recovery timing, so profit is overstated for every segment.
- **In-sample and descriptive.** Associations are not causal, and small cells (grade G, some purpose and state cells) are noisy. The score is validated on a random split, not out-of-time.
- **DTI is capped at 30%** and income has a $6M outlier; the analysis uses bands.

## Project structure

```
├── README.md
├── data/
│   ├── raw/financial_loan.csv                 # source file, untouched
│   └── processed/financial_loan_clean.csv     # cleaned + derived fields (all rows kept)
├── scripts/
│   ├── 01_clean_data.py       # cleaning + data-quality log
│   ├── 02_risk_analysis.py    # segment tables, baseline score, charts, metrics.json
│   ├── 03_build_dashboard.py  # formula-driven Excel dashboard
│   ├── 04_validate.py         # workbook vs independent pandas calculation
│   ├── 05_validate_sql.py     # SQL vs pandas
│   └── 06_build_docs.py       # this README and docs/ from the computed results
├── sql/loan_risk_analysis.sql
├── dashboard/Loan_Risk_Dashboard.xlsx
├── docs/                      # executive summary, requirements, methodology, data dictionary, DQ log, Power Query steps
├── outputs/                   # tables/*.csv and metrics.json
└── images/
```

**Reproduce:** `pip install -r requirements.txt`, then run `scripts/01` to `scripts/06` in order from the project root (or `bash run_all.sh`). Open the workbook in Excel and let it calculate (`Ctrl+Alt+F9`). A LibreOffice recalculation pass is shown in `run_all.sh`.

## Validation

- **Dashboard vs pandas:** 336 segment values and the 6 KPI cards were recomputed independently and matched, under the default filters *and* under a non-default selection (60 months, Debt consolidation, Verified): 0 mismatches. 848 formulas, 0 errors.
- **Reconciliation:** totals tie to the original dashboard cards ($435.8M funded, $473.1M received, 12.05% average rate, 13.33% average DTI) on the `Portfolio Recon` sheet.
- **SQL vs pandas:** grade, purpose and term-share queries match the Python tables exactly.

## Roadmap

1. Replace the unreliable dates with a real origination calendar, then add vintage curves.
2. Add cost of funds and recoveries to move from cash return to profit.
3. Out-of-time validation of the score once dates are reliable.
4. Add a fairness review of any attribute used in a decisioning version of the score.

## Author

Dike Nnaemeka Destine, Data Analyst. [GitHub](https://github.com/Destinetheanalyst) | [LinkedIn](https://www.linkedin.com/in/nnaemeka-destine-dike-9a27b531a/)
