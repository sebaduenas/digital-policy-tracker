import { calendario, respuestaIcs } from "@/lib/ics";
import { AREA_KEYS, AREAS } from "@/lib/taxonomy";
import { getEventos } from "@/lib/vigencias";

export const dynamic = "force-static";
export const dynamicParams = false;

export function generateStaticParams() {
  return AREA_KEYS.map((a) => ({ archivo: `${a}.ics` }));
}

export async function GET(
  _req: Request,
  { params }: { params: Promise<{ archivo: string }> },
) {
  const { archivo } = await params;
  const area = AREA_KEYS.find((a) => `${a}.ics` === archivo);
  if (!area) return new Response("No encontrado", { status: 404 });
  const eventos = (await getEventos()).filter((e) => e.materias.includes(area));
  return respuestaIcs(
    calendario(`Vigencias de regulación tecnológica: ${AREAS[area].name}`, eventos),
    `vigencias-${archivo}`,
  );
}
