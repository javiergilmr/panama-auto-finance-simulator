import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DownPaymentAmount } from "../components/Conditions";
import { NumberField } from "../components/ui";
import { VehicleSilhouette } from "../components/VehicleSilhouette";
import { buildLoan, pickVehicle } from "../hooks/useData";
import { DEFAULTS, restore, SettingsProvider, useSettings } from "../hooks/useSettings";
import type { Scenario, Vehicle } from "../types/api";
import { addMoney, dateTimeEnd, halfMoney, money, parseNumber, price, priceTicks } from "./format";
import { simulationFromScenario } from "./scenario";

// Synthetic vehicles: not market data.
const car = (id: number, brand: string, model: string, usd: number) =>
  ({ vehicle_id: id, brand, model, price_usd: usd }) as Vehicle;
const catalog = [car(1, "Demo", "A", 15000), car(2, "Altamar", "Faro", 17000), car(3, "Demo", "B", 9000)];

describe("format", () => {
  it("formats dollars", () => {
    expect(money(1234.5)).toBe("$1,234.50");
    expect(price(17995)).toBe("$17,995");
    expect(price(18224.29)).toBe("$18,224.29");
  });
  it.each([
    ["1,500.50", 1500.5],
    ["$ 300", 300],
    ["40%", 40],
    [".5", 0.5],
    ["5.", 5],
    ["", null],
    ["-5", null],
    ["1.2.3", null],
    ["abc", null],
    ["1e5", null],
  ])("parses %j", (text, expected) => expect(parseNumber(text)).toBe(expected));
});

describe("addMoney and halfMoney", () => {
  it("adds in whole cents", () => {
    expect(addMoney(0.1, 0.2)).toBe(0.3);
    expect(addMoney(268.44, 47.5)).toBe(315.94);
    expect(addMoney(218.67, 47.5)).toBe(266.17);
  });

  it("halves to the cent, half up", () => {
    expect(halfMoney(315.94)).toBe(157.97);
    expect(halfMoney(266.17)).toBe(133.09);
    expect(halfMoney(0.05)).toBe(0.03);
  });
});

describe("VehicleSilhouette", () => {
  afterEach(cleanup);

  it.each(["sedan", "hatchback", "suv", "pickup", "mpv"])("draws a %s", (type) => {
    render(
      <SettingsProvider>
        <VehicleSilhouette type={type} />
      </SettingsProvider>,
    );
    expect(screen.getByTestId("vehicle-silhouette")).toBeTruthy();
  });

  it.each([null, "camion"])("draws nothing for an unknown type (%s)", (type) => {
    render(
      <SettingsProvider>
        <VehicleSilhouette type={type} />
      </SettingsProvider>,
    );
    expect(screen.queryByTestId("vehicle-silhouette")).toBeNull();
  });
});

describe("dateTimeEnd", () => {
  it("ends with exactly one period in both languages", () => {
    for (const lang of ["es", "en"] as const) {
      expect(dateTimeEnd("2026-12-19T05:17:10Z", lang)).toMatch(/[^.]\.$/);
    }
  });
});

describe("priceTicks", () => {
  it("uses even, round steps around the prices", () => {
    expect(priceTicks([10800, 11200, 10000])).toEqual([9500, 10000, 10500, 11000, 11500]);
  });
  it("works for a price that never changed", () => {
    const ticks = priceTicks([17995]);
    expect(ticks[0]).toBeLessThan(17995);
    expect(ticks[ticks.length - 1]).toBeGreaterThan(17995);
  });
});

describe("pickVehicle", () => {
  it("prefers the saved vehicle, then Altamar Faro, then the cheapest", () => {
    expect(pickVehicle(catalog, 1)?.vehicle_id).toBe(1);
    expect(pickVehicle(catalog, null)?.vehicle_id).toBe(2);
    expect(pickVehicle(catalog, 99)?.vehicle_id).toBe(2);
    expect(pickVehicle(catalog.filter((v) => v.brand !== "Altamar"), null)?.vehicle_id).toBe(3);
    expect(pickVehicle([], null)).toBeUndefined();
  });
});

describe("buildLoan", () => {
  it("sends the vehicle id, or the custom price", () => {
    expect(buildLoan(DEFAULTS, catalog[0], 15000).request).toMatchObject({ vehicle_id: 1 });
    expect(buildLoan(DEFAULTS, undefined, 8000).request).toMatchObject({ price_usd: 8000 });
  });
  it("blocks a down payment above the price", () => {
    const sim = { ...DEFAULTS, down_payment_mode: "amount" as const, down_payment_value: 8001 };
    expect(buildLoan(sim, undefined, 8000)).toEqual({ request: null, downTooHigh: true });
    expect(buildLoan(sim, undefined, 8001).downTooHigh).toBe(false);
  });
});

