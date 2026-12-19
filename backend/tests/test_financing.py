from decimal import Decimal as D

import pytest
from app.services.financing import (
    ALLOWED_TERMS,
    ExtraPayments,
    FinancingError,
    calculate_loan,
    down_payment_from_percent,
    monthly_insurance,
    monthly_payment,
)


@pytest.mark.parametrize(
    ("principal", "rate", "term", "expected"),
    [
        # Published textbook values for the standard annuity formula.
        ("100000", "6", 360, "599.55"),
        ("200000", "4.5", 360, "1013.37"),
        ("10000", "5", 60, "188.71"),
        ("10000", "12", 12, "888.49"),
    ],
)
def test_monthly_payment_matches_reference_values(principal, rate, term, expected):
    assert monthly_payment(D(principal), D(rate), term) == D(expected)


def test_default_scenario():
    """$17,995 with 40% down, 7.95% and 60 months."""
    loan = calculate_loan(D(17995), D("7198.00"), D("7.95"), 60)
    assert loan.principal == D("10797.00")
    # Independent check: the present value of the installments equals the principal.
    r = D("7.95") / 1200
    present_value = sum(loan.monthly_payment / (1 + r) ** k for k in range(1, 61))
    assert abs(present_value - loan.principal) < D("0.30")
    assert loan.biweekly_payment == (loan.monthly_payment / 2).quantize(D("0.01"), "ROUND_HALF_UP")
    assert loan.final_cost == loan.price + loan.total_interest


@pytest.mark.parametrize("term", ALLOWED_TERMS)
@pytest.mark.parametrize("rate", ["0", "0.01", "7.95", "24", "100"])
@pytest.mark.parametrize("price", ["3000", "17995", "18224.29", "999999.99"])
def test_schedule_invariants(price, rate, term):
    price = D(price)
    loan = calculate_loan(price, down_payment_from_percent(price, D(20)), D(rate), term)
    rows = loan.schedule
    assert len(rows) == term
    assert rows[-1].balance == 0
    assert sum(r.principal for r in rows) == loan.principal
    assert sum(r.payment for r in rows) == loan.total_paid_to_bank
    assert sum(r.interest for r in rows) == loan.total_interest
    assert all(r.payment == loan.monthly_payment for r in rows[:-1])
    balance = loan.principal
    for row in rows:
        assert row.payment == row.principal + row.interest
        assert row.balance == balance - row.principal
        balance = row.balance
    # Each month rounds twice by at most half a cent, and that error compounds until the end.
    r = D(rate) / 1200
    bound = D("0.01") * (((1 + r) ** term - 1) / r if r else term)
    assert abs(rows[-1].payment - loan.monthly_payment) <= bound


def test_zero_rate_has_no_interest():
    loan = calculate_loan(D(12000), D(0), D(0), 12)
    assert (loan.monthly_payment, loan.total_interest) == (D("1000.00"), D(0))
    assert loan.final_cost == D(12000)


def test_zero_rate_uneven_division_still_closes():
    loan = calculate_loan(D(10000), D(0), D(0), 96)
    assert loan.monthly_payment == D("104.17")
    assert loan.schedule[-1].payment == D("103.85")
    assert loan.total_interest == 0


def test_full_down_payment_means_no_loan():
    loan = calculate_loan(D(15000), D(15000), D("7.95"), 60)
    assert loan.principal == loan.monthly_payment == loan.total_interest == 0
    assert loan.schedule == []
    assert loan.down_payment_pct == 100
    assert loan.final_cost == D(15000)


@pytest.mark.parametrize(
    ("price", "down", "rate", "term"),
    [
        (10000, -1, 5, 12),
        (10000, 10001, 5, 12),
        (0, 0, 5, 12),
        (10000, 0, -1, 12),
        (10000, 0, 5, 0),
    ],
)
def test_impossible_loans_are_rejected(price, down, rate, term):
    with pytest.raises(FinancingError):
        calculate_loan(D(price), D(down), D(rate), term)


def test_longer_term_lowers_payment_and_raises_interest():
    loans = [calculate_loan(D(20000), D(4000), D("7.95"), t) for t in ALLOWED_TERMS]
    payments = [x.monthly_payment for x in loans]
    interest = [x.total_interest for x in loans]
    assert payments == sorted(payments, reverse=True)
    assert interest == sorted(interest)


class TestExtraPayments:
    base = (D(20000), D(4000), D("7.95"), 60)

    def test_no_extra_changes_nothing(self):
        assert calculate_loan(*self.base, ExtraPayments()) == calculate_loan(*self.base)

    def test_monthly_extra_shortens_the_loan(self):
        plain = calculate_loan(*self.base)
        extra = calculate_loan(*self.base, ExtraPayments(monthly_amount=D(100)))
        assert len(extra.schedule) < len(plain.schedule)
        assert extra.total_interest < plain.total_interest
        assert extra.schedule[-1].balance == 0
        paid = sum(r.principal + r.extra_payment for r in extra.schedule)
        assert paid == extra.principal

    def test_start_month_is_respected(self):
        extra = ExtraPayments(monthly_amount=D(50), monthly_start_month=10)
        rows = calculate_loan(*self.base, extra).schedule
        assert all(r.extra_payment == 0 for r in rows[:9])
        assert rows[9].extra_payment == 50

    def test_one_time_payment_never_exceeds_the_balance(self):
        extra = ExtraPayments(one_time_amount=D(999999), one_time_month=6)
        rows = calculate_loan(*self.base, extra).schedule
        assert len(rows) == 6
        assert rows[-1].balance == 0
        assert rows[-1].extra_payment < 16000


def test_monthly_insurance():
    assert monthly_insurance(D(570)) == D("47.50")
    assert monthly_insurance(D(538)) == D("44.83")
