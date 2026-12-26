import type { Metadata } from "next";
import { notFound } from "next/navigation";
import Link from "next/link";
import { ChevronLeft, NotebookPen } from "lucide-react";
import { loadRegulations, getRegulationBySlug } from "@/lib/content";
import { getIndex } from "@/lib/index";
import { renderMarkdown } from "@/lib/markdown";
import { CountryFlag } from "@/components/ui/CountryFlag";
import { RegulationDetailSidebar } from "@/components/cards/RegulationDetailSidebar";
import { ChangeLog } from "@/components/cards/ChangeLog";
import { CitationButtons } from "@/components/cards/CitationButtons";
import { RelatedRegulations } from "@/components/cards/RelatedRegulations";
import { OfficialTextSection } from "@/components/cards/OfficialTextSection";
import { AddToCompareButton } from "@/components/compare/AddToCompareButton";
import {
  AREAS,
  COUNTRIES,
  STATUSES,
  type Area,
  type CountryCode,
  type Status,
} from "@/lib/taxonomy";

// Valores de schema.org/LegalForceStatus.
const LEGAL_FORCE: Record<Status, string> = {
  vigente: "https://schema.org/InForce",
  "reglamento-pendiente": "https://schema.org/PartiallyInForce",
  "vigencia-diferida": "https://schema.org/NotInForce",
  "aprobado-pendiente-promulgacion": "https://schema.org/NotInForce",
  "veto-pendiente": "https://schema.org/NotInForce",
  "proyecto-en-discusion": "https://schema.org/NotInForce",
  "tramite-concluido": "https://schema.org/NotInForce",
  derogado: "https://schema.org/NotInForce",
};

interface PageProps {
  params: Promise<{ slug: string[] }>;
}

export async function generateStaticParams() {
  const all = await loadRegulations();
  return all.map((r) => ({ slug: r.slug.split("/") }));
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { slug } = await params;
  const reg = await getRegulationBySlug(slug.join("/"));
  if (!reg) return { title: "No encontrada" };
  const country = COUNTRIES[reg.country as CountryCode];
  return {
    title: reg.shortTitle,
    description: reg.summary,
    openGraph: {
      title: `${reg.shortTitle} · ${country?.name}`,
      description: reg.summary,
      type: "article",
      images: [{ url: `/api/og/${reg.id}`, width: 1200, height: 630 }],
    },
    twitter: {
      card: "summary_large_image",
      title: `${reg.shortTitle} · ${country?.name}`,
      description: reg.summary,
      images: [`/api/og/${reg.id}`],
    },
  };
}

