import type { Regulation } from "@/lib/schemas/regulation";
import { COUNTRIES } from "@/lib/taxonomy";

const AUTHOR = "Policy Tracker LATAM";
const SITE = "https://policytracker.lat";

/** Fecha en que se publicó el catálogo: ninguna ficha es anterior. */
const FIRST_RELEASE = "2026-05-22";

const MONTHS = [
  "enero", "febrero", "marzo", "abril", "mayo", "junio",
  "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
];

/** Fecha de la ficha (no de la norma): su última actualización. */
function entryDate(reg: Regulation): string {
  const d = reg.lastUpdated.slice(0, 10);
  return d < FIRST_RELEASE ? FIRST_RELEASE : d;
}

function isoLocal(d: Date): string {
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function longDate(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  return `${d} de ${MONTHS[m - 1]} de ${y}`;
}

function countryName(reg: Regulation): string {
  return COUNTRIES[reg.country as keyof typeof COUNTRIES]?.name ?? reg.country;
}

function entryUrl(reg: Regulation): string {
  return `${SITE}/regulaciones/${reg.slug}`;
}

/** Título de la ficha, con el país si el nombre corto no lo trae. */
function entryTitle(reg: Regulation): string {
  const country = countryName(reg);
  return reg.shortTitle.includes(country)
    ? reg.shortTitle
    : `${reg.shortTitle} (${country})`;
}

/**
 * APA 7 para una ficha en línea que puede cambiar: el año es el de la ficha y
 * la fecha de consulta es la del lector.
 */
export function toAPA(reg: Regulation, accessed?: Date): string {
  const [y, m, d] = entryDate(reg).split("-").map(Number);
  const retrieved = accessed
    ? `Recuperado el ${longDate(isoLocal(accessed))}, de `
    : "";
  return `${AUTHOR}. (${y}, ${d} de ${MONTHS[m - 1]}). ${entryTitle(reg)} [Ficha normativa]. ${retrieved}${entryUrl(reg)}`;
}

/** Referencia a la norma misma, con su fuente oficial. */
export function toNormReference(reg: Regulation): string {
  return `${reg.officialTitle.replace(/\.$/, "")}. ${reg.citation.replace(/\.$/, "")}. ${reg.officialUrl}`;
}

export function toBibTeX(reg: Regulation, accessed: Date): string {
  const [year, month] = entryDate(reg).split("-");
  return `@misc{policytracker-${reg.id},
  author       = {{${AUTHOR}}},
  title        = {{${escapeBibTeX(entryTitle(reg))}}},
  year         = {${year}},
  month        = {${Number(month)}},
  howpublished = {Ficha normativa},
  note         = {${escapeBibTeX(`${reg.officialTitle}. ${reg.citation}`)}},
  url          = {${entryUrl(reg)}},
  urldate      = {${isoLocal(accessed)}}
}`;
}

export function toRIS(reg: Regulation, accessed: Date): string {
  const slash = (iso: string) => iso.replaceAll("-", "/");
  const date = entryDate(reg);
  return `TY  - ELEC
AU  - ${AUTHOR}
TI  - ${entryTitle(reg)}
T2  - ${AUTHOR}
PY  - ${date.slice(0, 4)}
DA  - ${slash(date)}
Y2  - ${slash(isoLocal(accessed))}
UR  - ${entryUrl(reg)}
N1  - ${reg.officialTitle}. ${reg.citation}
ER  - `;
}

function escapeBibTeX(s: string): string {
  return s.replace(/[{}]/g, "").replace(/([&%#_$])/g, "\\$1");
}
