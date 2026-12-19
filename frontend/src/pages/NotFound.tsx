import { Link } from "react-router";
import { EmptyState } from "../components/ui";
import { useT } from "../hooks/useSettings";

export function NotFound() {
  const t = useT();
  return (
    <EmptyState title={t("Esta página no existe", "This page does not exist")}>
      <Link to="/" className="font-semibold text-primary-ink underline">
        {t("Ir al resumen", "Go to overview")}
      </Link>
    </EmptyState>
  );
}

export function PageError() {
  const t = useT();
  return (
    <EmptyState title={t("Esta página falló al cargar", "This page failed to load")}>
      <a href="" className="font-semibold text-primary-ink underline">
        {t("Volver a cargar", "Reload")}
      </a>
    </EmptyState>
  );
}
