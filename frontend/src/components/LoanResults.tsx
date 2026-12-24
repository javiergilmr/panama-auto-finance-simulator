import { useMutation } from "@tanstack/react-query";
import { CircleCheck, CircleX, Link2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useInsuranceRates } from "../hooks/useData";
import { useSettings, useT } from "../hooks/useSettings";
import { api } from "../services/api";
import type { LoanRequest, LoanSummary } from "../types/api";
import { addMoney, halfMoney, money, percent } from "../utils/format";
import { CostBar } from "./charts";
import { InsuranceField, useInsurance } from "./InsuranceField";
import { Badge, Button, Card, ErrorState, Query, SectionTitle } from "./ui";

export function PaymentCard({ loan }: { loan: LoanSummary }) {
  const t = useT();
  const { sim } = useSettings();
  const gap = sim.budget - loan.monthly_payment;
  const fits = gap >= 0;
  const Icon = fits ? CircleCheck : CircleX;
  return (
    <Card>
      <p className="text-sm text-muted">{t("Letra mensual del préstamo", "Monthly loan payment")}</p>
      <p
        className="mt-1 text-4xl font-bold tracking-tight tabular-nums sm:text-5xl"
        data-testid="monthly-payment"
      >
        {money(loan.monthly_payment)}
      </p>
      {loan.principal === 0 ? (
        <p className="mt-3">
          {t(
            "Pagas el auto completo al contado: no hay préstamo ni intereses.",
            "You pay in full: no loan and no interest.",
          )}
        </p>
      ) : (
        <>
          <p className="mt-1 text-muted">
            {t(
              `${money(loan.biweekly_payment)} por quincena`,
              `${money(loan.biweekly_payment)} every two weeks`,
            )}
          </p>
          <p className="mt-4">
            <Badge tone={fits ? "success" : "danger"}>
              <Icon className="size-4" aria-hidden />
              {fits
                ? t(`Cabe en tu presupuesto, sobran ${money(gap)}`, `Fits your budget, ${money(gap)} left`)
                : t(`Supera tu presupuesto por ${money(-gap)}`, `Over your budget by ${money(-gap)}`)}
            </Badge>
          </p>
        </>
      )}
    </Card>
  );
}

export function InsuranceCard({ type }: { type: string | null }) {
  const t = useT();
  const query = useInsuranceRates();
  const { annual } = useInsurance();
  return (
    <section className="min-w-0 rounded-xl border border-dashed border-muted/50 p-5">
      <p className="text-sm text-muted">
        {t("Seguro estimado, se paga aparte", "Estimated insurance, paid separately")}
      </p>
      <Query query={query} loading="h-24">
        {(rates) => {
          const rate = rates.find((r) => r.vehicle_type === type);
          if (!rate) {
            return (
              <p className="mt-2 text-sm">
                {t(
                  "El catálogo no indica el tipo de este auto, así que no hay estimado.",
                  "The catalog does not give this vehicle's type, so there is no estimate.",
                )}
              </p>
            );
          }
          return (
            <>
              <p
                className="mt-1 text-2xl font-bold tracking-tight tabular-nums"
                data-testid="monthly-insurance"
              >
                {money(annual(rate) / 12)}{" "}
                <span className="text-base font-normal text-muted">{t("al mes", "a month")}</span>
              </p>
              <p className="mt-1 mb-4 text-sm text-muted">
                {t(`${money(annual(rate))} al año`, `${money(annual(rate))} a year`)}
              </p>
              <InsuranceField rate={rate} />
            </>
          );
        }}
      </Query>
    </section>
  );
}

/**
 * Loan payment plus insurance, for people who plan their cash flow by the total.
 * Informational only: the budget check and the loan figures above never include insurance.
 */
