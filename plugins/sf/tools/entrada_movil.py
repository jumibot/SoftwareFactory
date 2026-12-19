"""Ver en el móvil la aplicación en marcha, con cada retoque al momento (tarea 578, decisión 599): una segunda entrada de
sf_proxy en la red local, en otro puerto y por https. La enciende y la apaga el propietario con el botón «Ver en el móvil»
del kit (POST /sf/movil, solo en 127.0.0.1 y con el token); apagada, aquí no escucha nadie.

Por esta entrada se ve y se usa la aplicación, nada más: hereda de Reenvio, que no sabe nada de la SF, así que no salen ni
el kit ni el token, y no hay forma de comentar ni de mandar avisos. Cualquiera de la red puede llamar a este puerto, por eso:
  - escucha solo en la dirección de la red local de este equipo, no en todas;
  - la dirección del QR lleva una clave de un solo encendido; al visitarla se cambia por una cookie (HttpOnly, Secure) y se
    redirige a la aplicación, para que la clave no quede en la página ni en el Referer. Sin clave ni cookie, todo contesta
    el mismo 404, sin decir qué hay;
  - Host y Origin, los suyos, también en el websocket; y ni las rutas de la SF (VETADAS) ni cabeceras X-SF-*;
  - se apaga con el botón, al acabar sf_proxy (y con él, la sesión), si se abre otra aplicación o tras SIN_USO segundos sin que
    pase nada, y corta lo que estuviera abierto.

El certificado es propio, hecho con el openssl que ya hay en el equipo (el de Git, en Windows): uno por dirección, en la
carpeta de la SF del usuario, que solo él puede leer; vale DIAS días y se rehace cuando le quedan menos de MARGEN_DIAS. Si no
se puede hacer, no se abre nada: nunca http.
"""
from __future__ import annotations

import csv
import hmac
import http.server
import ipaddress
import os
import re
import secrets
import shutil
import socket
import socketserver
import ssl
import subprocess
import sys
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Callable, Iterator

from qr import codigo
from reenvio import Reenvio, es_websocket

SIN_USO = 60 * 60.0  # segundos sin uso tras los que se apaga sola
CADA_VIGILANCIA = 5.0
ESPERA_SALUDO = 10.0  # para el saludo de TLS
MAX_CONEXIONES = 64
DIAS = 90
MARGEN_DIAS = 7
COOKIE = '__Host-sf_movil'
# Primer tramo de las rutas de sf_proxy. Aquí no existen; se cortan para que ni siquiera lleguen a la aplicación.
VETADAS = {'sf', '__sf', '_mod', 'p'}
ABRE_EDITOR = '__open-in-editor'  # ruta de Vite que abre un archivo en el editor del equipo: no es ver la aplicación
# En Windows, mkdir con 0o700 pone permisos propios (también a los administradores); ahí los pone solo_mia, y lo de dentro los hereda.
SOLO_YO = 0o777 if os.name == 'nt' else 0o700
REDES = [ipaddress.ip_network(r) for r in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')]
CONFIG_OPENSSL = '''[req]
distinguished_name = quien
prompt = no
x509_extensions = para
[quien]
CN = Software Factory en este equipo
[para]
basicConstraints = critical, CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = IP:{direccion}
'''


class NoSePuede(Exception):
    """Por qué no se puede encender, dicho para el propietario."""


# ── La dirección de este equipo en la red local ──
def direccion_de_red() -> str:
    """La dirección privada por la que este equipo sale a la red. Un UDP «conectado» no manda nada: solo elige la ruta."""
    posibles = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1', 9))
            posibles.append(s.getsockname()[0])
    except OSError:
        pass
    for buscar in (lambda: [], lambda: socket.gethostbyname_ex(socket.gethostname())[2]):
        try:
            posibles += buscar()
        except OSError:
            pass
        for d in posibles:
            if any(ipaddress.ip_address(d) in r for r in REDES):
                return d
    raise NoSePuede('Este equipo no tiene dirección en una red local: conéctalo a la misma wifi que el móvil.')


# ── El certificado ──
def _lanzar(argv: list[str], **mas) -> subprocess.CompletedProcess | None:
    entorno = {k: v for k, v in os.environ.items() if not k.upper().startswith('OPENSSL_')}
    try:
        return subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=entorno, timeout=60,
                              creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), **mas)
    except (OSError, subprocess.SubprocessError):
        return None


