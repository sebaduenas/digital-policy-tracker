"""Lee las fichas publicadas: qué normas hay, por país, y sus fechas."""
from __future__ import annotations

import re
from pathlib import Path

from filtro import normalizar, numeros_citados

RAIZ = Path(__file__).resolve().parents[2]
FICHAS = RAIZ / "content" / "regulations"


def _campo(fm: str, nombre: str) -> str:
    m = re.search(rf"^{nombre}:\s*(.+?)\s*$", fm, re.M)
    return m[1].strip("\"'") if m else ""


def leer_fichas(carpeta: Path = FICHAS) -> list[dict]:
    fichas = []
    for archivo in sorted(carpeta.rglob("*.mdx")):
        m = re.match(r"---\n(.*?)\n---", archivo.read_text(encoding="utf-8"), re.S)
        if not m:
            continue
        fm = m[1]
        alias = re.search(r"^aliases:\n((?:\s+-\s.*\n?)+)", fm, re.M)
        nombres = [_campo(fm, k) for k in ("citation", "shortTitle", "officialTitle")]
        nombres += re.findall(r"-\s+[\"']?(.*?)[\"']?\s*$", alias[1], re.M) if alias else []
        # Solo el encabezado de cada nombre: el resto suele citar otras normas.
        cabezas = [re.split(r"\bque (?:modifica|reforma|deroga|aprueba|reglamenta|regula)|,? (?:modifica|reglamenta)", n)[0][:90] for n in nombres]
        citas = set().union(*(numeros_citados(c) for c in cabezas)) if cabezas else set()
        limpios = {re.split(r"[(,;/]| - | — |:", normalizar(n))[0].strip(" .") for n in nombres}
        propios = sorted(n for n in limpios if len(n) >= 24 and re.match(r"(?:ley|lei|codigo|reglamento de la ley) [a-z ]+$", n))
        anio = (_campo(fm, "publicationDate") or _campo(fm, "introductionDate"))[:4]
        fichas.append({
            "id": _campo(fm, "id"), "cc": _campo(fm, "country").lower(), "titulo": _campo(fm, "shortTitle"),
            "estado": _campo(fm, "status"), "tipo": _campo(fm, "normType"), "vigencia": _campo(fm, "effectiveDate"),
            "cambio": _campo(fm, "lastStatusChange"), "url": _campo(fm, "officialUrl"), "archivo": str(archivo.relative_to(RAIZ)) if archivo.is_relative_to(RAIZ) else str(archivo),
            "nombres": propios, "citas": sorted((c, n, a or anio) for c, n, a in citas),
        })
    return fichas


def indice(fichas: list[dict]) -> dict[str, list[tuple[str, str, str, str]]]:
    por_pais: dict[str, list] = {}
    for f in fichas:
        for clase, num, anio in f["citas"]:
            por_pais.setdefault(f["cc"], []).append((clase, num, anio, f["id"]))
        por_pais.setdefault(f["cc"], []).extend(("nombre", n, "", f["id"]) for n in f["nombres"])
    return por_pais
