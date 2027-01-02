#!/usr/bin/env python3
"""Revisión semanal de /calendario y /proyectos.

    python3 scripts/vistas/revisar.py --datos RUTA [--hoy F] [--sin-red] [--si-falta]

Compara lo publicado en content/tramitacion.json y content/vigencias.json con
las fuentes que se pueden leer solas, y arma la lista de lo que hay que mirar a
mano esta semana. RUTA es la rama `vigilancia-datos`; ahí deja dos archivos:

    vistas.json         lecturas, hallazgos y su historia (nunca se borra nada)
    RESUMEN-VISTAS.md   lo mismo, para leerlo el lunes

No cambia las fichas ni los datos publicados. Cada cambio de etapa o de fecha
espera la aprobación del editor y se hace en los dos JSON de content/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(AQUI.parent / "vigilancia"))
sys.path.insert(0, str(AQUI))

import lectores_proyectos as lp  # noqa: E402
from red import NoPermitido, Red, TopeAlcanzado  # noqa: E402

CICLO = {"semanal": 1, "mensual": 4, "trimestral": 13}  # en semanas
PROXIMAS = 21       # días hacia adelante en que una fecha se vuelve a confirmar
DEBILES = 45        # ídem si la fecha es calculada o viene de fuente secundaria
FALLAS_AVISO = 2    # lecturas seguidas sin respuesta antes de pedir revisión a mano


def leer(ruta: Path, defecto):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def dia(f: str) -> date:
    return date.fromisoformat((f + "-01-01")[:10] if len(f) == 4 else (f + "-01")[:10] if len(f) == 7 else f)


def toca(slug: str, ciclo: str, grupo: list[str], hoy: date) -> bool:
    """Reparte las revisiones a mano en semanas fijas, para que no caigan todas juntas."""
    n = CICLO[ciclo]
    return sorted(grupo).index(slug) % n == (hoy.toordinal() // 7) % n


def huella(*partes: str) -> str:
    return hashlib.sha1("|".join(partes).encode()).hexdigest()[:10]


def esencia(estado: str) -> str:
    return re.sub(r"\W+", " ", estado.lower()).strip()


def comparar(slug: str, publicado: dict, antes: dict | None, ahora: dict) -> dict | None:
    """Un hallazgo si la fuente muestra algo que la página no tiene."""
    mov = (publicado.get("movimiento") or {}).get("fecha", "")
    conocido = max(mov, publicado["verificado"])
    if ahora["fecha"] and ahora["fecha"] > conocido:
        tipo = "movimiento-nuevo"
    elif antes and esencia(antes["estado"]) != esencia(ahora["estado"]):
        tipo = "estado-distinto"
    else:
        return None
    return {"id": huella(slug, ahora["fecha"], esencia(ahora["estado"])), "slug": slug, "tipo": tipo, "fecha": ahora["fecha"],
            "publicado": publicado["etapaLocal"], "antes": antes["estado"] if antes else "", "ahora": ahora["estado"], "url": ahora["url"]}


def fechas_publicadas(vigencias: list[dict]) -> list[dict]:
    r = []
    for e in vigencias:
        for h in ([e["general"] | {"id": "general", "que": "Vigencia general", "tipo": "general"}] if e.get("general") else []) + e.get("hitos", []):
            r.append(h | {"slug": e["slug"]})
    return r


def revisar_fechas(vigencias: list[dict], hoy: date) -> dict[str, list[dict]]:
    todas = fechas_publicadas(vigencias)
    condicionadas = [f"{h['slug']}#{h['id']}" for h in todas if not h.get("fecha")]
    r: dict[str, list[dict]] = {"cumplidas": [], "proximas": [], "condiciones": []}
    for h in todas:
        if not h.get("fecha"):
            if toca(f"{h['slug']}#{h['id']}", "mensual", condicionadas, hoy):
                r["condiciones"].append(h)
            continue
        faltan = (dia(h["fecha"]) - hoy).days
        debil = h.get("calculada") or h["fuenteTipo"] != "oficial"
        if -7 < faltan <= 0:
            r["cumplidas"].append(h)
        elif 0 < faltan <= (DEBILES if debil else PROXIMAS) and (hoy - dia(h["verificado"])).days >= 6:
            r["proximas"].append(h)
    for k in ("cumplidas", "proximas"):
        r[k].sort(key=lambda h: h["fecha"])
    return r


def plazos_vencidos(proyectos: list[dict], hoy: date) -> list[dict]:
    """Un "próximo hito" que ya pasó deja la página desfasada."""
    return [p for p in proyectos if (f := (p.get("proximo") or {}).get("fecha")) and dia(f) <= hoy and p["verificado"] < f]


def a_mano(fuentes: dict, lecturas: dict, hoy: date) -> list[tuple[str, str]]:
    r = []
    for slug, f in fuentes.items():
        if f.get("mano"):
            grupo = [s for s, x in fuentes.items() if x.get("mano") == f["mano"]]
            if toca(slug, f["mano"], grupo, hoy):
                r.append((slug, f["mano"]))
        elif lecturas.get(slug, {}).get("fallas", 0) >= FALLAS_AVISO:
            r.append((slug, "la lectura automática falla"))
    return r


def leer_fuentes(fuentes: dict, publicados: dict, datos: dict, red, hoy: date, limite: float = float("inf")) -> None:
    """Lee cada fuente y anota hallazgos. Una falla no detiene a las demás."""
    conocidos = {h["id"] for h in datos["hallazgos"]}

    def anotar(h: dict) -> None:
        if h["id"] not in conocidos:
            conocidos.add(h["id"])
            datos["hallazgos"].append(h | {"detectado": str(hoy), "estado": "abierto"})

    paginas: dict[str, list | Exception] = {}
    # Primero lo que lleva más tiempo sin leerse: un corte no deja siempre a los mismos fuera.
    for slug, f in sorted(fuentes.items(), key=lambda x: datos["lecturas"].get(x[0], {}).get("leido", "")):
        if time.monotonic() > limite:
            raise TopeAlcanzado("se acabó el tiempo de la corrida")
        print(time.strftime("%H:%M:%S"), slug, file=sys.stderr, flush=True)
        pub = publicados.get(slug)
        if f.get("lector") and pub:
            antes = datos["lecturas"].get(slug)
            try:
                ahora = lp.PROYECTOS[f["lector"]](red, f["id"])
            except TopeAlcanzado:
                raise
            except Exception as e:  # noqa: BLE001
                datos["lecturas"][slug] = (antes or {"fecha": "", "estado": "", "url": ""}) | {
                    "fallas": (antes or {}).get("fallas", 0) + 1, "error": f"{type(e).__name__}: {e}"[:160], "intento": str(hoy)}
                continue
            if h := comparar(slug, pub, antes if antes and antes["estado"] else None, ahora):
                anotar(h)
            datos["lecturas"][slug] = ahora | {"leido": str(hoy), "fallas": 0}
        if f.get("avisos"):
            llave = f["avisos"]
            if llave not in paginas:
                try:
                    paginas[llave] = lp.AVISOS[llave](red, f["palabras"])
                except TopeAlcanzado:
                    raise
                except Exception as e:  # noqa: BLE001
                    paginas[llave] = e
            lista = paginas[llave]
            datos["avisos"][slug] = {"leido": str(hoy)} if isinstance(lista, list) else datos["avisos"].get(slug, {}) | {
                "error": f"{type(lista).__name__}: {lista}"[:160], "intento": str(hoy)}
            usada = (pub.get("movimiento") or {}).get("fuente") if pub else ""
            desde = pub["verificado"] if pub else str(hoy - timedelta(14))
            for a in lista if isinstance(lista, list) else []:
                if re.search(f["palabras"], a["titulo"], re.I) and a["url"] != usada and (not a["fecha"] or a["fecha"] >= desde):
                    anotar({"id": huella(slug, a["url"]), "slug": slug, "tipo": "noticia", "fecha": a["fecha"], "publicado": "", "antes": "", "ahora": a["titulo"], "url": a["url"]})


def cerrar_resueltos(datos: dict, verificado: dict[str, str], hoy: date) -> None:
    """Un hallazgo se cierra cuando la entrada publicada se verificó después de
    detectarlo. Queda guardado con su fecha de cierre."""
    for h in datos["hallazgos"]:
        if h["estado"] == "abierto" and verificado.get(h["slug"], "") > h["detectado"]:
            h["estado"], h["cerrado"] = "cerrado", str(hoy)


def cola_que_afecta(candidatos: list[dict], ids: dict[str, str]) -> list[dict]:
    """Normas nuevas de la cola que modifican una ficha con fechas o etapa."""
    return [c | {"slugs": s} for c in candidatos if c.get("estado") in ("nuevo", "borrador", "espera")
            and (s := [ids[i] for i in c.get("afecta", []) if i in ids])]


def resumen(datos: dict, fechas: dict, vencidos: list, mano: list, cola: list, sin_entrada: list, fuentes: dict, pub: dict, hoy: date) -> str:
    abiertos = [h for h in datos["hallazgos"] if h["estado"] == "abierto"]
    leidos = [s for s, x in datos["lecturas"].items() if x.get("leido") == str(hoy)]
    fallas = [(s, x["error"]) for s, x in datos["lecturas"].items() if x.get("intento") == str(hoy) and x.get("fallas")]
    fallas += [(s, x["error"]) for s, x in datos["avisos"].items() if x.get("error") and x.get("intento") == str(hoy)]
    r = [f"# Calendario y proyectos, revisión del {hoy}", "",
         f"Se leyeron solos {len(leidos)} de {sum('lector' in f for f in fuentes.values())} proyectos con fuente automática. Lo que sigue es para comprobar; nada está publicado.", ""]

    def bloque(titulo: str, lineas: list[str], vacio: str) -> None:
        r.extend([f"## {titulo}", ""] + ([f"- {x}" for x in lineas] or [vacio]) + [""])

    bloque("1. Cambios que muestran las fuentes",
           [f"`{h['slug']}` ({h['tipo']}, {h['fecha'] or 'sin fecha'}, detectado {h['detectado']}): {h['ahora'][:320]}"
            + (f" | la página dice: {h['publicado']}" if h["publicado"] else "") + f" | {h['url']}" for h in abiertos], "Ninguno.")
    bloque("2. Normas de la cola que tocan una fecha o un proyecto publicado",
           [f"`{', '.join(c['slugs'])}`: {c['titulo'][:160]} ({c['fecha']}, {c['id']}) | {c['url']}" for c in cola], "Ninguna.")
    f = lambda h: f"`{h['slug']}` {h['id']}: {h.get('fecha') or h.get('condicion')}, {h['que']} ({'calculada' if h.get('calculada') else h['fuenteTipo']}) | {h['fuente']}"  # noqa: E731
    bloque("3. Fechas que se cumplieron en los últimos siete días", [f(h) for h in fechas["cumplidas"]], "Ninguna.")
    bloque("4. Fechas próximas por confirmar", [f(h) for h in fechas["proximas"]], "Ninguna.")
    bloque("5. Plazos de proyectos ya vencidos en la página", [f"`{p['slug']}`: {p['proximo']['fecha']}, {p['proximo']['que']}" for p in vencidos], "Ninguno.")
    bloque("6. Proyectos para mirar a mano esta semana",
           [f"`{s}` ({motivo}): {pub.get(s, {}).get('etapaLocal', '')} | {fuentes[s].get('donde', '') or lp_url(datos, s)}" for s, motivo in mano], "Ninguno.")
    bloque("7. Condiciones para mirar a mano esta semana", [f(h) for h in fechas["condiciones"]], "Ninguna.")
    if sin_entrada:
        bloque("8. Proyectos publicados sin entrada en tramitacion.json", [f"`{s}`" for s in sin_entrada], "Ninguno.")
    if fallas:
        bloque("Fuentes que no respondieron", [f"`{s}`: {e}" for s, e in fallas], "")
    return "\n".join(r)


def lp_url(datos: dict, slug: str) -> str:
    return datos["lecturas"].get(slug, {}).get("url", "")


def fichas() -> dict[str, dict]:
    r = {}
    for ruta in (RAIZ / "content" / "regulations").glob("*/*.mdx"):
        cabeza = ruta.read_text(encoding="utf-8").split("\n---", 1)[0]
        c = {k: (m[1].strip() if (m := re.search(rf"(?m)^{k}:\s*[\"']?([^\"'\n#]+)", cabeza)) else "") for k in ("id", "slug", "normType", "status")}
        r[c["slug"]] = c
    return r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", type=Path, required=True)
    ap.add_argument("--hoy", type=date.fromisoformat, default=None)
    ap.add_argument("--sin-red", action="store_true")
    ap.add_argument("--si-falta", action="store_true", help="no hace nada si ya hubo una revisión hoy o ayer (horarios de respaldo)")
    ap.add_argument("--tope", type=int, default=90)
    ap.add_argument("--minutos", type=float, default=6, help="tiempo máximo de lectura; lo que falte queda para la próxima")
    a = ap.parse_args()
    hoy = a.hoy or date.fromisoformat(time.strftime("%Y-%m-%d", time.gmtime()))
    fuentes = leer(AQUI / "fuentes.json", {})
    proyectos = leer(RAIZ / "content" / "tramitacion.json", [])
    vigencias = leer(RAIZ / "content" / "vigencias.json", [])
    pub = {p["slug"]: p for p in proyectos}
    datos = {"actualizado": "", "revisiones": [], "lecturas": {}, "avisos": {}, "hallazgos": []} | leer(a.datos / "vistas.json", {})
    if a.si_falta and datos["revisiones"] and (hoy - dia(datos["revisiones"][-1]["fecha"])).days <= 1:
        print("Calendario y proyectos: ya se revisaron hoy o ayer.")
        return 0
    verificado = {h["slug"]: h["verificado"] for h in sorted(fechas_publicadas(vigencias), key=lambda h: h["verificado"])} | {s: p["verificado"] for s, p in pub.items()}
    cerrar_resueltos(datos, verificado, hoy)
    corte = ""
    if not a.sin_red:
        try:
            leer_fuentes(fuentes, pub, datos, Red(tope=a.tope, pausa=1.5, plazo=25), hoy, time.monotonic() + a.minutos * 60)
        except TopeAlcanzado as e:
            corte = str(e)
    fs = fichas()
    ids = {c["id"]: s for s, c in fs.items() if s in verificado}
    cola = cola_que_afecta(leer(a.datos / "candidatos.json", {}).get("candidatos", []), ids)
    sin_entrada = sorted(s for s, c in fs.items() if c["normType"].startswith("proyecto") and s not in pub)
    texto = resumen(datos, revisar_fechas(vigencias, hoy), plazos_vencidos(proyectos, hoy), a_mano(fuentes, datos["lecturas"], hoy), cola, sin_entrada, fuentes, pub, hoy)
    if corte:
        texto += f"\nLa lectura se cortó: {corte}.\n"
    datos["actualizado"] = str(hoy)
    datos["revisiones"].append({"fecha": str(hoy), "leidos": sum(x.get("leido") == str(hoy) for x in datos["lecturas"].values()),
                                "abiertos": sum(h["estado"] == "abierto" for h in datos["hallazgos"])})
    (a.datos / "vistas.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (a.datos / "RESUMEN-VISTAS.md").write_text(texto + "\n", encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