def openssls(proyecto: str | None = None) -> Iterator[str]:
    """Los openssl de este equipo: en Windows, primero el que trae Git. Nunca uno de la carpeta del proyecto."""
    windows = os.name == 'nt'
    nombre = 'openssl.exe' if windows else 'openssl'
    del_path = [Path(x) for x in os.environ.get('PATH', '').split(os.pathsep) if x and Path(x).is_absolute()]
    carpetas = []
    if windows:
        gits = [Path(os.environ[v]) / resto for v, resto in (('ProgramFiles', 'Git'), ('ProgramW6432', 'Git'), ('LOCALAPPDATA', 'Programs/Git'))
                if os.environ.get(v)] + [x.parent for x in del_path if (x / 'git.exe').is_file()]
        carpetas = [g / x / 'bin' for g in gits for x in ('mingw64', 'clangarm64', 'usr')]
    else:
        carpetas = [Path('/usr/bin'), Path('/opt/homebrew/bin'), Path('/usr/local/bin')]
    ajena = Path(proyecto).resolve() if proyecto else None
    vistos = set()
    for carpeta in carpetas + del_path:
        archivo = (carpeta / nombre).resolve()
        if archivo in vistos or not archivo.is_file() or (ajena and ajena in archivo.parents):
            continue
        vistos.add(archivo)
        yield str(archivo)


def solo_mia(carpeta: Path) -> None:
    """Crea la carpeta, o la deja, de modo que solo el usuario pueda leerla (y lo que se cree dentro)."""
    carpeta.mkdir(parents=True, exist_ok=True, mode=SOLO_YO)
    if os.name != 'nt':
        carpeta.chmod(0o700)
        return
    sistema = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32'
    quien = _lanzar([str(sistema / 'whoami.exe'), '/user', '/fo', 'csv', '/nh'])
    fila = next(csv.reader([quien.stdout.decode('ascii', 'replace').strip()]), []) if quien and quien.returncode == 0 else []
    if not fila or not re.fullmatch(r'S-[\d-]+', fila[-1]):
        raise OSError('no se sabe quién es el usuario')
    r = _lanzar([str(sistema / 'icacls.exe'), str(carpeta), '/inheritance:r', '/grant:r', f'*{fila[-1]}:(OI)(CI)F', '/q'])
    if r is None or r.returncode:
        raise OSError('no se puede cerrar la carpeta a los demás usuarios')


def contexto_con(archivo: Path) -> ssl.SSLContext:
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    c.minimum_version = ssl.TLSVersion.TLSv1_2
    c.set_alpn_protocols(['http/1.1'])
    c.load_cert_chain(str(archivo))
    return c


