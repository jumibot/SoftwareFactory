"""sf_proxy: el servidor local de una sesión de Claude con la SF (tarea 475, decisiones 416 y 417).

Sirve las páginas interactivas que genera la SF y atiende sus peticiones, solo en 127.0.0.1. Lo lanza el mod de la
SF (hooks/proxy.ts) con $.process.spawn, como hijo de una sola sesión: muere con ella. Python estándar, 3.9 o
posterior:

  python -I -X utf8 tools/sf_proxy.py        (la configuración, en JSON, por la entrada estándar)

Entrada (JSON, al arrancar; todo opcional): {"puerto": el preferido (0, el que elija el sistema), "registro": archivo
JSONL donde apuntar lo recibido, "proyecto": la carpeta del proyecto, solo para el registro, "esperar": true para esperar al puerto preferido (y, si nadie escucha en él, tomarlo aunque algo lo retenga), "paginas": la última instantánea de otro sf_proxy de la
misma sesión, que se recupera con sus mismos tokens; con ella espera unos segundos al puerto}. Si el puerto preferido
está ocupado, toma otro.

Salida: una línea JSON por evento, en la salida estándar, que lee el mod:
  {"tipo": "listo", "puerto": N, "clave": "…"}   la primera; la clave es la del mod para las rutas /_mod/
  {"tipo": "peticion", "id": N, "pagina": "…", "ruta": "…", "metodo": "POST", "camino": "/api/…", "n": N,
   "tipoContenido": "…", "cuerpo": "…"}         una por petición aceptada de una página
  {"tipo": "paginas", "paginas": [...], "acuses": {...}, "siguiente": N, "siguiente_aviso": N}
                                                 la instantánea de las páginas registradas (tokens y últimos números),
                                                 tras cada registro, petición o acuse: el mod la guarda y, tras un
                                                 /reload-plugins, se la pasa al nuevo en «paginas» para que las
                                                 páginas abiertas sigan siendo suyas, en el mismo puerto
  {"tipo": "latido"}                             cada LATIDO segundos; si no se puede escribir, el mod ya no está
                                                 y el servidor se para
  {"tipo": "parado"}                             al pararlo el mod

Rutas:
  POST /_mod/registrar  (mod)  {"archivo": ruta absoluta del .html, "raiz": carpeta de la que puede cargar sus
                               recursos (por omisión, la del archivo), "titulo", "nombre": cómo se nombra (la ruta
                               relativa al proyecto)} → {"url", "token", "reutilizada", "kitAnadido": las piezas
                               del kit que se le añaden al servirla, si es antigua (con_kit)}. Sin título, el <title> de la página. Token nuevo en cada apertura: deja sin valor
                               el anterior de esa página. La numeración vuelve a empezar con él.
  POST /_mod/acuse      (mod)  {"id", "estado"}: en-el-chat, en-el-prompt o no-entregada.
  POST /_mod/aviso      (mod)  {"texto", "id", "archivo", "para", "ref", "estado"}: (para: comentario o respuestas, y ref, el de un comentario; estado: en-curso o resuelto) un aviso para la página de la petición «id», o para la
                               página registrada de ese archivo (sin los dos, para todas), que la página enseña al
                               consultar su estado (decisión 419). → {"paginas": cuántas lo reciben}.
  POST /_mod/parar      (mod)  para el servidor.
  GET  /p/<token>/<ruta>       la página registrada, con window.SF dentro (el archivo no cambia) y, si es un
                               documento antiguo sin comentarios, con lo que le falta del kit (con_kit), y los recursos
                               que carga de su raíz (css, js, imágenes, letras); ningún otro .html.
  *    /api/<lo que sea>       una petición de la página: cabeceras X-SF-Token y X-SF-N (número mayor que el último
                               aceptado de ese token). Método, camino y cuerpo libres (hasta MAX_CUERPO). → 202
                               {"id", "n", "estado": "enviada"}, y su línea al mod.
  GET  /sf/acuses              con X-SF-Token: {"acuses": {id: estado}} de las peticiones de esa página. Solo lee:
                               no lleva número.
  GET  /sf/estado              con X-SF-Token: {"acuses", "avisos": [{"id", "texto"}], "version"}: lo que la página
                               consulta cada pocos segundos para ponerse al día en su sitio (decisión 419). «version»
                               cambia al regenerar el archivo; la de la página servida va en window.SF.version.

Protección: escucha solo en 127.0.0.1; sin token válido no atiende; peticiones numeradas (un número repetido o
anterior se rechaza); Host y Origin del propio servidor (contra el «rebinding»); Sec-Fetch-Site de la propia página;
sin cabeceras CORS, así que ninguna web lee lo que contesta ni le manda X-SF-Token; tamaño y ritmo limitados; las
rutas /_mod/ piden la clave del mod y ningún Origin; registro de lo recibido.
"""
from __future__ import annotations

