"""Step 3 - Build the Excel dashboard (formula-driven, no macros).

Input : data/processed/financial_loan_clean.csv, outputs/metrics.json, docs/data_quality_log.csv
Output: dashboard/Loan_Risk_Dashboard.xlsx, docs/data_dictionary.md
Every number on the Dashboard / Risk Tables / Policy / Recon sheets is a live COUNTIFS/SUMIFS formula over the
'Data' sheet. Pick filters in the yellow cells on the Dashboard; all tables and charts recalculate.
Run from the project root:  python scripts/03_build_dashboard.py
"""
import json
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

df = pd.read_csv("data/processed/financial_loan_clean.csv")
M = json.load(open("outputs/metrics.json"))
DQ = pd.read_csv("docs/data_quality_log.csv")
N = len(df); LAST = N + 1

# ---------- styles ----------
FN = "Arial"
f_n = Font(name=FN, size=10); f_b = Font(name=FN, size=10, bold=True); f_in = Font(name=FN, size=10, color="0000FF")
f_h = Font(name=FN, size=10, bold=True, color="FFFFFF"); f_t = Font(name=FN, size=14, bold=True); f_note = Font(name=FN, size=9, italic=True, color="595959")
NAVY, YEL, LBL, CARD = "1F3864", "FFFF00", "D9E1F2", "EAF0FA"
fill = lambda c: PatternFill("solid", fgColor=c)
CNT, USD, PCT, PCT2 = "#,##0", "$#,##0;($#,##0);-", "0.0%;(0.0%);-", "0.00%"
def put(ws, r, c, v, fmt=None, font=f_n, fl=None, al=None):
    x = ws.cell(r, c, v); x.font = font
    if fmt: x.number_format = fmt
    if fl: x.fill = fill(fl)
    if al: x.alignment = al
    return x
def hdr(ws, r, labels, c0=1):
    for i, l in enumerate(labels):
        x = ws.cell(r, c0 + i, l); x.font = f_h; x.fill = fill(NAVY); x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[r].height = 40
def widths(ws, w):
    for i, v in enumerate(w, 1): ws.column_dimensions[L(i)].width = v

wb = Workbook()
dash = wb.active; dash.title = "Dashboard"
rt = wb.create_sheet("Risk Tables"); pol = wb.create_sheet("Policy What-If"); rec = wb.create_sheet("Portfolio Recon")
mod = wb.create_sheet("Baseline Model"); dqs = wb.create_sheet("Data Quality"); dd = wb.create_sheet("Data Dictionary")
rm = wb.create_sheet("Read Me"); data = wb.create_sheet("Data"); lists = wb.create_sheet("Lists")

# ---------- Data sheet + names ----------
cols = [("id", "d_id"), ("grade", "d_grade"), ("term", "d_term"), ("purpose", "d_purpose"), ("verification_status", "d_verif"),
        ("home_ownership", "d_home"), ("emp_length", "d_emp"), ("address_state", "d_state"), ("loan_status", "d_status"),
        ("resolved", "d_resolved"), ("loan_amount", "d_funded"), ("total_payment", "d_received"), ("int_rate", "d_rate"), ("dti", "d_dti"),
        ("annual_income", "d_income"), ("dti_band", "d_dtiband"), ("income_band", "d_incband"), ("loan_size_band", "d_sizeband"), ("date_inconsistent", "d_dateflag")]
hdr(data, 1, [c for c, _ in cols]); data.row_dimensions[1].height = 22
fmts = {"loan_amount": "#,##0", "total_payment": "#,##0.00", "int_rate": "0.00%", "dti": "0.00%", "annual_income": "#,##0"}
sub = df[[c for c, _ in cols]]
for r, row in enumerate(sub.itertuples(index=False), 2):
    for c, v in enumerate(row, 1):
        data.cell(r, c, v.item() if hasattr(v, "item") else v)
for ci, (c, nm) in enumerate(cols, 1):
    wb.defined_names[nm] = DefinedName(nm, attr_text=f"Data!${L(ci)}$2:${L(ci)}${LAST}")
    data.column_dimensions[L(ci)].width = 16
    if c in fmts:
        for r in range(2, LAST + 1): data.cell(r, ci).number_format = fmts[c]
