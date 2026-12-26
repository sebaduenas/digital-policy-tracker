#!/usr/bin/env python3
"""Paso de revisión: ver la cola, guardar borradores, registrar decisiones y publicar.

    cola.py --datos RUTA ver [--max 20] [--todo]
    cola.py --datos RUTA descartar ID [ID...] --porque "motivo"
    cola.py --datos RUTA borrador ID archivo.mdx
    cola.py --datos RUTA publicar ID [ID...] --aprobacion "palabras del editor y fecha"
    cola.py --datos RUTA asistido CC          (anota la revisión mensual de un país)

`publicar` solo copia el borrador a content/regulations de esta copia de
trabajo. Después viene el camino normal: rama, PR, vista previa y merge.
Sin las palabras de aprobación del editor no hace nada.
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

from catalogo import FICHAS, _campo, leer_fichas
from vigilar import ASISTIDOS, guardar_json, leer_json

OBLIGATORIOS = ["id", "slug", "officialTitle", "shortTitle", "citation", "country", "areas", "status", "normType", "summary", "officialUrl",
                "editor", "lastUpdated", "version", "confidenceLevel"]


def revisar_borrador(texto: str, cc: str) -> list[str]:
    """Errores que impedirían publicar. La validación completa la hace el build."""
    m = re.match(r"---\n(.*?)\n---\n(.*)", texto, re.S)
    if not m:
        return ["no tiene encabezado"]
    fm, cuerpo = m[1], m[2]
    errores = [f"falta {k}" for k in OBLIGATORIOS if not re.search(rf"^{k}:", fm, re.M)]
    if _campo(fm, "country").lower() != cc:
        errores.append("el país no coincide con el del candidato")
    if not re.fullmatch(rf"{cc}/[a-z0-9-]+", _campo(fm, "slug")):
        errores.append("slug con formato inválido")
    if not re.fullmatch(rf"{cc}-[a-z0-9-]+", _campo(fm, "id")):
        errores.append("id con formato inválido")
    if not _campo(fm, "officialUrl").startswith("http"):
        errores.append("sin enlace oficial")
    if len(_campo(fm, "summary")) < 60:
        errores.append("resumen demasiado corto")
    if not re.search(r"^sources:\n\s+-", fm, re.M):
        errores.append("sin fuentes")
    if not re.search(r"^publicationDate:|^introductionDate:", fm, re.M):
        errores.append("sin fecha de publicación ni de ingreso")
    if len(cuerpo.strip()) < 200:
        errores.append("cuerpo demasiado corto")
    if "POR CONFIRMAR" in texto:
        errores.append("quedan datos marcados POR CONFIRMAR")
    return errores


def main() -> int:
    ap = argparse.ArgumentParser(description="Revisión de la cola de candidatos.")
    ap.add_argument("--datos", type=Path, required=True)
    sub = ap.add_subparsers(dest="orden", required=True)
    p = sub.add_parser("ver")
    p.add_argument("--max", type=int, default=20)
    p.add_argument("--todo", action="store_true", help="incluye la prioridad baja")
    p = sub.add_parser("descartar")
    p.add_argument("ids", nargs="+")
    p.add_argument("--porque", required=True)
    p = sub.add_parser("borrador")
    p.add_argument("id")
    p.add_argument("archivo", type=Path)
    p = sub.add_parser("publicar")
    p.add_argument("ids", nargs="+")
    p.add_argument("--aprobacion", required=True)
    p = sub.add_parser("asistido")
    p.add_argument("cc", choices=sorted(ASISTIDOS))
    args = ap.parse_args()

    ruta = args.datos / "candidatos.json"
    archivo = leer_json(ruta, {"candidatos": []})
    cola = {c["id"]: c for c in archivo["candidatos"]}
    hoy = str(date.today())

    if args.orden == "asistido":
        estado = leer_json(args.datos / "estado.json", {"fuentes": {}, "corridas": []})
        estado.setdefault("asistidos", {})[args.cc] = hoy
        guardar_json(args.datos / "estado.json", estado)
        return 0
    if args.orden == "ver":
        pend = [c for c in cola.values() if c["estado"] in ("nuevo", "borrador") and (args.todo or c["prioridad"] < 3)]
        pend.sort(key=lambda c: (c["prioridad"], c["detectado"], c["cc"]))
        for c in pend[: args.max]:
            print(f"{c['id']}  p{c['prioridad']} {c['estado']:8} {c['cc']} {c['fecha']} {c['tipo']}: {c['titulo'][:230]}\n    {c['url']}"
                  + (f"\n    afecta a: {', '.join(c['afecta'])}" if c["afecta"] else ""))
        print(f"{len(pend)} pendientes")
        return 0

    ids = [args.id] if args.orden == "borrador" else args.ids
    if faltan := [i for i in ids if i not in cola]:
        print("no están en la cola:", ", ".join(faltan), file=sys.stderr)
        return 1
    if args.orden == "descartar":
        for i in ids:
            cola[i] |= {"estado": "descartado", "decision": args.porque, "decidido": hoy}
    elif args.orden == "borrador":
        c = cola[args.id]
        texto = args.archivo.read_text(encoding="utf-8")
        errores = [e for e in revisar_borrador(texto, c["cc"]) if "POR CONFIRMAR" not in e]
        if errores:
            print("borrador rechazado:", "; ".join(errores), file=sys.stderr)
            return 1
        destino = args.datos / "borradores" / f"{_campo(texto, 'slug')}.mdx"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
        c |= {"estado": "borrador", "borrador": str(destino.relative_to(args.datos))}
    else:
        if len(args.aprobacion.strip()) < 8:
            print("la aprobación debe citar las palabras del editor y la fecha", file=sys.stderr)
            return 1
        existentes = {f["id"] for f in leer_fichas()}
        plan = []
        for i in ids:
            c = cola[i]
            if c["estado"] != "borrador":
                print(f"{i}: no tiene borrador (estado: {c['estado']})", file=sys.stderr)
                return 1
            texto = (args.datos / c["borrador"]).read_text(encoding="utf-8")
            destino = FICHAS / f"{_campo(texto, 'slug')}.mdx"
            errores = revisar_borrador(texto, c["cc"])
            if destino.exists() or _campo(texto, "id") in existentes:
                errores.append("ya existe una ficha con ese nombre o id")
            if errores:
                print(f"{i}: {'; '.join(errores)}", file=sys.stderr)
                return 1
            plan.append((c, texto, destino))
        for c, texto, destino in plan:  # todo o nada
            destino.write_text(texto, encoding="utf-8")
            c |= {"estado": "publicado", "decision": args.aprobacion.strip(), "decidido": hoy}
            print(destino)
    archivo["candidatos"] = sorted(cola.values(), key=lambda c: (c["cc"], c["fecha"], c["id"]))
    guardar_json(ruta, archivo)
    return 0


if __name__ == "__main__":
    sys.exit(main())