import hmac
import html
import http.server
import json
import mimetypes
import re
import secrets
import socket
import sys
import threading
import time
import urllib.parse
from collections import deque
from pathlib import Path
from typing import Callable

MAX_CUERPO = 64 * 1024
# Peticiones por página y en total, en una ventana de VENTANA segundos: una página con un fallo no llena el chat.
RITMO_PAGINA = 10
RITMO_TOTAL = 30
VENTANA = 60.0
LATIDO = 30.0
MAX_REGISTRO = 1_000_000
MAX_CUERPO_REGISTRO = 4000
ACUSES = ('enviada', 'en-el-chat', 'en-el-prompt', 'no-entregada')
MAX_AVISOS = 20  # los últimos avisos de cada página
MAX_AVISO = 500  # caracteres de un aviso
PARAS = ('comentario', 'respuestas')  # a qué herramienta de la página puede ir un aviso
ESTADOS_AVISO = ('en-curso', 'resuelto')  # el de un aviso a un comentario: en-curso, si viene un cambio (tarea 517)
MAX_REF = 40
MAX_ACUSES = 200  # los últimos acuses que viajan en la instantánea
VIVA = 10.0  # una pestaña que consultó /sf/estado hace menos de estos segundos está viva: abrir la página otra vez la recarga
MARGEN = 8 * 3600.0  # el token viejo de una pestaña pendiente de recargar vale hasta que use el nuevo, o estos segundos
ESPERA_PUERTO = 5.0  # segundos que espera al puerto de antes, si el sf_proxy anterior aún lo tiene
# Los recursos que puede cargar una página desde su raíz. Ningún .html más que el registrado.
RECURSOS = {'.css', '.js', '.mjs', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.avif', '.ico', '.woff',
            '.woff2', '.ttf', '.otf', '.json', '.txt', '.pdf'}
CABEZA = re.compile(r'<head\b[^>]*>', re.I)
TITULO = re.compile(r'<title[^>]*>(.*?)</title>', re.I | re.S)
MENSAJE_TOKEN = 'Esta página ya no está conectada: ábrela de nuevo desde la SF.'


class Pagina:
    def __init__(self, archivo: Path, raiz: Path, titulo: str, nombre: str, token: str):
        self.archivo = archivo
        self.raiz = raiz
        self.relativa = archivo.relative_to(raiz).as_posix()
        self.titulo = titulo
        self.nombre = nombre
        self.token = token
        self.ultimo = 0
        self.recientes: deque[float] = deque()
        self.avisos: deque[dict] = deque(maxlen=MAX_AVISOS)
        self.visto: float | None = None  # cuándo consultó su pestaña /sf/estado por última vez


def version_de(archivo: Path) -> str:
    """La versión del archivo tal como está en el disco: cambia al regenerarlo. Vacía si no se puede leer."""
    try:
        st = archivo.stat()
    except OSError:
        return ''
    return f'{st.st_mtime_ns}-{st.st_size}'


