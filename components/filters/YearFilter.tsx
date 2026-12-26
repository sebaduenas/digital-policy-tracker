"use client";

import { cn } from "@/lib/utils";

interface Props {
  /** Años con fichas, de más reciente a más antiguo. */
  years: number[];
  from?: number;
  to?: number;
  onChange: (from: number | undefined, to: number | undefined) => void;
}

/** Rango de años. Elegir el mismo año en ambos extremos filtra un solo año. */
export function YearFilter({ years, from, to, onChange }: Props) {
  const active = from !== undefined || to !== undefined;
  const parse = (v: string) => (v ? Number(v) : undefined);

  return (
    <div
      role="group"
      aria-label="Filtrar por año"
      className={cn(
        "inline-flex items-center gap-1 h-9 rounded-md border px-2 text-sm transition-colors",
        active
          ? "border-accent/50 bg-accent/10 text-fg"
          : "border-border bg-bg-elevated text-fg-muted",
      )}
    >
      <span className="pl-1">Año</span>
      <YearSelect
        label="Desde el año"
        placeholder="desde"
        years={years}
        value={from}
        onChange={(v) => {
          const next = parse(v);
          onChange(next, next && to && to < next ? undefined : to);
        }}
      />
      <span aria-hidden>–</span>
      <YearSelect
        label="Hasta el año"
        placeholder="hasta"
        years={years}
        value={to}
        onChange={(v) => {
          const next = parse(v);
          onChange(next && from && from > next ? undefined : from, next);
        }}
      />
    </div>
  );
}

function YearSelect({
  label,
  placeholder,
  years,
  value,
  onChange,
}: {
  label: string;
  placeholder: string;
  years: number[];
  value?: number;
  onChange: (v: string) => void;
}) {
  // Un año llegado por la URL puede no tener fichas: se muestra igual.
  const options =
    value !== undefined && !years.includes(value)
      ? [...years, value].sort((a, b) => b - a)
      : years;
  return (
    <select
      aria-label={label}
      value={value ?? ""}
      onChange={(e) => onChange(e.target.value)}
      className="h-7 rounded bg-transparent text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
    >
      <option value="">{placeholder}</option>
      {options.map((y) => (
        <option key={y} value={y}>
          {y}
        </option>
      ))}
    </select>
  );
}
