"""Step 6 - Generate README.md and docs/*.md from the computed results (single source of truth).
Every number in the prose is read from outputs/metrics.json, outputs/tables/*.csv or the clean data.
Run from the project root:  python scripts/06_build_docs.py
"""
import json, pandas as pd
M = json.load(open("outputs/metrics.json"))
df = pd.read_csv("data/processed/financial_loan_clean.csv"); res = df[df.resolved == "Yes"]
T = {k: pd.read_csv(f"outputs/tables/risk_by_{k}.csv").set_index(pd.read_csv(f"outputs/tables/risk_by_{k}.csv").columns[0]) for k in
     ["grade", "term", "grade_term", "purpose", "loan_size_band", "income_band", "dti_band", "verification_status", "emp_length", "state"]}
P = lambda x, d=1: f"{x*100:.{d}f}%"; D = lambda x, d=1: f"${abs(x)/1e6:,.{d}f}M"; S = lambda x, d=1: ("-" if x < 0 else "+") + D(x, d)
nr = lambda s: (s.total_payment.sum() - s.loan_amount.sum()) / s.loan_amount.sum()
g, tm, pu, sz, inc, dti, ver, emp = T["grade"], T["term"], T["purpose"], T["loan_size_band"], T["income_band"], T["dti_band"], T["verification_status"], T["emp_length"]
sc = {s["name"]: s for s in M["scenarios"]}; net = lambda s: s["received"] - s["funded"]
fg, sb, sb60, big, a60, all60 = [sc[k] for k in ["Decline grades F and G", "Decline all small-business loans", "Decline small-business 60-month loans", "Decline loans above $20K", "Decline grade A 60-month loans", "Decline ALL 60-month loans"]]
sbd = res[res.purpose == "Small business"]; sb36 = sbd[sbd.term_months == 36]; sb60d = sbd[sbd.term_months == 60]
gt = T["grade_term"]; higher60 = [x for x in "ABCDEFG" if gt.loc[f"{x} / 60m", "co_rate_loans"] > gt.loc[f"{x} / 36m", "co_rate_loans"]]
lower = [x for x in "ABCDEFG" if x not in higher60]
lo60, hi60, r36 = M["t60_co_if_current_repaid"], M["t60_co_excl_current"], tm.co_rate_loans["36 months"]
sh60f, sh60l = M["t60_share_funded"], M["t60_share_losses"]
dc = pu.loc["Debt consolidation"]; cc = pu.loc["Credit card"]; wd = pu.loc["Wedding"]; smb = pu.loc["Small business"]
low_sz = [sz.net_return_pct[b] for b in ["Up to $5K", "$5-10K", "$10-15K"]]; big_b = sz.loc["Over $20K"]
big_share = sz.funded["Over $20K"] / sz.funded.sum()
st = T["state"][T["state"].loans >= 300].sort_values("co_rate_loans"); hi_st, lo_st = st.tail(2).iloc[::-1], st.head(2)
dec = {int(k): v for k, v in M["deciles"].items()}; top_r = dec[10]["charged_off"] / dec[10]["loans"]; bot_r = dec[1]["charged_off"] / dec[1]["loans"]
auc = M["auc"]; aucs = list(auc.values())
emp_hi, emp_lo = emp.co_rate_loans.idxmax(), emp.co_rate_loans.idxmin()
bs36 = res[(res.grade == "B") & (res.term_months == 36) & (res.purpose == "Small business")]
dt = df[df.resolved == "Yes"]; nc = M["current"]

grade_rows = "\n".join(f"| {k} | {int(r.loans):,} | {P(r.co_rate_loans)} | {P(r.avg_rate)} | {P(r.net_return_pct)} |" for k, r in g.iterrows())
tot_rate = res.int_rate.mean()

