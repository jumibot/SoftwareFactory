"""Reenviar a una aplicación en marcha de esta máquina (tareas 557 y 578): lo común a las dos entradas, la de siempre
(sf_proxy.py, en 127.0.0.1 y con el kit) y la del móvil (entrada_movil.py, en la red local y sin él).

Aquí no hay nada propio de la SF, ni rutas ni tokens: solo pasar la petición, con el Host de la aplicación, y devolver su
respuesta entera, o unir los dos extremos de un websocket. Lo que cambia entre las entradas son sus ganchos: `origen` (a
dónde vuelven las redirecciones), `cabecera` (qué cabeceras pasan) y `html` (qué se le hace al HTML).
"""
from __future__ import annotations

import http.client
import http.server
import select
import socket
import ssl
import time
import urllib.parse
from typing import Callable

from procedencia import LOCALES

MAX_CUERPO = 64 * 1024
ESPERA_APLICACION = 60.0  # segundos que se espera a la aplicación en cada petición (Vite tarda en el primer módulo)
ESPERA_CONEXION = 5.0
TROZO = 65536
TOPE_VACIAR = 8 * 1024 * 1024  # bytes que se leen y tiran de un cuerpo rechazado, para que el cliente llegue a leer su error
ESPERA_VACIAR = 3.0  # segundos, en total, para vaciarlo: quien lo escribe despacio no tiene un hilo ocupado
CADA_PUENTE = 1.0  # segundos entre dos miradas a si un túnel debe seguir
# Cabeceras de un solo salto: no pasan de un lado al otro. Host, Content-Length y Accept-Encoding se ponen aparte.
SALTO = {'connection', 'keep-alive', 'proxy-connection', 'te', 'trailer', 'transfer-encoding', 'upgrade'}


def extremo_de(url: str) -> tuple[str, str, int] | None:
    try:
        p = urllib.parse.urlsplit(url)
        return p.scheme, (p.hostname or '').lower(), p.port or (443 if p.scheme == 'https' else 80)
    except ValueError:
        return None


def location_propia(valor: str, destino: str, origen: str) -> str:
    """Una redirección de la aplicación a su propia dirección (con cualquiera de sus nombres locales) vuelve a esta entrada;
    las relativas y las que van a otro sitio, tal cual."""
    lugar, suyo = extremo_de(valor), extremo_de(destino)
    if not lugar or not suyo or not urllib.parse.urlsplit(valor).netloc:
        return valor
    if lugar[0] != suyo[0] or lugar[2] != suyo[2] or lugar[1] not in LOCALES:
        return valor
    p = urllib.parse.urlsplit(valor)
    return origen + (p.path or '/') + (f'?{p.query}' if p.query else '') + (f'#{p.fragment}' if p.fragment else '')


def vary_propio(valor: str) -> str:
    """El Vary de la aplicación sin Origin: aquí todo va a un solo origen, el de sf_proxy. Con él, el navegador no le daría al
    kit, de su caché, el módulo que ejecutó (Vite lo pone), y sin ese módulo no se sabe la línea de una pista (tarea 566)."""
    return ', '.join(x.strip() for x in valor.split(',') if x.strip() and x.strip().lower() != 'origin')


def es_websocket(cabeceras) -> bool:
    return ('upgrade' in (cabeceras.get('Connection') or '').lower()
            and (cabeceras.get('Upgrade') or '').lower() == 'websocket')


