"""Sondeo temporal: pide cada URL una vez, en paralelo por sitio, y guarda la respuesta."""
import gzip,json,pathlib,urllib.parse,collections
from concurrent.futures import ThreadPoolExecutor
from red import Red,NoPermitido
ruta=pathlib.Path("salida"); ruta.mkdir(exist_ok=True)
for f in ruta.iterdir(): f.unlink()
red=Red(tope=300,plazo=45); grupos=collections.defaultdict(list); res=[]
for l in open("urls.txt"):
    l=l.strip()
    if l and l[0]!="#":
        n,u=l.split(" ",1); grupos[urllib.parse.urlsplit(u).netloc].append((n,u))
def correr(lista):
    for n,u in lista:
        r={"n":n,"url":u}
        try: b=red.pedir(u,intentos=1); r["bytes"]=len(b); (ruta/f"{n}.gz").write_bytes(gzip.compress(b))
        except NoPermitido: r["error"]="robots"
        except Exception as e: r["error"]=repr(e)[:160]
        print(r,flush=True); res.append(r)
with ThreadPoolExecutor(12) as ex: list(ex.map(correr,grupos.values()))
json.dump({"res":res,"robots":{k:str(v)[:1500] for k,v in red._robots.items()}},open("salida/_res.json","w"),ensure_ascii=False,indent=1)
