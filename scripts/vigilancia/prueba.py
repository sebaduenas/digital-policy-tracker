#!/usr/bin/env python3
"""Comprobaciones sin red: python3 scripts/vigilancia/prueba.py"""
import json
import subprocess
import sys
import tempfile
import urllib.parse
from datetime import date
from pathlib import Path

import catalogo
import filtro
import lectores
import vigilar
from red import coincide, leer_reglas, permitido

# robots.txt: gana la regla más larga y los comodines no se cuelgan
reglas, demora = leer_reglas("User-agent: *\nDisallow: /edicionelectronica/\nAllow: /edicionelectronica/index.php\nCrawl-delay: 10\n\nUser-agent: otro\nDisallow: /")
assert demora == 10 and permitido(reglas, "/edicionelectronica/index.php?date=1") and not permitido(reglas, "/edicionelectronica/x")
assert not permitido([(False, "/")], "/algo") and permitido([], "/algo")
assert coincide("/a/*/b$", "/a/x/b") and not coincide("/a/*/b$", "/a/x/bc") and not coincide("/" + "*a" * 40 + "$", "/" + "a" * 39 + "b")

# rango
for titulo, tipo in [("Decreto que modifica la Ley 1234", "decreto"), ("Ley número 21.852.- Autoriza", "ley"), ("Resolução BCB N° 640. Altera", "resolucion"),
                     ("DECRETO LEGISLATIVO N° 1700. Decreto Legislativo que", "decreto-legislativo"), ("PL 12/2026. Dispõe", "proyecto")]:
    assert filtro.tipo_de(titulo) == tipo, (titulo, filtro.tipo_de(titulo))

# materia, ruido y alertas de cambio
cat = {"cl": [("ley", "19628", "1999", "cl-19628")], "mx": [("nombre", "ley federal del derecho de autor", "", "mx-lfda")], "br": [("decreto", "9637", "2018", "br-9637")]}
def decide(cc, titulo, organismo=""):
    return filtro.clasificar({"cc": cc, "titulo": titulo, "organismo": organismo, "numero": ""}, cat)
assert decide("cl", "Ley número 21.900.- Modifica la ley N° 19.628, sobre protección de la vida privada")["decision"] == "cambio"
assert decide("mx", "Decreto por el que se reforma la Ley Federal del Derecho de Autor")["afecta"] == ["mx-lfda"]
assert decide("br", "Decreto nº 9.637, de 2025")["decision"] != "cambio", "un decreto de otro año no es el mismo"
assert decide("cl", "Resolución exenta número 5.- Adjudica licitación pública de equipos informáticos")["decision"] == "descartado"
assert decide("cl", "Ley número 21.852.- Autoriza erigir un monumento en Lota")["decision"] == "descartado"
assert decide("cl", "Ley número 21.853.- Moderniza el régimen económico")["decision"] == "revisar"
assert decide("br", "Resolução CD/ANPD nº 37. Aprova a Agenda", "ANPD")["areas"] == ["pdp"]
assert decide("cl", "Decreto número 7.- Aprueba reglamento de caza")["decision"] == "descartado"

# Brasil: emisoras fuera, número único, medidas provisorias y ementas que no dicen la materia
cat["br"] += [("mp", "1394", "2026", "br-mp-1394"), ("decreto", "13201", "2026", "br-decreto-13201")]
def br(titulo, **mas):
    return filtro.clasificar({"cc": "br", "titulo": titulo, "organismo": "", "numero": titulo.split(",")[0] + "/2026", **mas}, cat)
