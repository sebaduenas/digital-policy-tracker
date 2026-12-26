import calidadPdp from "@/content/comparador/pdp/calidad.json";
import datosPdp from "@/content/comparador/pdp/datos.json";
import fichasPdp from "@/content/comparador/pdp/fichas.json";
import preguntasPdp from "@/content/comparador/pdp/preguntas.json";
import type {
  Calidad,
  LibroCodigos,
  Pregunta,
  Regimen,
  Respuesta,
} from "@/lib/comparador";
import type { CountryCode } from "@/lib/taxonomy";

export type FichasPorPais = Partial<
  Record<CountryCode, Partial<Record<Regimen, string>>>
>;

export interface MateriaComparada {
  libro: LibroCodigos;
  respuestas: Respuesta[];
  fichas: FichasPorPais;
  calidad: Calidad;
}

/** Una entrada por carpeta de content/comparador. */
const MATERIAS: Record<string, MateriaComparada> = {
  pdp: {
    libro: preguntasPdp as unknown as LibroCodigos,
    respuestas: datosPdp as unknown as Respuesta[],
    fichas: fichasPdp as FichasPorPais,
    calidad: calidadPdp,
  },
};

export const MATERIAS_COMPARADAS = Object.keys(MATERIAS);

export function getMateria(materia: string): MateriaComparada | undefined {
  return Object.hasOwn(MATERIAS, materia) ? MATERIAS[materia] : undefined;
}

export function getPregunta(
  materia: string,
  id: string,
): { m: MateriaComparada; pregunta: Pregunta; respuestas: Respuesta[] } | undefined {
  const m = getMateria(materia);
  const pregunta = m?.libro.preguntas.find((p) => p.id === id);
  if (!m || !pregunta) return undefined;
  return { m, pregunta, respuestas: m.respuestas.filter((r) => r.pregunta === id) };
}
