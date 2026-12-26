import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(iso?: string, locale = "es-CL"): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  // Las fechas de las fichas no tienen hora: en UTC se muestran tal cual,
  // sin correrse un día en los husos de América.
  return d.toLocaleDateString(locale, {
    year: "numeric",
    month: "long",
    day: "numeric",
    timeZone: "UTC",
  });
}

const MONTHS_SHORT = [
  "ene", "feb", "mar", "abr", "may", "jun",
  "jul", "ago", "sept", "oct", "nov", "dic",
];

/** "2024-12-13" -> "13 dic 2024". */
export function formatShortDate(iso?: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso ?? "");
  if (!m) return iso ? iso.slice(0, 4) : "—";
  return `${Number(m[3])} ${MONTHS_SHORT[Number(m[2]) - 1]} ${m[1]}`;
}

export function formatYear(iso?: string): string {
  if (!iso) return "—";
  return iso.slice(0, 4);
}

export function pluralize(n: number, singular: string, plural: string) {
  return n === 1 ? singular : plural;
}
