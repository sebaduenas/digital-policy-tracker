"""Prueba una lista corta de direcciones oficiales de Brasil (plan.json) y guarda lo que responde."""
import json, re, sys, threading, time, urllib.parse
from pathlib import Path
from red import Red, NoPermitido
plan = json.load(open("plan.json")); sal = Path("sondeo-br"); sal.mkdir(exist_ok=True)
red = Red(tope=len(plan) * 2, plazo=90); res = {}; grupos = {}
for k, u in plan.items(): grupos.setdefault(urllib.parse.urlsplit(u).netloc, []).append((k, u))
def correr(l):
    for k, u in l:
        t = time.time()
        try:
            c = red.pedir(u, intentos=1); (sal / k).write_bytes(c[:1_500_000]); res[k] = {"url": u, "bytes": len(c)}
        except Exception as e: res[k] = {"url": u, "error": repr(e)[:200], "code": getattr(e, "code", None)}
        res[k]["seg"] = round(time.time() - t, 1)
hs = [threading.Thread(target=correr, args=(g,)) for g in grupos.values()]
[h.start() for h in hs]; [h.join() for h in hs]
for h in ["https://informacoes.anatel.gov.br","https://www.lexml.gov.br","https://legis.senado.leg.br","https://www.camara.leg.br","https://www2.camara.leg.br","https://www.gov.br","https://www.anatel.gov.br","https://www.tse.jus.br","https://conteudo.cvm.gov.br","https://www.congressonacional.leg.br"]:
    try: res["robots "+h] = {"txt": red._bajar(h + "/robots.txt").decode("utf-8","replace")[:1500], "seg": 0}
    except Exception as e: res["robots "+h] = {"error": repr(e)[:150], "seg": 0}
json.dump(res, open(sal / "_resumen.json", "w"), indent=1); print(json.dumps(res, indent=1))
