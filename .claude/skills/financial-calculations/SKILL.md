---
name: financial-calculations
description: Loan formula, rounding policy and invariants. Use when changing or reviewing anything that computes payments, interest, insurance or budget checks.
---

# Financial calculations

All math is in `backend/app/services/financing.py`, using `Decimal`.

- Payment = P x r(1+r)^n / ((1+r)^n - 1), with r = annual rate / 100 / 12. At 0% it is P / n.
- Each month is rounded to the cent, half up. The last payment absorbs the rounding.
- Totals are sums of the schedule, never payment x months.
- Final cost = down payment + principal + interest. Insurance is never included.
- Budget check: payment <= budget. Insurance is never included.
- The Calculator's "payment + insurance" card is informational only. The browser adds the two in whole cents (`addMoney`) and halves to the cent (`halfMoney`); it computes no loan figure.
- Extra payments keep the payment constant and shorten the term. They are capped at the balance.

Invariants (see `test_schedule_invariants`): principal parts add up to the loan, the last balance is 0, and the last payment differs from the others by no more than the compounded rounding error.

Verify new expected values with an independent method before writing them in a test.
