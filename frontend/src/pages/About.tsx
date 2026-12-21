import { ExternalLink } from "lucide-react";
import type { ReactNode } from "react";
import { Card, PageTitle } from "../components/ui";
import { useT } from "../hooks/useSettings";

const PROFILE = "https://github.com/javiergilmr";
const REPOSITORY = "https://github.com/javiergilmr/panama-auto-finance-simulator";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Card className="grid gap-3">
      <h2 className="text-lg font-semibold">{title}</h2>
      {children}
    </Card>
  );
}

function OutLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="inline-flex items-center gap-1.5 font-medium text-primary-ink hover:underline"
    >
      {children}
      <ExternalLink className="size-4" aria-hidden />
    </a>
  );
}

export default function About() {
  const t = useT();
  const skills = [
    [
      t("Datos", "Data"),
      t(
        "Un pipeline diario que normaliza, valida y carga el catálogo, y guarda cada cambio de precio.",
        "A daily pipeline that normalizes, validates and loads the catalog, and records every price change.",
      ),
    ],
    [
      t("Finanzas", "Finance"),
      t(
        "Cálculos de préstamos exactos al centavo, verificados con pruebas automáticas.",
        "Loan calculations exact to the cent, checked by automated tests.",
      ),
    ],
    [
      t("Producto", "Product"),
      t(
        "Una interfaz en español e inglés, en modo claro y oscuro, que funciona en el celular.",
        "An interface in Spanish and English, in light and dark mode, that works on a phone.",
      ),
    ],
    [
      t("Ingeniería", "Engineering"),
      t(
        "API con FastAPI, base de datos PostgreSQL, React, Docker y despliegue continuo.",
        "A FastAPI service, a PostgreSQL database, React, Docker and continuous delivery.",
      ),
    ],
  ];
  return (
    <>
      <PageTitle title={t("Acerca de", "About")}>
        {t(
          "Quién hizo este simulador y por qué.",
          "Who built this simulator and why.",
        )}
      </PageTitle>
      <div className="grid max-w-3xl gap-5">
        <Section title={t("Quién soy", "Who I am")}>
          <p>
            {t(
              "Soy Javier Gil, especialista en datos y analítica en Ciudad de Panamá. Trabajo convirtiendo datos en información útil para tomar decisiones.",
              "I am Javier Gil, a data and analytics specialist in Panama City. I work on turning data into information that helps people decide.",
            )}
          </p>
          <OutLink href={PROFILE}>{t("Mi perfil en GitHub", "My GitHub profile")}</OutLink>
        </Section>

        <Section title={t("Por qué lo hice", "Why I built it")}>
          <p>
            {t(
              "La idea nació al usar las herramientas en línea de Banco General para financiar un auto. Vi oportunidades de mejora: comparar todos los autos con las mismas condiciones, ver de una vez cuáles caben en un presupuesto y entender cuánto se paga en intereses.",
              "The idea came from using Banco General's online tools to finance a car. I saw room for improvement: comparing every car under the same conditions, seeing at once which ones fit a budget, and understanding how much goes to interest.",
            )}
          </p>
          <p>
            {t(
              "Este simulador es mi propuesta de cómo podría ser esa experiencia. Es un proyecto personal e independiente: no tiene ninguna afiliación con Banco General.",
              "This simulator is my take on what that experience could be. It is a personal, independent project with no affiliation with Banco General.",
            )}
          </p>
        </Section>

        <Section title={t("Qué muestra", "What it shows")}>
          <dl className="grid gap-3 sm:grid-cols-2">
            {skills.map(([title, text]) => (
              <div key={title}>
                <dt className="font-semibold">{title}</dt>
                <dd className="mt-1 text-sm text-muted">{text}</dd>
              </div>
            ))}
          </dl>
          <OutLink href={REPOSITORY}>{t("Ver el código", "See the code")}</OutLink>
        </Section>

        <Section title={t("Sobre los datos", "About the data")}>
          <p>
            {t(
              "Todos los autos, marcas, concesionarios y precios son ficticios. Un mercado simulado publica un catálogo nuevo cada día, con cambios de precio, lanzamientos y retiros, para que el simulador funcione como lo haría con datos reales.",
              "Every car, brand, dealership and price is fictional. A simulated market publishes a new catalog every day, with price changes, launches and withdrawals, so the simulator behaves as it would with real data.",
            )}
          </p>
          <p className="text-sm text-muted">
            {t(
              "Las tasas, los seguros y los resultados son referenciales; no son una cotización ni una oferta de crédito.",
              "Rates, insurance and results are estimates, not a quote or credit offer.",
            )}
          </p>
        </Section>
      </div>
    </>
  );
}
