"""Lectura única de textos oficiales: una petición por URL, respeta robots.txt,
pausa entre peticiones al mismo sitio y guarda la respuesta tal como llega."""
import concurrent.futures as cf, gzip, json, pathlib, re, time
import urllib.error, urllib.parse, urllib.request

UA = "policytracker-textos/1.0 (+https://policytracker.lat)"
OUT = pathlib.Path("salida"); OUT.mkdir(exist_ok=True)

def pedir(u, t=60):
    r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept": "*/*", "Accept-Language": "es,pt;q=0.8"})
    with urllib.request.urlopen(r, timeout=t) as x:
        return x.status, dict(x.headers), x.read(30_000_000), x.url

def reglas(txt):
    g, act, nuevo = [], False, True
    for l in txt.splitlines():
        l = l.split("#")[0].strip()
        if ":" not in l: continue
        k, v = [z.strip() for z in l.split(":", 1)]; k = k.lower()
        if k == "user-agent":
            if not nuevo: act, nuevo = False, True
            act = act or v == "*"
        elif k in ("allow", "disallow"):
            nuevo = False
            if act and v: g.append((k == "allow", v))
        else: nuevo = False
    return g

def leer_robots(h):
    try: txt = pedir(h + "/robots.txt", 20)[2].decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return ([], "") if e.code in (404, 410) else (None, f"HTTP {e.code}")
    except Exception as e: return None, repr(e)[:150]
    return ([] if "<html" in txt.lower() else reglas(txt)), txt[:1200]

def permitido(g, u):
    p = urllib.parse.urlsplit(u); ruta = p.path + ("?" + p.query if p.query else "")
    m = [(len(v), a) for a, v in g if re.match(re.escape(v).replace(r"\*", ".*").replace(r"\$", "$"), ruta)]
    return max(m)[1] if m else True

def sitio(h, filas):
    g, txt = leer_robots(h); res = []
    for n, u in filas:
        r = {"n": n, "url": u}
        if g is None: r["error"] = "robots.txt ilegible: " + txt
        elif not permitido(g, u): r["error"] = "robots.txt no lo permite"
        else:
            time.sleep(10)
            try:
                s, hd, b, final = pedir(u)
                r |= {"status": s, "tipo": hd.get("Content-Type"), "bytes": len(b), "final": final}
                (OUT / (n.replace("/", "__") + ".gz")).write_bytes(gzip.compress(b))
            except Exception as e: r["error"] = repr(e)[:200]
        print(r, flush=True); res.append(r)
    return h, txt, res

por = {}
for l in open("urls.txt"):
    if l.strip():
        n, u = l.strip().split(" ", 1); p = urllib.parse.urlsplit(u)
        por.setdefault(f"{p.scheme}://{p.netloc}", []).append((n, u))
out = {"res": [], "robots": {}}
with cf.ThreadPoolExecutor(12) as ex:
    for h, txt, res in ex.map(lambda kv: sitio(*kv), por.items()):
        out["robots"][h] = txt; out["res"] += res
json.dump(out, open("salida/_res.json", "w"), ensure_ascii=False, indent=1)
