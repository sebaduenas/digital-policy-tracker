"use client";

import * as React from "react";
import Link from "next/link";
import { CalendarPlus, Check, Copy, Download } from "lucide-react";
import { FilterPopover } from "@/components/filters/FilterPopover";
import { Badge } from "@/components/ui/Badge";
import { Flag } from "@/components/ui/Flag";
import { FuenteLink } from "@/components/vigencias/FuenteLink";
import {
  archivoNorma,
  diasEntre,
  fechaLarga,
  finDe,
  nombreMes,
  TIPOS_EVENTO,
  type Evento,
  type TipoEvento,
} from "@/lib/plazos";
import { AREAS, COUNTRIES, type Area, type CountryCode } from "@/lib/taxonomy";
import { useFiltrosUrl } from "@/lib/use-filtros-url";
import { useHoy } from "@/lib/use-hoy";
import { cn } from "@/lib/utils";

type Vista = "proximas" | "sin-fecha" | "recientes";

const CLAVES = ["pais", "materia", "tipo"] as const;
const TANDA = 50;

const MES_CORTO = [
  "ene", "feb", "mar", "abr", "may", "jun",
  "jul", "ago", "sept", "oct", "nov", "dic",
];

export function CalendarioClient({
  eventos,
  hoyInicial,
  sitio,
}: {
  eventos: Evento[];
  hoyInicial: string;
  sitio: string;
}) {
  const hoy = useHoy(hoyInicial);
  const [filtros, setFiltro, limpiar] = useFiltrosUrl(CLAVES);
  const [vista, setVista] = React.useState<Vista>("proximas");
  const [limite, setLimite] = React.useState(TANDA);

  React.useEffect(() => setLimite(TANDA), [filtros, vista]);

  const filtrados = React.useMemo(
    () =>
      eventos.filter(
        (e) =>
          (!filtros.pais.length || filtros.pais.includes(e.pais)) &&
          (!filtros.materia.length ||
            e.materias.some((m) => filtros.materia.includes(m))) &&
          (!filtros.tipo.length || filtros.tipo.includes(e.tipo)),
      ),
    [eventos, filtros],
  );

  const vistas = React.useMemo(() => {
    const conFecha = filtrados.filter((e) => e.fecha);
    return {
      proximas: conFecha.filter((e) => finDe(e.fecha!, e.precision) >= hoy),
      recientes: conFecha
        .filter((e) => finDe(e.fecha!, e.precision) < hoy)
        .reverse(),
      "sin-fecha": filtrados.filter((e) => !e.fecha),
    } satisfies Record<Vista, Evento[]>;
  }, [filtrados, hoy]);

  const lista = vistas[vista];
  const visibles = lista.slice(0, limite);
  const grupos = agrupar(visibles, vista);
  const hayFiltros = CLAVES.some((k) => filtros[k].length > 0);

  return (
    <div className="space-y-6">
      <Suscripcion pais={filtros.pais} materia={filtros.materia} sitio={sitio} />

      <div className="flex flex-wrap items-center gap-2">
        <FilterPopover
          label="País"
          options={Object.entries(COUNTRIES).map(([code, c]) => ({
            value: code,
            label: c.name,
            icon: <Flag code={code as CountryCode} size={14} />,
          }))}
          selected={filtros.pais}
          onChange={(v) => setFiltro("pais", v)}
        />
        <FilterPopover
          label="Materia"
          options={Object.entries(AREAS).map(([k, a]) => ({ value: k, label: a.name }))}
          selected={filtros.materia}
          onChange={(v) => setFiltro("materia", v)}
        />
        <FilterPopover
          label="Tipo de fecha"
          options={(Object.keys(TIPOS_EVENTO) as TipoEvento[])
            .filter((k) => k !== "condicionada")
            .map((k) => ({ value: k, label: TIPOS_EVENTO[k].label }))}
          selected={filtros.tipo}
          onChange={(v) => setFiltro("tipo", v)}
        />
        {hayFiltros && (
          <button
            type="button"
            onClick={limpiar}
            className="h-9 px-2 text-sm text-fg-muted hover:text-fg underline-offset-4 hover:underline"
          >
            Quitar filtros
          </button>
        )}
      </div>

      <div
        role="group"
        aria-label="Qué fechas mostrar"
        className="flex flex-wrap gap-x-6 gap-y-1 border-b border-border"
      >
        {(
          [
            ["proximas", "Próximas"],
            ["sin-fecha", "Sin fecha fija"],
            ["recientes", "Últimos 12 meses"],
          ] as [Vista, string][]
        ).map(([k, label]) => (
          <button
            key={k}
            type="button"
            aria-pressed={vista === k}
            onClick={() => setVista(k)}
            className={cn(
              "-mb-px border-b-2 py-2.5 text-sm transition-colors",
              vista === k
                ? "border-accent font-semibold text-fg"
                : "border-transparent text-fg-muted hover:text-fg",
            )}
          >
            {label}{" "}
            <span className="tabular-nums text-fg-muted font-normal">
              {vistas[k].length}
            </span>
          </button>
        ))}
      </div>

      {vista === "sin-fecha" && (
        <p className="max-w-2xl text-sm text-fg-muted">
          Estas entradas dependen de un hecho que todavía no ocurre, como la
          publicación de un reglamento. No se estima una fecha y no van en los
          archivos de calendario.
        </p>
      )}

      {lista.length === 0 && (
        <p className="py-10 text-center text-sm text-fg-muted">
          No hay fechas con estos filtros.
        </p>
      )}

      <div className="space-y-10">
        {grupos.map((g) => (
          <section key={g.clave} aria-label={g.titulo}>
            <h2 className="mb-1 text-lg font-semibold tracking-tight">{g.titulo}</h2>
            <ul className="divide-y divide-border border-t border-border">
              {g.items.map((e) => (
                <Fila key={e.id} e={e} hoy={hoy} />
              ))}
            </ul>
          </section>
        ))}
      </div>

      {lista.length > visibles.length && (
        <div className="text-center">
          <button
            type="button"
            onClick={() => setLimite((n) => n + TANDA)}
            className="btn-pill btn-outline"
          >
            Mostrar más ({lista.length - visibles.length})
          </button>
        </div>
      )}
    </div>
  );
}

