import { RotateCcw } from "lucide-react";
import { useInsuranceRates, useSubject } from "../hooks/useData";
import { useSettings, useT } from "../hooks/useSettings";
import { price, vehicleName } from "../utils/format";
import { BudgetField, DownPaymentAmount, RateField, TermField } from "./Conditions";
import { Button, Card, ErrorState, NumberField, Segmented, SelectField } from "./ui";
import { VehicleSilhouette } from "./VehicleSilhouette";

function SubjectFields() {
  const t = useT();
  const { sim, update } = useSettings();
  const { catalog, vehicle, replaced } = useSubject();
  const { data: rates } = useInsuranceRates();
  if (sim.custom) {
    return (
      <>
        <NumberField
          label={t("Precio del auto", "Vehicle price")}
          value={sim.custom_price}
          onChange={(value) => update({ custom_price: value })}
          min={500}
          max={1_000_000}
          unit="$"
        />
        <SelectField
          label={t("Tipo de auto", "Vehicle type")}
          value={sim.custom_type}
          onChange={(value) => update({ custom_type: value })}
          options={(rates ?? []).map((r) => ({ value: r.vehicle_type, label: r.vehicle_type_name }))}
        />
        <VehicleSilhouette type={sim.custom_type} />
      </>
    );
  }
  if (catalog.error) {
    return <ErrorState error={catalog.error} onRetry={() => void catalog.refetch()} />;
  }
  const gone = t("El auto que tenías ya no está publicado.", "The vehicle you had is no longer listed.");
  return (
    <div className="grid gap-3">
      <SelectField
        label={t("Auto", "Vehicle")}
        value={String(vehicle?.vehicle_id ?? "")}
        onChange={(value) => update({ vehicle_id: Number(value) })}
        options={(catalog.data ?? []).map((v) => ({
          value: String(v.vehicle_id),
          label: `${vehicleName(v)}, ${price(v.price_usd)}`,
        }))}
        hint={replaced && gone}
      />
      <VehicleSilhouette type={vehicle?.vehicle_type ?? null} />
    </div>
  );
}

export function CalculatorForm() {
  const t = useT();
  const { sim, update, reset } = useSettings();
  const subject = useSubject();
  return (
    <Card className="grid content-start gap-5 self-start">
      <Segmented
        label={t("Origen del precio", "Price source")}
        value={sim.custom ? "custom" : "catalog"}
        onChange={(value) => update({ custom: value === "custom" })}
        options={[
          { value: "catalog", label: t("Del catálogo", "From catalog") },
          { value: "custom", label: t("Otro precio", "Other price") },
        ]}
      />
      <SubjectFields />
      {subject.price !== undefined && <DownPaymentAmount price={subject.price} />}
      <TermField />
      <RateField />
      <BudgetField />
      <Button onClick={reset}>
        <RotateCcw className="size-4" aria-hidden />
        {t("Volver a los valores iniciales", "Reset to defaults")}
      </Button>
    </Card>
  );
}