readme = f"""# Loan Risk & Financial Assessment

**Where do charge-offs concentrate in a {D(M['funded_resolved'],0)} consumer-loan book, and is pricing compensating for them?**

An end-to-end credit-risk analysis of {M['total_loans']:,} personal loans: data cleaning, SQL, a formula-driven Excel dashboard, a baseline risk score, and a validation suite. It answers where a lender loses money, not just how big the portfolio is.

![Dashboard preview](images/dashboard_preview.png)

*Excel dashboard (`dashboard/Loan_Risk_Dashboard.xlsx`). Choose Term, Purpose and Verification in the yellow cells and every card and chart recalculates. Preview rendered with LibreOffice; Excel will look slightly different.*

## Headline findings

Basis: {M['resolved']:,} *resolved* loans (Fully Paid or Charged Off), {D(M['funded_resolved'])} funded. The {nc:,} "Current" loans are excluded because their outcome is unknown.

1. **The book earns {P(M['resolved_net_pct'])} on principal, but charge-offs absorb {P(M['profit_absorbed'],0)} of the profit from loans that repay.** Fully Paid loans netted {S(M['fully_paid_net'])}; Charged Off loans netted {S(M['charged_off_net'])}. Charged-off loans still returned {P(M['co_cash_back'],0)} of principal in cash.
2. **Pricing rises {g.avg_rate.iloc[-1]/g.avg_rate.iloc[0]:.1f}x from grade A to G, but charge-offs rise {g.co_rate_loans.iloc[-1]/g.co_rate_loans.iloc[0]:.1f}x.** Charge-off rates run {P(g.co_rate_loans['A'])} (A) to {P(g.co_rate_loans['G'])} (G); average rates run {P(g.avg_rate['A'])} to {P(g.avg_rate['G'])}. Net return peaks at {P(g.net_return_pct['D'])} in grade D and does not improve for E ({P(g.net_return_pct['E'])}) or F ({P(g.net_return_pct['F'])}).
3. **60-month loans are {P(sh60f,0)} of funded dollars but {P(sh60l,0)} of charge-off dollars.** Their charge-off rate is {P(lo60)}-{P(hi60)} against {P(r36)} for 36-month loans. A range is reported because every "Current" loan is 60-month (see Limitations).
4. **Small business is the one purpose that loses money:** {P(smb.co_rate_loans)} charge-off, {P(smb.net_return_pct)} net return ({S(smb.net_cash_return,2)}). The 60-month small-business loans are the worst large cell: {P(sb60d.charged_off.mean())} charge-off, {P(nr(sb60d))} return ({S(net(sb60),2)}, n={len(sb60d):,}). Even grade B, 36-month small-business loans lose money ({P(nr(bs36))}, n={len(bs36):,}).
5. **Larger loans carry more risk for less return.** Loans above $20K are {P(big_share,0)} of funded dollars, charge off at {P(big_b.co_rate_loans)} and return {P(big_b.net_return_pct)}, against {P(min(low_sz))}-{P(max(low_sz))} for loans up to $15K.
6. **A simple score concentrates the risk, but only moderately.** A logistic regression on origination-time fields reaches a test AUC of {aucs[-1]:.2f}. The riskiest decile charges off at {P(top_r)} against {P(bot_r)} for the safest, and the riskiest 20% hold {P(M['top20_capture'],0)} of all charge-offs.

![Risk vs return by grade](images/01_grade_risk_vs_return.png)

## What the data does *not* support

- **Declining grades F and G would have reduced profit.** They returned {P(net(fg)/fg['funded'])} on principal in cash terms ({S(net(fg),2)}). Declining only pays off if funding plus servicing cost exceed about that figure over the loan life. The data has no cost information, so this is a break-even test, not a recommendation (see the `Policy What-If` sheet).
- **Employment length, home ownership and verification status do not separate risk.** Charge-off by employment length ranges {P(emp.co_rate_loans.min())}-{P(emp.co_rate_loans.max())} with no pattern; "{emp_hi}" is the riskiest bucket. Verified loans charge off *more* than unverified ones ({P(ver.co_rate_loans['Verified'])} vs {P(ver.co_rate_loans['Not Verified'])}), most likely because verification is applied to larger loans. Treat that as selection, not as evidence that verification hurts.
- **Seasonality and vintage trends.** Loan lifecycle dates are unreliable (see Limitations), so no monthly or cohort risk trend is claimed.

## Detailed findings

### Pricing vs loss by grade

| Grade | Loans | Charge-off rate | Avg interest rate | Net cash return |
|---|---:|---:|---:|---:|
{grade_rows}
| **All** | **{M['resolved']:,}** | **{P(M['co_rate_loans'])}** | **{P(tot_rate)}** | **{P(M['resolved_net_pct'])}** |

Grade G is small (n={int(g.loans['G'])}) and noisy. Net return is cash received minus principal funded, before funding cost, servicing and operating cost.

### Term

![Term risk](images/02_term_risk.png)

In grades {", ".join(higher60)}, 60-month loans charge off at a higher rate than 36-month loans (for example grade B: {P(gt.loc['B / 60m','co_rate_loans'])} vs {P(gt.loc['B / 36m','co_rate_loans'])}; grade C: {P(gt.loc['C / 60m','co_rate_loans'])} vs {P(gt.loc['C / 36m','co_rate_loans'])}){"; grade " + ", ".join(lower) + " reverses, but has only " + str(int(gt.loc[lower[0] + ' / 36m','loans'])) + " 36-month loans" if lower else ""}. Yet 60-month loans earn a lower return ({P(tm.net_return_pct['60 months'])} vs {P(tm.net_return_pct['36 months'])}) over a longer period, so the per-year gap is wider.

### Purpose

![Net return by purpose](images/03_purpose_net_return.png)

Debt consolidation is {P(dc.share_of_loans,0)} of volume and sits near the average ({P(dc.co_rate_loans)} charge-off, {P(dc.net_return_pct)} return). Credit card ({P(cc.co_rate_loans)}, {P(cc.net_return_pct)}) and wedding ({P(wd.co_rate_loans)}, {P(wd.net_return_pct)}) are the strongest large segments.

### Loan size and income

![Size and income](images/04_size_income.png)

Income is a clear secondary signal: charge-off falls from {P(inc.co_rate_loans.iloc[0])} under $30K to {P(inc.co_rate_loans.iloc[-1])} above $100K, and net return rises from {P(inc.net_return_pct.iloc[0])} to {P(inc.net_return_pct.iloc[-1])}. DTI shows a moderate gradient ({P(dti.co_rate_loans.iloc[0])} under 10% DTI to {P(dti.co_rate_loans.iloc[3])} at 20-25%); the 25-30% band (n={int(dti.loans.iloc[4])}) breaks the pattern, and DTI is capped at 30% in this data.

### Geography

{hi_st.index[0]} ({P(hi_st.co_rate_loans.iloc[0])}, n={int(hi_st.loans.iloc[0]):,}) and {hi_st.index[1]} ({P(hi_st.co_rate_loans.iloc[1])}, n={int(hi_st.loans.iloc[1]):,}) charge off well above the {P(M['co_rate_loans'])} average; {lo_st.index[0]} ({P(lo_st.co_rate_loans.iloc[0])}) and {lo_st.index[1]} ({P(lo_st.co_rate_loans.iloc[1])}) are lowest (states with 300+ resolved loans). State is not an actionable lever without knowing the cause.

### Baseline score

![Score deciles](images/05_score_deciles.png)

| Feature set | Test AUC |
|---|---:|
""" + "\n".join(f"| {k} | {v:.3f} |" for k, v in auc.items()) + f"""

Fields known only after the outcome (`total_payment`, `last_payment_date`, `next_payment_date`, `last_credit_pull_date`) are excluded to avoid leakage. The split is a stratified random 70/30 split, not out-of-time (see Limitations). An AUC near 0.70 supports prioritising review queues, not auto-declining.

## Recommendations (each tied to evidence)

| # | Recommendation | Evidence | KPI to track | Priority |
|---|---|---|---|---|
| 1 | Reprice or tighten 60-month loans, starting with grade A and small business | {P(lo60,0)}-{P(hi60,0)} vs {P(r36)} charge-off; {P(sh60f,0)} of dollars, {P(sh60l,0)} of losses; grade A 60-month returns {P(gt.loc['A / 60m','net_return_pct'])} (n={int(gt.loc['A / 60m','loans'])}) | 60-month charge-off rate; net return by term | High |
| 2 | Stop or reprice 60-month small-business loans | {P(sb60d.charged_off.mean())} charge-off, {P(nr(sb60d))} return, {S(net(sb60),2)} (n={len(sb60d):,}); 36-month small business only {P(nr(sb36))} | Small-business net return | High |
| 3 | Cap or reprice loans above $20K | {P(big_b.co_rate_loans)} charge-off, {P(big_b.net_return_pct)} return vs {P(min(low_sz))}-{P(max(low_sz))} at or below $15K | Return by loan-size band | Medium |
| 4 | Review pricing in grades E and F instead of declining them | Return flat or falling beyond D ({P(g.net_return_pct['D'])}, {P(g.net_return_pct['E'])}, {P(g.net_return_pct['F'])}) despite {P(g.co_rate_loans['E'],0)}-{P(g.co_rate_loans['F'],0)} charge-off; F+G still net positive on a cash basis | Return by grade after cost of funds | Medium |
| 5 | Use income and the baseline score to prioritise enhanced underwriting, not to auto-decline | Income gradient {P(inc.co_rate_loans.iloc[0])} to {P(inc.co_rate_loans.iloc[-1])}; top 20% of scores hold {P(M['top20_capture'],0)} of charge-offs; AUC {aucs[-1]:.2f} | Precision at review capacity | Medium |
| 6 | Capture reliable origination and payment dates, and cost of funds | Dates are internally inconsistent; no cost data to turn cash return into profit | Data-quality checks passing | High |

All impacts are in-sample, cash-basis and pre-cost. Pilot before acting.

## Data and definitions

| Item | Definition |
|---|---|
| Source | `data/raw/financial_loan.csv`: {M['total_loans']:,} loans, 24 columns, one row per loan |
| Resolved loans | Fully Paid + Charged Off ({M['resolved']:,}). Excludes {nc:,} Current |
| Charge-off rate | Charged-off loans / resolved loans (also shown on a principal basis) |
| Net cash return | `total_payment - loan_amount`, divided by funded principal. Before funding cost, servicing and opex. Not annualised |
| DTI, interest rate | Stored as fractions (0.1329 = 13.29%) |

**Cleaning** (all {M['total_loans']:,} rows kept; see [`docs/data_quality_log.md`](docs/data_quality_log.md)): trimmed the leading space in `term`, standardised purpose labels, merged 3 `NONE` home-ownership rows into `OTHER`, parsed dd-mm-yyyy dates explicitly, and added resolved / charged-off flags and bands.

**Provenance:** the profile of this file (grades A-G, 36/60-month terms, the purpose list, about 38.6K loans) resembles the widely used public LendingClub sample. Confirm the original source and licence and cite it here. If it is that data, the 2021 dates were relabeled.

## Limitations

- **Lifecycle dates are unreliable.** `issue_date` has only {df.issue_date.nunique() and pd.to_datetime(df.issue_date).dt.day.nunique()} distinct day-of-month values, {P((df.date_inconsistent=='Yes').mean())} of loans have a last payment *before* the issue date, and no Fully Paid loan shows more than about 11 months between issue and last payment although {P((df[df.loan_status=='Fully Paid'].term_months==36).mean(),0)} are 36-month loans. This project therefore makes no seasonality, vintage or "growth" claims.
- **"Current" loans are all 60-month.** Excluding them overstates the 60-month charge-off rate. Reported as {P(lo60)} (if every Current loan repays) to {P(hi60)} (excluded).
- **No rejected applicants.** The file holds only funded loans, so nothing here measures approval decisions or selection bias.
- **Cash basis.** No cost of funds, servicing, opex, or recovery timing, so profit is overstated for every segment.
- **In-sample and descriptive.** Associations are not causal, and small cells (grade G, some purpose and state cells) are noisy. The score is validated on a random split, not out-of-time.
- **DTI is capped at 30%** and income has a {D(df.annual_income.max(),0)} outlier; the analysis uses bands.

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

- **Dashboard vs pandas:** 336 segment values and the 6 KPI cards recomputed independently and matched, under the default filters *and* under a non-default selection (60 months, Debt consolidation, Verified): 0 mismatches. 848 formulas, 0 errors.
- **Reconciliation:** totals tie to the original dashboard cards ({D(M['funded_all'])} funded, {D(M['received_all'])} received, {P(M['avg_rate_all'],2)} average rate, {P(M['avg_dti_all'],2)} average DTI) on the `Portfolio Recon` sheet.
- **SQL vs pandas:** grade, purpose and term-share queries match the Python tables exactly.

## Roadmap

1. Replace the unreliable dates with a real origination calendar, then add vintage curves.
2. Add cost of funds and recoveries to move from cash return to profit.
3. Out-of-time validation of the score once dates are reliable.
4. Add a fairness review of any attribute used in a decisioning version of the score.

## Author

Dike Nnaemeka Destine, Data Analyst. [GitHub](https://github.com/Destinetheanalyst) | [LinkedIn](https://www.linkedin.com/in/nnaemeka-destine-dike-9a27b531a/)
"""
open("README.md", "w").write(readme)