function agrupar(items: Evento[], vista: Vista) {
  const grupos: { clave: string; titulo: string; items: Evento[] }[] = [];
  const ordenados =
    vista === "sin-fecha"
      ? [...items].sort((a, b) =>
          COUNTRIES[a.pais].name.localeCompare(COUNTRIES[b.pais].name, "es"),
        )
      : items;
  for (const e of ordenados) {
    // Las fechas que solo traen el año van en un grupo propio, no en enero.
    const clave = !e.fecha
      ? e.pais
      : e.precision === "anio"
        ? e.fecha.slice(0, 4)
        : e.fecha.slice(0, 7);
    let g = grupos.find((x) => x.clave === clave);
    if (!g) {
      const titulo = !e.fecha
        ? COUNTRIES[e.pais].name
        : e.precision === "anio"
          ? `Durante ${clave}, sin mes fijado`
          : nombreMes(clave);
      g = { clave, titulo, items: [] };
      grupos.push(g);
    }
    g.items.push(e);
  }
  return grupos;
}

function cuando(e: Evento, hoy: string): string {
  if (!e.fecha) return "";
  if (e.precision !== "dia") return "";
  const d = diasEntre(hoy, e.fecha);
  if (d === 0) return "hoy";
  if (d === 1) return "mañana";
  if (d === -1) return "ayer";
  return d > 0 ? `en ${d} días` : `hace ${-d} días`;
}

function Fecha({ e, hoy }: { e: Evento; hoy: string }) {
  if (!e.fecha) return null;
  const [, m, d] = e.fecha.split("-").map(Number);
  return (
    <time
      dateTime={
        e.precision === "dia" ? e.fecha : e.fecha.slice(0, e.precision === "mes" ? 7 : 4)
      }
      className="flex items-baseline gap-2 sm:block sm:w-24 sm:shrink-0"
    >
      <span className="sr-only">{fechaLarga(e.fecha, e.precision)}</span>
      <span aria-hidden className="text-lg font-semibold tabular-nums leading-tight">
        {e.precision === "dia"
          ? `${d} ${MES_CORTO[m - 1]}`
          : e.precision === "mes"
            ? MES_CORTO[m - 1]
            : e.fecha.slice(0, 4)}
      </span>
      <span className="block text-xs text-fg-muted">
        {e.precision === "dia" ? cuando(e, hoy) : "sin día fijado"}
      </span>
    </time>
  );
}

