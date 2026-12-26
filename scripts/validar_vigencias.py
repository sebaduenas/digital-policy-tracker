#!/usr/bin/env python3
"""Valida content/vigencias.json y content/tramitacion.json y su coherencia con las fichas.

Uso: python3 scripts/validar_vigencias.py
Sale con error si algo rompe la página. Los avisos no detienen nada.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FICHAS = RAIZ / "content" / "regulations"
TIPOS = {"etapa", "plazo", "condicionada"}
PRECISION = {"dia", "mes", "anio"}
FUENTES = {"oficial", "secundaria", "ficha"}
ETAPAS = {
    "sin-ingreso", "ingreso", "comision", "informe",
    "primera-aprobacion", "aprobado", "ley", "archivado",
}
errores, avisos = [], []


def campo(texto, nombre):
    m = re.search(rf"^{nombre}:\s*[\"']?([^\"'\n#]+)", texto, re.M)
    return m.group(1).strip() if m else None


def fecha_ok(valor):
    try:
        date.fromisoformat(valor)
        return True
    except (TypeError, ValueError):
        return False


def revisar(slug, nombre, dato, fuente=True):
    if "fecha" in dato and not fecha_ok(dato["fecha"]):
        errores.append(f"{slug} {nombre}: fecha inválida {dato['fecha']!r}")
    if dato.get("precision", "dia") not in PRECISION:
        errores.append(f"{slug} {nombre}: precisión {dato['precision']!r}")
    if fuente or "fuente" in dato:
        if not re.match(r"^https?://\S+$", dato.get("fuente", "")):
            errores.append(f"{slug} {nombre}: falta la fuente")
    if fuente and dato.get("fuenteTipo") not in FUENTES:
        errores.append(f"{slug} {nombre}: fuenteTipo {dato.get('fuenteTipo')!r}")


fichas = {}
for ruta in FICHAS.glob("*/*.mdx"):
    cabeza = ruta.read_text(encoding="utf8").split("\n---", 1)[0]
    fichas[campo(cabeza, "slug")] = {
        k: campo(cabeza, k)
        for k in ("effectiveDate", "introductionDate", "lastUpdated", "status", "normType")
    }

vistos = set()
for e in json.loads((RAIZ / "content" / "vigencias.json").read_text(encoding="utf8")):
    slug = e["slug"]
    if slug in vistos:
        errores.append(f"{slug}: repetida en vigencias")
    vistos.add(slug)
    general = e.get("general")
    if general:
        revisar(slug, "general", general)
    ids = [h.get("id") for h in e["hitos"]]
    if None in ids or len(set(ids)) != len(ids):
        errores.append(f"{slug}: ids de hitos vacíos o repetidos")
    for h in e["hitos"]:
        revisar(slug, h.get("id"), h)
        if h["tipo"] not in TIPOS:
            errores.append(f"{slug}: tipo {h['tipo']!r}")
        if h["tipo"] == "condicionada" and ("fecha" in h or not h.get("condicion")):
            errores.append(f"{slug}: una condicionada lleva condición y no fecha")
        if h["tipo"] != "condicionada" and "fecha" not in h:
            errores.append(f"{slug}: hito sin fecha")
    ficha = fichas.get(slug)
    if not ficha:
        avisos.append(f"{slug}: vigencia sin ficha")
    elif general and ficha["effectiveDate"] and ficha["effectiveDate"] != general["fecha"]:
        avisos.append(
            f"{slug}: la ficha dice {ficha['effectiveDate']} y vigencias.json {general['fecha']}"
        )

vistos = set()
for e in json.loads((RAIZ / "content" / "tramitacion.json").read_text(encoding="utf8")):
    slug = e["slug"]
    if slug in vistos:
        errores.append(f"{slug}: repetido en tramitación")
    vistos.add(slug)
    if e["etapa"] not in ETAPAS:
        errores.append(f"{slug}: etapa {e['etapa']!r}")
    if not fecha_ok(e.get("verificado")):
        errores.append(f"{slug}: falta verificado")
    for k in ("ingreso", "movimiento"):
        if k in e:
            revisar(slug, k, e[k])
    if "proximo" in e:
        revisar(slug, "proximo", e["proximo"], fuente=False)
    ficha = fichas.get(slug)
    if not ficha:
        avisos.append(f"{slug}: tramitación sin ficha")
    elif (ficha["lastUpdated"] or "")[:10] > e["verificado"]:
        avisos.append(f"{slug}: la ficha es más nueva; revisar la etapa")

for slug, f in fichas.items():
    if (f["normType"] or "").startswith("proyecto") and slug not in vistos:
        avisos.append(f"{slug}: proyecto sin etapa clasificada")

for a in avisos:
    print("aviso:", a)
for x in errores:
    print("error:", x)
print(f"{len(errores)} errores, {len(avisos)} avisos")
sys.exit(1 if errores else 0)
