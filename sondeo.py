"""Sondeo temporal: pide cada URL una vez, respeta robots.txt, guarda la respuesta."""
import gzip,time,urllib.error,urllib.parse,urllib.request,urllib.robotparser,pathlib,json
UA="vigilancia-normativa/1.0"
ruta=pathlib.Path("salida"); ruta.mkdir(exist_ok=True)
for f in ruta.iterdir(): f.unlink()
robots={}
def pedir(u,t=40):
    r=urllib.request.Request(u,headers={"User-Agent":UA,"Accept":"*/*"})
    with urllib.request.urlopen(r,timeout=t) as x: return x.status,dict(x.headers),x.read(3_000_000)
def permitido(u):
    p=urllib.parse.urlsplit(u); h=f"{p.scheme}://{p.netloc}"
    if h not in robots:
        rp=urllib.robotparser.RobotFileParser(); txt=""
        try:
            txt=pedir(h+"/robots.txt",20)[2].decode("utf-8","replace")
            rp.parse(txt.splitlines() if "<html" not in txt.lower() else [])
        except urllib.error.HTTPError as e:
            txt=f"ERR {e.code}"
            rp.parse([] if e.code in (404,410) else ["User-agent: *","Disallow: /"])
        except Exception as e:
            txt=f"ERR {e}"; rp.parse(["User-agent: *","Disallow: /"])
        robots[h]=(rp,txt[:1500])
    return robots[h][0].can_fetch(UA,u)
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
