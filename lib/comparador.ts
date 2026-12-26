/**
 * Tipos y formato del comparador por pregunta. No lee archivos: lo usan
 * servidor y navegador. Ver content/comparador/README.md.
 */
import type { CountryCode } from "@/lib/taxonomy";

export type Regimen = "hoy" | "futuro";
export type Resultado = "dato" | "no-regula" | "sin-norma" | "no-verificado";
export type Alcance = "general" | "sectorial" | "sector-publico";
export type TipoPregunta = "categoria" | "plazo" | "multa" | "numero";
export type Orden = "asc" | "desc" | "pais";

export interface Pregunta {
  id: string;
  titulo: string;
  pregunta: string;
  resumen: string;
  tipo: TipoPregunta;
  unidadOrden?: string;
  ordenInicial?: "asc" | "desc";
  /** El valor ya dice si la regla es parcial: no se agrupa aparte. */
  alcanceEnValor?: boolean;
  definicion: string;
  valores: { id: string; etiqueta: string }[];
  casosDificiles: string[];
}

export interface LibroCodigos {
  materia: string;
  nombre: string;
  version: string;
  fechaCorte: string;
  sujeto: string;
  preguntas: Pregunta[];
  fuera: { tema: string; motivo: string }[];
  reglasComunes: string[];
}

export interface Calidad {
  parrafos: string[];
  vacios: string[];
}

export interface Multa {
  cantidad?: number | null;
  unidad?: string | null;
  porcentaje?: number | null;
  base?: string | null;
  formula?: string | null;
  usd?: number | null;
  valorUnidad?: {
    valor: number;
    moneda: string;
    periodo: string;
    url: string;
  } | null;
  montoLocal?: number | null;
  moneda?: string | null;
  cambio?: { porUSD: number; fecha: string; fuente: string; url: string } | null;
  sinConversion?: string | null;
}

export interface Respuesta {
  pais: CountryCode;
  regimen: Regimen;
  pregunta: string;
  resultado: Resultado;
  valor?: string;
  cantidad?: number;
  unidad?: string;
  texto: string;
  detalle?: string;
  alcance?: Alcance;
  norma?: string;
  articulo?: string;
  cita?: string;
  idioma?: string;
  url?: string;
  fuenteTipo?: "oficial" | "secundaria";
  rigeDesde?: string;
  nota?: string;
  multa?: Multa;
  orden?: number;
  consultado: string;
  lecturas: number;
}

/** Lo que un país responde hoy y, si ya aprobó otra ley, lo que vendrá. */
export interface FilaPais {
  pais: CountryCode;
  hoy: Respuesta;
  futuro?: Respuesta;
}

export const RESULTADOS: Record<
  Exclude<Resultado, "dato">,
  { titulo: string; corto: string; definicion: string }
> = {
  "no-regula": {
    titulo: "La norma no lo regula",
    corto: "No lo regula",
    definicion:
      "Se leyó la ley de datos y su reglamento, y no fijan una regla sobre esto.",
  },
  "sin-norma": {
    titulo: "Sin ley general",
    corto: "Sin norma",
    definicion:
      "El país no tiene ley general y sus reglas parciales no tratan el tema.",
  },
  "no-verificado": {
    titulo: "No verificado",
    corto: "No verificado",
    definicion:
      "Falta leer la fuente que resolvería la pregunta. No significa que no exista una regla.",
  },
};

export const ALCANCES: Record<Alcance, string> = {
  general: "Rige para privados de cualquier sector",
  sectorial: "Solo para un sector",
  "sector-publico": "Solo para el sector público",
};

const MES_CORTO = [
  "ene", "feb", "mar", "abr", "may", "jun",
  "jul", "ago", "sept", "oct", "nov", "dic",
];

/** "2027-10-15" -> "15-oct-2027" */
export function fechaCorta(fecha: string): string {
  const [y, m, d] = fecha.split("-").map(Number);
  return `${d}-${MES_CORTO[m - 1]}-${y}`;
}

export function diaAnterior(fecha: string): string {
  return new Date(Date.parse(`${fecha}T00:00:00Z`) - 86_400_000)
    .toISOString()
    .slice(0, 10);
}

/** 1234567.5 -> "1.234.567,5", igual en servidor y navegador. */
export function numero(n: number, decimales = 0): string {
  const [ent, dec] = n.toFixed(decimales).split(".");
  const miles = ent.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const limpio = dec?.replace(/0+$/, "");
  return limpio ? `${miles},${limpio}` : miles;
}

export const usd = (n: number) => `US$\u00a0${numero(n)}`;

export function agruparPorPais(respuestas: Respuesta[]): FilaPais[] {
  const filas: FilaPais[] = [];
  for (const r of respuestas) {
    if (r.regimen !== "hoy") continue;
    filas.push({
      pais: r.pais,
      hoy: r,
      futuro: respuestas.find((x) => x.pais === r.pais && x.regimen === "futuro"),
    });
  }
  return filas;
}

const COLUMNAS: [string, (r: Respuesta, ctx: ContextoCsv) => unknown][] = [
  ["codigo_pais", (r) => r.pais],
  ["pais", (r, c) => c.nombrePais(r.pais)],
  ["pregunta_id", (r) => r.pregunta],
  ["pregunta", (r, c) => c.preguntas.get(r.pregunta)?.pregunta],
  ["regimen", (r) => r.regimen],
  ["rige_desde", (r) => r.rigeDesde],
  ["resultado", (r) => r.resultado],
  ["valor", (r) => r.valor],
  ["respuesta", (r) => r.texto],
  ["cantidad", (r) => r.cantidad ?? r.multa?.cantidad],
  ["unidad", (r) => r.unidad ?? r.multa?.unidad],
  ["porcentaje", (r) => r.multa?.porcentaje],
  ["monto_moneda_local", (r) => r.multa?.montoLocal],
  ["moneda_local", (r) => r.multa?.moneda],
  ["monto_usd", (r) => r.multa?.usd],
  ["moneda_local_por_usd", (r) => r.multa?.cambio?.porUSD],
  ["fecha_tipo_cambio", (r) => r.multa?.cambio?.fecha],
  ["fuente_tipo_cambio", (r) => r.multa?.cambio?.fuente],
  ["alcance", (r) => r.alcance],
  ["orden", (r) => r.orden],
  ["unidad_orden", (r, c) => (r.orden == null ? "" : c.preguntas.get(r.pregunta)?.unidadOrden)],
  ["detalle", (r) => r.detalle],
  ["norma", (r) => r.norma],
  ["articulo", (r) => r.articulo],
  ["cita", (r) => r.cita],
  ["url", (r) => r.url],
  ["tipo_fuente", (r) => r.fuenteTipo],
  ["nota", (r) => r.nota],
  ["consultado", (r) => r.consultado],
  ["lecturas", (r) => r.lecturas],
];

interface ContextoCsv {
  nombrePais: (c: CountryCode) => string;
  preguntas: Map<string, Pregunta>;
}

export function respuestasCSV(respuestas: Respuesta[], ctx: ContextoCsv): string {
  const celda = (v: unknown) => {
    const s = v == null ? "" : String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const lineas = [
    COLUMNAS.map(([k]) => k).join(","),
    ...respuestas.map((r) => COLUMNAS.map(([, f]) => celda(f(r, ctx))).join(",")),
  ];
  // La marca inicial hace que Excel lea bien las tildes.
  return `\uFEFF${lineas.join("\r\n")}\r\n`;
}
