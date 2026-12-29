# Business requirements (BRD-lite)

## Context
An unsecured consumer lender holds 38,576 funded loans. Management has portfolio volume reporting but cannot see *where it loses money* or whether pricing compensates for risk.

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
