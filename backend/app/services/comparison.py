"""Applies one set of loan conditions to many vehicles."""

from decimal import Decimal

from app.models import InsuranceRate, Vehicle
from app.schemas.financing import CompareRow, Conditions, LoanSummary
from app.services.catalog import to_vehicle_out
from app.services.financing import (
    ExtraPayments,
    LoanResult,
    calculate_loan,
    down_payment_from_percent,
    monthly_insurance,
)


def resolve_down_payment(price: Decimal, conditions: Conditions) -> Decimal:
    if conditions.down_payment_mode == "percent":
        return down_payment_from_percent(price, conditions.down_payment_value)
    return conditions.down_payment_value


def loan_for(
    price: Decimal, conditions: Conditions, extra: ExtraPayments | None = None
) -> LoanResult:
    return calculate_loan(
        price,
        resolve_down_payment(price, conditions),
        conditions.annual_rate_pct,
        conditions.term_months,
        extra,
    )


def compare_vehicles(
    vehicles: list[Vehicle],
    conditions: Conditions,
    rates: list[InsuranceRate],
    monthly_budget: Decimal | None,
    overrides: dict[str, Decimal] | None = None,
) -> list[CompareRow]:
    overrides = overrides or {}
    premiums = {
        r.vehicle_type_id: overrides.get(r.vehicle_type.code, r.annual_premium_usd) for r in rates
    }
    rows = []
    for vehicle in vehicles:
        # A fixed dollar amount may exceed a cheap vehicle's price: that vehicle is paid in full.
        down = min(resolve_down_payment(vehicle.price_usd, conditions), vehicle.price_usd)
        loan = calculate_loan(
            vehicle.price_usd, down, conditions.annual_rate_pct, conditions.term_months
        )
        premium = premiums.get(vehicle.vehicle_type_id)
        rows.append(
            CompareRow(
                vehicle=to_vehicle_out(vehicle),
                loan=LoanSummary.model_validate(loan),
                annual_insurance=premium,
                monthly_insurance=None if premium is None else monthly_insurance(premium),
                within_budget=None
                if monthly_budget is None
                else loan.monthly_payment <= monthly_budget,
            )
        )
    return rows


_SORT_KEYS = {
    "price_asc": lambda r: r.loan.price,
    "price_desc": lambda r: -r.loan.price,
    "monthly_payment": lambda r: r.loan.monthly_payment,
    "total_interest": lambda r: r.loan.total_interest,
    "monthly_insurance": lambda r: (
        r.monthly_insurance is None,
        r.monthly_insurance or Decimal(0),
        r.loan.price,
    ),
}


def sort_rows(rows: list[CompareRow], sort: str) -> list[CompareRow]:
    return sorted(rows, key=_SORT_KEYS[sort])
