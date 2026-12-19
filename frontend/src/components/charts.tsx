import type { ReactNode } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useT } from "../hooks/useSettings";
import { money, moneyShort, price, priceTicks } from "../utils/format";
import { Card, SectionTitle } from "./ui";

const AXIS = {
  tick: { fill: "var(--c-muted)", fontSize: 12 },
  tickLine: false,
  axisLine: { stroke: "var(--c-line)" },
} as const;
const CURSOR = { fill: "var(--c-raised)", opacity: 0.7 };

/** A chart with its title and the same data as a table, for screen readers and exact values. */
export function ChartCard({
  title,
  hint,
  head,
  rows,
  children,
  className,
}: {
  title: string;
  hint?: ReactNode;
  head: string[];
  rows: (string | number)[][];
  children: ReactNode;
  className?: string;
}) {
  const t = useT();
  return (
    <Card className={className}>
      <SectionTitle hint={hint}>{title}</SectionTitle>
      <div aria-hidden>{children}</div>
      <details className="mt-3 text-sm">
        <summary className="text-muted">{t("Ver datos en tabla", "View data as a table")}</summary>
        <div className="mt-2 max-h-64 overflow-auto">
          <table className="w-full">
            <thead>
              <tr>
                {head.map((h, i) => (
                  <th key={h} scope="col" className={i ? "th text-right" : "th"}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, r) => (
                <tr key={r} className="border-t border-line">
                  {row.map((cell, i) => (
                    <td key={i} className={i ? "td text-right" : "td"}>
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </Card>
  );
}

interface TipProps {
  active?: boolean;
  label?: ReactNode;
  payload?: readonly { payload?: unknown }[];
}

function tip<T>(render: (row: T) => { title: string; lines: [string, string][] }) {
  return ({ active, payload }: TipProps) => {
    const row = payload?.[0]?.payload as T | undefined;
    if (!active || !row) return null;
    const { title, lines } = render(row);
    return (
      <div className="rounded-lg border border-line bg-surface px-3 py-2 text-sm shadow-lg">
        <p className="font-semibold">{title}</p>
        {lines.map(([name, value]) => (
          <p key={name} className="flex justify-between gap-4 text-muted">
            {name} <span className="font-medium text-ink tabular-nums">{value}</span>
          </p>
        ))}
      </div>
    );
  };
}

export interface BarItem {
  name: string;
  value: number;
  color?: string;
  detail?: [string, string][];
}

/** Vertical bars; `reference` draws a labeled horizontal limit. */
export function Columns({
  data,
  valueLabel,
  format,
  hideNames,
  reference,
  height = 240,
}: {
  data: BarItem[];
  valueLabel: string;
  format: (value: number) => string;
  hideNames?: boolean;
  reference?: { value: number; label: string };
  height?: number;
}) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 18, right: 8, left: 0, bottom: 0 }} accessibilityLayer={false}>
        <CartesianGrid vertical={false} stroke="var(--c-line)" />
        <XAxis {...AXIS} dataKey="name" tick={hideNames ? false : AXIS.tick} height={hideNames ? 8 : 30} />
        <YAxis
          {...AXIS}
          axisLine={false}
          width={48}
          tickFormatter={format}
          allowDecimals={false}
        />
        <Tooltip
          cursor={CURSOR}
          content={tip<BarItem>((d) => ({
            title: d.name,
            lines: [[valueLabel, format === moneyShort ? money(d.value) : format(d.value)], ...(d.detail ?? [])],
          }))}
        />
        <Bar dataKey="value" radius={[4, 4, 0, 0]} maxBarSize={48} isAnimationActive={false}>
          {data.map((d) => (
            <Cell key={d.name} fill={d.color ?? "var(--c-series-1)"} />
          ))}
        </Bar>
        {reference && (
          <ReferenceLine
            y={reference.value}
            ifOverflow="extendDomain"
            stroke="var(--c-ink)"
            strokeDasharray="4 4"
            label={{
              value: reference.label,
              position: "insideTopLeft",
              dy: -18,
              fill: "var(--c-ink)",
              fontSize: 12,
            }}
          />
        )}
      </BarChart>
    </ResponsiveContainer>
  );
}

/** Horizontal bars with the value written at the end; good for long names. */
export function RankedBars({
  data,
  format,
}: {
  data: BarItem[];
  format: (value: number) => string;
}) {
  const max = Math.max(...data.map((d) => d.value), 1);
  return (
    <ul className="grid gap-2">
      {data.map((d) => (
        <li
          key={d.name}
          title={[format(d.value), ...(d.detail ?? []).map(([k, v]) => `${k}: ${v}`)].join(" · ")}
          className="grid grid-cols-[6.5rem_minmax(0,1fr)_4.5rem] items-center gap-3 text-sm"
        >
          <span className="truncate text-muted">{d.name}</span>
          <span
            className="h-4 rounded-r"
            style={{ width: `${(d.value / max) * 100}%`, background: d.color ?? "var(--c-series-1)" }}
          />
          <span className="text-right font-medium tabular-nums">{format(d.value)}</span>
        </li>
      ))}
    </ul>
  );
}

export function Legend({ items }: { items: { label: string; color: string }[] }) {
  return (
    <ul className="mb-3 flex flex-wrap gap-x-5 gap-y-1 text-sm text-muted">
      {items.map((item) => (
        <li key={item.label} className="flex items-center gap-2">
          <span className="size-2.5 rounded-sm" style={{ background: item.color }} />
          {item.label}
        </li>
      ))}
    </ul>
  );
}

export interface BalancePoint {
  month: number;
  balance: number;
  extra?: number;
}

/** Outstanding balance by month; optionally next to the same loan with extra payments. */
export function BalanceChart({ data }: { data: BalancePoint[] }) {
  const t = useT();
  const hasExtra = data.some((d) => d.extra !== undefined);
  const plain = t("Plan normal", "Regular plan");
  const extra = t("Con abonos extra", "With extra payments");
  return (
    <>
      {hasExtra && (
        <Legend
          items={[
            { label: plain, color: "var(--c-series-1)" },
            { label: extra, color: "var(--c-series-3)" },
          ]}
        />
      )}
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }} accessibilityLayer={false}>
          <CartesianGrid vertical={false} stroke="var(--c-line)" />
          <XAxis
            {...AXIS}
            dataKey="month"
            type="number"
            domain={[0, "dataMax"]}
            ticks={data.filter((d) => d.month % 12 === 0).map((d) => d.month)}
            tickFormatter={(m: number) => t(`${m} m`, `${m} mo`)}
          />
          <YAxis {...AXIS} axisLine={false} width={48} tickFormatter={moneyShort} />
          <Tooltip
            cursor={{ stroke: "var(--c-muted)" }}
            content={tip<BalancePoint>((d) => ({
              title: t(`Mes ${d.month}`, `Month ${d.month}`),
              lines: [
                [hasExtra ? plain : t("Saldo", "Balance"), money(d.balance)],
                ...(hasExtra ? [[extra, money(d.extra ?? 0)] as [string, string]] : []),
              ],
            }))}
          />
          <Line
            dataKey="balance"
            stroke="var(--c-series-1)"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
          {hasExtra && (
            <Line
              dataKey="extra"
              stroke="var(--c-series-3)"
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
            />
          )}
        </LineChart>
      </ResponsiveContainer>
    </>
  );
}

