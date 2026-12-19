import { ArrowDown, ArrowUp, CircleCheck, CircleX } from "lucide-react";
import { useNavigate } from "react-router";
import { useSettings, useT } from "../hooks/useSettings";
import type { CompareRow, CompareSort } from "../types/api";
import { money, price, vehicleName } from "../utils/format";
import { Button, cx } from "./ui";

export const MAX_SELECTED = 3;

function Payment({ row }: { row: CompareRow }) {
  const t = useT();
  const fits = row.within_budget !== false;
  const Icon = fits ? CircleCheck : CircleX;
  return (
    <span
      className={cx(
        "inline-flex items-center gap-1.5 rounded-md px-2 py-1 font-semibold",
        fits ? "bg-success-soft text-success-ink" : "bg-danger-soft text-danger-ink",
      )}
    >
      <Icon
        className="size-4"
        role="img"
        aria-label={
          fits ? t("Dentro del presupuesto", "Within budget") : t("Supera el presupuesto", "Over budget")
        }
      />
      {money(row.loan.monthly_payment)}
    </span>
  );
}

function SortHeader({
  label,
  column,
  sort,
  onSort,
}: {
  label: string;
  column?: Exclude<CompareSort, "price_desc">;
  sort: CompareSort;
  onSort: (sort: CompareSort) => void;
}) {
  if (!column) {
    return (
      <th scope="col" className="th text-right whitespace-nowrap">
        {label}
      </th>
    );
  }
  const descending = column === "price_asc" && sort === "price_desc";
  const active = sort === column || descending;
  const Icon = descending ? ArrowDown : ArrowUp;
  return (
    <th
      scope="col"
      className="th text-right whitespace-nowrap"
      aria-sort={descending ? "descending" : active ? "ascending" : "none"}
    >
      <button
        type="button"
        className={cx("inline-flex min-h-8 items-center gap-1 hover:text-ink", active && "text-ink")}
        onClick={() => onSort(sort === "price_asc" && column === "price_asc" ? "price_desc" : column)}
      >
        {label}
        <Icon className={cx("size-3.5", !active && "opacity-30")} aria-hidden />
      </button>
    </th>
  );
}

export function ComparisonTable({
  items,
  sort,
  onSort,
  selected,
  onToggle,
}: {
  items: CompareRow[];
  sort: CompareSort;
  onSort: (sort: CompareSort) => void;
  selected: number[];
  onToggle: (id: number) => void;
}) {
  const t = useT();
  const navigate = useNavigate();
  const { update } = useSettings();
  const shared = { sort, onSort };
  return (
    <div className="-mx-5 overflow-x-auto">
      <table className="w-full min-w-[70rem]" data-testid="comparison">
        <thead>
          <tr>
            <th scope="col" className="th bg-surface pl-5 sm:sticky sm:left-0 sm:z-10">
              {t("Marca y modelo", "Brand and model")}
            </th>
            <th scope="col" className="th">
              {t("Tipo", "Type")}
            </th>
            <SortHeader {...shared} label={t("Precio", "Price")} column="price_asc" />
            <SortHeader {...shared} label={t("Abono inicial", "Down payment")} />
            <SortHeader {...shared} label={t("Capital", "Financed")} />
            <SortHeader
              {...shared}
              label={t("Letra mensual", "Monthly payment")}
              column="monthly_payment"
            />
            <SortHeader
              {...shared}
              label={t("Seguro al mes", "Insurance/month")}
              column="monthly_insurance"
            />
            <SortHeader {...shared} label={t("Intereses", "Interest")} column="total_interest" />
            <SortHeader {...shared} label={t("Costo final sin seguro", "Final cost, no insurance")} />
            <td />
          </tr>
        </thead>
        <tbody>
          {items.map((row) => {
            const { vehicle: v, loan } = row;
            const checked = selected.includes(v.vehicle_id);
            return (
              <tr key={v.vehicle_id} className="border-t border-line">
                <th
                  scope="row"
                  className="td bg-surface pl-5 text-left font-semibold sm:sticky sm:left-0 sm:z-10"
                >
                  <label className="flex min-h-8 items-center gap-3">
                    <input
                      type="checkbox"
                      className="size-4 shrink-0 accent-primary"
                      checked={checked}
                      disabled={!checked && selected.length >= MAX_SELECTED}
                      onChange={() => onToggle(v.vehicle_id)}
                    />
                    {vehicleName(v)}
                  </label>
                </th>
                <td className="td text-muted">{v.vehicle_type_name ?? "—"}</td>
                <td className="td text-right">{price(loan.price)}</td>
                <td className="td text-right">{money(loan.down_payment)}</td>
                <td className="td text-right">{money(loan.principal)}</td>
                <td className="td text-right">
                  <Payment row={row} />
                </td>
                <td className="td text-right text-muted">
                  {row.monthly_insurance === null ? "—" : money(row.monthly_insurance)}
                </td>
                <td className="td text-right">{money(loan.total_interest)}</td>
                <td className="td text-right">{money(loan.final_cost)}</td>
                <td className="td pr-5 text-right">
                  <Button
                    className="h-9 px-3"
                    aria-label={t(`Calcular ${vehicleName(v)}`, `Calculate ${vehicleName(v)}`)}
                    onClick={() => {
                      update({ vehicle_id: v.vehicle_id, custom: false });
                      navigate("/calculator");
                    }}
                  >
                    {t("Calcular", "Calculate")}
                  </Button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
