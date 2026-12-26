import type { Metadata } from "next";
import { notFound } from "next/navigation";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { getIndex } from "@/lib/index";
import {
  COUNTRIES,
  AREAS,
  STATUSES,
  type CountryCode,
  type Status,
} from "@/lib/taxonomy";
import { RegulationRow } from "@/components/cards/RegulationCard";
import { MiniTimeline } from "@/components/MiniTimeline";
import { Flag } from "@/components/ui/Flag";
import { FUENTES_OFICIALES } from "@/lib/fuentes";
import { getRevision, type Revision } from "@/lib/novedades";
import { formatDate } from "@/lib/utils";

interface PageProps {
  params: Promise<{ code: string }>;
}

export async function generateStaticParams() {
  return Object.keys(COUNTRIES).map((code) => ({ code: code.toLowerCase() }));
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { code } = await params;
  const upper = code.toUpperCase() as CountryCode;
  const country = COUNTRIES[upper];
  if (!country) return { title: "País no encontrado" };
  return {
    title: country.name,
    description: `Regulación tecnológica en ${country.name}: leyes vigentes, proyectos en discusión y autoridades de aplicación.`,
  };
}

export default async function CountryPage({ params }: PageProps) {
  const { code } = await params;
  const upper = code.toUpperCase() as CountryCode;
  const country = COUNTRIES[upper];
  if (!country) notFound();

  const all = await getIndex();
  const items = all.filter((r) => r.country === upper);

  const byArea = (Object.keys(AREAS) as (keyof typeof AREAS)[])
    .map((a) => ({
      key: a,
      meta: AREAS[a],
      count: items.filter((i) => i.areas.includes(a)).length,
    }))
    .filter((x) => x.count > 0)
    .sort((a, b) => b.count - a.count);

  const revision = getRevision(upper);
  const sources = FUENTES_OFICIALES[upper];

  const byStatus = items.reduce<Record<string, number>>((acc, r) => {
    acc[r.status] = (acc[r.status] || 0) + 1;
    return acc;
  }, {});

  return (
    <div className="container py-8">
      <header className="flex flex-col sm:flex-row sm:items-end gap-4 mb-8">
        <div className="flex items-center gap-4">
          <Flag code={upper} size={42} />
          <div>
            <p className="text-xs uppercase tracking-wider text-fg-muted">
              {country.region}
            </p>
            <h1 className="font-display text-3xl sm:text-4xl font-semibold tracking-tight">
              {country.name}
            </h1>
          </div>
        </div>
        <div className="ml-auto text-sm text-fg-muted">
          <strong className="text-fg">{items.length}</strong> ficha
          {items.length === 1 ? "" : "s"}
          {revision && (
            <>
              {" · "}Última revisión:{" "}
              <time dateTime={revision.fecha}>
                {formatDate(revision.fecha)}
              </time>
            </>
          )}
        </div>
      </header>

      <div className="grid gap-6 lg:grid-cols-3 mb-10">
        <Stat label="Por estado">
          <ul className="space-y-1 text-sm">
            {Object.entries(byStatus).map(([k, v]) => (
              <li key={k} className="flex justify-between">
                <span className="text-fg-muted">
                  {STATUSES[k as Status]?.label ?? k}
                </span>
                <span className="font-medium">{v}</span>
              </li>
            ))}
          </ul>
        </Stat>
        <Stat label="Áreas cubiertas">
          <div className="flex flex-wrap gap-1.5">
            {byArea.map((a) => (
              <Link
                key={a.key}
                href={`/areas/${a.key}`}
                className="text-xs rounded-full border border-border bg-bg px-2 py-0.5 hover:border-accent/60"
              >
                {a.meta.short}
                <span className="text-fg-muted ml-1">{a.count}</span>
              </Link>
            ))}
          </div>
        </Stat>
        {sources && sources.length > 0 && (
          <Stat label="Fuentes oficiales">
            <ul className="space-y-1 text-sm">
              {sources.map((s) => (
                <li key={s.name}>
                  {s.url ? (
                    <a
                      href={s.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-accent hover:underline"
                    >
                      {s.name} <ExternalLink className="h-3 w-3" />
                    </a>
                  ) : (
                    <span>{s.name}</span>
                  )}
                  {s.nota && (
                    <span className="block text-xs text-fg-muted">
                      {s.nota}
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </Stat>
        )}
      </div>

      {revision && <DetalleRevision revision={revision} />}

      {items.length > 0 && (
        <section className="mb-10">
          <h2 className="font-display text-xl font-semibold mb-2">Línea temporal</h2>
          <div className="rounded-xl border border-border bg-bg-elevated/40 p-4">
            <MiniTimeline items={items} />
          </div>
        </section>
      )}

      <section>
        <h2 className="font-display text-xl font-semibold mb-4">Regulaciones</h2>
        {items.length === 0 ? (
          <p className="text-sm text-fg-muted italic">
            Aún no hay fichas publicadas para {country.name}. ¿Quieres
            contribuir? Escríbenos.
          </p>
        ) : (
          <div className="border-t border-border">
            {items.map((r) => (
              <RegulationRow key={r.id} r={r} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

function DetalleRevision({ revision }: { revision: Revision }) {
  const partes = [
    [revision.oficial, "contrastadas con una publicación oficial"],
    [revision.secundaria, "revisadas solo con fuentes secundarias"],
    [revision.noConfirmadas, "que no se pudieron confirmar"],
    [revision.sinRevisar, "pendientes de revisión"],
  ].filter(([n]) => n) as [number, string][];
  return (
    <p className="mb-10 text-sm text-fg-muted">
      En la revisión del {formatDate(revision.fecha)}, de {revision.fichas}{" "}
      fichas: {partes.map(([n, texto]) => `${n} ${texto}`).join(", ")}.
      {revision.conDatosPendientes > 0 &&
        ` En ${revision.conDatosPendientes} queda algún dato por confirmar.`}{" "}
      <Link
        href="/metodologia#revision"
        className="text-accent hover:underline"
      >
        Cómo revisamos
      </Link>
    </p>
  );
}

function Stat({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-border bg-bg-elevated/40 p-4">
      <p className="text-[0.65rem] uppercase tracking-wider text-fg-muted font-medium mb-2">
        {label}
      </p>
      {children}
    </div>
  );
}