def puente(uno, otro, sigue: Callable[[], bool] = lambda: True, al_pasar: Callable[[], None] = lambda: None,
           antes: bytes = b'') -> None:
    """Copia los bytes entre dos conexiones, sin leerlos, hasta que una cierra o `sigue` dice que no. Un solo hilo para los
    dos sentidos: una conexión con TLS no admite leer y escribir a la vez desde dos. `antes`, lo ya leído de `uno`."""
    otro_de = {uno: otro, otro: uno}
    pendiente = {uno: b'', otro: antes}  # lo que falta por escribir en cada una
    for x in otro_de:
        x.setblocking(False)
    while sigue():
        leer = [x for x in otro_de if len(pendiente[otro_de[x]]) < TROZO]
        escribir = [x for x in otro_de if pendiente[x]]
        guardado = [x for x in leer if isinstance(x, ssl.SSLSocket) and x.pending()]  # ya descifrado: select no lo ve
        listos, libres, _ = select.select(leer, escribir, [], 0 if guardado else CADA_PUENTE)
        for x in libres:
            try:
                pendiente[x] = pendiente[x][x.send(pendiente[x]):]
            except (ssl.SSLWantReadError, ssl.SSLWantWriteError, BlockingIOError):
                pass
        for x in {*listos, *guardado}:
            try:
                trozo = x.recv(TROZO)
            except (ssl.SSLWantReadError, ssl.SSLWantWriteError, BlockingIOError):
                continue
            if not trozo:
                # Lo último que dijo, al otro lado antes de cortar.
                if pendiente[otro_de[x]]:
                    otro_de[x].settimeout(ESPERA_CONEXION)
                    otro_de[x].sendall(pendiente[otro_de[x]])
                return
            pendiente[otro_de[x]] += trozo
            al_pasar()