data.freeze_panes = "B2"; data.auto_filter.ref = f"A1:{L(len(cols))}{LAST}"

# ---------- Lists (validation) ----------
purposes = df[df.resolved == "Yes"].purpose.value_counts().index.tolist()
for i, v in enumerate(["All", "36 months", "60 months"], 1): lists.cell(i, 1, v)
for i, v in enumerate(["All"] + purposes, 1): lists.cell(i, 2, v)
for i, v in enumerate(["All", "Verified", "Source Verified", "Not Verified"], 1): lists.cell(i, 3, v)
lists.sheet_state = "hidden"

# ---------- Risk Tables ----------
put(rt, 1, 1, "Risk tables (resolved loans; respond to the Dashboard filters)", font=f_t)
put(rt, 2, 1, "Criteria helpers (do not edit): 'All' becomes the wildcard *", font=f_note)
for i, (lab, cell, nm) in enumerate([("Term", "D4", "sel_term"), ("Purpose", "G4", "sel_purpose"), ("Verification", "K4", "sel_verif")], 3):
    put(rt, i, 1, lab, font=f_b); put(rt, i, 2, f'=IF(Dashboard!${cell[0]}${cell[1:]}="All","*",Dashboard!${cell[0]}${cell[1:]})')
    wb.defined_names[nm] = DefinedName(nm, attr_text=f"'Risk Tables'!$B${i}")
SEL = {"term": ("d_term", "sel_term"), "purpose": ("d_purpose", "sel_purpose"), "verif": ("d_verif", "sel_verif")}
HEAD = ["Segment", "Loans", "Charged off", "Funded ($)", "Charged-off principal ($)", "Received ($)", "Avg interest rate",
        "Charge-off rate (loans)", "Charge-off rate ($)", "Net cash return ($)", "Net return %", "Share of loans"]
pos = {}
def block(r0, key, title, dim, labels, ignore=()):
    put(rt, r0, 1, title, font=f_b, fl=LBL)
    for c in range(2, 13): rt.cell(r0, c).fill = fill(LBL)
    hdr(rt, r0 + 1, HEAD)
    first = r0 + 2; last = first + len(labels) - 1; tot = last + 1
    for i, lab in enumerate(labels):
        r = first + i
        crit = 'd_resolved,"Yes"' + "".join(f",{rng},{nm}" for k, (rng, nm) in SEL.items() if k not in ignore) + f',{dim},"="&$A{r}'
        put(rt, r, 1, lab)
        put(rt, r, 2, f"=COUNTIFS({crit})", CNT); put(rt, r, 3, f'=COUNTIFS({crit},d_status,"Charged Off")', CNT)
        put(rt, r, 4, f"=SUMIFS(d_funded,{crit})", USD); put(rt, r, 5, f'=SUMIFS(d_funded,{crit},d_status,"Charged Off")', USD)
        put(rt, r, 6, f"=SUMIFS(d_received,{crit})", USD); put(rt, r, 7, f"=IFERROR(AVERAGEIFS(d_rate,{crit}),0)", "0.0%")
        put(rt, r, 8, f"=IFERROR(C{r}/B{r},0)", PCT); put(rt, r, 9, f"=IFERROR(E{r}/D{r},0)", PCT)
        put(rt, r, 10, f"=F{r}-D{r}", USD); put(rt, r, 11, f"=IFERROR(J{r}/D{r},0)", PCT); put(rt, r, 12, f"=IFERROR(B{r}/$B${tot},0)", PCT)
    put(rt, tot, 1, "Total", font=f_b)
    for c, col in enumerate("BCDEF", 2): put(rt, tot, c, f"=SUM({col}{first}:{col}{last})", CNT if col in "BC" else USD, f_b)
    put(rt, tot, 7, f"=IFERROR(SUMPRODUCT(B{first}:B{last},G{first}:G{last})/B{tot},0)", "0.0%", f_b)
    put(rt, tot, 8, f"=IFERROR(C{tot}/B{tot},0)", PCT, f_b); put(rt, tot, 9, f"=IFERROR(E{tot}/D{tot},0)", PCT, f_b)
    put(rt, tot, 10, f"=F{tot}-D{tot}", USD, f_b); put(rt, tot, 11, f"=IFERROR(J{tot}/D{tot},0)", PCT, f_b); put(rt, tot, 12, f"=IFERROR(B{tot}/$B${tot},0)", PCT, f_b)
    pos[key] = (first, last, tot)
    return tot + 3
