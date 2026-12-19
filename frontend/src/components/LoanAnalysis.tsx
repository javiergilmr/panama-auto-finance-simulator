import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { type KeyboardEvent, type ReactNode, useRef, useState } from "react";
import { useDebounced } from "../hooks/useData";
import { useSettings, useT } from "../hooks/useSettings";
import { api } from "../services/api";
import type { Calculation, LoanRequest, LoanSummary } from "../types/api";
import { money, percent } from "../utils/format";
import { BalanceChart } from "./charts";
import { Card, cx, NumberField, Query, Stat } from "./ui";

const useSchedule = (request: LoanRequest) =>
  useQuery({
    queryKey: ["amortization", request],
    queryFn: ({ signal }) => api.amortization(request, signal),
    placeholderData: keepPreviousData,
  });

/** The same loan across terms or down payments; choosing a row applies that option. */
function OptionsTable({
  rows,
  current,
  heading,
  name,
  onPick,
}: {
  rows: LoanSummary[];
  current: (row: LoanSummary) => boolean;
  heading: string;
  name: (row: LoanSummary) => string;
  onPick: (row: LoanSummary) => void;
}) {
  const t = useT();
  const { sim } = useSettings();
  const columns = [
    t("Letra mensual", "Monthly payment"),
    t("Intereses", "Interest"),
    t("Total al banco", "Paid to bank"),
    t("Costo final", "Final cost"),
  ];
  return (
    <div className="-mx-5 overflow-x-auto px-5">
      <table className="w-full min-w-[38rem]">
        <thead>
          <tr>
            <th scope="col" className="th">
              {heading}
            </th>
            {columns.map((c) => (
              <th key={c} scope="col" className="th text-right">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const selected = current(row);
            return (
              <tr
                key={name(row)}
                className={cx("border-t border-line", selected && "bg-primary-soft")}
              >
                <th scope="row" className="td text-left">
                  <button
                    type="button"
                    aria-pressed={selected}
                    className="-my-1 py-1 font-semibold text-primary-ink hover:underline"
                    onClick={() => onPick(row)}
                  >
                    {name(row)}
                  </button>
                </th>
                <td
                  className={cx(
                    "td text-right font-semibold",
                    row.monthly_payment > sim.budget ? "text-danger-ink" : "text-success-ink",
                  )}
                >
                  {money(row.monthly_payment)}
                </td>
                <td className="td text-right">{money(row.total_interest)}</td>
                <td className="td text-right">{money(row.total_paid_to_bank)}</td>
                <td className="td text-right">{money(row.final_cost)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function Schedule({ request }: { request: LoanRequest }) {
  const t = useT();
  const query = useSchedule(request);
  const columns = [
    t("Letra", "Payment"),
    t("A capital", "Principal"),
    t("A intereses", "Interest"),
    t("Saldo", "Balance"),
  ];
  return (
    <Query query={query}>
      {({ summary, schedule }) => (
        <div className="grid gap-5">
          <div>
            <h3 className="mb-3 font-semibold">
              {t("Saldo pendiente mes a mes", "Balance month by month")}
            </h3>
            <div aria-hidden>
              <BalanceChart data={[{ month: 0, balance: summary.principal }, ...schedule]} />
            </div>
          </div>
          <div className="max-h-[28rem] overflow-auto rounded-lg border border-line">
            <table className="w-full min-w-[34rem]" data-testid="schedule">
              <thead className="sticky top-0 bg-raised">
                <tr>
                  <th scope="col" className="th">
                    {t("Mes", "Month")}
                  </th>
                  {columns.map((c) => (
                    <th key={c} scope="col" className="th text-right">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {schedule.map((row) => (
                  <tr key={row.month} className="border-t border-line">
                    <td className="td">{row.month}</td>
                    <td className="td text-right">{money(row.payment)}</td>
                    <td className="td text-right">{money(row.principal)}</td>
                    <td className="td text-right">{money(row.interest)}</td>
                    <td className="td text-right">{money(row.balance)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-sm text-muted">
            {t(
              "La última letra puede variar unos centavos para que el saldo cierre en cero.",
              "The last payment may differ by a few cents so the balance closes at zero.",
            )}
          </p>
        </div>
      )}
    </Query>
  );
}

function ExtraPayments({ request }: { request: LoanRequest }) {
  const t = useT();
  const [extra, setExtra] = useState({
    monthly_amount: 50,
    monthly_start_month: 1,
    one_time_amount: 0,
    one_time_month: 12,
  });
  const term = request.term_months;
  const body = useDebounced({
    ...request,
    ...extra,
    // Keep the months inside the loan if the term is shortened.
    monthly_start_month: Math.min(extra.monthly_start_month, term),
    one_time_month: Math.min(extra.one_time_month, term),
  });
  const query = useQuery({
    queryKey: ["extra", body],
    queryFn: ({ signal }) => api.extraPayments(body, signal),
    placeholderData: keepPreviousData,
  });
  const regular = useSchedule(request).data;

  const amount = (key: "monthly_amount" | "one_time_amount", label: string) => (
    <NumberField
      label={label}
      value={extra[key]}
      onChange={(value) => setExtra((previous) => ({ ...previous, [key]: value }))}
      min={0}
      max={1_000_000}
      unit="$"
    />
  );
  const month = (key: "monthly_start_month" | "one_time_month", label: string) => (
    <NumberField
      label={label}
      value={Math.min(extra[key], term)}
      onChange={(value) => setExtra((previous) => ({ ...previous, [key]: value }))}
      min={1}
      max={term}
      decimals={0}
    />
  );
  return (
    <div className="grid gap-5">
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {amount("monthly_amount", t("Extra cada mes", "Extra every month"))}
        {month("monthly_start_month", t("Desde el mes", "Starting month"))}
        {amount("one_time_amount", t("Extra una sola vez", "One-time extra"))}
        {month("one_time_month", t("En el mes", "In month"))}
      </div>
      <Query query={query}>
        {(result) => {
          const start = result.baseline.principal;
          return (
            <div className="grid gap-5">
              <dl className="grid gap-3 sm:grid-cols-3" data-testid="extra-result">
                <Stat
                  label={t("Terminas antes", "You finish earlier")}
                  value={t(`${result.months_saved} meses`, `${result.months_saved} months`)}
                  note={t(
                    `${result.months_to_payoff} meses en vez de ${result.baseline.term_months}`,
                    `${result.months_to_payoff} months instead of ${result.baseline.term_months}`,
                  )}
                />
                <Stat
                  label={t("Ahorras en intereses", "Interest saved")}
                  value={money(result.interest_saved)}
                  note={t(
                    `Pagas ${money(result.total_interest)} en total`,
                    `You pay ${money(result.total_interest)} in total`,
                  )}
                />
                <Stat
                  label={t("Suma de abonos extra", "Sum of extra payments")}
                  value={money(result.total_extra_paid)}
                />
              </dl>
              {regular && (
                <div aria-hidden>
                  <BalanceChart
                    data={[
                      { month: 0, balance: start, extra: start },
                      ...regular.schedule.map((row, i) => ({
                        month: row.month,
                        balance: row.balance,
                        extra: result.schedule[i]?.balance ?? 0,
                      })),
                    ]}
                  />
                </div>
              )}
            </div>
          );
        }}
      </Query>
      <p className="text-sm text-muted">
        {t(
          "Supone que la letra no cambia y que el extra va completo a capital. El efecto real depende de tu contrato: algunos bancos cobran penalidad o aplican el abono de otra forma.",
          "Assumes the payment stays the same and the extra goes entirely to principal. The real effect depends on your contract: some banks charge a fee or apply it differently.",
        )}
      </p>
    </div>
  );
}

export function LoanAnalysis({ request, result }: { request: LoanRequest; result: Calculation }) {
  const t = useT();
  const { sim, update } = useSettings();
  const [active, setActive] = useState(0);
  const tabs = useRef<(HTMLButtonElement | null)[]>([]);

  const panels: { label: string; content: ReactNode }[] = [
    {
      label: t("Según el plazo", "By term"),
      content: (
        <OptionsTable
          heading={t("Plazo", "Term")}
          rows={result.by_term}
          name={(r) => t(`${r.term_months} meses`, `${r.term_months} months`)}
          current={(r) => r.term_months === sim.term_months}
          onPick={(r) => update({ term_months: r.term_months })}
        />
      ),
    },
    {
      label: t("Según el abono", "By down payment"),
      content: (
        <OptionsTable
          heading={t("Abono", "Down payment")}
          rows={result.by_down_payment}
          name={(r) => `${percent(Math.round(r.down_payment_pct))}, ${money(r.down_payment)}`}
          current={(r) => r.down_payment === result.summary.down_payment}
          onPick={(r) =>
            update({
              down_payment_mode: "percent",
              down_payment_value: Math.round(r.down_payment_pct),
            })
          }
        />
      ),
    },
  ];
  // With nothing financed there is no balance to amortize or prepay.
  if (result.summary.principal > 0) {
    panels.push(
      { label: t("Abonos extra", "Extra payments"), content: <ExtraPayments request={request} /> },
      { label: t("Tabla de pagos", "Payment schedule"), content: <Schedule request={request} /> },
    );
  }
  const index = Math.min(active, panels.length - 1);

  function onKeyDown(event: KeyboardEvent) {
    const step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    const next = (index + step + panels.length) % panels.length;
    setActive(next);
    tabs.current[next]?.focus();
  }

  return (
    <Card>
      <div
        role="tablist"
        aria-label={t("Análisis del préstamo", "Loan analysis")}
        className="-mx-5 mb-5 flex gap-1 overflow-x-auto border-b border-line px-5"
        onKeyDown={onKeyDown}
      >
        {panels.map((panel, i) => (
          <button
            key={panel.label}
            ref={(node) => {
              tabs.current[i] = node;
            }}
            type="button"
            role="tab"
            id={`tab-${i}`}
            aria-selected={i === index}
            aria-controls="analysis"
            tabIndex={i === index ? 0 : -1}
            onClick={() => setActive(i)}
            className={cx(
              "h-11 border-b-2 px-3 text-sm font-semibold whitespace-nowrap",
              i === index
                ? "border-primary text-primary-ink"
                : "border-transparent text-muted hover:text-ink",
            )}
          >
            {panel.label}
          </button>
        ))}
      </div>
      <div role="tabpanel" id="analysis" aria-labelledby={`tab-${index}`}>
        {panels[index]?.content}
      </div>
    </Card>
  );
}