class Reenvio(http.server.BaseHTTPRequestHandler):
    """Lo que sabe reenviar. Quien la hereda pone `error`, `responder` y las rutas."""
    protocol_version = 'HTTP/1.1'
    leido = False
    reenviando = False

    def log_message(self, *_):
        pass

    @property
    def origen(self) -> str:
        """El origen de esta entrada, al que vuelven las redirecciones de la aplicación."""
        raise NotImplementedError

    def cabecera(self, destino: str, nombre: str, valor: str) -> str | None:
        """El valor con el que una cabecera de la petición llega a la aplicación, o None si no pasa."""
        return None if nombre.lower().startswith('x-sf-') else valor

    def html(self, datos: bytes, tipo: str) -> bytes:
        """El HTML de la aplicación, tal como sale por esta entrada."""
        return datos

    def sigue(self) -> bool:
        """Si el túnel de un websocket debe seguir abierto."""
        return True

    def al_pasar(self) -> None:
        """Ha pasado algo por el túnel."""

    def vaciar_cuerpo(self) -> None:
        """Antes de contestar con un error sin haber leído el cuerpo: se lee y se tira, con un tope de bytes y de tiempo. Si se
        cierra con datos sin leer, Windows corta la conexión (WinError 10053) y el cliente no llega a ver la respuesta."""
        if self.leido:
            return
        self.leido = True
        if self.headers.get('Transfer-Encoding'):
            return  # sin Content-Length no se sabe cuánto hay
        try:
            falta = min(int(self.headers.get('Content-Length') or 0), TOPE_VACIAR)
        except ValueError:
            return
        limite = time.monotonic() + ESPERA_VACIAR
        try:
            while falta > 0 and (resto := limite - time.monotonic()) > 0:
                self.connection.settimeout(resto)
                dato = self.rfile.read1(min(TROZO, falta))
                if not dato:
                    break
                falta -= len(dato)
        except OSError:
            pass

    def leer_cuerpo(self) -> bytes | None:
        """El cuerpo, o None si ya se ha contestado con un error (troceado o mayor que MAX_CUERPO)."""
        if self.headers.get('Transfer-Encoding'):
            self.error(411, 'Hace falta Content-Length.')
            return None
        try:
            largo = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            largo = -1
        if largo < 0 or largo > MAX_CUERPO:
            self.error(413, f'La petición pasa de {MAX_CUERPO // 1024} KB.')
            return None
        self.leido = True
        return self.rfile.read(largo) if largo else b''

    def camino_entero(self) -> str:
        partes = urllib.parse.urlsplit(self.path)
        return (partes.path or '/') + (f'?{partes.query}' if partes.query else '')

    def cabeceras_para(self, destino: str, fuera: set[str]) -> list[tuple[str, str]]:
        """Las cabeceras de la petición para la aplicación: su Host y las que deja pasar `cabecera`, sin las de `fuera`."""
        suyas = [(k, self.cabecera(destino, k, v)) for k, v in self.headers.items() if k.lower() not in fuera | {'host'}]
        return [('Host', urllib.parse.urlsplit(destino).netloc)] + [(k, v) for k, v in suyas if v is not None]

    def no_responde(self, destino: str, err: Exception) -> None:
        self.close_connection = True
        texto = (f'La aplicación no responde en {destino} ({err}). '
                 '¿Está en marcha su servidor de desarrollo?')
        self.responder(502, texto.encode('utf-8'), 'text/plain; charset=utf-8')

    def reenviar(self, destino: str) -> None:
        """Reenvía la petición a la aplicación y devuelve su respuesta entera, con Location hacia esta entrada. El
        websocket de la recarga en caliente va por su túnel."""
        if es_websocket(self.headers):
            return self.tunel(destino)
        cuerpo = self.leer_cuerpo()
        if cuerpo is None:
            return
        d = urllib.parse.urlsplit(destino)
        if d.scheme == 'https':
            c = http.client.HTTPSConnection(d.hostname, d.port or 443, timeout=ESPERA_APLICACION,
                                            context=ssl._create_unverified_context())  # local, con certificado propio
        else:
            c = http.client.HTTPConnection(d.hostname, d.port or 80, timeout=ESPERA_APLICACION)
        try:
            c.putrequest(self.command, self.camino_entero(), skip_host=True, skip_accept_encoding=True)
            conexion = {x.strip().lower() for x in (self.headers.get('Connection') or '').split(',')}
            for k, v in self.cabeceras_para(destino, SALTO | conexion | {'content-length', 'accept-encoding'}):
                c.putheader(k, v)
            c.putheader('Accept-Encoding', 'identity')  # sin comprimir: la entrada de siempre mete el kit en el HTML
            if cuerpo or self.command in ('POST', 'PUT', 'PATCH'):
                c.putheader('Content-Length', str(len(cuerpo)))
            c.endheaders(cuerpo or None)
            r = c.getresponse()
            datos = r.read()
            cabeceras = r.getheaders()
        except (OSError, http.client.HTTPException) as err:
            return self.no_responde(destino, err)
        finally:
            c.close()
        sin_cuerpo = self.command == 'HEAD' or r.status in (204, 304) or 100 <= r.status < 200
        tipo = next((v for k, v in cabeceras if k.lower() == 'content-type'), '')
        codificado = next((v for k, v in cabeceras if k.lower() == 'content-encoding'), 'identity').lower() != 'identity'
        if not sin_cuerpo and not codificado and tipo.lower().startswith('text/html'):
            datos = self.html(datos, tipo)
        self.reenviando = True
        self.send_response_only(r.status, r.reason)
        for k, v in cabeceras:
            if k.lower() in SALTO or (k.lower() == 'content-length' and not sin_cuerpo):
                continue
            if k.lower() == 'vary':
                v = vary_propio(v)
                if not v:
                    continue
            self.send_header(k, location_propia(v, destino, self.origen) if k.lower() == 'location' else v)
        if not sin_cuerpo:
            self.send_header('Content-Length', str(len(datos)))
        self.end_headers()
        if not sin_cuerpo:
            self.wfile.write(datos)

    def tunel(self, destino: str) -> None:
        """El websocket de la recarga en caliente de Vite: abre la conexión con la aplicación, le pasa la petición con
        su Host y copia los bytes en los dos sentidos, hasta que uno de los dos cierra."""
        d = urllib.parse.urlsplit(destino)
        try:
            otro = socket.create_connection((d.hostname, d.port or (443 if d.scheme == 'https' else 80)), timeout=ESPERA_CONEXION)
            if d.scheme == 'https':
                otro = ssl._create_unverified_context().wrap_socket(otro, server_hostname=d.hostname)
            otro.settimeout(None)
        except OSError as err:
            return self.no_responde(destino, err)
        self.close_connection = True
        self.leido = True
        cabeza = (f'{self.command} {self.camino_entero()} HTTP/1.1\r\n'
                  + ''.join(f'{k}: {v}\r\n' for k, v in self.cabeceras_para(destino, set())) + '\r\n')
        try:
            otro.sendall(cabeza.encode('latin-1', 'replace'))
            self.connection.setblocking(False)
            try:  # lo que el navegador mandó pegado a la petición, ya en el búfer
                antes = self.rfile.read1(len(self.rfile.peek()))
            except OSError:
                antes = b''
            puente(self.connection, otro, self.sigue, self.al_pasar, antes or b'')
        except (OSError, ValueError):
            pass
        finally:
            for extremo in (otro, self.connection):
                try:
                    extremo.shutdown(socket.SHUT_RDWR)
                except (OSError, ValueError):
                    pass
            otro.close()