export default async function RegulationDetail({ params }: PageProps) {
  const { slug } = await params;
  const all = await loadRegulations();
  const reg = all.find((r) => r.slug === slug.join("/"));
  if (!reg) notFound();

  const html = renderMarkdown(reg.body);
  const country = COUNTRIES[reg.country as CountryCode];

  const index = await getIndex();
  const sameArea = index
    .filter(
      (r) =>
        r.id !== reg.id &&
        r.areas.some((a) => (reg.areas as Area[]).includes(a)),
    )
    .map((r) => ({
      id: r.id,
      shortTitle: r.shortTitle,
      country: r.country,
      countryName: r.countryName,
    }))
    .slice(0, 40);

  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Legislation",
    name: reg.officialTitle,
    alternateName: reg.shortTitle,
    legislationJurisdiction: country?.name,
    datePublished: reg.publicationDate,
    legislationLegalForce: LEGAL_FORCE[reg.status as Status],
    url: reg.officialUrl,
    citation: reg.citation,
    inLanguage: reg.country === "BR" ? "pt" : reg.country === "HT" ? "fr" : "es",
    description: reg.summary,
  };

  return (
    <div className="px-4 sm:px-8 lg:px-10 py-6 sm:py-8 max-w-[1200px] mx-auto">
      <Link
        href="/regulaciones"
        className="inline-flex items-center gap-1 text-sm text-fg-muted hover:text-fg transition-colors mb-5"
      >
        <ChevronLeft className="h-3.5 w-3.5" />
        Catálogo
      </Link>

      <article>
        <header className="mb-8">
          <div className="flex flex-wrap items-center gap-2 mb-3">
            <CountryFlag code={reg.country as CountryCode} />
            {reg.hasCriticalAnalysis && (
              <span className="inline-flex items-center gap-1 text-[0.65rem] uppercase tracking-wider text-accent font-medium">
                <NotebookPen className="h-3 w-3" />
                anotada
              </span>
            )}
          </div>
          <h1 className="font-display text-3xl sm:text-4xl lg:text-[2.75rem] font-medium tracking-tight text-balance leading-[1.05]">
            {reg.officialTitle}
          </h1>
          {reg.aliases && reg.aliases.length > 0 && (
            <p className="mt-3 text-sm text-fg-muted">
              También conocida como: {reg.aliases.join(" · ")}
            </p>
          )}
          <p className="mt-3 text-sm text-fg-muted">
            <span className="font-semibold text-fg">Estado:</span>{" "}
            {STATUSES[reg.status as Status].label}
            <span className="mx-2 text-fg-muted/40">·</span>
            <span className="font-semibold text-fg">Materia:</span>{" "}
            {(reg.areas as Area[]).map((a) => AREAS[a].name).join(", ")}
          </p>
          <p className="mt-3 text-xs text-fg-muted font-mono">{reg.citation}</p>
          <div className="mt-4">
            <AddToCompareButton
              self={{
                id: reg.id,
                shortTitle: reg.shortTitle,
                country: reg.country as CountryCode,
                countryName: country?.name ?? "",
              }}
              sameArea={sameArea}
            />
          </div>
        </header>

        <div className="grid gap-10 lg:grid-cols-[1fr_320px]">
          <div className="min-w-0">
            <div className="rounded-xl border border-accent/25 bg-accent-soft/40 p-5 mb-8">
              <p className="text-[0.65rem] uppercase tracking-[0.18em] text-accent font-medium mb-1.5">
                Resumen
              </p>
              <p className="text-fg leading-relaxed">{reg.summary}</p>
            </div>

            {reg.keyProvisions && reg.keyProvisions.length > 0 && (
              <section className="mb-8">
                <h2 className="font-display text-xl font-medium mb-3">
                  Disposiciones clave
                </h2>
                <ul className="space-y-2">
                  {reg.keyProvisions.map((p, i) => (
                    <li key={i} className="flex gap-2 text-sm text-fg-muted">
                      <span className="mt-1.5 h-1 w-1 rounded-full bg-accent shrink-0" />
                      <span className="leading-relaxed">{p}</span>
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {reg.penalties && (
              <section className="mb-8 rounded-lg border border-border bg-bg-elevated/60 p-4">
                <h2 className="text-xs uppercase tracking-wider text-fg-muted font-medium mb-1.5">
                  Régimen sancionatorio
                </h2>
                <p className="text-sm text-fg leading-relaxed">{reg.penalties}</p>
              </section>
            )}

            {reg.body && (
              <div
                className="prose-ficha max-w-none"
                dangerouslySetInnerHTML={{ __html: html }}
              />
            )}

            {reg.tags && reg.tags.length > 0 && (
              <div className="mt-8 pt-6 border-t border-border">
                <p className="text-xs uppercase tracking-wider text-fg-muted mb-2">
                  Tags
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {reg.tags.map((t) => (
                    <Link
                      key={t}
                      href={`/tags/${encodeURIComponent(t)}`}
                      className="inline-flex items-center rounded-full bg-bg-elevated px-2 py-0.5 text-xs text-fg-muted border border-border hover:border-accent/60 hover:text-accent transition-colors"
                    >
                      #{t}
                    </Link>
                  ))}
                </div>
              </div>
            )}

            <RelatedRegulations current={reg} all={all} />

            <ChangeLog slug={reg.slug} />

            <div className="mt-8">
              <CitationButtons reg={reg} />
            </div>

            {reg.officialTextMeta && (
              <OfficialTextSection
                slug={reg.slug}
                meta={reg.officialTextMeta}
              />
            )}
          </div>

          <div className="lg:sticky lg:top-6 lg:self-start">
            <RegulationDetailSidebar reg={reg} />
          </div>
        </div>
      </article>

      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />
    </div>
  );
}
