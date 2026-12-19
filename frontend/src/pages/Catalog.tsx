import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Calculator, ExternalLink } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router";
import { FilterBar } from "../components/FilterBar";
import { Badge, Button, Card, EmptyState, PageTitle, Query, SelectField } from "../components/ui";
import { useDebounced, useFilters } from "../hooks/useData";
import { useSettings, useT } from "../hooks/useSettings";
import { api } from "../services/api";
import type { Vehicle } from "../types/api";
import { date, price } from "../utils/format";

function VehicleCard({ vehicle }: { vehicle: Vehicle }) {
  const t = useT();
  const navigate = useNavigate();
  const { update } = useSettings();
  const missing = t("No publicado", "Not published");
  const specs: [string, string | number | null][] = [
    [t("Combustible", "Fuel"), vehicle.fuel_type],
    [t("Transmisión", "Transmission"), vehicle.transmission],
    [t("Pasajeros", "Seats"), vehicle.passengers],
    [t("Puertas", "Doors"), vehicle.doors],
  ];
  return (
    <Card className="flex flex-col">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm text-muted">{vehicle.brand}</p>
          <h2 className="text-lg leading-snug font-bold">{vehicle.model}</h2>
        </div>
        {vehicle.vehicle_type_name && <Badge>{vehicle.vehicle_type_name}</Badge>}
      </div>
      <p className="mt-3 text-2xl font-bold tracking-tight tabular-nums">{price(vehicle.price_usd)}</p>
      <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
        {specs.map(([label, value]) => (
          <div key={label}>
            <dt className="text-muted">{label}</dt>
            <dd className={value === null ? "text-muted italic" : "font-medium"}>{value ?? missing}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-sm text-muted">{vehicle.dealership ?? missing}</p>
      {vehicle.availability && (
        <p className="mt-2">
          <Badge tone="success">{t(vehicle.availability, "Immediate delivery")}</Badge>
        </p>
      )}
      <div className="mt-auto flex items-center gap-3 pt-4">
        <Button
          variant="primary"
          className="grow"
          aria-label={t(
            `Calcular letra de ${vehicle.brand} ${vehicle.model}`,
            `Calculate payment for ${vehicle.brand} ${vehicle.model}`,
          )}
          onClick={() => {
            update({ vehicle_id: vehicle.vehicle_id, custom: false });
            navigate("/calculator");
          }}
        >
          <Calculator className="size-4" aria-hidden />
          {t("Calcular letra", "Calculate payment")}
        </Button>
        <a
          href={vehicle.source_url}
          target="_blank"
          rel="noreferrer"
          aria-label={t(
            `Ver ficha original de ${vehicle.brand} ${vehicle.model}`,
            `Original listing for ${vehicle.brand} ${vehicle.model}`,
          )}
          className="inline-flex h-10 items-center gap-1.5 text-sm font-medium text-primary-ink hover:underline"
        >
          {t("Ficha", "Listing")}
          <ExternalLink className="size-4" aria-hidden />
        </a>
      </div>
    </Card>
  );
}

export default function Catalog() {
  const t = useT();
  const { lang } = useSettings();
  const state = useFilters();
  const [sort, setSort] = useState("price_asc");
  const params = useDebounced({ ...state.filters, sort, limit: 500 }, 100);
  const query = useQuery({
    queryKey: ["vehicles", params],
    queryFn: ({ signal }) => api.vehicles(params, signal),
    placeholderData: keepPreviousData,
    enabled: !state.rangeInvalid,
  });
  return (
    <>
      <PageTitle title={t("Catálogo de autos nuevos", "New vehicle catalog")}>
        {t(
          "Precios publicados en Clasificados BG, con un tope de $25,000. Confirma siempre con el concesionario.",
          "Prices published on Clasificados BG, up to $25,000. Always confirm with the dealership.",
        )}
      </PageTitle>
      <FilterBar state={state} />
      <Query query={query} loading="h-96">
        {({ items, total }) => (
          <>
            <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
              <p className="text-sm text-muted" aria-live="polite">
                <span className="font-semibold text-ink">{t(`${total} autos`, `${total} vehicles`)}</span>
                {items[0] &&
                  t(
                    `, vistos en la fuente el ${date(items[0].last_seen_at, lang)}`,
                    `, seen at the source on ${date(items[0].last_seen_at, lang)}`,
                  )}
              </p>
              <div className="w-56">
                <SelectField
                  label={t("Ordenar por", "Sort by")}
                  value={sort}
                  onChange={setSort}
                  options={[
                    { value: "price_asc", label: t("Precio: menor a mayor", "Price: low to high") },
                    { value: "price_desc", label: t("Precio: mayor a menor", "Price: high to low") },
                    { value: "name", label: t("Marca y modelo", "Brand and model") },
                  ]}
                />
              </div>
            </div>
            {items.length ? (
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
                {items.map((v) => (
                  <VehicleCard key={v.vehicle_id} vehicle={v} />
                ))}
              </div>
            ) : (
              <EmptyState title={t("Ningún auto coincide", "No vehicle matches")}>
                {t("Prueba quitando algún filtro.", "Try removing a filter.")}
              </EmptyState>
            )}
          </>
        )}
      </Query>
    </>
  );
}