export function TotalCard({ loan, type }: { loan: LoanSummary; type: string | null }) {
  const t = useT();
  const query = useInsuranceRates();
  const { annual } = useInsurance();
  const rate = query.data?.find((r) => r.vehicle_type === type);
  if (!rate || loan.principal === 0) return null;
  const monthly = addMoney(loan.monthly_payment, annual(rate) / 12);
  return (
    <Card className="md:col-span-2 xl:col-span-1">
      <p className="text-sm text-muted">
        {t("Letra + seguro, estimado mensual", "Payment + insurance, monthly estimate")}
      </p>
      <p className="mt-1 text-2xl font-bold tracking-tight tabular-nums" data-testid="monthly-total">
        {money(monthly)} <span className="text-base font-normal text-muted">{t("al mes", "a month")}</span>
      </p>
      <p className="mt-1 text-lg font-semibold tabular-nums" data-testid="biweekly-total">
        {money(halfMoney(monthly))}{" "}
        <span className="text-base font-normal text-muted">{t("por quincena", "every two weeks")}</span>
      </p>
      <p className="mt-3 text-sm text-muted">
        {t(
          "Suma de la letra del préstamo y el seguro estimado. El presupuesto se compara solo con la letra.",
          "Loan payment plus estimated insurance. The budget is compared with the loan payment only.",
        )}
      </p>
    </Card>
  );
}

/** Saves the simulation and offers a link to it. A new calculation needs a new link. */
function Share({ request, type }: { request: LoanRequest; type: string | null }) {
  const t = useT();
  const { sim } = useSettings();
  const [copied, setCopied] = useState(false);
  const link = (id: string) => `${window.location.origin}/calculator?scenario=${id}`;
  const { mutate, reset, data, error, isPending } = useMutation({
    mutationFn: () =>
      api.saveScenario({ ...request, monthly_budget: sim.budget, vehicle_type: type ?? undefined }),
    onSuccess: async ({ scenario_id }) => {
      try {
        await navigator.clipboard.writeText(link(scenario_id));
        setCopied(true);
      } catch {
        setCopied(false); // The link is shown anyway, ready to copy by hand.
      }
    },
  });
  const key = JSON.stringify([request, sim.budget]);
  useEffect(() => reset(), [key, reset]);

  if (error) return <ErrorState error={error} onRetry={() => mutate()} />;
  if (!data) {
    return (
      <Button onClick={() => mutate()} disabled={isPending}>
        <Link2 className="size-4" aria-hidden />
        {t("Crear enlace para compartir", "Create a link to share")}
      </Button>
    );
  }
  return (
    <div role="status" className="text-sm">
      <label className="block font-medium" htmlFor="share-link">
        {copied
          ? t(
              "Enlace copiado. Quien lo abra verá esta simulación:",
              "Link copied. Anyone who opens it sees this simulation:",
            )
          : t("Copia este enlace para compartir la simulación:", "Copy this link to share the simulation:")}
      </label>
      <input
        id="share-link"
        readOnly
        className="control mt-1.5"
        value={link(data.scenario_id)}
        onFocus={(event) => event.target.select()}
      />
    </div>
  );
}

export function CostCard({
  loan,
  request,
  type,
}: {
  loan: LoanSummary;
  request: LoanRequest;
  type: string | null;
}) {
  const t = useT();
  const lines: [string, string][] = [
    [t("Precio del auto", "Vehicle price"), money(loan.price)],
    [t("Porcentaje de abono", "Down payment share"), percent(loan.down_payment_pct)],
    [t("Total pagado al banco", "Total paid to the bank"), money(loan.total_paid_to_bank)],
  ];
  return (
    <Card>
      <SectionTitle
        hint={t(
          "Abono más capital más intereses. No incluye seguro ni otros gastos.",
          "Down payment plus principal plus interest. Insurance and other costs are not included.",
        )}
      >
        {t("Costo final del auto: ", "Final vehicle cost: ")}
        <span className="tabular-nums" data-testid="final-cost">
          {money(loan.final_cost)}
        </span>
      </SectionTitle>
      <CostBar down={loan.down_payment} principal={loan.principal} interest={loan.total_interest} />
      <dl className="mt-4 mb-5 grid gap-x-6 gap-y-2 border-t border-line pt-4 text-sm sm:grid-cols-3">
        {lines.map(([label, value]) => (
          <div key={label}>
            <dt className="text-muted">{label}</dt>
            <dd className="font-semibold tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
      <Share request={request} type={type} />
    </Card>
  );
}
