"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Check, ChevronDown, Copy, Download, ExternalLink } from "lucide-react";
import { DetalleRespuesta } from "@/components/comparador/DetalleRespuesta";
import { FilterPopover } from "@/components/filters/FilterPopover";
import { Badge } from "@/components/ui/Badge";
import { Flag } from "@/components/ui/Flag";
import {
  ALCANCES,
  diaAnterior,
  fechaCorta,
  RESULTADOS,
  usd,
  type FilaPais,
  type Orden,
  type Pregunta,
  type Respuesta,
} from "@/lib/comparador";
import type { FichasPorPais } from "@/lib/comparador-datos";
import { COUNTRIES, type CountryCode } from "@/lib/taxonomy";
import { useFiltrosUrl } from "@/lib/use-filtros-url";
import { cn } from "@/lib/utils";

const CLAVES = ["pais", "orden"] as const;

interface Grupo {
  clave: string;
  titulo?: string;
  ayuda?: string;
  filas: FilaPais[];
}

export function PreguntaClient({
  materia,
  pregunta,
  preguntas,
  filas,
  fichas,
}: {
  materia: string;
  pregunta: Pregunta;
  preguntas: { id: string; titulo: string }[];
  filas: FilaPais[];
  fichas: FichasPorPais;
}) {
  const router = useRouter();
  const [filtros, setFiltro] = useFiltrosUrl(CLAVES);
  const [abiertos, setAbiertos] = React.useState<CountryCode[]>([]);

  const conNumero = pregunta.tipo !== "categoria";
  const inicial: Orden = pregunta.ordenInicial ?? "asc";
  const pedido = filtros.orden[0];
  const orden: Orden =
    pedido === "pais" || (conNumero && (pedido === "asc" || pedido === "desc"))
      ? pedido
      : inicial;

  // Un enlace con #CL llega con ese país abierto.
  React.useEffect(() => {
    const code = window.location.hash.slice(1).toUpperCase();
    if (!(code in COUNTRIES)) return;
    setAbiertos([code as CountryCode]);
    document.getElementById(code)?.scrollIntoView({ block: "center" });
  }, []);

  const visibles = filtros.pais.length
    ? filas.filter((f) => filtros.pais.includes(f.pais))
    : filas;
  const grupos = agrupar(visibles, pregunta, orden);
  const maximo = Math.max(
    0,
    ...visibles.flatMap((f) => [f.hoy.orden ?? 0, f.futuro?.orden ?? 0]),
  );
  const conBarra =
    (pregunta.tipo === "multa" || pregunta.tipo === "plazo") && maximo > 0;

  const consulta = filtros.pais.length ? `?pais=${filtros.pais.join(",")}` : "";
  const ruta = (id: string) => `/comparar/${materia}/${id}${consulta}`;
  const opciones: [Orden, string][] = conNumero
    ? [
        ["asc", "De menor a mayor"],
        ["desc", "De mayor a menor"],
        ["pais", "Por país"],
      ]
    : [
        ["asc", "Por respuesta"],
        ["pais", "Por país"],
      ];

  return (
    <div className="grid gap-8 lg:grid-cols-[15rem_minmax(0,1fr)] lg:gap-12">
      <div className="lg:hidden">
        <label htmlFor="pregunta" className="mb-1.5 block text-sm font-medium">
          Pregunta
        </label>
        <select
          id="pregunta"
          value={pregunta.id}
          onChange={(e) => router.push(ruta(e.target.value))}
          className="h-11 w-full rounded-md border border-border-strong bg-bg-elevated px-3 text-base text-fg"
        >
          {preguntas.map((p) => (
            <option key={p.id} value={p.id}>
              {p.titulo}
            </option>
          ))}
        </select>
      </div>

      <nav aria-label="Preguntas" className="hidden lg:block">
        <ul className="sticky top-24 space-y-0.5 border-l border-border">
          {preguntas.map((p) => (
            <li key={p.id}>
              <Link
                href={ruta(p.id)}
                scroll={false}
                aria-current={p.id === pregunta.id ? "page" : undefined}
                className={cn(
                  "-ml-px block border-l-2 py-1.5 pl-4 text-sm leading-snug transition-colors",
                  p.id === pregunta.id
                    ? "border-accent font-semibold text-fg"
                    : "border-transparent text-fg-muted hover:text-fg",
                )}
              >
                {p.titulo}
              </Link>
            </li>
          ))}
        </ul>
      </nav>

      <div className="min-w-0">
        <h2 className="text-2xl font-semibold leading-snug tracking-tight">
          {pregunta.pregunta}
        </h2>
        <p className="mt-2 max-w-2xl leading-relaxed">{pregunta.resumen}</p>

        <div className="mt-6 flex flex-wrap items-center gap-2">
          <FilterPopover
            label="País"
            options={Object.entries(COUNTRIES).map(([code, c]) => ({
              value: code,
              label: c.name,
              icon: <Flag code={code} size={14} />,
            }))}
            selected={filtros.pais}
            onChange={(v) => setFiltro("pais", v)}
          />
          <label className="sr-only" htmlFor="orden">
            Orden
          </label>
          <select
            id="orden"
            value={orden}
            onChange={(e) =>
              setFiltro("orden", e.target.value === inicial ? [] : [e.target.value])
            }
            className="h-9 rounded-md border border-border bg-bg-elevated px-2.5 text-sm text-fg"
          >
            {opciones.map(([k, etiqueta]) => (
              <option key={k} value={k}>
                {etiqueta}
              </option>
            ))}
          </select>
          <CopiarEnlace />
          <a
            href={`/comparar/${materia}/csv/${pregunta.id}.csv`}
            download
            className="inline-flex h-9 items-center gap-1.5 rounded-md border border-border bg-bg-elevated px-3 text-sm text-fg transition-colors hover:border-accent/60"
          >
            <Download className="h-3.5 w-3.5" aria-hidden />
            CSV
          </a>
        </div>

        <div className="mt-6 space-y-9">
          {grupos.map((g) => (
            <section key={g.clave} aria-label={g.titulo ?? "Países"}>
              {g.titulo && (
                <h3 className="text-base font-semibold tracking-tight">
                  {g.titulo}{" "}
                  <span className="font-normal tabular-nums text-fg-muted">
                    {g.filas.length}
                  </span>
                </h3>
              )}
              {g.ayuda && (
                <p className="mt-1 max-w-2xl text-sm text-fg-muted">{g.ayuda}</p>
              )}
              <ul className="mt-2 divide-y divide-border border-y border-border">
                {g.filas.map((f) => (
                  <Fila
                    key={f.pais}
                    fila={f}
                    fichas={fichas}
                    maximo={conBarra ? maximo : 0}
                    abierto={abiertos.includes(f.pais)}
                    onToggle={() =>
                      setAbiertos((a) =>
                        a.includes(f.pais)
                          ? a.filter((c) => c !== f.pais)
                          : [...a, f.pais],
                      )
                    }
                  />
                ))}
              </ul>
            </section>
          ))}
        </div>
      </div>
    </div>
  );
}

