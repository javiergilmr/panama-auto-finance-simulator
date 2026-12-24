import type { ReactNode } from "react";
import { useT } from "../hooks/useSettings";

// Drawn shapes instead of photos: the catalog gives no model year, so a photo could not be
// matched to the listing with confidence, and drawings need no network or image rights.
type Body = { label: [string, string]; wheels: [number, number]; wheel?: number; body: ReactNode };

const BODIES: Record<string, Body> = {
  sedan: {
    label: ["Sedán", "Sedan"],
    wheels: [62, 180],
    body: (
      <>
        <path d="M10 74V62q0-8 12-10l40-6 22-20q5-5 14-5h50q9 0 15 6l20 20 36 6q9 2 9 12v9z" />
        <Windows paths={["M70 46l17-17h27v17z", "M120 29h31q5 0 9 4l15 13h-55z"]} />
      </>
    ),
  },
  hatchback: {
    label: ["Hatchback", "Hatchback"],
    wheels: [60, 178],
    body: (
      <>
        <path d="M12 74V52q0-8 10-12l38-14q6-2 14-2h66q10 0 16 6l24 22 34 6q10 2 10 10v12z" />
        <Windows paths={["M60 31l18-3v18H34z", "M84 28h52q5 0 9 4l18 14H84z"]} />
      </>
    ),
  },
  suv: {
    // Raised body, bigger wheels, a distinct hood and roof rails keep it from reading as a van.
    label: ["SUV", "SUV"],
    wheels: [62, 176],
    wheel: 18,
    body: (
      <>
        <rect x="52" y="12" width="84" height="3" rx="1.5" />
        <path d="M22 64V34Q22 22 34 20L46 18H138Q146 18 152 24L168 42L206 46Q218 48 218 58V64z" />
        <Windows paths={["M32 28L46 24H78V42H30z", "M84 24H136Q141 24 144 28L158 42H84z"]} />
      </>
    ),
  },
  pickup: {
    label: ["Pickup", "Pickup"],
    wheels: [56, 180],
    body: (
      <>
        <path d="M10 74V50h82V30q0-6 7-6h50q9 0 15 6l20 20 34 4q10 2 10 10v10z" />
        <path d="M16 57h72" stroke="var(--color-raised)" strokeWidth="3" />
        <Windows paths={["M99 30h48q5 0 9 4l16 12H99z"]} />
      </>
    ),
  },
  mpv: {
    label: ["MPV", "MPV"],
    wheels: [60, 178],
    body: (
      <>
        <path d="M14 76V42Q14 29 28 25L52 18Q56 14 66 14H150Q160 14 166 20L186 40L214 46Q224 48 224 60V76z" />
        <Windows paths={["M56 21H86V40H32z", "M91 21H121V40H91z", "M126 21H150Q156 21 160 25L174 40H126z"]} />
      </>
    ),
  },
};

function Windows({ paths }: { paths: string[] }) {
  return (
    <>
      {paths.map((d) => (
        <path key={d} d={d} fill="var(--color-raised)" />
      ))}
    </>
  );
}

export function VehicleSilhouette({ type }: { type: string | null }) {
  const t = useT();
  const shape = type ? BODIES[type] : undefined;
  if (!shape) return null; // an unknown type is shown as unknown, never guessed
  return (
    <figure className="m-0" data-testid="vehicle-silhouette">
      <svg
        viewBox="0 0 240 100"
        role="img"
        aria-label={t(`Ilustración de un ${shape.label[0]}`, `Illustration of a ${shape.label[1]}`)}
        className="aspect-[16/8] w-full rounded-lg border border-line bg-raised text-primary-ink/75"
        fill="currentColor"
      >
        <rect x="14" y="88" width="212" height="2" rx="1" opacity="0.25" />
        {shape.body}
        {shape.wheels.map((x) => (
          <g key={x}>
            <circle cx={x} cy="76" r={shape.wheel ?? 16} stroke="var(--color-raised)" strokeWidth="5" />
            <circle cx={x} cy="76" r={Math.round((shape.wheel ?? 16) * 0.375)} fill="var(--color-raised)" />
          </g>
        ))}
      </svg>
      <figcaption className="mt-1.5 text-xs text-muted">
        {t("Ilustración genérica del tipo de auto.", "Generic illustration of the body type.")}
      </figcaption>
    </figure>
  );
}
