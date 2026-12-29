"""Step 2 - Risk analysis: charge-off, pricing adequacy, profitability, baseline score.

Input : data/processed/financial_loan_clean.csv
Output: outputs/tables/*.csv, outputs/metrics.json, images/0*.png
Run from the project root:  python scripts/02_risk_analysis.py

Basis   : RESOLVED loans only (Fully Paid + Charged Off). 'Current' loans have unknown outcomes.
Return  : net cash return = total_payment - loan_amount (before funding cost, servicing, opex).
Leakage : total_payment, last/next payment dates and last_credit_pull_date are never model features.
"""
import json, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

df = pd.read_csv("data/processed/financial_loan_clean.csv")
res = df[df.resolved == "Yes"].copy()
res["co_funded"] = res.loan_amount * res.charged_off
res["grade_term"] = res.grade + " / " + res.term_months.astype(str) + "m"
cur = df[df.resolved == "No"]
fp, co = res[res.charged_off == 0], res[res.charged_off == 1]

def seg(col, order=None):
    g = res.groupby(col).agg(loans=("id", "size"), charged_off=("charged_off", "sum"), funded=("loan_amount", "sum"),
                             co_principal=("co_funded", "sum"), received=("total_payment", "sum"), avg_rate=("int_rate", "mean"))
    if order is not None: g = g.reindex(order)
    else: g = g.sort_values("loans", ascending=False)
    g["co_rate_loans"] = g.charged_off / g.loans; g["co_rate_dollars"] = g.co_principal / g.funded
    g["net_cash_return"] = g.received - g.funded; g["net_return_pct"] = g.net_cash_return / g.funded
    g["share_of_loans"] = g.loans / g.loans.sum()
    return g

emp_order = ["< 1 year"] + [f"{i} year" + ("s" if i > 1 else "") for i in range(1, 10)] + ["10+ years"]
T = {
 "grade": seg("grade", list("ABCDEFG")), "term": seg("term", ["36 months", "60 months"]), "grade_term": seg("grade_term", sorted(res.grade_term.unique())),
 "purpose": seg("purpose"), "dti_band": seg("dti_band", ["Under 10%", "10-15%", "15-20%", "20-25%", "25-30%"]),
 "income_band": seg("income_band", ["Under $30K", "$30-50K", "$50-75K", "$75-100K", "$100K+"]),
 "loan_size_band": seg("loan_size_band", ["Up to $5K", "$5-10K", "$10-15K", "$15-20K", "Over $20K"]),
 "verification_status": seg("verification_status"), "home_ownership": seg("home_ownership"),
 "emp_length": seg("emp_length", emp_order), "state": seg("address_state"),
}
for k, v in T.items(): v.round(6).to_csv(f"outputs/tables/risk_by_{k}.csv")

# ---- headline metrics ----
t60 = res.term_months == 60
M = dict(
    total_loans=len(df), resolved=len(res), current=len(cur), funded_all=int(df.loan_amount.sum()), received_all=int(df.total_payment.sum()),
    funded_resolved=int(res.loan_amount.sum()), co_rate_loans=res.charged_off.mean(), co_rate_dollars=res.co_funded.sum() / res.loan_amount.sum(),
    fully_paid_net=int(fp.net_cash_return.sum()), charged_off_net=int(co.net_cash_return.sum()), resolved_net=int(res.net_cash_return.sum()),
    resolved_net_pct=res.net_cash_return.sum() / res.loan_amount.sum(), profit_absorbed=-co.net_cash_return.sum() / fp.net_cash_return.sum(),
    co_cash_back=co.total_payment.sum() / co.loan_amount.sum(),
    t60_co_excl_current=co[co.term_months == 60].shape[0] / t60.sum(), t60_co_if_current_repaid=co[co.term_months == 60].shape[0] / (t60.sum() + len(cur)),
    t60_share_funded=res[t60].loan_amount.sum() / res.loan_amount.sum(), t60_share_losses=co[co.term_months == 60].loan_amount.sum() / co.loan_amount.sum(),
    avg_rate_all=df.int_rate.mean(), avg_dti_all=df.dti.mean(),
)

