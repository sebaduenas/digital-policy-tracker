"""Lectores de la tramitación de un proyecto ya publicado en /proyectos.

Cada lector recibe el id de `fuentes.json` y devuelve
    {"fecha": último movimiento (AAAA-MM-DD o ""), "estado": texto, "url": página}
y cada lector de avisos devuelve una lista de {"titulo", "url", "fecha"}.

Usan el mismo `red.py` de la revisión semanal: robots.txt, pausas y tope de
páginas. Un sitio que rechaza lectores queda fuera y se revisa a mano.
"""
from __future__ import annotations

import html
import json
import re
import urllib.parse
from email.utils import parsedate_to_datetime

MESES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
MES3 = {m[:3]: i for m, i in MESES.items()}


def limpio(s: str | None) -> str:
    s = re.sub(r"(?is)<(script|style|svg)\b.*?</\1>|<[^>]+>", " ", s or "")
    return " ".join(html.unescape(s).replace("\xa0", " ").split())


def iso(d, m, a) -> str:
    return f"{int(a):04d}-{int(m):02d}-{int(d):02d}"


# ------------------------------------------------------------ análisis puro
def leer_br_camara(t: str) -> dict:
    s = json.loads(t)["dados"]["statusProposicao"]
    return {"fecha": (s.get("dataHora") or "")[:10],
            "estado": ". ".join(x for x in (limpio(s.get("descricaoTramitacao")), limpio(s.get("descricaoSituacao")), limpio(s.get("despacho"))[:220]) if x)}


def leer_ar_senado(t: str) -> dict:
    v = limpio(t)
    i, f = v.find("Trámite Legislativo"), v.find("En proceso de carga")
    if i < 0:
        raise ValueError("la página del expediente cambió de forma")
    v = v[i + 19:f if f > i else i + 4000]
    fechas = [iso(*x) for x in re.findall(r"\b(\d\d)-(\d\d)-(20\d\d)\b", v)]
    j = v.find("Giros del Expediente")
    return {"fecha": max(fechas, default=""), "estado": v[max(j, 0):][:700]}


def leer_mx_minutas(t: str, clave: str) -> dict:
    """Listas de minutas de la Cámara de Diputados. La de minutas propias pone
    el trámite después de la clave; la del Senado, después del título."""
    v = limpio(t)
    i = v.find(clave)
    if i < 0:
        raise ValueError(f"{clave} ya no está en la lista")
    resto = v[i + len(clave):]
    sig = re.search(r"C[DS]-LX", resto)
    resto = resto[:sig.start() if sig else 700]
    # En la lista del Senado, el título que sigue es el de otra minuta.
    estado = re.split(r"\s\d{1,3} PROYECTO de ", resto)[0] if clave.startswith("CS") else resto.split("&nbsp;")[0]
    if clave.startswith("CD") and (m := re.search(r"\b\d\d-[A-Z][a-z]{2}-20\d\d\b.*", estado)):
        estado = m[0]
    fechas = [iso(d, MES3[m.lower()], a) for d, m, a in re.findall(r"\b(\d\d)-([A-Z][a-z]{2})-(20\d\d)\b", estado) if m.lower() in MES3]
    return {"fecha": max(fechas, default=""), "estado": estado.strip(" .")[:400]}


def leer_co_camara(t: str) -> dict:
    v = limpio(t)
    m = re.search(r"\bEstado (.{3,90}?) (?:Estado|T[ií]tulo) ", v)
    if not m:
        raise ValueError("la ficha del proyecto cambió de forma")
    gacetas = sorted({(int(a), int(n)) for n, a in re.findall(r"(?i)gaceta(?: del congreso)?\s*(?:n[o°º.]*\s*)?(\d{2,4})(?:\s*/\s*|\s+de\s+)(20\d\d)", v)})
    return {"fecha": "", "estado": m[1] + (f". Gacetas: {', '.join(f'{n}/{a}' for a, n in gacetas[-6:])}" if gacetas else "")}


def leer_cr_delfino(t: str) -> dict:
    v = limpio(t)
    m = re.search(r"\bEstado (.{3,60}?) (?:Comisi[oó]n|Presentado) ", v)
    if not m:
        raise ValueError("la ficha del expediente cambió de forma")
    fin = v.find("Ayuda Términos")
    fechas = [(iso(d, MESES[x.lower()], a), resto) for d, x, a, resto in
              re.findall(r"(\d{1,2}) de (\w+) de (20\d\d) (.{0,60}?)(?=\d{1,2} de \w+ de 20|Propósito|Firma|$|Ayuda)", v[:fin if fin > 0 else None]) if x.lower() in MESES]
    f = max(fechas, default=("", ""))
    return {"fecha": f[0], "estado": f"{m[1]}. Último registro: {f[1].strip()}" if f[0] else m[1]}


