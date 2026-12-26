import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { getIndex } from "@/lib/index";
import { loadRegulations } from "@/lib/content";
import { compareByDate } from "@/lib/filters";
import { AREAS, type Area, type CountryCode } from "@/lib/taxonomy";
import { HeroStrides } from "@/components/home/HeroStrides";
import { CountryStrip } from "@/components/home/CountryStrip";
import { HelpSection } from "@/components/home/HelpSection";
import { TrackerCard } from "@/components/home/TrackerCard";
import { ShipmentRow } from "@/components/home/ShipmentRow";
import { T } from "@/components/T";

export default async function HomePage() {
  const data = await getIndex();
  const allRegs = await loadRegulations();
  const annotated = data.filter((d) => d.hasCriticalAnalysis);

  // Solo normas ya publicadas; los proyectos en trámite no entran aquí.
  const recent = data
    .filter((d) => d.publicationDate && !d.normType.startsWith("proyecto"))
    .sort((a, b) => compareByDate(a, b, "desc"))
    .slice(0, 6);

  // A los componentes del navegador van solo los conteos, no el catálogo entero.
  const porPais: Partial<Record<CountryCode, number>> = {};
  for (const d of data) porPais[d.country] = (porPais[d.country] ?? 0) + 1;

  return (
    <div>
      <HeroStrides totalRegs={data.length} porPais={porPais} />

      <CountryStrip porPais={porPais} />

      <HelpSection />

      {/* ANNOTATED */}
      {annotated.length >= 3 && (
        <section className="container-app py-16">
          <div className="flex items-baseline justify-between mb-6">
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight">
              <T k="home.annotated" />
            </h2>
            <Link
              href="/regulaciones?analysis=1"
              className="hidden sm:inline-flex items-center gap-1 text-sm text-accent font-semibold hover:underline"
            >
              <T k="home.viewAll" /> <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {annotated.slice(0, 3).map((r) => {
              const full = allRegs.find((x) => x.id === r.id)!;
              return (
                <TrackerCard
                  key={r.id}
                  reg={r}
                  publicationDate={full.publicationDate}
                  effectiveDate={full.effectiveDate}
                />
              );
            })}
          </div>
        </section>
      )}

      {/* AREAS magazine grid */}
      <section className="container-app py-16">
        <div className="flex items-baseline justify-between mb-6">
          <h2 className="text-2xl sm:text-3xl font-bold tracking-tight">
            <T k="home.areas" />
          </h2>
          <Link
            href="/areas"
            className="hidden sm:inline-flex items-center gap-1 text-sm text-accent font-semibold hover:underline"
          >
            <T k="home.viewAll" /> <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {(Object.keys(AREAS) as Area[]).map((a) => {
            const count = data.filter((d) => d.areas.includes(a)).length;
            return (
              <Link
                key={a}
                href={`/areas/${a}`}
                className="group rounded-2xl bg-bg-elevated border border-border p-5 hover:border-accent/50 hover:shadow-soft transition-all"
              >
                <p className="font-semibold text-fg text-sm group-hover:text-accent transition-colors leading-snug">
                  {AREAS[a].name}
                </p>
                <p className="text-xs text-fg-muted mt-1">
                  {count} <T k={count === 1 ? "unit.entry" : "unit.entries"} />
                </p>
              </Link>
            );
          })}
        </div>
      </section>

      {/* RECENT */}
      <section className="container-app py-16">
        <div className="flex items-baseline justify-between mb-6">
          <h2 className="text-2xl sm:text-3xl font-bold tracking-tight">
            <T k="home.recent" />
          </h2>
          <Link
            href="/regulaciones"
            className="hidden sm:inline-flex items-center gap-1 text-sm text-accent font-semibold hover:underline"
          >
            <T k="home.fullCatalog" /> <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {recent.map((r) => (
            <ShipmentRow key={r.id} reg={r} />
          ))}
        </div>
      </section>
    </div>
  );
}