function Fila({ e, hoy }: { e: Evento; hoy: string }) {
  const tipo = TIPOS_EVENTO[e.tipo];
  const descargable = !!e.fecha && e.precision !== "anio";
  return (
    <li className="flex flex-col gap-2 py-4 sm:flex-row sm:gap-6">
      <Fecha e={e} hoy={hoy} />
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
          <Flag code={e.pais} size={14} />
          <Link
            href={`/regulaciones/${e.slug}`}
            prefetch={false}
            className="font-semibold text-fg hover:text-accent"
          >
            {e.titulo}
          </Link>
          <Badge tone={tipo.tone}>{tipo.label}</Badge>
        </div>
        <p className="mt-1 text-[0.95rem] leading-snug">{e.que}.</p>
        {e.condicion && (
          <p className="mt-1 text-sm">
            <span className="font-medium">Cuándo:</span> {e.condicion}.
          </p>
        )}
        <p className="mt-1.5 text-xs text-fg-muted">
          {e.base ? `${e.base}. ` : ""}
          <FuenteLink url={e.fuente} tipo={e.fuenteTipo} />
          {e.calculada && <span>. Fecha calculada</span>}
        </p>
        {(e.nota || e.sinConfirmar) && (
          <details className="mt-1.5 text-xs text-fg-muted">
            <summary className="cursor-pointer hover:text-fg">
              Notas sobre esta fecha
            </summary>
            <div className="mt-1.5 max-w-2xl space-y-1.5 leading-relaxed">
              {e.nota && <p>{e.nota.replace(/\.?$/, ".")}</p>}
              {e.sinConfirmar && (
                <p>
                  <span className="font-medium text-fg">Sin confirmar:</span>{" "}
                  {e.sinConfirmar}
                </p>
              )}
              <p>Verificado el {fechaLarga(e.verificado)}.</p>
            </div>
          </details>
        )}
      </div>
      {descargable && (
        <a
          href={`/calendario/norma/${archivoNorma(e.slug)}`}
          download
          aria-label={`Descargar las fechas de ${e.titulo} para tu calendario`}
          title="Descargar las fechas de esta norma (.ics)"
          className="inline-flex h-9 w-fit items-center gap-1.5 self-start rounded-md border border-border px-2.5 text-xs text-fg-muted transition-colors hover:border-accent/60 hover:text-fg"
        >
          <Download className="h-3.5 w-3.5" aria-hidden />
          .ics
        </a>
      )}
    </li>
  );
}

/** Con un solo país o una sola materia elegida, la suscripción es solo de eso. */
function Suscripcion({
  pais,
  materia,
  sitio,
}: {
  pais: string[];
  materia: string[];
  sitio: string;
}) {
  const [copiado, setCopiado] = React.useState(false);
  let ruta = "/calendario/vigencias.ics";
  let alcance = "todos los países y materias";
  if (pais.length === 1 && !materia.length) {
    ruta = `/calendario/pais/${pais[0].toLowerCase()}.ics`;
    alcance = COUNTRIES[pais[0] as CountryCode]?.name ?? pais[0];
  } else if (materia.length === 1 && !pais.length) {
    ruta = `/calendario/materia/${materia[0]}.ics`;
    alcance = AREAS[materia[0] as Area]?.name ?? materia[0];
  }
  const url = `${sitio}${ruta}`;

  const copiar = async () => {
    try {
      await navigator.clipboard.writeText(url);
      setCopiado(true);
      window.setTimeout(() => setCopiado(false), 2000);
    } catch {
      // Sin permiso para copiar: la dirección está a la vista, abajo.
    }
  };

  return (
    <section
      aria-label="Llevar las fechas a tu calendario"
      className="rounded-lg bg-bg-mint p-4 sm:p-5"
    >
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0">
          <p className="font-semibold">Fechas en tu calendario</p>
          <p className="mt-0.5 text-sm text-fg-muted">
            Alcance: {alcance}. Al suscribirte, las fechas que cambien en el sitio
            cambian también en tu calendario.
          </p>
        </div>
        <div className="flex shrink-0 flex-wrap gap-2">
          <a href={url.replace(/^https?:/, "webcal:")} className="btn-pill btn-primary">
            <CalendarPlus className="h-4 w-4" aria-hidden />
            Suscribirse
          </a>
          <button type="button" onClick={copiar} className="btn-pill btn-outline">
            {copiado ? (
              <Check className="h-4 w-4" aria-hidden />
            ) : (
              <Copy className="h-4 w-4" aria-hidden />
            )}
            <span aria-live="polite">{copiado ? "Copiada" : "Copiar dirección"}</span>
          </button>
          <a href={ruta} download className="btn-pill btn-outline">
            <Download className="h-4 w-4" aria-hidden />
            Descargar
          </a>
        </div>
      </div>
      <p className="mt-3 text-xs text-fg-muted">
        En Google Calendar: Otros calendarios, Desde URL, y pega esta dirección:{" "}
        <span className="select-all break-all font-mono text-fg">{url}</span>
      </p>
    </section>
  );
}
