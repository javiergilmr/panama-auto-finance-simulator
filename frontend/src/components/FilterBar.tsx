import { useQuery } from "@tanstack/react-query";
import { SlidersHorizontal } from "lucide-react";
import { useEffect, useId, useState } from "react";
import type { useFilters } from "../hooks/useData";
import { useT } from "../hooks/useSettings";
import { api } from "../services/api";
import type { Filters } from "../types/api";
import { moneyInput, parseNumber } from "../utils/format";
import { Button, Field, SelectField } from "./ui";

/** Text input that reports its value after a short pause. */
function TextFilter({
  label,
  value,
  onChange,
  numeric = false,
  error,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  numeric?: boolean;
  error?: string | null;
}) {
  const t = useT();
  const id = useId();
  const written = numeric && value && !Number.isNaN(Number(value)) ? moneyInput(Number(value)) : value;
  const [text, setText] = useState(written);
  const parsed = numeric ? parseNumber(text) : null;
  const next = text.trim() === "" ? "" : numeric ? (parsed === null ? null : String(parsed)) : text.trim();

  // Text that already means this value is left alone, so commas do not move while typing.
  useEffect(() => {
    setText((current) =>
      numeric && value && parseNumber(current) === Number(value) ? current : written,
    );
  }, [numeric, value, written]);
  useEffect(() => {
    if (next === null || next === value) return;
    const timer = setTimeout(() => onChange(next), 300);
    return () => clearTimeout(timer);
  });
  return (
    <Field
      label={label}
      htmlFor={id}
      error={next === null ? t("Escribe solo números.", "Enter numbers only.") : error}
    >
      <input
        id={id}
        className="control"
        inputMode={numeric ? "decimal" : undefined}
        maxLength={numeric ? 12 : 80}
        autoComplete="off"
        value={text}
        aria-invalid={next === null || !!error}
        onChange={(event) => setText(event.target.value)}
        onBlur={() => numeric && parsed !== null && setText(moneyInput(parsed))}
      />
    </Field>
  );
}

export function FilterBar({ state }: { state: ReturnType<typeof useFilters> }) {
  const t = useT();
  const { filters, setFilter, clear, active, rangeInvalid } = state;
  const { data } = useQuery({ queryKey: ["options"], queryFn: ({ signal }) => api.options(signal) });
  const list = (key: keyof Filters, label: string, values: { value: string; label: string }[]) => (
    <SelectField
      label={label}
      value={filters[key] ?? ""}
      onChange={(value) => setFilter(key, value)}
      options={[{ value: "", label: t("Cualquiera", "Any") }, ...values]}
    />
  );
  const same = (values: string[] = []) => values.map((v) => ({ value: v, label: v }));
  const types = data?.vehicle_types.map((v) => ({ value: v.code, label: v.name })) ?? [];

  return (
    <details className="mb-6 rounded-xl border border-line bg-surface" open={active > 0}>
      <summary className="px-5 py-3.5 text-sm font-semibold">
        <SlidersHorizontal className="mx-2 inline size-4" aria-hidden />
        {t("Filtros", "Filters")}
        {active > 0 && <span className="ml-1 text-primary-ink">({active})</span>}
      </summary>
      <div className="grid grid-cols-2 gap-4 border-t border-line p-5 md:grid-cols-4">
        {list("brand", t("Marca", "Brand"), same(data?.brands))}
        <TextFilter
          label={t("Modelo", "Model")}
          value={filters.model ?? ""}
          onChange={(value) => setFilter("model", value)}
        />
        {list("vehicle_type", t("Tipo", "Type"), types)}
        {list("fuel_type", t("Combustible", "Fuel"), same(data?.fuel_types))}
        {list("dealership", t("Concesionario", "Dealership"), same(data?.dealerships))}
        {list("availability", t("Disponibilidad", "Availability"), [
          { value: "immediate", label: t("Entrega inmediata", "Immediate delivery") },
          { value: "unspecified", label: t("No publicada", "Not published") },
        ])}
        <TextFilter
          label={t("Precio mínimo", "Minimum price")}
          numeric
          value={filters.min_price ?? ""}
          onChange={(value) => setFilter("min_price", value)}
        />
        <TextFilter
          label={t("Precio máximo", "Maximum price")}
          numeric
          value={filters.max_price ?? ""}
          onChange={(value) => setFilter("max_price", value)}
          error={rangeInvalid ? t("Es menor que el mínimo.", "Below the minimum.") : null}
        />
        {active > 0 && (
          <Button className="col-span-full justify-self-start" onClick={clear}>
            {t("Quitar filtros", "Clear filters")}
          </Button>
        )}
      </div>
    </details>
  );
}
