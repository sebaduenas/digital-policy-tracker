import type { Metadata } from "next";
import Link from "next/link";
import { ProyectosClient } from "@/components/tramitacion/ProyectosClient";
import { ETAPAS, fechaLarga, hoyEnSantiago } from "@/lib/plazos";
import { getProyectos } from "@/lib/tramitacion";

export const metadata: Metadata = {
  title: "Seguimiento de proyectos",
  description:
    "Etapa, último movimiento y tiempo en trámite de los proyectos de ley sobre tecnología en América Latina.",
};

export default async function ProyectosPage() {
  const proyectos = await getProyectos();
  const fechas = proyectos.map((p) => p.verificado).sort();
  const primera = fechas[0];
  const ultima = fechas.at(-1);

  return (
    <div className="container max-w-4xl py-10">
      <header className="mb-8">
        <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight">
          Seguimiento de proyectos
        </h1>
        <p className="mt-3 max-w-2xl leading-relaxed text-fg-muted">
          En qué etapa va cada proyecto de ley, cuál fue su último movimiento y
          cuánto tiempo lleva en el Congreso.
        </p>
        {ultima && (
          <p className="mt-2 max-w-2xl text-sm text-fg-muted">
            {primera === ultima
              ? `Datos verificados el ${fechaLarga(ultima)}.`
              : `Datos verificados entre el ${fechaLarga(primera)} y el ${fechaLarga(ultima)}.`}{" "}
            Lo que haya pasado después puede no estar aquí.
          </p>
        )}
      </header>

      <ProyectosClient proyectos={proyectos} hoyInicial={hoyEnSantiago()} />

      <section className="mt-16 border-t border-border pt-8 text-sm leading-relaxed text-fg-muted">
        <h2 className="mb-3 text-lg font-semibold tracking-tight text-fg">
          Etapas comparables entre países
        </h2>
        <p className="mb-3 max-w-2xl">
          Cada Congreso nombra sus trámites a su manera. Aquí se muestra ese nombre
          local junto a una etapa común:
        </p>
        <ul className="list-disc space-y-1.5 pl-5">
          {Object.values(ETAPAS).map((e) => (
            <li key={e.label}>
              <strong className="text-fg">{e.label}:</strong> {e.descripcion}
            </li>
          ))}
        </ul>
        <p className="mt-4 max-w-2xl">
          Se marcan los proyectos con más de 24 meses sin movimiento, el mismo plazo
          que usa la{" "}
          <Link href="/metodologia" className="text-accent hover:underline">
            metodología
          </Link>{" "}
          para incluirlos. Los tratados pendientes de ratificación no entran en esta
          lista.
        </p>
      </section>
    </div>
  );
}
