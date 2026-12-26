import { COUNTRIES } from "@/lib/taxonomy";
import { fechaLarga, finDe, sumaDias, TIPOS_EVENTO, type Evento } from "@/lib/plazos";

export const SITE = (process.env.NEXT_PUBLIC_SITE_URL || "https://policytracker.lat")
  .trim()
  .replace(/\/+$/, "");

const esc = (s: string) =>
  s
    .replace(/\\/g, "\\\\")
    .replace(/;/g, "\\;")
    .replace(/,/g, "\\,")
    .replace(/\r?\n/g, "\\n");

/** RFC 5545: líneas de hasta 75 octetos; las siguientes empiezan con un espacio. */
function plegar(linea: string): string {
  const partes: string[] = [];
  let actual = "";
  let largo = 0;
  for (const c of linea) {
    const n = Buffer.byteLength(c);
    if (largo + n > 74) {
      partes.push(actual);
      actual = "";
      largo = 0;
    }
    actual += c;
    largo += n;
  }
  partes.push(actual);
  return partes.join("\r\n ");
}

const compacta = (fecha: string) => fecha.replace(/-/g, "");

/** Un evento sin día ni mes conocidos no se puede poner en un calendario. */
export function tieneFechaDeCalendario(e: Evento): boolean {
  return !!e.fecha && e.precision !== "anio";
}

function vevento(e: Evento): string[] {
  const fecha = e.fecha!;
  const descripcion = [
    e.precision === "mes" &&
      `Sin día fijado: la fuente solo indica ${fechaLarga(fecha, "mes")}.`,
    e.base && `Base: ${e.base}.`,
    e.nota?.replace(/\.?$/, "."),
    e.calculada && !e.nota && "Fecha calculada a partir del plazo de la norma.",
    e.fuenteTipo === "secundaria" &&
      "Fecha tomada de una fuente secundaria: falta confirmarla en la fuente oficial.",
    `Fuente: ${e.fuente}`,
    `Ficha: ${SITE}/regulaciones/${e.slug}`,
    `Verificado el ${fechaLarga(e.verificado)}.`,
  ].filter(Boolean) as string[];

  return [
    "BEGIN:VEVENT",
    `UID:${e.id}@policytracker.lat`,
    `DTSTAMP:${compacta(e.verificado)}T000000Z`,
    `DTSTART;VALUE=DATE:${compacta(fecha)}`,
    `DTEND;VALUE=DATE:${compacta(sumaDias(finDe(fecha, e.precision), 1))}`,
    `SUMMARY:${esc(`${e.titulo}: ${TIPOS_EVENTO[e.tipo].label.toLowerCase()}`)}`,
    `DESCRIPTION:${esc([e.que + ".", ...descripcion].join("\n"))}`,
    `LOCATION:${esc(COUNTRIES[e.pais].name)}`,
    `URL:${SITE}/regulaciones/${e.slug}`,
    "TRANSP:TRANSPARENT",
    "END:VEVENT",
  ];
}

export function calendario(nombre: string, eventos: Evento[]): string {
  return (
    [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:-//Policy Tracker LATAM//Calendario de vigencias//ES",
      "CALSCALE:GREGORIAN",
      "METHOD:PUBLISH",
      `X-WR-CALNAME:${esc(nombre)}`,
      "REFRESH-INTERVAL;VALUE=DURATION:P1D",
      "X-PUBLISHED-TTL:P1D",
      ...eventos.filter(tieneFechaDeCalendario).flatMap(vevento),
      "END:VCALENDAR",
    ]
      .map(plegar)
      .join("\r\n") + "\r\n"
  );
}

export function respuestaIcs(texto: string, archivo: string): Response {
  return new Response(texto, {
    headers: {
      "Content-Type": "text/calendar; charset=utf-8",
      "Content-Disposition": `inline; filename="${archivo}"`,
    },
  });
}
