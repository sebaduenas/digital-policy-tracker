import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Download } from "lucide-react";
import { fechaCorta, RESULTADOS } from "@/lib/comparador";
import { getMateria, MATERIAS_COMPARADAS } from "@/lib/comparador-datos";

export const dynamicParams = false;

interface PageProps {
  params: Promise<{ materia: string }>;
}

export function generateStaticParams() {
  return MATERIAS_COMPARADAS.map((materia) => ({ materia }));
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { materia } = await params;
  const m = getMateria(materia);
  if (!m) return {};
  const title = `${m.libro.nombre}: comparador por pregunta`;
  const description = `${m.libro.preguntas.length} preguntas respondidas en 20 países de América Latina y el Caribe, con artículo, cita y enlace a la norma.`;
  return {
    title,
    description,
    alternates: { canonical: `/comparar/${materia}` },
    openGraph: { title, description },
  };
}

export default async function MateriaPage({ params }: PageProps) {
  const { materia } = await params;
  const m = getMateria(materia);
  if (!m) notFound();
  const { libro, calidad } = m;

  return (
    <div className="container max-w-4xl py-10">
      <header className="mb-10">
        <p className="text-sm">
          <Link href="/comparar" className="hover:underline">
            Comparador
          </Link>
        </p>
        <h1 className="mt-2 text-3xl sm:text-4xl font-semibold tracking-tight">
          {libro.nombre}, pregunta por pregunta
        </h1>
        <p className="mt-3 max-w-2xl leading-relaxed text-fg-muted">
          {libro.preguntas.length} preguntas en 20 países. Cada dato lleva su
          artículo, una cita y el enlace a la norma, y se distingue lo que la norma no
          regula de lo que no se pudo verificar. Datos consultados hasta el{" "}
          {fechaCorta(libro.fechaCorte)}.
        </p>
        <a
          href={`/comparar/${materia}/csv/todas.csv`}
          download
          className="btn-pill btn-outline mt-5"
        >
          <Download className="h-4 w-4" aria-hidden />
          Descargar todo en CSV
        </a>
      </header>

      <ul className="divide-y divide-border border-y border-border">
        {libro.preguntas.map((p) => (
          <li key={p.id} className="py-5">
            <h2 className="text-lg font-semibold tracking-tight">
              <Link
                href={`/comparar/${materia}/${p.id}`}
                className="text-fg hover:text-accent"
              >
                {p.titulo}
              </Link>
            </h2>
            <p className="mt-1 max-w-2xl text-[0.95rem] leading-relaxed text-fg-muted">
              {p.resumen}
            </p>
          </li>
        ))}
      </ul>

      <section id="metodo" className="mt-16 scroll-mt-24 text-sm leading-relaxed">
        <h2 className="text-xl font-semibold tracking-tight">Reglas comunes</h2>
        <ul className="mt-3 max-w-2xl list-disc space-y-1.5 pl-5">
          <li>
            <strong>A quién se mira:</strong> {libro.sujeto}
          </li>
          {libro.reglasComunes.map((r) => (
            <li key={r}>{r}</li>
          ))}
          {Object.values(RESULTADOS).map((r) => (
            <li key={r.titulo}>
              <strong>{r.titulo}:</strong> {r.definicion}
            </li>
          ))}
        </ul>

        <h2 className="mt-10 text-xl font-semibold tracking-tight">Control de calidad</h2>
        <div className="mt-3 max-w-2xl space-y-3">
          {calidad.parrafos.map((t) => (
            <p key={t}>{t}</p>
          ))}
        </div>

        <h2 className="mt-10 text-xl font-semibold tracking-tight">Vacíos conocidos</h2>
        <ul className="mt-3 max-w-2xl list-disc space-y-1.5 pl-5">
          {calidad.vacios.map((t) => (
            <li key={t}>{t}</li>
          ))}
        </ul>

        <h2 className="mt-10 text-xl font-semibold tracking-tight">Preguntas que quedaron fuera</h2>
        <ul className="mt-3 max-w-2xl list-disc space-y-1.5 pl-5">
          {libro.fuera.map((f) => (
            <li key={f.tema}>
              <strong>{f.tema}:</strong> {f.motivo}
            </li>
          ))}
        </ul>

        <p className="mt-10 max-w-2xl text-fg-muted">
          Versión {libro.version} de las reglas. Licencia CC BY 4.0: puedes reutilizar los
          datos si citas la fuente. Esto no es asesoría legal.
        </p>
      </section>
    </div>
  );
}
