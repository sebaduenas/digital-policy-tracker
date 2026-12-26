import type { Metadata } from "next";
import Link from "next/link";
import { Rss } from "lucide-react";
import {
  CAMBIOS_SITIO,
  getNovedades,
  type Novedad,
} from "@/lib/novedades";
import { COUNTRIES, type CountryCode } from "@/lib/taxonomy";
import { Flag } from "@/components/ui/Flag";
import { formatDate } from "@/lib/utils";

export const metadata: Metadata = {
  title: "Novedades",
  description:
    "Registro de fichas nuevas y actualizadas de Policy Tracker LATAM, por fecha y país.",
  alternates: { types: { "application/rss+xml": "/novedades/rss.xml" } },
};

export default async function NovedadesPage() {
  const { porFecha, cargaInicial } = await getNovedades();
  const fechas = [
    ...new Set([
      ...porFecha.map((g) => g.fecha),
      ...CAMBIOS_SITIO.map((c) => c.fecha),
    ]),
  ].sort((a, b) => b.localeCompare(a));

  return (
    <div className="container py-10 max-w-3xl">
      <header className="mb-10">
        <h1 className="font-display text-4xl font-semibold tracking-tight">
          Novedades
        </h1>
        <p className="mt-3 text-fg-muted leading-relaxed">
          Fichas nuevas, correcciones y cambios del sitio, con la fecha en que
          se publicaron.
        </p>
        <a
          href="/novedades/rss.xml"
          className="mt-4 inline-flex items-center gap-2 rounded-md border border-border bg-bg-elevated px-4 py-2 text-sm font-medium hover:border-accent/60 transition-colors"
        >
          <Rss className="h-4 w-4" />
          Seguir por RSS
        </a>
      </header>

      <div className="space-y-12">
        {fechas.map((fecha) => {
          const items = porFecha.find((g) => g.fecha === fecha)?.items ?? [];
          const sitio = CAMBIOS_SITIO.filter((c) => c.fecha === fecha);
          return (
            <section key={fecha}>
              <h2 className="font-display text-xl font-semibold mb-1">
                <time dateTime={fecha}>{formatDate(fecha)}</time>
              </h2>
              {items.length > 0 && <Resumen items={items} />}
              {sitio.length > 0 && (
                <ul className="mt-3 mb-4 list-disc pl-5 space-y-1 text-sm text-fg-muted">
                  {sitio.map((c) => (
                    <li key={c.texto}>{c.texto}</li>
                  ))}
                </ul>
              )}
              <PorPais items={items} />
            </section>
          );
        })}

        {cargaInicial > 0 && (
          <section>
            <h2 className="font-display text-xl font-semibold mb-1">
              22 de mayo al 3 de junio de 2026
            </h2>
            <p className="text-sm text-fg-muted">
              Carga inicial del catálogo. {cargaInicial}{" "}
              {cargaInicial === 1
                ? "ficha no ha cambiado"
                : "fichas no han cambiado"}{" "}
              desde entonces.
            </p>
          </section>
        )}
      </div>
    </div>
  );
}

function contar(items: Novedad[]) {
  const nuevas = items.filter((i) => i.tipo === "nueva").length;
  const actualizadas = items.length - nuevas;
  return [
    nuevas > 0 && `${nuevas} ${nuevas === 1 ? "nueva" : "nuevas"}`,
    actualizadas > 0 &&
      `${actualizadas} ${actualizadas === 1 ? "actualizada" : "actualizadas"}`,
  ]
    .filter(Boolean)
    .join(" · ");
}

function Resumen({ items }: { items: Novedad[] }) {
  return <p className="text-sm text-fg-muted">Fichas: {contar(items)}.</p>;
}

function PorPais({ items }: { items: Novedad[] }) {
  const paises = [...new Set(items.map((i) => i.pais))] as CountryCode[];
  if (!paises.length) return null;
  return (
    <div className="mt-3 border-t border-border">
      {paises.map((pais) => {
        const propias = items.filter((i) => i.pais === pais);
        return (
          <details
            key={pais}
            open={items.length <= 12}
            className="border-b border-border group"
          >
            <summary className="flex cursor-pointer items-center gap-3 py-3 text-sm">
              <Flag code={pais} size={22} />
              <span className="font-medium">{COUNTRIES[pais].name}</span>
              <span className="ml-auto text-xs text-fg-muted">
                {contar(propias)}
              </span>
            </summary>
            <ul className="pb-4 space-y-3">
              {propias.map((n) => (
                <li key={n.id} className="text-sm">
                  <Link
                    href={`/regulaciones/${n.slug}`}
                    prefetch={false}
                    className="text-accent hover:underline"
                  >
                    {n.titulo}
                  </Link>{" "}
                  <span className="text-xs text-fg-muted">
                    {n.tipo === "nueva"
                      ? "Ficha nueva"
                      : n.cambios.length
                        ? [...new Set(n.cambios.map((c) => c.campo))].join(", ")
                        : "Ficha actualizada"}
                  </span>
                </li>
              ))}
            </ul>
          </details>
        );
      })}
    </div>
  );
}
