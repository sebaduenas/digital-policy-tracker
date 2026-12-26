import { calendario, respuestaIcs } from "@/lib/ics";
import { COUNTRIES, COUNTRY_CODES } from "@/lib/taxonomy";
import { getEventos } from "@/lib/vigencias";

export const dynamic = "force-static";
export const dynamicParams = false;

export function generateStaticParams() {
  return COUNTRY_CODES.map((c) => ({ archivo: `${c.toLowerCase()}.ics` }));
}

export async function GET(
  _req: Request,
  { params }: { params: Promise<{ archivo: string }> },
) {
  const { archivo } = await params;
  const code = COUNTRY_CODES.find((c) => `${c.toLowerCase()}.ics` === archivo);
  if (!code) return new Response("No encontrado", { status: 404 });
  const eventos = (await getEventos()).filter((e) => e.pais === code);
  return respuestaIcs(
    calendario(`Vigencias de regulación tecnológica: ${COUNTRIES[code].name}`, eventos),
    `vigencias-${archivo}`,
  );
}