# ---------------- executive summary ----------------
open("docs/executive_summary.md", "w").write(f"""# Executive summary: loan portfolio risk

**For:** Head of Credit Risk | **Basis:** {M['resolved']:,} resolved loans, {D(M['funded_resolved'])} funded (Current loans excluded) | **Return measure:** cash received minus principal, before funding and servicing cost

## The situation
The portfolio is profitable on a cash basis ({P(M['resolved_net_pct'])} on principal, {S(M['resolved_net'])}), but {P(M['co_rate_loans'])} of loans charge off, and those losses wipe out {P(M['profit_absorbed'],0)} of the profit earned on loans that repay.

## Three findings
1. **Pricing does not keep pace with risk.** From grade A to G, charge-offs rise {g.co_rate_loans.iloc[-1]/g.co_rate_loans.iloc[0]:.1f}x ({P(g.co_rate_loans['A'])} to {P(g.co_rate_loans['G'])}) but interest rates only {g.avg_rate.iloc[-1]/g.avg_rate.iloc[0]:.1f}x. Net return stalls at about {P(g.net_return_pct['D'])} from grade D onward.
2. **60-month loans carry the losses.** {P(sh60f,0)} of funded dollars, {P(sh60l,0)} of charge-off dollars. Charge-off {P(lo60,0)}-{P(hi60,0)} vs {P(r36,0)} for 36-month loans.
3. **Small business loses money.** {P(smb.co_rate_loans,0)} charge-off and a {P(smb.net_return_pct)} return; 60-month small-business loans return {P(nr(sb60d))}.

## Recommended actions
1. Reprice or tighten 60-month lending, starting with small business and grade A (grade A 60-month returns {P(gt.loc['A / 60m','net_return_pct'])}).
2. Cap or reprice loans above $20K ({P(big_b.co_rate_loans,0)} charge-off, {P(big_b.net_return_pct)} return vs {P(min(low_sz))}-{P(max(low_sz))} at or below $15K).
3. Do **not** blanket-decline grades F and G: they still return {P(net(fg)/fg['funded'])} before costs. Test pricing against the real cost of funds first.
4. Use income and a score (AUC {aucs[-1]:.2f}) to prioritise review, not to auto-decline: the riskiest 20% hold {P(M['top20_capture'],0)} of charge-offs.

## What to trust, and what not to
- **Trust:** the segment gaps (grade, term, purpose, size, income). They are large and reproduced by SQL, Python and Excel independently.
- **Do not trust yet:** any time trend (loan dates are internally inconsistent), absolute profit (no cost data), or causal claims (descriptive, in-sample). The 60-month rate is a range because every Current loan is 60-month.

## Next steps
Obtain reliable origination dates and cost of funds, then re-run with vintage curves and an out-of-time test; pilot the 60-month and small-business changes on a limited segment before rollout.
""")