emp = ["< 1 year"] + [f"{i} year" + ("s" if i > 1 else "") for i in range(1, 10)] + ["10+ years"]
r = 8
r = block(r, "grade", "By grade", "d_grade", list("ABCDEFG"))
r = block(r, "term", "By term (ignores the Term filter)", "d_term", ["36 months", "60 months"], ignore=("term",))
r = block(r, "purpose", "By purpose (ignores the Purpose filter)", "d_purpose", purposes, ignore=("purpose",))
r = block(r, "size", "By loan size", "d_sizeband", ["Up to $5K", "$5-10K", "$10-15K", "$15-20K", "Over $20K"])
r = block(r, "income", "By annual income", "d_incband", ["Under $30K", "$30-50K", "$50-75K", "$75-100K", "$100K+"])
r = block(r, "dti", "By debt-to-income band", "d_dtiband", ["Under 10%", "10-15%", "15-20%", "20-25%", "25-30%"])
r = block(r, "verif", "By verification status (ignores the Verification filter)", "d_verif", ["Not Verified", "Source Verified", "Verified"], ignore=("verif",))
r = block(r, "home", "By home ownership", "d_home", ["MORTGAGE", "RENT", "OWN", "OTHER"])
r = block(r, "emp", "By employment length", "d_emp", emp)
put(rt, r, 1, "Net cash return = received - funded (before funding cost, servicing, opex; not annualised). 'Current' loans excluded. Segments under ~100 loans are noisy.", font=f_note)
widths(rt, [26, 10, 12, 16, 18, 16, 12, 14, 14, 16, 12, 12]); rt.freeze_panes = "B8"

# ---------- Dashboard ----------
dash.sheet_view.showGridLines = False
widths(dash, [2] + [12.5] * 12 + [2])
for rr in (1, 2):
    for c in range(1, 15): dash.cell(rr, c).fill = fill(NAVY)
dash.merge_cells("B1:M2"); put(dash, 1, 2, "LOAN RISK & FINANCIAL ASSESSMENT  |  Where do charge-offs concentrate, and does pricing cover them?", font=Font(name=FN, size=15, bold=True, color="FFFFFF"), fl=NAVY, al=Alignment(vertical="center"))
dash.merge_cells("B3:M3"); put(dash, 3, 2, "Basis: 37,478 resolved loans (Fully Paid + Charged Off). 1,098 'Current' loans excluded (outcome unknown). Net return is cash basis, before funding and servicing cost. Change the yellow filters.", font=f_note)
for lab, c, a, b in [("Term", 2, "C4", "D4"), ("Purpose", 5, "F4", "G4"), ("Verification", 9, "J4", "K4")]:
    put(dash, 4, c, lab, font=f_b)
dash.merge_cells("C4:D4"); dash.merge_cells("F4:G4"); dash.merge_cells("J4:K4")
for cell, v in [("C4", "All"), ("F4", "All"), ("J4", "All")]:
    put(dash, 4, dash[cell].column, v, font=f_in, fl=YEL, al=Alignment(horizontal="center"))
# selector cells for names: Term=C4 merged C4:D4 (value in C4), Purpose=F4, Verification=J4
for nm_row, ref in zip((3, 4, 5), ("$C$4", "$F$4", "$J$4")):
    rt.cell(nm_row, 2).value = f'=IF(Dashboard!{ref}="All","*",Dashboard!{ref})'