assert br("Decreto nº 12.836, de 28 de Janeiro de 2026. Renova a concessão outorgada à Fundação X, para executar serviço de radiodifusão de sons e imagens", tipo="decreto")["motivo"] == "concesión de una emisora"
assert br("Decreto Legislativo nº 632, de 2026. Aprova o ato que outorga permissão à Rádio X para explorar serviço de radiodifusão", tipo="decreto-legislativo")["decision"] == "descartado"
assert br("Decreto nº 13.201, de 9 de Dezembro de 2026. Institui a Política de Governança de Dados", tipo="decreto", numero_unico=True)["motivo"] == "ya tiene ficha"
assert br("Portaria SPA/MF nº 3.005, de 2 de outubro de 2026 - Prazos da Medida Provisória nº 1.394, de 25 de setembro de 2026", tipo="resolucion")["afecta"] == ["br-mp-1394"]
assert br("Lei nº 15.402, de 8 de Maio de 2026. Altera o Decreto-Lei nº 2.848, de 7 de dezembro de 1940 (Código Penal).", tipo="ley")["decision"] == "revisar"
assert br("Lei nº 15.345, de 12 de Janeiro de 2026. Regulamenta o exercício profissional de acupuntura.", tipo="ley")["decision"] == "descartado"
assert lectores.fecha_pt("RESOLUÇÃO Nº 1, DE 1º DE MARÇO DE 2026") == "2026-03-01" and lectores.fecha_pt("(Publicada no DOU de 24.12.2026)") == "2026-12-24"

class RedFalsa:
    """Entrega 300 normas si la ventana es larga, para comprobar que se parte."""
    pedidas = 0
    def texto(self, url, datos=None):
        self.pedidas += 1
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        dia = lambda k: date(*map(int, reversed(q[k].split("/"))))
        largo = (dia("dataFim") - dia("dataInicio")).days
        li = '<li><a target="_blank" href="https://x/decretolegislativo-7-3-marco-2026-1-norma-pl.html">{}</a><p><span>Ementa:</span> Dispõe sobre dados. </p><p>Situação: vigente</p></li>'
        return li.format("Decreto Legislativo nº 7, de 2026") * (300 if largo > 20 else 1) + li.format("Ato do Presidente da Mesa nº 3, de 2026")
falsa = RedFalsa()
normas = list(lectores.br_legislacao(falsa, date(2026, 3, 1), date(2026, 3, 20)))
assert falsa.pedidas == 3 and len(normas) == 2 and normas[0]["fecha"] == "2026-03-03" and normas[0]["titulo"].endswith("Dispõe sobre dados."), normas

# una norma en dos fuentes es un solo candidato; un proyecto entra solo si avanza
base = {"cc": "co", "fecha": "2026-05-01", "url": "https://x", "organismo": "Congreso"}
pl = {**base, "titulo": "Proyecto de ley 1/26. Regula la inteligencia artificial", "numero": "PL 1/26", "tipo": "proyecto", "estado_tramite": "PENDIENTE"}
ley = {**base, "titulo": "Ley 2600 de 2026. Protección de datos personales", "numero": "Ley 2600 de 2026"}
cola, seg = {}, {}
vigilar.procesar({"co_proyectos": [pl], "co_mintic": [ley], "co_crc": [ley]}, cola, seg, {}, "2026-05-02")
assert len(cola) == 1 and len(seg) == 1 and next(iter(cola.values()))["fuentes"] == ["co_mintic", "co_crc"]
vigilar.procesar({"co_proyectos": [{**pl, "estado_tramite": "APROBADO EN PRIMER DEBATE"}]}, cola, seg, {}, "2026-05-09")
assert len(cola) == 2, "el proyecto que avanza entra a la cola"

# alertas
fichas = [{"id": "cl-1", "cc": "cl", "titulo": "Ley 1", "estado": "vigencia-diferida", "vigencia": "2026-01-01", "cambio": ""}]
# el respaldo no relee si hubo una lectura completa ese día o el anterior
total = len(lectores.FUENTES)
corridas = [{"fecha": "2026-05-31", "fuentes_ok": total - 1, "fuentes_mal": 1}, {"fecha": "2026-06-07", "fuentes_ok": 1, "fuentes_mal": 0}]
for dia, esperado in [(date(2026, 5, 31), True), (date(2026, 6, 1), True), (date(2026, 6, 2), False), (date(2026, 6, 7), False), (date(2026, 6, 8), False)]:
    assert vigilar.leida_hace_poco({"corridas": corridas}, dia) is esperado, dia
assert not vigilar.leida_hace_poco({"corridas": []}, date(2026, 6, 1))

