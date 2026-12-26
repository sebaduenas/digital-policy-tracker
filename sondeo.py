"""Sondeo temporal: pide cada URL una vez, respeta robots.txt, guarda la respuesta."""
import gzip,time,urllib.error,urllib.parse,urllib.request,urllib.robotparser,pathlib,json
UA="vigilancia-normativa/1.0"
ruta=pathlib.Path("salida"); ruta.mkdir(exist_ok=True)
for f in ruta.iterdir(): f.unlink()
robots={}
import re
def pedir(u,t=40):
    r=urllib.request.Request(u,headers={"User-Agent":UA,"Accept":"*/*"})
    with urllib.request.urlopen(r,timeout=t) as x: return x.status,dict(x.headers),x.read(6_000_000)
def reglas(txt):
    g=[];act=False;nuevo=True
    for l in txt.splitlines():
        l=l.split("#")[0].strip()
        if ":" not in l: continue
        k,v=[z.strip() for z in l.split(":",1)]; k=k.lower()
        if k=="user-agent":
            if nuevo is False: act=False; nuevo=True
            act=act or v=="*"
        elif k in("allow","disallow"):
            nuevo=False
            if act and v: g.append((k=="allow",v))
        else: nuevo=False
    return g
def permitido(u):
    p=urllib.parse.urlsplit(u); h=f"{p.scheme}://{p.netloc}"
    if h not in robots:
        try: txt=pedir(h+"/robots.txt",20)[2].decode("utf-8","replace")
        except urllib.error.HTTPError as e: txt="" if e.code in(404,410) else f"ERR {e.code}"
        except Exception as e: txt=f"ERR {e}"
        robots[h]=(None if txt.startswith("ERR") else reglas(txt) if "<html" not in txt.lower() else [],txt[:1500])
    g=robots[h][0]
    if g is None: return False
    ruta=p.path+("?"+p.query if p.query else "")
    m=[(len(v),a) for a,v in g if re.match(re.escape(v).replace(r"\*",".*").replace(r"\$","$"),ruta)]
    return max(m)[1] if m else True
res=[]
for l in open("urls.txt"):
    l=l.strip()
    if not l or l[0]=="#": continue
    n,u=l.split(" ",1); r={"n":n,"url":u}
    try:
        r["robots"]=permitido(u)
        if r["robots"]:
            s,h,b=pedir(u); r|={"status":s,"tipo":h.get("Content-Type"),"bytes":len(b)}
            (ruta/f"{n}.gz").write_bytes(gzip.compress(b))
    except Exception as e: r["error"]=repr(e)[:200]
    print(r); res.append(r); time.sleep(1)
json.dump({"res":res,"robots":{k:v[1] for k,v in robots.items()}},open("salida/_res.json","w"),ensure_ascii=False,indent=1)
