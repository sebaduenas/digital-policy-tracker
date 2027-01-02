import type { Metadata } from "next";
import Link from "next/link";
import { CalendarioClient } from "@/components/vigencias/CalendarioClient";
import { SITE } from "@/lib/ics";
import { fechaLarga, hoyEnSantiago, TIPOS_EVENTO } from "@/lib/plazos";
import { getEventos } from "@/lib/vigencias";

export const metadata: Metadata = {
  title: "Calendario de vigencias",
  description:
    "Qué normas tecnológicas de América Latina empiezan a regir y cuándo, con su artículo, su fuente y descarga al calendario.",
  alternates: { types: { "text/calendar": "/calendario/vigencias.ics" } },
};

export default async function CalendarioPage() {
  const eventos = await getEventos();
  const verificadas = eventos.map((e) => e.verificado).sort();
  const primera = verificadas[0];
  const ultima = verificadas.at(-1);

  return (
    <div className="container max-w-4xl py-10">
      <header className="mb-8">
        <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight">
          Calendario de vigencias
        </h1>
        <p className="mt-3 max-w-2xl leading-relaxed text-fg-muted">
          Qué norma empieza a regir y cuándo, con el artículo o la fuente que fija
          cada fecha.
        </p>
        {ultima && (
          <p className="mt-2 max-w-2xl text-sm text-fg-muted">
            {primera === ultima
              ? `Fechas verificadas el ${fechaLarga(ultima)}.`
              : `Fechas verificadas entre el ${fechaLarga(primera)} y el ${fechaLarga(ultima)}; cada una indica la suya.`}{" "}
            Los cambios posteriores pueden no estar aquí.
          </p>
        )}
      </header>

      <CalendarioClient eventos={eventos} hoyInicial={hoyEnSantiago()} sitio={SITE} />

      <section className="mt-16 border-t border-border pt-8 text-sm leading-relaxed text-fg-muted">
        <h2 className="mb-3 text-lg font-semibold tracking-tight text-fg">
          Criterios del calendario
        </h2>
        <ul className="list-disc space-y-1.5 pl-5">
          {Object.values(TIPOS_EVENTO).map((t) => (
            <li key={t.label}>
              <strong className="text-fg">{t.label}:</strong> {t.descripcion}
            </li>
          ))}
          <li>
            <strong className="text-fg">Fecha calculada:</strong> la norma fija un
            plazo, por ejemplo 180 días desde su publicación, y la fecha es nuestra
            suma. El cómputo oficial puede variar.
          </li>
          <li>
            <strong className="text-fg">Fuente secundaria:</strong> la fecha viene de
            prensa o de un estudio jurídico y falta confirmarla en una publicación
            oficial.
          </li>
          <li>
            Los días de entrada en vigencia salen de cada ficha del{" "}
            <Link href="/regulaciones" className="text-accent hover:underline">
              catálogo
            </Link>
            . Antes de decidir con una fecha, revisa la fuente enlazada.
          </li>
        </ul>
      </section>
    </div>
  );
}
