import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { ComparisonTable } from "../components/ComparisonTable";
import { ConditionsBar } from "../components/Conditions";
import { FilterBar } from "../components/FilterBar";
import { SideBySide } from "../components/SideBySide";
import { Button, Card, EmptyState, PageTitle, Query } from "../components/ui";
import { loanConditions, useDebounced, useFilters } from "../hooks/useData";
import { useSettings, useT } from "../hooks/useSettings";
import { api } from "../services/api";
import type { CompareSort } from "../types/api";
import { price } from "../utils/format";

export default function Compare() {
  const t = useT();
  const { sim } = useSettings();
  const state = useFilters();
  const [sort, setSort] = useState<CompareSort>("price_asc");
  const [onlyFits, setOnlyFits] = useState(false);
  const [selected, setSelected] = useState<number[]>([]);
  const body = useDebounced({
    ...loanConditions(sim),
    filters: state.filters,
    monthly_budget: sim.budget,
    within_budget_only: onlyFits,
    insurance_overrides: sim.insurance,
    sort,
  });
  const query = useQuery({
    queryKey: ["compare", body],
    queryFn: ({ signal }) => api.compare(body, signal),
    placeholderData: keepPreviousData,
    enabled: !state.rangeInvalid,
  });
  const toggle = (id: number) =>
    setSelected((ids) => (ids.includes(id) ? ids.filter((x) => x !== id) : [...ids, id]));
  const budget = price(body.monthly_budget);

  return (
    <>
      <PageTitle title={t("Compara todos los autos", "Compare every vehicle")}>
        {t(
          "Todos con las mismas condiciones. Marca hasta tres para verlos lado a lado.",
          "All under the same conditions. Tick up to three to see them side by side.",
        )}
      </PageTitle>
      <ConditionsBar />
      <FilterBar state={state} />
      {selected.length > 0 && (
        <div id="side-by-side" className="scroll-mt-4">
          <SideBySide ids={selected} onRemove={toggle} />
        </div>
      )}
      <Query query={query} loading="h-96">
        {({ items, total, within_budget_count }) => (
          <Card>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3 text-sm">
              <p aria-live="polite">
                {t(
                  `${total} autos. ${within_budget_count} con letra de ${budget} o menos.`,
                  `${total} vehicles. ${within_budget_count} with a payment of ${budget} or less.`,
                )}
              </p>
              <label className="flex min-h-10 items-center gap-2 font-medium">
                <input
                  type="checkbox"
                  className="size-4 accent-primary"
                  checked={onlyFits}
                  onChange={(event) => setOnlyFits(event.target.checked)}
                />
                {t("Solo los que caben en mi presupuesto", "Only those within my budget")}
              </label>
            </div>
            {items.length ? (
              <ComparisonTable
                items={items}
                sort={sort}
                onSort={setSort}
                selected={selected}
                onToggle={toggle}
              />
            ) : (
              <EmptyState title={t("Ningún auto coincide", "No vehicle matches")}>
                {t(
                  "Sube el abono, el plazo o el presupuesto, o quita algún filtro.",
                  "Raise the down payment, term or budget, or remove a filter.",
                )}
              </EmptyState>
            )}
          </Card>
        )}
      </Query>
      {selected.length > 0 && (
        <div className="sticky bottom-4 z-20 mx-auto mt-4 flex w-fit items-center gap-4 rounded-xl border border-line bg-surface py-2 pr-2 pl-4 text-sm shadow-lg">
          {t(`${selected.length} de 3 marcados`, `${selected.length} of 3 ticked`)}
          <Button
            variant="primary"
            onClick={() => document.getElementById("side-by-side")?.scrollIntoView()}
          >
            {t("Ver lado a lado", "See side by side")}
          </Button>
        </div>
      )}
    </>
  );
}
