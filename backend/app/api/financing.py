import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException

from app.api.vehicles import Db, vehicle_or_404
from app.core.security import write_rate_limit
from app.models import FinancingScenario
from app.repositories import catalog as repo
from app.schemas.financing import (
    AmortizationResponse,
    CalculateResponse,
    CompareRequest,
    CompareResponse,
    ExtraPaymentsRequest,
    ExtraPaymentsResponse,
    LoanRequest,
    LoanSummary,
    ScenarioOut,
    ScenarioRequest,
    ScheduleRowOut,
)
from app.schemas.vehicle import VehicleFilters
from app.services.comparison import compare_vehicles, loan_for, sort_rows
from app.services.financing import (
    ALLOWED_TERMS,
    DOWN_PAYMENT_STEPS,
    ExtraPayments,
    calculate_loan,
    down_payment_from_percent,
)

router = APIRouter(prefix="/financing", tags=["financing"])


def _price(db, request: LoanRequest) -> Decimal:
    if request.vehicle_id is not None:
        vehicle = vehicle_or_404(db, request.vehicle_id)
        if request.price_usd is None:
            return vehicle.price_usd
    return request.price_usd


def _summary(*args) -> LoanSummary:
    return LoanSummary.model_validate(calculate_loan(*args))


@router.post("/calculate", summary="Loan summary plus comparisons by term and down payment")
def calculate(db: Db, body: LoanRequest) -> CalculateResponse:
    price, rate = _price(db, body), body.annual_rate_pct
    loan = loan_for(price, body)
    return CalculateResponse(
        summary=LoanSummary.model_validate(loan),
        by_term=[_summary(price, loan.down_payment, rate, term) for term in ALLOWED_TERMS],
        by_down_payment=[
            _summary(price, down_payment_from_percent(price, step), rate, body.term_months)
            for step in DOWN_PAYMENT_STEPS
        ],
    )


@router.post("/amortization")
def amortization(db: Db, body: LoanRequest) -> AmortizationResponse:
    loan = loan_for(_price(db, body), body)
    return AmortizationResponse(
        summary=LoanSummary.model_validate(loan),
        schedule=[ScheduleRowOut.model_validate(r) for r in loan.schedule],
    )


@router.post("/extra-payments", summary="Effect of paying extra principal (term reduction)")
def extra_payments(db: Db, body: ExtraPaymentsRequest) -> ExtraPaymentsResponse:
    """The real effect depends on the loan contract (penalties, how the bank applies them)."""
    price = _price(db, body)
    baseline = loan_for(price, body)
    simulated = loan_for(
        price,
        body,
        ExtraPayments(
            one_time_amount=body.one_time_amount,
            one_time_month=body.one_time_month,
            monthly_amount=body.monthly_amount,
            monthly_start_month=body.monthly_start_month,
        ),
    )
    return ExtraPaymentsResponse(
        baseline=LoanSummary.model_validate(baseline),
        months_to_payoff=len(simulated.schedule),
        months_saved=len(baseline.schedule) - len(simulated.schedule),
        total_interest=simulated.total_interest,
        interest_saved=baseline.total_interest - simulated.total_interest,
        total_extra_paid=sum((r.extra_payment for r in simulated.schedule), Decimal(0)),
        schedule=[ScheduleRowOut.model_validate(r) for r in simulated.schedule],
    )


@router.post("/compare", summary="Same loan conditions applied to every matching vehicle")
def compare(db: Db, body: CompareRequest) -> CompareResponse:
    if body.vehicle_ids:
        vehicles = repo.list_vehicles(db, VehicleFilters(status="all"), ids=body.vehicle_ids)
        if len(vehicles) != len(set(body.vehicle_ids)):
            raise HTTPException(404, "Vehicle not found.")
    else:
        vehicles = repo.list_vehicles(db, body.filters)
    rows = compare_vehicles(
        vehicles,
        body,
        repo.insurance_rates(db),
        body.monthly_budget,
        body.insurance_overrides,
    )
    within = None if body.monthly_budget is None else sum(bool(r.within_budget) for r in rows)
    if body.within_budget_only and body.monthly_budget is not None:
        rows = [r for r in rows if r.within_budget]
    return CompareResponse(
        items=sort_rows(rows, body.sort), total=len(rows), within_budget_count=within
    )


@router.post(
    "/scenarios",
    status_code=201,
    dependencies=[Depends(write_rate_limit)],
    summary="Save an anonymous simulation to share by link",
)
def save_scenario(db: Db, body: ScenarioRequest) -> ScenarioOut:
    loan = loan_for(_price(db, body), body)
    scenario = FinancingScenario(
        vehicle_id=body.vehicle_id,
        price_usd=loan.price,
        down_payment_usd=loan.down_payment,
        annual_rate_pct=body.annual_rate_pct,
        term_months=body.term_months,
        monthly_budget_usd=body.monthly_budget,
        monthly_payment_usd=loan.monthly_payment,
        total_interest_usd=loan.total_interest,
        vehicle_type_code=body.vehicle_type,
    )
    db.add(scenario)
    db.commit()
    return ScenarioOut.model_validate(scenario)


@router.get("/scenarios/{scenario_id}")
def get_scenario(db: Db, scenario_id: uuid.UUID) -> ScenarioOut:
    scenario = db.get(FinancingScenario, scenario_id)
    if scenario is None:
        raise HTTPException(404, "Scenario not found.")
    return ScenarioOut.model_validate(scenario)
