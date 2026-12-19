import { RotateCcw } from "lucide-react";
import { useSettings, useT } from "../hooks/useSettings";
import type { InsuranceRate } from "../types/api";
import { NumberField } from "./ui";

/** Annual premium for a vehicle type: the estimate, or the user's own quote. */
export function useInsurance() {
  const { sim, update } = useSettings();
  return {
    annual: (rate: InsuranceRate) => sim.insurance[rate.vehicle_type] ?? rate.annual_premium_usd,
    isCustom: (type: string) => type in sim.insurance,
    set: (type: string, value: number) => update({ insurance: { ...sim.insurance, [type]: value } }),
    clear: (type: string) => {
      const { [type]: _removed, ...rest } = sim.insurance;
      update({ insurance: rest });
    },
  };
}

export function InsuranceField({ rate }: { rate: InsuranceRate }) {
  const t = useT();
  const insurance = useInsurance();
  const custom = insurance.isCustom(rate.vehicle_type);
  return (
    <div>
      <NumberField
        label={t(`Prima anual, ${rate.vehicle_type_name}`, `Annual premium, ${rate.vehicle_type_name}`)}
        value={insurance.annual(rate)}
        onChange={(value) => insurance.set(rate.vehicle_type, value)}
        min={0}
        max={50_000}
        unit="$"
        hint={
          custom
            ? t("Usas tu propio valor.", "Using your own value.")
            : t("Estimado. Escribe aquí tu cotización real.", "Estimate. Enter your real quote here.")
        }
      />
      {custom && (
        <button
          type="button"
          className="mt-1 inline-flex items-center gap-1.5 py-1 text-sm font-medium text-primary-ink hover:underline"
          onClick={() => insurance.clear(rate.vehicle_type)}
        >
          <RotateCcw className="size-3.5" aria-hidden />
          {t("Volver al estimado", "Back to the estimate")}
        </button>
      )}
    </div>
  );
}
