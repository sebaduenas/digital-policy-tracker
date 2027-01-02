"""Sondeo temporal de fuentes de tramitación. Respeta robots.txt con red.py."""
import re, sys, json, threading, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vigilancia"))
from red import Red
U = """
brc https://dadosabertos.camara.leg.br/api/v2/proposicoes?siglaTipo=PL&numero=2338&ano=2023
brc https://dadosabertos.camara.leg.br/api/v2/proposicoes/2256735/tramitacoes?dataInicio=2026-12-01
brs https://legis.senado.leg.br/dadosabertos/materia/situacaoatual/171663.json
brs https://legis.senado.leg.br/dadosabertos/materia/movimentacoes/170613.json
brs https://legis.senado.leg.br/dadosabertos/processo?sigla=PL&numero=4752&ano=2025&v=1
cls https://tramitacion.senado.cl/wspublico/tramitacion.php?boletin=16821
clc https://opendata.camara.cl/camaradiputados/WServices/WSLegislativo.asmx/retornarProyectoLey?prmNumeroBoletin=16821-19
clp https://www.camara.cl/legislacion/ProyectosDeLey/tramitacion.aspx?prmID=18447&prmBOLETIN=17795-19
ars https://www.senado.gob.ar/parlamentario/comisiones/verExp/2044.26/S/PL
ard https://www.hcdn.gob.ar/proyectos/proyectoTP.jsp?exp=2130-D-2025
pes https://wb2server.congreso.gob.pe/spley-portal-service/expediente/2026/447
pec https://comunicaciones.congreso.gob.pe/despacho-informa/482815/
pyd http://datos.congreso.gov.py/opendata/api/data/proyecto/expediente/S-2419900
pyn https://diputados.gov.py/noticias/noticias/3473
pys https://silpy.congreso.gov.py/web/expediente/128973
uyp https://parlamento.gub.uy/documentosyleyes/proyectos-de-ley
eca https://www.asambleanacional.gob.ec/es/noticia/121140-educacion-recoge-propuestas-para-impulsar-la
ecl https://www.asambleanacional.gob.ec/es/multimedios-legislativos
crd https://delfino.cr/asamblea/proyecto/23771
crs https://www.asamblea.go.cr/Centro_de_informacion/Consultas_SIL/SitePages/ConsultaProyectos.aspx
dos https://www.senadord.gob.do/
dod https://camaradediputados.gob.do/
pan https://www.asamblea.gob.pa/
pal https://s3-legispan.asamblea.gob.pa/legispan/ACTAS/2020/2026/PLENO/2026_8_13_A_PLENO.pdf
gtc https://www.congreso.gob.gt/detalle_pdf/iniciativas/6572
mxd https://www.diputados.gob.mx/LeyesBiblio/minutas.htm
mxi https://www.diputados.gob.mx/LeyesBiblio/iniclave.htm
mxs https://www.senado.gob.mx/66/gaceta_del_senado
bos https://web.senado.gob.bo/
bod https://diputados.gob.bo/
coc https://www.camara.gov.co/regulacion-de-redes-sociales
cop https://leyes.senado.gov.co/
vea https://www.asambleanacional.gob.ve/
hnc https://congresonacional.hn/
""".split("\n")
red = Red(tope=120, pausa=1.5, plazo=40)
def uno(k, u):
    try:
        b = red.pedir(u, intentos=1); t = b.decode("utf-8", "replace")
        v = " ".join(re.sub(r"(?is)<(script|style).*?</\1>|<[^>]+>", " ", t).split())
        print(f"OK {k} {u} bytes={len(b)} :: {(t if t[:1] in '{[' or '<?xml' in t[:60] else v)[:1500]}\n", flush=True)
    except Exception as e:
        print(f"MAL {k} {u} {type(e).__name__} {str(e)[:150]}\n", flush=True)
hs = [threading.Thread(target=uno, args=l.split(" ", 1)) for l in U if l.strip()]
[h.start() for h in hs]; [h.join() for h in hs]
