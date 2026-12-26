#!/usr/bin/env python3
"""Revisa public/texts: separa los textos que sí traen la norma de los que no.

Uso:
    python3 scripts/validar_textos.py            # informe
    python3 scripts/validar_textos.py --depurar  # saca del manifest y del disco
                                                 # los que no traen la norma

Un texto se descarta cuando es demasiado corto, es un binario leído como texto
o figura en SIN_NORMA (se leyó y solo trae el menú, la portada o una noticia
del sitio de origen). Los que perdieron tildes o eñes al extraerse se conservan
con una nota visible en la ficha.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

TEXTS = Path(__file__).resolve().parent.parent / "public" / "texts"
MANIFEST = TEXTS / "_manifest.json"
FAILURES = TEXTS / "_failures.json"

MIN_CHARS = 700

# Revisados a mano el 26-dic-2026.
SIN_NORMA = {
    "ar/comunicacion-bcra-a-7783-ciberresiliencia": "portada de la norma, sin su texto",
    "ar/decreto-577-2017-comite-ciberseguridad": "resumen, sin el texto",
    "ar/decreto-892-2017-firma-digital-remota": "resumen, sin el texto",
    "br/anpd-resolucao-4-2023-sancoes": "página de descarga del PDF",
    "br/plano-brasileiro-ia-2024-2028": "página del ministerio, sin el plan",
    "cl/politica-nacional-ciberseguridad-2023-2028": "página de presentación, sin la política",
    "cl/politica-nacional-ia-2024-2030": "página de presentación, sin la política",
    "cr/estrategia-nacional-ia-2024-2027": "página de presentación, sin la estrategia",
    "cu/decreto-ley-370-2018-informatizacion": "página de la Gaceta, sin el texto",
    "cu/ley-151-2022-codigo-penal": "página de la Gaceta, sin el texto",
    "cu/ley-162-2023-comunicacion-social": "página de la Gaceta, sin el texto",
    "cu/resolucion-105-2021-incidentes-ciberseguridad": "página de la Gaceta, sin el texto",
    "cu/resolucion-128-2019-seguridad-tic": "página de la Gaceta, sin el texto",
    "do/decreto-313-22-estrategia-ciberseguridad-2030": "página de descarga del PDF",
    "do/decreto-527-21-agenda-digital-2030": "página de descarga del PDF",
    "do/decreto-54-21-ogtic": "página de descarga del PDF",
    "do/ley-172-proteccion-datos": "otra página del Banco Central",
    "do/proyecto-ley-ciberseguridad-2024": "noticia del Senado",
    "do/proyecto-ley-inteligencia-artificial-2024": "noticia del Senado",
    "ec/adhesion-convenio-budapest": "noticia de la Cancillería",
    "ec/codigo-economia-social-conocimientos-ingenios": "portada de WIPO Lex",
    "ec/proyecto-ley-organica-ia": "página de la Asamblea, sin el texto",
    "hn/ley-firmas-electronicas-decreto-149-2013": "página de descarga del PDF",
    "ht/code-penal-2025": "nota de prensa",
    "ht/decret-2020-carte-identification-nationale-unique-cinu": "nota de prensa",
    "ht/decret-droit-auteur-2005": "portada de WIPO Lex",
    "pa/decreto-709-csirt-panama": "PDF leído como texto",
    "pa/estrategia-nacional-ciberseguridad-2021-2024": "noticia sobre la estrategia",
    "pa/estrategia-nacional-ia-senacyt": "noticia sobre la estrategia",
    "pa/ley-64-derecho-autor-2012": "PDF escaneado: solo se leyeron los encabezados",
    "pe/decreto-supremo-052-2008-reglamento-firma-digital": "página de descarga del PDF",
    "pe/decreto-supremo-098-2025-modifica-reglamento-gobierno-digital": "página de descarga del PDF",
    "pe/ley-29733-proteccion-datos-personales": "página de descarga del PDF",
    "pe/ley-30999-ciberdefensa": "página de descarga del PDF",
    "py/estrategia-nacional-ciberseguridad-2025-2028": "noticia sobre la estrategia",
    "uy/estrategia-nacional-ciberseguridad-2024-2030": "página de presentación, sin la estrategia",
    "uy/estrategia-nacional-ia-2024-2030": "página de presentación, sin la estrategia",
    "ve/constitucion-1999-derechos-digitales": "página de la Asamblea, sin el texto",
    "ve/ley-contra-el-odio": "página de la Asamblea, sin el texto",
    "ve/ley-organica-telecomunicaciones-2011": "página de CONATEL, sin el texto",
    "ve/ley-resorte-medios-electronicos": "página de la Asamblea, sin el texto",
}

NOTA_CARACTERES = (
    "Al extraerlo se perdieron tildes, eñes u otros signos: "
    "coteja con la fuente oficial"
)
PALABRA_ROTA = re.compile(
    r"(?:informaci|protecci|secci|disposici|resoluci|publicaci|comunicaci) n\b"
    r"|\bart culo|\bRep blica",
    re.I,
)


def motivo_descarte(slug: str, texto: str) -> str | None:
    if slug in SIN_NORMA:
        return SIN_NORMA[slug]
    if texto.lstrip().startswith("%PDF"):
        return "PDF leído como texto"
    if len(texto) < MIN_CHARS:
        return "texto vacío o casi vacío"
    return None


def caracteres_rotos(texto: str) -> bool:
    return texto.count("\ufffd") > 2 or len(PALABRA_ROTA.findall(texto)) > 2


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--depurar", action="store_true")
    args = ap.parse_args()

    manifest = json.loads(MANIFEST.read_text("utf8"))
    failures = json.loads(FAILURES.read_text("utf8"))
    descartes, rotos = {}, []
    for slug in sorted(manifest):
        path = TEXTS / f"{slug}.txt"
        texto = path.read_text("utf8") if path.exists() else ""
        motivo = motivo_descarte(slug, texto)
        if motivo:
            descartes[slug] = motivo
        elif caracteres_rotos(texto):
            rotos.append(slug)

    print(f"{len(manifest)} textos: {len(descartes)} sin la norma, "
          f"{len(rotos)} con caracteres perdidos")
    for slug, motivo in descartes.items():
        print(f"  - {slug}: {motivo}")

    if not args.depurar:
        return
    for slug, motivo in descartes.items():
        entry = manifest.pop(slug)
        (TEXTS / f"{slug}.txt").unlink(missing_ok=True)
        failures = [f for f in failures if f["slug"] != slug]
        failures.append({"slug": slug, "source": entry["source"],
                         "reason": "no_norm_text", "details": motivo})
    for slug in rotos:
        manifest[slug]["notes"] = NOTA_CARACTERES
    failures.sort(key=lambda f: f["slug"])
    for path, data in ((MANIFEST, manifest), (FAILURES, failures)):
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf8")


if __name__ == "__main__":
    main()
