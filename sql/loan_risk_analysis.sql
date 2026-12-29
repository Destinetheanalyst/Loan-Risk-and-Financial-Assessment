-- Loan risk analysis: portable SQL (tested on SQLite; ANSI-style, works on MySQL 8 / PostgreSQL with minor type changes).
-- Table `loans` = data/processed/financial_loan_clean.csv. Load it with your tool's CSV import
-- (MySQL: LOAD DATA LOCAL INFILE ... IGNORE 1 LINES; PostgreSQL: \copy loans FROM ... CSV HEADER; SQLite: .import --csv).
-- Basis: resolved = 'Yes' (Fully Paid + Charged Off). 'Current' loans are excluded from risk rates.
-- Net cash return = total_payment - loan_amount (before funding cost, servicing, opex).

-- name: portfolio_by_status
SELECT loan_status,
       COUNT(*)                                  AS loans,
       SUM(loan_amount)                          AS funded,
       SUM(total_payment)                        AS received,
       SUM(total_payment) - SUM(loan_amount)     AS net_cash_return
FROM loans
GROUP BY loan_status
ORDER BY loans DESC;

-- name: risk_by_grade
SELECT grade,
       COUNT(*)                                                                   AS loans,
       SUM(charged_off)                                                           AS charged_off,
       ROUND(1.0 * SUM(charged_off) / COUNT(*), 4)                                AS charge_off_rate,
       ROUND(AVG(int_rate), 4)                                                    AS avg_interest_rate,
       SUM(loan_amount)                                                           AS funded,
       SUM(total_payment)                                                         AS received,
       ROUND(1.0 * (SUM(total_payment) - SUM(loan_amount)) / SUM(loan_amount), 4) AS net_return
FROM loans
WHERE resolved = 'Yes'
GROUP BY grade
ORDER BY grade;

-- name: risk_by_term_and_grade
SELECT term, grade,
       COUNT(*)                                                                   AS loans,
       ROUND(1.0 * SUM(charged_off) / COUNT(*), 4)                                AS charge_off_rate,
       ROUND(1.0 * (SUM(total_payment) - SUM(loan_amount)) / SUM(loan_amount), 4) AS net_return
FROM loans
WHERE resolved = 'Yes'
GROUP BY term, grade
ORDER BY grade, term;

-- name: purposes_by_net_return
SELECT purpose,
       COUNT(*)                                                                   AS loans,
       ROUND(1.0 * SUM(charged_off) / COUNT(*), 4)                                AS charge_off_rate,
       SUM(total_payment) - SUM(loan_amount)                                      AS net_cash_return,
       ROUND(1.0 * (SUM(total_payment) - SUM(loan_amount)) / SUM(loan_amount), 4) AS net_return
FROM loans
WHERE resolved = 'Yes'
GROUP BY purpose
ORDER BY net_return ASC;

-- name: share_of_losses_by_term
-- Window function: each term's share of funded dollars vs share of charged-off dollars.
SELECT term,
       SUM(loan_amount)                                                              AS funded,
       ROUND(1.0 * SUM(loan_amount) / SUM(SUM(loan_amount)) OVER (), 4)              AS share_of_funded,
       SUM(CASE WHEN charged_off = 1 THEN loan_amount ELSE 0 END)                    AS charged_off_principal,
       ROUND(1.0 * SUM(CASE WHEN charged_off = 1 THEN loan_amount ELSE 0 END)
             / SUM(SUM(CASE WHEN charged_off = 1 THEN loan_amount ELSE 0 END)) OVER (), 4) AS share_of_losses
FROM loans
WHERE resolved = 'Yes'
GROUP BY term
ORDER BY term;

-- name: worst_segments
-- Grade x term x purpose cells with at least 300 resolved loans, ranked by net return (lowest first).
SELECT grade, term, purpose,
       COUNT(*)                                                                   AS loans,
       ROUND(1.0 * SUM(charged_off) / COUNT(*), 4)                                AS charge_off_rate,
       ROUND(1.0 * (SUM(total_payment) - SUM(loan_amount)) / SUM(loan_amount), 4) AS net_return,
       RANK() OVER (ORDER BY 1.0 * (SUM(total_payment) - SUM(loan_amount)) / SUM(loan_amount)) AS worst_rank
FROM loans
WHERE resolved = 'Yes'
GROUP BY grade, term, purpose
HAVING COUNT(*) >= 300
ORDER BY net_return ASC
LIMIT 10;