# ---- baseline score (origination-time features only) ----
X = pd.get_dummies(res[["grade", "purpose", "home_ownership", "verification_status", "emp_length"]], drop_first=True).astype(float)
X["term60"] = (res.term_months == 60).astype(float); X["int_rate"] = res.int_rate; X["dti"] = res.dti
X["log_inc"] = np.log(res.annual_income); X["loan_k"] = res.loan_amount / 1000; X["total_acc"] = res.total_acc
y = res.charged_off
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.3, random_state=42, stratify=y)
g = [c for c in X if c.startswith("grade_")]
sets = {"Grade only": g, "Grade + term": g + ["term60"], "Grade + term + income + DTI + loan size": g + ["term60", "dti", "log_inc", "loan_k"], "All origination-time features": list(X.columns)}
auc = {}
for k, c in sets.items():
    sc = StandardScaler().fit(Xtr[c]); m = LogisticRegression(max_iter=5000).fit(sc.transform(Xtr[c]), ytr)
    auc[k] = float(roc_auc_score(yte, m.predict_proba(sc.transform(Xte[c]))[:, 1]))
c = list(X.columns); sc = StandardScaler().fit(Xtr[c]); m = LogisticRegression(max_iter=5000).fit(sc.transform(Xtr[c]), ytr)
t = pd.DataFrame({"p": m.predict_proba(sc.transform(Xte[c]))[:, 1], "y": yte.values})
t["decile"] = pd.qcut(t.p.rank(method="first"), 10, labels=range(1, 11))
dec = t.groupby("decile", observed=True).agg(loans=("y", "size"), charged_off=("y", "sum"))
dec.to_csv("outputs/tables/model_deciles.csv")
M["auc"] = auc; M["deciles"] = {int(k): dict(loans=int(r.loans), charged_off=int(r.charged_off)) for k, r in dec.iterrows()}
top20 = t.sort_values("p", ascending=False).head(int(len(t) * .2)).y.sum() / t.y.sum()
M["top20_capture"] = float(top20)

# ---- policy what-if scenarios (segment declined) ----
def scen(name, mask):
    s = res[mask]; return dict(name=name, loans=len(s), funded=int(s.loan_amount.sum()), co_principal=int(s.co_funded.sum()), received=int(s.total_payment.sum()))
M["scenarios"] = [scen("Decline grades F and G", res.grade.isin(["F", "G"])), scen("Decline all small-business loans", res.purpose == "Small business"),
    scen("Decline small-business 60-month loans", (res.purpose == "Small business") & t60), scen("Decline loans above $20K", res.loan_amount > 20000),
    scen("Decline grade A 60-month loans", (res.grade == "A") & t60), scen("Decline ALL 60-month loans", t60)]
json.dump(M, open("outputs/metrics.json", "w"), indent=1, default=float)

# ---- charts ----
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
NAVY, RED, TEAL, GREY, ORG = "#1F3864", "#C0392B", "#16A085", "#7F8C8D", "#E67E22"
gd = T["grade"]; x = list(gd.index)
fig, ax = plt.subplots(figsize=(8.5, 4.6))
ax.bar(x, gd.co_rate_loans * 100, color=RED, alpha=.85, label="Charge-off rate")
ax.plot(x, gd.avg_rate * 100, color=GREY, marker="o", ls="--", label="Avg interest rate")
ax.plot(x, gd.net_return_pct * 100, color=TEAL, marker="o", lw=2.2, label="Net cash return on principal")
for i, v in enumerate(gd.co_rate_loans * 100): ax.text(i, v + .7, f"{v:.1f}%", ha="center", fontsize=9, color=RED)
ax.set_ylabel("%"); ax.set_xlabel("Loan grade")
ax.set_title(f"Pricing rises {gd.avg_rate.iloc[-1]/gd.avg_rate.iloc[0]:.1f}x from A to G; charge-offs rise {gd.co_rate_loans.iloc[-1]/gd.co_rate_loans.iloc[0]:.1f}x; return flattens after D", fontsize=11, loc="left")
ax.legend(frameon=False, loc="upper left"); fig.tight_layout(); fig.savefig("images/01_grade_risk_vs_return.png", dpi=170); plt.close()