class Estado:
    """Las páginas registradas, sus tokens y las peticiones recibidas, con su acuse. Seguro entre hilos."""

    def __init__(self, reloj: Callable[[], float] = time.monotonic):
        self.reloj = reloj
        self.cerrojo = threading.Lock()
        self.paginas: dict[str, Pagina] = {}
        self.tokens: dict[str, str] = {}
        self.anteriores: dict[str, tuple[str, float]] = {}  # token viejo → (archivo, hasta cuándo vale), de una pestaña que se recarga
        self.acuses: dict[int, tuple[str, str]] = {}
        self.siguiente = 1
        self.siguiente_aviso = 1
        self.recientes: deque[float] = deque()

    def registrar(self, archivo: Path, raiz: Path, titulo: str, nombre: str) -> tuple[Pagina, bool]:
        """Registra la página con un token nuevo. Si ya estaba abierta y su pestaña está viva (consultó hace menos de
        VIVA segundos), no hace falta otra pestaña: la viva se recargará con el token nuevo en su próxima consulta, y el
        viejo vale hasta que la pestaña use el nuevo (o MARGEN). Devuelve (página, reutilizada)."""
        clave = str(archivo)
        token = secrets.token_urlsafe(24)
        ahora = self.reloj()
        with self.cerrojo:
            vieja = self.paginas.get(clave)
            viva = vieja is not None and vieja.visto is not None and ahora - vieja.visto < VIVA
            pagina = Pagina(archivo, raiz, titulo, nombre, token)
            if vieja:
                self.tokens.pop(vieja.token, None)
                if viva:
                    self.anteriores[vieja.token] = (clave, ahora + MARGEN)
                    pagina.visto = vieja.visto
                    pagina.avisos.extend(vieja.avisos)
            self.anteriores = {t: v for t, v in self.anteriores.items() if v[1] > ahora}
            self.paginas[clave] = pagina
            self.tokens[token] = clave
            return pagina, viva

    def anterior(self, token: str | None) -> Pagina | None:
        """La página nueva de una pestaña que se recarga, si `token` es el viejo y aún vale."""
        if not token:
            return None
        with self.cerrojo:
            dato = self.anteriores.get(token)
            if not dato or dato[1] <= self.reloj():
                self.anteriores.pop(token, None)
                return None
            return self.paginas.get(dato[0])

    def visto(self, pagina: Pagina, con_el_nuevo: bool = False) -> None:
        """Anota que su pestaña acaba de consultar. Si lo hizo con el token nuevo, ya navegó: los viejos dejan de valer."""
        with self.cerrojo:
            pagina.visto = self.reloj()
            if con_el_nuevo:
                clave = str(pagina.archivo)
                self.anteriores = {t: v for t, v in self.anteriores.items() if v[0] != clave}

    def instantanea(self) -> dict:
        """Lo que hace falta para que otro sf_proxy de esta sesión reconozca las páginas abiertas (tras un
        /reload-plugins, que mata a este): sus tokens, el último número de cada una y los acuses recientes."""
        with self.cerrojo:
            paginas = [{'archivo': str(p.archivo), 'raiz': str(p.raiz), 'titulo': p.titulo, 'nombre': p.nombre,
                        'token': p.token, 'ultimo': p.ultimo} for p in self.paginas.values()]
            acuses = {str(i): [a, e] for i, (a, e) in list(self.acuses.items())[-MAX_ACUSES:]}
            return {'paginas': paginas, 'acuses': acuses, 'siguiente': self.siguiente, 'siguiente_aviso': self.siguiente_aviso}

    def restaurar(self, datos: object) -> int:
        """Vuelve a registrar, con su mismo token, las páginas de una instantánea. Salta las que ya no existen o están
        mal formadas. Cuántas recupera."""
        if not isinstance(datos, dict):
            return 0
        recuperadas = 0
        for d in datos.get('paginas') or []:
            try:
                archivo = Path(d['archivo']).resolve(strict=True)
                raiz = Path(d['raiz']).resolve(strict=True)
                token = d['token']
                if not isinstance(token, str) or len(token) < 16 or not archivo.is_file():
                    continue
                pagina = Pagina(archivo, raiz, str(d.get('titulo') or archivo.name), str(d.get('nombre') or archivo.name), token)
                pagina.ultimo = d['ultimo'] if isinstance(d.get('ultimo'), int) else 0
            except (OSError, ValueError, KeyError, TypeError):
                continue
            with self.cerrojo:
                self.paginas[str(archivo)] = pagina
                self.tokens[token] = str(archivo)
            recuperadas += 1
        with self.cerrojo:
            for i, par in (datos.get('acuses') or {}).items():
                if str(i).isdigit() and isinstance(par, list) and len(par) == 2 and par[0] in self.paginas and par[1] in ACUSES:
                    self.acuses[int(i)] = (par[0], par[1])
            for campo, atributo in (('siguiente', 'siguiente'), ('siguiente_aviso', 'siguiente_aviso')):
                if isinstance(datos.get(campo), int) and datos[campo] > getattr(self, atributo):
                    setattr(self, atributo, datos[campo])
        return recuperadas

    def pagina(self, token: str | None) -> Pagina | None:
        if not token:
            return None
        with self.cerrojo:
            clave = self.tokens.get(token)
            return self.paginas.get(clave) if clave else None

    def aceptar(self, pagina: Pagina, n: int) -> tuple[int, str] | int:
        """El id de la petición, o (código, motivo) si se rechaza: número repetido o anterior, o ritmo."""
        ahora = self.reloj()
        with self.cerrojo:
            if n <= pagina.ultimo:
                return 409, f'Número de petición repetido o anterior (el último aceptado es {pagina.ultimo}).'
            for cola in (pagina.recientes, self.recientes):
                while cola and ahora - cola[0] >= VENTANA:
                    cola.popleft()
            if len(pagina.recientes) >= RITMO_PAGINA or len(self.recientes) >= RITMO_TOTAL:
                return 429, 'Demasiadas peticiones seguidas: espera un poco.'
            pagina.ultimo = n
            pagina.recientes.append(ahora)
            self.recientes.append(ahora)
            id_ = self.siguiente
            self.siguiente += 1
            self.acuses[id_] = (str(pagina.archivo), 'enviada')
            return id_

    def acusar(self, id_: int, estado: str) -> bool:
        with self.cerrojo:
            if id_ not in self.acuses:
                return False
            self.acuses[id_] = (self.acuses[id_][0], estado)
            return True

    def acuses_de(self, pagina: Pagina) -> dict[str, str]:
        with self.cerrojo:
            return {str(i): e for i, (p, e) in self.acuses.items() if p == str(pagina.archivo)}

    def avisar(self, texto: str, id_: int | None = None, archivo: Path | None = None, para: str | None = None,
               ref: str | None = None, estado: str | None = None) -> int:
        """Apunta un aviso para la página de la petición id_, o para la del archivo (o para todas). Cuántas páginas
        lo reciben."""
        with self.cerrojo:
            if archivo is not None:
                paginas = [self.paginas[str(archivo)]] if str(archivo) in self.paginas else []
            elif id_ is not None:
                destino = self.acuses.get(id_)
                paginas = [self.paginas[destino[0]]] if destino and destino[0] in self.paginas else []
            else:
                paginas = list(self.paginas.values())
            for pagina in paginas:
                aviso = {'id': self.siguiente_aviso, 'texto': texto}
                if para:
                    aviso['para'] = para   # a qué herramienta de la página va: comentario o respuestas
                if ref:
                    aviso['ref'] = ref     # y, para un comentario, cuál (su ref)
                if estado:
                    aviso['estado'] = estado   # en-curso: el comentario pide un cambio que viene; resuelto, por omisión
                pagina.avisos.append(aviso)
                self.siguiente_aviso += 1
            return len(paginas)

    def estado_de(self, pagina: Pagina) -> dict:
        acuses = self.acuses_de(pagina)
        with self.cerrojo:
            avisos = list(pagina.avisos)
        return {'acuses': acuses, 'avisos': avisos, 'version': version_de(pagina.archivo)}


