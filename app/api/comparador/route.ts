import { NextResponse } from "next/server";
import { loadRegulations } from "@/lib/content";
import type { ComparableRegulation } from "@/lib/index-types";

export const dynamic = "force-static";

/** Campos comparables de todas las fichas, sin cuerpo ni fuentes. */
export async function GET() {
  const all = await loadRegulations();
  const rows = all.map((r) => ({
    id: r.id,
    slug: r.slug,
    shortTitle: r.shortTitle,
    officialTitle: r.officialTitle,
    citation: r.citation,
    country: r.country,
    areas: r.areas,
    status: r.status,
    normType: r.normType,
    publicationDate: r.publicationDate,
    effectiveDate: r.effectiveDate,
    enforcingAuthority: r.enforcingAuthority,
    summary: r.summary,
    keyProvisions: r.keyProvisions,
    penalties: r.penalties,
    officialUrl: r.officialUrl,
  })) as ComparableRegulation[];
  return NextResponse.json(rows);
}