def certificado(direccion: str, carpeta: Path, proyecto: str | None = None, ahora: float | None = None) -> ssl.SSLContext:
    """El contexto TLS con el certificado de esa dirección: el guardado, si vale, o uno nuevo. El archivo (clave y
    certificado) empieza por una línea que dice cuándo caduca."""
    ahora = time.time() if ahora is None else ahora
    archivo = carpeta / f'{direccion}.pem'
    try:
        with archivo.open(encoding='ascii') as f:
            caduca = re.fullmatch(r'caduca (\d+)\s*', f.readline())
        if caduca and ahora + MARGEN_DIAS * 86400 < int(caduca.group(1)) <= ahora + (DIAS + 1) * 86400:
            return contexto_con(archivo)
    except (OSError, ValueError):  # ssl.SSLError es un OSError
        pass
    nueva = carpeta / f'nuevo-{secrets.token_hex(4)}'
    hay = False
    try:
        solo_mia(carpeta)
        nueva.mkdir(mode=SOLO_YO)
        (nueva / 'openssl.cnf').write_text(CONFIG_OPENSSL.format(direccion=direccion), encoding='ascii')
        for openssl in openssls(proyecto):
            hay = True
            r = _lanzar([openssl, 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-sha256', '-days', str(DIAS),
                         '-config', 'openssl.cnf', '-keyout', 'clave.pem', '-out', 'certificado.pem'], cwd=str(nueva))
            if r is None or r.returncode:
                continue
            junto = nueva / 'junto.pem'
            with os.fdopen(os.open(junto, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w', encoding='ascii') as f:
                f.write(f'caduca {int(ahora) + DIAS * 86400}\n' + (nueva / 'clave.pem').read_text(encoding='ascii')
                        + (nueva / 'certificado.pem').read_text(encoding='ascii'))
            contexto = contexto_con(junto)
            junto.replace(archivo)
            return contexto
    except (OSError, ValueError) as err:
        raise NoSePuede(f'No se ha podido guardar el certificado para abrir por https ({err}). No se ha abierto nada.') from err
    finally:
        shutil.rmtree(nueva, ignore_errors=True)
    raise NoSePuede('No se ha podido crear el certificado para abrir por https: ' + ('openssl ha fallado' if hay else 'en este equipo no hay openssl')
                    + (' (viene con Git para Windows)' if os.name == 'nt' else '') + '. No se ha abierto nada.')


# ── La entrada ──
class Entrada(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = False
    allow_reuse_port = False

    def __init__(self, direccion: str, puertos: list[int], contexto: ssl.SSLContext, destino: str, ruta: str, reloj: Callable[[], float]):
        self.contexto = contexto
        for puerto in puertos:
            try:
                super().__init__((direccion, puerto), AtenderMovil)
                break
            except OSError:
                if puerto == puertos[-1]:
                    raise
        self.lugar = f'{direccion}:{self.server_address[1]}'
        self.origen = f'https://{self.lugar}'
        self.destino = destino
        self.ruta = ruta
        self.clave = secrets.token_urlsafe(16)
        self.galleta = secrets.token_urlsafe(24)
        self.url = f'{self.origen}/{self.clave}'
        self.qr = codigo(self.url)
        self.reloj = reloj
        self.ultimo = reloj()
        self.abierta = True
        self.cerrojo = threading.Lock()
        self.conexiones: set = set()

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        socketserver.TCPServer.server_bind(self)  # el de HTTPServer pregunta el nombre de la dirección a la red
        self.server_name, self.server_port = self.server_address[:2]

    def get_request(self):
        s, quien = self.socket.accept()
        # El saludo, en el hilo de cada conexión (AtenderMovil.setup): uno que no contesta no para a los demás.
        return self.contexto.wrap_socket(s, server_side=True, do_handshake_on_connect=False), quien

    def verify_request(self, request, client_address):
        with self.cerrojo:
            if not self.abierta or len(self.conexiones) >= MAX_CONEXIONES:
                return False
            self.conexiones.add(request)
            return True

    def shutdown_request(self, request):
        with self.cerrojo:
            self.conexiones.discard(request)
        super().shutdown_request(request)

    def handle_error(self, request, client_address):
        pass  # un saludo a medias o una conexión cortada: nada que contar

    def tocar(self) -> None:
        self.ultimo = self.reloj()

    def cerrar(self) -> None:
        with self.cerrojo:
            self.abierta = False
            abiertas = list(self.conexiones)
        self.shutdown()
        self.server_close()
        for s in abiertas:
            try:  # sin pasar por SSLSocket.shutdown, que le quita el TLS a quien la está usando
                socket.socket.shutdown(s, socket.SHUT_RDWR)
            except OSError:
                pass


class AtenderMovil(Reenvio):
    server: Entrada
    timeout = 30.0

    def setup(self):
        self.request.settimeout(ESPERA_SALUDO)
        self.request.do_handshake()
        super().setup()

    @property
    def origen(self) -> str:
        return self.server.origen

    def sigue(self) -> bool:
        return self.server.abierta

    def al_pasar(self) -> None:
        self.server.tocar()

    def cabecera(self, destino: str, nombre: str, valor: str) -> str | None:
        """La cookie de esta entrada no llega a la aplicación; su origen, ya comprobado, pasa a ser el de ella."""
        n = nombre.lower()
        if n == 'cookie':
            return '; '.join(x.strip() for x in valor.split(';') if x.partition('=')[0].strip() != COOKIE) or None
        if n == 'origin':
            return destino
        if n == 'referer':
            return destino + valor[len(self.origen):] if valor.startswith(self.origen + '/') else None
        return super().cabecera(destino, nombre, valor)

    def responder(self, codigo: int, cuerpo: bytes, tipo: str, *mas: tuple[str, str]) -> None:
        self.send_response_only(codigo)
        for k, v in (('Content-Type', tipo), ('Content-Length', str(len(cuerpo))), ('Cache-Control', 'no-store'),
                     ('X-Content-Type-Options', 'nosniff'), ('Referrer-Policy', 'no-referrer'), *mas):
            self.send_header(k, v)
        if self.close_connection:
            self.send_header('Connection', 'close')
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(cuerpo)

    def error(self, codigo: int, mensaje: str) -> None:
        self.vaciar_cuerpo()  # con tope de bytes y de tiempo: esta entrada atiende a la red local
        self.close_connection = True
        self.responder(codigo, mensaje.encode('utf-8'), 'text/plain; charset=utf-8')

    def nada(self) -> None:
        """Lo mismo para todo lo que no se atiende, sin decir qué hay aquí."""
        self.error(404, 'No disponible.')

    def send_error(self, code, message=None, explain=None):  # lo que http.server contesta por su cuenta
        self.command = getattr(self, 'command', None)
        self.request_version = 'HTTP/1.1'
        self.nada()

    def con_cookie(self) -> bool:
        for trozo in '; '.join(self.headers.get_all('Cookie') or []).split(';'):
            nombre, _, valor = trozo.strip().partition('=')
            if nombre == COOKIE and hmac.compare_digest(valor.encode('utf-8', 'surrogateescape'), self.server.galleta.encode()):
                return True
        return False

    def atender(self) -> None:
        s, h = self.server, self.headers
        self.leido = self.reenviando = False
        if not s.abierta or h.get_all('Host') != [s.lugar]:
            return self.nada()
        camino = urllib.parse.urlsplit(self.path).path
        if self.command == 'GET' and hmac.compare_digest(camino.encode('utf-8', 'surrogateescape'), f'/{s.clave}'.encode()):
            s.tocar()
            return self.responder(303, b'', 'text/plain', ('Location', s.ruta),
                                  ('Set-Cookie', f'{COOKIE}={s.galleta}; Path=/; Secure; HttpOnly; SameSite=Lax'))
        if not self.con_cookie():
            return self.nada()
        origen = h.get('Origin')
        leer = self.command in ('GET', 'HEAD') and not es_websocket(h)
        if (origen is None and not leer) or origen not in (None, s.origen):
            return self.nada()
        navega = leer and h.get('Sec-Fetch-Mode') == 'navigate' and h.get('Sec-Fetch-Dest') == 'document'
        if h.get('Sec-Fetch-Site') in ('cross-site', 'same-site') and not navega:  # otra web, u otro puerto de este equipo
            return self.nada()
        tramos = [x.lower() for x in urllib.parse.unquote(camino).replace('\\', '/').split('/') if x not in ('', '.')]
        if (tramos and tramos[0] in VETADAS) or ABRE_EDITOR in tramos or any(k.lower().startswith('x-sf-') for k in h):
            return self.nada()
        s.tocar()
        self.reenviar(s.destino)

    do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = atender


# ── Encender y apagar ──
class Movil:
    """La entrada del móvil de un sf_proxy: apagada hasta que se pide, y una como mucho. `direccion`, solo para las pruebas:
    la de la red local, por omisión. `carpeta`, la del certificado."""

    def __init__(self, carpeta: Path | None = None, direccion: str | None = None, proyecto: str | None = None,
                 reloj: Callable[[], float] = time.monotonic, apuntar: Callable[..., None] = lambda **_: None):
        self.carpeta = carpeta or Path.home() / '.claude' / 'sf' / 'movil'
        self.direccion = direccion
        self.proyecto = proyecto
        self.reloj = reloj
        self.apuntar = apuntar
        self.cerrojo = threading.RLock()
        self.entrada: Entrada | None = None
        self.motivo = ''
        self.acabado = False

    def estado(self) -> dict:
        with self.cerrojo:
            e = self.entrada
            if e is None:
                return {'encendida': False, **({'motivo': self.motivo} if self.motivo else {})}
            return {'encendida': True, 'url': e.url, 'qr': e.qr, 'lugar': e.lugar, 'minutos': round(SIN_USO / 60),
                    'cortafuegos': sys.platform == 'win32'}

    def encender(self, destino: str, ruta: object = None, puerto: int = 0) -> dict:
        """Abre la entrada a esa aplicación, o deja la que hay. `ruta`, la pantalla que abre el móvil; `puerto`, el que se
        prefiere. Lanza NoSePuede, sin haber abierto nada."""
        with self.cerrojo:
            if self.acabado:
                raise NoSePuede('La sesión se está cerrando.')
            if self.entrada is not None and self.entrada.destino == destino:
                return self.estado()
            self.apagar()
            direccion = self.direccion or direccion_de_red()
            contexto = certificado(direccion, self.carpeta, self.proyecto)
            # Una ruta de aquí, no «//otra.web», y sin nada raro para una cabecera.
            buena = isinstance(ruta, str) and len(ruta) <= 2000 and re.fullmatch(r'/(?![/\\])[\x21-\x7e]*', ruta)
            try:
                entrada = Entrada(direccion, [puerto, 0] if 0 < puerto < 65536 else [0], contexto, destino, ruta if buena else '/', self.reloj)
            except OSError as err:
                raise NoSePuede(f'No se ha podido abrir la entrada en {direccion} ({err}).') from err
            self.entrada, self.motivo = entrada, ''
            threading.Thread(target=entrada.serve_forever, kwargs={'poll_interval': 0.2}, daemon=True).start()
            threading.Thread(target=self._vigilar, args=(entrada,), daemon=True).start()
            self.apuntar(tipo='movil', encendida=True, lugar=entrada.lugar, aplicacion=destino)
            return self.estado()

    def apagar(self, motivo: str = '', solo: Entrada | None = None) -> dict:
        """La apaga y corta lo que tenga abierto. `solo`, si sigue siendo esa."""
        with self.cerrojo:
            e = self.entrada
            if e is not None and (solo is None or solo is e):
                self.entrada, self.motivo = None, motivo
                e.cerrar()
                self.apuntar(tipo='movil', encendida=False, lugar=e.lugar, motivo=motivo)
            return self.estado()

    def acabar(self) -> None:
        """Al parar sf_proxy: la apaga y ya no se puede encender."""
        with self.cerrojo:
            self.acabado = True
            self.apagar()

    def _vigilar(self, entrada: Entrada) -> None:
        while entrada.abierta:
            if self.reloj() - entrada.ultimo >= SIN_USO:
                self.apagar(f'Se ha apagado sola: {round(SIN_USO / 60)} minutos sin uso.', solo=entrada)
                return
            time.sleep(CADA_VIGILANCIA)
