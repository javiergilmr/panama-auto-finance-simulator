import { createContext, type ReactNode, useContext, useEffect, useMemo, useState } from "react";
import type { LoanConditions } from "../types/api";
import type { Lang } from "../utils/format";

export const TERMS = [12, 24, 36, 48, 60, 72, 84, 96];
export const DOWN_STEPS = [10, 20, 30, 40, 50, 60, 70];

/** Everything the user can configure. Shared by every page and kept in this browser only. */
export interface Simulation extends LoanConditions {
  /** `null` means "use the default vehicle". */
  vehicle_id: number | null;
  custom: boolean;
  custom_price: number;
  custom_type: string;
  budget: number;
  /** Annual premium by vehicle type, replacing the estimate. */
  insurance: Record<string, number>;
}

export const DEFAULTS: Simulation = {
  vehicle_id: null,
  custom: false,
  custom_price: 20000,
  custom_type: "suv",
  down_payment_mode: "percent",
  down_payment_value: 40,
  annual_rate_pct: 7.95,
  term_months: 60,
  budget: 300,
  insurance: {},
};

type Theme = "light" | "dark";

interface Settings {
  lang: Lang;
  setLang: (lang: Lang) => void;
  theme: Theme;
  setTheme: (theme: Theme) => void;
  sim: Simulation;
  update: (changes: Partial<Simulation>) => void;
  reset: () => void;
}

const Context = createContext<Settings | null>(null);

function read<T>(key: string): T | null {
  try {
    return JSON.parse(localStorage.getItem(key) ?? "null") as T | null;
  } catch {
    return null;
  }
}

function write(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Private mode or full storage: the app still works, it just will not remember.
  }
}

/** Keeps only known keys whose type still matches, so old or edited data cannot break the app. */
export function restore(saved: unknown): Simulation {
  const result: Record<string, unknown> = { ...DEFAULTS };
  if (saved && typeof saved === "object") {
    for (const [key, value] of Object.entries(saved)) {
      const matches = key === "vehicle_id" ? typeof value === "number" : typeof value === typeof result[key];
      if (key in DEFAULTS && value !== null && matches) result[key] = value;
    }
  }
  const sim = result as unknown as Simulation;
  return TERMS.includes(sim.term_months) ? sim : { ...sim, term_months: DEFAULTS.term_months };
}

export function SettingsProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>(() => (read<Lang>("lang") === "en" ? "en" : "es"));
  const [theme, setTheme] = useState<Theme>(
    () =>
      read<Theme>("theme") ??
      (window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light"),
  );
  const [sim, setSim] = useState<Simulation>(() => restore(read("simulation")));

  useEffect(() => {
    document.documentElement.lang = lang;
    write("lang", lang);
  }, [lang]);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    write("theme", theme);
  }, [theme]);
  useEffect(() => write("simulation", sim), [sim]);

  const value = useMemo<Settings>(
    () => ({
      lang,
      setLang,
      theme,
      setTheme,
      sim,
      update: (changes) => setSim((current) => ({ ...current, ...changes })),
      reset: () => setSim(DEFAULTS),
    }),
    [lang, theme, sim],
  );
  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useSettings(): Settings {
  const value = useContext(Context);
  if (!value) throw new Error("useSettings needs SettingsProvider");
  return value;
}

/** `t("texto", "text")` picks the active language; both versions stay next to their use. */
export function useT() {
  const { lang } = useSettings();
  return (es: string, en: string) => (lang === "es" ? es : en);
}
