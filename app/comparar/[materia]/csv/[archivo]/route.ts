import { respuestasCSV } from "@/lib/comparador";
import { getMateria, MATERIAS_COMPARADAS } from "@/lib/comparador-datos";
import { COUNTRIES } from "@/lib/taxonomy";

export const dynamic = "force-static";
export const dynamicParams = false;

const TODAS = "todas";

export function generateStaticParams() {
  return MATERIAS_COMPARADAS.flatMap((materia) =>
    [TODAS, ...getMateria(materia)!.libro.preguntas.map((p) => p.id)].map((id) => ({
      materia,
      archivo: `${id}.csv`,
    })),
  );
}

export async function GET(
  _req: Request,
  { params }: { params: Promise<{ materia: string; archivo: string }> },
) {
  const { materia, archivo } = await params;
  const m = getMateria(materia);
  const id = archivo.replace(/\.csv$/, "");
  if (!m || (id !== TODAS && !m.libro.preguntas.some((p) => p.id === id))) {
    return new Response("No encontrado", { status: 404 });
  }
  const respuestas = m.respuestas.filter((r) => id === TODAS || r.pregunta === id);
  const csv = respuestasCSV(respuestas, {
    nombrePais: (c) => COUNTRIES[c].name,
    preguntas: new Map(m.libro.preguntas.map((p) => [p.id, p])),
  });
  return new Response(csv, {
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": `attachment; filename="comparador-${materia}-${id}.csv"`,
    },
  });
}
