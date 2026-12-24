import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useEffect } from "react";
import { useSearchParams } from "react-router";
import { CalculatorForm } from "../components/CalculatorForm";
import { LoanAnalysis } from "../components/LoanAnalysis";
import { CostCard, InsuranceCard, PaymentCard, TotalCard } from "../components/LoanResults";
import { EmptyState, Loading, PageTitle, Query } from "../components/ui";
import { buildLoan, useDebounced, useSubject } from "../hooks/useData";
import { useSettings, useT } from "../hooks/useSettings";
import { api } from "../services/api";
import type { LoanRequest } from "../types/api";
import { price } from "../utils/format";
import { simulationFromScenario } from "../utils/scenario";

/** Loads `?scenario=<id>` once into the form, then removes it from the URL. */
function useSharedScenario() {
  const { update } = useSettings();
  const { data: catalog } = useSubject().catalog;
  const [params, setParams] = useSearchParams();
  const id = params.get("scenario");
  const { data, error } = useQuery({
    queryKey: ["scenario", id],
    queryFn: ({ signal }) => api.scenario(id ?? "", signal),
    enabled: !!id,
  });
  useEffect(() => {
    if (!id || !data || !catalog) return;
    update(simulationFromScenario(data, catalog));
    setParams({}, { replace: true });
  }, [id, data, catalog, update, setParams]);
  return id ? error : null;
}

function Results({ request, type }: { request: LoanRequest; type: string | null }) {
  const settled = useDebounced(request);
  const query = useQuery({
    queryKey: ["calculate", settled],
    queryFn: ({ signal }) => api.calculate(settled, signal),
    placeholderData: keepPreviousData,
  });
  return (
    <Query query={query} loading="h-96">
      {(result) => (
        <div className="grid gap-5">
          <div className="grid gap-5 md:grid-cols-[1.25fr_1fr] xl:grid-cols-[1.25fr_1fr_1fr]">
            <PaymentCard loan={result.summary} />
            <InsuranceCard type={type} />
            <TotalCard loan={result.summary} type={type} />
          </div>
          <CostCard loan={result.summary} request={settled} type={type} />
          <LoanAnalysis request={settled} result={result} />
        </div>
      )}
    </Query>
  );
}

export default function Calculator() {
  const t = useT();
  const { sim } = useSettings();
  const scenarioError = useSharedScenario();
  const { catalog, vehicle, price: amount, type } = useSubject();
  const { request, downTooHigh } = buildLoan(sim, vehicle, amount);

  return (
    <>
      <PageTitle title={t("Calcula tu letra", "Calculate your payment")}>
        {t(
          "Estimados con cuota fija. La tasa y el seguro son referencias que puedes cambiar.",
          "Estimates with a fixed payment. The rate and insurance are references you can change.",
        )}
      </PageTitle>
      {scenarioError && (
        <p role="alert" className="mb-4 rounded-xl bg-warning-soft p-4 text-sm text-warning-ink">
          {t(
            "Ese enlace no es válido. Mostramos tu última simulación.",
            "That link is not valid. Showing your last simulation.",
          )}
        </p>
      )}
      <div className="grid gap-5 lg:grid-cols-[21rem_minmax(0,1fr)]">
        <CalculatorForm />
        <div className="min-w-0">
          {downTooHigh && (
            <p role="alert" className="rounded-xl border border-danger/40 bg-danger-soft p-4">
              {t(
                `El abono de ${price(sim.down_payment_value)} es mayor que el precio del auto, ${price(amount ?? 0)}. Baja el abono para ver el cálculo.`,
                `The ${price(sim.down_payment_value)} down payment is higher than the vehicle price, ${price(amount ?? 0)}. Lower it to see the result.`,
              )}
            </p>
          )}
          {request && <Results request={request} type={type} />}
          {amount === undefined && catalog.isPending && <Loading className="h-96" />}
          {amount === undefined && catalog.data && (
            <EmptyState title={t("El catálogo está vacío", "The catalog is empty")}>
              {t("Usa «Otro precio» para calcular.", "Use “Other price” to calculate.")}
            </EmptyState>
          )}
        </div>
      </div>
    </>
  );
}