class Registro:
    """Lo recibido, una línea JSON por evento, para mirarlo si algo raro llega. Se rota al pasar MAX_REGISTRO."""

    def __init__(self, archivo: str | None, proyecto: str | None):
        self.archivo = Path(archivo) if archivo else None
        self.proyecto = proyecto
        self.cerrojo = threading.Lock()

    def apuntar(self, **datos) -> None:
        if not self.archivo:
            return
        linea = json.dumps({'fecha': time.strftime('%Y-%m-%dT%H:%M:%S'), 'proyecto': self.proyecto, **datos},
                           ensure_ascii=False)
        with self.cerrojo:
            try:
                self.archivo.parent.mkdir(parents=True, exist_ok=True)
                if self.archivo.exists() and self.archivo.stat().st_size > MAX_REGISTRO:
                    self.archivo.replace(self.archivo.with_name(self.archivo.name + '.1'))
                with self.archivo.open('a', encoding='utf-8') as f:
                    f.write(linea + '\n')
            except OSError:
                pass


def titulo_de(archivo: Path) -> str:
    """El <title> de la página, o el nombre del archivo sin extensión."""
    try:
        m = TITULO.search(archivo.read_text(encoding='utf-8', errors='replace')[:20000])
    except OSError:
        m = None
    texto = html.unescape(re.sub(r'\s+', ' ', m.group(1))).strip() if m else ''
    return texto or archivo.stem


# Una página antigua (tarea 517, normas 495 y 488): un documento de la SF (lleva algún data-kit) generado antes de los
# comentarios se sirve con lo que le falta del kit actual: actualizar, comentarios y, con preguntas abiertas,
# respuestas, y unos datos #sf-documento mínimos si no los trae. El archivo no cambia: al tocarlo, se regenera.
KIT = Path(__file__).resolve().parent / 'kit_documentos'
ES_DOCUMENTO = re.compile(r'\sdata-kit="')
ABIERTA = re.compile(r'<(?:article|details) class="tarjeta[^"]*\bpregunta abierta\b')
FIN_CABEZA = re.compile(r'</head\s*>', re.I)
FIN_CUERPO = re.compile(r'</body\s*>', re.I)


def piezas_que_faltan(contenido: str) -> list[str]:
    """Las piezas del kit que se añaden al servir la página, en el orden del generador: ninguna si ya lleva los
    comentarios o si no es un documento de la SF."""
    if not ES_DOCUMENTO.search(contenido) or 'data-kit="tools/kit_documentos/comentarios.js"' in contenido:
        return []
    piezas = ['actualizar.css', 'comentarios.css', 'actualizar.js', 'comentarios.js']
    if ABIERTA.search(contenido):
        piezas += ['respuestas.css', 'respuestas.js']
    return [p for p in piezas if f'data-kit="tools/kit_documentos/{p}"' not in contenido and (KIT / p).is_file()]


def _bloque_kit(pieza: str) -> str:
    etiqueta = 'style' if pieza.endswith('.css') else 'script'
    cuerpo = (KIT / pieza).read_text(encoding='utf-8').rstrip()
    return f'\n<{etiqueta} data-kit="tools/kit_documentos/{pieza}">\n{cuerpo}\n</{etiqueta}>'