for rng, lst in [("C4", "=Lists!$A$1:$A$3"), ("F4", f"=Lists!$B$1:$B${len(purposes) + 1}"), ("J4", "=Lists!$C$1:$C$4")]:
    dv = DataValidation(type="list", formula1=lst, allow_blank=False); dash.add_data_validation(dv); dv.add(rng)
g0, g1, gt = pos["grade"]
cards = [("Resolved loans", f"='Risk Tables'!B{gt}", CNT), ("Funded principal", f"='Risk Tables'!D{gt}", USD), ("Charge-off rate (loans)", f"='Risk Tables'!H{gt}", PCT),
         ("Charge-off rate ($)", f"='Risk Tables'!I{gt}", PCT), ("Net cash return %", f"='Risk Tables'!K{gt}", PCT), ("Avg interest rate", f"='Risk Tables'!G{gt}", "0.0%")]
for i, (lab, f, fmt) in enumerate(cards):
    c = 2 + i * 2
    dash.merge_cells(start_row=6, start_column=c, end_row=6, end_column=c + 1); dash.merge_cells(start_row=7, start_column=c, end_row=8, end_column=c + 1)
    put(dash, 6, c, lab, font=Font(name=FN, size=9, bold=True, color="595959"), fl=CARD, al=Alignment(horizontal="center"))
    put(dash, 7, c, f, fmt, Font(name=FN, size=20, bold=True, color=NAVY), CARD, Alignment(horizontal="center", vertical="center"))
    for rr in (6, 7, 8):
        for cc in (c, c + 1): dash.cell(rr, cc).fill = fill(CARD)

def style(ch, title, w=14.4, h=8.0, pct=True):
    ch.title = title; ch.width = w; ch.height = h
    if ch.legend is not None: ch.legend.position = "b"
    ch.x_axis.delete = False; ch.y_axis.delete = False
    if pct: ch.y_axis.number_format = "0%"
    return ch
def ref(col, a, b): return Reference(rt, min_col=col, min_row=a, max_row=b)
def cats(a, b): return Reference(rt, min_col=1, min_row=a, max_row=b)

# 1 grade combo
bar = BarChart(); bar.type = "col"; bar.add_data(ref(8, g0 - 1, g1), titles_from_data=True); bar.set_categories(cats(g0, g1))
bar.series[0].graphicalProperties.solidFill = "C0392B"
line = LineChart(); line.add_data(ref(11, g0 - 1, g1), titles_from_data=True); line.add_data(ref(7, g0 - 1, g1), titles_from_data=True)
line.series[0].graphicalProperties.line.solidFill = "16A085"; line.series[0].graphicalProperties.line.width = 28000; line.series[0].marker.symbol = "circle"
line.series[1].graphicalProperties.line.solidFill = "7F8C8D"; line.series[1].graphicalProperties.line.dashStyle = "dash"; line.series[1].marker.symbol = "circle"
line.y_axis.axId = 100; bar += line
style(bar, "Charge-off vs interest rate and net return, by grade"); dash.add_chart(bar, "B10")
# 2 term
t0, t1, tt = pos["term"]
c2 = BarChart(); c2.type = "col"; c2.add_data(ref(8, t0 - 1, t1), titles_from_data=True); c2.add_data(ref(11, t0 - 1, t1), titles_from_data=True); c2.set_categories(cats(t0, t1))
c2.series[0].graphicalProperties.solidFill = "C0392B"; c2.series[1].graphicalProperties.solidFill = "1F3864"
style(c2, "Charge-off rate and net return, by term"); dash.add_chart(c2, "H10")
# 3 purpose
p0, p1, pt = pos["purpose"]
c3 = BarChart(); c3.type = "bar"; c3.add_data(ref(11, p0 - 1, p1), titles_from_data=True); c3.set_categories(cats(p0, p1))
c3.series[0].graphicalProperties.solidFill = "1F3864"; c3.series[0].invertIfNegative = False; c3.legend = None
c3.x_axis.scaling.orientation = "maxMin"; c3.x_axis.tickLblPos = "low"; style(c3, "Net cash return % by purpose", h=10.4); c3.legend = None; dash.add_chart(c3, "B28")
# 4 loan size
s0, s1, st = pos["size"]
c4 = BarChart(); c4.type = "col"; c4.add_data(ref(8, s0 - 1, s1), titles_from_data=True); c4.add_data(ref(11, s0 - 1, s1), titles_from_data=True); c4.set_categories(cats(s0, s1))
c4.series[0].graphicalProperties.solidFill = "E67E22"; c4.series[1].graphicalProperties.solidFill = "1F3864"
style(c4, "Charge-off rate and net return, by loan size", h=10.4); dash.add_chart(c4, "H28")
# 5 income
i0, i1, it = pos["income"]
c5 = BarChart(); c5.type = "col"; c5.add_data(ref(8, i0 - 1, i1), titles_from_data=True); c5.add_data(ref(11, i0 - 1, i1), titles_from_data=True); c5.set_categories(cats(i0, i1))
c5.series[0].graphicalProperties.solidFill = "16A085"; c5.series[1].graphicalProperties.solidFill = "1F3864"
style(c5, "Charge-off rate and net return, by annual income"); dash.add_chart(c5, "B50")
# 6 deciles (static, from model sheet)
put(dash, 68, 2, "Reading the dashboard", font=f_b)
notes = ["Filters apply to every KPI card and chart. The 'Baseline score' chart is fixed: it was fitted on all resolved loans.",
         "Net return is cash received minus principal funded: not profit. Break-even funding + servicing cost = net return %.",
         "Loan dates in the source file are internally inconsistent, so this dashboard has no time-trend views (see Data Quality).",
         "Segments under about 100 loans are noisy. Associations are descriptive, not causal."]
