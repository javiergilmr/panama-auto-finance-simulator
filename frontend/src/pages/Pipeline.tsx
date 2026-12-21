import { CircleCheck, CircleX, LoaderCircle, TriangleAlert } from "lucide-react";
import {
  Badge,
  Card,
  cx,
  EmptyState,
  PageTitle,
  Query,
  SectionTitle,
  Stat,
  type Tone,
} from "../components/ui";
import { useEtlStatus } from "../hooks/useData";
import { useSettings, useT } from "../hooks/useSettings";
import type { EtlRun, EtlStatus } from "../types/api";
import { dateTime, dateTimeEnd } from "../utils/format";

function RunStatus({ status }: { status: EtlRun["status"] }) {
  const t = useT();
  const [tone, Icon, label]: [Tone, typeof CircleCheck, string] = {
    SUCCESS: ["success", CircleCheck, t("Completa", "Complete")] as [Tone, typeof CircleCheck, string],
    PARTIAL: ["warning", TriangleAlert, t("Incompleta", "Incomplete")] as [Tone, typeof CircleCheck, string],
    FAILED: ["danger", CircleX, t("Falló", "Failed")] as [Tone, typeof CircleCheck, string],
    RUNNING: ["primary", LoaderCircle, t("En curso", "Running")] as [Tone, typeof CircleCheck, string],
  }[status];
  return (
    <Badge tone={tone}>
      <Icon className="size-3.5" aria-hidden />
      {label}
    </Badge>
  );
}

/** Says in one sentence whether the prices are up to date and, if not, what happened. */
function Health({ status }: { status: EtlStatus }) {
  const t = useT();
  const { lang } = useSettings();
  const when = status.catalog_updated_at && dateTimeEnd(status.catalog_updated_at, lang);
  const kept = when
    ? t(`Sigues viendo los precios del ${when}`, `You still see the prices from ${when}`)
    : t("Todavía no hay precios guardados.", "There are no saved prices yet.");
  const retry = t("Se reintenta cada hora.", "It is retried every hour.");
  const [look, Icon, title, text]: [string, typeof CircleCheck, string, string] = {
    ok: [
      "bg-success-soft text-success-ink",
      CircleCheck,
      t("Los datos están actualizados", "The data is up to date"),
      t(`Última lectura: ${when}`, `Last read: ${when}`),
    ] as [string, typeof CircleCheck, string, string],
    partial: [
      "bg-warning-soft text-warning-ink",
      TriangleAlert,
      t("La última lectura quedó incompleta", "The latest read was incomplete"),
      t(
        "Los autos leídos se actualizaron y ninguno se retiró.",
        "The vehicles that were read are updated and none was withdrawn.",
      ),
    ] as [string, typeof CircleCheck, string, string],
    stale: [
      "bg-warning-soft text-warning-ink",
      TriangleAlert,
      t("Los datos no están al día", "The data is out of date"),
      t(
        `La última lectura es del ${when} Si la app estuvo apagada, se actualizará en unos minutos.`,
        `The last read was on ${when} If the app was off, it will refresh in a few minutes.`,
      ),
    ] as [string, typeof CircleCheck, string, string],
    failed: [
      "bg-danger-soft text-danger-ink",
      CircleX,
      t("La última actualización falló", "The latest refresh failed"),
      `${t("El detalle está en el registro del proceso.", "The details are in the process log.")} ${kept} ${retry}`,
    ] as [string, typeof CircleCheck, string, string],
    pending: [
      "bg-primary-soft text-primary-ink",
      LoaderCircle,
      t("Preparando la primera lectura", "Preparing the first read"),
      t("Tarda unos dos minutos.", "It takes about two minutes."),
    ] as [string, typeof CircleCheck, string, string],
  }[status.refresh_state];
  return (
    <section data-testid="health" className={cx("flex gap-3 rounded-xl p-5", look)}>
      <Icon className="size-6 shrink-0" aria-hidden />
      <div>
        <h2 className="font-semibold">{title}</h2>
        <p className="mt-1 text-sm">{text}</p>
      </div>
    </section>
  );
}