tg = T["term"]; hi = M["t60_co_excl_current"] * 100; lo = M["t60_co_if_current_repaid"] * 100; r36 = tg.co_rate_loans.iloc[0] * 100
fig, axs = plt.subplots(1, 2, figsize=(9, 4.2))
axs[0].bar(["36 months", "60 months"], [r36, hi], color=[NAVY, RED]); axs[0].errorbar([1], [(lo + hi) / 2], yerr=[[(hi - lo) / 2], [(hi - lo) / 2]], color="black", capsize=6)
axs[0].text(0, r36 + .7, f"{r36:.1f}%", ha="center"); axs[0].text(1, hi + 1.2, f"{lo:.1f}-{hi:.1f}%", ha="center")
axs[0].set_title("Charge-off rate (60m range if all\nCurrent loans end up repaid)", fontsize=10, loc="left"); axs[0].set_ylabel("%"); axs[0].set_ylim(0, 31)
w = .35; sf = tg.funded / tg.funded.sum() * 100; sl = tg.co_principal / tg.co_principal.sum() * 100
axs[1].bar(np.arange(2) - w / 2, sf.values, w, color=NAVY, label="Share of funded $"); axs[1].bar(np.arange(2) + w / 2, sl.values, w, color=RED, label="Share of charged-off $")
axs[1].set_xticks(range(2)); axs[1].set_xticklabels(["36 months", "60 months"]); axs[1].set_ylim(0, 85); axs[1].legend(frameon=False, loc="upper right")
axs[1].set_title(f"60-month loans: {sf.iloc[1]:.0f}% of dollars, {sl.iloc[1]:.0f}% of losses", fontsize=10, loc="left")
for i in range(2):
    axs[1].text(i - w / 2, sf.values[i] + 1, f"{sf.values[i]:.0f}%", ha="center", fontsize=9); axs[1].text(i + w / 2, sl.values[i] + 1, f"{sl.values[i]:.0f}%", ha="center", fontsize=9)
fig.tight_layout(); fig.savefig("images/02_term_risk.png", dpi=170); plt.close()

pg = T["purpose"].sort_values("net_return_pct")
fig, ax = plt.subplots(figsize=(8.5, 5))
ax.barh(pg.index, pg.net_return_pct * 100, color=[RED if v < 0 else NAVY for v in pg.net_return_pct])
for i, (v, n) in enumerate(zip(pg.net_return_pct * 100, pg.loans)): ax.text(v + (.2 if v >= 0 else -.2), i, f"{v:.1f}%  (n={n:,})", va="center", ha="left" if v >= 0 else "right", fontsize=8.5)
ax.axvline(0, color="black", lw=.8); ax.set_xlabel("Net cash return on funded principal (%)"); ax.set_xlim(-6, 15)
ax.set_title("Small business is the only purpose that loses money", fontsize=11, loc="left"); fig.tight_layout(); fig.savefig("images/03_purpose_net_return.png", dpi=170); plt.close()

fig, axs = plt.subplots(1, 2, figsize=(9.5, 4.2), sharey=True)
for a, (lab, gg, col) in zip(axs, [("loan size", T["loan_size_band"], ORG), ("annual income", T["income_band"], TEAL)]):
    r = gg.co_rate_loans * 100; a.bar(list(gg.index), r, color=col)
    for i, v in enumerate(r): a.text(i, v + .4, f"{v:.1f}%", ha="center", fontsize=9)
    a.set_title(f"Charge-off rate by {lab}", fontsize=10, loc="left"); a.tick_params(axis="x", labelsize=8.5)
axs[0].set_ylabel("%"); fig.tight_layout(); fig.savefig("images/04_size_income.png", dpi=170); plt.close()

d = dec.copy(); d["rate"] = d.charged_off / d.loans * 100
fig, ax = plt.subplots(figsize=(8.5, 4.2))
ax.bar([str(i) for i in d.index], d.rate, color=NAVY); ax.axhline(res.charged_off.mean() * 100, color=RED, ls="--", label=f"Average {res.charged_off.mean()*100:.1f}%")
for i, v in enumerate(d.rate): ax.text(i, v + .5, f"{v:.1f}%", ha="center", fontsize=8.5)
ax.set_xlabel("Score decile (10 = riskiest)"); ax.set_ylabel("Charge-off rate %"); ax.legend(frameon=False, loc="upper left")
ax.set_title(f"Baseline score separates risk (test AUC {auc['All origination-time features']:.2f}): top decile {d.rate.iloc[-1]:.0f}% vs bottom {d.rate.iloc[0]:.1f}%", fontsize=10, loc="left")
fig.tight_layout(); fig.savefig("images/05_score_deciles.png", dpi=170); plt.close()
print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in M.items() if k not in ("deciles", "scenarios")}, indent=1))