function agrupar(filas: FilaPais[], p: Pregunta, orden: Orden): Grupo[] {
  const porNombre = [...filas].sort((a, b) =>
    COUNTRIES[a.pais].name.localeCompare(COUNTRIES[b.pais].name, "es"),
  );
  if (orden === "pais") return [{ clave: "todos", filas: porNombre }];

  const tomar = (f: (r: Respuesta) => boolean) => porNombre.filter((x) => f(x.hoy));
  const esParcial = (r: Respuesta) =>
    r.resultado === "dato" && !p.alcanceEnValor && r.alcance !== "general";
  const esGeneral = (r: Respuesta) => r.resultado === "dato" && !esParcial(r);
  const signo = orden === "desc" ? -1 : 1;
  const porOrden = (a: FilaPais, b: FilaPais) =>
    signo * ((a.hoy.orden ?? Infinity) - (b.hoy.orden ?? Infinity));

  const grupos: Grupo[] = [];
  if (p.tipo === "categoria") {
    for (const v of p.valores) {
      grupos.push({
        clave: v.id,
        titulo: v.etiqueta,
        filas: tomar((r) => esGeneral(r) && r.valor === v.id),
      });
    }
  } else {
    grupos.push({
      clave: "con-numero",
      titulo:
        p.tipo === "multa"
          ? "Tope convertible a dólares"
          : p.tipo === "plazo"
            ? "Plazo numérico"
            : "Edad fijada por la norma",
      filas: tomar((r) => esGeneral(r) && r.orden != null).sort(porOrden),
    });
    grupos.push({
      clave: "sin-numero",
      titulo:
        p.tipo === "multa"
          ? "Tope sin conversión a dólares"
          : (p.valores.find((v) => v.id === "sin-numero")?.etiqueta ?? "Sin número"),
      filas: tomar((r) => esGeneral(r) && r.orden == null),
    });
  }
  grupos.push({
    clave: "parcial",
    titulo: "Regla solo para un sector o para el sector público",
    ayuda:
      "No obliga a los privados de cualquier sector, así que no se ordena junto a las anteriores.",
    filas: tomar(esParcial),
  });
  for (const k of ["no-regula", "sin-norma", "no-verificado"] as const) {
    grupos.push({
      clave: k,
      titulo: RESULTADOS[k].titulo,
      ayuda: RESULTADOS[k].definicion,
      filas: tomar((r) => r.resultado === k),
    });
  }
  return grupos.filter((g) => g.filas.length);
}