def enlaces(t: str, patron: str) -> list[dict]:
    vistos, r = set(), []
    for h, x in re.findall(r'(?is)<a\b[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', t):
        x = limpio(x)
        if len(x) > 25 and re.search(patron, h) and h not in vistos:
            vistos.add(h)
            r.append({"titulo": x[:220], "url": h, "fecha": ""})
    return r


def leer_rss(t: str) -> list[dict]:
    r = []
    for it in re.findall(r"(?is)<item>(.*?)</item>", t):
        def campo(n):
            m = re.search(rf"(?is)<{n}[^>]*>(?:\s*<!\[CDATA\[)?(.*?)(?:\]\]>\s*)?</{n}>", it)
            return limpio(html.unescape(m[1])) if m else ""
        try:
            fecha = str(parsedate_to_datetime(campo("pubDate")).date())
        except (TypeError, ValueError):
            fecha = ""
        r.append({"titulo": (campo("title") + ". " + campo("description"))[:600], "url": campo("link"), "fecha": fecha})
    return r


# ----------------------------------------------------------------- con red
def br_camara(red, i):
    return leer_br_camara(red.texto(f"https://dadosabertos.camara.leg.br/api/v2/proposicoes/{i}")) | {"url": f"https://www.camara.leg.br/propostas-legislativas/{i}"}


def ar_senado(red, i):
    u = f"https://www.senado.gob.ar/parlamentario/comisiones/verExp/{i}/PL"
    return leer_ar_senado(red.texto(u)) | {"url": u}


def mx_minutas(red, i):
    lista, clave = i.split()
    u = f"https://www.diputados.gob.mx/LeyesBiblio/{lista}.htm"
    try:
        return leer_mx_minutas(red.texto(u, codificacion="cp1252"), clave) | {"url": u}
    except ValueError:
        # Las minutas de un año legislativo anterior pasan a una página propia.
        t = red.texto(u, codificacion="cp1252")
        anios = re.findall(rf'href="({lista}/lxvi_\d\.htm)"', t) or [f"{lista}/lxvi_2.htm"]
        for a in dict.fromkeys(anios):
            v = f"https://www.diputados.gob.mx/LeyesBiblio/{a}"
            try:
                return leer_mx_minutas(red.texto(v, codificacion="cp1252"), clave) | {"url": v}
            except ValueError:
                continue
        raise


def co_camara(red, u):
    return leer_co_camara(red.texto(u)) | {"url": u}


def cr_delfino(red, i):
    u = f"https://delfino.cr/asamblea/proyecto/{i}"
    return leer_cr_delfino(red.texto(u)) | {"url": u}


def avisos_ec(red, _):
    b = "https://www.asambleanacional.gob.ec"
    t = red.texto(b + "/es")
    return [a | {"url": urllib.parse.urljoin(b, a["url"])} for a in enlaces(t, r"/noticia/\d")]


def avisos_pe(red, _):
    b = "https://comunicaciones.congreso.gob.pe"
    return enlaces(red.texto(b + "/noticias/"), r"/noticias/[\w-]{12}") + enlaces(red.texto(b + "/despacho-informa/"), r"/despacho-informa/[\w-]{12}")


def avisos_py(red, _):
    return enlaces(red.texto("https://diputados.gov.py/noticias/noticias"), r"/noticias/noticias/\d")


def avisos_do(red, palabras):
    r = []
    for b in ("https://www.senadord.gob.do", "https://camaradediputados.gob.do"):
        q = urllib.parse.urlencode({"search": palabras, "per_page": 10, "_fields": "date,link,title"})
        for p in json.loads(red.texto(f"{b}/wp-json/wp/v2/posts?{q}")):
            r.append({"titulo": limpio(html.unescape(p["title"]["rendered"]))[:220], "url": p["link"], "fecha": p["date"][:10]})
    return r


def avisos_ht(red, _):
    return leer_rss(red.texto("https://www.haitilibre.com/rss-flash-fr.xml"))


PROYECTOS = {f.__name__: f for f in (br_camara, ar_senado, mx_minutas, co_camara, cr_delfino)}
AVISOS = {"ec": avisos_ec, "pe": avisos_pe, "py": avisos_py, "do": avisos_do, "ht": avisos_ht}