for i, n in enumerate(notes, 69): put(dash, i, 2, n, font=f_note)

# ---------- Baseline Model ----------
put(mod, 1, 1, "Baseline score: logistic regression on origination-time features only", font=f_t)
put(mod, 2, 1, "Excluded as leakage: total_payment, last/next payment dates, last_credit_pull_date, loan_status. 70/30 stratified random split (dates unreliable, so no out-of-time split). Values below come from scripts/02_risk_analysis.py.", font=f_note)
hdr(mod, 4, ["Feature set", "Test AUC"])
for i, (k, v) in enumerate(M["auc"].items(), 5): put(mod, i, 1, k); put(mod, i, 2, v, "0.000", f_in)
hdr(mod, 11, ["Score decile (10 = riskiest)", "Loans (test set)", "Charged off", "Charge-off rate", "Lift vs average", "Cumulative share of charge-offs (riskiest first)"])
for j, dcl in enumerate(range(10, 0, -1)):
    rr = 12 + j; put(mod, rr, 1, dcl); put(mod, rr, 2, M["deciles"][str(dcl)]["loans"], CNT, f_in); put(mod, rr, 3, M["deciles"][str(dcl)]["charged_off"], CNT, f_in)
    put(mod, rr, 4, f"=C{rr}/B{rr}", PCT); put(mod, rr, 5, f"=D{rr}/$D$22", '0.00"x"'); put(mod, rr, 6, f"=SUM($C$12:C{rr})/$C$22", PCT)
put(mod, 22, 1, "Overall", font=f_b); put(mod, 22, 2, "=SUM(B12:B21)", CNT, f_b); put(mod, 22, 3, "=SUM(C12:C21)", CNT, f_b); put(mod, 22, 4, "=C22/B22", PCT, f_b)
put(mod, 24, 1, "An AUC near 0.70 is modest: good enough to prioritise review queues, not to auto-decline.", font=f_note)
widths(mod, [44, 16, 14, 16, 16, 34])
c6 = BarChart(); c6.type = "col"; c6.add_data(Reference(mod, min_col=4, min_row=11, max_row=21), titles_from_data=True); c6.set_categories(Reference(mod, min_col=1, min_row=12, max_row=21))
c6.series[0].graphicalProperties.solidFill = "1F3864"; style(c6, "Baseline score: charge-off rate by decile (10 = riskiest)"); c6.legend = None; dash.add_chart(c6, "H50")