function Fila({
  fila,
  fichas,
  maximo,
  abierto,
  onToggle,
}: {
  fila: FilaPais;
  fichas: FichasPorPais;
  maximo: number;
  abierto: boolean;
  onToggle: () => void;
}) {
  const { pais, hoy, futuro } = fila;
  const nombre = COUNTRIES[pais].name;
  const idDetalle = `detalle-${pais}`;
  return (
    <li id={pais} className="scroll-mt-24 py-3.5">
      <div className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-4 gap-y-2 sm:grid-cols-[10.5rem_minmax(0,1fr)_auto]">
        <p className="flex items-center gap-2 self-start font-medium">
          <Flag code={pais} size={14} />
          {nombre}
        </p>
        <div className="order-last col-span-2 min-w-0 space-y-3 sm:order-none sm:col-span-1">
          <Linea
            r={hoy}
            maximo={maximo}
            cuando={
              futuro?.rigeDesde
                ? `Hasta el ${fechaCorta(diaAnterior(futuro.rigeDesde))}`
                : undefined
            }
          />
          {futuro?.rigeDesde && (
            <Linea
              r={futuro}
              maximo={maximo}
              cuando={`Desde el ${fechaCorta(futuro.rigeDesde)}`}
            />
          )}
        </div>
        <button
          type="button"
          aria-expanded={abierto}
          aria-controls={idDetalle}
          onClick={onToggle}
          className="inline-flex h-8 items-center gap-1 self-start rounded-md px-2 text-xs text-fg-muted transition-colors hover:bg-bg-sunken hover:text-fg"
        >
          {abierto ? "Cerrar" : "Detalle"}
          <span className="sr-only"> de {nombre}</span>
          <ChevronDown
            className={cn("h-3.5 w-3.5 transition-transform", abierto && "rotate-180")}
            aria-hidden
          />
        </button>
      </div>
      <div id={idDetalle} hidden={!abierto} className="sm:pl-[11.5rem]">
        <DetalleRespuesta r={hoy} ficha={fichas[pais]?.hoy} />
        {futuro?.rigeDesde && (
          <DetalleRespuesta
            r={futuro}
            ficha={fichas[pais]?.futuro}
            titulo={`Desde el ${fechaCorta(futuro.rigeDesde)}`}
          />
        )}
      </div>
    </li>
  );
}

function Linea({
  r,
  maximo,
  cuando,
}: {
  r: Respuesta;
  maximo: number;
  cuando?: string;
}) {
  const dato = r.resultado === "dato";
  return (
    <div>
      {cuando && <p className="mb-0.5 text-xs font-medium text-fg-muted">{cuando}</p>}
      <p className="flex flex-wrap items-baseline gap-x-2.5 gap-y-1 leading-snug">
        <span
          className={cn(
            dato && "font-semibold",
            r.resultado === "no-regula" && "text-fg-muted",
            r.resultado === "sin-norma" && "italic text-fg-muted",
          )}
        >
          {r.resultado === "no-verificado" ? (
            <Badge tone="180 83 9">No verificado</Badge>
          ) : (
            r.texto
          )}
        </span>
        {r.multa?.usd != null && (
          <span className="text-sm tabular-nums text-fg-muted">≈ {usd(r.multa.usd)}</span>
        )}
        {dato && r.alcance && r.alcance !== "general" && (
          <Badge>{ALCANCES[r.alcance]}</Badge>
        )}
      </p>
      {maximo > 0 && r.orden != null && (
        <div aria-hidden className="mt-1.5 h-1.5 max-w-md rounded-full bg-bg-sunken">
          <div
            className={cn(
              "h-full min-w-[3px] rounded-full",
              r.alcance === "general" ? "bg-accent" : "bg-fg-muted/40",
            )}
            style={{ width: `${(r.orden / maximo) * 100}%` }}
          />
        </div>
      )}
      {dato && r.url && (
        <a
          href={r.url}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-1 inline-flex items-center gap-1 text-xs hover:underline"
        >
          {r.norma}, {r.articulo}
          <ExternalLink className="h-3 w-3 shrink-0" aria-hidden />
        </a>
      )}
    </div>
  );
}

function CopiarEnlace() {
  const [copiado, setCopiado] = React.useState(false);
  const copiar = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopiado(true);
      window.setTimeout(() => setCopiado(false), 2000);
    } catch {
      // Sin permiso para copiar: la dirección del navegador ya es la misma.
    }
  };
  return (
    <button
      type="button"
      onClick={copiar}
      className="inline-flex h-9 items-center gap-1.5 rounded-md border border-border bg-bg-elevated px-3 text-sm text-fg transition-colors hover:border-accent/60"
    >
      {copiado ? (
        <Check className="h-3.5 w-3.5" aria-hidden />
      ) : (
        <Copy className="h-3.5 w-3.5" aria-hidden />
      )}
      <span aria-live="polite">{copiado ? "Copiado" : "Copiar enlace"}</span>
    </button>
  );
}
