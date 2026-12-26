import vigenciasJson from "@/content/vigencias.json";
import { loadRegulations } from "@/lib/content";
import type { Regulation } from "@/lib/schemas/regulation";
import type { Area, CountryCode } from "@/lib/taxonomy";
import {
  finDe,
  hoyEnSantiago,
  PRIMERA_REVISION,
  sumaMeses,
  type Evento,
  type FuenteTipo,
  type Precision,
  type TipoEvento,
} from "@/lib/plazos";

/** Ver content/README-vigencias-tramitacion.md. */
interface EntradaVigencia {
  slug: string;
  general?: {
    fecha: string;
    base?: string;
    fuente: string;
    fuenteTipo: FuenteTipo;
    verificado: string;
    calculada?: boolean;
    nota?: string;
  };
  hitos: {
    id: string;
    tipo: Exclude<TipoEvento, "vigencia">;
    fecha?: string;
    precision?: Precision;
    condicion?: string;
    que: string;
    base?: string;
    fuente: string;
    fuenteTipo: FuenteTipo;
    verificado: string;
    calculada?: boolean;
    nota?: string;
  }[];
  noConfirmado?: string;
}

const entradas = new Map(
  (vigenciasJson as unknown as EntradaVigencia[]).map((e) => [e.slug, e]),
);

/** Meses hacia atrás que muestra el calendario. */
const MESES_RECIENTES = 12;

function esNorma(r: Regulation) {
  return !r.normType.startsWith("proyecto") && r.status !== "derogado";
}

function eventosDe(r: Regulation, desde: string): Evento[] {
  const e = entradas.get(r.slug);
  const comun = {
    slug: r.slug,
    titulo: r.shortTitle,
    pais: r.country as CountryCode,
    materias: r.areas as Area[],
  };
  const hitos = (e?.hitos ?? []).map(
    (h): Evento => ({
      ...comun,
      ...h,
      id: `${r.id}-${h.id}`,
      precision: h.precision ?? "dia",
      sinConfirmar: e?.noConfirmado,
    }),
  );

  // Manda lo último que se verificó. Si la ficha es más nueva y trae otra fecha,
  // el artículo de aquí puede estar viejo y no se muestra.
  const revisada = r.lastUpdated.slice(0, 10);
  const deFicha = revisada >= PRIMERA_REVISION ? r.effectiveDate : undefined;
  const general =
    e?.general &&
    (!deFicha || e.general.fecha === deFicha || e.general.verificado > revisada)
      ? e.general
      : undefined;
  const fecha = general?.fecha ?? deFicha;
  const eventos: Evento[] = [];

  if (fecha) {
    // Si una etapa cae el mismo día, su descripción explica la entrada en vigencia.
    const i = hitos.findIndex((h) => h.tipo === "etapa" && h.fecha === fecha);
    const [detalle] = i >= 0 ? hitos.splice(i, 1) : [];
    eventos.push({
      ...comun,
      id: `${r.id}-vigencia`,
      tipo: "vigencia",
      fecha,
      precision: "dia",
      que: detalle?.que ?? "La norma empieza a regir",
      base: general?.base,
      fuente: general?.fuente ?? r.officialUrl,
      fuenteTipo: general?.fuenteTipo ?? "ficha",
      calculada: general?.calculada,
      nota: general?.nota,
      sinConfirmar: general ? e?.noConfirmado : undefined,
      verificado: general?.verificado ?? revisada,
    });
  }

  return [...eventos, ...hitos].filter(
    (x) => !x.fecha || finDe(x.fecha, x.precision) >= desde,
  );
}

const hasta = (e: Evento) => (e.fecha ? finDe(e.fecha, e.precision) : "9999");

let cache: Promise<Evento[]> | null = null;

/** Eventos de los últimos doce meses, los futuros y los que no tienen fecha. */
export function getEventos(): Promise<Evento[]> {
  cache ??= (async () => {
    const desde = sumaMeses(hoyEnSantiago(), -MESES_RECIENTES);
    const all = await loadRegulations();
    return all
      .filter(esNorma)
      .flatMap((r) => eventosDe(r, desde))
      .sort(
        (a, b) =>
          // Un mes o un año sin día van al final del período que cubren.
          hasta(a).localeCompare(hasta(b)) ||
          a.titulo.localeCompare(b.titulo, "es"),
      );
  })();
  return cache;
}