estado = {"fuentes": {"mx_dof": {"error": "caída", "error_desde": "2026-05-01"}}, "corridas": [], "primera_corrida": "2026-01-01"}
tipos = {a["tipo"] for a in vigilar.calcular_alertas(estado, {}, fichas, date(2026, 6, 1))}
assert tipos >= {"vigencia-cumplida", "fuente-caida", "pais-sin-novedades"}, tipos

# publicar exige borrador válido y aprobación
with tempfile.TemporaryDirectory() as tmp:
    datos = Path(tmp)
    cid = next(iter(cola))
    vigilar.guardar_json(datos / "candidatos.json", {"candidatos": list(cola.values())})
    r = subprocess.run([sys.executable, str(Path(__file__).with_name("cola.py")), "--datos", tmp, "publicar", cid, "--aprobacion", "sí, publícala (prueba)"], capture_output=True, text=True)
    assert r.returncode == 1 and "no tiene borrador" in r.stderr, r
    (datos / "malo.mdx").write_text("---\nid: x\n---\nhola")
    r = subprocess.run([sys.executable, str(Path(__file__).with_name("cola.py")), "--datos", tmp, "borrador", cid, str(datos / "malo.mdx")], capture_output=True, text=True)
    assert r.returncode == 1 and "falta" in r.stderr, r

# Vocabulario que falló en la medición de 2026
caso = lambda titulo, organismo="", cc="pe": filtro.clasificar({"cc": cc, "titulo": titulo, "organismo": organismo}, {})["decision"]
assert caso("CIRCULAR N° 0017-2026-BCRP. Reglamento del Servicio de Pagos Inmediatos con Alias") == "candidato"
assert caso("Decreto 991 de 2026. Por el cual se reglamenta la afiliación, cotización y pago de aportes para los trabajadores digitales en servicios de reparto") == "candidato"
assert caso("Resolución que modifica las Disposiciones de carácter general aplicables a las instituciones de crédito.") == "revisar"
assert caso("SPDP-SPD-2026-0037-R Se reforma la Resolución No. SPDP-SPD-2026-0009-R", "DATOS PERSONALES", "ec") == "candidato"
assert caso("Resolución exenta número 26, de 2026.- Prohíbe circulación de vehículos motorizados", "MINISTERIO DE TRANSPORTES Y TELECOMUNICACIONES", "cl") == "descartado"
assert caso("Resolución CRC 8251 de 2026. Por la cual se recupera el código corto 893261", "CRC, Comisión de Regulación de Comunicaciones", "co") == "descartado"

assert filtro.clasificar({"cc": "ar", "titulo": "Ley 27834. REGULACIÓN DE APUESTAS EN LÍNEA", "organismo": "", "numero": "Ley 27834"}, {"ar": [("ley", "27834", "2026", "ar-ley-27834")]})["motivo"] == "ya tiene ficha"
assert caso("Decreto 787-26. El Gobierno aprueba el Código de Ética de la Inteligencia Artificial", cc="do") == "candidato"
assert caso("Código de Conducta de Financiera para el Bienestar.", cc="mx") == "descartado"

# El índice ecuatoriano corta los actos en varios renglones
assert lectores.unir_renglones([("P", "426 Se fusiona el Ministerio de"), ("P", "Telecomunicaciones 427 Se fusiona el Ministerio"), ("P", "de Desarrollo")]) == [
    ["P", "426 Se fusiona el Ministerio de Telecomunicaciones"], ["P", "427 Se fusiona el Ministerio de Desarrollo"]]


# Un día que falla no se pierde: queda anotado para la próxima corrida
def _leer(d):
    if d.day == 6:
        raise OSError("corte")
    yield d.day


leidos = []
try:
    for x in lectores.intentar_dias(date(2026, 1, 5), date(2026, 1, 8), _leer):
        leidos.append(x)
    raise AssertionError("debió avisar")
except lectores.LecturaParcial as err:
    assert leidos == [5, 7, 8] and err.primer_dia == date(2026, 1, 6)

assert len(catalogo.leer_fichas()) >= 300 and len({n[:2] for n in lectores.FUENTES} | set(vigilar.ASISTIDOS)) == 20
print("vigilancia: todo en orden")
