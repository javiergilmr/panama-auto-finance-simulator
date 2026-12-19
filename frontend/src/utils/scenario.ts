import type { Simulation } from "../hooks/useSettings";
import type { Scenario, Vehicle } from "../types/api";

/**
 * Turns a shared scenario into form values. If the vehicle left the catalog or its price changed,
 * the shared price is kept as a custom one so the recipient sees the same numbers.
 */
export function simulationFromScenario(s: Scenario, catalog: Vehicle[]): Partial<Simulation> {
  const listed = catalog.some((v) => v.vehicle_id === s.vehicle_id && v.price_usd === s.price_usd);
  const pct = Number(((s.down_payment_usd / s.price_usd) * 100).toFixed(2));
  const exact = Math.abs((s.price_usd * pct) / 100 - s.down_payment_usd) < 0.005;
  return {
    ...(listed
      ? { custom: false, vehicle_id: s.vehicle_id }
      : { custom: true, custom_price: s.price_usd, custom_type: s.vehicle_type_code ?? "suv" }),
    down_payment_mode: exact ? "percent" : "amount",
    down_payment_value: exact ? pct : s.down_payment_usd,
    annual_rate_pct: s.annual_rate_pct,
    term_months: s.term_months,
    ...(s.monthly_budget_usd === null ? {} : { budget: s.monthly_budget_usd }),
  };
}
