"use client";

import * as React from "react";

const cache = new Map<string, Promise<unknown>>();

function load(url: string): Promise<unknown> {
  let pending = cache.get(url);
  if (!pending) {
    pending = fetch(url).then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    });
    // Un fallo de red no debe quedar guardado: el siguiente intento reintenta.
    pending.catch(() => cache.delete(url));
    cache.set(url, pending);
  }
  return pending;
}

/**
 * Carga un JSON estático cuando hace falta y lo comparte entre componentes.
 * Evita incrustar el índice completo en el HTML de cada página.
 */
export function useStaticJson<T>(
  url: string,
  enabled: boolean,
): { data: T | null; error: boolean } {
  const [data, setData] = React.useState<T | null>(null);
  const [error, setError] = React.useState(false);

  React.useEffect(() => {
    if (!enabled || data) return;
    let active = true;
    setError(false);
    load(url)
      .then((d) => active && setData(d as T))
      .catch(() => active && setError(true));
    return () => {
      active = false;
    };
  }, [url, enabled, data]);

  return { data, error };
}