export interface TimePoint {
  time: number;
  price: number;
  label: string;
}

/** A price holds until it changes, so the history is drawn as steps, not slopes. */
export function PriceSteps({ data, format }: { data: TimePoint[]; format: (t: number) => string }) {
  const t = useT();
  const ticks = priceTicks(data.map((d) => d.price));
  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={data} margin={{ top: 8, right: 24, left: 8, bottom: 0 }} accessibilityLayer={false}>
        <CartesianGrid vertical={false} stroke="var(--c-line)" />
        <XAxis
          {...AXIS}
          dataKey="time"
          type="number"
          scale="time"
          domain={["dataMin", "dataMax"]}
          tickFormatter={format}
          minTickGap={40}
        />
        <YAxis
          {...AXIS}
          axisLine={false}
          width={64}
          tickFormatter={price}
          domain={[Math.min(...ticks), Math.max(...ticks)]}
          ticks={ticks}
        />
        <Tooltip
          cursor={{ stroke: "var(--c-muted)" }}
          content={tip<TimePoint>((d) => ({
            title: d.label,
            lines: [[t("Precio", "Price"), money(d.price)]],
          }))}
        />
        <Line
          type="stepAfter"
          dataKey="price"
          stroke="var(--c-series-1)"
          strokeWidth={2}
          dot={{ r: 4, fill: "var(--c-series-1)", stroke: "var(--c-surface)", strokeWidth: 2 }}
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

/** Down payment + principal + interest as parts of the final cost. */
export function CostBar({ down, principal, interest }: { down: number; principal: number; interest: number }) {
  const t = useT();
  const total = down + principal + interest;
  const parts = [
    { label: t("Abono inicial", "Down payment"), value: down, color: "var(--c-series-1)" },
    { label: t("Capital financiado", "Amount financed"), value: principal, color: "var(--c-series-2)" },
    { label: t("Intereses", "Interest"), value: interest, color: "var(--c-series-3)" },
  ];
  return (
    <div>
      <div className="flex h-5 gap-0.5 overflow-hidden rounded" aria-hidden>
        {parts
          .filter((p) => p.value > 0)
          .map((p) => (
            <span
              key={p.label}
              title={`${p.label}: ${money(p.value)}`}
              style={{ width: `${(p.value / total) * 100}%`, background: p.color }}
            />
          ))}
      </div>
      <dl className="mt-3 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-3">
        {parts.map((p) => (
          <div key={p.label}>
            <dt className="flex items-center gap-2 text-muted">
              <span className="size-2.5 rounded-sm" style={{ background: p.color }} aria-hidden />
              {p.label}
            </dt>
            <dd className="font-semibold tabular-nums">
              {money(p.value)}{" "}
              <span className="font-normal text-muted">{((p.value / total) * 100).toFixed(1)}%</span>
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
