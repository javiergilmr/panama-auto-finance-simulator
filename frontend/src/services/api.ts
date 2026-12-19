import type {
  Amortization,
  Calculation,
  CatalogOptions,
  CompareSort,
  Comparison,
  EtlStatus,
  ExtraPaymentsResult,
  Filters,
  InsuranceRate,
  LoanConditions,
  LoanRequest,
  Overview,
  PriceHistory,
  Scenario,
  VehiclePage,
} from "../types/api";

export class ApiError extends Error {
  constructor(public status: number) {
    super(`HTTP ${status}`);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api/v1${path}`, init);
  if (!response.ok) throw new ApiError(response.status);
  return response.json() as Promise<T>;
}

function get<T>(path: string, params: object = {}, signal?: AbortSignal) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") query.set(key, String(value));
  }
  return request<T>(query.size ? `${path}?${query}` : path, { signal });
}

function post<T>(path: string, body: object, signal?: AbortSignal) {
  return request<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
}

export interface CompareBody extends LoanConditions {
  filters?: Filters;
  vehicle_ids?: number[];
  monthly_budget: number;
  within_budget_only?: boolean;
  insurance_overrides: Record<string, number>;
  sort?: CompareSort;
}

export interface ExtraPaymentsBody extends LoanRequest {
  one_time_amount: number;
  one_time_month: number;
  monthly_amount: number;
  monthly_start_month: number;
}

export interface OverviewParams extends Filters, LoanConditions {
  monthly_budget: number;
}

type Signal = AbortSignal | undefined;

export const api = {
  vehicles: (params: object, s?: Signal) => get<VehiclePage>("/vehicles", params, s),
  options: (s?: Signal) => get<CatalogOptions>("/vehicles/options", {}, s),
  history: (id: number, s?: Signal) =>
    get<PriceHistory>(`/vehicles/${id}/price-history`, {}, s),
  calculate: (body: LoanRequest, s?: Signal) =>
    post<Calculation>("/financing/calculate", body, s),
  amortization: (body: LoanRequest, s?: Signal) =>
    post<Amortization>("/financing/amortization", body, s),
  extraPayments: (body: ExtraPaymentsBody, s?: Signal) =>
    post<ExtraPaymentsResult>("/financing/extra-payments", body, s),
  compare: (body: CompareBody, s?: Signal) => post<Comparison>("/financing/compare", body, s),
  saveScenario: (body: LoanRequest & { monthly_budget: number; vehicle_type?: string }) =>
    post<Scenario>("/financing/scenarios", body),
  scenario: (id: string, s?: Signal) =>
    get<Scenario>(`/financing/scenarios/${encodeURIComponent(id)}`, {}, s),
  insuranceRates: (s?: Signal) => get<InsuranceRate[]>("/insurance/rates", {}, s),
  overview: (params: OverviewParams, s?: Signal) =>
    get<Overview>("/analytics/overview", params, s),
  etlStatus: (s?: Signal) => get<EtlStatus>("/etl/status", {}, s),
};
