"""Loan mathematics (French amortization). Pure functions over ``Decimal``; no I/O.

Rounding: every monthly amount is rounded to the cent, half up, as on a real statement.
The last installment absorbs the accumulated rounding so the balance ends at exactly zero,
and totals are the sum of the rounded rows. Totals and schedule therefore always agree.
"""

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
ALLOWED_TERMS = (12, 24, 36, 48, 60, 72, 84, 96)
DOWN_PAYMENT_STEPS = tuple(Decimal(p) for p in (10, 20, 30, 40, 50, 60, 70))


class FinancingError(ValueError):
    """The requested loan makes no sense (for example, a down payment above the price)."""


@dataclass(frozen=True)
class ScheduleRow:
    month: int
    payment: Decimal
    principal: Decimal
    interest: Decimal
    extra_payment: Decimal
    balance: Decimal


@dataclass(frozen=True)
class ExtraPayments:
    one_time_amount: Decimal = ZERO
    one_time_month: int = 1
    monthly_amount: Decimal = ZERO
    monthly_start_month: int = 1


@dataclass(frozen=True)
class LoanResult:
    price: Decimal
    down_payment: Decimal
    down_payment_pct: Decimal
    principal: Decimal
    annual_rate_pct: Decimal
    term_months: int
    monthly_payment: Decimal
    biweekly_payment: Decimal
    total_interest: Decimal
    total_paid_to_bank: Decimal
    final_cost: Decimal
    schedule: list[ScheduleRow] = field(repr=False)


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def down_payment_from_percent(price: Decimal, percent: Decimal) -> Decimal:
    return money(price * percent / 100)


def monthly_payment(principal: Decimal, annual_rate_pct: Decimal, term_months: int) -> Decimal:
    if principal == 0:
        return ZERO
    rate = annual_rate_pct / 100 / 12
    if rate == 0:
        return money(principal / term_months)
    growth = (1 + rate) ** term_months
    return money(principal * rate * growth / (growth - 1))


def amortization_schedule(
    principal: Decimal,
    annual_rate_pct: Decimal,
    term_months: int,
    extra: ExtraPayments | None = None,
) -> list[ScheduleRow]:
    """Monthly schedule. Extra payments keep the installment constant and shorten the term."""
    extra = extra or ExtraPayments()
    payment = monthly_payment(principal, annual_rate_pct, term_months)
    rate = annual_rate_pct / 100 / 12
    balance = principal
    rows: list[ScheduleRow] = []

    for month in range(1, term_months + 1):
        if balance <= 0:
            break
        interest = money(balance * rate)
        principal_part = payment - interest
        if month == term_months or principal_part > balance:
            principal_part = balance
        balance -= principal_part

        wanted = extra.monthly_amount if month >= extra.monthly_start_month else ZERO
        if month == extra.one_time_month:
            wanted += extra.one_time_amount
        extra_paid = min(wanted, balance)
        balance -= extra_paid

        rows.append(
            ScheduleRow(
                month=month,
                payment=principal_part + interest,
                principal=principal_part,
                interest=interest,
                extra_payment=extra_paid,
                balance=balance,
            )
        )
    return rows


def calculate_loan(
    price: Decimal,
    down_payment: Decimal,
    annual_rate_pct: Decimal,
    term_months: int,
    extra: ExtraPayments | None = None,
) -> LoanResult:
    if price <= 0:
        raise FinancingError("The vehicle price must be greater than zero.")
    if down_payment < 0:
        raise FinancingError("The down payment cannot be negative.")
    if down_payment > price:
        raise FinancingError("The down payment cannot exceed the vehicle price.")
    if annual_rate_pct < 0:
        raise FinancingError("The interest rate cannot be negative.")
    if term_months < 1:
        raise FinancingError("The term must be at least one month.")

    price, down_payment = money(price), money(down_payment)
    principal = price - down_payment
    payment = monthly_payment(principal, annual_rate_pct, term_months)
    schedule = amortization_schedule(principal, annual_rate_pct, term_months, extra)
    interest = sum((row.interest for row in schedule), ZERO)

    return LoanResult(
        price=price,
        down_payment=down_payment,
        down_payment_pct=money(down_payment / price * 100),
        principal=principal,
        annual_rate_pct=annual_rate_pct,
        term_months=term_months,
        monthly_payment=payment,
        biweekly_payment=money(payment / 2),
        total_interest=interest,
        total_paid_to_bank=principal + interest,
        final_cost=down_payment + principal + interest,
        schedule=schedule,
    )


def monthly_insurance(annual_premium: Decimal) -> Decimal:
    return money(annual_premium / 12)
