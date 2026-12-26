import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { PreguntaClient } from "@/components/comparador/PreguntaClient";
import { agruparPorPais, fechaCorta } from "@/lib/comparador";
import { getMateria, getPregunta, MATERIAS_COMPARADAS } from "@/lib/comparador-datos";

export const dynamicParams = false;

interface PageProps {
  params: Promise<{ materia: string; pregunta: string }>;
}

export function generateStaticParams() {
  return MATERIAS_COMPARADAS.flatMap((materia) =>
    getMateria(materia)!.libro.preguntas.map((p) => ({ materia, pregunta: p.id })),
  );
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { materia, pregunta } = await params;
  const x = getPregunta(materia, pregunta);
  if (!x) return {};
  const title = `${x.pregunta.titulo} en 20 países`;
  const description = `${x.pregunta.pregunta} ${x.pregunta.resumen}`;
  return {
    title,
    description,
    alternates: { canonical: `/comparar/${materia}/${pregunta}` },
    openGraph: { title, description },
  };
}

export default async function PreguntaPage({ params }: PageProps) {
  const { materia, pregunta } = await params;
  const x = getPregunta(materia, pregunta);
  if (!x) notFound();
  const { m, pregunta: p, respuestas } = x;

  return (
    <div className="container py-8">
      <header className="mb-8">
        <p className="text-sm">
          <Link href={`/comparar/${materia}`} className="hover:underline">
            Comparador por pregunta: {m.libro.nombre.toLowerCase()}
          </Link>
        </p>
        <h1 className="mt-2 text-3xl sm:text-4xl font-semibold tracking-tight">
          {p.titulo}
        </h1>
      </header>

      <PreguntaClient
        key={p.id}
        materia={materia}
        pregunta={p}
        preguntas={m.libro.preguntas.map(({ id, titulo }) => ({ id, titulo }))}
        filas={agruparPorPais(respuestas)}
        fichas={m.fichas}
      />

      <section className="mt-14 border-t border-border pt-8 text-sm leading-relaxed lg:pl-[18rem]">
        <h2 className="text-lg font-semibold tracking-tight">Cómo se codificó</h2>
        <p className="mt-2 max-w-2xl">{p.definicion}</p>
        <ul className="mt-3 max-w-2xl list-disc space-y-1.5 pl-5 text-fg-muted">
          {p.casosDificiles.map((c) => (
            <li key={c}>{c}</li>
          ))}
        </ul>
        <p className="mt-4 max-w-2xl text-fg-muted">
          Datos consultados hasta el {fechaCorta(m.libro.fechaCorte)}. Antes de decidir con
          una respuesta, lee el artículo enlazado.{" "}
          <Link href={`/comparar/${materia}#metodo`} className="text-accent hover:underline">
            Reglas comunes y control de calidad
          </Link>
          .
        </p>
      </section>
    </div>
  );
}
