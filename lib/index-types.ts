import type { Area, CountryCode, NormType, Status } from "@/lib/taxonomy";

export interface IndexedRegulation {
  id: string;
  slug: string;
  shortTitle: string;
  officialTitle: string;
  aliases: string[];
  citation: string;
  country: CountryCode;
  countryName: string;
  countryFlag: string;
  areas: Area[];
  status: Status;
  normType: NormType;
  publicationDate?: string;
  year?: number;
  /** Fecha completa para ordenar: publicación o, en proyectos, ingreso. */
  sortDate?: string;
  enforcingAuthority?: string[];
  tags: string[];
  summary: string;
  hasCriticalAnalysis: boolean;
  confidenceLevel: "alto" | "medio" | "bajo";
  officialUrl: string;
  /** Has an extracted official text available at /texts/{slug}.txt. */
  hasOfficialText?: boolean;
  officialTextSource?: string;
  officialTextBytes?: number;
}

/** Campos que usa el dashboard: solo cuenta fichas, no necesita sus textos. */
export type DashboardRegulation = Pick<
  IndexedRegulation,
  "country" | "areas" | "status" | "year"
>;

/** Campos que usa el comparador; se sirven aparte en /api/comparador. */
export interface ComparableRegulation {
  id: string;
  slug: string;
  shortTitle: string;
  officialTitle: string;
  citation: string;
  country: CountryCode;
  areas: Area[];
  status: Status;
  normType: NormType;
  publicationDate?: string;
  effectiveDate?: string;
  enforcingAuthority?: string[];
  summary: string;
  keyProvisions?: string[];
  penalties?: string;
  officialUrl: string;
}
