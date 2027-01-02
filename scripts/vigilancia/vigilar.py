#!/usr/bin/env python3
"""Revisión semanal: lee las fuentes oficiales, filtra y actualiza la cola.

    python3 scripts/vigilancia/vigilar.py --datos RUTA [--desde F --hasta F]
                                          [--fuentes a,b] [--tope N] [--sin-red]

RUTA es una copia de la rama `vigilancia-datos`, donde viven:
    candidatos.json   la cola: lo detectado y en qué estado está
    estado.json       cuándo respondió cada fuente y qué trajo
    alertas.json      atrasos y fallas que alguien debe mirar
    RESUMEN.md        lo mismo, para leerlo sin abrir los JSON

Nada de esto toca las fichas publicadas. Una norma llega al sitio solo con
publicar.py, después de que el editor la aprueba.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import catalogo
import filtro
import lectores
from red import NoPermitido, Red, TopeAlcanzado

SOLAPE = 4        # días que se releen, porque algunas fuentes publican tarde
MAX_VENTANA = 60  # si estuvo detenida más que esto, el resto se revisa a mano
MAX_DETALLES = 18

# Países sin lectura automática: la fuente bloquea robots, no responde o no
# publica en línea. La rutina semanal los revisa por búsqueda una vez al mes.
ASISTIDOS = {
    "cr": "La Gaceta sale en PDF muy pesados y sus Alcances no tienen listado legible",
    "cu": "la Gaceta Oficial rechaza lectores automáticos",
    "gt": "el Congreso y el Diario de Centro América usan protección contra robots o páginas con scripts",
    "hn": "no hay listado de normas nuevas; la biblioteca del TSC exige conocer el número",
    "ht": "Le Moniteur casi no se publica en línea",
    "ni": "los portales oficiales no respondieron",
    "py": "la Gaceta Oficial respondió con error y el servicio del Congreso no está al día",
    "ve": "los portales oficiales no respondieron",
}
# Fuentes que alimentan solo el seguimiento de proyectos, sin pedir revisión:
# un proyecto recién ingresado entra a la cola cuando se mueve.
SOLO_SEGUIMIENTO = {"br_camara", "cl_mociones", "co_proyectos"}
AVANCE = re.compile(r"aprobad|segundo debate|tercer debate|cuarto debate|conciliaci|sancion|texto definitivo|plenaria")


def leer_json(ruta: Path, defecto):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def guardar_json(ruta: Path, valor) -> None:
    ruta.write_text(json.dumps(valor, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def clave(item: dict) -> str:
    """Identidad de la norma, para no proponerla dos veces si sale en dos fuentes."""
    citas = sorted(filtro.numeros_citados(item.get("numero") or ""))
    if citas and item.get("tipo") != "proyecto":
        clase, num, anio = citas[0]
        # En decretos y resoluciones el número se repite entre organismos.
        org = "" if clase == "ley" else filtro.normalizar(item.get("organismo", "")).split(" / ")[0][:40]
        base = f"{item['cc']}|{clase}|{num}|{anio or item['fecha'][:4]}|{org}"
    elif item.get("tipo") == "proyecto" and item.get("numero"):
        base = f"{item['cc']}|proyecto|{filtro.normalizar(item['numero'])}"
    else:
        base = f"{item['cc']}|{filtro.normalizar(item['titulo'])[:160]}|{item['fecha'][:7]}"
    return f"{item['cc']}-{hashlib.sha1(base.encode()).hexdigest()[:10]}"


def prioridad(item: dict, r: dict) -> int:
    """1 alta, 2 media, 3 baja. Ordena la cola; no decide nada."""
    if r["decision"] == "revisar":
        return 3
    if r["decision"] == "cambio":
        return 1 if r["tipo"] in filtro.CENTRALES else 2
    if r["tipo"] == "proyecto":
        return 2
    if r["tipo"] in filtro.CENTRALES:
        return 1
    return 2 if filtro.areas_de(item["titulo"]) else 3


def ventana(nombre: str, estado: dict, hasta: date, desde: date | None) -> tuple[date, date]:
    if desde:
        return desde, hasta
    ultimo = estado["fuentes"].get(nombre, {}).get("leido_hasta")
    inicio = date.fromisoformat(ultimo) - timedelta(SOLAPE) if ultimo else hasta - timedelta(10)
    return max(inicio, hasta - timedelta(MAX_VENTANA)), hasta


def cosechar(nombres: list[str], estado: dict, red: Red, desde: date | None, hasta: date) -> dict[str, list[dict]]:
    """Lee en paralelo, una hebra por sitio, y anota cómo le fue a cada fuente."""
    grupos: dict[str, list[str]] = {}
    for n in nombres:
        sitio = {"br_movimientos": "br_camara", "br_apostas": "br_anpd", "br_iti": "br_anpd", "cl_mociones": "cl_mensajes", "bo_decretos": "bo_leyes", "co_leyes": "co_proyectos",
                 "uy_ursec": "uy_urcdp", "uy_agesic": "uy_urcdp"}.get(n, n)
        grupos.setdefault(sitio, []).append(n)
    leido: dict[str, list[dict]] = {}
    hoy = str(hasta)

    def correr(lista: list[str]) -> None:
        for n in lista:
            a, b = ventana(n, estado, hasta, desde)
            e = estado["fuentes"].setdefault(n, {})
            items: list[dict] = []
            try:
                for x in lectores.leer(n, red, a, b):
                    items.append(x)
            except lectores.LecturaParcial as err:
                # Se aprovecha lo leído y la próxima corrida parte del primer día que faltó.
                leido[n] = items
                e |= {"leido_hasta": str(err.primer_dia - timedelta(1)), "items": len(items), "error": str(err)[:200], "error_desde": e.get("error_desde") or hoy}
                continue
            except (NoPermitido, TopeAlcanzado) as err:
                e |= {"error": f"{type(err).__name__}: {err}"[:200], "error_desde": e.get("error_desde") or hoy}
                continue
            except Exception as err:  # una fuente rota no puede botar a las demás
                e |= {"error": repr(err)[:200], "error_desde": e.get("error_desde") or hoy}
                continue
            leido[n] = items
            e |= {"leido_hasta": str(b), "items": len(items), "error": "", "error_desde": ""}
            if items:
                e["ultimo_item"] = max(x["fecha"] for x in items)
                e["con_items"] = hoy

    hebras = [threading.Thread(target=correr, args=(g,)) for g in grupos.values()]
    for h in hebras:
        h.start()
    for h in hebras:
        h.join()
    return leido


def enriquecer(leido: dict, red: Red, indice: dict) -> None:
    """Argentina titula muchas normas solo con número: se abre el aviso de los
    reguladores de la materia y de los decretos que no son nombramientos."""
    abiertos = 0
    for item in leido.get("ar_boletin", []):
        if abiertos >= MAX_DETALLES:
            return
        n = filtro.normalizar(item["titulo"])
        es_decreto = n.startswith("decreto") and not re.search(r"nombra|designa|homologa|renuncia|personal militar", n)
        if not (es_decreto or filtro.regulador(item["organismo"])) or filtro.PARTICULAR.search(n):
            continue
        try:
            detalle = lectores.ar_detalle(red, item)
            abiertos += 1
        except Exception:
            continue
        if detalle:
            item["detalle"] = detalle[:700]


def procesar(leido: dict, cola: dict[str, dict], seguimiento: dict[str, dict], indice: dict, hoy: str) -> dict:
    cuenta = {"leidos": 0, "nuevos": 0, "seguimiento": 0, "descartados": 0}
    descartes = []
    for fuente, items in leido.items():
        for item in items:
            cuenta["leidos"] += 1
            r = filtro.clasificar({**item, "titulo": f"{item['titulo']} {item.get('detalle', '')}".strip()}, indice)
            if r["decision"] == "descartado" or (r["tipo"] == "proyecto" and not r["areas"]):
                cuenta["descartados"] += 1
                descartes.append({k: item[k] for k in ("cc", "titulo", "organismo", "fecha", "url")} | {"motivo": r["motivo"]})
                continue
            cid = clave(item | {"tipo": r["tipo"]})
            if fuente in SOLO_SEGUIMIENTO:
                previo = seguimiento.get(cid)
                tramite = item.get("estado_tramite", "")
                cuenta["seguimiento"] += previo is None
                seguimiento[cid] = {"titulo": item["titulo"], "url": item["url"], "areas": r["areas"], "estado_tramite": tramite,
                                    "desde": previo["desde"] if previo else hoy}
                avanzo = previo and tramite != previo["estado_tramite"] and AVANCE.search(filtro.normalizar(tramite))
                if not avanzo:
                    continue
                item = item | {"movimiento": tramite}
            if cid in cola:
                c = cola[cid]
                if fuente not in c["fuentes"]:
                    c["fuentes"].append(fuente)
                if item.get("movimiento") and item["movimiento"] != c.get("movimiento"):
                    c |= {"movimiento": item["movimiento"], "estado": "nuevo", "detectado": hoy}
                continue
            cola[cid] = {
                "id": cid, "cc": item["cc"], "estado": "nuevo", "clase": r["decision"], "prioridad": prioridad(item, r), "tipo": r["tipo"],
                "titulo": item["titulo"][:600], "numero": item.get("numero", "")[:80], "organismo": item.get("organismo", "")[:160],
                "fecha": item["fecha"], "areas": r["areas"], "afecta": r["afecta"], "motivo": r["motivo"], "url": item["url"],
                "fuentes": [fuente], "detectado": hoy,
            } | {k: item[k] for k in ("fecha_aproximada", "movimiento", "detalle") if item.get(k)}
            cuenta["nuevos"] += 1
    azar = random.Random(hoy)
    cuenta["muestra_descartes"] = azar.sample(descartes, min(30, len(descartes)))
    return cuenta


def calcular_alertas(estado: dict, cola: dict, fichas: list[dict], hoy: date) -> list[dict]:
    alertas = []

    def avisar(tipo: str, cc: str, texto: str) -> None:
        alertas.append({"tipo": tipo, "cc": cc, "texto": texto})

    dias = lambda f: (hoy - date.fromisoformat(f[:10])).days
    for n, (_, nombre, tolerancia) in lectores.FUENTES.items():
        e = estado["fuentes"].get(n, {})
        if e.get("error"):
            avisar("fuente-caida", n[:2], f"{nombre}: no se pudo leer desde el {e['error_desde']} ({e['error'][:90]})")
        elif e.get("con_items") and dias(e.get("ultimo_item") or e["con_items"]) > tolerancia:
            avisar("fuente-vacia", n[:2], f"{nombre}: sin publicaciones nuevas desde el {e['ultimo_item']}; puede haber cambiado la página")
    ultima = {}
    for c in cola.values():
        if c["clase"] != "revisar":
            ultima[c["cc"]] = max(ultima.get(c["cc"], ""), c["detectado"])
    arranque = estado.setdefault("primera_corrida", str(hoy))
    for cc in sorted({f["cc"] for f in fichas}):
        if dias(max(ultima.get(cc, ""), arranque)) > 45:
            avisar("pais-sin-novedades", cc, f"{cc.upper()}: ningún candidato en más de 45 días")
        if cc in ASISTIDOS:
            revisado = estado.get("asistidos", {}).get(cc)
            if dias(revisado or arranque) > 35:
                avisar("revision-asistida", cc, f"{cc.upper()}: toca la revisión mensual por búsqueda ({ASISTIDOS[cc]})")
    viejos = [c for c in cola.values() if c["estado"] in ("nuevo", "borrador") and c["prioridad"] < 3 and dias(c["detectado"]) > 14]
    if viejos:
        avisar("sin-revisar", "", f"{len(viejos)} candidatos llevan más de 14 días sin revisar; el más antiguo es del {min(c['detectado'] for c in viejos)}")
    for f in fichas:
        if f["estado"] == "vigencia-diferida" and re.match(r"\d{4}-\d\d-\d\d", f["vigencia"]) and f["vigencia"] <= str(hoy):
            avisar("vigencia-cumplida", f["cc"], f"{f['titulo']}: figura con vigencia diferida, pero su fecha ({f['vigencia']}) ya pasó [{f['id']}]")
        if f["estado"] == "proyecto-en-discusion" and re.match(r"\d{4}-\d\d-\d\d", f["cambio"]) and dias(f["cambio"]) > 730:
            avisar("proyecto-detenido", f["cc"], f"{f['titulo']}: proyecto sin movimiento registrado desde {f['cambio']} [{f['id']}]")
    return alertas


def resumen(cola: dict, alertas: list[dict], estado: dict, hoy: str) -> str:
    pend = sorted((c for c in cola.values() if c["estado"] in ("nuevo", "borrador")), key=lambda c: (c["prioridad"], c["cc"], c["fecha"]))
    lineas = [f"# Revisión de normas nuevas, {hoy}", "",
              f"{sum(c['prioridad'] < 3 for c in pend)} candidatos por revisar y {sum(c['prioridad'] == 3 for c in pend)} de baja prioridad.", ""]
    for p, nombre in ((1, "Prioridad alta"), (2, "Prioridad media")):
        lineas += [f"## {nombre}", ""] + [
            f"- **{c['cc'].upper()}** {c['fecha']} [{c['titulo'][:180].replace('[', '(').replace(']', ')')}]({c['url']})"
            + (f" · afecta a {', '.join(c['afecta'])}" if c["afecta"] else "") + f" `{c['id']}`" for c in pend if c["prioridad"] == p] + [""]
    lineas += ["## Alertas", ""] + [f"- {a['texto']}" for a in alertas] + [""]
    return "\n".join(lineas)


def leida_hace_poco(estado: dict, hoy: date) -> bool:
    """¿Hubo hoy o ayer una lectura de todas las fuentes? Las parciales no cuentan."""
    dias = {str(hoy), str(hoy - timedelta(days=1))}
    return any(c["fecha"] in dias and c["fuentes_ok"] + c["fuentes_mal"] >= len(lectores.FUENTES) for c in estado["corridas"])


def main() -> int:
    ap = argparse.ArgumentParser(description="Lee fuentes oficiales y actualiza la cola de candidatos.")
    ap.add_argument("--datos", type=Path, required=True)
    ap.add_argument("--desde", type=date.fromisoformat)
    ap.add_argument("--hasta", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    ap.add_argument("--fuentes")
    ap.add_argument("--pendientes", action="store_true", help="solo las fuentes que fallaron en la última lectura")
    ap.add_argument("--si-falta", action="store_true", help="no lee si hoy o ayer se leyeron todas las fuentes")
    ap.add_argument("--tope", type=int, default=200, help="máximo de páginas de la corrida")
    ap.add_argument("--sin-red", action="store_true", help="solo recalcula alertas y resumen")
    args = ap.parse_args()

    args.datos.mkdir(parents=True, exist_ok=True)
    hoy = str(args.hasta)
    estado = leer_json(args.datos / "estado.json", {"fuentes": {}, "corridas": []})
    if args.si_falta and leida_hace_poco(estado, args.hasta):
        print("ya hay una lectura completa de hoy o de ayer")
        return 0
    cola = {c["id"]: c for c in leer_json(args.datos / "candidatos.json", {"candidatos": []})["candidatos"]}
    seguimiento = leer_json(args.datos / "proyectos.json", {})
    fichas = catalogo.leer_fichas()
    indice = catalogo.indice(fichas)
    fallas = 0
    if not args.sin_red:
        nombres = args.fuentes.split(",") if args.fuentes else list(lectores.FUENTES)
        if args.pendientes:
            nombres = [n for n in nombres if estado["fuentes"].get(n, {}).get("error")]
            if not nombres:
                print("no hay fuentes pendientes")
                return 0
        red = Red(tope=args.tope)
        leido = cosechar(nombres, estado, red, args.desde, args.hasta)
        enriquecer(leido, red, indice)
        cuenta = procesar(leido, cola, seguimiento, indice, hoy)
        muestra = cuenta.pop("muestra_descartes")
        fallas = len(nombres) - len(leido)
        estado["corridas"] = (estado["corridas"] + [{"fecha": hoy, "paginas": red.paginas, "fuentes_ok": len(leido), "fuentes_mal": fallas, **cuenta}])[-60:]
        if len(nombres) == len(lectores.FUENTES):  # una lectura parcial no reemplaza la muestra de la semana
            guardar_json(args.datos / "descartes-muestra.json", {"fecha": hoy, "nota": "Muestra al azar de lo descartado, para medir cuánto se escapa", "items": muestra})
        guardar_json(args.datos / "proyectos.json", seguimiento)
        print(json.dumps(estado["corridas"][-1], ensure_ascii=False))
    alertas = calcular_alertas(estado, cola, fichas, args.hasta)
    guardar_json(args.datos / "estado.json", estado)
    guardar_json(args.datos / "candidatos.json", {"actualizado": hoy, "candidatos": sorted(cola.values(), key=lambda c: (c["cc"], c["fecha"], c["id"]))})
    guardar_json(args.datos / "alertas.json", {"actualizado": hoy, "alertas": alertas})
    (args.datos / "RESUMEN.md").write_text(resumen(cola, alertas, estado, hoy), encoding="utf-8")
    for a in alertas:
        print("ALERTA", a["texto"])
    # Más de la mitad de las fuentes caídas no es un atraso normal: que la tarea
    # quede en rojo y GitHub avise.
    return 1 if fallas > len(lectores.FUENTES) / 2 else 0


if __name__ == "__main__":
    sys.exit(main())
