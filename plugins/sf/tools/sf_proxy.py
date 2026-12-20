"""sf_proxy: el servidor local de una sesión de Claude con la SF (tarea 475, decisiones 416 y 417).

Una aplicación web en marcha también pasa por aquí, pero solo para anotarla (tareas 557 y 566): verla y comentarla con el
kit, no para usarla entera. Por eso conserva dos límites, a propósito: los envíos de la aplicación llegan hasta 64 KB
(MAX_CUERPO; más, 413) y sus respuestas se pasan enteras, sin eventos en directo (SSE). Para eso, su propia dirección.

Sirve las páginas interactivas que genera la SF y atiende sus peticiones, solo en 127.0.0.1. Lo lanza el mod de la
SF (hooks/proxy.ts) con $.process.spawn, como hijo de una sola sesión: muere con ella. Python estándar, 3.9 o
posterior:

  python -I -X utf8 tools/sf_proxy.py        (la configuración, en JSON, por la entrada estándar)

Entrada (JSON, al arrancar; todo opcional): {"puerto": el preferido (0, el que elija el sistema), "registro": archivo
JSONL donde apuntar lo recibido, "proyecto": la carpeta del proyecto, solo para el registro, "esperar": true para esperar al puerto preferido (y, si nadie escucha en él, tomarlo aunque algo lo retenga), "paginas": la última instantánea de otro sf_proxy de la
misma sesión, que se recupera con sus mismos tokens; con ella espera unos segundos al puerto}. Si el puerto preferido
está ocupado, toma otro. Solo para las pruebas, "movil": {"direccion", "carpeta"}: dónde escucha la entrada del móvil y dónde va
su certificado (por omisión, la red local y la carpeta movil/ junto al registro).

Salida: una línea JSON por evento, en la salida estándar, que lee el mod:
  {"tipo": "listo", "puerto": N, "clave": "…"}   la primera; la clave es la del mod para las rutas /_mod/
  {"tipo": "peticion", "id": N, "pagina": "…", "ruta": "…", "metodo": "POST", "camino": "/api/…", "n": N,
   "tipoContenido": "…", "cuerpo": "…"}         una por petición aceptada de una página
  {"tipo": "paginas", "paginas": [...], "acuses": {...}, "comentarios": {...}, "siguiente": N, "siguiente_aviso": N}
                                                 la instantánea de las páginas registradas (tokens y últimos números),
                                                 tras cada registro, petición, acuse o cambio de un comentario: el mod la guarda y, tras un
                                                 /reload-plugins, se la pasa al nuevo en «paginas» para que las
                                                 páginas abiertas sigan siendo suyas, en el mismo puerto
  {"tipo": "previsualizacion", "previsualizacion": {...} o null}
                                                 qué enseña la web en caliente, cada vez que cambia (tarea 598)
  {"tipo": "latido"}                             cada LATIDO segundos; si no se puede escribir, el mod ya no está
                                                 y el servidor se para
  {"tipo": "parado"}                             al pararlo el mod

Rutas:
  POST /_mod/registrar  (mod)  {"archivo": ruta absoluta del .html, "raiz": carpeta de la que puede cargar sus
                               recursos (por omisión, la del archivo), "titulo", "nombre": cómo se nombra (la ruta
                               relativa al proyecto), "documento": si el archivo es una copia temporal, la ruta en el
                               proyecto del documento que copia} → {"url", "token", "reutilizada", "kitAnadido": las piezas
                               del kit que se le añaden al servirla, si es antigua (con_kit), "ensena": el archivo que
                               sirve, si no es el pedido (ya seguía al que se regenera)}. Sin título, el <title> de la página. Token nuevo en cada apertura: deja sin valor
                               el anterior de esa página. La numeración vuelve a empezar con él.
                               O {"aplicacion": "http://localhost:5173", "nombre"} (tarea 557): una aplicación en marcha
                               de esta máquina (localhost, 127.0.0.1 o ::1; http o https, con un certificado propio sin
                               verificarlo), que se sirve en la raíz del puerto de sf_proxy. Solo vale una, la última; la
                               misma otra vez conserva su token. → {"url": http://127.0.0.1:<puerto>/…, "token",
                               "reutilizada", "aplicacion": su origen}.
                               O {"previsualizacion": true, "carpeta", "nombre"} (tarea 598): la web en caliente del proyecto, con
                               todo lo que está en curso; la prepara y lleva su Vite previsualizacion.py. «carpeta», solo si el
                               proyecto tiene varias aplicaciones de Vite. → lo mismo, y "previsualizacion": qué se ve (su resumen).
                               Se contesta antes de que esté lista: mientras, la página dice qué se está haciendo y se pone sola.
  POST /_mod/acuse      (mod)  {"id", "estado"}: en-el-chat, en-el-prompt o no-entregada.
  POST /_mod/aviso      (mod)  {"texto", "id", "archivo", "aplicacion", "para", "ref", "estado", "estimacion"}: (para: comentario o respuestas, y ref, el de un comentario; estado: en-curso o resuelto; estimacion, solo con en-curso: los minutos que se calculan, «2» o «5-10») un aviso para la página de la petición «id», o para la
                               página registrada de ese archivo (vale su ruta en cualquier carpeta de trabajo del
                               repositorio: destinataria) o para la aplicación de esa dirección (sin ninguno, para
                               todas), que la página enseña al consultar su estado (decisión 419). → {"paginas": cuántas
                               lo reciben, "sinCitar": las referencias que siguen en curso sin citar, tras un aviso que cita}.
                               409 si va a un comentario sin «ref» y no se sabe a cuál.
  POST /_mod/paso       (mod)  {"pagina": su nombre, "ref", "paso": uno de PASOS o null, que lo quita}: en qué anda el subagente que
                               atiende ese comentario (tarea 535). → {"puesto"}: false si no está en curso o ya lo cita una versión.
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
                               cambia al regenerar el archivo; la de la página servida va en window.SF.version. Una
                               aplicación no lleva «version»: la pone al día su servidor de desarrollo.
                               Con «X-SF-Version», la versión que enseña la pestaña (ver «El estado de cada comentario»), y
                               «comentarios» en la respuesta, si la página tiene alguno.
  GET  /sf/procedencia         con el X-SF-Token de una aplicación: de qué carpeta (en corto), rama y tarea es la pantalla, y a
                               qué dirección va la API (procedencia.py, tarea 577): {"pantalla": {"carpeta", "rama", "commit",
                               "tarea", "git"} o {"motivo"}, "api": {"archivo", "destinos", "motivo"}}. Solo lee; lo que no se
                               sabe, con su motivo. En la web en caliente, la pantalla lleva «previsualizacion»: las tareas que se
                               ven, las que se han quedado fuera y por qué, y las que tocan también la API.
  GET  /sf/de-quien?archivo=…&linea=…  con el X-SF-Token de la web en caliente: {"tarea": de qué tarea en curso es ese sitio
                               del código ({"id", "texto", "retoques", "por"}; con "id" null, ya está en develop), o null si no
                               es seguro}.
  GET  /sf/movil               con el X-SF-Token de una aplicación: si está encendida la entrada para verla en el móvil
                               (entrada_movil.py, tarea 578): {"encendida", "url", "qr", "lugar", "minutos", "cortafuegos"} o
                               {"encendida": false, "motivo"}.
  POST /sf/movil               lo mismo, con su Origin: {"encender": true, "ruta": la pantalla que abre el móvil} o
                               {"encender": false}. 503 {"error"} si no se puede, sin haber abierto nada.
  GET  /__sf/kit.js            con una aplicación registrada: window.SF (token, pagina, ruta, aplicacion, api, acuses,
                               estado, procedencia, movil, ultimo), comentarios.js y el kit de aplicación (kit_aplicacion/kit.js).
  *    lo demás                con una aplicación registrada, se reenvía a ella (cuerpo hasta MAX_CUERPO, 64 KB, y respuesta
                               entera, sin eventos en directo: es para anotarla): con su Host, Location de vuelta a sf_proxy, Vary sin Origin, el HTML pedido sin comprimir y con
                               <script src="/__sf/kit.js"> al principio de <head>, y el websocket (Upgrade) por un túnel
                               que copia los bytes en los dos sentidos. Son de sf_proxy, y no de la aplicación, /p/, /sf/,
                               /_mod/, /__sf/ y /api/ con X-SF-Token.

La página sigue al archivo que se regenera (tarea 531, decisión 507). Dos archivos son el mismo documento si tienen la
misma ruta relativa en dos carpetas de trabajo (worktrees) del mismo repositorio de git. En cada /sf/estado se miran las
fechas de ese archivo en todas (unas pocas lecturas, sin git); si una cambia, se pregunta a git si lo ha escrito un
programa (cambio sin registrar o commit hecho allí) o el propio git (checkout, merge…), y solo en el primer caso la página
pasa a servir ese: misma pestaña, misma dirección y mismo token; cambia su «version», y el kit la pone al día. Con varios,
el último regenerado. Si se borra la carpeta de trabajo que servía, pasa a la principal del repositorio. Una copia de
_respaldo/ no sigue a nadie. No abre nada nuevo: solo ese documento, con los recursos de la misma carpeta relativa a su
raíz; y si la página era una copia temporal, solo los recursos que la copia tenía o que el documento nombra.

El estado de cada comentario (tarea 530): lo guarda sf_proxy y lo da a la página en window.SF.comentarios al abrirla o
recargarla, y en cada /sf/estado: {"c3": {"estado", "t", "id", "enviado", "respuesta"}}. La clave es la referencia del
comentario; «estado», uno de ESTADOS_COMENTARIO; «t», cuándo cambió por última vez (milisegundos, siempre creciente, también
entre un sf_proxy y el siguiente: la página solo hace caso de lo más nuevo que lo suyo); «id», el de su petición; «enviado»,
cuándo llegó; «respuesta», el último aviso de Claude; mientras está anotado, «acuse», dónde ha quedado su petición; y en curso,
«estimacion», los minutos que calcula Claude ([desde, hasta]), si los ha dicho, y «desde», cuándo lo tomó o cuándo dio esa
estimación (tarea 528: la tarjeta cuenta desde ahí), y «paso», en qué anda el subagente que lo atiende (PASOS, tarea 535), que no va
en la instantánea: otro sf_proxy no sabe si sigue en ello. Lo anota el envío (POST /api/comentarios con «ref»); un aviso a ese
comentario lo pone en curso o resuelto (sin estado, resuelto, salvo que ya esté en curso).

A qué comentario responde cada versión (tarea 529): lo dice el aviso que Claude manda al regenerar, con «ref» y sin
«estado», a un comentario en curso. Esa es la cita: se guarda en «cita» la versión que tenía entonces el documento, y el
comentario se resuelve cuando la pestaña enseña esa versión o una posterior, escrita después de enviarlo. Da igual qué llega
antes, el aviso o la versión, y si la página está cerrada: se mira en cada consulta. Una versión que no lo cita no lo
resuelve: deja en él «otra» (la página se ha puesto al día sin citarlo), y la tarjeta lo explica; una cita posterior lo
resuelve. No va en el documento, que no sabe de comentarios. En una aplicación, sin versiones, resuelve el aviso con
«estado» = resuelto.

El estado va por el nombre de la página, como lo que guarda el navegador, así que sigue con un token nuevo y en otra carpeta de trabajo. Vive en memoria y en la instantánea: pasa a un
sf_proxy relanzado en la misma sesión, y se olvida con ella. El texto y el sitio del comentario solo los guarda el navegador.

Protección (la de la entrada del móvil, que es aparte y solo se abre al pedirla, en entrada_movil.py): escucha solo en 127.0.0.1; sin token válido no atiende; peticiones numeradas (un número repetido o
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
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
from collections import deque
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))  # con «python -I», la carpeta del script no está
from entrada_movil import Movil, NoSePuede  # noqa: E402
from mezcla import NoSePuede as SinPrevisualizacion  # noqa: E402
from previsualizacion import Gestor  # noqa: E402
from procedencia import LOCALES, api_de, procedencia  # noqa: E402
from reenvio import MAX_CUERPO, Reenvio, extremo_de  # noqa: E402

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
ESTIMACION = re.compile(r'(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?(?:\s*min\.?)?')  # los minutos de un aviso en-curso: «2» o «5-10»
MAX_ESTIMACION = 600
ESTADOS_COMENTARIO = ('anotado', 'en-curso', 'resuelto')
PASOS = ('leyendo', 'cambiando', 'regenerando', 'comprobando')  # una clave, nunca lo que hace; la frase la pone el kit
SIN_CURSO = {'cita': None, 'otra': None, 'desde': None, 'estimacion': None, 'paso': None}  # lo que se quita de un comentario al resolverse
MAX_COMENTARIOS = 50  # los últimos comentarios de cada página cuyo estado se guarda (el navegador guarda 30)
CAMINO_COMENTARIOS = '/api/comentarios'
MAX_ACUSES = 200  # los últimos acuses que viajan en la instantánea
VIVA = 10.0  # una pestaña que consultó /sf/estado hace menos de estos segundos está viva: abrir la página otra vez la recarga
CADA_PROCEDENCIA = 2.0  # segundos mínimos entre dos miradas a de dónde sale una aplicación
CADA_MIRADA = 1.0  # segundos mínimos entre dos miradas al documento en las demás carpetas de trabajo
ATENTA = 90.0  # una pestaña en segundo plano consulta una vez por minuto: hasta aquí, sigue abierta
RESPALDO = '_respaldo'
MARGEN = 8 * 3600.0  # el token viejo de una pestaña pendiente de recargar vale hasta que use el nuevo, o estos segundos
ESPERA_PUERTO = 5.0  # segundos que espera al puerto de antes, si el sf_proxy anterior aún lo tiene
# Los recursos que puede cargar una página desde su raíz. Ningún .html más que el registrado.
RECURSOS = {'.css', '.js', '.mjs', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.avif', '.ico', '.woff',
            '.woff2', '.ttf', '.otf', '.json', '.txt', '.pdf'}
CABEZA = re.compile(r'<head\b[^>]*>', re.I)
TITULO = re.compile(r'<title[^>]*>(.*?)</title>', re.I | re.S)
MENSAJE_TOKEN = 'Esta página ya no está conectada: ábrela de nuevo desde la SF.'


class Pagina:
    """Una página registrada: un archivo .html con su raíz o, sin archivo, una aplicación en marcha por su dirección
    (destino, el origen de su servidor de desarrollo, tarea 557)."""

    def __init__(self, archivo: Path | None, raiz: Path | None, titulo: str, nombre: str, token: str,
                 destino: str | None = None):
        self.archivo = archivo
        self.raiz = raiz
        self.destino = destino
        self.abierta = archivo  # el archivo con el que se abrió; `archivo` es el que sirve ahora (tarea 531)
        self.documento: tuple[Path, str] | None = None  # qué documento es (documento_de)
        self.copia: Path | None = None  # la raíz de la copia temporal de la que salió, si lo era: limita sus recursos
        self.fotos: dict[str, str] = {}  # cada archivo del documento ya mirado → su versión
        self.desde = time.time()  # lo escrito antes no cuenta como regenerado
        self.mirado: float | None = None
        self.mirado_en = self.desde
        self.mirando = threading.Lock()
        self.procedencia: dict | None = None  # de dónde sale una aplicación, lo último visto (tarea 577)
        self.procedencia_en = 0.0
        self.hallada: tuple | None = None  # la carpeta que se reconoció, para no buscarla otra vez
        self.enviado = 0.0  # cuándo envió algo por última vez
        self.relativa = archivo.relative_to(raiz).as_posix() if archivo is not None and raiz is not None else ''
        self.titulo = titulo
        self.nombre = nombre
        self.token = token
        self.ultimo = 0
        self.recientes: deque[float] = deque()
        self.avisos: deque[dict] = deque(maxlen=MAX_AVISOS)
        self.previa: str | None = None  # si es la web en caliente, la carpeta de su aplicación en el repositorio (tarea 598)
        self.visto: float | None = None  # cuándo consultó su pestaña /sf/estado por última vez

    @property
    def clave(self) -> str:
        """Cómo se la conoce: la ruta real del archivo con el que se abrió o, si es una aplicación, su dirección."""
        return self.destino if self.destino is not None else str(self.abierta)


VERSION = re.compile(r'(\d{1,20})-\d{1,20}')  # la de version_de: cuándo se escribió (nanosegundos) y su tamaño


def version_de(archivo: Path) -> str:
    """La versión del archivo tal como está en el disco: cambia al regenerarlo. Vacía si no se puede leer."""
    try:
        st = archivo.stat()
    except OSError:
        return ''
    return f'{st.st_mtime_ns}-{st.st_size}'


# ── El mismo documento en otra carpeta de trabajo del repositorio (tarea 531, decisión 507) ──
def _clave_ruta(ruta: Path | str) -> str:
    return os.path.normcase(str(ruta))


def carpeta_git(carpeta: Path) -> tuple[Path, Path] | None:
    """(carpeta de git, carpeta común del repositorio) de una carpeta de trabajo, o None si no lo es."""
    try:
        punto = carpeta / '.git'
        if punto.is_dir():
            return punto.resolve(), punto.resolve()
        m = re.match(r'gitdir:\s*(.+?)\s*$', punto.read_text(encoding='utf-8'))
        if not m:
            return None
        suya = (carpeta / m.group(1)).resolve(strict=True)
        comun = suya / 'commondir'
        return suya, ((suya / comun.read_text(encoding='utf-8').strip()).resolve(strict=True) if comun.is_file() else suya)
    except (OSError, ValueError):
        return None


def documento_de(archivo: Path) -> tuple[Path, str] | None:
    """Qué documento es un archivo: (carpeta común de su repositorio, ruta dentro de él). None fuera de un repositorio o
    en _respaldo/, que es una versión guardada y no la viva."""
    for carpeta in archivo.parents:
        git = carpeta_git(carpeta)
        if git:
            relativa = archivo.relative_to(carpeta)
            return None if RESPALDO in relativa.parts else (git[1], relativa.as_posix())
    return None


def mismo_documento(a: tuple[Path, str] | None, b: tuple[Path, str] | None) -> bool:
    return a is not None and b is not None and all(_clave_ruta(x) == _clave_ruta(y) for x, y in zip(a, b))


def carpetas_de(comun: Path) -> list[tuple[Path, Path]]:
    """Las carpetas de trabajo de un repositorio, como (raíz, su carpeta de git): la principal, la primera. Sin lanzar
    git; una que no apunte de vuelta al repositorio no cuenta."""
    posibles = [(comun.parent, comun)] if comun.name == '.git' else []
    try:
        suyas = sorted((comun / 'worktrees').iterdir())
    except OSError:
        suyas = []
    for suya in suyas:
        try:
            posibles.append((Path((suya / 'gitdir').read_text(encoding='utf-8').strip()).parent, suya))
        except (OSError, ValueError):
            continue
    return [(raiz, suya) for raiz, suya in posibles if (carpeta_git(raiz) or (None, None))[1] == comun]


def en_carpeta(raiz: Path, relativa: str) -> Path | None:
    """El documento en esa carpeta de trabajo, si está y no sale de ella por un enlace."""
    try:
        archivo = (raiz / relativa).resolve(strict=True)
        archivo.relative_to(raiz.resolve(strict=True))
    except (OSError, ValueError):
        return None
    return archivo if archivo.is_file() and archivo.suffix.lower() in ('.html', '.htm') else None


def _git(raiz: Path, *args: str) -> str | None:
    """La salida de git, o None si no se puede. Sin ventana, sin tomar el bloqueo del índice y con las rutas literales."""
    entorno = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    entorno['GIT_LITERAL_PATHSPECS'] = '1'
    try:
        r = subprocess.run(['git', '--no-optional-locks', '-C', str(raiz), *args], stdin=subprocess.DEVNULL,
                           capture_output=True, env=entorno, timeout=10,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.decode('utf-8', 'replace') if r.returncode == 0 else None


A_MEDIAS = ('MERGE_HEAD', 'SQUASH_MSG', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge', 'rebase-apply')


def regenerado(raiz: Path, suya: Path, relativa: str, escrito: float, desde: float) -> bool | None:
    """Si el archivo que acaba de cambiar lo ha escrito un programa (el generador) y no git. None: git está escribiendo
    ahora, mirar otra vez luego. Lo que escribe git (checkout, merge, un squash) queda igual que su índice; lo generado,
    no, hasta que se registra. Ya registrado, cuenta si el commit se hizo en esa misma carpeta después de escribirlo; en
    la principal no, porque ahí se cierran las tareas con un squash, que se registra igual."""
    if (suya / 'index.lock').exists():
        return None
    estado = _git(raiz, 'status', '--porcelain', '-z', '--ignored', '--untracked-files=all', '--', relativa)
    if estado is None:
        return False
    if (suya / 'index.lock').exists():
        return None
    xy = estado[:2]
    if xy in ('??', '!!'):
        return True
    if 'U' in xy or xy in ('AA', 'DD'):  # un merge con choques
        return False
    if xy[1:] in ('M', 'T', 'A'):
        return True
    if suya.name == '.git':  # la principal
        return False
    if xy:  # en el índice, sin commit: lo generado y añadido, salvo un merge a medias
        return not any((suya / x).exists() for x in A_MEDIAS)
    ultimo = (_git(raiz, 'log', '-1', '--format=%H %ct', 'HEAD', '--', relativa) or '').split()
    if len(ultimo) != 2 or int(ultimo[1]) < int(desde) or escrito > int(ultimo[1]) + 1:
        return False
    hechos = (_git(raiz, 'log', '-g', '-n', '50', '--format=%H %gs', 'HEAD') or '').splitlines()
    for hecho in hechos:  # del más reciente al más viejo
        sha, _, que = hecho.partition(' ')
        if sha == ultimo[0] and que.startswith(('commit:', 'commit (amend)')):
            return True
        if que.startswith(('checkout:', 'reset:')):  # después del commit, git volvió a escribir la carpeta
            return False
    return False


def buscar_en_proyecto(archivo: Path, proyecto: str | None) -> tuple[Path, str] | None:
    """El documento del proyecto del que un archivo de fuera (una copia en una carpeta temporal) es copia: el único con
    su mismo nombre y su mismo título. Con ninguno o con varios, None."""
    git = carpeta_git(Path(proyecto)) if proyecto else None
    if not git:
        return None
    raiz = Path(proyecto)
    rutas = (_git(raiz, 'ls-files', '-co', '--exclude-standard', '-z') or '').split('\0')
    iguales = {r for r in rutas if r.rpartition('/')[2].lower() == archivo.name.lower() and RESPALDO not in r.split('/')}
    iguales = [r for r in iguales if en_carpeta(raiz, r) and titulo_de(raiz / r) == titulo_de(archivo)]
    return (git[1], iguales[0]) if len(iguales) == 1 else None


def raiz_equivalente(archivo: Path, relativa: str, carpeta: Path) -> Path | None:
    """La raíz de recursos con la que `archivo` conserva la misma ruta relativa, y por tanto la misma dirección, sin salir
    de su carpeta de trabajo. None si no la hay."""
    n = len(relativa.split('/'))
    if n > len(archivo.parents):
        return None
    raiz = archivo.parents[n - 1]
    try:
        raiz.relative_to(carpeta.resolve())
    except (OSError, ValueError):
        return None
    return raiz if _clave_ruta(archivo.relative_to(raiz)) == _clave_ruta(Path(relativa)) else None


def archivo_al_que_pasar(pagina: Pagina) -> tuple[Path, Path] | None:
    """(archivo, raíz) al que debe pasar la página, o None si se queda. Anota en `fotos` lo mirado."""
    if pagina.documento is None or pagina.archivo is None:
        return None
    comun, relativa = pagina.documento
    actual = pagina.archivo
    carpetas = carpetas_de(comun)
    cambiados: list[tuple[float, Path, Path]] = []
    suya = None
    for raiz, git in carpetas:
        archivo = en_carpeta(raiz, relativa)
        if archivo is None:
            continue
        try:
            st = archivo.stat()
        except OSError:
            continue
        clave, foto = _clave_ruta(archivo), f'{st.st_mtime_ns}-{st.st_size}'
        if clave == _clave_ruta(actual):
            suya = (raiz, git, st.st_mtime)
        elif pagina.fotos.get(clave) != foto and st.st_mtime >= pagina.desde:
            si = regenerado(raiz, git, relativa, st.st_mtime, pagina.desde)
            if si is None:
                continue
            if si:
                cambiados.append((st.st_mtime, archivo, raiz))
        pagina.fotos[clave] = foto
    if not cambiados and not actual.exists() and carpetas and carpetas[0][1].name == '.git':
        # Se borró la carpeta de trabajo que servía (al cerrar su tarea) o la copia temporal: a la principal. Si la
        # carpeta sigue y solo falta el archivo, se queda.
        n = len(relativa.split('/'))
        archivo = en_carpeta(carpetas[0][0], relativa)
        if archivo and len(actual.parents) >= n and not (actual.parents[n - 1] / '.git').exists():
            cambiados.append((0.0, archivo, carpetas[0][0]))
    if not cambiados:
        return None
    escrito, archivo, carpeta = max(cambiados, key=lambda x: x[0])
    # El que sirve se ha regenerado después: se queda.
    if suya and suya[2] >= escrito and regenerado(suya[0], suya[1], relativa, suya[2], pagina.desde):
        return None
    try:
        if actual.exists() and actual.read_bytes() == archivo.read_bytes():
            return None  # lo mismo que ya enseña
    except OSError:
        return None
    raiz = raiz_equivalente(archivo, pagina.relativa, carpeta)
    return (archivo, raiz) if raiz else None


class Estado:
    """Las páginas registradas, sus tokens y las peticiones recibidas, con su acuse. Seguro entre hilos."""

    def __init__(self, reloj: Callable[[], float] = time.monotonic):
        self.reloj = reloj
        self.cerrojo = threading.Lock()
        self.paginas: dict[str, Pagina] = {}
        self.tokens: dict[str, str] = {}
        self.anteriores: dict[str, tuple[str, float]] = {}  # token viejo → (archivo, hasta cuándo vale), de una pestaña que se recarga
        self.acuses: dict[int, tuple[str, str]] = {}
        self.comentarios: dict[str, dict[str, dict]] = {}  # nombre de la página → referencia → su estado (tarea 530)
        self.ultimo_t = 0
        self.siguiente = 1
        self.siguiente_aviso = 1
        self.recientes: deque[float] = deque()

    def registrar(self, archivo: Path, raiz: Path, titulo: str, nombre: str, documento: tuple[Path, str] | None = None,
                  copia: bool = False) -> tuple[Pagina, bool]:
        """Registra la página con un token nuevo. Si ya estaba abierta y su pestaña está viva (consultó hace menos de
        VIVA segundos), no hace falta otra pestaña: la viva se recargará con el token nuevo en su próxima consulta, y el
        viejo vale hasta que la pestaña use el nuevo (o MARGEN). Devuelve (página, reutilizada). Vale también abrir el
        archivo al que la pestaña viva ha pasado (tarea 531); y abrir el de antes no la devuelve a una versión más vieja.
        `documento`, qué documento es (documento_de); `copia`, si el archivo es una copia de fuera del repositorio."""
        clave = str(archivo)
        token = secrets.token_urlsafe(24)
        ahora = self.reloj()
        with self.cerrojo:
            def es_viva(p: Pagina | None) -> bool:
                return p is not None and p.visto is not None and ahora - p.visto < VIVA
            vieja = self.paginas.get(clave)
            if not es_viva(vieja):
                vieja = next((p for p in self.paginas.values() if p.archivo == archivo and es_viva(p)), vieja)
            viva = es_viva(vieja)
            pagina = Pagina(archivo, raiz, titulo, nombre, token)
            pagina.documento, pagina.copia = documento, raiz if copia else None
            if viva:
                clave = vieja.clave
                pagina.abierta, pagina.fotos, pagina.desde, pagina.enviado = vieja.abierta, vieja.fotos, vieja.desde, vieja.enviado
                if vieja.archivo != vieja.abierta and vieja.archivo.is_file():
                    pagina.archivo, pagina.raiz, pagina.relativa = vieja.archivo, vieja.raiz, vieja.relativa
                    pagina.copia, pagina.documento, pagina.nombre = vieja.copia, vieja.documento, vieja.nombre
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

    def seguir(self, pagina: Pagina) -> bool:
        """Si el documento de la página se ha regenerado en otra carpeta de trabajo, pasa a servir ese archivo, con su
        mismo token y su misma dirección. Una mirada cada CADA_MIRADA segundos, y de una en una."""
        ahora = self.reloj()
        if (pagina.documento is None or (pagina.mirado is not None and ahora - pagina.mirado < CADA_MIRADA)
                or not pagina.mirando.acquire(blocking=False)):
            return False
        try:
            pagina.mirado, en = ahora, time.time()
            nuevo = archivo_al_que_pasar(pagina)
            with self.cerrojo:
                pagina.mirado_en = en
                if not nuevo:
                    return False
                pagina.archivo, pagina.raiz = nuevo
                return True
        finally:
            pagina.mirando.release()

    def sirve(self, pagina: Pagina) -> tuple[Path, Path]:
        """El archivo y la raíz que sirve ahora, los dos del mismo momento."""
        with self.cerrojo:
            return pagina.archivo, pagina.raiz

    def registrar_aplicacion(self, destino: str, titulo: str, nombre: str) -> tuple[Pagina, bool]:
        """Registra una aplicación en marcha por su dirección (tarea 557): solo vale una, la última; la anterior, si era
        otra, deja de valer. La misma otra vez conserva su token y su numeración, porque el token no va en la dirección
        sino en /__sf/kit.js, que la pestaña abierta ya tiene. Devuelve (página, reutilizada: su pestaña está viva)."""
        ahora = self.reloj()
        with self.cerrojo:
            for clave, otra in list(self.paginas.items()):
                if otra.destino is not None and clave != destino:
                    del self.paginas[clave]
                    self.tokens.pop(otra.token, None)
            pagina = self.paginas.get(destino)
            if pagina:
                pagina.titulo, pagina.nombre = titulo, nombre
                return pagina, pagina.visto is not None and ahora - pagina.visto < VIVA
            pagina = Pagina(None, None, titulo, nombre, secrets.token_urlsafe(24), destino)
            self.paginas[destino] = pagina
            self.tokens[pagina.token] = destino
            return pagina, False

    def mudar_aplicacion(self, pagina: Pagina, destino: str) -> None:
        """La misma aplicación, con el servidor en otra dirección: conserva su token, sus avisos y sus comentarios."""
        with self.cerrojo:
            if self.paginas.get(pagina.clave) is pagina:
                del self.paginas[pagina.clave]
                self.acuses = {i: (destino if a == pagina.destino else a, e) for i, (a, e) in self.acuses.items()}
                pagina.destino = destino
                self.paginas[destino] = pagina
                self.tokens[pagina.token] = destino

    def aplicacion(self) -> Pagina | None:
        """La aplicación registrada, si hay una."""
        with self.cerrojo:
            return next((p for p in self.paginas.values() if p.destino is not None), None)

    def procedencia_de(self, pagina: Pagina, proyecto: str | None) -> dict:
        """De dónde salen la pantalla y la API de una aplicación (tarea 577): entre las carpetas de trabajo del repositorio
        del proyecto de la sesión. Una mirada cada CADA_PROCEDENCIA segundos, y de una en una."""
        with pagina.mirando:
            ahora = self.reloj()
            if pagina.procedencia is None or ahora - pagina.procedencia_en >= CADA_PROCEDENCIA:
                raiz = Path(proyecto) if proyecto else None
                # El proyecto puede ser una subcarpeta de su repositorio.
                git = next((g for g in map(carpeta_git, (raiz, *raiz.parents)) if g), None) if raiz else None
                carpetas = carpetas_de(git[1]) if git else []
                pagina.procedencia, pagina.hallada = procedencia(pagina.destino or '', carpetas or ([(raiz, None)] if raiz else []), pagina.hallada)
                pagina.procedencia_en = self.reloj()
            return pagina.procedencia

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
                clave = pagina.clave
                self.anteriores = {t: v for t, v in self.anteriores.items() if v[0] != clave}

    def instantanea(self) -> dict:
        """Lo que hace falta para que otro sf_proxy de esta sesión reconozca las páginas abiertas (tras un
        /reload-plugins, que mata a este): sus tokens, el último número de cada una y los acuses recientes."""
        with self.cerrojo:
            paginas = [{'archivo': str(p.archivo), 'raiz': str(p.raiz), 'titulo': p.titulo, 'nombre': p.nombre,
                        'token': p.token, 'ultimo': p.ultimo, 'abierta': str(p.abierta), 'desde': p.mirado_en,
                        'documento': [str(p.documento[0]), p.documento[1]] if p.documento else None,
                        'copia': str(p.copia) if p.copia else None} if p.destino is None else
                       {'aplicacion': p.destino, 'titulo': p.titulo, 'nombre': p.nombre, 'token': p.token,
                        'ultimo': p.ultimo, 'avisos': list(p.avisos), **({'previa': p.previa} if p.previa is not None else {})} for p in self.paginas.values()]
            acuses = {str(i): [a, e] for i, (a, e) in list(self.acuses.items())[-MAX_ACUSES:]}
            comentarios = {p: {r: {k: v for k, v in c.items() if k != 'paso'} for r, c in suyos.items()} for p, suyos in self.comentarios.items()}
            return {'paginas': paginas, 'acuses': acuses, 'comentarios': comentarios, 'siguiente': self.siguiente, 'siguiente_aviso': self.siguiente_aviso}

    def restaurar(self, datos: object) -> int:
        """Vuelve a registrar, con su mismo token, las páginas de una instantánea. Salta las que ya no existen o están
        mal formadas. Cuántas recupera."""
        if not isinstance(datos, dict):
            return 0
        recuperadas = 0
        for d in datos.get('paginas') or []:
            if isinstance(d, dict) and 'aplicacion' in d:
                recuperadas += self._restaurar_aplicacion(d)
                continue
            try:
                archivo, raiz = Path(d['archivo']), Path(d['raiz'])
                doc = d.get('documento')
                documento = (Path(doc[0]), doc[1]) if isinstance(doc, list) and len(doc) == 2 and all(isinstance(x, str) for x in doc) else None
                if not archivo.is_file() and documento:  # se borró su carpeta de trabajo mientras tanto: la principal
                    principal = carpetas_de(documento[0])[:1]
                    otro = en_carpeta(principal[0][0], documento[1]) if principal else None
                    otra = raiz_equivalente(otro, archivo.relative_to(raiz).as_posix(), principal[0][0]) if otro else None
                    if otro and otra:
                        archivo, raiz = otro, otra
                archivo, raiz = archivo.resolve(strict=True), raiz.resolve(strict=True)
                token = d['token']
                if not isinstance(token, str) or len(token) < 16 or not archivo.is_file():
                    continue
                pagina = Pagina(archivo, raiz, str(d.get('titulo') or archivo.name), str(d.get('nombre') or archivo.name), token)
                pagina.ultimo = d['ultimo'] if isinstance(d.get('ultimo'), int) else 0
                pagina.documento = documento
                if isinstance(d.get('abierta'), str):
                    pagina.abierta = Path(d['abierta'])
                if isinstance(d.get('copia'), str):
                    pagina.copia = Path(d['copia'])
                if isinstance(d.get('desde'), (int, float)):  # lo regenerado mientras no había sf_proxy también cuenta
                    pagina.desde = float(d['desde'])
            except (OSError, ValueError, KeyError, TypeError):
                continue
            with self.cerrojo:
                self.paginas[pagina.clave] = pagina
                self.tokens[token] = pagina.clave
            recuperadas += 1
        with self.cerrojo:
            for i, par in (datos.get('acuses') or {}).items():
                if str(i).isdigit() and isinstance(par, list) and len(par) == 2 and par[0] in self.paginas and par[1] in ACUSES:
                    self.acuses[int(i)] = (par[0], par[1])
            comentarios = datos.get('comentarios')
            for nombre, suyos in (comentarios.items() if isinstance(comentarios, dict) else ()):
                for ref, c in (suyos.items() if isinstance(suyos, dict) else ()):
                    if isinstance(c, dict) and c.get('estado') in ESTADOS_COMENTARIO and isinstance(c.get('t'), int):
                        self.comentarios.setdefault(nombre, {})[ref] = c
                        self.ultimo_t = max(self.ultimo_t, c['t'])
            for campo, atributo in (('siguiente', 'siguiente'), ('siguiente_aviso', 'siguiente_aviso')):
                if isinstance(datos.get(campo), int) and datos[campo] > getattr(self, atributo):
                    setattr(self, atributo, datos[campo])
        return recuperadas

    def _restaurar_aplicacion(self, d: dict) -> int:
        """La aplicación de una instantánea, con su mismo token, su numeración y sus avisos. 1 si la recupera."""
        destino = destino_de(d.get('aplicacion'))
        token = d.get('token')
        if not destino or not isinstance(token, str) or len(token) < 16:
            return 0
        pagina = Pagina(None, None, str(d.get('titulo') or destino), str(d.get('nombre') or destino), token, destino)
        pagina.ultimo = d['ultimo'] if isinstance(d.get('ultimo'), int) else 0
        pagina.previa = d['previa'] if isinstance(d.get('previa'), str) else None
        pagina.avisos.extend(a for a in (d.get('avisos') or []) if isinstance(a, dict) and isinstance(a.get('id'), int))
        with self.cerrojo:
            if any(p.destino is not None for p in self.paginas.values()):
                return 0  # solo vale una
            self.paginas[destino] = pagina
            self.tokens[token] = destino
        return 1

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
            pagina.enviado = ahora
            pagina.recientes.append(ahora)
            self.recientes.append(ahora)
            id_ = self.siguiente
            self.siguiente += 1
            self.acuses[id_] = (pagina.clave, 'enviada')
            return id_

    def _cambiar(self, pagina: Pagina, ref: str, previo: dict, **cambios) -> None:
        """Deja el comentario `ref` como `previo` con esos cambios (None quita el dato) y su «t» nuevo. Con el cerrojo tomado."""
        self.ultimo_t = max(int(time.time() * 1000), self.ultimo_t + 1)
        suyos = self.comentarios.setdefault(pagina.nombre, {})
        suyos[ref] = {c: v for c, v in {**previo, **cambios, 't': self.ultimo_t}.items() if v is not None}
        if len(suyos) > MAX_COMENTARIOS:
            del suyos[min(suyos, key=lambda r: suyos[r]['t'])]

    def anotar(self, pagina: Pagina, ref: str, id_: int) -> None:
        """Un comentario recién llegado: empieza de cero, aunque otro navegador ya usara esa referencia."""
        with self.cerrojo:
            self._cambiar(pagina, ref, {}, estado='anotado', id=id_, enviado=int(time.time() * 1000))

    def _comentario_de(self, pagina: Pagina, id_: int | None) -> str | None:
        """A qué comentario va un aviso sin referencia: el de su petición o, como hace la página, el último sin
        contestar y, si no hay, el último en curso. Con el cerrojo tomado."""
        suyos = self.comentarios.get(pagina.nombre, {})
        for vale in (lambda c: id_ is not None and c.get('id') == id_, lambda c: c['estado'] == 'anotado',
                     lambda c: c['estado'] == 'en-curso'):
            refs = [r for r, c in suyos.items() if vale(c)]
            if refs:
                return max(refs, key=lambda r: suyos[r].get('enviado', 0))
        return None

    def ensena(self, pagina: Pagina, version: str | None) -> bool:
        """La pestaña enseña esa versión (version_de): de lo que está en curso, enviado antes de escribirse, queda resuelto lo que
        la cita (a ella o a una anterior); lo demás, marcado con «otra». Una copia temporal no cuenta: se escribe al
        abrirla, no al regenerar. Si ha cambiado algo."""
        m = VERSION.fullmatch(version or '')
        with self.cerrojo:
            if not m or es_copia(pagina):
                return False
            escrita, cambia = int(m[1]), False
            for ref, c in list(self.comentarios.get(pagina.nombre, {}).items()):
                if c['estado'] != 'en-curso' or escrita <= c.get('enviado', 0) * 1_000_000:
                    continue
                cita = VERSION.fullmatch(str(c.get('cita', '')))
                if cita and escrita >= int(cita[1]):
                    self._cambiar(pagina, ref, c, estado='resuelto', **SIN_CURSO)
                elif cita or c.get('otra'):
                    continue
                else:
                    self._cambiar(pagina, ref, c, otra=True)
                cambia = True
            return cambia

    def _responder(self, pagina: Pagina, ref: str, texto: str, estado: str | None, estimacion: list[int] | None = None) -> None:
        """Un aviso de Claude a ese comentario. Sin estado y en curso, es la cita de la versión que tiene ahora el documento: se
        resuelve al enseñarla. Otro en-curso sin estimación conserva la que había, con su hora. Con el cerrojo tomado."""
        previo = self.comentarios.get(pagina.nombre, {}).get(ref, {})
        if not estado and previo.get('estado') == 'en-curso':
            cita = {}  # una aplicación no tiene versiones
            if pagina.archivo is not None:  # sin versión que citar, la próxima
                cita = {'cita': (not es_copia(pagina) and version_de(pagina.archivo)) or '0-0', 'otra': None, 'paso': None}
            self._cambiar(pagina, ref, previo, respuesta=texto, **cita)
        elif estado == 'en-curso':
            reloj = {}
            if estimacion or previo.get('estado') != 'en-curso':
                reloj = {'desde': int(time.time() * 1000), 'estimacion': estimacion}
            self._cambiar(pagina, ref, previo, respuesta=texto, estado=estado, cita=None, otra=None, **reloj)
        else:
            self._cambiar(pagina, ref, previo, respuesta=texto, estado='resuelto', **SIN_CURSO)

    def poner_paso(self, nombre: str, ref: str, paso: str | None) -> bool:
        """En qué anda el subagente que atiende ese comentario (None lo quita). Solo en curso y sin versión que lo cite."""
        with self.cerrojo:
            pagina = next((p for p in self.paginas.values() if p.nombre == nombre), None)
            previo = self.comentarios.get(nombre, {}).get(ref)
            if not pagina or not previo or previo['estado'] != 'en-curso' or previo.get('cita'):
                return False
            if previo.get('paso') != paso:
                self._cambiar(pagina, ref, previo, paso=paso)
            return True

    def sin_citar(self, archivo: Path) -> list[str]:
        """Los comentarios en curso de la página de ese archivo que ninguna versión cita, por orden de llegada."""
        documento = documento_de(archivo)
        with self.cerrojo:
            suyos = {r: c for p in self.destinataria(archivo, documento) for r, c in self.comentarios.get(p.nombre, {}).items()}
        return sorted((r for r, c in suyos.items() if c['estado'] == 'en-curso' and not c.get('cita')), key=lambda r: suyos[r].get('enviado', 0))

    def comentarios_de(self, pagina: Pagina) -> dict:
        """{'comentarios': el estado de cada uno}, o nada si la página no tiene: para window.SF y /sf/estado."""
        with self.cerrojo:
            suyos = {r: dict(c) for r, c in self.comentarios.get(pagina.nombre, {}).items()}
            for c in suyos.values():
                if c['estado'] == 'anotado' and c.get('id') in self.acuses:
                    c['acuse'] = self.acuses[c['id']][1]
        return {'comentarios': suyos} if suyos else {}

    def acusar(self, id_: int, estado: str) -> bool:
        with self.cerrojo:
            if id_ not in self.acuses:
                return False
            self.acuses[id_] = (self.acuses[id_][0], estado)
            return True

    def acuses_de(self, pagina: Pagina) -> dict[str, str]:
        with self.cerrojo:
            return {str(i): e for i, (p, e) in self.acuses.items() if p == pagina.clave}

    def destinataria(self, ruta: Path | str, documento: tuple[Path, str] | None) -> list[Pagina]:
        """La página a la que va un aviso por ruta (con el cerrojo tomado): vale la del archivo con el que se abrió, la del
        que sirve ahora y la del mismo documento en cualquier carpeta de trabajo. Si hay varias pestañas del documento, la
        que sigue abierta y envió algo la última: es la que espera respuesta."""
        otra = self.paginas.get(str(ruta))
        if otra and otra.destino is not None:
            return [otra]
        clave, ahora = _clave_ruta(ruta), self.reloj()
        suyas = []
        for p in self.paginas.values():
            if p.destino is not None:
                continue
            exacta = clave in (_clave_ruta(p.abierta), _clave_ruta(p.archivo))
            if exacta or clave in p.fotos or mismo_documento(p.documento, documento):
                suyas.append(((p.visto is not None and ahora - p.visto < ATENTA, p.enviado, p.ultimo > 0, exacta, p.visto or 0.0), p))
        return [max(suyas, key=lambda x: x[0])[1]] if suyas else []

    def avisar(self, texto: str, id_: int | None = None, archivo: Path | str | None = None, para: str | None = None,
               ref: str | None = None, estado: str | None = None, estimacion: list[int] | None = None) -> int:
        """Apunta un aviso para la página de la petición id_, o para la del archivo o la aplicación (su ruta real o su
        dirección; sin ninguno, para todas). Cuántas páginas lo reciben. SinReferencia si va a un comentario, no dice a
        cuál y hay varios abiertos con alguno en curso: adivinarlo resolvería el que no es."""
        documento = documento_de(archivo) if isinstance(archivo, Path) else None
        with self.cerrojo:
            if archivo is not None:
                paginas = self.destinataria(archivo, documento)
            elif id_ is not None:
                destino = self.acuses.get(id_)
                paginas = [self.paginas[destino[0]]] if destino and destino[0] in self.paginas else []
            else:
                paginas = list(self.paginas.values())
            for pagina in paginas if para == 'comentario' and not ref and id_ is None else ():
                abiertos = {r: c['estado'] for r, c in self.comentarios.get(pagina.nombre, {}).items() if c['estado'] != 'resuelto'}
                if len(abiertos) > 1 and 'en-curso' in abiertos.values():
                    raise SinReferencia(f'hay varios comentarios abiertos ({", ".join(abiertos)}): di a cuál va con «ref»')
            for pagina in paginas:
                aviso = {'id': self.siguiente_aviso, 'texto': texto}
                if para:
                    aviso['para'] = para   # a qué herramienta de la página va: comentario o respuestas
                suya = ref or (self._comentario_de(pagina, id_) if para == 'comentario' else None)
                if suya:
                    aviso['ref'] = suya    # y, para un comentario, cuál (su ref)
                if suya and para == 'comentario':
                    self._responder(pagina, suya, texto, estado, estimacion)
                if estado:
                    aviso['estado'] = estado   # en-curso: el comentario pide un cambio que viene; resuelto, por omisión
                pagina.avisos.append(aviso)
                self.siguiente_aviso += 1
            return len(paginas)

    def estado_de(self, pagina: Pagina) -> dict:
        acuses, comentarios = self.acuses_de(pagina), self.comentarios_de(pagina)
        with self.cerrojo:
            avisos = list(pagina.avisos)
        if pagina.archivo is None:  # una aplicación: sin versión, la pone al día Vite (tarea 557)
            return {'acuses': acuses, 'avisos': avisos, **comentarios}
        version = version_de(pagina.archivo)
        # Sin archivo (se descartó la tarea y el documento no existe en develop, o se borró): la página lo dice (tarea 524).
        return {'acuses': acuses, 'avisos': avisos, 'version': version, **comentarios, **({} if version else {'sinDocumento': True})}


def es_copia(pagina: Pagina) -> bool:
    """Si lo que sirve ahora es la copia temporal con la que se abrió."""
    return pagina.copia is not None and pagina.raiz == pagina.copia


class SinReferencia(ValueError):
    """Un aviso a un comentario que no dice a cuál, y no se puede saber."""


def estimacion_de(valor: object) -> list[int] | None:
    """Los minutos de una estimación, [desde, hasta]: «2» es [2, 2] y «5-10», [5, 10]. None si no se entiende."""
    m = ESTIMACION.fullmatch(valor.strip()) if isinstance(valor, str) else None
    if not m:
        return None
    desde = int(m[1])
    hasta = int(m[2] or desde)
    return [desde, hasta] if 1 <= desde <= hasta <= MAX_ESTIMACION else None


def ref_de(cuerpo: str) -> str | None:
    """La referencia («c3») del comentario que lleva el cuerpo de una petición, o None: los kits antiguos no la mandan."""
    try:
        datos = json.loads(cuerpo)
    except (ValueError, RecursionError):
        return None
    ref = datos.get('ref') if isinstance(datos, dict) else None
    return ref if isinstance(ref, str) and 0 < len(ref) <= MAX_REF else None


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


# ── Una aplicación en marcha (tarea 557, decisión 537): sf_proxy la reenvía desde la raíz de su puerto y le mete el kit ──
# Solo destinos de esta máquina; la aplicación ve su propio Host, las redirecciones vuelven a sf_proxy, el HTML se pide
# sin comprimir y lleva <script src="/__sf/kit.js">, y el websocket de la recarga en caliente pasa por un túnel.
KIT_APLICACION = Path(__file__).resolve().parent / 'kit_aplicacion' / 'kit.js'
ETIQUETA_KIT = '<script src="/__sf/kit.js"></script>'
HTML_SIN_CABEZA = re.compile(r'<html\b[^>]*>|<!doctype[^>]*>', re.I)
CHARSET = re.compile(r'charset=["\']?([\w.:-]+)', re.I)


def destino_de(url: object) -> str | None:
    """El origen de una aplicación de esta máquina (http o https, localhost, 127.0.0.1 o ::1), o None."""
    if not isinstance(url, str) or not url.strip():
        return None
    try:
        p = urllib.parse.urlsplit(url.strip())
        puerto = p.port
    except ValueError:
        return None
    host = (p.hostname or '').lower()
    if p.scheme not in ('http', 'https') or host not in LOCALES or p.username or p.password:
        return None
    return f'{p.scheme}://{f"[{host}]" if ":" in host else host}' + (f':{puerto}' if puerto else '')


def con_kit_aplicacion(cuerpo: bytes, tipo: str) -> bytes:
    """El HTML de la aplicación con <script src="/__sf/kit.js"> al principio de <head>: síncrono, así window.SF ya
    está antes que los módulos de la aplicación. Si ya lo lleva o no se puede leer, tal cual."""
    m = CHARSET.search(tipo or '')
    codigo = m.group(1) if m else 'utf-8'
    try:
        texto = cuerpo.decode(codigo, 'surrogateescape')
    except (LookupError, UnicodeDecodeError):
        return cuerpo
    if ETIQUETA_KIT in texto:
        return cuerpo
    m = CABEZA.search(texto) or HTML_SIN_CABEZA.search(texto)
    texto = texto[:m.end()] + ETIQUETA_KIT + texto[m.end():] if m else ETIQUETA_KIT + texto
    try:
        return texto.encode(codigo, 'surrogateescape')
    except (LookupError, UnicodeEncodeError):
        return cuerpo


def pagina_de_espera(mensaje: str, fallo: bool) -> str:
    return ('<!doctype html><html lang="es"><head><meta charset="utf-8"><meta http-equiv="refresh" content="2"><title>Web en caliente</title>'
            '<style>body{font:16px/1.5 system-ui,sans-serif;max-width:42rem;margin:15vh auto;padding:0 1.5rem;color:#1c1c24;background:#fff}'
            'h1{font-size:1.2rem}p{overflow-wrap:anywhere}@media(prefers-color-scheme:dark){body{color:#f4f4f6;background:#1c1c24}}</style></head>'
            f'<body><h1>{"La web en caliente no está lista" if fallo else "Preparando la web en caliente"}</h1>'
            f'<p role="status">{html.escape(mensaje)}</p><p>Esta página se pone sola en cuanto lo esté.</p></body></html>')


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
                 reloj: Callable[[], float] = time.monotonic, esperar: float = 0.0, movil: dict | None = None):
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
        junto = registro.archivo.parent / 'movil' if registro.archivo else None
        self.previa: Gestor | None = None
        self.movil = Movil(**{'carpeta': junto, **(movil or {})}, proyecto=registro.proyecto, reloj=reloj, apuntar=registro.apuntar)

    def server_close(self) -> None:
        if hasattr(self, 'movil'):  # si no llegó a escuchar, aún no la hay
            self.movil.acabar()
            # Solo al cerrar la sesión (parar, del mod) se para Vite; si el mod se ha ido sin decirlo (/reload-plugins), el sf_proxy
            # siguiente lo encuentra en marcha, y si no llega ninguno lo para su vigilante.
            self.soltar_previa(self.del_todo)
        super().server_close()

    # ── La web en caliente con todo lo que está en curso (tarea 598, previsualizacion.py) ──
    del_todo = False

    def soltar_previa(self, con_vite: bool = True) -> None:
        previa, self.previa = self.previa, None
        if previa:
            previa.parar(con_vite)

    def poner_previa(self, carpeta: str | None) -> Gestor:
        """La previsualización del proyecto, en marcha. Lanza SinPrevisualizacion si no se puede."""
        if self.previa and carpeta is None:
            self.previa.reintentar()
            return self.previa
        nueva = Gestor(self.registro.proyecto, carpeta, self.al_cambiar_previa, self.al_servir_previa, self.alguien_mira)
        if self.previa and self.previa.aplicacion == nueva.aplicacion:
            self.previa.reintentar()
            return self.previa
        self.soltar_previa()
        self.previa = nueva
        return nueva

    def de_la_previa(self) -> Pagina | None:
        pagina = self.estado.aplicacion()
        return pagina if pagina and pagina.previa is not None else None

    def al_cambiar_previa(self, resumen: dict) -> None:
        self.salida({'tipo': 'previsualizacion', 'previsualizacion': resumen})

    def al_servir_previa(self, direccion: str) -> None:
        pagina = self.de_la_previa()
        if pagina:
            self.estado.mudar_aplicacion(pagina, direccion)
            self.salida({'tipo': 'paginas', **self.estado.instantanea()})

    def alguien_mira(self) -> bool:
        pagina = self.de_la_previa()
        return pagina is not None and pagina.visto is not None and self.estado.reloj() - pagina.visto < ATENTA

    def recuperar_previa(self) -> None:
        """Tras recargar los plugins, la web en caliente que estaba abierta sigue."""
        pagina = self.de_la_previa()
        if not pagina:
            return
        try:
            previa = self.poner_previa(pagina.previa or '.')
        except SinPrevisualizacion:
            return
        if previa.direccion != pagina.destino:
            self.estado.mudar_aplicacion(pagina, previa.direccion)
        previa.empezar()

    def parar(self) -> None:
        threading.Thread(target=self.shutdown, daemon=True).start()


class Atender(Reenvio):
    server: Servidor
    server_version = 'sf_proxy'
    sys_version = ''

    @property
    def origen(self) -> str:
        return self.server.origen

    def html(self, datos: bytes, tipo: str) -> bytes:
        return con_kit_aplicacion(datos, tipo)

    def no_responde(self, destino: str, err: Exception) -> None:
        previa = self.server.previa
        if not previa or previa.direccion != destino or 'text/html' not in (self.headers.get('Accept') or ''):
            return super().no_responde(destino, err)
        self.esperando(previa)

    def esperando(self, previa: Gestor) -> None:
        """Mientras la web en caliente no está lista: qué se está haciendo, y se vuelve a pedir sola."""
        self.close_connection = True
        self.responder(503, pagina_de_espera(previa.mensaje or 'Arrancando Vite…', previa.estado == 'error').encode('utf-8'), 'text/html; charset=utf-8')

    def end_headers(self):
        if self.reenviando:  # lo de la aplicación va con sus cabeceras, tal cual
            return super().end_headers()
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
        # Tras un error, la conexión se cierra: lo que quede del cuerpo no se toma por otra petición. Antes se vacía el
        # cuerpo (con tope): cerrar con datos sin leer corta la conexión y la página no vería la respuesta.
        self.vaciar_cuerpo()
        self.close_connection = True
        self.enviar_json(codigo, {'error': mensaje, **mas})

    def atender(self) -> None:
        s = self.server
        self.leido = False
        self.reenviando = False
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
        # Con una aplicación registrada, lo que no es de sf_proxy va a ella: /sf/, /__sf/ y, con X-SF-Token, /api/.
        aplicacion = s.estado.aplicacion()
        es_api = camino == '/api' or camino.startswith('/api/')
        if aplicacion and not (camino.startswith(('/sf/', '/__sf/')) or (es_api and self.headers.get('X-SF-Token') is not None)):
            if (aplicacion.previa is not None and s.previa and s.previa.estado in ('preparando', 'instalando', 'arrancando')
                    and self.command == 'GET' and 'text/html' in (self.headers.get('Accept') or '')):
                return self.esperando(s.previa)
            return self.reenviar(aplicacion.destino)
        if sitio not in (None, 'same-origin'):
            return self.error(403, 'Origen ajeno.')
        if camino == '/__sf/kit.js':
            return self.kit(aplicacion)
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
            if pagina.previa is not None and s.previa and not s.alguien_mira():
                s.previa.despertar.set()  # alguien vuelve a mirarla: al día ya
            s.estado.visto(pagina, con_el_nuevo=recargar is None)
            if s.estado.seguir(pagina):
                s.registro.apuntar(tipo='cambia-de-archivo', pagina=pagina.titulo, ruta=pagina.nombre, archivo=str(pagina.archivo))
                s.salida({'tipo': 'paginas', **s.estado.instantanea()})
            if s.estado.ensena(pagina, self.headers.get('X-SF-Version')):
                s.salida({'tipo': 'paginas', **s.estado.instantanea()})
            datos = s.estado.estado_de(pagina)
            if recargar:
                datos['recargar'] = recargar  # la pestaña navega a la dirección con el token nuevo (decisión 462)
            return self.enviar_json(200, datos)
        if camino == '/sf/procedencia':
            if self.command != 'GET':
                return self.error(405, 'Solo GET.')
            if not pagina:
                return self.error(401, MENSAJE_TOKEN, motivo='token')
            if pagina.destino is None:
                return self.error(404, 'Solo de una aplicación.')
            if pagina.previa is not None and s.previa:
                previa = s.previa.resumen()
                return self.enviar_json(200, {'api': api_de(s.previa.web), 'pantalla': {
                    'carpeta': previa['carpeta'], 'rama': '', 'commit': '', 'tarea': None, 'git': True, 'previsualizacion': previa}})
            return self.enviar_json(200, s.estado.procedencia_de(pagina, s.registro.proyecto))
        if camino == '/sf/de-quien':
            if self.command != 'GET':
                return self.error(405, 'Solo GET.')
            if not pagina:
                return self.error(401, MENSAJE_TOKEN, motivo='token')
            if pagina.previa is None or not s.previa:
                return self.error(404, 'Solo de la web en caliente.')
            pedido = dict(urllib.parse.parse_qsl(partes.query))
            linea = pedido.get('linea', '0')
            if not pedido.get('archivo') or not re.fullmatch(r'\d{1,7}', linea):
                return self.error(400, 'Hacen falta «archivo» y, si se sabe, «linea».')
            return self.enviar_json(200, {'tarea': s.previa.de_quien(pedido['archivo'], int(linea))})
        if camino == '/sf/movil':
            return self.movil(pagina, origen)
        if es_api:
            return self.peticion(pagina, camino, origen)
        self.error(404, 'No existe.')

    def movil(self, pagina: Pagina | None, origen: str | None) -> None:
        """/sf/movil: ver, encender y apagar la entrada para el móvil (tarea 578). Solo desde este equipo, con el token."""
        s = self.server
        if self.command not in ('GET', 'POST'):
            return self.error(405, 'Solo GET o POST.')
        if self.client_address[0] != '127.0.0.1' or (self.command == 'POST' and origen is None):
            return self.error(403, 'Origen ajeno.')
        if not pagina:
            return self.error(401, MENSAJE_TOKEN, motivo='token')
        if pagina.destino is None:
            return self.error(404, 'Solo de una aplicación.')
        if self.command == 'GET':
            return self.enviar_json(200, s.movil.estado())
        cuerpo = self.leer_cuerpo()
        if cuerpo is None:
            return
        try:
            datos = json.loads(cuerpo)
        except ValueError:
            datos = None
        if not isinstance(datos, dict) or not isinstance(datos.get('encender'), bool):
            return self.error(400, 'Hace falta «encender», true o false.')
        if not datos['encender']:
            return self.enviar_json(200, s.movil.apagar())
        try:
            self.enviar_json(200, s.movil.encender(pagina.destino, datos.get('ruta'), s.puerto + 1))
        except NoSePuede as err:
            self.error(503, str(err))

    def kit(self, aplicacion: Pagina | None) -> None:
        """/__sf/kit.js: window.SF de la aplicación registrada y, detrás, kit_documentos/comentarios.js (su núcleo de envío) y el kit de
        aplicación (kit_aplicacion/kit.js)."""
        if self.command not in ('GET', 'HEAD'):
            return self.error(405, 'Solo GET.')
        if not aplicacion:
            return self.error(404, 'No hay ninguna aplicación registrada.')
        datos = {'token': aplicacion.token, 'pagina': aplicacion.titulo, 'ruta': aplicacion.nombre,
                 'aplicacion': aplicacion.destino, 'api': '/api/', 'acuses': '/sf/acuses', 'estado': '/sf/estado',
                 'procedencia': '/sf/procedencia', **({'deQuien': '/sf/de-quien'} if aplicacion.previa is not None else {}), 'movil': '/sf/movil', 'ultimo': aplicacion.ultimo,
                 **self.server.estado.comentarios_de(aplicacion)}
        js = json.dumps(datos, ensure_ascii=True).replace('</', '<\\/')
        try:  # el núcleo de comentarios de los documentos (en una aplicación no pinta nada) y el kit de aplicación
            cuerpo = (KIT / 'comentarios.js').read_text(encoding='utf-8') + '\n' + KIT_APLICACION.read_text(encoding='utf-8')
        except OSError:
            cuerpo = ''
        self.responder(200, f'window.SF=Object.freeze({js});\n{cuerpo}'.encode('utf-8'), 'text/javascript; charset=utf-8')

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
            aplicacion = datos.get('aplicacion')
            destino = destino_de(aplicacion) if aplicacion is not None else None
            if aplicacion is not None and (not destino or archivo is not None):
                return self.error(400, 'El aviso va a una aplicación por su dirección (http://localhost:<puerto>) o a un archivo, no a los dos.')
            if (not isinstance(texto, str) or not texto.strip() or (id_ is not None and not isinstance(id_, int))
                    or (archivo is not None and (not isinstance(archivo, str) or not archivo))):
                return self.error(400, 'Hace falta el texto del aviso (y, si va a una página, el id de su petición o su archivo).')
            if para is not None and para not in PARAS:
                return self.error(400, 'El destino del aviso («para») es comentario o respuestas.')
            if ref and para is None:
                para = 'comentario'  # la referencia es siempre la de un comentario
            if ref is not None and (not isinstance(ref, str) or len(ref) > MAX_REF):
                return self.error(400, 'La referencia del aviso («ref») es un texto corto.')
            if estado is not None and estado not in ESTADOS_AVISO:
                return self.error(400, 'El estado del aviso es en-curso o resuelto.')
            estimacion = estimacion_de(datos['estimacion']) if datos.get('estimacion') is not None else None
            if datos.get('estimacion') is not None and (not estimacion or estado != 'en-curso' or para != 'comentario'):
                return self.error(400, f'La estimación son los minutos que tardará un comentario en-curso, «2» o «5-10» (hasta {MAX_ESTIMACION}).')
            texto = texto.strip()[:MAX_AVISO]
            # El archivo, resuelto como al registrarlo: la página se conoce por su ruta real.
            ruta = destino or (Path(archivo).resolve() if archivo else None)
            try:
                paginas = s.estado.avisar(texto, id_, ruta, para, ref or None, estado, estimacion)
            except SinReferencia as err:
                return self.error(409, str(err))
            s.registro.apuntar(tipo='aviso', texto=texto, id=id_, archivo=archivo, aplicacion=destino, para=para, ref=ref, estado=estado, estimacion=estimacion, paginas=paginas)
            # En la instantánea viajan los avisos de la aplicación y el estado de los comentarios.
            if paginas and (para == 'comentario' or s.estado.aplicacion()):
                s.salida({'tipo': 'paginas', **s.estado.instantanea()})
            sin_citar = s.estado.sin_citar(ruta) if paginas and para == 'comentario' and not estado and ruta and not destino else []
            return self.enviar_json(200, {'paginas': paginas, **({'sinCitar': sin_citar} if sin_citar else {})})
        if orden == 'paso':
            nombre, ref, paso = datos.get('pagina'), datos.get('ref'), datos.get('paso')
            if not isinstance(nombre, str) or not isinstance(ref, str) or (paso is not None and paso not in PASOS):
                return self.error(400, f'Hace falta la página, la referencia y un paso de {", ".join(PASOS)} (o null).')
            return self.enviar_json(200, {'puesto': s.estado.poner_paso(nombre, ref, paso)})
        if orden == 'parar':
            s.del_todo = True
            if s.previa:
                s.previa.despedir()
            self.enviar_json(200, {'parado': True})
            s.salida({'tipo': 'parado'})
            s.parar()
            return
        self.error(404, 'No existe.')

    def registrar_aplicacion(self, datos: dict) -> None:
        """Registra una aplicación en marcha por su dirección (tarea 557): «aplicacion», su dirección en esta máquina;
        «nombre», cómo se llama en el chat (por omisión, la dirección). Devuelve la dirección de sf_proxy con la ruta
        pedida."""
        s = self.server
        url = datos.get('aplicacion')
        destino = destino_de(url)
        if not destino:
            return self.error(400, 'La aplicación se registra por su dirección en esta máquina: http(s)://localhost:<puerto> (o 127.0.0.1, o [::1]).')
        extremo = extremo_de(destino)
        if extremo and extremo[0] == 'http' and extremo[2] == s.puerto:
            return self.error(400, 'Esa dirección es la de sf_proxy, no la de la aplicación.')
        if s.previa and s.previa.direccion != destino:
            s.soltar_previa()  # solo vale una aplicación
            s.salida({'tipo': 'previsualizacion', 'previsualizacion': None})
        self.poner_aplicacion(datos, url, destino)

    def registrar_previsualizacion(self, datos: dict) -> None:
        """Registra la web en caliente del proyecto (tarea 598): empieza a prepararse y se contesta sin esperarla."""
        s = self.server
        if datos.get('carpeta') is not None and not isinstance(datos['carpeta'], str):
            return self.error(400, '«carpeta» es la de la aplicación, dentro del proyecto.')
        try:
            previa = s.poner_previa(datos.get('carpeta'))
        except SinPrevisualizacion as err:
            return self.error(400, str(err))
        self.poner_aplicacion(datos, previa.direccion, previa.direccion, previa)
        if not previa.hilo:
            previa.empezar()

    def poner_aplicacion(self, datos: dict, url: str, destino: str, previa: Gestor | None = None) -> None:
        s = self.server
        nombre = datos.get('nombre') if isinstance(datos.get('nombre'), str) and datos['nombre'].strip() else destino
        pagina, reutilizada = s.estado.registrar_aplicacion(destino, nombre.strip(), destino)
        if previa:
            pagina.previa = previa.aplicacion
        if s.movil.entrada is not None and s.movil.entrada.destino != destino:
            s.movil.apagar('Se ha apagado al abrir otra aplicación.')
        p = urllib.parse.urlsplit(url.strip())
        direccion = s.origen + (p.path or '/') + (f'?{p.query}' if p.query else '')
        s.registro.apuntar(tipo='registrada', pagina=pagina.titulo, aplicacion=destino)
        s.salida({'tipo': 'paginas', **s.estado.instantanea()})
        self.enviar_json(200, {'url': direccion, 'token': pagina.token, 'reutilizada': reutilizada, 'aplicacion': destino,
                               **({'previsualizacion': previa.resumen()} if previa else {})})

    def registrar(self, datos: dict) -> None:
        s = self.server
        if 'aplicacion' in datos:
            return self.registrar_aplicacion(datos)
        if datos.get('previsualizacion') is True:
            return self.registrar_previsualizacion(datos)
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
        # Qué documento es, para seguirlo si se regenera en otra carpeta de trabajo; el de una copia de fuera lo dice el mod
        # o se busca en el proyecto.
        documento, copia = documento_de(ruta), False
        if documento is None and RESPALDO not in ruta.parts:
            del_mod = datos.get('documento')
            documento = (documento_de(Path(del_mod).resolve()) if isinstance(del_mod, str) and del_mod
                         else buscar_en_proyecto(ruta, s.registro.proyecto))
            copia = documento is not None
        pagina, reutilizada = s.estado.registrar(ruta, raiz, titulo or titulo_de(ruta), nombre, documento, copia)
        s.estado.seguir(pagina)  # la primera mirada: lo que ya hay en cada carpeta no es una regeneración
        url = f'{s.origen}/p/{pagina.token}/{urllib.parse.quote(pagina.relativa)}'
        s.registro.apuntar(tipo='registrada', pagina=pagina.titulo, ruta=pagina.nombre)
        s.salida({'tipo': 'paginas', **s.estado.instantanea()})
        try:
            anadidas = piezas_que_faltan(ruta.read_text(encoding='utf-8', errors='replace'))
        except OSError:
            anadidas = []
        self.enviar_json(200, {'url': url, 'token': pagina.token, 'reutilizada': reutilizada,
                               'kitAnadido': [p for p in anadidas if p.endswith('.js')],
                               **({'ensena': str(pagina.archivo)} if pagina.archivo != ruta else {})})

    def servir(self, resto: str) -> None:
        if self.command not in ('GET', 'HEAD'):
            return self.error(405, 'Solo GET.')
        token, _, relativa = resto.partition('/')
        pagina = self.server.estado.pagina(token)
        if not pagina:
            return self.error(401, MENSAJE_TOKEN, motivo='token')
        relativa = urllib.parse.unquote(relativa)
        de_la_pagina, raiz = self.server.estado.sirve(pagina)
        if relativa == pagina.relativa:
            version = version_de(de_la_pagina)  # antes de leerla: si cambia entre medias, la página lo verá
            try:
                contenido = de_la_pagina.read_text(encoding='utf-8')
            except OSError:
                return self.error(404, 'La página ya no está: se descartó su tarea o se borró el documento.')
            datos = {'token': pagina.token, 'pagina': pagina.titulo, 'ruta': pagina.nombre, 'api': '/api/',
                     'acuses': '/sf/acuses', 'estado': '/sf/estado', 'ultimo': pagina.ultimo,
                     'version': version, **self.server.estado.comentarios_de(pagina)}
            fuente = de_la_pagina.with_suffix('.md').name if de_la_pagina.with_suffix('.md').is_file() else ''
            contenido = con_kit(contenido, pagina.titulo, fuente)
            return self.responder(200, con_sf(contenido, datos).encode('utf-8'), 'text/html; charset=utf-8')
        segmentos = relativa.split('/')
        if any(x in ('', '.', '..') or x.startswith('.') for x in segmentos):
            return self.error(404, 'No existe.')
        try:
            archivo = (raiz / relativa).resolve(strict=True)
            archivo.relative_to(raiz)
            # Una copia temporal que ha pasado al proyecto no abre la carpeta del proyecto: solo lo que la copia tenía o lo
            # que el documento nombra.
            if pagina.copia and raiz != pagina.copia and not (pagina.copia / relativa).is_file():
                texto = urllib.parse.unquote(de_la_pagina.read_text(encoding='utf-8', errors='replace'))
                if not re.search(r'[\s"\'(/]' + re.escape(segmentos[-1]) + r'[\s"\')?#]', texto):
                    return self.error(404, 'No existe.')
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
        ref = ref_de(texto) if camino == CAMINO_COMENTARIOS and not isinstance(aceptada, tuple) else None
        if ref:
            s.estado.anotar(pagina, ref, aceptada)
        if isinstance(aceptada, tuple):
            s.registro.apuntar(tipo='rechazada', codigo=aceptada[0], **base)
            return self.error(aceptada[0], aceptada[1], ultimo=pagina.ultimo)
        s.registro.apuntar(tipo='peticion', id=aceptada, cuerpo=texto[:MAX_CUERPO_REGISTRO], **base)
        if pagina.destino is not None:  # de una aplicación: el mod la nombra por su proyecto y su dirección (decisión 580)
            base['aplicacion'] = pagina.destino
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
    movil = config.get('movil') if isinstance(config.get('movil'), dict) else {}
    movil = {k: t(movil[k]) for k, t in (('direccion', str), ('carpeta', Path)) if isinstance(movil.get(k), str)}
    previas = config.get('paginas') if isinstance(config.get('paginas'), dict) else None
    servidor = Servidor(puerto if 0 <= puerto < 65536 else 0, salida, registro, esperar=ESPERA_PUERTO if (previas or config.get('esperar')) else 0.0, movil=movil)
    recuperadas = servidor.estado.restaurar(previas) if previas else 0
    if servidor.puerto_pedido:
        print(f'el puerto {servidor.puerto_pedido} no se ha podido tomar; escucha en el {servidor.puerto}: las páginas ya abiertas no reconectarán', file=sys.stderr, flush=True)
    salida({'tipo': 'listo', 'puerto': servidor.puerto, 'clave': servidor.clave, 'recuperadas': recuperadas})
    registro.apuntar(tipo='listo', puerto=servidor.puerto, recuperadas=recuperadas)
    threading.Thread(target=latir, args=(servidor,), daemon=True).start()
    servidor.recuperar_previa()
    try:
        servidor.serve_forever()
    finally:
        servidor.server_close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
