import type { CountryCode } from "@/lib/taxonomy";

export interface FuenteOficial {
  name: string;
  url?: string;
  /** Aviso cuando no se encontró una edición digital oficial. */
  nota?: string;
}

/**
 * Publicaciones oficiales donde se buscan y contrastan las normas de cada país.
 * Solo diarios oficiales, bases del Estado, congresos y reguladores.
 */
export const FUENTES_OFICIALES: Record<CountryCode, FuenteOficial[]> = {
  AR: [
    { name: "InfoLEG", url: "https://servicios.infoleg.gob.ar" },
    { name: "Boletín Oficial", url: "https://www.boletinoficial.gob.ar" },
    { name: "Argentina.gob.ar, normativa", url: "https://www.argentina.gob.ar/normativa" },
    { name: "AAIP (datos personales)", url: "https://www.argentina.gob.ar/aaip/datospersonales" },
  ],
  BO: [
    { name: "Gaceta Oficial", url: "http://www.gacetaoficialdebolivia.gob.bo/" },
    { name: "Cámara de Diputados", url: "https://diputados.gob.bo/" },
  ],
  BR: [
    { name: "Planalto", url: "https://www.planalto.gov.br" },
    { name: "Câmara dos Deputados", url: "https://www.camara.leg.br" },
    { name: "Senado Federal", url: "https://www25.senado.leg.br" },
    { name: "ANPD (datos personales)", url: "https://www.gov.br/anpd/pt-br" },
  ],
  CL: [
    { name: "Ley Chile (BCN)", url: "https://www.bcn.cl/leychile" },
    { name: "Diario Oficial", url: "https://www.diariooficial.interior.gob.cl" },
    { name: "Cámara de Diputadas y Diputados", url: "https://www.camara.cl" },
    { name: "ANCI (ciberseguridad)", url: "https://anci.gob.cl/normativa/" },
    { name: "SUBTEL", url: "https://www.subtel.gob.cl" },
  ],
  CO: [
    { name: "SUIN-Juriscol", url: "https://www.suin-juriscol.gov.co" },
    {
      name: "Función Pública, gestor normativo",
      url: "https://www.funcionpublica.gov.co/eva/gestornormativo/index.php",
    },
    { name: "Senado, proyectos de ley", url: "https://leyes.senado.gov.co/" },
    { name: "CRC", url: "https://www.crcom.gov.co/es/normatividad" },
  ],
  CR: [
    { name: "La Gaceta", url: "https://www.imprentanacional.go.cr/gaceta/" },
    { name: "SINALEVI", url: "https://sinalevi.go.cr/" },
    { name: "Asamblea Legislativa", url: "https://www.asamblea.go.cr/" },
    { name: "SUTEL", url: "https://www.sutel.go.cr/" },
  ],
  CU: [
    { name: "Gaceta Oficial", url: "https://www.gacetaoficial.gob.cu/es" },
    { name: "Asamblea Nacional", url: "https://www.parlamentocubano.gob.cu/" },
  ],
  DO: [
    { name: "Consultoría Jurídica", url: "https://www.consultoria.gov.do/" },
    { name: "Presidencia, decretos", url: "https://presidencia.gob.do/decretos" },
    { name: "INDOTEL", url: "https://indotel.gob.do/" },
  ],
  EC: [
    { name: "Registro Oficial", url: "https://www.registroficial.gob.ec/" },
    {
      name: "Asamblea Nacional, leyes aprobadas",
      url: "https://www.asambleanacional.gob.ec/es/leyes-aprobadas",
    },
    { name: "SPDP (datos personales)", url: "https://spdp.gob.ec/" },
  ],
  GT: [
    { name: "Diario de Centro América", url: "https://dca.gob.gt/" },
    { name: "Congreso, iniciativas", url: "https://www.congreso.gob.gt/iniciativas" },
  ],
  HN: [
    { name: "La Gaceta", url: "https://www.lagaceta.hn/" },
    { name: "Congreso Nacional", url: "https://congresonacional.hn/" },
    { name: "CONATEL", url: "https://www.conatel.gob.hn/" },
  ],
  HT: [
    { name: "Le Moniteur", nota: "no encontramos una edición digital abierta" },
    { name: "CONATEL", url: "https://conatel.gouv.ht" },
  ],
  MX: [
    { name: "Diario Oficial de la Federación", url: "https://www.dof.gob.mx" },
    { name: "Cámara de Diputados", url: "https://www.diputados.gob.mx" },
    { name: "Senado, gaceta", url: "https://www.senado.gob.mx/66/gaceta_del_senado" },
  ],
  NI: [
    { name: "La Gaceta", url: "https://www.lagaceta.gob.ni/" },
    { name: "Asamblea Nacional", url: "https://www.asamblea.gob.ni/" },
    { name: "TELCOR", url: "https://www.telcor.gob.ni/" },
  ],
  PA: [
    { name: "Gaceta Oficial Digital", url: "https://www.gacetaoficial.gob.pa/" },
    { name: "Asamblea Nacional", url: "https://www.asamblea.gob.pa/" },
    { name: "ANTAI (datos personales)", url: "https://www.antai.gob.pa/" },
  ],
  PE: [
    { name: "El Peruano, normas legales", url: "https://diariooficial.elperuano.pe/Normas" },
    { name: "SPIJ", url: "https://spijlibre.minjus.gob.pe" },
    { name: "Congreso", url: "https://www.congreso.gob.pe" },
  ],
  PY: [
    { name: "Gaceta Oficial", url: "https://www.gacetaoficial.gov.py/" },
    { name: "Congreso, SILpy", url: "https://silpy.congreso.gov.py/" },
    { name: "CONATEL", url: "https://www.conatel.gov.py/conatel/" },
  ],
  SV: [
    { name: "Diario Oficial", url: "https://www.diariooficial.gob.sv/" },
    { name: "Asamblea Legislativa", url: "https://www.asamblea.gob.sv/" },
    { name: "Banco Central de Reserva", url: "https://www.bcr.gob.sv/regulaciones/" },
  ],
  UY: [
    { name: "IMPO", url: "https://www.impo.com.uy" },
    { name: "Parlamento", url: "https://parlamento.gub.uy" },
    {
      name: "URCDP (datos personales)",
      url: "https://www.gub.uy/unidad-reguladora-control-datos-personales/institucional/normativa",
    },
  ],
  VE: [
    { name: "Gaceta Oficial", nota: "no encontramos un sitio oficial accesible" },
    { name: "Asamblea Nacional", url: "https://www.asambleanacional.gob.ve" },
    { name: "CONATEL", url: "https://conatel.gob.ve" },
  ],
};
