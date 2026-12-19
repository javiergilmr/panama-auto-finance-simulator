import { CircleAlert, Inbox, LoaderCircle } from "lucide-react";
import { type ButtonHTMLAttributes, type ReactNode, useEffect, useId, useState } from "react";
import { useT } from "../hooks/useSettings";
import { ApiError } from "../services/api";
import { moneyInput, parseNumber } from "../utils/format";

export const cx = (...parts: (string | false | null | undefined)[]) =>
  parts.filter(Boolean).join(" ");

export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <section className={cx("min-w-0 rounded-xl border border-line bg-surface p-5", className)}>
      {children}
    </section>
  );
}

export function PageTitle({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header className="mb-6 max-w-3xl">
      <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">{title}</h1>
      {children && <p className="mt-1.5 text-muted">{children}</p>}
    </header>
  );
}

export function SectionTitle({ children, hint }: { children: ReactNode; hint?: ReactNode }) {
  return (
    <div className="mb-4">
      <h2 className="font-semibold">{children}</h2>
      {hint && <p className="mt-0.5 text-sm text-muted">{hint}</p>}
    </div>
  );
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary";
};

export function Button({ variant = "secondary", className, ...props }: ButtonProps) {
  return (
    <button
      type="button"
      className={cx(
        "inline-flex h-10 items-center justify-center gap-2 rounded-lg px-4 text-sm font-semibold whitespace-nowrap transition-colors disabled:opacity-50",
        variant === "primary"
          ? "bg-[#2563eb] text-white hover:bg-[#1d4ed8]"
          : "border border-line bg-surface hover:bg-raised",
        className,
      )}
      {...props}
    />
  );
}

/** A row of mutually exclusive options. */
export function Segmented<T extends string | number>({
  label,
  options,
  value,
  onChange,
  columns = options.length,
}: {
  label: string;
  options: { value: T; label: string }[];
  value: T | null;
  columns?: number;
  onChange: (value: T) => void;
}) {
  return (
    <div role="group" aria-label={label}
      className="grid gap-1.5"
      style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}
    >
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={option.value === value}
          onClick={() => onChange(option.value)}
          className={cx(
            "h-10 rounded-lg border px-0.5 text-sm font-medium transition-colors",
            option.value === value
              ? "border-primary bg-primary-soft text-primary-ink"
              : "border-line bg-surface text-muted hover:bg-raised hover:text-ink",
          )}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

export function Field({
  label,
  htmlFor,
  hint,
  error,
  children,
}: {
  label: string;
  htmlFor: string;
  hint?: ReactNode;
  error?: string | null;
  children: ReactNode;
}) {
  return (
    <div className="min-w-0">
      <label htmlFor={htmlFor} className="mb-1.5 block text-sm font-medium">
        {label}
      </label>
      {children}
      {error ? (
        <p id={`${htmlFor}-note`} role="alert" className="mt-1.5 text-sm text-danger-ink">
          {error}
        </p>
      ) : (
        hint && (
          <p id={`${htmlFor}-note`} className="mt-1.5 text-sm text-muted">
            {hint}
          </p>
        )
      )}
    </div>
  );
}

/**
 * Number field that lets people type freely. Only valid values reach `onChange`;
 * an invalid one is explained and, on blur, replaced by the last valid value.
 */
export function NumberField({
  label,
  value,
  onChange,
  min,
  max,
  unit,
  hint,
  decimals = 2,
}: {
  label: string;
  value: number;
  onChange: (value: number) => void;
  min: number;
  max: number;
  unit?: "$" | "%";
  hint?: ReactNode;
  decimals?: number;
}) {
  const t = useT();
  const id = useId();
  const written = unit === "$" ? moneyInput(value) : String(value);
  const [text, setText] = useState(written);
  const check = (raw: string) => {
    const n = parseNumber(raw);
    return n !== null && n >= min && n <= max && Number(n.toFixed(decimals)) === n ? n : null;
  };
  const invalid = check(text) === null;

  useEffect(() => {
    setText((current) => (parseNumber(current) === value ? current : written));
  }, [value, written]);

  const show = (n: number) =>
    `${unit === "$" ? "$" : ""}${n.toLocaleString("en-US")}${unit === "%" ? "%" : ""}`;
  const range = t(
    `Escribe un número entre ${show(min)} y ${show(max)}.`,
    `Enter a number between ${show(min)} and ${show(max)}.`,
  );
  return (
    <Field label={label} htmlFor={id} hint={hint} error={invalid ? range : null}>
      <div className="relative">
        {unit && (
          <span
            className={cx(
              "pointer-events-none absolute inset-y-0 flex items-center text-sm text-muted",
              unit === "$" ? "left-3" : "right-3",
            )}
          >
            {unit}
          </span>
        )}
        <input
          id={id}
          className={cx("control tabular-nums", unit === "$" && "pl-7", unit === "%" && "pr-8")}
          inputMode={decimals ? "decimal" : "numeric"}
          autoComplete="off"
          value={text}
          aria-invalid={invalid}
          aria-describedby={invalid || hint ? `${id}-note` : undefined}
          onChange={(event) => {
            setText(event.target.value);
            const next = check(event.target.value);
            if (next !== null) onChange(next);
          }}
          onBlur={() => setText(written)}
        />
      </div>
    </Field>
  );
}

export function SelectField({
  label,
  value,
  onChange,
  options,
  hint,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string }[];
  hint?: ReactNode;
}) {
  const id = useId();
  return (
    <Field label={label} htmlFor={id} hint={hint}>
      <select
        id={id}
        className="control"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </Field>
  );
}