def con_kit(contenido: str, titulo: str, fuente: str = '') -> str:
    """La página con lo que le falta del kit (piezas_que_faltan): los estilos al final de <head>; los datos del
    documento y los scripts al final de <body>, tras los de la página (así herramientas.js ya ha puesto su columna)."""
    piezas = piezas_que_faltan(contenido)
    if not piezas:
        return contenido
    estilos = ''.join(_bloque_kit(p) for p in piezas if p.endswith('.css'))
    scripts = ''
    if 'id="sf-documento"' not in contenido:
        nombre, _, tipo = titulo.rpartition(' · ')  # el <title> del generador: «Nombre · Tipo»
        meta = {'titulo': nombre or titulo, 'tipo': tipo if nombre else '', 'version': '', 'tarea': '',
                'fuente': fuente, 'huella': '', 'skill': '', 'kitAnadido': True,
                'alResponder': 'Regístralas en el documento y regenéralo con el kit actual (decisión 488).'}
        scripts += ('\n<script type="application/json" id="sf-documento">'
                    + json.dumps(meta, ensure_ascii=False).replace('<', '\\u003c') + '</script>')
    scripts += ''.join(_bloque_kit(p) for p in piezas if p.endswith('.js'))
    cabeza = FIN_CABEZA.search(contenido)  # el primero: el de verdad
    if cabeza:
        contenido = contenido[:cabeza.start()] + estilos + '\n' + contenido[cabeza.start():]
    else:
        scripts = estilos + scripts
    cuerpos = list(FIN_CUERPO.finditer(contenido))  # el último: un script puede llevar «</body>» en un texto
    if cuerpos:
        return contenido[:cuerpos[-1].start()] + scripts + '\n' + contenido[cuerpos[-1].start():]
    return contenido + scripts


def con_sf(contenido: str, datos: dict) -> str:
    """La página con window.SF dentro, al principio de <head> (o del documento, si no tiene)."""
    js = json.dumps(datos, ensure_ascii=True).replace('</', '<\\/')
    script = f'<script id="sf-conexion">window.SF=Object.freeze({js});</script>'
    m = CABEZA.search(contenido)
    return contenido[:m.end()] + script + contenido[m.end():] if m else script + contenido


def escuchan(puerto: int) -> bool:
    """Si algo acepta conexiones en 127.0.0.1:puerto ahora mismo."""
    try:
        with socket.create_connection(('127.0.0.1', puerto), timeout=0.5):
            return True
    except OSError:
        return False


class Servidor(http.server.ThreadingHTTPServer):
    daemon_threads = True
    # Sin reutilizar la dirección: en Windows, SO_REUSEADDR deja a otro proceso escuchar en el mismo puerto.
    allow_reuse_address = False
    allow_reuse_port = False

    exclusivo = True

    def server_bind(self):
        if self.exclusivo and hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def __init__(self, puerto: int, salida: Callable[[dict], None], registro: Registro,
                 reloj: Callable[[], float] = time.monotonic, esperar: float = 0.0):
        # Con `esperar`, si el puerto está ocupado (el sf_proxy anterior aún se despide), se reintenta hasta esos segundos
        # antes de tomar otro: las páginas abiertas solo reconectan en el mismo puerto.
        limite = time.monotonic() + esperar
        while True:
            try:
                super().__init__(('127.0.0.1', puerto), Atender)
                break
            except OSError:
                if not puerto:
                    raise
                if time.monotonic() < limite:
                    time.sleep(0.2)
                    continue
                # Tras esperar, si nadie escucha en ese puerto (lo retienen conexiones del sf_proxy anterior que se acaba de
                # parar, no otro programa), se toma igual, sin la exclusividad: las páginas abiertas solo reconectan ahí.
                if esperar and not escuchan(puerto):
                    self.exclusivo, self.allow_reuse_address = False, True
                    try:
                        super().__init__(('127.0.0.1', puerto), Atender)
                        break
                    except OSError:
                        self.exclusivo, self.allow_reuse_address = True, False
                self.puerto_pedido = puerto
                super().__init__(('127.0.0.1', 0), Atender)
                break
        self.puerto = self.server_address[1]
        self.puerto_pedido = getattr(self, 'puerto_pedido', None) if getattr(self, 'puerto_pedido', None) != self.puerto else None
        self.origen = f'http://127.0.0.1:{self.puerto}'
        self.clave = secrets.token_urlsafe(32)
        self.estado = Estado(reloj)
        self.registro = registro
        self.salida = salida

    def parar(self) -> None:
        threading.Thread(target=self.shutdown, daemon=True).start()


