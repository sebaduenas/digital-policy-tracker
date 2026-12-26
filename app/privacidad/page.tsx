import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ANALYTICS_ON } from "@/components/Analytics";

export const metadata: Metadata = {
  title: "Privacidad",
  description: "Qué se mide al visitar Policy Tracker LATAM.",
};

export default function PrivacidadPage() {
  if (!ANALYTICS_ON) notFound();
  return (
    <div className="container py-10 max-w-3xl">
      <h1 className="font-display text-4xl font-semibold tracking-tight mb-8">
        Privacidad
      </h1>
      <article className="prose-ficha max-w-none">
        <p>
          El sitio mide visitas con Vercel Web Analytics, sin cookies y sin
          identificar a quien visita.
        </p>
        <h2>Qué se registra</h2>
        <p>
          Página visitada, sitio de procedencia, país, tipo de dispositivo,
          sistema operativo y navegador. Para no contar dos veces la misma
          visita, Vercel calcula un código a partir de la solicitud y lo
          descarta a las 24 horas.
        </p>
        <h2>Para qué se usa</h2>
        <p>
          Para saber qué países y materias se consultan más.
        </p>
        <h2>Qué queda en tu navegador</h2>
        <p>
          El idioma elegido y las fichas que agregas al comparador se guardan
          solo en tu navegador.
        </p>
      </article>
    </div>
  );
}
