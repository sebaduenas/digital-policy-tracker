"use client";

import * as React from "react";
import Link from "next/link";
import { FilterPopover } from "@/components/filters/FilterPopover";
import { Badge } from "@/components/ui/Badge";
import { Flag } from "@/components/ui/Flag";
import { FuenteLink } from "@/components/vigencias/FuenteLink";
import {
  duracion,
  estaDetenido,
  ETAPAS,
  ETAPAS_ACTIVAS,
  fechaLarga,
  finDe,
  type Etapa,
  type Hecho,
  type Proyecto,
} from "@/lib/plazos";
import { AREAS, COUNTRIES, type CountryCode } from "@/lib/taxonomy";
import { useFiltrosUrl } from "@/lib/use-filtros-url";
import { useHoy } from "@/lib/use-hoy";
import { cn } from "@/lib/utils";

type Orden = "movimiento" | "etapa" | "antiguedad" | "pais";
type Vista = "tramite" | "detenidos" | "concluidos";

const CLAVES = ["pais", "materia", "etapa"] as const;

const concluido = (p: Proyecto) => !!p.etapa && !!ETAPAS[p.etapa].concluido;

export function ProyectosClient({
  proyectos,
  hoyInicial,
}: {
  proyectos: Proyecto[];
  hoyInicial: string;
}) {
  const hoy = useHoy(hoyInicial);
  const [filtros, setFiltro, limpiar] = useFiltrosUrl(CLAVES);
  const [vista, setVista] = React.useState<Vista>("tramite");
  const [orden, setOrden] = React.useState<Orden>("movimiento");

  // El conteo por etapa responde a país y materia, no a la etapa elegida.
  const base = React.useMemo(
    () =>
      proyectos.filter(
        (p) =>
          (!filtros.pais.length || filtros.pais.includes(p.pais)) &&
          (!filtros.materia.length ||
            p.materias.some((m) => filtros.materia.includes(m))),
      ),
    [proyectos, filtros.pais, filtros.materia],
  );
  const vistas = React.useMemo(() => {
    const abiertos = base.filter((p) => !concluido(p));
    return {
      tramite: abiertos.filter((p) => !estaDetenido(p, hoy)),
      detenidos: abiertos.filter((p) => estaDetenido(p, hoy)),
      concluidos: base.filter(concluido),
    } satisfies Record<Vista, Proyecto[]>;
  }, [base, hoy]);

  const enVista = vistas[vista];
  const lista = React.useMemo(
    () =>
      ordenar(
        vista !== "tramite" || !filtros.etapa.length
          ? enVista
          : enVista.filter((p) => p.etapa && filtros.etapa.includes(p.etapa)),
        orden,
      ),
    [enVista, vista, filtros.etapa, orden],
  );
  const hayFiltros = CLAVES.some((k) => filtros[k].length > 0);

  return (
    <div className="space-y-6">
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
        {hayFiltros && (
          <button
            type="button"
            onClick={limpiar}
            className="h-9 px-2 text-sm text-fg-muted hover:text-fg underline-offset-4 hover:underline"
          >
            Quitar filtros
          </button>
        )}
        <label className="ml-auto inline-flex items-center gap-2 text-sm text-fg-muted">
          Ordenar por
          <select
            value={orden}
            onChange={(e) => setOrden(e.target.value as Orden)}
            className="h-9 rounded-md border border-border bg-bg-elevated px-2 text-sm text-fg"
          >
            <option value="movimiento">Último movimiento</option>
            <option value="etapa">Etapa más avanzada</option>
            <option value="antiguedad">Más tiempo en trámite</option>
            <option value="pais">País</option>
          </select>
        </label>
      </div>

      <div
        role="group"
        aria-label="Qué proyectos mostrar"
        className="flex flex-wrap gap-x-6 gap-y-1 border-b border-border"
      >
        {(
          [
            ["tramite", "En trámite"],
            ["detenidos", "Sin movimiento en 24 meses"],
            ["concluidos", "Concluidos"],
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

      {vista === "tramite" && (
        <Embudo
          proyectos={vistas.tramite}
          elegidas={filtros.etapa}
          onChange={(v) => setFiltro("etapa", v)}
        />
      )}
      {vista === "detenidos" && (
        <p className="max-w-2xl text-sm text-fg-muted">
          Siguen abiertos o no consta que se hayan archivado, pero su último
          movimiento documentado tiene más de 24 meses.
        </p>
      )}

      {lista.length === 0 ? (
        <p className="py-10 text-center text-sm text-fg-muted">
          No hay proyectos con estos filtros.
        </p>
      ) : (
        <ul className="divide-y divide-border border-y border-border">
          {lista.map((p) => (
            <Fila key={p.slug} p={p} hoy={hoy} />
          ))}
        </ul>
      )}
    </div>
  );
}

const fin = (h?: Hecho) => (h?.fecha ? finDe(h.fecha, h.precision) : "");

function ordenar(lista: Proyecto[], orden: Orden): Proyecto[] {
  const porMovimiento = (a: Proyecto, b: Proyecto) =>
    fin(b.movimiento).localeCompare(fin(a.movimiento)) ||
    a.titulo.localeCompare(b.titulo, "es");
  return [...lista].sort((a, b) => {
    if (orden === "etapa") {
      const n = (p: Proyecto) => (p.etapa ? ETAPAS[p.etapa].orden : -2);
      return n(b) - n(a) || porMovimiento(a, b);
    }
    if (orden === "antiguedad") {
      // Los que no tienen fecha de ingreso van al final.
      return (fin(a.ingreso) || "9999").localeCompare(fin(b.ingreso) || "9999");
    }
    if (orden === "pais") {
      return (
        COUNTRIES[a.pais].name.localeCompare(COUNTRIES[b.pais].name, "es") ||
        porMovimiento(a, b)
      );
    }
    return porMovimiento(a, b);
  });
}

function Embudo({
  proyectos,
  elegidas,
  onChange,
}: {
  proyectos: Proyecto[];
  elegidas: string[];
  onChange: (v: string[]) => void;
}) {
  const conteo = (e: Etapa) => proyectos.filter((p) => p.etapa === e).length;
  const max = Math.max(1, ...ETAPAS_ACTIVAS.map(conteo));
  return (
    <div
      role="group"
      aria-label="Filtrar por etapa"
      className="grid grid-cols-1 gap-1 sm:grid-cols-5 sm:gap-2"
    >
      {ETAPAS_ACTIVAS.map((e) => {
        const n = conteo(e);
        const activa = elegidas.includes(e);
        return (
          <button
            key={e}
            type="button"
            aria-pressed={activa}
            onClick={() =>
              onChange(activa ? elegidas.filter((x) => x !== e) : [...elegidas, e])
            }
            className={cn(
              "flex items-center gap-3 rounded-md border px-3 py-2 text-left transition-colors sm:block",
              activa
                ? "border-accent bg-bg-mint"
                : "border-border hover:border-border-strong",
            )}
          >
            <span className="w-8 text-xl font-semibold tabular-nums sm:w-auto">{n}</span>
            <span className="text-xs leading-tight text-fg-muted sm:mt-0.5 sm:block sm:min-h-[2lh]">
              {ETAPAS[e].label}
            </span>
            <span
              aria-hidden
              className="ml-auto block h-1.5 w-20 rounded-full bg-bg-sunken sm:ml-0 sm:mt-1 sm:w-full"
            >
              <span
                className="block h-full rounded-full bg-accent"
                style={{ width: `${(n / max) * 100}%` }}
              />
            </span>
          </button>
        );
      })}
    </div>
  );
}

function Avance({ etapa }: { etapa: Etapa }) {
  const { orden } = ETAPAS[etapa];
  return (
    <span className="inline-flex items-center gap-0.5" aria-hidden>
      {ETAPAS_ACTIVAS.map((e) => (
        <span
          key={e}
          className={cn(
            "h-1.5 w-5 rounded-full",
            ETAPAS[e].orden <= orden ? "bg-accent" : "bg-border-strong",
          )}
        />
      ))}
    </span>
  );
}

function Fila({ p, hoy }: { p: Proyecto; hoy: string }) {
  const cerrado = concluido(p);
  const hasta = cerrado ? p.movimiento?.fecha : hoy;
  const meta = p.etapa ? ETAPAS[p.etapa] : undefined;
  return (
    <li className="py-5">
      <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
        <Flag code={p.pais} size={14} />
        <Link
          href={`/regulaciones/${p.slug}`}
          prefetch={false}
          className="font-semibold text-fg hover:text-accent"
        >
          {p.titulo}
        </Link>
        {estaDetenido(p, hoy) && (
          <Badge tone="180 83 9">Más de 24 meses sin movimiento</Badge>
        )}
      </div>

      <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
        {p.etapa && meta && !cerrado && <Avance etapa={p.etapa} />}
        <span className="font-medium">{meta?.label ?? "Etapa por clasificar"}</span>
        <span className="text-fg-muted">
          {[p.etapaLocal, p.camara && !p.etapaLocal.includes(p.camara) && p.camara]
            .filter(Boolean)
            .join(". ")}
        </span>
      </div>

      <dl className="mt-3 grid gap-x-8 gap-y-2.5 text-sm sm:grid-cols-[1fr_2fr]">
        <div>
          <dt className="text-xs text-fg-muted">
            {cerrado ? "Tramitación" : "Tiempo en trámite"}
          </dt>
          <dd>
            {p.ingreso?.fecha ? (
              <>
                <Duracion ingreso={p.ingreso} hasta={hasta} />
                {p.ingreso.precision !== "anio" && (
                  <span className="block text-xs text-fg-muted">
                    Ingresó {p.ingreso.precision === "dia" ? "el" : "en"}{" "}
                    {fechaLarga(p.ingreso.fecha, p.ingreso.precision)}
                  </span>
                )}
              </>
            ) : p.etapa === "sin-ingreso" ? (
              "No ha ingresado"
            ) : (
              "Fecha de ingreso sin confirmar"
            )}
          </dd>
        </div>
        <div>
          <dt className="text-xs text-fg-muted">Último movimiento</dt>
          <dd>
            {p.movimiento?.fecha ? (
              <>
                {capital(fechaLarga(p.movimiento.fecha, p.movimiento.precision))}
                {p.movimiento.que ? `: ${minuscula(p.movimiento.que)}.` : "."}{" "}
                {p.movimiento.fuente && (
                  <span className="text-xs">
                    <FuenteLink url={p.movimiento.fuente} tipo={p.movimiento.fuenteTipo} />
                  </span>
                )}
              </>
            ) : (
              "Sin fecha confirmada"
            )}
          </dd>
        </div>
        {p.proximo?.que && (!p.proximo.fecha || fin(p.proximo) >= hoy) && (
          <div className="sm:col-start-2">
            <dt className="text-xs text-fg-muted">Próximo paso</dt>
            <dd>
              {p.proximo.fecha
                ? `${capital(fechaLarga(p.proximo.fecha, p.proximo.precision))}: ${minuscula(p.proximo.que)}`
                : p.proximo.que}
              {p.proximo.calculada ? " (fecha calculada)" : ""}.{" "}
              {p.proximo.fuente && (
                <a
                  href={p.proximo.fuente}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs text-accent hover:underline"
                >
                  Fuente
                </a>
              )}
            </dd>
          </div>
        )}
      </dl>

      <div className="mt-2.5 text-xs text-fg-muted">
        Verificado el {fechaLarga(p.verificado)}.
        {p.sinConfirmar && (
          <details className="mt-1">
            <summary className="cursor-pointer hover:text-fg">
              Datos sin confirmar
            </summary>
            <p className="mt-1 max-w-2xl leading-relaxed">{p.sinConfirmar}</p>
          </details>
        )}
      </div>
    </li>
  );
}

function Duracion({ ingreso, hasta }: { ingreso: Hecho; hasta?: string }) {
  if (!hasta || !ingreso.fecha) return <>Sin fecha de término</>;
  if (ingreso.precision === "dia") return <>{duracion(ingreso.fecha, hasta)}</>;
  // Sin el día exacto, la duración es aproximada.
  if (ingreso.precision === "anio") return <>Desde {ingreso.fecha.slice(0, 4)}</>;
  return <>Cerca de {duracion(ingreso.fecha, hasta)}</>;
}

const capital = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

/** Baja la inicial tras los dos puntos, salvo en siglas y nombres de órganos. */
function minuscula(s: string): string {
  const [primera] = s.split(" ");
  return /^(El|La|Los|Las|Se|Un|Una|Vence|Votación|Nueva|Ingreso;?|Terminan|Quedó|Entró|Figuró|Publicación|Dictamen|Audiencia|Presentación)$/.test(primera)
    ? s.charAt(0).toLowerCase() + s.slice(1)
    : s;
}
