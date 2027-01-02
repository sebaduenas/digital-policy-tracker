#!/usr/bin/env python3
"""Comprobaciones sin red: python3 scripts/vistas/prueba.py"""
import json
import re
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lectores_proyectos as lp  # noqa: E402
import revisar as rv  # noqa: E402

# lectores
x = lp.leer_br_camara(json.dumps({"dados": {"statusProposicao": {"dataHora": "2026-12-21T19:00", "descricaoTramitacao": "Adiado", "descricaoSituacao": "Aguardando Deliberação", "despacho": None}}}))
assert x == {"fecha": "2026-12-21", "estado": "Adiado. Aguardando Deliberação"}
x = lp.leer_ar_senado("<p>Trámite Legislativo 25-11-2026 Giros del Expediente a Comisiones DE SALUD 29-12-2026</p>En proceso de carga 31-12-2099")
assert x["fecha"] == "2026-12-29" and x["estado"].startswith("Giros")
T = "<p>CD-LXVI-III-1P-161 PROYECTO uno. 09-Dic-2026 Aprobado. CD-LXVI-III-1P-160 PROYECTO dos. 08-Dic-2026 --- Votación Pendiente Senado. CD-LXVI-III-1P-159 otro"
assert lp.leer_mx_minutas(T, "CD-LXVI-III-1P-160") == {"fecha": "2026-12-08", "estado": "08-Dic-2026 --- Votación Pendiente Senado"}
T = "20 PROYECTO de Decreto A. CS-LXVI-III-1P-20 Pendiente 19 PROYECTO de Decreto B. CS-LXVI-III-1P-19 Pendiente 18 PROYECTO de Decreto C. CS-LXVI-III-1P-18 Pendiente"
assert lp.leer_mx_minutas(T, "CS-LXVI-III-1P-19")["estado"] == "Pendiente"
assert lp.leer_co_camara("<b>Estado</b> Trámite en Comisión <b>Estado</b> Trámite en Comisión Título Por la cual. Gaceta 1217/2026")["estado"] == "Trámite en Comisión. Gacetas: 1217/2026"
x = lp.leer_cr_delfino("Tipo Proyecto de Ley Estado Dictaminado Comisión De Gobierno Presentado 3 de mayo de 2023 Textos 3 de mayo de 2023 Texto base 3 de agosto de 2026 Texto actualizado Propósito del Proyecto Ayuda Términos")
assert x == {"fecha": "2026-08-03", "estado": "Dictaminado. Último registro: Texto actualizado"}, x
x = lp.leer_rss("<item><title>Code pénal</title><link>https://a.b/c</link><pubDate>Fri, 01 Jan 2027 09:55:02 -0500</pubDate></item>")
assert x[0]["fecha"] == "2027-01-01" and x[0]["url"] == "https://a.b/c"

# comparación: solo avisa de lo que la página no tiene
pub = {"verificado": "2026-12-26", "etapaLocal": "En comisión", "movimiento": {"fecha": "2026-12-21"}}
o = lambda f, e: {"fecha": f, "estado": e, "url": "https://x"}  # noqa: E731
assert rv.comparar("a", pub, None, o("2026-12-21", "A")) is None
assert rv.comparar("a", pub, None, o("2026-12-29", "B"))["tipo"] == "movimiento-nuevo"
assert rv.comparar("a", pub, o("", "A"), o("", "a.")) is None and rv.comparar("a", pub, o("", "A"), o("", "B"))["tipo"] == "estado-distinto"

# fechas: cumplidas, próximas y débiles
base = {"que": "x", "fuente": "https://x", "verificado": "2026-12-20"}
v = [{"slug": "s", "hitos": [base | {"id": "h1", "fecha": "2027-01-01", "fuenteTipo": "oficial"}, base | {"id": "h2", "fecha": "2027-02-10", "fuenteTipo": "oficial"},
                            base | {"id": "h3", "fecha": "2027-02-10", "fuenteTipo": "secundaria"}, base | {"id": "h4", "condicion": "algo", "fuenteTipo": "oficial"}]}]
r = rv.revisar_fechas(v, date(2027, 1, 3))
assert [h["id"] for h in r["cumplidas"]] == ["h1"] and [h["id"] for h in r["proximas"]] == ["h3"]
# cada fecha cumplida sale en una revisión y solo en una
assert sum(len(rv.revisar_fechas(v, date(2027, 1, 3) + timedelta(7 * k))["cumplidas"]) for k in range(-4, 10)) == 3
assert sum(len(rv.revisar_fechas(v, date(2027, 1, 3) + timedelta(7 * k))["condiciones"]) for k in range(4)) == 1

# todo lo que se mira a mano toca dentro de su ciclo
F = rv.leer(rv.AQUI / "fuentes.json", {})
vistos = {s for k in range(13) for s, _ in rv.a_mano(F, {}, date(2027, 1, 3) + timedelta(7 * k))}
assert vistos == {s for s, f in F.items() if f.get("mano")}
assert max(len(rv.a_mano(F, {}, date(2027, 1, 3) + timedelta(7 * k))) for k in range(13)) <= 25

# ningún proyecto publicado queda sin forma de revisarse
P = {p["slug"] for p in rv.leer(rv.RAIZ / "content" / "tramitacion.json", [])}
assert P <= set(F), f"faltan en fuentes.json: {sorted(P - set(F))}"
for s, f in F.items():
    assert f.get("lector") or f.get("mano") or f.get("avisos"), s
    assert f.get("lector", "br_camara") in lp.PROYECTOS and f.get("avisos", "ec") in lp.AVISOS and re.compile(f.get("palabras", ""))

# corrida completa sin red: la historia se conserva y nada se duplica
with tempfile.TemporaryDirectory() as tmp:
    viejo = {"hallazgos": [{"id": "z", "slug": "br/pl-2338-marco-da-ia", "tipo": "movimiento-nuevo", "fecha": "2026-01-01", "publicado": "", "antes": "", "ahora": "x", "url": "u", "detectado": "2026-01-02", "estado": "abierto"}]}
    (Path(tmp) / "vistas.json").write_text(json.dumps(viejo))
    for _ in range(2):
        subprocess.run([sys.executable, str(rv.AQUI / "revisar.py"), "--datos", tmp, "--sin-red", "--hoy", "2027-01-03"], check=True, capture_output=True)
    d = json.loads((Path(tmp) / "vistas.json").read_text())
    assert len(d["hallazgos"]) == 1 and d["hallazgos"][0]["estado"] == "cerrado" and len(d["revisiones"]) == 2
    subprocess.run([sys.executable, str(rv.AQUI / "revisar.py"), "--datos", tmp, "--sin-red", "--si-falta", "--hoy", "2027-01-04"], check=True, capture_output=True)
    assert len(json.loads((Path(tmp) / "vistas.json").read_text())["revisiones"]) == 2
print("vistas: todo en orden")