# ---------- Policy What-If ----------
put(pol, 1, 1, "What if the lender had declined a segment? (in-sample, resolved loans, live formulas)", font=f_t)
put(pol, 3, 1, "Assumed all-in cost of funds + servicing (% of principal over the loan life)", font=f_b); put(pol, 3, 9, 0.0, "0.0%", f_in, YEL)
put(pol, 4, 1, "The data has no cost information: 0% = pure cash basis. Raise it to test sensitivity. Break-even cost = cost level at which the segment stops being profitable.", font=f_note)
hdr(pol, 6, ["Scenario (segment declined)", "Grade 1", "Grade 2 (optional)", "Purpose", "Term", "Loans above $", "Loans", "Funded ($)", "Charged-off principal ($)", "Received ($)", "Net cash return ($)", "Net after assumed cost ($)", "Profit change if declined ($)", "Break-even cost (% of principal)"])
scen = [("Decline grades F and G", "F", "G", "*", "*", 0), ("Decline all small-business loans", "*", "", "Small business", "*", 0),
        ("Decline small-business 60-month loans", "*", "", "Small business", "60 months", 0), ("Decline loans above $20K", "*", "", "*", "*", 20000),
        ("Decline grade A 60-month loans", "A", "", "*", "60 months", 0), ("Decline ALL 60-month loans", "*", "", "*", "60 months", 0)]
def agg(kind, r, g):
    c = f'd_resolved,"Yes",d_grade,{g}{r},d_purpose,$D{r},d_term,$E{r},d_funded,">"&$F{r}'
    return {"n": f"COUNTIFS({c})", "f": f"SUMIFS(d_funded,{c})", "co": f'SUMIFS(d_funded,{c},d_status,"Charged Off")', "rv": f"SUMIFS(d_received,{c})"}[kind]
for i, (nm, g1_, g2_, pu, te, mn) in enumerate(scen, 7):
    put(pol, i, 1, nm)
    for c, v in zip(range(2, 7), (g1_, g2_, pu, te, mn)): put(pol, i, c, v if v != "" else None, "#,##0" if c == 6 else None, f_in)
    for c, k in zip((7, 8, 9, 10), ("n", "f", "co", "rv")):
        put(pol, i, c, f'={agg(k, i, "$B")}+IF($C{i}="",0,{agg(k, i, "$C")})', CNT if k == "n" else USD)
    put(pol, i, 11, f"=J{i}-H{i}", USD); put(pol, i, 12, f"=K{i}-H{i}*$I$3", USD); put(pol, i, 13, f"=-L{i}", USD); put(pol, i, 14, f"=IFERROR(K{i}/H{i},0)", PCT)
put(pol, 14, 1, "Reading it: a positive 'profit change' means declining the segment would have INCREASED profit; negative means it would have destroyed profit.", font=f_note)
put(pol, 15, 1, "In-sample, no approval-decision data, no cost data, no recovery timing. Direction, not a forecast. Criteria: '*' = any.", font=f_note)
widths(pol, [40, 9, 12, 16, 12, 13, 10, 15, 18, 15, 16, 18, 18, 18]); pol.freeze_panes = "B7"

# ---------- Portfolio Recon ----------
put(rec, 1, 1, "Portfolio reconciliation (ties the Excel/Power BI dashboard cards to this file)", font=f_t)
hdr(rec, 3, ["Loan status", "Loans", "Funded ($)", "Received ($)", "Net cash return ($)", "Net return %", "Share of loans"])
for i, s in enumerate(["Fully Paid", "Charged Off", "Current"], 4):
    put(rec, i, 1, s); put(rec, i, 2, f'=COUNTIFS(d_status,A{i})', CNT); put(rec, i, 3, f'=SUMIFS(d_funded,d_status,A{i})', USD); put(rec, i, 4, f'=SUMIFS(d_received,d_status,A{i})', USD)
    put(rec, i, 5, f"=D{i}-C{i}", USD); put(rec, i, 6, f"=IFERROR(E{i}/C{i},0)", PCT); put(rec, i, 7, f"=B{i}/$B$7", PCT)