export default function Pipeline() {
  const t = useT();
  const { lang } = useSettings();
  const query = useEtlStatus();
  return (
    <>
      <PageTitle title={t("De dónde salen los datos", "Where the data comes from")}>
        {t(
          "Un mercado ficticio publica su catálogo cada día a las 6:00 a. m. Un proceso automático lo lee, lo valida y guarda los cambios, igual que haría con datos reales.",
          "A fictional market publishes its catalog every day at 6:00 a.m. An automated process reads it, validates it and stores the changes, as it would with real data.",
        )}
      </PageTitle>
      <Query query={query} loading="h-96">
        {(status) => {
          const run = status.last_run;
          if (!run) {
            return (
              <EmptyState title={t("Aún no hay ejecuciones", "No runs yet")}>
                {t("La primera empezará en un minuto.", "The first one will start within a minute.")}
              </EmptyState>
            );
          }
          return (
            <div className="grid gap-5">
              <Health status={status} />
              <dl className="grid grid-cols-2 gap-3 lg:grid-cols-4">
                <Stat
                  label={t("Última actualización válida", "Last valid refresh")}
                  value={
                    <span className="text-lg">
                      {status.catalog_updated_at ? dateTime(status.catalog_updated_at, lang) : "—"}
                    </span>
                  }
                />
                <Stat label={t("Última ejecución", "Latest run")} value={<RunStatus status={run.status} />} />
                <Stat
                  label={t("Autos leídos", "Vehicles read")}
                  value={run.extracted_count}
                  note={
                    run.expected_count !== null &&
                    t(`de ${run.expected_count} publicados`, `of ${run.expected_count} published`)
                  }
                />
                <Stat
                  label={t("Autos activos", "Active vehicles")}
                  value={status.active_vehicles}
                  note={t(`${status.inactive_vehicles} retirados`, `${status.inactive_vehicles} withdrawn`)}
                />
              </dl>

              <Card>
                <SectionTitle>{t("Ejecuciones recientes", "Recent runs")}</SectionTitle>
                <div className="-mx-5 overflow-x-auto px-5">
                  <table className="w-full min-w-[44rem]">
                    <thead>
                      <tr>
                        {[
                          t("Inicio", "Started"),
                          t("Estado", "Status"),
                          t("Leídos", "Read"),
                          t("Nuevos", "New"),
                          t("Cambios de precio", "Price changes"),
                          t("Retirados", "Withdrawn"),
                          t("Rechazados", "Rejected"),
                        ].map((h, i) => (
                          <th key={h} scope="col" className={i > 1 ? "th text-right" : "th"}>
                            {h}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {status.recent_runs.map((r) => (
                        <tr key={r.run_id} className="border-t border-line">
                          <td className="td whitespace-nowrap">{dateTime(r.started_at, lang)}</td>
                          <td className="td">
                            <RunStatus status={r.status} />
                          </td>
                          <td className="td text-right">
                            {r.extracted_count}
                            {r.expected_count !== null && ` / ${r.expected_count}`}
                          </td>
                          <td className="td text-right">{r.new_count}</td>
                          <td className="td text-right">{r.price_change_count}</td>
                          <td className="td text-right">{r.deactivated_count}</td>
                          <td className="td text-right">{r.rejected_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>

              <Card>
                <SectionTitle
                  hint={t(
                    "Los datos que faltan se dejan vacíos; nunca se inventan.",
                    "Missing data is left empty; it is never made up.",
                  )}
                >
                  {t("Calidad de datos de la última ejecución", "Data quality of the latest run")}
                </SectionTitle>
                {status.quality_errors.length === 0 ? (
                  <p className="flex items-center gap-2 text-sm">
                    <CircleCheck className="size-5 text-success" aria-hidden />
                    {t("Sin problemas detectados.", "No issues found.")}
                  </p>
                ) : (
                  <ul className="divide-y divide-line">
                    {status.quality_errors.map((e, i) => (
                      <li key={i} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2.5 text-sm">
                        <Badge tone={e.severity === "ERROR" ? "danger" : "warning"}>
                          {e.severity === "ERROR" ? "Error" : t("Aviso", "Warning")}
                        </Badge>
                        {e.source_slug && <span className="font-medium">{e.source_slug}</span>}
                        <span lang="en" className="text-muted">
                          {e.message}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
            </div>
          );
        }}
      </Query>
    </>
  );
}
