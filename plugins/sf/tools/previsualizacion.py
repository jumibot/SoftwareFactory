"""La web en caliente de un proyecto, siempre con todo lo que está en curso y en la misma dirección (tarea 598, decisión 609).

Una carpeta de trabajo propia, «<proyecto>-previsualizacion», junto a la del proyecto, tiene la mezcla de develop y las
tareas en curso que tocan la web (mezcla.py), y Vite corre siempre ahí. Lo lleva el sf_proxy de la sesión (Gestor, un hilo):
mira cada segundo las ramas, la cola y la carpeta de la tarea de retoques y, si algo cambia, escribe solo los archivos
distintos, y Vite los pone en caliente. Activar rama, A observación y Cerrar no la tocan.

- Sirve a cualquier proyecto con un package.json cuyo guion «dev» arranque Vite; no hay nada que configurar. La orden es ese
  guion (decisión 533), con el gestor de paquetes de su archivo de bloqueo.
- Instala las dependencias la primera vez y cuando la mezcla las cambia, con Vite parado, y lo dice. Copia de la carpeta del
  proyecto los .env que no están en git: sin ellos, Vite no sabría a qué API ir.
- Vite va bajo un proceso vigilante (--vigilar), que lo para con todos sus hijos si nadie lo reclama en un minuto: si sf_proxy
  muere de golpe, el siguiente lo encuentra en marcha; si no llega otro, no queda suelto.
- Un error de Vite en un archivo de una tarea deja fuera esa versión (vuelve la anterior que iba bien) hasta que cambie.
- Una sola sesión la lleva (candado); otra la abre igual, y la toma si la primera se cierra.
- La carpeta es de la SF: lo que alguien cambie en ella no es de ninguna tarea. Nunca se pierde: antes de escribir encima va
  a apartado/, y un commit hecho allí queda en refs/sf/apartado/.

Todo lo suyo va en <carpeta común de git>/sf-previsualizacion/: estado.json, vite.log, instalar.log, candado, apartado/.

  python -I -X utf8 tools/previsualizacion.py estado [--proyecto CARPETA]
  python -I -X utf8 tools/previsualizacion.py quitar [--proyecto CARPETA]   quita la carpeta, si la creó la SF y no guarda nada
"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mezcla import (CONFIGURACION, Aplicacion, Mezcla, NoSePuede, aplicaciones, correr, en_corto, leer_cola, lista, motivo_de,  # noqa: E402
                    ramas_de, solo_vite, texto)
from procedencia import es_la_servida, huella_servida  # noqa: E402

SUFIJO = '-previsualizacion'
DATOS = 'sf-previsualizacion'
PUERTO = 5273  # el primero que prueba: no es el de Vite (5173), que puede estar usándose a mano
CADA = 1.0
CADA_SIN_NADIE = 5.0  # segundos entre miradas si ninguna pestaña la está viendo
QUIETO = 0.25  # lo que cambia tiene que estar igual dos veces seguidas con esta separación: un guardado a medias no entra
ESPERA_VITE = 60.0
SIN_CONTESTAR = 20.0  # lo que puede tardar Vite en volver cuando se reinicia él solo, al cambiar su configuración
CADUCA = 60.0  # segundos que el vigilante aguanta sin que nadie reclame Vite
REINTENTOS = (2, 5, 15, 30, 60)
MAX_LOG = 1_000_000
PLAZO_INSTALAR = 900
COLOR = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')
ERROR_DE_VITE = re.compile(r'(?:Internal server error|Pre-transform error): (?P<que>[^\n]*)')
ARCHIVO_DE_VITE = re.compile(r'^\s*File: (?P<ruta>.+?)(?::\d+:\d+|\?[^\n]*)?\s*$', re.M)
CONFIGURACION_ROTA = re.compile(r'server restart failed|failed to load config from', re.I)
DIRECCION = re.compile(r'Local:\s+(https?)://(?:localhost|127\.0\.0\.1|\[::1\]):(\d+)')
SIN_VENTANA = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def escribir(archivo: Path, datos: object) -> None:
    """JSON de una vez: quien lo lea ve el de antes o el nuevo."""
    otro = archivo.with_name(f'{archivo.name}.{os.getpid()}.{threading.get_ident()}')
    otro.write_text(json.dumps(datos, ensure_ascii=False), encoding='utf-8')
    for intento in range(20):
        try:
            return os.replace(otro, archivo)
        except PermissionError:  # en Windows, alguien lo está leyendo
            time.sleep(0.02 * (intento + 1))
    otro.unlink()


def leer(archivo: Path) -> dict:
    try:
        datos = json.loads(archivo.read_text(encoding='utf-8'))
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


class Candado:
    """Una sola sesión a la vez. Lo suelta el sistema si el proceso muere."""

    def __init__(self, archivo: Path):
        self.archivo, self.abierto = archivo, None

    def tomar(self) -> bool:
        if self.abierto:
            return True
        f = open(self.archivo, 'a+b')
        try:
            if os.name == 'nt':
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            f.close()
            return False
        self.abierto = f
        return True

    def soltar(self) -> None:
        if self.abierto:
            self.abierto.close()
            self.abierto = None


# ── El vigilante: un proceso aparte que tiene a Vite y lo para si nadie lo reclama ──
def matar(p: subprocess.Popen) -> None:
    """Para un programa lanzado por este proceso, con todos sus hijos: npm arranca una consola, y esa, Vite."""
    if os.name == 'nt':
        subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True, creationflags=SIN_VENTANA)
    else:
        for senal in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(p.pid, senal)
                p.wait(3)
                break
            except subprocess.TimeoutExpired:
                continue
            except OSError:
                break
    try:
        p.wait(5)
    except subprocess.TimeoutExpired:
        pass


def lanzar(orden: list[str], carpeta: Path, entorno: dict | None = None, **mas) -> subprocess.Popen:
    """Un programa del proyecto, en su grupo, sin ventana y sin las variables que cambiarían lo que hace."""
    e = {k: v for k, v in os.environ.items() if k.upper() not in ('NODE_ENV', 'PORT', 'HOST')}
    e.update(BROWSER='none', NO_COLOR='1', **(entorno or {}))
    return subprocess.Popen(orden, cwd=str(carpeta), env=e, stderr=subprocess.STDOUT, creationflags=SIN_VENTANA,
                            start_new_session=os.name != 'nt', **mas)


def vigilar(datos: Path, turno: str) -> int:
    encargo = leer(datos / 'encargo.json')
    p = lanzar(encargo['orden'], Path(encargo['carpeta']), stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def copiar() -> None:
        with open(datos / 'vite.log', 'ab') as f:
            for linea in iter(p.stdout.readline, b''):
                if f.tell() > MAX_LOG:
                    f.truncate(0)
                f.write(linea)
                f.flush()
    copia = threading.Thread(target=copiar, daemon=True)
    copia.start()
    visto, sin_cambio = None, 0.0
    while p.poll() is None:
        time.sleep(0.25)
        a = leer(datos / 'arriendo.json')
        if a and a.get('turno') != turno:
            matar(p)
            break
        # Se cuenta por vueltas, no por el reloj: con el equipo suspendido no pasa el tiempo.
        sin_cambio = 0.0 if a and a.get('latido') != visto else sin_cambio + 0.25
        visto = a.get('latido', visto)
        if sin_cambio >= CADUCA:
            matar(p)
            break
    copia.join(2)
    escribir(datos / 'fin.json', {'turno': turno, 'codigo': p.poll()})
    return 0


# ── La carpeta ──
class Carpeta:
    """La carpeta de previsualización: crearla, escribir en ella lo que cambia y quitarla."""

    def __init__(self, principal: Path, comun: Path):
        self.principal, self.comun = principal, comun
        self.raiz = principal.parent / (principal.name + SUFIJO)
        self.datos = comun / DATOS
        self.estado = self.datos / 'estado.json'

    def es_de_la_sf(self) -> bool:
        """Si esa carpeta la creó la SF: así quedó apuntado, y es una carpeta de trabajo de este repositorio."""
        if leer(self.estado).get('carpeta') != str(self.raiz):
            return False
        otras = re.findall(r'^worktree (.+)$', texto(correr(self.principal, 'worktree', 'list', '--porcelain')), re.M)[1:]
        return any(os.path.normcase(os.path.realpath(x)) == os.path.normcase(os.path.realpath(self.raiz)) for x in otras)

    def apuntar(self, **cambios) -> None:
        escribir(self.estado, {**leer(self.estado), **cambios})

    def crear(self) -> None:
        if self.raiz.exists() and any(self.raiz.iterdir()):
            if not self.es_de_la_sf():
                raise NoSePuede(f'ya hay una carpeta {self.raiz.name} que no ha creado la SF: muévela o cámbiale el nombre')
            return
        correr(self.principal, 'worktree', 'prune')
        # Sin sacar los archivos: así no corre el hook post-checkout del proyecto.
        r = correr(self.principal, 'worktree', 'add', '--no-checkout', '--detach', str(self.raiz), 'develop')
        if r.returncode:
            raise NoSePuede(f'no se ha podido crear la carpeta {self.raiz.name}: {motivo_de(r)}')
        self.apuntar(carpeta=str(self.raiz), commit='', deps='')

    def apartar(self, rutas: list[str]) -> None:
        """Guarda aparte lo que alguien ha cambiado aquí, antes de escribir encima."""
        destino = self.datos / 'apartado' / f'{time.strftime("%Y%m%d-%H%M%S")}-{time.time_ns() % 10**9}'
        for ruta in rutas:
            origen = self.raiz / ruta
            if origen.is_file():
                (destino / ruta).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(origen, destino / ruta)

    def poner(self, commit: str) -> list[str]:
        """Deja la carpeta en ese commit escribiendo solo los archivos que cambian. Devuelve los cambiados."""
        antes = leer(self.estado).get('commit') or ''
        cabeza = texto(correr(self.raiz, 'rev-parse', 'HEAD'))
        if antes and cabeza and cabeza != antes:  # alguien ha hecho un commit aquí
            correr(self.raiz, 'update-ref', f'refs/sf/apartado/{cabeza[:12]}', cabeza)
        bloqueo = Path(texto(correr(self.raiz, 'rev-parse', '--absolute-git-dir'))) / 'index.lock'
        if bloqueo.exists() and time.time() - bloqueo.stat().st_mtime > 30:  # de un sf_proxy que murió escribiendo
            bloqueo.unlink()
        if not antes:
            r = correr(self.raiz, 'read-tree', '--reset', '-u', commit)
            cambian = ['']
        else:
            cambian = lista(correr(self.raiz, 'diff', '--name-only', '--no-renames', '-z', antes, commit))
            correr(self.raiz, 'update-index', '-q', '--refresh')
            tocados = set(lista(correr(self.raiz, 'diff-files', '--name-only', '-z')))
            propios = set(lista(correr(self.raiz, 'ls-files', '-z')))
            en_medio = [x for x in cambian if x in tocados or (x not in propios and (self.raiz / x).exists())]
            if en_medio:
                self.apartar(en_medio)
                for x in en_medio:
                    if x not in propios and (self.raiz / x).is_file():
                        (self.raiz / x).unlink()
                correr(self.raiz, 'checkout-index', '-f', '-u', '-z', '--stdin',
                       entrada='\0'.join(x for x in en_medio if x in propios).encode('utf-8', 'surrogateescape'))
            r = correr(self.raiz, 'read-tree', '-m', '-u', antes, commit) if cambian else None
            if r is not None and r.returncode:  # alguien ha tocado también el índice: todo lo suyo, aparte
                self.apartar(sorted(tocados | set(lista(correr(self.raiz, 'diff', '--cached', '--name-only', '-z', antes)))))
                r = correr(self.raiz, 'read-tree', '--reset', '-u', commit)
        if r is not None and r.returncode:
            raise NoSePuede(f'no se ha podido poner al día {self.raiz.name}: {motivo_de(r)}')
        correr(self.raiz, 'update-ref', '--no-deref', 'HEAD', commit)
        self.apuntar(commit=commit)
        return cambian

    def poner_env(self, carpetas: set[str]) -> None:
        """Los .env sin git de la carpeta del proyecto, iguales aquí."""
        for c in carpetas:
            for origen in (self.principal / c).glob('.env*') if (self.principal / c).is_dir() else ():
                relativa = origen.relative_to(self.principal).as_posix()
                destino = self.raiz / relativa
                if not origen.is_file() or not destino.parent.is_dir() or lista(correr(self.raiz, 'ls-files', '-z', '--', relativa)):
                    continue
                if not destino.is_file() or destino.read_bytes() != origen.read_bytes():
                    shutil.copyfile(origen, destino)

    def quitar(self) -> str:
        """Quita la carpeta. Se niega si no la creó la SF o si guarda algo que no está en otro sitio."""
        if not self.es_de_la_sf():
            raise NoSePuede(f'{self.raiz.name} no existe o no la ha creado la SF: no se toca')
        candado = Candado(self.datos / 'candado')
        if not candado.tomar():
            raise NoSePuede('una sesión de Claude la está usando: ciérrala antes')
        try:
            if any(p.is_file() for p in (self.datos / 'apartado').rglob('*')):
                raise NoSePuede(f'hay cambios hechos en ella que no son de ninguna tarea, en {self.datos / "apartado"}: llévalos a su tarea o bórralos')
            if texto(correr(self.raiz, 'rev-parse', 'HEAD')) != (leer(self.estado).get('commit') or texto(correr(self.raiz, 'rev-parse', 'HEAD'))):
                raise NoSePuede('tiene commits hechos en ella: llévalos a su tarea')
            correr(self.raiz, 'update-index', '-q', '--refresh')
            tocados = lista(correr(self.raiz, 'diff-files', '--name-only', '-z')) + lista(correr(self.raiz, 'ls-files', '-o', '--exclude-standard', '-z'))
            tocados = [x for x in tocados if not x.rpartition('/')[2].startswith('.env')]
            if tocados:
                raise NoSePuede(f'tiene archivos cambiados en ella: {en_corto(tocados)}')
            r = correr(self.principal, 'worktree', 'remove', '--force', str(self.raiz))  # forzar: trae node_modules y los .env copiados
            if r.returncode:
                raise NoSePuede(f'git no la ha podido quitar: {motivo_de(r)}')
        finally:
            candado.soltar()
        shutil.rmtree(self.datos, ignore_errors=True)
        return f'Quitada la carpeta {self.raiz.name}. Las ramas y las carpetas de las tareas siguen igual.'


def de_proyecto(proyecto: str | Path | None) -> tuple[Path, Path, Path]:
    """(carpeta principal del repositorio, carpeta común de git, carpeta del proyecto en la principal)."""
    if not proyecto:
        raise NoSePuede('no se sabe cuál es la carpeta del proyecto')
    r = correr(Path(proyecto), 'rev-parse', '--path-format=absolute', '--git-common-dir', '--show-toplevel')
    lineas = texto(r).splitlines()
    if r.returncode or len(lineas) != 2:
        raise NoSePuede('la carpeta del proyecto no es un repositorio de git, o su git es anterior al 2.31')
    comun, arriba = Path(lineas[0]), Path(lineas[1])
    if comun.name != '.git':
        raise NoSePuede('el repositorio no tiene carpeta principal')
    try:
        dentro = Path(proyecto).resolve().relative_to(arriba.resolve())
    except ValueError:
        dentro = Path('.')
    return comun.parent, comun, comun.parent / dentro


def contesta(puerto: int, maquina: str = '127.0.0.1') -> bool:
    try:
        with socket.create_connection((maquina, puerto), timeout=1):
            return True
    except OSError:
        return False


def ocupado(puerto: int) -> bool:
    """Si otro programa tiene ese puerto en esta máquina."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
                s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(('127.0.0.1', puerto))
    except OSError:
        return True
    return contesta(puerto, '::1')


