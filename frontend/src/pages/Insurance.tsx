import { InsuranceField, useInsurance } from "../components/InsuranceField";
import { Card, PageTitle, Query } from "../components/ui";
import { useInsuranceRates } from "../hooks/useData";
import { useT } from "../hooks/useSettings";
import { money } from "../utils/format";

export default function Insurance() {
  const t = useT();
  const query = useInsuranceRates();
  const { annual } = useInsurance();
  return (
    <>
      <PageTitle title={t("Seguro de cobertura completa", "Full-coverage insurance")}>
        {t(
          "Referencias para tu presupuesto, no cotizaciones. El seguro se paga aparte: nunca se suma a la letra ni al costo del financiamiento.",
          "Budget references, not quotes. Insurance is paid separately: it is never added to the loan payment or the financing cost.",
        )}
      </PageTitle>
      <Query query={query}>
        {(rates) => (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {rates.map((rate) => (
              <Card key={rate.vehicle_type}>
                <h2 className="text-lg font-bold">{rate.vehicle_type_name}</h2>
                <p className="mt-2 mb-4">
                  <span className="text-2xl font-bold tabular-nums">{money(annual(rate) / 12)}</span>{" "}
                  <span className="text-muted">{t("al mes", "a month")}</span>
                </p>
                <InsuranceField rate={rate} />
              </Card>
            ))}
          </div>
        )}
      </Query>
      <p className="mt-6 max-w-3xl text-sm text-muted">
        {t(
          "El valor mensual es la prima anual dividida entre 12. Si escribes tu cotización, se usa para todos los autos de ese tipo en la calculadora y la comparación, solo en este navegador.",
          "The monthly value is the annual premium divided by 12. If you enter your quote, it is used for every vehicle of that type in the calculator and comparison, in this browser only.",
        )}
      </p>
    </>
  );
}
