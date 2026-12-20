import {
  Calculator,
  Car,
  ChartLine,
  Database,
  LayoutDashboard,
  Menu,
  Moon,
  Scale,
  ShieldCheck,
  Sun,
  TriangleAlert,
  X,
} from "lucide-react";
import { Suspense, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router";
import { useEtlStatus } from "../hooks/useData";
import { useSettings, useT } from "../hooks/useSettings";
import { dateTimeEnd } from "../utils/format";
import { cx, Loading } from "./ui";

const NAV = [
  { to: "/", icon: LayoutDashboard, es: "Resumen", en: "Overview" },
  { to: "/catalog", icon: Car, es: "Catálogo", en: "Vehicle Catalog" },
  { to: "/calculator", icon: Calculator, es: "Calculadora", en: "Loan Calculator" },
  { to: "/compare", icon: Scale, es: "Comparar autos", en: "Compare Vehicles" },
  { to: "/insurance", icon: ShieldCheck, es: "Seguro", en: "Insurance" },
  { to: "/history", icon: ChartLine, es: "Historial de precios", en: "Price History" },
  { to: "/pipeline", icon: Database, es: "Fuente de datos", en: "Data Pipeline" },
];

/** Warns when the catalog is synthetic or could not be refreshed. Silent otherwise. */
function DataNotice() {
  const t = useT();
  const { lang } = useSettings();
  const { pathname } = useLocation();
  const { data } = useEtlStatus();
  if (!data) return null;
  const { refresh_state: state, catalog_updated_at: updated } = data;
  const synthetic = data.data_source === "synthetic";
  const when = updated && dateTimeEnd(updated, lang);
  let message: string;
  if (synthetic) {
    message = t(
      "Datos sintéticos de demostración: no son precios reales del mercado.",
      "Synthetic demo data: these are not real market prices.",
    );
  } else if (pathname === "/pipeline") {
    return null; // that page explains it in full
  } else if (state === "failed" && when) {
    message = t(
      `La última actualización falló. Ves los precios del ${when}`,
      `The latest refresh failed. These prices are from ${when}`,
    );
  } else if (state === "failed") {
    message = t("No se pudo leer el catálogo.", "The catalog could not be read.");
  } else if (state === "stale") {
    message = t(`Los precios son del ${when}`, `These prices are from ${when}`);
  } else return null;
  return (
    <p
      data-testid="data-notice"
      className="flex items-center gap-2 bg-warning-soft px-4 py-2 text-sm font-medium text-warning-ink sm:px-8"
    >
      <TriangleAlert className="size-4 shrink-0" aria-hidden />
      <span>
        {message}{" "}
        {!synthetic && (
          <Link to="/pipeline" className="underline">
            {t("Ver detalles", "See details")}
          </Link>
        )}
      </span>
    </p>
  );
}

export function Layout() {
  const t = useT();
  const { lang, setLang, theme, setTheme } = useSettings();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const current = NAV.find((item) => item.to === pathname);

  useEffect(() => {
    setOpen(false);
    window.scrollTo(0, 0);
  }, [pathname]);
  useEffect(() => {
    document.title = `${current ? `${current[lang]} · ` : ""}Panama Auto Finance Simulator`;
  }, [current, lang]);

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[15.5rem_minmax(0,1fr)]">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded-lg focus:bg-surface focus:p-3"
      >
        {t("Saltar al contenido", "Skip to content")}
      </a>
      <div className="border-line bg-surface lg:sticky lg:top-0 lg:flex lg:h-dvh lg:flex-col lg:border-r">
        <div className="flex items-center gap-3 border-b border-line px-4 py-3 lg:border-0 lg:px-5 lg:pt-6">
          <Link to="/" className="flex min-w-0 grow items-center gap-2.5">
            <img src="/favicon.svg" alt="" className="size-8" />
            <span className="leading-tight font-bold">
              Panama Auto
              <br />
              Finance Simulator
            </span>
          </Link>
          <button
            type="button"
            className="grid size-11 place-items-center rounded-lg hover:bg-raised lg:hidden"
            aria-expanded={open}
            aria-controls="nav"
            aria-label={t("Menú", "Menu")}
            onClick={() => setOpen(!open)}
          >
            {open ? <X aria-hidden /> : <Menu aria-hidden />}
          </button>
        </div>
        <div
          id="nav"
          className={cx("grow flex-col border-b border-line lg:flex lg:border-0", open ? "flex" : "hidden")}
        >
          <nav aria-label={t("Principal", "Main")} className="grow p-3">
            <ul className="grid gap-0.5">
              {NAV.map(({ to, icon: Icon, ...label }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    end
                    className={({ isActive }) =>
                      cx(
                        "flex h-11 items-center gap-3 rounded-lg px-3 text-sm font-medium transition-colors",
                        isActive
                          ? "bg-primary-soft text-primary-ink"
                          : "text-muted hover:bg-raised hover:text-ink",
                      )
                    }
                  >
                    <Icon className="size-[1.125rem]" aria-hidden />
                    {label[lang]}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
          <div className="flex gap-1 border-t border-line p-3">
            <button
              type="button"
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
              className="flex h-10 grow items-center justify-center gap-2 rounded-lg text-sm text-muted hover:bg-raised hover:text-ink"
            >
              {theme === "dark" ? (
                <Sun className="size-4" aria-hidden />
              ) : (
                <Moon className="size-4" aria-hidden />
              )}
              {theme === "dark" ? t("Modo claro", "Light mode") : t("Modo oscuro", "Dark mode")}
            </button>
            <button
              type="button"
              lang={lang === "es" ? "en" : "es"}
              onClick={() => setLang(lang === "es" ? "en" : "es")}
              className="h-10 rounded-lg px-3 text-sm text-muted hover:bg-raised hover:text-ink"
            >
              {lang === "es" ? "English" : "Español"}
            </button>
          </div>
        </div>
      </div>
      <div className="flex min-w-0 flex-col">
        <DataNotice />
        <main id="main" className="mx-auto w-full max-w-[84rem] grow px-4 py-6 sm:px-8 sm:py-8">
          <Suspense fallback={<Loading className="h-96" />}>
            <Outlet />
          </Suspense>
        </main>
        <footer className="border-t border-line px-4 py-5 text-sm text-muted sm:px-8">
          <p className="max-w-4xl">
            {t(
              "Simulador independiente. No es una herramienta oficial de Banco General ni está afiliado al banco. Las tasas, los seguros y los resultados son referenciales; no son una cotización ni una oferta de crédito.",
              "Independent simulator. It is not an official Banco General tool and is not affiliated with the bank. Rates, insurance and results are estimates, not a quote or credit offer.",
            )}
          </p>
        </footer>
      </div>
    </div>
  );
}
