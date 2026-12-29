# Executive summary: loan portfolio risk

**For:** Head of Credit Risk | **Basis:** 37,478 resolved loans, $416.9M funded (Current loans excluded) | **Return measure:** cash received minus principal, before funding and servicing cost

## The situation
The portfolio is profitable on a cash basis (7.7% on principal, +$32.0M), but 14.2% of loans charge off, and those losses wipe out 47% of the profit earned on loans that repay.

## Three findings
1. **Pricing does not keep pace with risk.** From grade A to G, charge-offs rise 5.8x (5.7% to 33.1%) but interest rates only 2.9x. Net return stalls at about 9.5% from grade D onward.
2. **60-month loans carry the losses.** 35% of funded dollars, 56% of charge-off dollars. Charge-off 22%-25% vs 11% for 36-month loans.
3. **Small business loses money.** 27% charge-off and a -2.8% return; 60-month small-business loans return -8.9%.

## Recommended actions
1. Reprice or tighten 60-month lending, starting with small business and grade A (grade A 60-month returns -5.7%).
2. Cap or reprice loans above $20K (20% charge-off, 5.9% return vs 8.4%-9.1% at or below $15K).
3. Do **not** blanket-decline grades F and G: they still return 9.4% before costs. Test pricing against the real cost of funds first.
4. Use income and a score (AUC 0.70) to prioritise review, not to auto-decline: the riskiest 20% hold 40% of charge-offs.

## What to trust, and what not to
- **Trust:** the segment gaps (grade, term, purpose, size, income). They are large and reproduced by SQL, Python and Excel independently.
- **Do not trust yet:** any time trend (loan dates are internally inconsistent), absolute profit (no cost data), or causal claims (descriptive, in-sample). The 60-month rate is a range because every Current loan is 60-month.

## Next steps
Obtain reliable origination dates and cost of funds, then re-run with vintage curves and an out-of-time test; pilot the 60-month and small-business changes on a limited segment before rollout.