class Atender(http.server.BaseHTTPRequestHandler):
    server: Servidor
    server_version = 'sf_proxy'
    sys_version = ''
    protocol_version = 'HTTP/1.1'

    def log_message(self, *_):
        pass

    def end_headers(self):
        # Nunca cabeceras CORS. La dirección lleva el token: no sale en el Referer de un enlace.
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        super().end_headers()

    def responder(self, codigo: int, cuerpo: bytes, tipo: str) -> None:
        self.send_response(codigo)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(cuerpo)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(cuerpo)

    def enviar_json(self, codigo: int, datos: dict) -> None:
        self.responder(codigo, json.dumps(datos, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8')

    def error(self, codigo: int, mensaje: str, **mas) -> None:
        # Tras un error, la conexión se cierra: lo que quede del cuerpo no se toma por otra petición. Antes se lee
        # el cuerpo si es pequeño: cerrar con datos sin leer corta la conexión y la página no vería la respuesta.
        if not self.leido:
            try:
                largo = int(self.headers.get('Content-Length') or 0)
            except ValueError:
                largo = -1
            if 0 < largo <= MAX_CUERPO and not self.headers.get('Transfer-Encoding'):
                self.rfile.read(largo)
            self.leido = True
        self.close_connection = True
        self.enviar_json(codigo, {'error': mensaje, **mas})

    def leer_cuerpo(self) -> bytes | None:
        """El cuerpo, o None si ya se ha contestado con un error (troceado o mayor que MAX_CUERPO)."""
        if self.headers.get('Transfer-Encoding'):
            self.leido = True
            self.error(411, 'Hace falta Content-Length.')
            return None
        try:
            largo = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            largo = -1
        if largo < 0 or largo > MAX_CUERPO:
            self.leido = True
            self.error(413, f'La petición pasa de {MAX_CUERPO // 1024} KB.')
            return None
        self.leido = True
        return self.rfile.read(largo) if largo else b''

    def atender(self) -> None:
        s = self.server
        self.leido = False
        if self.headers.get('Host') != f'127.0.0.1:{s.puerto}':
            return self.error(403, 'Host ajeno.')
        partes = urllib.parse.urlsplit(self.path)
        camino = partes.path
        origen = self.headers.get('Origin')
        if camino.startswith('/_mod/'):
            return self.del_mod(camino[len('/_mod/'):], origen)
        if origen is not None and origen != s.origen:
            return self.error(403, 'Origen ajeno.')
        sitio = self.headers.get('Sec-Fetch-Site')
        if camino.startswith('/p/'):
            if sitio not in (None, 'none', 'same-origin'):
                return self.error(403, 'Origen ajeno.')
            return self.servir(camino[len('/p/'):])
        if sitio not in (None, 'same-origin'):
            return self.error(403, 'Origen ajeno.')
        token = self.headers.get('X-SF-Token')
        pagina = s.estado.pagina(token)
        recargar = None
        if not pagina:  # una pestaña que se está recargando todavía manda su token viejo: es la misma página
            pagina = s.estado.anterior(token)
            if pagina:
                recargar = f'{s.origen}/p/{pagina.token}/{urllib.parse.quote(pagina.relativa)}'
        if camino == '/sf/acuses':
            if self.command != 'GET':
                return self.error(405, 'Solo GET.')
            if not pagina:
                return self.error(401, MENSAJE_TOKEN, motivo='token')
            return self.enviar_json(200, {'acuses': s.estado.acuses_de(pagina)})
        if camino == '/sf/estado':
            if self.command != 'GET':
                return self.error(405, 'Solo GET.')
            if not pagina:
                return self.error(401, MENSAJE_TOKEN, motivo='token')
            s.estado.visto(pagina, con_el_nuevo=recargar is None)
            datos = s.estado.estado_de(pagina)
            if recargar:
                datos['recargar'] = recargar  # la pestaña navega a la dirección con el token nuevo (decisión 462)
            return self.enviar_json(200, datos)
        if camino == '/api' or camino.startswith('/api/'):
            return self.peticion(pagina, camino, origen)
        self.error(404, 'No existe.')

    def del_mod(self, orden: str, origen: str | None) -> None:
        s = self.server
        if origen is not None or not hmac.compare_digest(self.headers.get('X-SF-Clave', '').encode('utf-8', 'surrogateescape'), s.clave.encode()):
            return self.error(403, 'Solo el mod.')
        if self.command != 'POST':
            return self.error(405, 'Solo POST.')
        cuerpo = self.leer_cuerpo()
        if cuerpo is None:
            return
        try:
            datos = json.loads(cuerpo or b'{}')
            if not isinstance(datos, dict):
                raise ValueError
        except ValueError:
            return self.error(400, 'JSON no válido.')
        if orden == 'registrar':
            return self.registrar(datos)
        if orden == 'acuse':
            id_, estado = datos.get('id'), datos.get('estado')
            if not isinstance(id_, int) or estado not in ACUSES:
                return self.error(400, f'Hace falta id y un estado de {", ".join(ACUSES)}.')
            if not s.estado.acusar(id_, estado):
                return self.error(404, 'No hay esa petición.')
            s.salida({'tipo': 'paginas', **s.estado.instantanea()})
            return self.enviar_json(200, {'id': id_, 'estado': estado})
        if orden == 'aviso':
            texto, id_, archivo = datos.get('texto'), datos.get('id'), datos.get('archivo')
            para, ref, estado = datos.get('para'), datos.get('ref'), datos.get('estado')
            if (not isinstance(texto, str) or not texto.strip() or (id_ is not None and not isinstance(id_, int))
                    or (archivo is not None and (not isinstance(archivo, str) or not archivo))):
                return self.error(400, 'Hace falta el texto del aviso (y, si va a una página, el id de su petición o su archivo).')
            if para is not None and para not in PARAS:
                return self.error(400, 'El destino del aviso («para») es comentario o respuestas.')
            if ref is not None and (not isinstance(ref, str) or len(ref) > MAX_REF):
                return self.error(400, 'La referencia del aviso («ref») es un texto corto.')
            if estado is not None and estado not in ESTADOS_AVISO:
                return self.error(400, 'El estado del aviso es en-curso o resuelto.')
            texto = texto.strip()[:MAX_AVISO]
            # El archivo, resuelto como al registrarlo: la página se conoce por su ruta real.
            ruta = Path(archivo).resolve() if archivo else None
            paginas = s.estado.avisar(texto, id_, ruta, para, ref or None, estado)
            s.registro.apuntar(tipo='aviso', texto=texto, id=id_, archivo=archivo, para=para, ref=ref, estado=estado, paginas=paginas)
            return self.enviar_json(200, {'paginas': paginas})
        if orden == 'parar':
            self.enviar_json(200, {'parado': True})
            s.salida({'tipo': 'parado'})
            s.parar()
            return
        self.error(404, 'No existe.')

    def registrar(self, datos: dict) -> None:
        s = self.server
        archivo = datos.get('archivo')
        if not isinstance(archivo, str) or not archivo:
            return self.error(400, 'Falta archivo.')
        try:
            ruta = Path(archivo).resolve(strict=True)
            raiz = Path(datos['raiz']).resolve(strict=True) if isinstance(datos.get('raiz'), str) else ruta.parent
            ruta.relative_to(raiz)
        except (OSError, ValueError):
            return self.error(400, 'El archivo no existe o no está en su raíz.')
        if ruta.suffix.lower() not in ('.html', '.htm') or not ruta.is_file():
            return self.error(400, 'Solo se registran páginas .html.')
        titulo = datos.get('titulo') if isinstance(datos.get('titulo'), str) else ''
        nombre = datos.get('nombre') if isinstance(datos.get('nombre'), str) else ruta.name
        pagina, reutilizada = s.estado.registrar(ruta, raiz, titulo or titulo_de(ruta), nombre)
        url = f'{s.origen}/p/{pagina.token}/{urllib.parse.quote(pagina.relativa)}'
        s.registro.apuntar(tipo='registrada', pagina=pagina.titulo, ruta=pagina.nombre)
        s.salida({'tipo': 'paginas', **s.estado.instantanea()})
        try:
            anadidas = piezas_que_faltan(ruta.read_text(encoding='utf-8', errors='replace'))
        except OSError:
            anadidas = []
        self.enviar_json(200, {'url': url, 'token': pagina.token, 'reutilizada': reutilizada,
                               'kitAnadido': [p for p in anadidas if p.endswith('.js')]})

    def servir(self, resto: str) -> None:
        if self.command not in ('GET', 'HEAD'):
            return self.error(405, 'Solo GET.')
        token, _, relativa = resto.partition('/')
        pagina = self.server.estado.pagina(token)
        if not pagina:
            return self.error(401, MENSAJE_TOKEN, motivo='token')
        relativa = urllib.parse.unquote(relativa)
        if relativa == pagina.relativa:
            version = version_de(pagina.archivo)  # antes de leerla: si cambia entre medias, la página lo verá
            try:
                contenido = pagina.archivo.read_text(encoding='utf-8')
            except OSError:
                return self.error(404, 'La página ya no está.')
            datos = {'token': pagina.token, 'pagina': pagina.titulo, 'ruta': pagina.nombre, 'api': '/api/',
                     'acuses': '/sf/acuses', 'estado': '/sf/estado', 'ultimo': pagina.ultimo,
                     'version': version}
            fuente = pagina.archivo.with_suffix('.md').name if pagina.archivo.with_suffix('.md').is_file() else ''
            contenido = con_kit(contenido, pagina.titulo, fuente)
            return self.responder(200, con_sf(contenido, datos).encode('utf-8'), 'text/html; charset=utf-8')
        segmentos = relativa.split('/')
        if any(x in ('', '.', '..') or x.startswith('.') for x in segmentos):
            return self.error(404, 'No existe.')
        try:
            archivo = (pagina.raiz / relativa).resolve(strict=True)
            archivo.relative_to(pagina.raiz)
        except (OSError, ValueError):
            return self.error(404, 'No existe.')
        if archivo.suffix.lower() not in RECURSOS or not archivo.is_file():
            return self.error(404, 'No existe.')
        tipo = mimetypes.guess_type(archivo.name)[0] or 'application/octet-stream'
        if tipo.startswith('text/') or tipo in ('application/javascript', 'application/json'):
            tipo += '; charset=utf-8'
        self.responder(200, archivo.read_bytes(), tipo)

    def peticion(self, pagina: Pagina | None, camino: str, origen: str | None) -> None:
        s = self.server
        cuerpo = self.leer_cuerpo()
        if cuerpo is None:
            return
        if not pagina:
            return self.error(401, MENSAJE_TOKEN, motivo='token')
        # Un envío del navegador desde la propia página lleva siempre su Origin (salvo GET y HEAD).
        if origen is None and self.command not in ('GET', 'HEAD'):
            return self.error(403, 'Falta el origen.')
        try:
            n = int(self.headers.get('X-SF-N', ''))
        except ValueError:
            return self.error(400, 'Falta el número de la petición (X-SF-N).')
        try:
            texto = cuerpo.decode('utf-8')
        except UnicodeDecodeError:
            return self.error(400, 'El cuerpo no es texto UTF-8.')
        aceptada = s.estado.aceptar(pagina, n)
        base = {'pagina': pagina.titulo, 'ruta': pagina.nombre, 'metodo': self.command, 'camino': camino, 'n': n}
        if isinstance(aceptada, tuple):
            s.registro.apuntar(tipo='rechazada', codigo=aceptada[0], **base)
            return self.error(aceptada[0], aceptada[1], ultimo=pagina.ultimo)
        s.registro.apuntar(tipo='peticion', id=aceptada, cuerpo=texto[:MAX_CUERPO_REGISTRO], **base)
        s.salida({'tipo': 'peticion', 'id': aceptada, **base,
                  'tipoContenido': self.headers.get('Content-Type', ''), 'cuerpo': texto})
        s.salida({'tipo': 'paginas', **s.estado.instantanea()})
        self.enviar_json(202, {'id': aceptada, 'n': n, 'estado': 'enviada'})

    do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = atender


def escritor(flujo) -> Callable[[dict], None]:
    cerrojo = threading.Lock()

    def escribir(datos: dict) -> None:
        with cerrojo:
            flujo.write(json.dumps(datos, ensure_ascii=False) + '\n')
            flujo.flush()
    return escribir


def latir(servidor: Servidor, cada: float = LATIDO) -> None:
    """Escribe un latido cada `cada` segundos; si no puede, el mod ya no lee: para el servidor."""
    while True:
        time.sleep(cada)
        try:
            servidor.salida({'tipo': 'latido'})
        except (OSError, ValueError):
            servidor.parar()
            return


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    try:
        config = json.loads(sys.stdin.read() or '{}')
    except ValueError:
        config = {}
    if not isinstance(config, dict):
        config = {}
    puerto = config.get('puerto') if isinstance(config.get('puerto'), int) else 0
    registro = Registro(config.get('registro') if isinstance(config.get('registro'), str) else None,
                        config.get('proyecto') if isinstance(config.get('proyecto'), str) else None)
    salida = escritor(sys.stdout)
    previas = config.get('paginas') if isinstance(config.get('paginas'), dict) else None
    servidor = Servidor(puerto if 0 <= puerto < 65536 else 0, salida, registro, esperar=ESPERA_PUERTO if (previas or config.get('esperar')) else 0.0)
    recuperadas = servidor.estado.restaurar(previas) if previas else 0
    if servidor.puerto_pedido:
        print(f'el puerto {servidor.puerto_pedido} no se ha podido tomar; escucha en el {servidor.puerto}: las páginas ya abiertas no reconectarán', file=sys.stderr, flush=True)
    salida({'tipo': 'listo', 'puerto': servidor.puerto, 'clave': servidor.clave, 'recuperadas': recuperadas})
    registro.apuntar(tipo='listo', puerto=servidor.puerto, recuperadas=recuperadas)
    threading.Thread(target=latir, args=(servidor,), daemon=True).start()
    try:
        servidor.serve_forever()
    finally:
        servidor.server_close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
