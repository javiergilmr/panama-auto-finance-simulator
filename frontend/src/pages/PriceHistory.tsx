import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router";
import { ChartCard, PriceSteps } from "../components/charts";
import { PriceChanges } from "../components/PriceChanges";
import { Card, EmptyState, PageTitle, Query, SectionTitle, SelectField, Stat } from "../components/ui";
import { pickVehicle, useCatalog } from "../hooks/useData";
import { DEFAULTS, useSettings, useT } from "../hooks/useSettings";
import { api } from "../services/api";
import { date, price, vehicleName } from "../utils/format";

function History({ id }: { id: number }) {
  const t = useT();
  const { lang } = useSettings();
  const query = useQuery({
    queryKey: ["history", id],
    queryFn: ({ signal }) => api.history(id, signal),
  });
  return (
    <Query query={query} loading="h-80">
      {({ vehicle, points }) => {
        const prices = points.map((p) => p.price_usd);
        const first = points[0];
        // The last price is known to hold until the vehicle was last seen.
        const data = [
          ...points.map((p) => ({ iso: p.observed_at, price: p.price_usd })),
          { iso: vehicle.last_seen_at, price: vehicle.price_usd },
        ].map((p) => ({ time: Date.parse(p.iso), price: p.price, label: date(p.iso, lang) }));
        return (
          <div className="grid gap-5">
            <dl className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              <Stat label={t("Precio actual", "Current price")} value={price(vehicle.price_usd)} />
              <Stat label={t("Más bajo visto", "Lowest seen")} value={price(Math.min(...prices))} />
              <Stat label={t("Más alto visto", "Highest seen")} value={price(Math.max(...prices))} />
              <Stat label={t("Cambios registrados", "Recorded changes")} value={points.length - 1} />
            </dl>
            {points.length > 1 ? (
              <ChartCard
                title={t(`Precio de ${vehicleName(vehicle)}`, `${vehicleName(vehicle)} price`)}
                head={[t("Fecha", "Date"), t("Precio", "Price")]}
                rows={points.map((p) => [date(p.observed_at, lang), price(p.price_usd)])}
              >
                <PriceSteps data={data} format={(time) => date(new Date(time).toISOString(), lang)} />
              </ChartCard>
            ) : (
              <EmptyState title={t("Aún no hay cambios de precio", "No price changes yet")}>
                {first &&
                  t(
                    `Seguimos este auto desde el ${date(first.observed_at, lang)} y su precio no ha cambiado. El gráfico aparecerá con el primer cambio.`,
                    `We have tracked this vehicle since ${date(first.observed_at, lang)} and its price has not changed. The chart will appear with the first change.`,
                  )}
              </EmptyState>
            )}
          </div>
        );
      }}
    </Query>
  );
}

export default function PriceHistory() {
  const t = useT();
  const { sim } = useSettings();
  const [params, setParams] = useSearchParams();
  const catalog = useCatalog();
  const overview = useQuery({
    queryKey: ["changes"],
    queryFn: ({ signal }) =>
      api.overview(
        {
          down_payment_mode: DEFAULTS.down_payment_mode,
          down_payment_value: DEFAULTS.down_payment_value,
          annual_rate_pct: DEFAULTS.annual_rate_pct,
          term_months: DEFAULTS.term_months,
          monthly_budget: DEFAULTS.budget,
        },
        signal,
      ),
  });
  return (
    <>
      <PageTitle title={t("Historial de precios", "Price history")}>
        {t(
          "Cada actualización del catálogo compara los precios y guarda los cambios.",
          "Every catalog refresh compares prices and records the changes.",
        )}
      </PageTitle>
      <Query query={catalog}>
        {(vehicles) => {
          const requested = Number(params.get("id")) || sim.vehicle_id;
          const selected = pickVehicle(vehicles, requested);
          if (!selected) {
            return <EmptyState title={t("El catálogo está vacío", "The catalog is empty")} />;
          }
          return (
            <div className="grid gap-5">
              <div className="max-w-sm">
                <SelectField
                  label={t("Auto", "Vehicle")}
                  value={String(selected.vehicle_id)}
                  onChange={(id) => setParams({ id }, { replace: true })}
                  options={vehicles.map((v) => ({ value: String(v.vehicle_id), label: vehicleName(v) }))}
                />
              </div>
              <History id={selected.vehicle_id} />
              <Card>
                <SectionTitle>{t("Cambios recientes en el catálogo", "Recent catalog changes")}</SectionTitle>
                <Query query={overview} loading="h-16">
                  {(data) => <PriceChanges changes={data.recent_price_changes} />}
                </Query>
              </Card>
            </div>
          );
        }}
      </Query>
    </>
  );
}