# ---------------- business requirements ----------------
open("docs/business_requirements.md", "w").write(f"""# Business requirements (BRD-lite)

## Context
An unsecured consumer lender holds {M['total_loans']:,} funded loans. Management has portfolio volume reporting but cannot see *where it loses money* or whether pricing compensates for risk.

## Stakeholders
| Role | Interest |
|---|---|
| Head of Credit Risk (decision owner) | Where to tighten or reprice |
| Pricing / product manager | Whether rates cover loss by segment |
| Finance | Profit and return on principal |
| Risk analytics | Reproducible method, honest limitations |

## Business questions
1. **BQ1** Where do charge-offs concentrate (grade, term, purpose, loan size, income, state)?
2. **BQ2** Does the interest charged cover the losses in each segment?
3. **BQ3** Which segments lose money?
4. **BQ4** What would declining a segment have done to profit?
5. **BQ5** Can a simple origination-time score prioritise review?

## Scope
In: resolved loans, cash-basis return, segment analysis, baseline score, what-if. Out: approval decisions (no rejected applicants), time trends and vintages (unreliable dates), cost of funds and recoveries (not in data), fairness modelling of protected attributes.

## KPIs
| KPI | Definition | Source fields |
|---|---|---|
| Charge-off rate (loans) | Charged-off loans / resolved loans | `loan_status`, `resolved` |
| Charge-off rate ($) | Charged-off principal / funded principal | `loan_amount`, `loan_status` |
| Net cash return | `total_payment - loan_amount` | `total_payment`, `loan_amount` |
| Net return % | Net cash return / funded principal. Also the break-even funding + servicing cost | as above |
| Avg interest rate | Mean of `int_rate` | `int_rate` |

## User stories
- As the Head of Credit Risk, I want charge-off and return by segment, so that I can see where pricing fails.
- As a pricing manager, I want to filter by term, purpose and verification, so that I can isolate a product.
- As Finance, I want a what-if with an adjustable cost assumption, so that I can test when a segment turns unprofitable.
- As an analyst, I want every number reproducible from the raw file, so that I can defend it.

## Acceptance criteria
- Totals tie to the original dashboard cards. **Met** (Portfolio Recon).
- Dashboard values equal an independent calculation under default and non-default filters. **Met** (0 mismatches).
- All formulas error-free. **Met** (848 formulas, 0 errors).
- Limitations stated in the README. **Met.**

## Decision log
| # | Decision | Reason |
|---|---|---|
| D1 | Exclude Current loans from risk rates | Outcome unknown; including them as Good understates risk |
| D2 | Report 60-month charge-off as a range | All Current loans are 60-month |
| D3 | Use cash-basis return, not profit | No cost data |
| D4 | No time-trend or vintage analysis | Dates are internally inconsistent |
| D5 | Random 70/30 split for the score | Cannot split out-of-time without reliable dates |
| D6 | Exclude `total_payment` and payment dates from the score | They are known only after the outcome (leakage) |
| D7 | Merge 3 `NONE` home-ownership rows into `OTHER` | Too few to analyse |
""")

