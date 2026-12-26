import { calendario, respuestaIcs } from "@/lib/ics";
import { getEventos } from "@/lib/vigencias";

export const dynamic = "force-static";

export async function GET() {
  return respuestaIcs(
    calendario("Vigencias de regulación tecnológica LATAM", await getEventos()),
    "vigencias-latam.ics",
  );
}
