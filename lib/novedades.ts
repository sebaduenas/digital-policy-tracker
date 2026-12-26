import cambiosJson from "@/content/cambios.json";
import revisionesJson from "@/content/revisiones.json";
import { loadRegulations } from "@/lib/content";
import { COUNTRIES, type CountryCode } from "@/lib/taxonomy";

export interface Cambio {
  campo: string;
  antes: string;
  ahora: string;
}

export interface EntradaCambios {
  fecha: string;
  cambios: Cambio[];
}

export interface Revision {
  fecha: string;
  fichas: number;
  oficial: number;
  secundaria: number;
  noConfirmadas: number;
  sinRevisar: number;
  /** Fichas revisadas en las que quedó algún dato por confirmar. */
  conDatosPendientes: number;
}

export interface Novedad {
  slug: string;
  id: string;
  titulo: string;
  resumen: string;
  pais: CountryCode;
  fecha: string;
  tipo: "nueva" | "actualizada";
  version: string;
  cambios: Cambio[];
}

/** Primera carga del catálogo: se resume en una línea, sin listar cada ficha. */
export const CARGA_INICIAL = { desde: "2026-05-22", hasta: "2026-06-03" };

/** Cambios del sitio, no de las fichas. */
export const CAMBIOS_SITIO: { fecha: string; texto: string }[] = [
  {
    fecha: "2026-12-26",
    texto:
      "Comparador por pregunta en protección de datos: 12 preguntas en 20 países, con artículo, cita, enlace a la norma y descarga en CSV.",
  },
  {
    fecha: "2026-12-26",
    texto:
      "Calendario de vigencias con descarga y suscripción, y seguimiento de proyectos de ley con su etapa y último movimiento.",
  },
  {
    fecha: "2026-12-26",
    texto:
      "Catálogo con filtro por rango de años y orden por fecha completa de publicación.",
  },
  {
    fecha: "2026-12-26",
    texto:
      "Cita académica corregida: distingue la ficha de la norma e indica la fecha de consulta.",
  },
  {
    fecha: "2026-12-26",
    texto:
      "Textos oficiales releídos en la fuente: 25 recuperados y 25 con sus tildes y eñes corregidas. Los 58 que no contenían la norma se retiraron y esas fichas conservan el enlace oficial.",
  },
  {
    fecha: "2026-12-26",
    texto:
      "Página de novedades, canal RSS, fuentes oficiales de los 20 países y metodología actualizada.",
  },
];

const cambios = cambiosJson as Record<string, EntradaCambios[]>;
const revisiones = revisionesJson as Partial<Record<CountryCode, Revision>>;

export function getCambios(slug: string): EntradaCambios[] {
  return cambios[slug] ?? [];
}

export function getRevision(country: CountryCode): Revision | undefined {
  return revisiones[country];
}

/** Hay países con su revisión publicada: la metodología la menciona solo entonces. */
export function hayRevisiones(): boolean {
  return Object.keys(revisiones).length > 0;
}

export async function getNovedades(): Promise<{
  porFecha: { fecha: string; items: Novedad[] }[];
  cargaInicial: number;
}> {
  const all = await loadRegulations();
  const items: Novedad[] = [];
  let cargaInicial = 0;

  for (const r of all) {
    const fecha = r.lastUpdated.slice(0, 10);
    if (fecha <= CARGA_INICIAL.hasta) {
      cargaInicial += 1;
      continue;
    }
    items.push({
      slug: r.slug,
      id: r.id,
      titulo: r.shortTitle,
      resumen: r.summary,
      pais: r.country as CountryCode,
      fecha,
      tipo: r.version === "1.0.0" ? "nueva" : "actualizada",
      version: r.version,
      cambios: getCambios(r.slug).find((c) => c.fecha === fecha)?.cambios ?? [],
    });
  }

  const fechas = new Map<string, Novedad[]>();
  for (const n of items) {
    const lista = fechas.get(n.fecha);
    if (lista) lista.push(n);
    else fechas.set(n.fecha, [n]);
  }

  const porFecha = [...fechas.entries()]
    .sort(([a], [b]) => b.localeCompare(a))
    .map(([fecha, lista]) => ({
      fecha,
      items: lista.sort(
        (a, b) =>
          COUNTRIES[a.pais].name.localeCompare(COUNTRIES[b.pais].name, "es") ||
          a.tipo.localeCompare(b.tipo) * -1 ||
          a.titulo.localeCompare(b.titulo, "es"),
      ),
    }));

  return { porFecha, cargaInicial };
}