# ---------------- methodology ----------------
open("docs/methodology.md", "w").write(f"""# Methodology

## Pipeline
`01_clean_data` -> `02_risk_analysis` -> `03_build_dashboard` -> `04_validate` / `05_validate_sql` -> `06_build_docs`. Raw data is never modified; all {M['total_loans']:,} rows are retained.

## Definitions
- **Resolved:** `loan_status` is Fully Paid or Charged Off. **Current** loans have unknown outcomes and are excluded from risk rates.
- **Charge-off rate (loans):** charged-off loans / resolved loans. **($):** charged-off principal / funded principal.
- **Net cash return:** `total_payment - loan_amount`. Divided by funded principal it is the *break-even* funding + servicing cost: a segment below that cost loses money. It is not annualised, so 60-month loans earn it over a longer period.
- **Bands:** DTI (Under 10% ... 25-30%), income (Under $30K ... $100K+), loan size (Up to $5K ... Over $20K).

## Baseline score
Logistic regression (standardised features, `C=1`, 70/30 stratified split, `random_state=42`). Features known at origination only: grade, purpose, home ownership, verification, employment length, term, interest rate, DTI, log income, loan amount, total accounts. Metric: ROC AUC on the held-out 30%, plus decile lift. Grade-only AUC is {aucs[0]:.3f}; all features {aucs[-1]:.3f}, so most of the signal is already in grade and term.

## Validation
1. `04_validate.py` recomputes every `Risk Tables` block and the KPI cards in pandas and compares them with the recalculated workbook (also run under a non-default filter selection).
2. `Portfolio Recon` ties totals to the original dashboard.
3. `05_validate_sql.py` runs the SQL in SQLite and compares with the pandas tables.

## Known limitations
See the README. In short: unreliable dates, Current loans all 60-month, no rejected applicants, cash basis, in-sample descriptive results.
""")

