/**
 * Tipos, etiquetas y cálculo de fechas del calendario de vigencias y del
 * seguimiento de proyectos. No lee archivos: lo usan servidor y navegador.
 */
import type { Area, CountryCode, NormType } from "@/lib/taxonomy";

export type Precision = "dia" | "mes" | "anio";
export type FuenteTipo = "oficial" | "secundaria" | "ficha";

export type TipoEvento = "vigencia" | "etapa" | "plazo" | "condicionada";

export const TIPOS_EVENTO: Record<
  TipoEvento,
  { label: string; tone: string; descripcion: string }
> = {
  vigencia: {
    label: "Entrada en vigencia",
    tone: "22 101 74",
    descripcion: "la norma completa empieza a regir.",
  },
  etapa: {
    label: "Etapa",
    tone: "29 78 216",
    descripcion: "una parte de la norma o una obligación empieza a aplicarse.",
  },
  plazo: {
    label: "Vence un plazo",
    tone: "180 83 9",
    descripcion:
      "termina el tiempo para adecuarse, informar o reglamentar, o acaba un régimen temporal.",
  },
  condicionada: {
    label: "Sin fecha fija",
    tone: "82 82 91",
    descripcion:
      "depende de un hecho que todavía no ocurre. No se estima una fecha.",
  },
};

export interface Evento {
  /** Estable entre versiones: identifica el evento en los archivos .ics. */
  id: string;
  slug: string;
  titulo: string;
  pais: CountryCode;
  materias: Area[];
  tipo: TipoEvento;
  fecha?: string;
  precision: Precision;
  condicion?: string;
  que: string;
  base?: string;
  fuente: string;
  fuenteTipo: FuenteTipo;
  calculada?: boolean;
  nota?: string;
  sinConfirmar?: string;
  verificado: string;
}

export type Etapa =
  | "sin-ingreso"
  | "ingreso"
  | "comision"
  | "informe"
  | "primera-aprobacion"
  | "aprobado"
  | "ley"
  | "archivado";

export const ETAPAS: Record<
  Etapa,
  { label: string; orden: number; concluido?: boolean; descripcion: string }
> = {
  "sin-ingreso": {
    label: "Sin ingreso formal",
    orden: 0,
    descripcion: "anteproyecto que todavía no entra al Congreso.",
  },
  ingreso: {
    label: "Ingresado",
    orden: 1,
    descripcion: "presentado, sin trabajo de comisión conocido.",
  },
  comision: {
    label: "En comisión",
    orden: 2,
    descripcion: "una comisión lo estudia y no ha terminado su informe.",
  },
  informe: {
    label: "Con informe",
    orden: 3,
    descripcion:
      "tiene informe, dictamen o ponencia y espera al pleno. Incluye los que la primera cámara solo aprobó en general.",
  },
  "primera-aprobacion": {
    label: "Aprobado una vez",
    orden: 4,
    descripcion:
      "lo despachó la primera cámara o, donde hay una sola, el pleno lo aprobó en su primera votación.",
  },
  aprobado: {
    label: "Aprobado por el Congreso",
    orden: 5,
    descripcion: "falta que se sancione, promulgue o publique.",
  },
  ley: {
    label: "Convertido en ley",
    orden: 6,
    concluido: true,
    descripcion: "terminó su tramitación y se publicó como ley.",
  },
  archivado: {
    label: "Archivado",
    orden: -1,
    concluido: true,
    descripcion: "se archivó, se rechazó, se retiró o caducó.",
  },
};

/** Etapas de un proyecto vivo, en el orden en que avanza. */
export const ETAPAS_ACTIVAS = (Object.keys(ETAPAS) as Etapa[]).filter(
  (e) => !ETAPAS[e].concluido && e !== "sin-ingreso",
);

export interface Hecho {
  fecha?: string;
  precision: Precision;
  que?: string;
  fuente?: string;
  fuenteTipo?: FuenteTipo;
  calculada?: boolean;
}

export interface Proyecto {
  slug: string;
  titulo: string;
  numero?: string;
  pais: CountryCode;
  materias: Area[];
  tipoNorma: NormType;
  etapa?: Etapa;
  etapaLocal: string;
  camara?: string;
  ingreso?: Hecho;
  movimiento?: Hecho;
  proximo?: Hecho;
  verificado: string;
  sinConfirmar?: string;
}

