"""Un lector por fuente oficial.

Cada lector recibe la red y una ventana de fechas y entrega diccionarios con:
cc, fuente, titulo, numero, tipo (opcional), organismo, fecha (AAAA-MM-DD), url.
Un lector solo transcribe lo que publica la fuente: no filtra ni interpreta.
Si la página cambia de forma y deja de traer resultados, el lector entrega cero
ítems y la alerta de fuente vacía lo hace visible.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import urllib.parse
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from http.client import HTTPException

from red import Red

MESES = {m: i for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
MESES |= {"setiembre": 9}


def limpio(s: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s or "")).split())


def renglones(s: str) -> list[str]:
    s = re.sub(r"<br\s*/?>|</p>|</li>|</h\d>|</div>", "\n", s)
    return [x for x in (limpio(r) for r in s.split("\n")) if x]


def dias(desde: date, hasta: date, por_semana: int = 7):
    """Días de la ventana; por_semana=5 deja lunes a viernes y 6 suma el sábado."""
    d = desde
    while d <= hasta:
        if d.weekday() < por_semana:
            yield d
        d += timedelta(1)


def pdf_a_texto(pdf: bytes, *opciones: str) -> str:
    r = subprocess.run(["pdftotext", *opciones, "-", "-"], input=pdf, capture_output=True, timeout=120)
    if r.returncode:
        raise OSError("pdftotext no pudo leer el archivo")
    return r.stdout.decode("utf-8", "replace")


class LecturaParcial(Exception):
    """Algunos días no se pudieron leer: lo leído sirve, pero hay que volver."""

    def __init__(self, primer_dia: date, cuantos: int, causa: Exception):
        super().__init__(f"faltaron {cuantos} días desde el {primer_dia} ({causa!r:.80})")
        self.primer_dia = primer_dia


def intentar_dias(desde: date, hasta: date, leer, por_semana: int = 5):
    """Lee día por día. Un día sin edición (404) no es falla; los que fallan se
    informan al final, para que la próxima corrida vuelva a leerlos."""
    bien, fallidos, ultimo_error = 0, [], None
    for d in dias(desde, hasta, por_semana):
        try:
            yield from leer(d)
            bien += 1
        except (OSError, ValueError, HTTPException) as err:
            ultimo_error = err
            if getattr(err, "code", 0) != 404:
                fallidos.append(d)
    if not bien and ultimo_error:
        raise ultimo_error
    if fallidos:
        raise LecturaParcial(fallidos[0], len(fallidos), ultimo_error)


# ---------------------------------------------------------------- Argentina
def ar_boletin(red: Red, desde: date, hasta: date):
    base = "https://www.boletinoficial.gob.ar"

    def leer(d: date):
        t = red.texto(f"{base}/seccion/primera/{d:%Y%m%d}")
        for ruta, cuerpo in re.findall(
                r'href="(/detalleAviso/primera/\d+/\d{8})"[^>]*>\s*<div class="linea-aviso">(.*?)</div>\s*</a>', t, re.S):
            if not ruta.endswith(f"{d:%Y%m%d}"):
                continue  # la página repite avisos de otro día cuando no hay edición
            partes = [limpio(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", cuerpo, re.S)]
            partes = [p for p in partes if p]
            if not partes:
                continue
            numero = next((p for p in partes[1:] if re.search(r"\d+/\d{4}|^Ley N?[°º ]*\d{5}", p)), "")
            detalle = " ".join(p for p in partes[1:] if p != numero)
            yield {"titulo": f"{numero}. {partes[0]}. {re.sub(r'^[A-Z]+-[0-9A-Z#-]+ ?-? ?', '', detalle)}".strip(". "),
                   "numero": numero, "organismo": partes[0], "fecha": str(d), "url": base + ruta}
    yield from intentar_dias(desde, hasta, leer)


def ar_detalle(red: Red, item: dict) -> str:
    """Encabezado del aviso. La edición argentina titula muchas resoluciones
    solo con su número, así que la materia está recién en el texto."""
    t = red.texto(item["url"])
    m = re.search(r'id="cuerpoDetalleAviso"(.*?)</section>', t, re.S) or re.search(r"<article(.*?)</article>", t, re.S)
    return limpio("<" + m[1])[:1500] if m else ""


# ------------------------------------------------------------------ Bolivia
def _bo(red: Red, desde: date, hasta: date, clase: str):
    for pagina in range(1, 40):
        t = red.texto(f"http://www.gacetaoficialdebolivia.gob.bo/normas/{clase}?page={pagina}")
        fichas = re.split(r'<div class="norma-card', t)[1:]
        fechas = []
        for f in fichas:
            tipo = limpio("".join(re.findall(r'norma-tipo">(.*?)</span>', f, re.S)[:1]))
            nro = limpio("".join(re.findall(r'norma-nro">(.*?)</span>', f, re.S)[:1]))
            resumen = limpio("".join(re.findall(r'norma-resumen">(.*?)</div>', f, re.S)[:1]))
            fe = re.search(r"Publicado:\s*(\d\d)-(\d\d)-(\d{4})", f)
            url = re.search(r'data-share-url="([^"]+)"', f)
            if not fe:
                continue
            fecha = f"{fe[3]}-{fe[2]}-{fe[1]}"
            fechas.append(fecha)
            if str(desde) <= fecha <= str(hasta):
                yield {"titulo": f"{tipo} {nro}. {resumen}", "numero": f"{tipo} {nro}", "organismo": "",
                       "fecha": fecha, "url": url[1] if url else ""}
        if not fechas or max(fechas) < str(desde):
            return


def bo_leyes(red, desde, hasta):
    yield from _bo(red, desde, hasta, "leyes")


def bo_decretos(red, desde, hasta):
    yield from _bo(red, desde, hasta, "decretos")


# ------------------------------------------------------------------- Brasil
def br_camara(red: Red, desde: date, hasta: date):
    """Proyectos de ley presentados. Se piden por semana para no pasar el
    máximo de páginas que entrega el servicio."""
    base = "https://dadosabertos.camara.leg.br/api/v2/proposicoes"
    inicio = desde
    while inicio <= hasta:
        fin = min(inicio + timedelta(6), hasta)
        for pagina in range(1, 20):
            q = urllib.parse.urlencode([("siglaTipo", "PL"), ("siglaTipo", "PLP"), ("siglaTipo", "PEC"), ("siglaTipo", "MPV"),
                                        ("dataApresentacaoInicio", inicio), ("dataApresentacaoFim", fin),
                                        ("itens", 100), ("pagina", pagina), ("ordem", "ASC"), ("ordenarPor", "id")])
            datos = json.loads(red.texto(f"{base}?{q}"))["dados"]
            for p in datos:
                sigla = p["siglaTipo"]
                yield {"titulo": f"{sigla} {p['numero']}/{p['ano']}. {limpio(p.get('ementa'))}",
                       "numero": f"{sigla} {p['numero']}/{p['ano']}",
                       "tipo": "medida-provisoria" if sigla == "MPV" else "proyecto", "organismo": "Câmara dos Deputados",
                       "fecha": (p.get("dataApresentacao") or str(fin))[:10],
                       "url": f"https://www.camara.leg.br/propostas-legislativas/{p['id']}"}
            if len(datos) < 100:
                break
        inicio = fin + timedelta(1)


BR_TEMAS = {"inteligência artificial": "ia", "dados pessoais": "pdp", "plataformas digitais": "plataformas", "redes sociais": "plataformas", "internet": "plataformas",
            "cibernética": "ciberseguridad", "telecomunicações": "telecom", "ativos virtuais": "fintech", "pagamento eletrônico": "fintech",
            "direitos autorais": "propiedad-intelectual", "assinatura eletrônica": "identidad-digital", "crianças ambiente digital": "menores-online"}


def br_movimientos(red: Red, desde: date, hasta: date):
    """Proyectos de la materia que ganaron una votación en la ventana.

    El listado de votaciones no trae la ementa y el de proyectos no dice si el
    movimiento fue una votación, así que se cruzan los dos."""
    base = "https://dadosabertos.camara.leg.br/api/v2"
    aprobados: dict[str, dict] = {}
    for pagina in range(1, 16):
        q = urllib.parse.urlencode({"dataInicio": desde, "dataFim": hasta, "itens": 100, "pagina": pagina, "ordem": "DESC", "ordenarPor": "dataHoraRegistro"})
        datos = json.loads(red.texto(f"{base}/votacoes?{q}"))["dados"]
        for v in datos:
            # El id de la votación empieza con el id del proyecto votado.
            if v.get("aprovacao") == 1 and re.search(
                    r"(?i)aprovad[oa]s?,? .{0,40}(?:parecer|substitutivo|projeto|proposta|reda[cç][aã]o final|subemenda|medida provis)", v.get("descricao") or ""):
                aprobados.setdefault(v["id"].split("-")[0], v)
        if len(datos) < 100:
            break
    if not aprobados:
        return
    vistos = set()
    for tema, area in BR_TEMAS.items():
        q = urllib.parse.urlencode([("siglaTipo", s) for s in ("PL", "PLP", "PEC", "MPV")] + [
            ("keywords", tema), ("dataInicio", desde), ("dataFim", hasta), ("itens", 100), ("ordem", "DESC"), ("ordenarPor", "id")])
        for p in json.loads(red.texto(f"{base}/proposicoes?{q}"))["dados"]:
            n = f"{p['siglaTipo']} {p['numero']}/{p['ano']}"
            if (v := aprobados.get(str(p["id"]))) and n not in vistos:
                vistos.add(n)
                yield {"titulo": f"{n}. {limpio(p.get('ementa'))}", "numero": n, "tipo": "proyecto", "organismo": "Câmara dos Deputados",
                       "fecha": (v.get("data") or str(hasta))[:10], "movimiento": limpio(v.get("descricao"))[:200], "areas_fuente": [area],
                       "url": f"https://www.camara.leg.br/propostas-legislativas/{p['id']}"}


def br_bcb(red: Red, desde: date, hasta: date):
    base = "https://www.bcb.gov.br/api/search/app/normativos/buscanormativos"
    for pagina in range(80):
        q = urllib.parse.urlencode({"querytext": "ContentType:normativo", "rowlimit": 100, "startrow": pagina * 100,
                                    "sortlist": "Data1OWSDATE:descending"})
        filas = json.loads(red.texto(f"{base}?{q}"))["Rows"]
        fechas = []
        for f in filas:
            m = re.search(r"(\d\d)/(\d\d)/(\d{4})", f.get("RefinableString01") or "")
            fecha = f"{m[3]}-{m[2]}-{m[1]}" if m else (f.get("data") or "")[:10]
            fechas.append(fecha)
            tipo = f.get("TipodoNormativoOWSCHCS") or ""
            # Comunicados y cartas circulares son avisos, no normas generales.
            if not (str(desde) <= fecha <= str(hasta)) or tipo in ("Comunicado", "Carta Circular", "Ato de Diretor", "Ato do Presidente"):
                continue
            n = (f.get("NumeroOWSNMBR") or "0").split(".")[0]
            yield {"titulo": f"{limpio(f.get('title'))}. {limpio(f.get('AssuntoNormativoOWSMTXT'))}", "numero": limpio(f.get("title")),
                   "tipo": "resolucion", "organismo": "Banco Central do Brasil", "fecha": fecha,
                   "url": "https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?" +
                          urllib.parse.urlencode({"tipo": tipo, "numero": n})}
        if not fechas or max(fechas) < str(desde):
            return


def br_anpd(red: Red, desde: date, hasta: date):
    t = red.texto("https://www.gov.br/anpd/pt-br/acesso-a-informacao/institucional/atos-normativos/regulamentacoes_anpd")
    for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        celdas = [limpio(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)]
        if len(celdas) < 2:
            continue
        m = re.search(r"de (\d{1,2})º? de (\w+) de (\d{4})", celdas[0])
        meses = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
        if not m or m[2].lower() not in meses:
            continue
        fecha = f"{m[3]}-{meses.index(m[2].lower()) + 1:02d}-{int(m[1]):02d}"
        url = re.search(r'href="([^"]+)"', fila)
        if str(desde - timedelta(10)) <= fecha <= str(hasta):
            yield {"titulo": f"{celdas[0]}. {celdas[1]}", "numero": celdas[0].split(",")[0], "tipo": "resolucion", "organismo": "ANPD",
                   "fecha": fecha, "url": html.unescape(url[1]) if url else ""}


MESES_PT = {m: i for i, m in enumerate("janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(), 1)} | {"marco": 3}
# Estas páginas se actualizan días o semanas después de la publicación. Se relee
# más atrás de la ventana; la cola reconoce lo que ya tenía y no lo repite.
BR_ATRASO_LEYES, BR_ATRASO_PAGINAS = 14, 45


def fecha_pt(texto: str) -> str:
    """Primera fecha escrita en portugués ("2 de outubro de 2026", "24.12.2026") como AAAA-MM-DD."""
    if m := re.search(r"(?i)(\d{1,2})[º°]? de (\w+) de (\d{4})", texto):
        if mes := MESES_PT.get(m[2].lower()):
            return f"{m[3]}-{mes:02d}-{int(m[1]):02d}"
    if m := re.search(r"\b(\d\d)[./](\d\d)[./](\d{4})\b", texto):
        return f"{m[3]}-{m[2]}-{m[1]}"
    return ""


BR_RANGOS = {"Lei": "ley", "Lei Complementar": "ley-complementaria", "Medida Provisória": "medida-provisoria", "Decreto": "decreto",
             "Decreto Legislativo": "decreto-legislativo", "Emenda Constitucional": "ley"}


def br_legislacao(red: Red, desde: date, hasta: date):
    """Leyes, medidas provisorias, decretos y enmiendas, en la base de legislación
    de la Cámara. La descarga entrega hasta 300 normas; si se llega a ese número
    se parte la ventana para no perder ninguna."""
    pendientes = [(desde - timedelta(BR_ATRASO_LEYES), hasta)]
    while pendientes:
        a, b = pendientes.pop()
        q = urllib.parse.urlencode({"geral": "", "ano": "", "ordenacao": "data:DESC", "abrangencia": "Legislação Federal", "tipo": "", "origem": "",
                                    "situacao": "", "numero": "", "dataInicio": f"{a:%d/%m/%Y}", "dataFim": f"{b:%d/%m/%Y}"})
        t = red.texto(f"https://www.camara.leg.br/legislacao/busca/exportar?{q}")
        normas = re.findall(r'<li>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>(.*?)</li>', t, re.S)
        if len(normas) >= 300 and b > a:
            medio = a + (b - a) // 2
            pendientes += [(a, medio), (medio + timedelta(1), b)]
            continue
        for url, nombre, resto in normas:
            nombre = limpio(nombre)
            rango = BR_RANGOS.get(re.split(r" n[º°o.]", nombre)[0])
            if not rango:
                continue  # actos internos de la Cámara y del Senado
            # Los decretos legislativos no traen el día en el nombre, pero sí en la dirección.
            fecha = fecha_pt(nombre) or fecha_pt(" de ".join(re.findall(r"-(\d{1,2})-(\w+)-(\d{4})-", url)[0]) if re.search(r"-\d{1,2}-\w+-\d{4}-", url) else "") or str(b)
            ementa = re.sub(r"^.*?Ementa:\s*", "", limpio(re.split(r"Situa[cç][aã]o:", resto)[0]))
            yield {"titulo": f"{nombre}. {ementa}", "numero": f"{nombre.split(',')[0]}/{fecha[:4]}", "tipo": rango, "numero_unico": True,
                   "organismo": "Congresso Nacional" if rango in ("ley", "ley-complementaria", "decreto-legislativo") else "Presidência da República",
                   "fecha": fecha, "url": html.unescape(url)}


def br_apostas(red: Red, desde: date, hasta: date):
    """Portarias e instrucciones de la Secretaría de Premios y Apuestas."""
    t = red.texto("https://www.gov.br/fazenda/pt-br/composicao/orgaos/secretaria-de-premios-e-apostas/apostas-de-quota-fixa/legislacao/apostas")
    for li in re.findall(r"<li[^>]*>(.*?)</li>", t, re.S):
        texto = limpio(li)
        # Leyes, decretos y resoluciones del Banco Central llegan por su propia fuente.
        m = re.match(r"(?i)((?:portaria|instru[cç][aã]o normativa)[^,]{3,90}), (?:de )?\d", texto)
        fecha = fecha_pt(texto[:200])
        if m and str(desde - timedelta(BR_ATRASO_PAGINAS)) <= fecha <= str(hasta):
            url = re.search(r'href="([^"]+)"', li)
            yield {"titulo": texto, "numero": m[1], "tipo": "resolucion", "organismo": "Secretaria de Prêmios e Apostas", "fecha": fecha,
                   "areas_fuente": ["plataformas"], "url": html.unescape(url[1]) if url else ""}


def br_cvm(red: Red, desde: date, hasta: date):
    """Últimas resoluciones del regulador del mercado de valores."""
    base = "https://conteudo.cvm.gov.br"
    t = red.texto(f"{base}/legislacao/resolucoes.html")
    for url, nombre, resto in re.findall(r'<a href="(/legislacao/resolucoes/resol\d+\.html)"[^>]*><b>(.*?)</b></a>(.*?)</li>', t[t.find("Mais Recentes"):], re.S):
        detalle = re.search(r"<div>(.*?)</div>", resto, re.S)
        detalle = limpio(detalle[1] if detalle else "")
        fecha = fecha_pt(detalle[detalle.find("(Publicada"):]) if "(Publicada" in detalle else ""
        if str(desde - timedelta(BR_ATRASO_PAGINAS)) <= fecha <= str(hasta):
            yield {"titulo": f"{limpio(nombre)}. {detalle.split('(Publicada')[0].strip()}", "numero": f"{limpio(nombre)}/{fecha[:4]}", "tipo": "resolucion",
                   "ementa_completa": True, "organismo": "Comissão de Valores Mobiliários (CVM)", "fecha": fecha, "url": base + url}


def br_iti(red: Red, desde: date, hasta: date):
    """Resoluciones del comité de la infraestructura de firma digital (ICP-Brasil)."""
    t = red.texto("https://www.gov.br/iti/pt-br/assuntos/legislacao/resolucoes")
    for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)
        if len(c) < 3:
            continue
        nombre, detalle = limpio(c[0]), limpio(c[2])
        pub = re.search(r"D\.? ?O\.? ?U\.?,? (?:de )?(.{8,30})", detalle)
        fecha = fecha_pt(pub[1]) if pub else ""
        if str(desde - timedelta(BR_ATRASO_PAGINAS)) <= fecha <= str(hasta):
            url = re.search(r'href="([^"]+)"', c[0])
            yield {"titulo": f"{nombre.replace('Resolução', 'Resolução CG ICP-Brasil')}. {detalle.split('Este texto não substitui')[0].strip()}", "numero": f"{nombre}/{fecha[:4]}",
                   "tipo": "resolucion", "organismo": "Comitê Gestor da ICP-Brasil", "fecha": fecha, "areas_fuente": ["identidad-digital"], "url": html.unescape(url[1]) if url else ""}


def br_tse(red: Red, desde: date, hasta: date):
    """Resoluciones del Tribunal Superior Electoral: las de propaganda fijan
    reglas sobre inteligencia artificial y plataformas."""
    inicio = desde - timedelta(BR_ATRASO_PAGINAS)
    for anio in range(inicio.year, hasta.year + 1):
        try:
            t = red.texto(f"https://www.tse.jus.br/legislacao/compilada/res/{anio}")
        except OSError as err:
            if getattr(err, "code", 0) == 404 and anio == hasta.year:
                return  # la página del año se crea con la primera resolución
            raise
        for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
            c = re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)
            url = re.search(r'href="([^"]+)"', c[0]) if len(c) > 1 else None
            fecha = fecha_pt(limpio(c[0])) if url else ""
            if url and str(inicio) <= fecha <= str(hasta):
                nombre = limpio(c[0]).split(",")[0]
                yield {"titulo": f"{nombre}. {limpio(c[1])}", "numero": f"{nombre}/{anio}", "tipo": "resolucion", "ementa_completa": True, "organismo": "Tribunal Superior Eleitoral",
                       "fecha": fecha, "url": html.unescape(url[1])}


# -------------------------------------------------------------------- Chile
def cl_diario(red: Red, desde: date, hasta: date):
    base = "https://www.diariooficial.interior.gob.cl/edicionelectronica/index.php"

    def leer(d: date):
        t = red.texto(f"{base}?date={d:%d-%m-%Y}")
        otras = {u for u in re.findall(r'href="index\.php\?date=[\d-]+&amp;edition=(\d+)"', t)}
        # Una edición extraordinaria del mismo día trae su propio número.
        paginas = [t] + ([red.texto(f"{base}?date={d:%d-%m-%Y}&edition={e}") for e in sorted(otras)[1:]] if len(otras) > 1 else [])
        vistos = set()
        for pag in paginas:
            organismo = ["", ""]
            for m in re.finditer(r'class="title([345])"[^>]*>(.*?)</td>|<tr class="content">\s*<td>(.*?)</td>\s*<td>\s*<a[^>]*href="([^"]+)"', pag, re.S):
                if m[1]:
                    organismo = [limpio(m[2]), ""] if m[1] != "5" else [organismo[0], limpio(m[2])]
                    continue
                titulo = limpio(m[3])
                if m[4] in vistos or f"/{d:%Y/%m/%d}/" not in m[4]:
                    continue
                vistos.add(m[4])
                yield {"titulo": titulo, "numero": titulo.split(".-")[0], "organismo": " / ".join(x for x in organismo if x),
                       "fecha": str(d), "url": m[4]}
    yield from intentar_dias(desde, hasta, leer, 6)


def _cl_camara(red: Red, desde: date, hasta: date, clase: str):
    for anio in range(desde.year, hasta.year + 1):
        t = red.texto("https://opendata.camara.cl/camaradiputados/WServices/WSLegislativo.asmx/"
                      f"retornar{clase}XAnno?prmAnno={anio}")
        for p in re.findall(r"<ProyectoLey>(.*?)</ProyectoLey>", t, re.S):
            campo = lambda k: limpio("".join(re.findall(rf"<{k}[^>]*>(.*?)</{k}>", p, re.S)[:1]))
            fecha, boletin = campo("FechaIngreso")[:10], campo("NumeroBoletin")
            if str(desde) <= fecha <= str(hasta):
                yield {"titulo": f"Boletín {boletin}. {campo('Nombre')}", "numero": f"Boletín {boletin}", "tipo": "proyecto",
                       "organismo": "Congreso Nacional", "fecha": fecha, "iniciativa": campo("TipoIniciativa"),
                       "url": f"https://www.camara.cl/legislacion/ProyectosDeLey/tramitacion.aspx?prmBOLETIN={boletin}"}


def cl_mensajes(red, desde, hasta):
    yield from _cl_camara(red, desde, hasta, "Mensajes")


def cl_mociones(red, desde, hasta):
    yield from _cl_camara(red, desde, hasta, "Mociones")


# ----------------------------------------------------------------- Colombia
def co_crc(red: Red, desde: date, hasta: date):
    base = "https://www.crcom.gov.co"
    for pagina in range(60):
        t = red.texto(f"{base}/es/normatividad?page={pagina}")
        fechas = []
        for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", t[t.find("<tbody"):], re.S):
            c = [limpio(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)]
            fe = re.search(r'datetime="(\d{4}-\d\d-\d\d)', fila)
            if len(c) < 5 or not fe:
                continue
            fechas.append(fe[1])
            url = re.search(r'href="([^"]+)"', fila)
            if str(desde) <= fe[1] <= str(hasta) and c[0] != "Concepto":
                yield {"titulo": f"{c[0]} CRC {c[1]} de {c[3]}. {c[2]}", "numero": f"{c[0]} CRC {c[1]} de {c[3]}",
                       "organismo": "CRC, Comisión de Regulación de Comunicaciones", "fecha": fe[1],
                       "url": urllib.parse.urljoin(base, html.unescape(url[1])) if url else ""}
        # Los conceptos traen fechas desordenadas: se corta cuando toda la página es antigua.
        if not fechas or max(fechas) < str(desde):
            return


def co_mintic(red: Red, desde: date, hasta: date):
    """Boletín mensual del normograma de MinTIC: decretos, leyes y resoluciones del sector."""
    base = "https://normograma.mintic.gov.co/mintic/compilacion/"
    nombres = {v: k for k, v in MESES.items() if k != "setiembre"}
    indice = red.texto(base + "novedades.html")
    for anio, mes in sorted({(d.year, d.month) for d in dias(desde - timedelta(31), hasta)}):
        enlace = re.search(rf'href="(boletin_juridico_[^"]*_{nombres[mes]}_{anio}\.html)"', indice)
        if not enlace:
            continue
        mensual = red.texto(base + enlace[1])
        for sub in sorted(set(re.findall(r'href="(boletin_juridico_de_[^"]+\.html)"', mensual))):
            if re.search(r"autos|sentencias|conceptos|directivas", sub):
                continue
            t = red.texto(base + sub)
            organismo = "Presidencia de la República" if "presidencia" in sub else \
                "Ministerio de Tecnologías de la Información y las Comunicaciones" if "mtic" in sub else sub.rsplit("_", 1)[-1][:-5].upper()
            r = renglones(re.sub(r"</(?:a|span|p|h\d|button)>", "\n", t))
            for i, linea in enumerate(r[:-1]):
                if re.match(r"(?:Ley|Decreto|Resoluci[oó]n|Circular)\b.{0,60}\bde \d{4}$", linea) and len(r[i + 1]) > 15:
                    # El boletín no da el día: se usa el fin de mes y se marca como aproximada.
                    fin = (date(anio + mes // 12, mes % 12 + 1, 1) - timedelta(1))
                    yield {"titulo": f"{linea}. {r[i + 1]}", "numero": linea, "organismo": organismo, "fecha": str(min(fin, hasta)),
                           "fecha_aproximada": True, "url": base + sub}


def _co_senado(red: Red, archivo: str, campos: dict) -> list[dict]:
    limite = "vigilancia7f3a"
    cuerpo = "".join(f'--{limite}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in campos.items()) + f"--{limite}--\r\n"
    r = json.loads(red.pedir(f"https://leyes.senado.gov.co/api/{archivo}", cuerpo.encode(),
                             tipo=f"multipart/form-data; boundary={limite}").decode("utf-8", "replace"))
    return r.get("data") or []


def co_leyes(red: Red, desde: date, hasta: date):
    """Leyes sancionadas. Casi todos los títulos empiezan con "por", así que
    esa palabra trae el listado completo en una sola consulta."""
    for p in _co_senado(red, "search_lys.php", {"palabra_clave": "por"}):
        f = str(p.get("fecha") or "")
        m = re.search(r"(\d{4})-(\d\d)-(\d\d)", f) or re.search(r"(?P<d>\d\d)/(?P<m>\d\d)/(?P<a>\d{4})", f)
        if not m:
            continue
        fecha = m[0] if "-" in m[0] else f"{m['a']}-{m['m']}-{m['d']}"
        if str(desde) <= fecha <= str(hasta):
            n = limpio(str(p.get("numero_ley") or ""))
            yield {"titulo": f"Ley {n} de {fecha[:4]}. {limpio(p.get('titulo'))}", "numero": f"Ley {re.split(r'[ /-]', n)[0]} de {fecha[:4]}", "tipo": "ley",
                   "organismo": "Congreso de la República", "fecha": fecha, "url": "https://leyes.senado.gov.co/"}


def co_proyectos(red: Red, desde: date, hasta: date):
    """Proyectos de la legislatura en curso. El servicio no informa la fecha de
    ingreso, así que la novedad se detecta comparando con lo ya visto."""
    a = hasta.year if hasta >= date(hasta.year, 7, 20) else hasta.year - 1
    for p in _co_senado(red, "search_pdly.php", {"legislatura": f"{a}-{a + 1}"}):
        n = p.get("numero_senado") or p.get("numero_camara") or ""
        yield {"titulo": f"Proyecto de ley {n}. {limpio(p.get('titulo'))}", "numero": f"PL {n}", "tipo": "proyecto",
               "organismo": "Congreso de la República", "fecha": str(p.get("fecha_presentacion") or hasta)[:10],
               "fecha_aproximada": not p.get("fecha_presentacion"), "estado_tramite": limpio(p.get("estado")),
               "url": "https://leyes.senado.gov.co/"}


# ------------------------------------------------------------------ Ecuador
# Comienzo de un acto en el índice ecuatoriano: su número o el verbo.
EC_INICIO = re.compile(r"(?:N(?:o|ro)\.? ?|RESOLUCI[OÓ]N|ACUERDO|DECRETO|LEY\b|ORDENANZA|REGLAMENTO|EXTRACTO|FE DE ERRATAS|CONVENIO|CIRCULAR|C\.D\.|\d{1,4} Se\b|Se [a-z]|[A-Z]{2,}[\w./&-]*\d)")


def unir_renglones(lineas):
    """El índice corta un mismo acto en varios renglones: se vuelven a juntar.
    También separa dos actos que quedaron en el mismo renglón."""
    actos: list[list[str]] = []
    for org, texto in lineas:
        for k, parte in enumerate(re.split(r"\s(?=\d{1,4} Se [a-z])", texto)):
            sigue = k == 0 and actos and actos[-1][0] == org and not EC_INICIO.match(parte)
            if sigue:
                actos[-1][1] += " " + parte
            else:
                actos.append([org, parte])
    return actos


def ec_registro(red: Red, desde: date, hasta: date):
    for pagina in range(1, 260):
        t = red.texto(f"https://www.registroficial.gob.ec/feed/?paged={pagina}")
        fechas = []
        for it in re.findall(r"<item>(.*?)</item>", t, re.S):
            fecha = str(parsedate_to_datetime(re.search(r"<pubDate>(.*?)</pubDate>", it)[1]).date())
            fechas.append(fecha)
            edicion, url = limpio(re.search(r"<title>(.*?)</title>", it, re.S)[1]), limpio(re.search(r"<link>(.*?)</link>", it, re.S)[1])
            if not str(desde) <= fecha <= str(hasta) or "Constitucional" in edicion:
                continue
            cuerpo = re.search(r"<content:encoded><!\[CDATA\[(.*?)\]\]>", it, re.S)
            organismo, bloques = "", []
            for linea in renglones(cuerpo[1] if cuerpo else ""):
                # Los organismos van en mayúsculas y cierran con dos puntos.
                if linea.isupper() and not re.search(r"\d", linea) and len(linea) < 140 and (linea.endswith(":") or re.match(r"(?:MINISTERIO|AGENCIA|SUPERINTENDENCIA|INSTITUTO|SERVICIO|SECRETAR|JUNTA|BANCO|CONSEJO|FUNCI[OÓ]N|DIRECCI[OÓ]N|GOBIERNOS|PRESIDENCIA)", linea)):
                    if not re.match(r"(?:ACUERDOS?|RESOLUCI[OÓ]N(?:ES)?|DECRETOS?|EXTRACTOS?|CONVENIOS?)\b", linea):
                        organismo = linea.strip(": ")
                    continue
                if len(linea) < 25 and bloques is not None and not re.search(r"\d", linea):
                    continue
                if len(linea) < 60 and re.search(r"\d", linea) and not re.search(r"\bSe\b|expid|reform", linea):
                    bloques.append([organismo, linea, ""])  # número suelto; el título viene después
                elif bloques and not bloques[-1][2] and bloques[-1][0] == organismo:
                    bloques[-1][2] = linea
                else:
                    bloques.append([organismo, "", linea])
            if "AUTÓNOMOS DESCENTRALIZADOS" in (cuerpo[1] if cuerpo else "")[:200]:
                continue  # ordenanzas municipales
            for org, tit in unir_renglones([(org, f"{num} {tit}".strip()) for org, num, tit in bloques]):
                yield {"titulo": tit, "numero": tit.split(" Se ")[0][:60] if " Se " in tit[:80] else tit.split(" ")[0], "organismo": org, "fecha": fecha, "url": url}
        if not fechas or max(fechas) < str(desde):
            return


def ec_asamblea(red: Red, desde: date, hasta: date):
    t = red.texto("https://www.asambleanacional.gob.ec/es/leyes-aprobadas")
    for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", t[t.find("<tbody"):], re.S):
        c = [limpio(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)]
        m = re.search(r"(\d\d)-(\d\d)-(\d{4})", c[2]) if len(c) > 2 else None
        url = re.search(r'href="([^"]+)"', fila)
        if m and str(desde) <= (f := f"{m[3]}-{m[2]}-{m[1]}") <= str(hasta):
            yield {"titulo": c[1], "numero": c[2], "tipo": "ley", "organismo": "Asamblea Nacional", "fecha": f, "url": url[1] if url else ""}


# ------------------------------------------------------------------- México
def mx_dof(red: Red, desde: date, hasta: date):
    def leer(d: date):
        j = json.loads(red.texto(f"https://sidof.segob.gob.mx/dof/sidof/notas/{d:%d-%m-%Y}"))
        for edicion in ("NotasMatutinas", "NotasVespertinas", "NotasExtraordinarias"):
            for n in j.get(edicion) or []:
                if n.get("titulo"):
                    yield {"titulo": limpio(n["titulo"]), "numero": "", "organismo": limpio(n.get("codOrgaDos") or n.get("nombreCodOrgaUno")),
                           "fecha": str(d), "url": f"https://www.dof.gob.mx/nota_detalle.php?codigo={n['codNota']}&fecha={d:%d/%m/%Y}"}
    yield from intentar_dias(desde, hasta, leer)


# ------------------------------------------------------------------- Panamá
def pa_gaceta(red: Red, desde: date, hasta: date):
    base = "https://www.gacetaoficial.gob.pa"
    portada = red.texto(base + "/")
    recientes = [int(n) for n in re.findall(r"/storage/gacetas/\d{4}/\d\d/(\d{5})", portada)]
    if not recientes:
        return
    ultima = max(recientes)
    # Una gaceta por día hábil: el buscador de números entrega el código de cada
    # edición (la del día y sus anexas A, B, C...).
    primera = ultima - sum(1 for _ in dias(desde, date.today(), 5)) - 2
    codigos: dict[str, str] = {}
    for prefijo in sorted({str(n)[:4] for n in range(primera, ultima + 1)}):
        for r in json.loads(red.texto(f"{base}/ajax/cbx/gacetas?term={prefijo}")).get("results", []):
            n = re.match(r"\d{5}", str(r.get("text", "")).strip())
            if n and primera <= int(n[0]) <= ultima:
                codigos[str(r["id"])] = str(r["text"])
    for codigo in sorted(codigos, reverse=True):
        t = red.texto(f"{base}/gaceta/{codigo}")
        m = re.search(r"<span>\w+ (\d{1,2}) de (\w+) (?:de )?(\d{4})</span>", t)
        if not m or m[2].lower() not in MESES:
            continue
        fecha = f"{m[3]}-{MESES[m[2].lower()]:02d}-{int(m[1]):02d}"
        if not str(desde) <= fecha <= str(hasta):
            continue
        organismo = ""
        for p in re.finditer(r"<h5>(.*?)</h5>|fw-bolder\">([^<]+)</p>.*?<a class=\"text-primary\" href=\"([^\"]+)\"[^>]*>(.*?)</a>",
                             t[t.find("Tabla de Contenido"):], re.S):
            if p[1]:
                organismo = limpio(p[1])
            else:
                yield {"titulo": f"{limpio(p[2])}. {limpio(p[4])}", "numero": limpio(p[2]), "organismo": organismo, "fecha": fecha, "url": p[3]}


# --------------------------------------------------------------------- Perú
PE_DIAS = 7


def pe_peruano(red: Red, desde: date, hasta: date):
    inicio = desde
    while inicio <= hasta:
        fin = min(inicio + timedelta(PE_DIAS - 1), hasta)
        q = urllib.parse.urlencode({"dateparam": f"{inicio:%m/%d/%Y} 00:00:00"})
        datos = urllib.parse.urlencode({"cddesde": f"{inicio:%d/%m/%Y}", "cdhasta": f"{fin:%d/%m/%Y}", "X-Requested-With": "XMLHttpRequest"}).encode()
        t = red.texto(f"https://diariooficial.elperuano.pe/Normas/Filtro?{q}", datos)
        for art in re.findall(r"<article(.*?)</article>", t, re.S):
            org = limpio("".join(re.findall(r"<h4[^>]*>(.*?)</h4>", art, re.S)[:1]))
            num = limpio("".join(re.findall(r"<h5[^>]*>(.*?)</h5>", art, re.S)[:1]))
            parrafos = [limpio(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", art, re.S)]
            sumilla = max((p for p in parrafos if not p.startswith("Fecha")), key=len, default="")
            url = re.search(r'href="(https?://[^"]+)"', art)
            fe = re.search(r"(\d\d)/(\d\d)/(\d{4})", " ".join(parrafos))
            yield {"titulo": f"{num}. {sumilla}", "numero": num, "organismo": org,
                   "fecha": f"{fe[3]}-{fe[2]}-{fe[1]}" if fe else str(inicio), "url": url[1] if url else ""}
        inicio = fin + timedelta(1)


# ------------------------------------------------------ República Dominicana
def do_decretos(red: Red, desde: date, hasta: date):
    base = "https://presidencia.gob.do"
    for pagina in range(80):
        t = red.texto(f"{base}/decretos?page={pagina}")
        fechas = []
        for art in re.findall(r"<article(.*?)</article>", t, re.S):
            num = re.search(r'href="(/decretos/[^"]+)"[^>]*>(.*?)</a>', art, re.S)
            cuerpo = re.search(r"field--name-body[^>]*>(.*?)</div>", art, re.S)
            fe = re.search(r'datetime="(\d{4}-\d\d-\d\d)', art)
            if not num or not fe:
                continue
            fechas.append(fe[1])
            if str(desde) <= fe[1] <= str(hasta):
                yield {"titulo": f"Decreto {limpio(num[2])}. {limpio(cuerpo[1] if cuerpo else '')}", "numero": f"Decreto {limpio(num[2])}", "tipo": "decreto",
                       "organismo": "Presidencia de la República", "fecha": fe[1], "url": base + num[1]}
        if not fechas or max(fechas) < str(desde):
            return


# -------------------------------------------------------------- El Salvador
def sv_boletin(red: Red, desde: date, hasta: date):
    """Boletín mensual de legislación de la Corte Suprema: resume cada Diario Oficial.
    Sale al mes siguiente, así que se busca el del mes anterior al final de la ventana."""
    nombres = {v: k.capitalize() for k, v in MESES.items() if k != "setiembre"}
    meses = sorted({(d.year, d.month) for d in dias(desde - timedelta(45), hasta)})
    bien, ultimo = 0, None
    for anio, mes in meses:
        pub = date(anio + mes // 12, mes % 12 + 1, 1)
        url = f"https://www.jurisprudencia.gob.sv/ddj/wp-content/uploads/{pub:%Y/%m}/BoletinLegis{nombres[mes]}{anio}.pdf"
        try:
            t = pdf_a_texto(red.pedir(url, intentos=1), "-layout")
            bien += 1
        except OSError as err:
            ultimo = err
            continue
        actual, items = None, []
        for linea in t.splitlines():
            m = re.search(r"Diario Oficial No\.?\s*\d+ del (\d{1,2}) de (\w+)", linea)
            if m and m[2].lower() in MESES:
                actual = f"{anio}-{MESES[m[2].lower()]:02d}-{int(m[1]):02d}"
            elif actual and re.match(r"\s*[•·▪]", linea):
                items.append([actual, re.sub(r"^\s*[•·▪]\s*", "", linea)])
            elif actual and items and linea.strip() and items[-1][0] == actual and re.match(r"\s{3,}", linea):
                items[-1][1] += " " + linea.strip()
        for fecha, titulo in items:
            yield {"titulo": limpio(titulo), "numero": "", "organismo": "", "fecha": fecha, "url": url}
    if not bien and ultimo:
        raise ultimo


# ------------------------------------------------------------------ Uruguay
def uy_impo(red: Red, desde: date, hasta: date):
    base = "https://www.impo.com.uy/diariooficial"

    def leer(d: date):
        url = f"{base}/{d:%Y/%m/%d}/indice.pdf"
        pdf = red.pedir(url)
        if not pdf.startswith(b"%PDF"):
            return  # los feriados responde una página de aviso en vez del índice
        t = pdf_a_texto(pdf)
        organismo = ""
        t = re.sub(r"-\n(?=[a-záéíóúñ])", "", t)
        for bloque in re.split(r"\n(?=\d{1,3} - )", t[max(0, t.find("DOCUMENTOS")):]):
            m = re.match(r"(\d{1,3}) - (.*?)(?:\.{3,}|Pág\.|\(\d[\d.]*\*?R?\))", bloque, re.S)
            if m:
                # El PDF justifica algunas líneas separando las letras: se vuelven a unir.
                titulo = re.sub(r"\b(?:\w ){4,}\w\b", lambda x: x[0].replace(" ", ""), " ".join(m[2].split("Editado por la Direcci")[0].split()))
                yield {"titulo": titulo, "numero": titulo.split(".-")[0][:60], "organismo": organismo, "fecha": str(d), "url": url}
            resto = bloque[m.end():] if m else bloque
            mayus = [x.strip() for x in resto.splitlines() if x.strip().isupper() and len(x.strip()) > 8 and not re.search(r"\d", x)]
            if mayus:
                organismo = " / ".join(mayus[-2:])
    yield from intentar_dias(desde, hasta, leer)


def _uy_gub(red: Red, desde: date, hasta: date, unidad: str, organismo: str):
    base = "https://www.gub.uy"
    for pagina in range(40):
        t = red.texto(f"{base}/{unidad}/institucional/normativa?page={pagina}")
        fechas = []
        for li in re.findall(r'<li class="Media">(.*?)</li>', t, re.S):
            fe = re.search(r"(\d\d)/(\d\d)/(\d{4})", li)
            a = re.search(r'<h3>\s*<a href="([^"]+)"[^>]*>(.*?)</a>', li, re.S)
            if not fe or not a:
                continue
            fecha = f"{fe[3]}-{fe[2]}-{fe[1]}"
            fechas.append(fecha)
            detalle = limpio(li[a.end():])
            if str(desde) <= fecha <= str(hasta):
                yield {"titulo": f"{limpio(a[2])}. {detalle}", "numero": limpio(a[2])[:60], "organismo": organismo, "fecha": fecha, "url": base + a[1]}
        if not fechas or max(fechas) < str(desde):
            return


def uy_urcdp(red, desde, hasta):
    yield from _uy_gub(red, desde, hasta, "unidad-reguladora-control-datos-personales", "URCDP")


def uy_ursec(red, desde, hasta):
    yield from _uy_gub(red, desde, hasta, "unidad-reguladora-servicios-comunicaciones", "URSEC")


def uy_agesic(red, desde, hasta):
    yield from _uy_gub(red, desde, hasta, "agencia-gobierno-electronico-sociedad-informacion-conocimiento", "AGESIC")


# Fuente: función, nombre para mostrar y días sin ítems que se consideran anormales.
FUENTES: dict[str, tuple] = {f.__name__: (f, nombre, dias_vacia) for f, nombre, dias_vacia in [
    (ar_boletin, "Boletín Oficial de Argentina, primera sección", 10),
    (bo_leyes, "Gaceta Oficial de Bolivia, leyes", 60),
    (bo_decretos, "Gaceta Oficial de Bolivia, decretos", 30),
    (br_bcb, "Banco Central de Brasil, normativos", 21),
    (br_anpd, "ANPD de Brasil, regulaciones", 120),
    (br_legislacao, "Cámara de Diputados de Brasil, leyes y decretos publicados", 21),
    (br_apostas, "Secretaría de Premios y Apuestas de Brasil", 90),
    (br_cvm, "CVM de Brasil, resoluciones", 75),
    (br_iti, "ICP-Brasil, resoluciones", 240),
    (br_tse, "Tribunal Superior Electoral de Brasil, resoluciones", 120),
    (br_camara, "Cámara de Diputados de Brasil, proyectos", 30),
    (br_movimientos, "Cámara de Diputados de Brasil, proyectos aprobados en votación", 60),
    (cl_diario, "Diario Oficial de Chile, normas generales", 10),
    (cl_mensajes, "Congreso de Chile, mensajes", 60),
    (cl_mociones, "Congreso de Chile, mociones", 45),
    (co_crc, "CRC de Colombia, normatividad", 45),
    (co_mintic, "Normograma de MinTIC de Colombia", 60),
    (co_leyes, "Senado de Colombia, leyes sancionadas", 90),
    (co_proyectos, "Senado de Colombia, proyectos de ley", 60),
    (do_decretos, "Presidencia de República Dominicana, decretos", 30),
    (ec_registro, "Registro Oficial de Ecuador", 10),
    (ec_asamblea, "Asamblea Nacional de Ecuador, leyes aprobadas", 90),
    (mx_dof, "Diario Oficial de la Federación de México", 10),
    (pa_gaceta, "Gaceta Oficial de Panamá", 14),
    (pe_peruano, "El Peruano, normas legales", 10),
    (sv_boletin, "Boletín de Legislación de El Salvador", 75),
    (uy_impo, "Diario Oficial de Uruguay (IMPO)", 14),
    (uy_urcdp, "URCDP de Uruguay", 90),
    (uy_ursec, "URSEC de Uruguay", 60),
    (uy_agesic, "AGESIC de Uruguay", 240),
]}


def leer(nombre: str, red: Red, desde: date, hasta: date):
    for item in FUENTES[nombre][0](red, desde, hasta):
        yield {"cc": nombre[:2], "fuente": nombre, **item}