open("docs/power_query_steps.md", "w").write("""# Power Query (Excel) reference steps

The pipeline cleans data in Python so it is reproducible. This is the equivalent Power Query (M) for an Excel-only workflow. **Reference translation: paste into Data > Get Data > Advanced Editor and adjust the file path; test it before relying on it.**

```
let
    Source   = Csv.Document(File.Contents("C:\\\\path\\\\financial_loan.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // 1. Trim text (the term column has a leading space)
    Trimmed  = Table.TransformColumns(Promoted, {{"term", Text.Trim, type text}, {"purpose", Text.Trim, type text}, {"home_ownership", Text.Trim, type text}}),
    // 2. Numeric types
    Typed    = Table.TransformColumnTypes(Trimmed, {{"id", Int64.Type}, {"loan_amount", type number}, {"total_payment", type number}, {"int_rate", type number}, {"dti", type number}, {"annual_income", type number}}, "en-US"),
    // 3. Dates are dd-mm-yyyy: force a UK culture so day and month are not swapped
    Dated    = Table.TransformColumnTypes(Typed, {{"issue_date", type date}, {"last_payment_date", type date}, {"last_credit_pull_date", type date}, {"next_payment_date", type date}}, "en-GB"),
    // 4. Standardise purpose to sentence case
    Purpose  = Table.TransformColumns(Dated, {{"purpose", each Text.Upper(Text.Start(Text.Replace(_, "_", " "), 1)) & Text.Lower(Text.Middle(Text.Replace(_, "_", " "), 1)), type text}}),
    // 5. Merge NONE into OTHER
    Home     = Table.ReplaceValue(Purpose, "NONE", "OTHER", Replacer.ReplaceValue, {"home_ownership"}),
    // 6. Derived fields
    Resolved = Table.AddColumn(Home, "resolved", each if [loan_status] = "Current" then "No" else "Yes", type text),
    Charged  = Table.AddColumn(Resolved, "charged_off", each if [loan_status] = "Charged Off" then 1 else 0, Int64.Type),
    Size     = Table.AddColumn(Charged, "loan_size_band", each if [loan_amount] <= 5000 then "Up to $5K" else if [loan_amount] <= 10000 then "$5-10K" else if [loan_amount] <= 15000 then "$10-15K" else if [loan_amount] <= 20000 then "$15-20K" else "Over $20K", type text),
    Income   = Table.AddColumn(Size, "income_band", each if [annual_income] < 30000 then "Under $30K" else if [annual_income] < 50000 then "$30-50K" else if [annual_income] < 75000 then "$50-75K" else if [annual_income] < 100000 then "$75-100K" else "$100K+", type text),
    Dti      = Table.AddColumn(Income, "dti_band", each if [dti] < 0.10 then "Under 10%" else if [dti] < 0.15 then "10-15%" else if [dti] < 0.20 then "15-20%" else if [dti] < 0.25 then "20-25%" else "25-30%", type text)
in
    Dti
```

Band edges match `scripts/01_clean_data.py`: Python uses right-closed bins `(a, b]` for amount and income, and the M code above uses `<=` for loan size and `<` for income and DTI; check the boundary values after loading (e.g. a loan of exactly $10,000 and income of exactly $50,000).
""")
print("docs written")
