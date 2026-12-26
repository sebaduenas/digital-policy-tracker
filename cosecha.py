import gzip,json,pathlib,sys,threading,time,traceback
from datetime import date
from red import Red
import lectores
plan=json.load(open("plan.json")); ruta=pathlib.Path("cosecha"); ruta.mkdir(exist_ok=True)
red=Red(tope=plan["tope"]); fin=time.time()+plan["minutos"]*60; resumen={}
hosts={}
def crudos():
    for i,u in enumerate(plan.get("crudo",[])):
        try: b=red.pedir(u,intentos=1); (ruta/f"crudo{i}.gz").write_bytes(gzip.compress(b)); print("crudo",i,len(b),flush=True)
        except BaseException as e: print("crudo",i,repr(e)[:200],flush=True)
for f,*v in plan["fuentes"]: hosts.setdefault("gub" if f in("uy_urcdp","uy_ursec","uy_agesic") else "bo" if f[:2]=="bo" else "clc" if f in("cl_mensajes","cl_mociones") else f,[]).append((f,*v))
def correr(lista):
    for f,a,b in lista:
        items=[]; r={"desde":a,"hasta":b}; t0=time.time()
        try:
            for x in lectores.leer(f,red,date.fromisoformat(a),date.fromisoformat(b)):
                items.append(x)
                if time.time()>fin: r["cortado"]=True; break
        except BaseException as e: r["error"]=repr(e)[:300]; print(f,traceback.format_exc()[-600:],flush=True)
        r|={"items":len(items),"seg":round(time.time()-t0)}; resumen[f]=r
        with gzip.open(ruta/f"{f}.jsonl.gz","wt") as g:
            for x in items: g.write(json.dumps(x,ensure_ascii=False)+"\n")
        print(f,r,flush=True)
hs=[threading.Thread(target=crudos,daemon=True)]+[threading.Thread(target=correr,args=(l,),daemon=True) for l in hosts.values()]
[h.start() for h in hs]
for h in hs: h.join(max(1,fin+120-time.time()))
json.dump({"paginas":red.paginas,"fuentes":resumen},open(ruta/"_resumen.json","w"),ensure_ascii=False,indent=1); print("PAGINAS",red.paginas,flush=True)
