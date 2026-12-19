import type { ReactNode } from "react";
import { DOWN_STEPS, TERMS, useSettings, useT } from "../hooks/useSettings";
import { percentOf } from "../utils/format";
import { NumberField, Segmented } from "./ui";

/** Down payment for one vehicle: always in dollars; the percentages only fill in the amount. */
export function DownPaymentAmount({ price }: { price: number }) {
  const t = useT();
  const { sim, update } = useSettings();
  const amount =
    sim.down_payment_mode === "percent"
      ? percentOf(price, sim.down_payment_value)
      : sim.down_payment_value;
  return (
    <div className="grid content-start gap-2.5">
      <NumberField
        label={t("Abono inicial", "Down payment")}
        value={amount}
        onChange={(value) => update({ down_payment_mode: "amount", down_payment_value: value })}
        min={0}
        max={price}
        unit="$"
      />
      <Segmented
        label={t("Abono rápido", "Quick down payment")}
        value={DOWN_STEPS.find((step) => percentOf(price, step) === amount) ?? null}
        // Saved as a percentage so the amount follows the price when the vehicle changes.
        onChange={(value) => update({ down_payment_mode: "percent", down_payment_value: value })}
        options={DOWN_STEPS.map((step) => ({ value: step, label: `${step}%` }))}
      />
    </div>
  );
}

/** Down payment for many vehicles: a percentage of each price or the same amount for all. */
function DownPaymentFields() {
  const t = useT();
  const { sim, update } = useSettings();
  const inPercent = sim.down_payment_mode === "percent";

  function switchMode(mode: "percent" | "amount") {
    if (mode === sim.down_payment_mode) return;
    const base = 20000; // typical price: there is no single vehicle here
    const value =
      mode === "amount"
        ? (base * sim.down_payment_value) / 100
        : Math.min(100, (sim.down_payment_value / base) * 100);
    update({ down_payment_mode: mode, down_payment_value: Number(value.toFixed(2)) });
  }

  return (
    <div className="grid content-start gap-2.5">
      <div className="grid grid-cols-[minmax(0,1fr)_6.5rem] items-start gap-2">
        <NumberField
          key={sim.down_payment_mode}
          label={t("Abono inicial", "Down payment")}
          value={sim.down_payment_value}
          onChange={(value) => update({ down_payment_value: value })}
          min={0}
          max={inPercent ? 100 : 1_000_000}
          unit={inPercent ? "%" : "$"}
        />
        <div className="mt-[1.65rem]">
          <Segmented
            label={t("Unidad del abono", "Down payment unit")}
            value={sim.down_payment_mode}
            onChange={switchMode}
            options={[
              { value: "percent", label: "%" },
              { value: "amount", label: "$" },
            ]}
          />
        </div>
      </div>
      <Segmented
        label={t("Abono rápido", "Quick down payment")}
        value={inPercent ? sim.down_payment_value : null}
        onChange={(value) => update({ down_payment_mode: "percent", down_payment_value: value })}
        options={DOWN_STEPS.map((step) => ({ value: step, label: `${step}%` }))}
      />
    </div>
  );
}

export function LabeledGroup({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="min-w-0">
      <p className="mb-1.5 text-sm font-medium">{label}</p>
      {children}
    </div>
  );
}

export function TermField() {
  const t = useT();
  const { sim, update } = useSettings();
  const label = t("Plazo en meses", "Term in months");
  return (
    <LabeledGroup label={label}>
      <Segmented
        label={label}
        columns={4}
        value={sim.term_months}
        onChange={(value) => update({ term_months: value })}
        options={TERMS.map((term) => ({ value: term, label: String(term) }))}
      />
    </LabeledGroup>
  );
}

export function RateField() {
  const t = useT();
  const { sim, update } = useSettings();
  return (
    <NumberField
      label={t("Tasa anual estimada", "Estimated annual rate")}
      value={sim.annual_rate_pct}
      onChange={(value) => update({ annual_rate_pct: value })}
      min={0}
      max={100}
      unit="%"
      hint={t("Pídele la tasa real a tu banco.", "Ask your bank for the real rate.")}
    />
  );
}

export function BudgetField() {
  const t = useT();
  const { sim, update } = useSettings();
  return (
    <NumberField
      label={t("Presupuesto mensual", "Monthly budget")}
      value={sim.budget}
      onChange={(value) => update({ budget: value })}
      min={0}
      max={100_000}
      unit="$"
      hint={t("Solo para la letra, sin seguro.", "Loan payment only, no insurance.")}
    />
  );
}

/** The four loan conditions in one row; used where many vehicles are shown at once. */
export function ConditionsBar() {
  return (
    <div className="mb-4 grid gap-5 rounded-xl border border-line bg-surface p-5 sm:grid-cols-2 xl:grid-cols-[1.6fr_1.4fr_1fr_1fr]">
      <DownPaymentFields />
      <TermField />
      <RateField />
      <BudgetField />
    </div>
  );
}
