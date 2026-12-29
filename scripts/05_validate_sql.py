"""Step 5 - Run sql/loan_risk_analysis.sql in SQLite and check it against the pandas tables."""
import re, sqlite3, pandas as pd
df = pd.read_csv("data/processed/financial_loan_clean.csv")
con = sqlite3.connect(":memory:"); df.to_sql("loans", con, index=False)
sql = open("sql/loan_risk_analysis.sql").read()
q = {m.group(1): m.group(2) for m in re.finditer(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)", sql, re.S)}
out = {k: pd.read_sql(v.strip().rstrip(";"), con) for k, v in q.items()}
fails = 0
g = pd.read_csv("outputs/tables/risk_by_grade.csv").set_index("grade"); s = out["risk_by_grade"].set_index("grade")
for col_sql, col_pd in [("loans", "loans"), ("charged_off", "charged_off"), ("funded", "funded"), ("received", "received")]:
    if not (s[col_sql] - g[col_pd]).abs().max() < 0.01: fails += 1; print("MISMATCH grade", col_sql)
if not (s.charge_off_rate - g.co_rate_loans).abs().max() < 1e-4: fails += 1; print("MISMATCH grade charge_off_rate")
if not (s.net_return - g.net_return_pct).abs().max() < 1e-4: fails += 1; print("MISMATCH grade net_return")
p = pd.read_csv("outputs/tables/risk_by_purpose.csv").set_index("purpose"); sp = out["purposes_by_net_return"].set_index("purpose")
if not (sp.loans - p.loans).abs().max() == 0 or not (sp.net_return - p.net_return_pct).abs().max() < 1e-4: fails += 1; print("MISMATCH purpose")
t = pd.read_csv("outputs/tables/risk_by_term.csv").set_index("term"); st = out["share_of_losses_by_term"].set_index("term")
if not (st.share_of_losses - t.co_principal / t.co_principal.sum()).abs().max() < 1e-4: fails += 1; print("MISMATCH term share of losses")
print({k: len(v) for k, v in out.items()}); print(out["worst_segments"].head(3).to_string(index=False))
print("SQL validation:", "PASS" if not fails else f"FAIL ({fails})"); raise SystemExit(1 if fails else 0)
