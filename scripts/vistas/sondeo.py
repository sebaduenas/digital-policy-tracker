"""Sondeo temporal de fuentes de tramitación. Respeta robots.txt con red.py."""
import re, sys, json, threading, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vigilancia"))
from red import Red
U = """
brc https://dadosabertos.camara.leg.br/api/v2/proposicoes/2487262
brc https://dadosabertos.camara.leg.br/api/v2/proposicoes?siglaTipo=PL&numero=2331&ano=2022
brc https://dadosabertos.camara.leg.br/api/v2/proposicoes?siglaTipo=PL&numero=4675&ano=2025
brc https://dadosabertos.camara.leg.br/api/v2/proposicoes?siglaTipo=PL&numero=4932&ano=2023
brc https://dadosabertos.camara.leg.br/api/v2/proposicoes?siglaTipo=PL&numero=4752&ano=2025
brc https://dadosabertos.camara.leg.br/api/v2/proposicoes?siglaTipo=MPV&numero=1394&ano=2026
brc https://dadosabertos.camara.leg.br/api/v2/proposicoes?siglaTipo=MPV&numero=1396&ano=2026
clc https://opendata.camara.cl/camaradiputados/WServices/WSLegislativo.asmx/retornarProyectoLey?prmNumeroBoletin=16821-19
clc https://opendata.camara.cl/camaradiputados/WServices/WSLegislativo.asmx/retornarProyectoLey?prmNumeroBoletin=17795-19
clc https://opendata.camara.cl/camaradiputados/WServices/WSLegislativo.asmx
ars https://www.senado.gob.ar/parlamentario/comisiones/verExp/6.26/CD/PL
ars https://www.senado.gob.ar/parlamentario/comisiones/verExp/193.26/PE/PL
ars https://www.senado.gob.ar/parlamentario/comisiones/verExp/367.26/PE/PL
ard https://www.hcdn.gob.ar/proyectos/proyecto.jsp?exp=2130-D-2025
ard https://www.hcdn.gob.ar/proyectos/resultado.html
ard https://www.diputados.gov.ar/proyectos/proyecto.jsp?exp=2130-D-2025
ard2 https://datos.hcdn.gob.ar/dataset/proyectos-parlamentarios
pes https://wb2server.congreso.gob.pe/spley-portal-service/expediente/2026/00447
pes https://wb2server.congreso.gob.pe/spley-portal/
pec https://comunicaciones.congreso.gob.pe/?s=entornos+digitales
pec https://comunicaciones.congreso.gob.pe/noticias/
ecl https://www.asambleanacional.gob.ec/es/noticias
ecl https://www.asambleanacional.gob.ec/es/leyes-aprobadas
ecl https://www.asambleanacional.gob.ec/es/consulta-de-proyectos-de-ley
dos https://www.senadord.gob.do/?s=inteligencia+artificial
dos https://www.senadord.gob.do/iniciativas-aprobadas/
dod https://camaradediputados.gob.do/?s=ciberseguridad
pyn https://diputados.gov.py/noticias/noticias
pyn https://diputados.gov.py/noticias/noticias/3474
pyn https://diputados.gov.py/noticias/noticias/3475
pyt https://www.senado.gov.py/noticias
crd https://delfino.cr/asamblea/proyecto/23736
mxs https://www.diputados.gob.mx/LeyesBiblio/senclave.htm
uyd https://parlamento.gub.uy/robots.txt
cub https://www.parlamentocubano.gob.cu/
nia https://www.asamblea.gob.ni/
htm https://www.haitilibre.com/rss-flash-fr.xml
bop https://www.vicepresidencia.gob.bo/
""".split("\n")
red = Red(tope=120, pausa=1.5, plazo=30)
def uno(k, u):
    try:
        b = red.pedir(u, intentos=1); t = b.decode("utf-8", "replace")
        v = " ".join(re.sub(r"(?is)<(script|style).*?</\1>|<[^>]+>", " ", t).split())
        print(f"OK {k} {u} bytes={len(b)} :: {(t if t[:1] in '{[' or '<?xml' in t[:60] else v)[:(3500 if k in('clc','ars') else 1900)]}\n", flush=True)
    except Exception as e:
        print(f"MAL {k} {u} {type(e).__name__} {str(e)[:150]}\n", flush=True)
hs = [threading.Thread(target=uno, args=l.split(" ", 1)) for l in U if l.strip()]
[h.start() for h in hs]; [h.join() for h in hs]
