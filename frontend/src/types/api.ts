export interface Vehicle {
  vehicle_id: number;
  brand: string;
  model: string;
  version: string | null;
  vehicle_type: string | null;
  vehicle_type_name: string | null;
  source_type_label: string | null;
  price_usd: number;
  fuel_type: string | null;
  transmission: string | null;
  passengers: number | null;
  doors: number | null;
  dealership: string | null;
  image_url: string | null;
  source_url: string;
  availability: string | null;
  first_seen_at: string;
  extracted_at: string;
  last_seen_at: string;
  is_active: boolean;
}

export interface VehiclePage {
  items: Vehicle[];
  total: number;
}

export interface CatalogOptions {
  brands: string[];
  vehicle_types: { code: string; name: string; active_vehicles: number }[];
  dealerships: string[];
  fuel_types: string[];
}

export interface Filters {
  brand?: string;
  model?: string;
  vehicle_type?: string;
  dealership?: string;
  fuel_type?: string;
  min_price?: string;
  max_price?: string;
  availability?: string;
}

export interface LoanConditions {
  down_payment_mode: "percent" | "amount";
  down_payment_value: number;
  annual_rate_pct: number;
  term_months: number;
}

export interface LoanRequest extends LoanConditions {
  vehicle_id?: number;
  price_usd?: number;
}

export interface LoanSummary {
  price: number;
  down_payment: number;
  down_payment_pct: number;
  principal: number;
  annual_rate_pct: number;
  term_months: number;
  monthly_payment: number;
  biweekly_payment: number;
  total_interest: number;
  total_paid_to_bank: number;
  final_cost: number;
}

export interface ScheduleRow {
  month: number;
  payment: number;
  principal: number;
  interest: number;
  extra_payment: number;
  balance: number;
}

export interface Calculation {
  summary: LoanSummary;
  by_term: LoanSummary[];
  by_down_payment: LoanSummary[];
}

export interface Amortization {
  summary: LoanSummary;
  schedule: ScheduleRow[];
}

export interface ExtraPaymentsResult {
  baseline: LoanSummary;
  months_to_payoff: number;
  months_saved: number;
  total_interest: number;
  interest_saved: number;
  total_extra_paid: number;
  schedule: ScheduleRow[];
}

export type CompareSort =
  | "price_asc"
  | "price_desc"
  | "monthly_payment"
  | "total_interest"
  | "monthly_insurance";

export interface CompareRow {
  vehicle: Vehicle;
  loan: LoanSummary;
  monthly_insurance: number | null;
  annual_insurance: number | null;
  within_budget: boolean | null;
}

export interface Comparison {
  items: CompareRow[];
  total: number;
  within_budget_count: number | null;
}

export interface Scenario {
  scenario_id: string;
  vehicle_id: number | null;
  price_usd: number;
  down_payment_usd: number;
  annual_rate_pct: number;
  term_months: number;
  monthly_budget_usd: number | null;
  vehicle_type_code: string | null;
}

export interface InsuranceRate {
  vehicle_type: string;
  vehicle_type_name: string;
  annual_premium_usd: number;
  monthly_premium_usd: number;
}

export interface PricePoint {
  observed_at: string;
  price_usd: number;
  previous_price_usd: number | null;
  change_usd: number | null;
  change_pct: number | null;
}

export interface PriceHistory {
  vehicle: Vehicle;
  points: PricePoint[];
}

export interface PriceChange extends PricePoint {
  vehicle_id: number;
  name: string;
}

export interface Overview {
  recent_days: number;
  kpis: {
    vehicles: number;
    brands: number;
    average_price: number | null;
    median_price: number | null;
    min_price: number | null;
    max_price: number | null;
    within_budget: number;
    new_vehicles: number;
    price_changes: number;
  };
  average_price_by_brand: { brand: string; average_price: number; vehicles: number }[];
  price_distribution: { lower: number; upper: number; vehicles: number }[];
  vehicles_by_type: { vehicle_type: string | null; name: string | null; vehicles: number }[];
  monthly_payments: {
    vehicle_id: number;
    name: string;
    monthly_payment: number;
    within_budget: boolean;
  }[];
  recent_price_changes: PriceChange[];
}

export interface EtlRun {
  run_id: number;
  status: "RUNNING" | "SUCCESS" | "PARTIAL" | "FAILED";
  trigger: string;
  started_at: string;
  finished_at: string | null;
  expected_count: number | null;
  extracted_count: number;
  loaded_count: number;
  rejected_count: number;
  new_count: number;
  price_change_count: number;
  deactivated_count: number;
  request_count: number;
  message: string | null;
}

export interface EtlStatus {
  catalog_updated_at: string | null;
  refresh_state: "pending" | "ok" | "partial" | "failed" | "stale";
  failure_cause: "unreachable" | "denied" | "layout" | "other" | null;
  data_source: "bgeneral" | "synthetic" | null;
  active_vehicles: number;
  inactive_vehicles: number;
  last_run: EtlRun | null;
  recent_runs: EtlRun[];
  quality_errors: {
    source_slug: string | null;
    rule: string;
    severity: "WARNING" | "ERROR";
    field: string | null;
    raw_value: string | null;
    message: string;
  }[];
}
