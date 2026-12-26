#!/usr/bin/env python3
"""Genera content/cambios.json y content/revisiones.json desde un registro de revisión.

El registro es una carpeta con un JSON por país: una lista de fichas revisadas con
`cc`, `archivo`, `tipo` (corregida, nueva, sin-cambios, no-confirmada), `cambios`
[{campo, antes, ahora}], `fuente_tipo` y `no_confirmado`.

    python3 scripts/generar_cambios.py CARPETA_DEL_REGISTRO --fecha 2026-12-26

Solo se publican cambios de fichas que ya existen en content/regulations y cuya
`lastUpdated` coincide con la fecha de la revisión: así la página nunca anuncia algo
que el sitio todavía no muestra. Los datos de revisiones anteriores se conservan.
"""
import argparse
import collections
import json
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FICHAS = RAIZ / "content" / "regulations"
CAMBIOS = RAIZ / "content" / "cambios.json"
REVISIONES = RAIZ / "content" / "revisiones.json"


def campo(texto, nombre):
    m = re.search(rf"^{nombre}:\s*[\"']?([^\"'\n]+?)[\"']?\s*$", texto, re.M)
    return m.group(1).strip() if m else ""


def leer(ruta, defecto):
    return json.loads(ruta.read_text("utf8")) if ruta.exists() else defecto


def guardar(ruta, datos):
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("registro", type=pathlib.Path)
    ap.add_argument("--fecha", required=True, help="AAAA-MM-DD de la revisión")
    args = ap.parse_args()

    fichas = {}
    for f in FICHAS.glob("*/*.mdx"):
        cabecera = f.read_text("utf8").split("\n---", 1)[0]
        fichas[(f.parent.name, f.stem)] = {
            "slug": campo(cabecera, "slug"),
            "fecha": campo(cabecera, "lastUpdated")[:10],
        }

    cambios = leer(CAMBIOS, {})
    revisiones = leer(REVISIONES, {})
    por_pais = collections.defaultdict(dict)
    sin_ficha = []
    for archivo in sorted(args.registro.glob("*.json")):
        for r in json.loads(archivo.read_text("utf8")):
            cc = r["cc"].lower()
            nombre = pathlib.PurePosixPath(r["archivo"]).name.removesuffix(".mdx")
            ficha = fichas.get((cc, nombre))
            if not ficha:
                sin_ficha.append(f"{cc}/{nombre}")
                continue
            por_pais[cc][nombre] = r
            if r["tipo"] == "corregida" and ficha["fecha"] == args.fecha and r.get("cambios"):
                lista = [c for c in cambios.get(ficha["slug"], []) if c["fecha"] != args.fecha]
                lista.insert(0, {
                    "fecha": args.fecha,
                    "cambios": [
                        {k: str(c.get(k, "")).strip() for k in ("campo", "antes", "ahora")}
                        for c in r["cambios"]
                    ],
                })
                cambios[ficha["slug"]] = lista

    pendientes = []
    for cc, registro in por_pais.items():
        # La revisión de un país se anuncia cuando sus correcciones ya están publicadas.
        if any(
            r["tipo"] == "corregida" and fichas[(cc, n)]["fecha"] != args.fecha
            for n, r in registro.items()
        ):
            pendientes.append(cc.upper())
            continue
        total = sum(1 for c, _ in fichas if c == cc)
        no_confirmadas = sum(r["tipo"] == "no-confirmada" for r in registro.values())
        secundarias = sum(
            r["tipo"] != "no-confirmada" and r.get("fuente_tipo") == "secundaria"
            for r in registro.values()
        )
        revisiones[cc.upper()] = {
            "fecha": args.fecha,
            "fichas": total,
            "oficial": len(registro) - no_confirmadas - secundarias,
            "secundaria": secundarias,
            "noConfirmadas": no_confirmadas,
            "sinRevisar": total - len(registro),
            "conDatosPendientes": sum(bool(r.get("no_confirmado")) for r in registro.values()),
        }

    guardar(CAMBIOS, cambios)
    guardar(REVISIONES, revisiones)
    print(f"{len(cambios)} fichas con cambios; {len(revisiones)} países revisados")
    if pendientes:
        print("Con correcciones sin publicar: " + ", ".join(sorted(pendientes)), file=sys.stderr)
    if sin_ficha:
        print(f"{len(sin_ficha)} entradas sin ficha publicada (se omiten)", file=sys.stderr)


if __name__ == "__main__":
    main()
