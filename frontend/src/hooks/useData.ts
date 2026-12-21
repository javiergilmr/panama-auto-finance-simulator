import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { api } from "../services/api";
import type { Filters, LoanConditions, LoanRequest, Vehicle } from "../types/api";
import { type Simulation, useSettings } from "./useSettings";

/** Waits for a pause in typing before asking the server. */
export function useDebounced<T>(value: T, delay = 250): T {
  const [settled, setSettled] = useState(value);
  const key = JSON.stringify(value);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(JSON.parse(key) as T), delay);
    return () => clearTimeout(timer);
  }, [key, delay]);
  return settled;
}

export const useCatalog = () =>
  useQuery({
    queryKey: ["catalog"],
    queryFn: ({ signal }) => api.vehicles({ sort: "name", limit: 500 }, signal),
    select: (page) => page.items,
  });

export const useInsuranceRates = () =>
  useQuery({ queryKey: ["insurance"], queryFn: ({ signal }) => api.insuranceRates(signal) });

/** Catalog health. Asked again by itself, so a page left open also notices a failure. */
export const useEtlStatus = () =>
  useQuery({
    queryKey: ["etl"],
    queryFn: ({ signal }) => api.etlStatus(signal),
    refetchInterval: (q) => (q.state.data?.last_run?.status === "RUNNING" ? 5_000 : 300_000),
  });

/** The chosen vehicle; Altamar Faro by default, or the cheapest one if it is no longer listed. */
export function pickVehicle(catalog: Vehicle[], id: number | null): Vehicle | undefined {
  return (
    catalog.find((v) => v.vehicle_id === id) ??
    catalog.find((v) => v.brand === "Altamar" && v.model === "Faro") ??
    [...catalog].sort((a, b) => a.price_usd - b.price_usd)[0]
  );
}

/** Vehicle, price and type being simulated, whether from the catalog or typed by the user. */
export function useSubject() {
  const { sim } = useSettings();
  const catalog = useCatalog();
  const vehicle = catalog.data ? pickVehicle(catalog.data, sim.vehicle_id) : undefined;
  return {
    catalog,
    vehicle: sim.custom ? undefined : vehicle,
    price: sim.custom ? sim.custom_price : vehicle?.price_usd,
    type: sim.custom ? sim.custom_type : (vehicle?.vehicle_type ?? null),
    /** The saved vehicle left the catalog, so another one is shown. */
    replaced:
      !sim.custom && sim.vehicle_id !== null && !!vehicle && vehicle.vehicle_id !== sim.vehicle_id,
  };
}

export const loanConditions = (sim: Simulation): LoanConditions => ({
  down_payment_mode: sim.down_payment_mode,
  down_payment_value: sim.down_payment_value,
  annual_rate_pct: sim.annual_rate_pct,
  term_months: sim.term_months,
});

/** The current loan, or `null` while it is not ready or the down payment exceeds the price. */
export function buildLoan(
  sim: Simulation,
  vehicle: Vehicle | undefined,
  price: number | undefined,
): { request: LoanRequest | null; downTooHigh: boolean } {
  if (price === undefined) return { request: null, downTooHigh: false };
  const downTooHigh = sim.down_payment_mode === "amount" && sim.down_payment_value > price;
  const subject = vehicle ? { vehicle_id: vehicle.vehicle_id } : { price_usd: price };
  return { request: downTooHigh ? null : { ...loanConditions(sim), ...subject }, downTooHigh };
}

const FILTER_KEYS = [
  "brand",
  "model",
  "vehicle_type",
  "dealership",
  "fuel_type",
  "min_price",
  "max_price",
  "availability",
] as const;

/** Filters live in the URL, so a filtered view can be bookmarked or shared. */
export function useFilters() {
  const [params, setParams] = useSearchParams();
  const filters: Filters = {};
  for (const key of FILTER_KEYS) {
    const value = params.get(key);
    if (value) filters[key] = value;
  }
  const { min_price, max_price } = filters;
  return {
    filters,
    rangeInvalid: !!min_price && !!max_price && Number(min_price) > Number(max_price),
    active: Object.keys(filters).length,
    setFilter: (key: keyof Filters, value: string) =>
      setParams(
        (previous) => {
          const next = new URLSearchParams(previous);
          if (value) next.set(key, value);
          else next.delete(key);
          return next;
        },
        { replace: true },
      ),
    clear: () => setParams({}, { replace: true }),
  };
}
