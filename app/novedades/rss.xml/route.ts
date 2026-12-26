import { getNovedades, type Novedad } from "@/lib/novedades";
import { COUNTRIES } from "@/lib/taxonomy";
import { formatDate } from "@/lib/utils";

export const dynamic = "force-static";

const SITE = (process.env.NEXT_PUBLIC_SITE_URL || "https://policytracker.lat")
  .trim()
  .replace(/\/+$/, "");

/** Un lector RSS suele mostrar decenas de entradas; el resto está en la página. */
const MAX_FICHAS = 150;

const esc = (s: string) =>
  s
    // eslint-disable-next-line no-control-regex
    .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");

const rfc822 = (fecha: string) => new Date(`${fecha}T12:00:00Z`).toUTCString();

function item(titulo: string, link: string, guid: string, fecha: string, texto: string) {
  return `<item>
<title>${esc(titulo)}</title>
<link>${esc(link)}</link>
<guid isPermaLink="false">${esc(guid)}</guid>
<pubDate>${rfc822(fecha)}</pubDate>
<description>${esc(texto)}</description>
</item>`;
}

function detalle(n: Novedad) {
  if (n.tipo === "nueva" || !n.cambios.length) return n.resumen;
  return n.cambios
    .map((c) => `${c.campo}: ${c.ahora}${c.antes ? ` (antes: ${c.antes})` : ""}`)
    .join(". ");
}

export async function GET() {
  const { porFecha } = await getNovedades();

  const resumenes = porFecha.map(({ fecha, items }) => {
    const nuevas = items.filter((i) => i.tipo === "nueva").length;
    const paises = new Set(items.map((i) => i.pais)).size;
    return item(
      `${formatDate(fecha)}: ${nuevas} fichas nuevas y ${items.length - nuevas} actualizadas`,
      `${SITE}/novedades`,
      `novedades-${fecha}`,
      fecha,
      `Cambios en ${paises} ${paises === 1 ? "país" : "países"}. Lista completa en ${SITE}/novedades`,
    );
  });

  // Las fichas nuevas van primero: son lo que más interesa a quien sigue el canal.
  const fichas = porFecha
    .flatMap(({ items }) =>
      [...items].sort((a, b) => (a.tipo === b.tipo ? 0 : a.tipo === "nueva" ? -1 : 1)),
    )
    .slice(0, MAX_FICHAS)
    .map((n) =>
      item(
        `${n.tipo === "nueva" ? "Nueva" : "Actualizada"} · ${COUNTRIES[n.pais].name} · ${n.titulo}`,
        `${SITE}/regulaciones/${n.slug}`,
        `${n.id}@${n.version}`,
        n.fecha,
        detalle(n),
      ),
    );

  const ultima = porFecha[0]?.fecha;
  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
<title>Policy Tracker LATAM · Novedades</title>
<link>${SITE}/novedades</link>
<description>Fichas nuevas y actualizadas de regulación tecnológica en América Latina.</description>
<language>es</language>
<atom:link href="${SITE}/novedades/rss.xml" rel="self" type="application/rss+xml"/>
${ultima ? `<lastBuildDate>${rfc822(ultima)}</lastBuildDate>` : ""}
${[...resumenes, ...fichas].join("\n")}
</channel>
</rss>
`;

  return new Response(xml, {
    headers: { "Content-Type": "application/rss+xml; charset=utf-8" },
  });
}
