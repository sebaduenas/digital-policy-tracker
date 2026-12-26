import { ExternalLink } from "lucide-react";
import type { FuenteTipo } from "@/lib/plazos";

const ETIQUETA: Record<FuenteTipo, string> = {
  oficial: "Fuente oficial",
  secundaria: "Fuente secundaria",
  ficha: "Fuente de la ficha",
};

export function FuenteLink({ url, tipo = "ficha" }: { url: string; tipo?: FuenteTipo }) {
  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      className="inline-flex items-center gap-1 text-accent hover:underline"
    >
      {ETIQUETA[tipo]}
      <ExternalLink className="h-3 w-3" aria-hidden />
    </a>
  );
}