describe("restore", () => {
  it("ignores damaged or unknown saved data", () => {
    expect(restore(null)).toEqual(DEFAULTS);
    expect(restore("x")).toEqual(DEFAULTS);
    expect(restore({ budget: "a", term_months: 13, other: 1 })).toEqual(DEFAULTS);
    expect(restore({ budget: 450, vehicle_id: 7 })).toMatchObject({ budget: 450, vehicle_id: 7 });
  });
});

describe("simulationFromScenario", () => {
  const scenario: Scenario = {
    scenario_id: "x",
    vehicle_id: 1,
    price_usd: 15000,
    down_payment_usd: 6000,
    annual_rate_pct: 8,
    term_months: 72,
    monthly_budget_usd: 250,
    vehicle_type_code: "sedan",
  };
  it("restores a listed vehicle", () => {
    expect(simulationFromScenario(scenario, catalog)).toMatchObject({
      custom: false,
      vehicle_id: 1,
      down_payment_mode: "percent",
      down_payment_value: 40,
      budget: 250,
    });
  });
  it("keeps the shared price when the catalog price changed", () => {
    const changed = simulationFromScenario({ ...scenario, price_usd: 14000 }, catalog);
    expect(changed).toMatchObject({ custom: true, custom_price: 14000, custom_type: "sedan" });
  });
  it("keeps amounts that no percentage reproduces", () => {
    const odd = simulationFromScenario({ ...scenario, down_payment_usd: 1234.56 }, catalog);
    expect(odd).toMatchObject({ down_payment_mode: "amount", down_payment_value: 1234.56 });
  });
});

describe("NumberField", () => {
  beforeEach(() => localStorage.clear());
  afterEach(cleanup);

  function setup() {
    const onChange = vi.fn();
    render(
      <SettingsProvider>
        <NumberField label="Tasa" value={8} onChange={onChange} min={0} max={100} unit="%" />
      </SettingsProvider>,
    );
    return { onChange, input: screen.getByLabelText("Tasa") as HTMLInputElement };
  }

  it("reports valid values only and explains invalid ones", () => {
    const { onChange, input } = setup();
    fireEvent.change(input, { target: { value: "7.95" } });
    expect(onChange).toHaveBeenLastCalledWith(7.95);
    fireEvent.change(input, { target: { value: "101" } });
    expect(onChange).toHaveBeenCalledTimes(1);
    expect(screen.getByRole("alert").textContent).toContain("entre 0% y 100%");
    fireEvent.blur(input);
    expect(input.value).toBe("8");
    expect(screen.queryByRole("alert")).toBeNull();
  });
});

describe("DownPaymentAmount", () => {
  beforeEach(() => localStorage.clear());
  afterEach(cleanup);

  it("turns a percentage into dollars that follow the price", () => {
    const ui = (price: number) => (
      <SettingsProvider>
        <DownPaymentAmount price={price} />
      </SettingsProvider>
    );
    const { rerender } = render(ui(18224.29));
    const input = screen.getByLabelText("Abono inicial") as HTMLInputElement;
    expect(input.value).toBe("7,289.72");
    fireEvent.click(screen.getByRole("button", { name: "30%" }));
    expect(input.value).toBe("5,467.29");
    rerender(ui(10000));
    expect(input.value).toBe("3,000");
    fireEvent.change(input, { target: { value: "2500.5" } });
    expect(input.value).toBe("2500.5"); // untouched while typing
    fireEvent.blur(input);
    expect(input.value).toBe("2,500.50");
    rerender(ui(20000));
    expect(input.value).toBe("2,500.50");
    expect(screen.queryByRole("button", { name: "$" })).toBeNull();
  });
});

describe("settings", () => {
  afterEach(cleanup);
  it("remembers the language", () => {
    const Toggle = () => {
      const { lang, setLang } = useSettings();
      return <button onClick={() => setLang("en")}>{lang}</button>;
    };
    render(
      <SettingsProvider>
        <Toggle />
      </SettingsProvider>,
    );
    fireEvent.click(screen.getByRole("button"));
    expect(screen.getByRole("button").textContent).toBe("en");
    expect(document.documentElement.lang).toBe("en");
    expect(localStorage.getItem("lang")).toBe('"en"');
  });
});