put(rec, 7, 1, "Total portfolio", font=f_b)
for c, col in enumerate("BCDE", 2): put(rec, 7, c, f"=SUM({col}4:{col}6)", CNT if col == "B" else USD, f_b)
put(rec, 7, 6, "=IFERROR(E7/C7,0)", PCT, f_b); put(rec, 7, 7, "=B7/$B$7", PCT, f_b)
put(rec, 8, 1, "Resolved (excl. Current)", font=f_b); put(rec, 8, 2, "=B4+B5", CNT, f_b); put(rec, 8, 3, "=C4+C5", USD, f_b); put(rec, 8, 4, "=D4+D5", USD, f_b); put(rec, 8, 5, "=D8-C8", USD, f_b); put(rec, 8, 6, "=IFERROR(E8/C8,0)", PCT, f_b)
put(rec, 10, 1, "Original dashboard cards vs this file", font=f_b)
hdr(rec, 11, ["Card", "This file", "Original dashboard", "Check"])
checks = [("Total loan applications", "=B7", 38576, CNT, 0), ("Total amount received ($)", "=D7", 473070933, USD, 0), ("Total amount funded ($)", "=C7", 435757075, USD, 0),
          ("Average interest rate", "=AVERAGE(d_rate)", 0.1205, PCT2, 4), ("Average DTI", "=AVERAGE(d_dti)", 0.1333, PCT2, 4)]
for i, (lab, f, orig, fmt, dp) in enumerate(checks, 12):
    put(rec, i, 1, lab); put(rec, i, 2, f, fmt); put(rec, i, 3, orig, fmt, f_in); put(rec, i, 4, f'=IF(ROUND(B{i},{dp})=C{i},"OK","CHECK")', font=f_b)
put(rec, 18, 1, "Key ratios (resolved basis)", font=f_b)
for i, (lab, f, fmt) in enumerate([("Charge-off rate (count)", "=B5/B8", PCT), ("Charge-off rate ($)", "=C5/C8", PCT), ("Cash returned on charged-off principal", "=D5/C5", PCT),
                                   ("Fully Paid net profit absorbed by charge-off losses", "=-E5/E4", PCT)], 19): put(rec, i, 1, lab); put(rec, i, 2, f, fmt)
put(rec, 24, 1, "Note: the original dashboard counts 'Current' loans as Good. They are unresolved, so risk rates use resolved loans only. Received > funded because it includes interest.", font=f_note)
widths(rec, [50, 16, 18, 18, 18, 14, 14])

# ---------- Data Quality ----------
put(dqs, 1, 1, "Data quality checks and what they mean (from scripts/01_clean_data.py)", font=f_t)
hdr(dqs, 3, ["Check", "Result", "Severity", "Action taken"])
for i, rw in enumerate(DQ.itertuples(index=False), 4):
    put(dqs, i, 1, rw.check); put(dqs, i, 2, str(rw.result), font=f_in); put(dqs, i, 3, rw.severity, font=f_b); put(dqs, i, 4, rw.action)
    for c in (1, 2, 4): dqs.cell(i, c).alignment = Alignment(wrap_text=True, vertical="top")
widths(dqs, [46, 58, 12, 70])

