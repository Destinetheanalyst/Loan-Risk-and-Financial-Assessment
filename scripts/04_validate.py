"""Step 4 - Validate the dashboard workbook against an independent pandas calculation.

Usage: python scripts/04_validate.py [workbook.xlsx]      (workbook must have been recalculated)
Reads the filters currently selected on the Dashboard, recomputes every Risk Tables block in pandas,
and compares. Also checks Portfolio Recon (ties to the original dashboard) and Policy What-If.
Exits non-zero if anything differs.
"""
import sys, json
import pandas as pd
from openpyxl import load_workbook

path = sys.argv[1] if len(sys.argv) > 1 else "dashboard/Loan_Risk_Dashboard.xlsx"
wb = load_workbook(path, data_only=True)
dash, rt, rec, pol = wb["Dashboard"], wb["Risk Tables"], wb["Portfolio Recon"], wb["Policy What-If"]
sel = {"term": dash["C4"].value, "purpose": dash["F4"].value, "verification_status": dash["J4"].value}
print("Filters in workbook:", sel)
df = pd.read_csv("data/processed/financial_loan_clean.csv"); res = df[df.resolved == "Yes"].copy()
res["co_p"] = res.loan_amount * res.charged_off
cols_map = {"grade": "grade", "term": "term", "purpose": "purpose", "size": "loan_size_band", "income": "income_band", "dti": "dti_band",
            "verif": "verification_status", "home": "home_ownership", "emp": "emp_length"}
ign = {"term": "term", "purpose": "purpose", "verif": "verification_status"}
fails = 0; checked = 0
# locate blocks by title rows in column A
blocks = []; r = 8
while r <= rt.max_row:
    v = rt.cell(r, 1).value
    if isinstance(v, str) and v.startswith("By "): blocks.append((r, v))
    r += 1
keys = list(cols_map)
assert len(blocks) == len(keys), (len(blocks), len(keys))
for (r0, title), key in zip(blocks, keys):
    dim = cols_map[key]; sub = res.copy()
    for f, v in sel.items():
        if v != "All" and f != ign.get(key): sub = sub[sub[f] == v]
    rr = r0 + 2
    while rt.cell(rr, 1).value != "Total":
        lab = rt.cell(rr, 1).value; s = sub[sub[dim] == lab]
        exp = [len(s), int(s.charged_off.sum()), s.loan_amount.sum(), s.co_p.sum(), s.total_payment.sum(), s.int_rate.mean() if len(s) else 0]
        got = [rt.cell(rr, c).value for c in range(2, 8)]
        for e, g_, name in zip(exp, got, ["loans", "charged_off", "funded", "co_principal", "received", "avg_rate"]):
            checked += 1
            if abs((g_ or 0) - e) > 1e-6 * max(1, abs(e)): fails += 1; print(f"MISMATCH {title} | {lab} | {name}: workbook={g_} pandas={e}")
        rr += 1
print(f"Risk Tables: {checked} values compared, {fails} mismatches")

# Dashboard cards vs pandas (filtered)
sub = res.copy()
for f, v in sel.items():
    if v != "All": sub = sub[sub[f] == v]
exp_cards = [len(sub), sub.loan_amount.sum(), sub.charged_off.mean(), sub.co_p.sum() / sub.loan_amount.sum(), (sub.total_payment.sum() - sub.loan_amount.sum()) / sub.loan_amount.sum(), sub.int_rate.mean()]
for i, e in enumerate(exp_cards):
    g_ = dash.cell(7, 2 + 2 * i).value; checked += 1
    if abs(g_ - e) > 1e-6 * max(1, abs(e)): fails += 1; print("MISMATCH card", i, g_, e)
print("Dashboard cards compared")

# Portfolio Recon
for i in range(12, 17):
    if rec.cell(i, 4).value != "OK": fails += 1; print("RECON CHECK FAILED:", rec.cell(i, 1).value, rec.cell(i, 2).value)
print("Portfolio Recon: ties to original dashboard cards =", all(rec.cell(i, 4).value == "OK" for i in range(12, 17)))

# Policy What-If vs metrics.json (independent pandas scenarios)
M = json.load(open("outputs/metrics.json"))
for i, sc in enumerate(M["scenarios"], 7):
    for c, k in zip((7, 8, 9, 10), ("loans", "funded", "co_principal", "received")):
        g_, e = pol.cell(i, c).value, sc[k]; checked += 1
        if abs(g_ - e) > 1e-6 * max(1, abs(e)): fails += 1; print("MISMATCH policy", sc["name"], k, g_, e)
print("Policy What-If compared")
print(f"TOTAL checked={checked} failures={fails}")
sys.exit(1 if fails else 0)
