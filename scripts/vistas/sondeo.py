"""Sondeo temporal de fuentes de tramitación. Respeta robots.txt con red.py."""
import re, sys, json, threading, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vigilancia"))
from red import Red
U = """
co https://www.camara.gov.co/regulacion-de-redes-sociales
co https://www.camara.gov.co/proteccion-de-datos-personales/
coq https://www.camara.gov.co/?s=inteligencia+artificial+025
coq https://www.camara.gov.co/?s=ley+olimpia
ecn https://www.asambleanacional.gob.ec/es
ecn https://www.asambleanacional.gob.ec/es/noticias-boletines
pyn https://diputados.gov.py/noticias/noticias
pyn https://diputados.gov.py/
pen https://comunicaciones.congreso.gob.pe/noticias/
pen https://comunicaciones.congreso.gob.pe/despacho-informa/
don https://www.senadord.gob.do/?s=inteligencia+artificial
don https://camaradediputados.gob.do/?s=ciberseguridad
don https://camaradediputados.gob.do/wp-json/wp/v2/search?search=ciberseguridad&per_page=5
don https://www.senadord.gob.do/wp-json/wp/v2/search?search=inteligencia+artificial&per_page=5
mx https://www.diputados.gob.mx/LeyesBiblio/iniclave.htm
mx https://www.diputados.gob.mx/LeyesBiblio/senclave.htm
mx2 https://www.diputados.gob.mx/LeyesBiblio/iniclave2.htm
clv https://opendata.camara.cl/camaradiputados/WServices/WSLegislativo.asmx/retornarVotacionesXProyectoLey?prmNumeroBoletin=16821-19
clt https://opendata.camara.cl/camaradiputados/WServices/WSLegislativo.asmx?op=retornarVotacionesXProyectoLey
pac https://www.gacetaoficial.gob.pa/
htl https://www.lemoniteur.ht/
nisl https://noticias.asamblea.gob.ni/
""".split("\n")
red = Red(tope=120, pausa=1.5, plazo=30)
def uno(k, u):
    try:
        b = red.pedir(u, intentos=1); t = b.decode("utf-8", "replace") if k[:2] != "mx" else b.decode("latin-1")
        v = " ".join(re.sub(r"(?is)<(script|style|svg).*?</\1>|<[^>]+>", " ", t).split())
        o = []
        if k == "co": o = [v[max(0, m.start()-80):m.start()+500] for m in re.finditer(r"Estado|ESTADO", v)][:4]
        elif k in ("coq", "ecn", "pyn", "pen", "don", "pac", "nisl", "htl"):
            o = [f"{h} => {' '.join(re.sub('<[^>]+>', ' ', x).split())[:110]}" for h, x in re.findall(r'(?is)<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t) if len(re.sub('<[^>]+>|\\s', '', x)) > 38][:12] or [v[:500]]
        elif k[:2] == "mx":
            o = re.findall(r'href="([^"]*clave[^"]*htm)"', t)[:10] + [v[max(0, m.start()-500):m.start()+500] for c in ("1P-19 ", "1P-160", "1P- 160", "2P-132", "1P- 19 ") for m in list(re.finditer(c, v))[:1]]
        else: o = [v[:1200]]
        print(f"OK {k} {u} bytes={len(b)}\n  " + "\n  ".join(o) + "\n", flush=True)
    except Exception as e:
        print(f"MAL {k} {u} {type(e).__name__} {str(e)[:150]}\n", flush=True)
hs = [threading.Thread(target=uno, args=l.split(" ", 1)) for l in U if l.strip()]
[h.start() for h in hs]; [h.join() for h in hs]