const MESES = [
  "enero", "febrero", "marzo", "abril", "mayo", "junio",
  "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
];

/** "2027-10-15" -> "15 de octubre de 2027"; respeta la precisión de la fuente. */
export function fechaLarga(fecha: string, precision: Precision = "dia"): string {
  const [y, m, d] = fecha.split("-").map(Number);
  if (precision === "anio") return `${y}`;
  if (precision === "mes") return `${MESES[m - 1]} de ${y}`;
  return `${d} de ${MESES[m - 1]} de ${y}`;
}

export function nombreMes(clave: string): string {
  const [y, m] = clave.split("-").map(Number);
  const mes = MESES[m - 1];
  return `${mes[0].toUpperCase()}${mes.slice(1)} de ${y}`;
}

/** Último día que cubre una fecha según su precisión. */
export function finDe(fecha: string, precision: Precision): string {
  const [y, m] = fecha.split("-").map(Number);
  if (precision === "anio") return `${y}-12-31`;
  if (precision === "mes") {
    const ultimo = new Date(Date.UTC(y, m, 0)).getUTCDate();
    return `${fecha.slice(0, 7)}-${String(ultimo).padStart(2, "0")}`;
  }
  return fecha;
}

export function sumaDias(fecha: string, dias: number): string {
  const t = Date.parse(`${fecha}T00:00:00Z`) + dias * 86_400_000;
  return new Date(t).toISOString().slice(0, 10);
}

/** Suma meses sin pasarse del último día: 31-ene + 1 mes = 28-feb. */
export function sumaMeses(fecha: string, meses: number): string {
  const [y, m, d] = fecha.split("-").map(Number);
  const total = y * 12 + (m - 1) + meses;
  const ny = Math.floor(total / 12);
  const nm = total - ny * 12;
  const ultimo = new Date(Date.UTC(ny, nm + 1, 0)).getUTCDate();
  return `${ny}-${String(nm + 1).padStart(2, "0")}-${String(Math.min(d, ultimo)).padStart(2, "0")}`;
}

export function diasEntre(desde: string, hasta: string): number {
  return Math.round(
    (Date.parse(`${hasta}T00:00:00Z`) - Date.parse(`${desde}T00:00:00Z`)) /
      86_400_000,
  );
}

/** Meses completos entre dos fechas. */
export function mesesEntre(desde: string, hasta: string): number {
  const [y1, m1, d1] = desde.split("-").map(Number);
  const [y2, m2, d2] = hasta.split("-").map(Number);
  return (y2 - y1) * 12 + (m2 - m1) - (d2 < d1 ? 1 : 0);
}

const plural = (n: number, uno: string, varios: string) =>
  `${n} ${n === 1 ? uno : varios}`;

/** Duración legible: "2 años y 7 meses", "5 meses", "12 días". */
export function duracion(desde: string, hasta: string): string {
  const meses = mesesEntre(desde, hasta);
  if (meses < 1) {
    return plural(Math.max(0, diasEntre(desde, hasta)), "día", "días");
  }
  const anios = Math.floor(meses / 12);
  const resto = meses % 12;
  if (!anios) return plural(resto, "mes", "meses");
  return resto
    ? `${plural(anios, "año", "años")} y ${plural(resto, "mes", "meses")}`
    : plural(anios, "año", "años");
}

/** Fecha de hoy en Chile, donde se mantiene el sitio. */
export function hoyEnSantiago(): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Santiago",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date());
}

/**
 * Primera revisión de fichas contra su fuente. Las fechas de fichas anteriores
 * no se contrastaron: no se muestran hasta que la ficha se revise.
 */
export const PRIMERA_REVISION = "2026-12-26";

/** Criterio de la metodología: movimiento en los últimos veinticuatro meses. */
export const MESES_SIN_MOVIMIENTO = 24;

export function estaDetenido(p: Proyecto, hoy: string): boolean {
  if (p.etapa && ETAPAS[p.etapa].concluido) return false;
  if (!p.movimiento?.fecha) return false;
  const ultimo = finDe(p.movimiento.fecha, p.movimiento.precision);
  return ultimo < sumaMeses(hoy, -MESES_SIN_MOVIMIENTO);
}

/** Nombre del .ics de una norma: "cl/ley-21719-x" -> "cl-ley-21719-x.ics". */
export function archivoNorma(slug: string): string {
  return `${slug.replace(/\//g, "-")}.ics`;
}
