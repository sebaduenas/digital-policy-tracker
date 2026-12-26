"use client";

import { useEffect, useState } from "react";

/**
 * Filtros de lista guardados en la dirección (?pais=CL,BR) para compartirlos,
 * sin volver dinámica la página.
 */
export function useFiltrosUrl<K extends string>(
  claves: readonly K[],
): [Record<K, string[]>, (clave: K, valor: string[]) => void, () => void] {
  const vacio = () =>
    Object.fromEntries(claves.map((k) => [k, [] as string[]])) as Record<K, string[]>;
  const [filtros, setFiltros] = useState<Record<K, string[]>>(vacio);

  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    if (!claves.some((k) => q.get(k))) return;
    setFiltros(
      Object.fromEntries(
        claves.map((k) => [k, (q.get(k) ?? "").split(",").filter(Boolean)]),
      ) as Record<K, string[]>,
    );
    // Solo al abrir la página: después manda el estado.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const guardar = (siguiente: Record<K, string[]>) => {
    setFiltros(siguiente);
    const q = new URLSearchParams();
    claves.forEach((k) => {
      if (siguiente[k].length) q.set(k, siguiente[k].join(","));
    });
    const s = q.toString();
    window.history.replaceState(null, "", s ? `?${s}` : window.location.pathname);
  };

  return [
    filtros,
    (clave, valor) => guardar({ ...filtros, [clave]: valor }),
    () => guardar(vacio()),
  ];
}
