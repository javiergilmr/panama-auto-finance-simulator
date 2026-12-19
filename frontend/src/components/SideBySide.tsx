import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { X } from "lucide-react";
import { loanConditions, useDebounced } from "../hooks/useData";
import { useSettings, useT } from "../hooks/useSettings";
import { api } from "../services/api";
import type { CompareRow } from "../types/api";
import { money, vehicleName } from "../utils/format";
import { Card, cx, Query, SectionTitle } from "./ui";

/** Up to three vehicles in columns; the lowest value of each row is in bold. */
export function SideBySide({ ids, onRemove }: { ids: number[]; onRemove: (id: number) => void }) {
  const t = useT();
  const { sim } = useSettings();
  const body = useDebounced({
    ...loanConditions(sim),
    vehicle_ids: ids,
    monthly_budget: sim.budget,
    insurance_overrides: sim.insurance,
  });
  const query = useQuery({
    queryKey: ["compare", body],
    queryFn: ({ signal }) => api.compare(body, signal),
    placeholderData: keepPreviousData,
  });
  const rows: [string, (r: CompareRow) => number | null][] = [
    [t("Precio", "Price"), (r) => r.loan.price],
    [t("Abono inicial", "Down payment"), (r) => r.loan.down_payment],
    [t("Capital financiado", "Amount financed"), (r) => r.loan.principal],
    [t("Letra mensual", "Monthly payment"), (r) => r.loan.monthly_payment],
    [t("Intereses totales", "Total interest"), (r) => r.loan.total_interest],
    [t("Costo final sin seguro", "Final cost, no insurance"), (r) => r.loan.final_cost],
    [t("Seguro mensual, aparte", "Monthly insurance, separate"), (r) => r.monthly_insurance],
  ];
  return (
    <Card className="mb-6">
      <SectionTitle
        hint={t("En negrita, el menor valor de cada fila.", "The lowest value of each row is in bold.")}
      >
        {t("Lado a lado", "Side by side")}
      </SectionTitle>
      <Query query={query}>
        {({ items }) => (
          <div className="-mx-5 overflow-x-auto px-5">
            <table className="w-full min-w-[32rem]" data-testid="side-by-side">
              <thead>
                <tr>
                  <td />
                  {items.map(({ vehicle: v }) => (
                    <th key={v.vehicle_id} scope="col" className="td text-right font-semibold">
                      {vehicleName(v)}
                      <button
                        type="button"
                        className="ml-1 inline-grid size-8 place-items-center rounded-lg align-middle text-muted hover:bg-raised"
                        aria-label={t(`Quitar ${vehicleName(v)}`, `Remove ${vehicleName(v)}`)}
                        onClick={() => onRemove(v.vehicle_id)}
                      >
                        <X className="size-4" aria-hidden />
                      </button>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map(([label, value]) => {
                  const values = items.map(value);
                  const known = values.filter((v) => v !== null);
                  const best = new Set(known).size > 1 ? Math.min(...known) : null;
                  return (
                    <tr key={label} className="border-t border-line">
                      <th scope="row" className="td text-left font-normal text-muted">
                        {label}
                      </th>
                      {values.map((v, i) => (
                        <td
                          key={items[i]?.vehicle.vehicle_id}
                          className={cx("td text-right", v !== null && v === best && "font-bold")}
                        >
                          {v === null ? "—" : money(v)}
                        </td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Query>
    </Card>
  );
}
