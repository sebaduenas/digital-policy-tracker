"use client";

import { useEffect, useState } from "react";
import { hoyEnSantiago } from "@/lib/plazos";

/**
 * Las páginas son estáticas: parten con la fecha en que se construyeron y la
 * corrigen al abrirse, para que "próximas" y "hace" no queden viejos.
 */
export function useHoy(inicial: string): string {
  const [hoy, setHoy] = useState(inicial);
  useEffect(() => setHoy(hoyEnSantiago()), []);
  return hoy;
}
