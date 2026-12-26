import { calendario, respuestaIcs, tieneFechaDeCalendario } from "@/lib/ics";
import { archivoNorma } from "@/lib/plazos";
import { getEventos } from "@/lib/vigencias";

export const dynamic = "force-static";
export const dynamicParams = false;

export async function generateStaticParams() {
  const eventos = (await getEventos()).filter(tieneFechaDeCalendario);
  return [...new Set(eventos.map((e) => archivoNorma(e.slug)))].map((archivo) => ({
    archivo,
  }));
}

export async function GET(
  _req: Request,
  { params }: { params: Promise<{ archivo: string }> },
) {
  const { archivo } = await params;
  const eventos = (await getEventos()).filter((e) => archivoNorma(e.slug) === archivo);
  if (!eventos.length) return new Response("No encontrado", { status: 404 });
  return respuestaIcs(calendario(eventos[0].titulo, eventos), archivo);
}