def puerto_libre() -> int:
    return next(p for p in range(PUERTO, PUERTO + 500) if not ocupado(p))


class Gestor:
    """Lleva la previsualización de un proyecto. Al crearla se comprueba lo que se puede saber al momento (lanza NoSePuede) y
    `empezar` hace lo demás en su hilo. `al_cambiar` recibe el resumen cada vez que cambia; `al_servir`, la dirección de Vite si
    no es la que se dijo; `mirando` dice si hay alguna pestaña viéndola."""

    def __init__(self, proyecto: str | Path | None, carpeta: str | None = None, al_cambiar: Callable[[dict], None] = lambda r: None,
                 al_servir: Callable[[str], None] = lambda d: None, mirando: Callable[[], bool] = lambda: True):
        self.principal, self.comun, self.proyecto = de_proyecto(proyecto)
        self.carpeta = Carpeta(self.principal, self.comun)
        self.datos = self.carpeta.datos
        guardado = leer(self.carpeta.estado)
        self.aplicacion = self.elegir(carpeta, guardado.get('aplicacion'))
        self.web = self.carpeta.raiz / self.aplicacion if self.aplicacion else self.carpeta.raiz
        self.puerto = guardado['puerto'] if isinstance(guardado.get('puerto'), int) else puerto_libre()
        self.esquema = 'https' if guardado.get('esquema') == 'https' else 'http'
        self.direccion = f'{self.esquema}://127.0.0.1:{self.puerto}'
        self.datos.mkdir(parents=True, exist_ok=True)
        self.candado = Candado(self.datos / 'candado')
        self.mezcla = Mezcla(self.principal, self.comun, self.proyecto, self.datos, self.aplicacion)
        self.mezcla.orden = [i for i in guardado.get('orden') or [] if isinstance(i, int)]
        self.al_cambiar, self.al_servir, self.mirando = al_cambiar, al_servir, mirando
        self.parado, self.despertar = threading.Event(), threading.Event()
        self.hilo: threading.Thread | None = None
        self.hecha: dict | None = None  # la mezcla que hay en la carpeta
        self.visto: tuple | None = None  # lo que había cuando se hizo
        self.app: Aplicacion | None = None
        self.recien: list[int] = []  # las tareas que cambiaron en la última puesta al día
        self.puesta_en = 0.0
        self.deps_fallidas = ''
        self.turno, self.latidos = '', 0  # el Vite en marcha
        self.vigilante: subprocess.Popen | None = None
        self.de_otra: dict | None = None  # lo que enseña la otra sesión que la lleva
        self.leido = 0  # hasta dónde se ha leído vite.log
        self.base_web = ''
        self.caidas, self.no_antes, self.arrancado = 0, 0.0, 0.0
        self.mirado, self.mudo = 0.0, 0.0  # la última vez que Vite contestó, y desde cuándo no lo hace
        self.aviso, self.con_aviso, self.repaso = '', '', 0.0  # un error que no es de ninguna tarea, y su archivo
        self.estado, self.mensaje, self.ultimo = 'preparando', 'Preparando la carpeta de previsualización…', ''

    def elegir(self, pedida: str | None, de_antes: object) -> str:
        """La carpeta de la aplicación: la pedida, la de la otra vez o la única que hay."""
        ramas = ramas_de(self.comun)
        if 'develop' not in ramas:
            raise NoSePuede('el repositorio no tiene rama develop')
        puntas = [ramas[n] for t in leer_cola(self.proyecto) or [] for n in (t.get('rama'), f'sub-{t["id"]}') if n in ramas]
        halladas = aplicaciones(self.principal, [ramas['develop'], *puntas])
        dentro = self.proyecto.relative_to(self.principal).as_posix()
        if dentro != '.':  # el proyecto es una subcarpeta del repositorio: solo lo suyo
            halladas = [c for c in halladas if c == dentro or c.startswith(dentro + '/')]
        if not halladas:
            raise NoSePuede('no hay ninguna aplicación de Vite: un package.json cuyo guion «dev» lo arranque')
        for c in (pedida, de_antes if pedida is None else None):
            if isinstance(c, str):
                c = c.replace('\\', '/').strip().strip('/')
                if ('' if c == '.' else c) in halladas:
                    return '' if c == '.' else c
        if pedida is not None or len(halladas) > 1:
            raise NoSePuede(f'hay que decir cuál de las aplicaciones de Vite, con «carpeta»: {", ".join(c or "." for c in halladas)}')
        return halladas[0]

    # ── Lo que se enseña ──
    def resumen(self) -> dict:
        if self.estado == 'ajena' and self.de_otra:
            return self.de_otra
        h = self.hecha or {}
        return {'estado': self.estado, 'mensaje': self.mensaje, 'base': 'develop', 'carpeta': self.web.relative_to(self.principal.parent).as_posix(),
                'direccion': self.direccion, 'tareas': [{k: v for k, v in d.items() if k not in ('version', 'archivos')} for d in h.get('dentro', [])],
                'fuera': h.get('fuera', []), 'api': h.get('api', []), 'sinWeb': h.get('sinWeb', []), 'aviso': self.aviso}

    def decir(self, estado: str | None = None, mensaje: str = '') -> None:
        if estado:
            self.estado, self.mensaje = estado, mensaje
        r = self.resumen()
        if json.dumps(r) != self.ultimo:
            self.ultimo = json.dumps(r)
            self.carpeta.apuntar(resumen=r)  # para otra sesión que la abra
            self.al_cambiar(r)

    def de_quien(self, archivo: str, linea: int) -> dict | None:
        """De qué tarea es ese sitio (mezcla.de_quien). `archivo`, como lo da el navegador: el de la dirección de Vite
        (/src/App.jsx, /@fs/…) o el del disco. None si no se sabe."""
        hecha = self.hecha
        if not hecha or self.estado != 'lista':
            return None
        ruta = archivo.replace('\\', '/').partition('?')[0]
        entera = ruta[4:] if ruta.startswith('/@fs/') else ruta
        for raiz in dict.fromkeys((os.path.realpath(self.carpeta.raiz).replace('\\', '/'), self.carpeta.raiz.as_posix())):
            for posible in (entera, entera.lstrip('/')):
                if os.path.normcase(posible).startswith(os.path.normcase(raiz + '/')):
                    return self.mezcla.de_quien(hecha, posible[len(raiz) + 1:], linea)
        if ruta.startswith('/@') or re.match(r'[A-Za-z]:/', ruta):
            return None
        if self.base_web and ruta.startswith(self.base_web + '/'):
            ruta = ruta[len(self.base_web):]
        return self.mezcla.de_quien(hecha, f'{self.aplicacion}/{ruta.lstrip("/")}'.lstrip('/'), linea)

    # ── El hilo ──
    def empezar(self) -> None:
        self.hilo = threading.Thread(target=self.vivir, daemon=True)
        self.hilo.start()

    def reintentar(self) -> None:
        """La vuelven a abrir: lo que falló se prueba otra vez ya."""
        if self.estado == 'error':
            self.deps_fallidas, self.visto, self.no_antes, self.caidas = '', None, 0.0, 0
        self.despertar.set()

    def vivir(self) -> None:
        while not self.parado.is_set():
            espera = CADA
            try:
                if self.candado.tomar():
                    if self.estado == 'ajena':  # la otra sesión se ha cerrado
                        self.visto, self.estado = None, 'preparando'
                    self.vuelta()
                    if self.estado == 'lista' and not self.mirando():
                        espera = CADA_SIN_NADIE
                else:
                    self.seguir_a_otra()
                    espera = 3.0
            except NoSePuede as err:
                self.decir('error', str(err))
                espera = 5.0
            except Exception as err:  # que un fallo no deje la web sin nadie que la lleve: se dice y se vuelve a mirar
                self.decir('error', f'fallo inesperado: {type(err).__name__}: {err}')
                espera = 5.0
            self.latir()
            self.despertar.wait(espera)
            self.despertar.clear()

    def seguir_a_otra(self) -> None:
        """La lleva otra sesión: se enseña lo que ella dice."""
        r = leer(self.carpeta.estado).get('resumen')
        if not isinstance(r, dict):
            return
        if r.get('direccion') and r['direccion'] != self.direccion:
            self.direccion = r['direccion']
            self.al_servir(self.direccion)
        self.estado, self.mensaje = 'ajena', r.get('mensaje') or ''
        nuevo = self.de_otra = {**r, 'deOtra': True}
        if json.dumps(nuevo) != self.ultimo:
            self.ultimo = json.dumps(nuevo)
            self.al_cambiar(nuevo)

    def vuelta(self) -> None:
        visto = self.mezcla.mirar()
        if visto is not None and visto[:3] != (self.visto or ())[:3]:
            if self.parado.wait(QUIETO):
                return
            otra = self.mezcla.mirar()
            if otra is None or otra[:3] != visto[:3]:
                self.despertar.set()  # aún se está escribiendo: otra mirada enseguida
                return
            self.poner(visto)
        if self.hecha is None or self.deps_fallidas or self.parado.is_set():
            return
        self.asegurar_vite()
        if self.estado == 'lista':
            self.leer_errores()

    def poner(self, visto: tuple) -> None:
        """Calcula la mezcla de lo visto y la deja en la carpeta."""
        antes = self.hecha
        for d in antes['dentro'] if antes else ():
            if tuple(d['version']) not in self.mezcla.rotas.get(d['id'], {}):
                self.mezcla.buenas[d['id']] = tuple(d['version'])
        if antes and (antes['base'] != visto[0] or {d['id'] for d in antes['dentro']} - set(visto[2])):
            self.mezcla.rotas.clear()  # con otro develop, o sin una de ellas, lo que no iba puede ir
        hecha = self.mezcla.hacer(visto)
        if antes is None:
            self.decir('preparando', 'Preparando la carpeta de previsualización…')
            self.carpeta.crear()
        app = self.mezcla.aplicacion(hecha['commit'], ())
        if not app:
            raise NoSePuede(f'la aplicación de {self.aplicacion or "la raíz"} no está en develop ni en lo que se puede ver')
        deps = app.huella_dependencias()
        instalar = leer(self.carpeta.estado).get('deps') != deps or not (self.carpeta.raiz / app.carpeta_bloqueo / 'node_modules').is_dir()
        if instalar:
            self.parar_vite()
        self.carpeta.poner(hecha['commit'])
        self.carpeta.poner_env({'', self.aplicacion, app.carpeta_bloqueo})
        previas = {d['id']: d['version'] for d in antes['dentro']} if antes else {}
        self.recien = [d['id'] for d in hecha['dentro'] if previas.get(d['id']) != d['version']]
        self.visto, self.hecha, self.app, self.puesta_en = visto, hecha, app, time.monotonic()
        self.carpeta.apuntar(orden=self.mezcla.orden, aplicacion=self.aplicacion)
        if self.estado == 'error' and not self.turno:  # ha cambiado algo: se prueba otra vez ya
            self.caidas, self.no_antes = 0, 0.0
        if instalar and self.deps_fallidas != deps:
            self.deps_fallidas = ''
            self.instalar(app, deps)
        self.decir()

    def instalar(self, app: Aplicacion, deps: str) -> None:
        """Las dependencias de la mezcla, en la carpeta de previsualización, con Vite parado."""
        programa = self.programa(app)
        ordenes = {
            'npm': (['ci', '--no-audit', '--no-fund'], ['install', '--no-package-lock', '--no-audit', '--no-fund']),
            'pnpm': (['install', '--frozen-lockfile'], ['install', '--no-lockfile']),
            'yarn': (['install', '--immutable' if '.yarnrc.yml' in app.rutas else '--frozen-lockfile'], ['install']),
            'bun': (['install', '--frozen-lockfile'], ['install', '--no-save']),
        }[app.gestor]
        codigo = 1
        for orden in ordenes if app.bloqueo else ordenes[1:]:  # la segunda, si el archivo de bloqueo no cuadra con lo que se pide
            self.decir('instalando', f'Instalando las dependencias en la carpeta de previsualización ({app.gestor} {" ".join(orden)})…')
            with open(self.datos / 'instalar.log', 'wb') as log:
                p = lanzar([programa, *orden], self.carpeta.raiz / app.carpeta_bloqueo, {'CI': '1'}, stdin=subprocess.DEVNULL, stdout=log)
                limite = time.monotonic() + PLAZO_INSTALAR
                while p.poll() is None:
                    if self.parado.wait(0.2) or time.monotonic() > limite:
                        matar(p)
                codigo = p.returncode
            if self.parado.is_set():
                return
            if codigo == 0:
                self.carpeta.apuntar(deps=deps)
                return self.decir('arrancando', 'Arrancando Vite…')
        culpable = next((d for d in reversed(self.hecha['dentro']) if app.toca_dependencias(d['archivos'])), None)
        if culpable:
            return self.dejar_fuera(culpable, 'no deja instalar sus dependencias')
        self.deps_fallidas = deps
        raise NoSePuede(f'no se han podido instalar las dependencias con {app.gestor}; el detalle, en {self.datos / "instalar.log"}')

    def programa(self, app: Aplicacion) -> str:
        programa = shutil.which(app.gestor)
        if not programa:
            raise NoSePuede(f'no se encuentra {app.gestor} en este equipo: es el que usa la aplicación')
        return programa

    def dejar_fuera(self, d: dict, motivo: str) -> None:
        """Esa versión de la tarea ha roto la web: fuera, o su versión anterior si iba bien."""
        self.mezcla.rotas.setdefault(d['id'], {})[tuple(d['version'])] = motivo
        self.poner(self.visto)

    # ── Vite ──
    def latir(self) -> None:
        """Reclama el Vite en marcha: su vigilante lo para si nadie lo hace."""
        if self.turno and self.candado.abierto and not self.parado.is_set():
            self.latidos += 1
            escribir(self.datos / 'arriendo.json', {'turno': self.turno, 'latido': f'{os.getpid()}-{self.latidos}'})

    def parar_vite(self) -> None:
        turno = leer(self.datos / 'arriendo.json').get('turno')
        self.turno = ''
        if not turno:
            return
        escribir(self.datos / 'arriendo.json', {'turno': '', 'latido': ''})
        limite = time.monotonic() + 10
        while leer(self.datos / 'fin.json').get('turno') != turno and contesta(self.puerto) and time.monotonic() < limite:
            time.sleep(0.1)

    def asegurar_vite(self) -> None:
        """Que Vite esté en marcha: se queda con el que ya sirve esta carpeta, lo arranca o lo vuelve a arrancar."""
        ahora = time.monotonic()
        if self.turno:
            if leer(self.datos / 'fin.json').get('turno') != self.turno:
                if ahora - self.mirado < 3:
                    return
                if contesta(self.puerto):
                    self.mirado, self.mudo = ahora, 0.0
                    if ahora - self.arrancado > 60:
                        self.caidas = 0
                    return
                self.mudo = self.mudo or ahora
                if ahora - self.mudo < SIN_CONTESTAR:
                    return
            return self.fallo_de_vite('Vite se ha parado')
        if ahora >= self.no_antes and not self.adoptar():
            self.arrancar()

    def adoptar(self) -> bool:
        """El Vite de antes, si sigue en marcha y sirve esta carpeta: el del sf_proxy anterior de la sesión."""
        turno = leer(self.datos / 'arriendo.json').get('turno')
        if not turno or leer(self.datos / 'fin.json').get('turno') == turno or not contesta(self.puerto):
            return False
        try:
            huella = huella_servida(self.direccion)
        except (OSError, http.client.HTTPException, ValueError):
            return False
        if not huella or not es_la_servida(self.web, huella):
            return False
        self.turno = turno
        self.servida()
        return True

    def arrancar(self) -> None:
        app = self.app
        programa = self.programa(app)
        self.parar_vite()
        if ocupado(self.puerto):  # lo ha tomado otro programa; la dirección por la que se entra, la de sf_proxy, no cambia
            self.puerto = puerto_libre()
        # Si el guion es solo Vite, con su puerto y solo en esta máquina; si hace más cosas, tal cual, y la dirección la dice él.
        suyas = ['--port', str(self.puerto), '--strictPort', '--host', '127.0.0.1'] if solo_vite(app.guion) else []
        orden = [programa, 'run', 'dev', *(['--'] if app.gestor == 'npm' and suyas else []), *suyas]
        self.decir('arrancando', f'Arrancando Vite ({app.gestor} run dev)…')
        (self.datos / 'vite.log').write_bytes(b'')
        self.leido, self.turno = 0, f'{os.getpid()}-{time.time_ns()}'
        escribir(self.datos / 'encargo.json', {'orden': orden, 'carpeta': str(self.web)})
        self.latir()
        vigilante = self.vigilante = subprocess.Popen([sys.executable, '-I', '-X', 'utf8', str(Path(__file__).resolve()), '--vigilar', str(self.datos), self.turno],
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True,
                                     creationflags=SIN_VENTANA | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0), start_new_session=os.name != 'nt')
        limite = time.monotonic() + ESPERA_VITE
        while not self.parado.wait(0.15):
            self.latir()
            m = DIRECCION.search(self.log())
            if m and contesta(int(m.group(2))):
                self.esquema, self.puerto = m.group(1), int(m.group(2))
                self.arrancado = time.monotonic()
                return self.servida()
            if vigilante.poll() is not None or time.monotonic() > limite:
                return self.fallo_de_vite('Vite no arranca')

    def servida(self) -> None:
        """Vite contesta: su dirección, y la ruta base de la aplicación si tiene."""
        direccion = f'{self.esquema}://127.0.0.1:{self.puerto}'
        if direccion != self.direccion:
            self.direccion = direccion
            self.al_servir(direccion)
        self.carpeta.apuntar(puerto=self.puerto, esquema=self.esquema)
        self.mirado, self.mudo = time.monotonic(), 0.0
        codigo, cuerpo = self.pedir('/')
        m = re.search(r'public base URL of (/\S*)', cuerpo) if codigo == 404 else None
        self.base_web = m.group(1).rstrip('/') if m else ''
        self.decir('lista')

    def pedir(self, camino: str) -> tuple[int, str]:
        """(código, principio del cuerpo) de lo que sirve Vite; 0 si no contesta."""
        if self.esquema == 'https':
            c = http.client.HTTPSConnection('127.0.0.1', self.puerto, timeout=20, context=ssl._create_unverified_context())
        else:
            c = http.client.HTTPConnection('127.0.0.1', self.puerto, timeout=20)
        try:
            c.request('GET', camino, headers={'Accept': '*/*'})
            r = c.getresponse()
            return r.status, r.read(4000).decode('utf-8', 'replace')
        except (OSError, http.client.HTTPException):
            return 0, ''
        finally:
            c.close()

    def log(self, desde: int = 0) -> str:
        try:
            with open(self.datos / 'vite.log', 'rb') as f:
                f.seek(desde)
                return COLOR.sub('', f.read().decode('utf-8', 'replace'))
        except OSError:
            return ''

    def de_configuracion(self) -> dict | None:
        """La última tarea de la mezcla que cambia con qué se arranca Vite."""
        return next((d for d in reversed(self.hecha['dentro'])
                     if any(self.app.es_suyo(a) and (CONFIGURACION.search(a) or a.endswith('package.json')) for a in d['archivos'])), None)

    def fallo_de_vite(self, que: str) -> None:
        """Vite no arranca o se ha parado: otra vez, cada vez más tarde, y sin la tarea que toca su configuración si la hay."""
        dice = next((x.strip() for x in reversed(self.log().splitlines()) if re.search(r'error|failed', x, re.I)), '')[:300]
        self.parar_vite()
        culpable = self.de_configuracion() if que == 'Vite no arranca' or self.caidas else None
        if culpable:
            self.caidas = 0
            return self.dejar_fuera(culpable, 'no deja arrancar Vite')
        self.no_antes = time.monotonic() + REINTENTOS[min(self.caidas, len(REINTENTOS) - 1)]
        self.caidas += 1
        self.decir('error' if self.caidas > 1 else 'arrancando', f'{que}: se vuelve a arrancar solo.' + (f' Dice: {dice}' if dice else ''))

    def leer_errores(self) -> None:
        """Lo que Vite dice que no puede servir, de lo que la página le ha pedido: la tarea que lo trae se queda fuera."""
        try:
            largo = (self.datos / 'vite.log').stat().st_size
        except OSError:
            return
        if largo == self.leido:
            if self.aviso and time.monotonic() - self.repaso > 3:
                self.repaso = time.monotonic()
                if not self.sigue_roto(self.con_aviso):
                    self.aviso = ''
                    self.decir()
            return
        nuevo = self.log(self.leido if largo > self.leido else 0)
        self.leido = largo
        if CONFIGURACION_ROTA.search(nuevo):
            culpable = self.de_configuracion()
            if culpable:
                return self.dejar_fuera(culpable, 'rompe la configuración de Vite')
        errores = list(ERROR_DE_VITE.finditer(nuevo))
        for n, m in enumerate(errores):
            a = ARCHIVO_DE_VITE.search(nuevo[m.start():errores[n + 1].start() if n + 1 < len(errores) else len(nuevo)])
            relativa = self.relativa(a.group('ruta')) if a else None
            if relativa is None or not self.sigue_roto(relativa):
                continue  # de una versión que ya no está
            que = m.group('que').strip()
            que = que.partition(relativa.rpartition('/')[2] + ': ')[2] or que  # sin la ruta entera de la carpeta
            culpable = self.culpable(relativa)
            if culpable:
                return self.dejar_fuera(culpable, f'no compila ({relativa}: {que[:160]})')
            self.con_aviso, self.aviso = relativa, f'develop no compila: {relativa}: {que[:160]}'
            self.decir()

    def relativa(self, ruta: str) -> str | None:
        entera, raiz = os.path.realpath(ruta), os.path.realpath(self.carpeta.raiz)
        dentro = os.path.normcase(entera).startswith(os.path.normcase(raiz) + os.sep)
        return entera[len(raiz) + 1:].replace('\\', '/') if dentro else None

    def sigue_roto(self, relativa: str) -> bool:
        """Si Vite sigue sin poder servir ese archivo, que la página ya le ha pedido."""
        if self.aplicacion and not relativa.startswith(self.aplicacion + '/'):
            camino = '/@fs/' + (self.carpeta.raiz / relativa).as_posix().lstrip('/')
        else:
            camino = '/' + (relativa[len(self.aplicacion) + 1:] if self.aplicacion else relativa)
        consulta = '?import' if re.search(r'\.(?:css|scss|sass|less|styl|json|svg)$', relativa) else ''
        return self.pedir(self.base_web + urllib.parse.quote(camino) + consulta)[0] >= 500

    def culpable(self, relativa: str) -> dict | None:
        """La tarea que trae el error de ese archivo: la que lo cambia; si son varias, la que acaba de cambiar; si ninguna,
        la única que acaba de cambiar, si fue ahora mismo (borró algo que otro archivo usa)."""
        suyas = [d for d in self.hecha['dentro'] if relativa in d['archivos']]
        recientes = [d for d in (suyas or self.hecha['dentro']) if d['id'] in self.recien]
        if suyas:
            return (recientes or suyas)[-1]
        return recientes[0] if len(recientes) == 1 and time.monotonic() - self.puesta_en < 30 else None

    # ── El final ──
    def despedir(self) -> None:
        """Al momento: deja de mirar y le dice al vigilante que pare Vite, sin esperarlo. Al cerrar la sesión, el mod puede matar a
        sf_proxy enseguida."""
        self.parado.set()
        self.despertar.set()
        if self.candado.abierto:
            escribir(self.datos / 'arriendo.json', {'turno': '', 'latido': ''})

    def parar(self, con_vite: bool = True) -> None:
        """Deja de llevarla. Con `con_vite`, para también Vite: se cierra la sesión."""
        self.parado.set()
        self.despertar.set()
        if self.hilo:
            self.hilo.join(15)
        if con_vite and self.candado.abierto:
            self.parar_vite()
        self.candado.soltar()


def main() -> int:
    if len(sys.argv) == 4 and sys.argv[1] == '--vigilar':
        return vigilar(Path(sys.argv[2]), sys.argv[3])
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description='La carpeta de previsualización de la web en caliente.')
    p.add_argument('orden', choices=('estado', 'quitar'))
    p.add_argument('--proyecto', default='.')
    a = p.parse_args()
    try:
        principal, comun, _ = de_proyecto(a.proyecto)
        carpeta = Carpeta(principal, comun)
        if a.orden == 'quitar':
            print(carpeta.quitar())
        else:
            print(json.dumps(leer(carpeta.estado), ensure_ascii=False, indent=2) if carpeta.es_de_la_sf() else 'No hay carpeta de previsualización.')
        return 0
    except NoSePuede as err:
        print(f'No: {err}.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
