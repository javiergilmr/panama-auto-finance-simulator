import { useQuery } from "@tanstack/react-query";
import { CircleCheck, CircleX, LoaderCircle, TriangleAlert } from "lucide-react";
import { Badge, Card, EmptyState, PageTitle, Query, SectionTitle, Stat, type Tone } from "../components/ui";
import { useSettings, useT } from "../hooks/useSettings";
import { api } from "../services/api";
import type { EtlRun } from "../types/api";
import { dateTime } from "../utils/format";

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

export default function Pipeline() {
  const t = useT();
  const { lang } = useSettings();
  const query = useQuery({
    queryKey: ["etl"],
    queryFn: ({ signal }) => api.etlStatus(signal),
    refetchInterval: (q) => (q.state.data?.last_run?.status === "RUNNING" ? 5000 : false),
  });
  return (
    <>
      <PageTitle title={t("De dónde salen los datos", "Where the data comes from")}>
        {t(
          "Un proceso automático lee el catálogo público de Clasificados BG una vez al día, lo valida y lo guarda. Usar el simulador no genera consultas a ese sitio.",
          "An automated process reads the public Clasificados BG catalog once a day, validates it and stores it. Using the simulator sends no requests to that site.",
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
