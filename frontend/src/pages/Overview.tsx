import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Link } from "react-router";
import { ChartCard, Columns, Legend, RankedBars } from "../components/charts";
import { ConditionsBar } from "../components/Conditions";
import { FilterBar } from "../components/FilterBar";
import { PriceChanges } from "../components/PriceChanges";
import { Card, EmptyState, PageTitle, Query, SectionTitle, Stat } from "../components/ui";
import { loanConditions, useDebounced, useFilters } from "../hooks/useData";
import { useSettings, useT } from "../hooks/useSettings";
import { api } from "../services/api";
import { moneyShort, percent, price } from "../utils/format";

export default function Overview() {
  const t = useT();
  const { sim } = useSettings();
  const state = useFilters();
  const params = useDebounced({
    ...state.filters,
    ...loanConditions(sim),
    monthly_budget: sim.budget,
  });
  const query = useQuery({
    queryKey: ["overview", params],
    queryFn: ({ signal }) => api.overview(params, signal),
    placeholderData: keepPreviousData,
    enabled: !state.rangeInvalid,
  });
  const down =
    params.down_payment_mode === "percent"
      ? percent(params.down_payment_value)
      : price(params.down_payment_value);
  const orNone = (value: number | null) => (value === null ? "—" : price(value));

  return (
    <>
      <PageTitle title={t("Autos nuevos en Panamá", "New cars in Panama")}>
        {t(
          "Cuánto cuestan y cuáles caben en tu presupuesto. Cambia las condiciones y todo se recalcula.",
          "What they cost and which ones fit your budget. Change the conditions and everything updates.",
        )}
      </PageTitle>
      <ConditionsBar />
      <FilterBar state={state} />
      <Query query={query} loading="h-96">
        {({ kpis, recent_days, ...data }) =>
          kpis.vehicles === 0 ? (
            <EmptyState title={t("No hay autos para mostrar", "No vehicles to show")}>
              {state.active
                ? t("Prueba quitando algún filtro.", "Try removing a filter.")
                : t(
                    "El catálogo aún se está cargando por primera vez. Vuelve en unos minutos.",
                    "The catalog is loading for the first time. Come back in a few minutes.",
                  )}
            </EmptyState>
          ) : (
            <div className="grid gap-5">
              <dl className="grid grid-cols-2 gap-3 lg:grid-cols-5" data-testid="kpis">
                <Stat
                  label={t("Dentro de tu presupuesto", "Within your budget")}
                  value={kpis.within_budget}
                  note={t(
                    `de ${kpis.vehicles} autos, con ${price(sim.budget)} al mes`,
                    `of ${kpis.vehicles} vehicles, at ${price(sim.budget)} a month`,
                  )}
                />
                <Stat
                  label={t("Autos disponibles", "Available vehicles")}
                  value={kpis.vehicles}
                  note={t(`${kpis.brands} marcas`, `${kpis.brands} brands`)}
                />
                <Stat
                  label={t("Precio promedio", "Average price")}
                  value={kpis.average_price === null ? "—" : price(Math.round(kpis.average_price))}
                  note={t(`Mediana ${orNone(kpis.median_price)}`, `Median ${orNone(kpis.median_price)}`)}
                />
                <Stat
                  label={t("Precio mínimo", "Lowest price")}
                  value={orNone(kpis.min_price)}
                  note={t(`Máximo ${orNone(kpis.max_price)}`, `Highest ${orNone(kpis.max_price)}`)}
                />
                <Stat
                  label={t("Cambios de precio", "Price changes")}
                  value={kpis.price_changes}
                  note={t(
                    kpis.new_vehicles === 1
                      ? `1 auto nuevo en ${recent_days} días`
                      : `${kpis.new_vehicles} autos nuevos en ${recent_days} días`,
                    kpis.new_vehicles === 1
                      ? `1 new vehicle in ${recent_days} days`
                      : `${kpis.new_vehicles} new vehicles in ${recent_days} days`,
                  )}
                />
              </dl>

              <ChartCard
                title={t("Letra mensual de cada auto", "Monthly payment of each vehicle")}
                hint={t(
                  `De menor a mayor, con ${down} de abono, ${percent(params.annual_rate_pct)} anual y ${params.term_months} meses. No incluye seguro.`,
                  `Lowest to highest, with ${down} down, ${percent(params.annual_rate_pct)} a year and ${params.term_months} months. Insurance not included.`,
                )}
                head={[t("Auto", "Vehicle"), t("Letra mensual", "Monthly payment")]}
                rows={data.monthly_payments.map((p) => [p.name, price(p.monthly_payment)])}
              >
                <Legend
                  items={[
                    { label: t("Dentro del presupuesto", "Within budget"), color: "var(--c-success)" },
                    { label: t("Lo supera", "Over budget"), color: "var(--c-danger)" },
                  ]}
                />
                <Columns
                  data={data.monthly_payments.map((p) => ({
                    name: p.name,
                    value: p.monthly_payment,
                    color: p.within_budget ? "var(--c-success)" : "var(--c-danger)",
                  }))}
                  valueLabel={t("Letra", "Payment")}
                  format={moneyShort}
                  hideNames
                  reference={{
                    value: params.monthly_budget,
                    label: t(`Presupuesto ${price(params.monthly_budget)}`, `Budget ${price(params.monthly_budget)}`),
                  }}
                />
              </ChartCard>

              <div className="grid gap-5 lg:grid-cols-2">
                <ChartCard
                  title={t("Precio promedio por marca", "Average price by brand")}
                  head={[t("Marca", "Brand"), t("Promedio", "Average"), t("Autos", "Vehicles")]}
                  rows={data.average_price_by_brand.map((b) => [b.brand, price(b.average_price), b.vehicles])}
                >
                  <RankedBars
                    format={moneyShort}
                    data={data.average_price_by_brand.map((b) => ({
                      name: b.brand,
                      value: b.average_price,
                      detail: [[t("Autos", "Vehicles"), String(b.vehicles)]],
                    }))}
                  />
                </ChartCard>
                <div className="grid content-start gap-5">
                  <ChartCard
                    title={t("Cuántos autos hay en cada rango de precio", "Vehicles in each price range")}
                    head={[t("Rango", "Range"), t("Autos", "Vehicles")]}
                    rows={data.price_distribution.map((b) => [`${price(b.lower)} – ${price(b.upper)}`, b.vehicles])}
                  >
                    <Columns
                      data={data.price_distribution.map((b) => ({ name: moneyShort(b.lower), value: b.vehicles }))}
                      valueLabel={t("Autos", "Vehicles")}
                      format={String}
                      height={210}
                    />
                  </ChartCard>
                  <ChartCard
                    title={t("Autos por tipo", "Vehicles by type")}
                    head={[t("Tipo", "Type"), t("Autos", "Vehicles")]}
                    rows={data.vehicles_by_type.map((v) => [v.name ?? t("Sin publicar", "Not published"), v.vehicles])}
                  >
                    <RankedBars
                      format={String}
                      data={data.vehicles_by_type.map((v) => ({
                        name: v.name ?? t("Sin publicar", "Not published"),
                        value: v.vehicles,
                      }))}
                    />
                  </ChartCard>
                </div>
              </div>

              <Card>
                <SectionTitle>
                  {t(`Cambios de precio, últimos ${recent_days} días`, `Price changes, last ${recent_days} days`)}
                </SectionTitle>
                <PriceChanges changes={data.recent_price_changes} />
                <Link to="/history" className="mt-3 inline-block text-sm font-semibold text-primary-ink underline">
                  {t("Ver el historial por auto", "See history by vehicle")}
                </Link>
              </Card>
            </div>
          )
        }
      </Query>
    </>
  );
}