export function Loading({ className = "h-40" }: { className?: string }) {
  const t = useT();
  return (
    <div role="status" className={cx("grid place-items-center text-muted", className)}>
      <span className="flex items-center gap-2 text-sm">
        <LoaderCircle className="size-5 animate-spin" aria-hidden />
        {t("Cargando…", "Loading…")}
      </span>
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="grid place-items-center gap-1 rounded-xl border border-dashed border-line px-6 py-12 text-center">
      <Inbox className="mb-2 size-7 text-muted" aria-hidden />
      <p className="font-semibold">{title}</p>
      {children && <div className="max-w-md text-sm text-muted">{children}</div>}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const t = useT();
  const status = error instanceof ApiError ? error.status : 0;
  const messages: Record<number, string> = {
    404: t("Ese elemento ya no existe.", "That item no longer exists."),
    422: t(
      "Esos datos no forman un préstamo válido. Revisa el precio y el abono.",
      "Those values do not make a valid loan. Check the price and down payment.",
    ),
    429: t("Hiciste muchas consultas seguidas. Espera un minuto.", "Too many requests. Wait a minute."),
  };
  const fallback = t(
    "No pudimos conectar con el servidor. Tus datos no se perdieron.",
    "We could not reach the server. Your inputs are safe.",
  );
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center gap-3 rounded-xl border border-danger/40 bg-danger-soft p-4 text-sm"
    >
      <CircleAlert className="size-5 shrink-0 text-danger-ink" aria-hidden />
      <p className="grow">{messages[status] ?? fallback}</p>
      {onRetry && <Button onClick={onRetry}>{t("Reintentar", "Try again")}</Button>}
    </div>
  );
}

/** Renders the right state for a query and passes the data on when it is ready. */
export function Query<T>({
  query,
  children,
  loading,
}: {
  query: { data: T | undefined; error: unknown; refetch: () => unknown; isFetching: boolean };
  children: (data: T) => ReactNode;
  loading?: string;
}) {
  if (query.error) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  if (query.data === undefined) return <Loading className={loading} />;
  return <div aria-busy={query.isFetching}>{children(query.data)}</div>;
}

const TONES = {
  neutral: "bg-raised text-muted",
  success: "bg-success-soft text-success-ink",
  warning: "bg-warning-soft text-warning-ink",
  danger: "bg-danger-soft text-danger-ink",
  primary: "bg-primary-soft text-primary-ink",
};
export type Tone = keyof typeof TONES;

export function Badge({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return (
    <span
      className={cx(
        "inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-semibold whitespace-nowrap",
        TONES[tone],
      )}
    >
      {children}
    </span>
  );
}

export function Stat({ label, value, note }: { label: string; value: ReactNode; note?: ReactNode }) {
  return (
    <div className="min-w-0 rounded-xl border border-line bg-surface p-4">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="mt-1 text-2xl font-bold tracking-tight tabular-nums">{value}</dd>
      {note && <dd className="mt-0.5 text-sm text-muted">{note}</dd>}
    </div>
  );
}
