import { ArrowDown, ArrowUp } from "lucide-react";
import { Link } from "react-router";
import { useSettings, useT } from "../hooks/useSettings";
import type { PriceChange } from "../types/api";
import { date, percent, price } from "../utils/format";

export function PriceChanges({ changes }: { changes: PriceChange[] }) {
  const t = useT();
  const { lang } = useSettings();
  if (!changes.length) {
    return (
      <p className="text-sm text-muted">
        {t(
          "Ningún precio ha cambiado en este periodo. Los cambios aparecerán aquí cuando el catálogo los publique.",
          "No price has changed in this period. Changes will appear here once the catalog publishes them.",
        )}
      </p>
    );
  }
  return (
    <ul className="divide-y divide-line">
      {changes.slice(0, 10).map((c) => {
        const down = (c.change_usd ?? 0) < 0;
        const Icon = down ? ArrowDown : ArrowUp;
        return (
          <li key={`${c.vehicle_id}-${c.observed_at}`} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-2.5 text-sm">
            <Link to={`/history?id=${c.vehicle_id}`} className="grow font-medium hover:underline">
              {c.name}
            </Link>
            <span className="text-muted tabular-nums">
              {price(c.previous_price_usd ?? 0)} → <span className="font-semibold text-ink">{price(c.price_usd)}</span>
            </span>
            <span className={down ? "text-success-ink" : "text-danger-ink"}>
              <Icon className="inline size-4" aria-hidden /> {percent(Math.abs(c.change_pct ?? 0))}{" "}
              {down ? t("menos", "lower") : t("más", "higher")}
            </span>
            <span className="text-muted">{date(c.observed_at, lang)}</span>
          </li>
        );
      })}
    </ul>
  );
}
