/**
 * Primera revisión que asignó el nivel con los criterios de abajo. Las fichas
 * anteriores no lo muestran, porque el suyo no se contrastó.
 */
const PRIMERA_REVISION = "2026-12-26";

export function muestraConfianza(lastUpdated: string): boolean {
  return lastUpdated.slice(0, 10) >= PRIMERA_REVISION;
}

export const CONFIDENCE = {
  alto: {
    label: "Alto",
    short: "Contrastada con una publicación oficial",
    description:
      "los datos principales (título, fechas, estado y contenido) se contrastaron con el texto o la publicación oficial de la norma.",
  },
  medio: {
    label: "Medio",
    short: "Algún dato relevante sin confirmar en fuente oficial",
    description:
      "la ficha se revisó, pero algún dato relevante no se pudo confirmar en una fuente oficial.",
  },
  bajo: {
    label: "Bajo",
    short: "Ficha preliminar",
    description:
      "ficha preliminar: es nueva y espera la revisión del editor, o sus datos principales no se pudieron confirmar.",
  },
} as const;
