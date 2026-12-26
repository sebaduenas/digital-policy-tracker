"""Recorre policytracker.lat: sitemap, enlaces internos y archivos; anota lo que no responde 200."""
import concurrent.futures as cf, json, re, time, urllib.parse as up, urllib.request, urllib.error, html, collections
B="https://policytracker.lat"; UA="policytracker-revision/1.0 (+https://policytracker.lat)"
class NoRedir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a): return None
op=urllib.request.build_opener(NoRedir)
def get(u):
    t=time.time()
    for i in range(2):
        try:
            r=op.open(urllib.request.Request(u,headers={"User-Agent":UA}),timeout=40); b=r.read(); return r.status,r.headers.get("content-type",""),b,time.time()-t,""
        except urllib.error.HTTPError as e: return e.code,"",e.read()[:0],time.time()-t,e.headers.get("location","")
        except Exception as e: err=repr(e)
    return 0,"",b"",time.time()-t,err
s=get(B+"/sitemap.xml"); locs=[html.unescape(x) for x in re.findall(r"<loc>(.*?)</loc>",s[2].decode())]
cola=set(locs)|{B+p for p in ["/","/robots.txt","/sitemap.xml","/api/indice","/api/comparador","/opengraph-image","/icon.png","/apple-icon.png","/texts/_manifest.json","/novedades","/novedades/rss.xml","/no-existe-xyz"]}
vistos={}; origen=collections.defaultdict(set); info={}
def norm(h,base):
    u=up.urljoin(base,html.unescape(h)).split("#")[0]; p=up.urlsplit(u)
    return u if p.netloc in("policytracker.lat","www.policytracker.lat") and p.scheme.startswith("http") else None
def una(u):
    st,ct,b,dt,loc=get(u); L=set(); d={"st":st,"kb":round(len(b)/1024),"s":round(dt,2)}
    if loc: d["loc"]=loc
    if "html" in ct:
        t=b.decode("utf8","replace"); vis=re.sub(r"<script.*?</script>|<style.*?</style>","",t,flags=re.S)
        for h in re.findall(r'<a[^>]+href="([^"]+)"',vis)+re.findall(r'<img[^>]+src="([^"]+)"',vis):
            n=norm(h,u); 
            if n: L.add(n)
        m=re.search(r"<title>(.*?)</title>",t,re.S); d["t"]=html.unescape(m.group(1)) if m else None
        d["h1"]=len(re.findall(r"<h1[ >]",vis)); txt=re.sub(r"<[^>]+>"," ",vis)
        d["raro"]=[w for w in ["undefined","NaN","[object Object]","Invalid Date","\ufffd","Lorem"] if re.search(r"(?<![\w-])"+re.escape(w),txt)]
    return u,d,L
while cola:
    lote=[u for u in cola if u not in vistos][:4000]; cola=set()
    if not lote: break
    with cf.ThreadPoolExecutor(12) as ex:
        for u,d,L in ex.map(una,lote):
            vistos[u]=d
            for n in L:
                origen[n].add(u)
                if n not in vistos: cola.add(n)
    cola={u for u in cola if u not in vistos}
malos={u:{**d,"desde":sorted(origen[u])[:4]} for u,d in vistos.items() if d["st"]!=200}
ti=collections.Counter(d.get("t") for d in vistos.values() if d.get("t"))
r={"sitemap":len(locs),"vistas":len(vistos),"malos":malos,"raros":{u:d["raro"] for u,d in vistos.items() if d.get("raro")},
"h1":{u:d["h1"] for u,d in vistos.items() if "h1" in d and d["h1"]!=1},"titulos_repetidos":{k:v for k,v in ti.items() if v>1},
"lentas":sorted(((d["s"],u) for u,d in vistos.items()),reverse=True)[:8],"pesadas":sorted(((d["kb"],u) for u,d in vistos.items()),reverse=True)[:8],
"fuera_sitemap":sorted(u for u in vistos if u not in locs and vistos[u]["st"]==200 and "?" not in u)[:60]}
json.dump(r,open("resultado.json","w"),ensure_ascii=False,indent=1); print(json.dumps(r,ensure_ascii=False)[:3000])
