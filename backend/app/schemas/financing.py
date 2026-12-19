import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from app.schemas.common import AmountIn, JsonDecimal, PriceIn, RateIn, Schema, StrictRequest, Term
from app.schemas.vehicle import VehicleFilters, VehicleOut


class Conditions(StrictRequest):
    """Loan conditions chosen by the user. Defaults are estimates, not bank offers."""

    down_payment_mode: Literal["percent", "amount"] = "percent"
    down_payment_value: AmountIn = Decimal("40")
    annual_rate_pct: RateIn = Decimal("7.95")
    term_months: Term = 60

    @model_validator(mode="after")
    def check_percent(self):
        if self.down_payment_mode == "percent" and self.down_payment_value > 100:
            raise ValueError("The down payment cannot exceed 100% of the price")
        return self


class LoanRequest(Conditions):
    vehicle_id: int | None = Field(default=None, gt=0, le=2_147_483_647)
    price_usd: PriceIn | None = Field(
        default=None, description="Custom price. Overrides the catalog price when both are sent."
    )

    @model_validator(mode="after")
    def check_subject(self):
        if self.vehicle_id is None and self.price_usd is None:
            raise ValueError("Send vehicle_id or price_usd")
        return self


class ExtraPaymentsRequest(LoanRequest):
    one_time_amount: AmountIn = Decimal(0)
    one_time_month: int = Field(default=1, ge=1, le=96)
    monthly_amount: AmountIn = Decimal(0)
    monthly_start_month: int = Field(default=1, ge=1, le=96)

    @model_validator(mode="after")
    def check_months(self):
        if self.one_time_amount and self.one_time_month > self.term_months:
            raise ValueError("one_time_month is after the end of the loan")
        if self.monthly_amount and self.monthly_start_month > self.term_months:
            raise ValueError("monthly_start_month is after the end of the loan")
        return self


class CompareRequest(Conditions):
    filters: VehicleFilters = VehicleFilters()
    vehicle_ids: list[int] | None = Field(default=None, min_length=1, max_length=3)
    monthly_budget: AmountIn | None = None
    within_budget_only: bool = False
    insurance_overrides: dict[str, AmountIn] = Field(
        default={}, max_length=20, description="Annual premium by vehicle type, e.g. a real quote"
    )
    sort: Literal[
        "price_asc", "price_desc", "monthly_payment", "total_interest", "monthly_insurance"
    ] = "price_asc"


class LoanSummary(Schema):
    price: JsonDecimal
    down_payment: JsonDecimal
    down_payment_pct: JsonDecimal
    principal: JsonDecimal
    annual_rate_pct: JsonDecimal
    term_months: int
    monthly_payment: JsonDecimal
    biweekly_payment: JsonDecimal
    total_interest: JsonDecimal
    total_paid_to_bank: JsonDecimal
    final_cost: JsonDecimal = Field(description="Down payment + principal + interest; no insurance")


class ScheduleRowOut(Schema):
    month: int
    payment: JsonDecimal
    principal: JsonDecimal
    interest: JsonDecimal
    extra_payment: JsonDecimal
    balance: JsonDecimal


class CalculateResponse(Schema):
    summary: LoanSummary
    by_term: list[LoanSummary]
    by_down_payment: list[LoanSummary]


class AmortizationResponse(Schema):
    summary: LoanSummary
    schedule: list[ScheduleRowOut]


class ExtraPaymentsResponse(Schema):
    baseline: LoanSummary
    months_to_payoff: int
    months_saved: int
    total_interest: JsonDecimal
    interest_saved: JsonDecimal
    total_extra_paid: JsonDecimal
    schedule: list[ScheduleRowOut]


class CompareRow(Schema):
    vehicle: VehicleOut
    loan: LoanSummary
    monthly_insurance: JsonDecimal | None = Field(description="Estimate. Never part of the loan")
    annual_insurance: JsonDecimal | None
    within_budget: bool | None = Field(description="Loan payment only; insurance is excluded")


class CompareResponse(Schema):
    items: list[CompareRow]
    total: int
    within_budget_count: int | None


class ScenarioRequest(LoanRequest):
    monthly_budget: AmountIn | None = None
    vehicle_type: str | None = Field(default=None, max_length=30)


class ScenarioOut(Schema):
    scenario_id: uuid.UUID
    vehicle_id: int | None
    price_usd: JsonDecimal
    down_payment_usd: JsonDecimal
    annual_rate_pct: JsonDecimal
    term_months: int
    monthly_budget_usd: JsonDecimal | None
    monthly_payment_usd: JsonDecimal
    total_interest_usd: JsonDecimal
    vehicle_type_code: str | None
    created_at: datetime


class InsuranceRateOut(Schema):
    vehicle_type: str
    vehicle_type_name: str
    annual_premium_usd: JsonDecimal
    monthly_premium_usd: JsonDecimal
    updated_at: datetime


class InsuranceRateUpdate(StrictRequest):
    annual_premium_usd: AmountIn