# ---------- Data Dictionary ----------
FIELDS = [
 ("id", "Original", "Unique loan identifier"), ("grade", "Original", "Lender-assigned risk grade, A (best) to G (worst)"), ("term", "Cleaned", "Loan term as text: '36 months' or '60 months' (source had a leading space)"),
 ("purpose", "Cleaned", "Stated loan purpose, sentence case"), ("verification_status", "Original", "Whether income was verified"), ("home_ownership", "Cleaned", "MORTGAGE / RENT / OWN / OTHER ('NONE' merged into OTHER)"),
 ("emp_length", "Original", "Employment length bucket, '< 1 year' to '10+ years'"), ("address_state", "Original", "Borrower state"), ("loan_status", "Original", "Fully Paid, Charged Off or Current"),
 ("resolved", "Derived", "Yes if Fully Paid or Charged Off; No if Current (outcome unknown)"), ("loan_amount", "Original", "Principal funded ($)"),
 ("total_payment", "Original", "Cash received to date ($). Outcome field: never use as a model input"), ("int_rate", "Original", "Interest rate as a fraction (0.1229 = 12.29%)"),
 ("dti", "Original", "Debt-to-income ratio as a fraction; capped at 30% in this data"), ("annual_income", "Original", "Self-reported annual income ($); contains a $6M outlier"),
 ("dti_band", "Derived", "DTI bucket: Under 10%, 10-15%, 15-20%, 20-25%, 25-30%"), ("income_band", "Derived", "Income bucket: Under $30K ... $100K+"),
 ("loan_size_band", "Derived", "Loan amount bucket: Up to $5K ... Over $20K"), ("date_inconsistent", "Derived", "Yes if last_payment_date is earlier than issue_date (40% of loans)"),
 ("charged_off", "Derived (CSV only)", "1 if Charged Off else 0"), ("net_cash_return", "Derived (CSV only)", "total_payment - loan_amount"), ("loan_status_group", "Derived (CSV only)", "Original dashboard grouping: Good = Fully Paid + Current, Bad = Charged Off"),
 ("term_months", "Derived (CSV only)", "36 or 60 as an integer"), ("emp_length_years", "Derived (CSV only)", "0 to 10, numeric employment length")]
put(dd, 1, 1, "Data dictionary", font=f_t); hdr(dd, 3, ["Field", "Type", "Description"])
for i, (a, b, c) in enumerate(FIELDS, 4): put(dd, i, 1, a, font=f_b); put(dd, i, 2, b); put(dd, i, 3, c)
widths(dd, [24, 20, 100])
with open("docs/data_dictionary.md", "w") as f:
    f.write("# Data dictionary\n\nFile: `data/processed/financial_loan_clean.csv` (35 columns; the 19 used by the dashboard are on its `Data` sheet). Other original columns (member_id, address, application_type, emp_title, installment, total_acc, dates, etc.) are retained unchanged.\n\n| Field | Type | Description |\n|---|---|---|\n")
    for a, b, c in FIELDS: f.write(f"| `{a}` | {b} | {c} |\n")

# ---------- Read Me ----------
put(rm, 1, 1, "How to use this workbook", font=f_t)
lines = [("Dashboard", "Pick Term, Purpose and Verification in the yellow cells. KPI cards and charts recalculate (all COUNTIFS/SUMIFS, no macros)."),
 ("Risk Tables", "The tables behind every chart: charge-off rate, net return and sample size for each segment. Same filters apply."),
 ("Policy What-If", "Change the yellow cost-of-funds cell to see which declined segments would have raised or lowered profit."),
 ("Portfolio Recon", "Proves the numbers tie to the original dashboard cards ($435.8M funded, $473.1M received, 12.05%, 13.33%)."),
 ("Baseline Model / Data Quality", "Model validation (values from Python) and the data-quality log with what each issue means."),
 ("Data", "The cleaned loan-level table (38,576 rows) that every formula reads. Do not sort or insert rows."),
 ("Basis", "Resolved loans only. 'Current' loans (all 60-month) are excluded; 60-month charge-off is therefore shown as a range in the README."),
 ("Colour code", "Blue = hardcoded input or aggregate from Python. Black = formula. Yellow = assumption/filter you can change."),
 ("Rebuild", "python scripts/01_clean_data.py; 02_risk_analysis.py; 03_build_dashboard.py (see README).")]
for i, (k, v) in enumerate(lines, 3): put(rm, i, 1, k, font=f_b); put(rm, i, 2, v).alignment = Alignment(wrap_text=True, vertical="top")
widths(rm, [30, 130])

dash.page_setup.orientation = "landscape"; dash.page_setup.fitToWidth = 1; dash.page_setup.fitToHeight = 1; dash.sheet_properties.pageSetUpPr.fitToPage = True
wb.save("dashboard/Loan_Risk_Dashboard.xlsx"); print("saved", N, "rows")
