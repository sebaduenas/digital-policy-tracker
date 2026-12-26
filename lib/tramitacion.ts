import tramitacionJson from "@/content/tramitacion.json";
import { loadRegulations } from "@/lib/content";
import type { Regulation } from "@/lib/schemas/regulation";
import type { Area, CountryCode, NormType } from "@/lib/taxonomy";
import {
  PRIMERA_REVISION,
  type Etapa,
  type Hecho,
  type Precision,
  type Proyecto,
} from "@/lib/plazos";

/** Ver content/README-vigencias-tramitacion.md. */
interface EntradaTramitacion {
  slug: string;
  etapa: Etapa;
  etapaLocal: string;
  camaraActual?: string;
  ingreso?: Partial<Hecho>;
  movimiento?: Partial<Hecho>;
  proximo?: Partial<Hecho>;
  verificado: string;
  noConfirmado?: string;
}

const entradas = new Map(
  (tramitacionJson as unknown as EntradaTramitacion[]).map((e) => [e.slug, e]),
);

/** Los tratados siguen un camino propio (firma y ratificación) y no se comparan. */
function esProyecto(r: Regulation) {
  return (
    r.normType !== "tratado-internacional" &&
    (r.normType.startsWith("proyecto") ||
      r.status === "proyecto-en-discusion" ||
      r.status === "aprobado-pendiente-promulgacion" ||
      r.status === "veto-pendiente")
  );
}

const hecho = (h?: Partial<Hecho>): Hecho | undefined =>
  h ? { ...h, precision: (h.precision ?? "dia") as Precision } : undefined;

function proyectoDe(r: Regulation): Proyecto {
  const e = entradas.get(r.slug);
  const revisada = r.lastUpdated.slice(0, 10);
  const comun = {
    slug: r.slug,
    titulo: r.shortTitle,
    numero: r.legislativeFile?.boletinNumber,
    pais: r.country as CountryCode,
    materias: r.areas as Area[],
    tipoNorma: r.normType as NormType,
  };

  // Manda lo último que se verificó: si la ficha es más nueva que la entrada,
  // la etapa normalizada pudo cambiar y queda por clasificar.
  if (e && e.verificado >= revisada) {
    return {
      ...comun,
      etapa: e.etapa,
      etapaLocal: e.etapaLocal,
      camara: e.camaraActual,
      ingreso: hecho(e.ingreso),
      movimiento: hecho(e.movimiento),
      proximo: hecho(e.proximo),
      verificado: e.verificado,
      sinConfirmar: e.noConfirmado,
    };
  }

  const url = r.legislativeFile?.url ?? r.officialUrl;
  return {
    ...comun,
    etapaLocal: r.legislativeFile?.currentStage ?? "",
    ingreso: r.introductionDate
      ? { fecha: r.introductionDate, precision: "dia", fuente: url, fuenteTipo: "ficha" }
      : hecho(e?.ingreso),
    movimiento: r.lastStatusChange
      ? { fecha: r.lastStatusChange, precision: "dia", fuente: url, fuenteTipo: "ficha" }
      : undefined,
    verificado: revisada,
  };
}

export async function getProyectos(): Promise<Proyecto[]> {
  const all = await loadRegulations();
  return all
    .filter(
      (r) =>
        esProyecto(r) &&
        (entradas.has(r.slug) || r.lastUpdated.slice(0, 10) >= PRIMERA_REVISION),
    )
    .map(proyectoDe);
}
