"""Descargas con buenos modales: robots.txt, pausas por sitio y tope de páginas.

Reglas fijas, para que nadie tenga que recordarlas al agregar una fuente:
- Se consulta robots.txt una vez por sitio y se obedece (RFC 9309, gana la
  regla más larga). Si el sitio responde 401/403 u otro error al pedirlo, se
  entiende que no quiere lectores automáticos y no se lee nada de ahí.
- Entre dos páginas del mismo sitio hay al menos PAUSA segundos, o el
  Crawl-delay que pida el sitio si es mayor.
- Hay un tope de páginas por corrida. Al llegar al tope se corta y se informa.
- Nunca se cambia de identidad ni se usan copias para saltar un bloqueo.
"""
from __future__ import annotations

import http.client
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "vigilancia-normativa/1.0"
PAUSA = 1.5
# Sitios que cortan la conexión tras muchas páginas seguidas: se les pide menos.
PAUSA_SITIO = {"https://www.boletinoficial.gob.ar": 6}
MAX_BYTES = 8_000_000


class NoPermitido(Exception):
    """El sitio no permite lectores automáticos en esa dirección."""


class TopeAlcanzado(Exception):
    """Se llegó al máximo de páginas de la corrida."""


def leer_reglas(txt: str) -> tuple[list[tuple[bool, str]], float]:
    """Reglas (permitir, ruta) y Crawl-delay que aplican a cualquier robot."""
    reglas: list[tuple[bool, str]] = []
    demora = 0.0
    aplica, leyendo_agentes = False, False
    for linea in txt.splitlines():
        linea = linea.split("#")[0].strip()
        if ":" not in linea:
            continue
        clave, valor = (x.strip() for x in linea.split(":", 1))
        clave = clave.lower()
        if clave == "user-agent":
            if not leyendo_agentes:
                aplica, leyendo_agentes = False, True
            aplica = aplica or valor == "*"
            continue
        leyendo_agentes = False
        if not aplica:
            continue
        if clave in ("allow", "disallow") and valor:
            reglas.append((clave == "allow", valor))
        elif clave == "crawl-delay":
            try:
                demora = float(valor)
            except ValueError:
                pass
    return reglas, demora


def coincide(patron: str, ruta: str) -> bool:
    """Comodines de robots.txt sin expresiones regulares: hay sitios cuyos
    patrones con muchos asteriscos dejan a `re` probando para siempre."""
    final = patron.endswith("$")
    trozos = (patron[:-1] if final else patron).split("*")
    if not ruta.startswith(trozos[0]):
        return False
    pos = len(trozos[0])
    for i, trozo in enumerate(trozos[1:], 1):
        if final and i == len(trozos) - 1:
            return len(ruta) - len(trozo) >= pos and ruta.endswith(trozo)
        pos = ruta.find(trozo, pos)
        if pos < 0:
            return False
        pos += len(trozo)
    return not final or pos == len(ruta)


def permitido(reglas: list[tuple[bool, str]], ruta: str) -> bool:
    aciertos = [(len(p), permite) for permite, p in reglas if coincide(p, ruta)]
    return max(aciertos)[1] if aciertos else True


class Red:
    def __init__(self, tope: int = 400, pausa: float = PAUSA, plazo: float = 60):
        self.tope, self.pausa, self.plazo = tope, pausa, plazo
        self.paginas = 0
        self._robots: dict[str, tuple[list | None, float]] = {}
        self._ultima: dict[str, float] = {}
        self._fallas: dict[str, int] = {}
        self._candado = threading.Lock()

    def _bajar(self, url: str, datos: bytes | None = None, tipo: str | None = None) -> bytes:
        cabeceras = {"User-Agent": UA, "Accept": "*/*"} | ({"Content-Type": tipo} if tipo else {})
        req = urllib.request.Request(url, data=datos, headers=cabeceras)
        fin = time.monotonic() + self.plazo
        partes, total = [], 0
        with urllib.request.urlopen(req, timeout=15) as res:
            # Plazo total además del plazo por lectura: hay sitios que envían
            # un goteo de bytes y dejarían la corrida colgada.
            while bloque := res.read1(65536):
                partes.append(bloque)
                total += len(bloque)
                if total > MAX_BYTES:
                    raise OSError(f"respuesta de más de {MAX_BYTES} bytes")
                if time.monotonic() > fin:
                    raise TimeoutError("se agotó el plazo total")
        return b"".join(partes)

    def _reglas(self, sitio: str) -> tuple[list | None, float]:
        if sitio not in self._robots:
            for intento in range(3):
                try:
                    txt = self._bajar(sitio + "/robots.txt").decode("utf-8", "replace")
                    es_html = "<html" in txt[:3000].lower() or "<!doctype" in txt[:300].lower()
                    self._robots[sitio] = ([], 0.0) if es_html else leer_reglas(txt)
                    break
                except urllib.error.HTTPError as err:
                    self._robots[sitio] = ([], 0.0) if err.code in (404, 410) else (None, 0.0)
                    break
                except (OSError, http.client.HTTPException):
                    if intento == 2:
                        raise
                    time.sleep(8)
        return self._robots[sitio]

    def pedir(self, url: str, datos: bytes | None = None, intentos: int = 2,
              tipo: str | None = None) -> bytes:
        p = urllib.parse.urlsplit(url)
        sitio = f"{p.scheme}://{p.netloc}"
        reglas, demora = self._reglas(sitio)
        if reglas is None or not permitido(reglas, p.path + (f"?{p.query}" if p.query else "")):
            raise NoPermitido(url)
        for intento in range(intentos):
            if self._fallas.get(sitio, 0) >= 4:
                raise OSError(f"{sitio} no responde: cuatro fallas de conexión seguidas")
            with self._candado:
                if self.paginas >= self.tope:
                    raise TopeAlcanzado(f"tope de {self.tope} páginas")
                self.paginas += 1
            falta = self._ultima.get(sitio, -1e9) + max(self.pausa, demora, PAUSA_SITIO.get(sitio, 0)) - time.monotonic()
            if falta > 0:
                time.sleep(falta)
            try:
                cuerpo = self._bajar(url, datos, tipo)
                self._fallas[sitio] = 0
                return cuerpo
            except urllib.error.HTTPError as err:
                if err.code < 500 or intento + 1 == intentos:
                    raise
            except (OSError, http.client.HTTPException):
                self._fallas[sitio] = self._fallas.get(sitio, 0) + 1
                if intento + 1 == intentos:
                    raise
            finally:
                self._ultima[sitio] = time.monotonic()
            time.sleep(4)
        raise AssertionError("inalcanzable")

    def texto(self, url: str, datos: bytes | None = None, codificacion: str = "utf-8") -> str:
        return self.pedir(url, datos).decode(codificacion, "replace")
