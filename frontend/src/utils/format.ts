export type Lang = "es" | "en";

const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const usdWhole = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});

/** Exact amount: $1,234.50 */
export const money = (value: number) => usd.format(value);

/** Adds two amounts in whole cents, so no binary-float drift reaches the screen. */
export const addMoney = (a: number, b: number) => (Math.round(a * 100) + Math.round(b * 100)) / 100;

/** Half of an amount rounded to the cent, half up, like the server's biweekly payment. */
export const halfMoney = (value: number) => Math.round(Math.round(value * 100) / 2) / 100;

/** Catalog price: drops ".00" but never hides real cents. */
export const price = (value: number) =>
  Number.isInteger(value) ? usdWhole.format(value) : usd.format(value);

/** Amount inside a text field, where "$" is drawn apart: 5,000 or 5,398.50 */
export const moneyInput = (value: number) => price(value).replace("$", "");

/** Rounded amount for axes and chart labels. */
export const moneyShort = (value: number) =>
  Math.abs(value) >= 1000
    ? `$${(value / 1000).toLocaleString("en-US", { maximumFractionDigits: 1 })}k`
    : usdWhole.format(value);

export const percent = (value: number) =>
  `${value.toLocaleString("en-US", { maximumFractionDigits: 2 })}%`;

const locale = (lang: Lang) => (lang === "es" ? "es-PA" : "en-US");

export const date = (iso: string, lang: Lang) =>
  new Date(iso).toLocaleDateString(locale(lang), {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "America/Panama",
  });

export const dateTime = (iso: string, lang: Lang) =>
  new Date(iso).toLocaleString(locale(lang), {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
    timeZone: "America/Panama",
  });

/** Date and time closing a sentence; Spanish "a. m." already brings the period. */
export const dateTimeEnd = (iso: string, lang: Lang) => dateTime(iso, lang).replace(/\.?$/, ".");

/** Parses what a person types in a number field; `null` when it is not a number. */
export function parseNumber(text: string): number | null {
  const clean = text.replace(/[\s,$%]/g, "");
  return /^\d*\.?\d+$|^\d+\.$/.test(clean) ? Number(clean) : null;
}

export const vehicleName = (v: { brand: string; model: string }) => `${v.brand} ${v.model}`;

/** Share of a price, rounded to the cent like the server does. */
export const percentOf = (value: number, pct: number) =>
  Math.round((Math.round(value * 100) * pct) / 100) / 100;

/** Evenly spaced round values that contain every price, with room above and below. */
export function priceTicks(prices: number[]): number[] {
  const min = Math.min(...prices);
  const max = Math.max(...prices);
  const rough = Math.max(max - min, max * 0.05) / 3;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = power * ([1, 2, 5].find((m) => m * power >= rough) ?? 10);
  const first = Math.max(0, Math.ceil(min / step) - 1);
  const last = Math.floor(max / step) + 1;
  return Array.from({ length: last - first + 1 }, (_, i) => (first + i) * step);
}
