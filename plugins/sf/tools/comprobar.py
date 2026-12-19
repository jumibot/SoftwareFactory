"""Comprobar un proyecto con una sola orden: elige los tests que toca lo cambiado, los lanza a la vez y resume.

Sirve a cualquier proyecto (decisión 430, informe «Gastar menos tokens al probar»): el subagente la lanza una vez al
acabar cada vuelta, con el plazo de una orden, en lugar de lanzar a mano cada test o comprobación. En cualquier
proyecto se lanza la copia que deja el panel al cargar: python -I -X utf8 "$HOME/.claude/sf/comprobar.py". Hace dos
rondas:

1. Seleccionar, de forma determinista. Junta las comprobaciones del proyecto (de las fuentes, ver abajo), compara los
   archivos cambiados (los que difieren de develop en la rama, más los que no tienen commit) con lo que cubre cada
   una y decide cuál corre y cuál se salta, con su porqué. Una comprobación que no dice qué cubre corre siempre; un
   archivo cambiado que no cubre ninguna se avisa. Después, la caché: se salta la que ya pasó con el mismo hash de
   sus archivos y de su orden.
2. Ejecutar a la vez lo seleccionado, cada parte en su proceso: con el reparto del runner cuando lo tiene (vitest,
   jest, Playwright, cargo y go ya reparten en workers) y en trozos cuando no (pytest: un proceso por archivo de
   tests, y los archivos lentos partidos en varios). Devuelve una línea por grupo («Comprobado: …», «Falla: …»,
   «Sin terminar: …», «Sin lanzar: …») y, de lo que falla, el nombre del test y la primera línea de su error. La salida
   entera de cada parte va a un log aparte, que el resumen nombra. Lo que agota su plazo no ha fallado ni ha pasado: su
   grupo nunca sale como «Comprobado», y debajo dice qué quedó sin terminar y la orden para lanzarlo solo.

Sabe qué comprobaciones tiene el proyecto sin que se le digan, por tres fuentes enchufables (registrar_fuente): si dos
dan la misma (mismo nombre), manda la de prioridad más alta (número más bajo).
- Lo declarado (10), en .sf/comprobar.json, que se versiona: las órdenes propias del proyecto y lo que cubre cada
  comprobación cuando la detección no lo sabe o se queda corta (ver «Lo declarado», abajo). Lo propone --proponer a
  partir de lo detectado; lo usa la incorporación de un proyecto a la SF y su puesta al día, con el OK del usuario.
- Lo visto lanzar (20), en sf/comprobaciones-vistas.json, versionado en develop y compartido por todos los worktrees
  y máquinas (decisión 457): al acabar, cada comprobación lanzada queda anotada con lo que cubre y su duración (la
  última y la media), que sirve de peso. Hay commit en develop, sin cambiar la rama activa, solo si cambia lo que
  importa; las duraciones esperan en la carpeta común de git y viajan con el siguiente. Lo lanzado a mano con
  --lanzar se anota entero y desde entonces corre en cada vuelta (ver «Lo visto lanzar», abajo).
- Lo detectado por el stack (30), cuando no hay nada declarado ni visto con ese nombre.
Lo que se lanza al acabar va en AL_TERMINAR, una lista de funciones que reciben el contexto y los resultados.

Lo que detecta, y cómo (con la versión del runner con la que se verificó cada opción en un proyecto de prueba):
- Python: archivos test_*.py o *_test.py. Con pytest si el intérprete del proyecto lo tiene (-q -rfE --tb=short
  --color=no -p no:cacheprovider, verificadas con pytest 8.3), si no con unittest. Lo que cubre cada archivo sale de lo
  que nombra: sus importaciones, las rutas que construye desde __file__ (y los glob sobre ellas), los nombres de
  archivo que escribe, y lo mismo, de forma transitiva, en los módulos del proyecto que usa. Si no nombra ningún
  archivo del proyecto, no dice qué cubre y corre siempre. ruff check . --output-format concise (verificada con ruff
  0.8), si el proyecto lo configura y está instalado.
- Node (package.json): el script test (con bun, «bun run test», porque «bun test» es su runner; sin script y con
  archivos *.test.* o *.spec.*, «bun test»), con vitest (run --changed REF, verificada con vitest 3.2), jest (--ci
  --changedSince=REF, verificada con jest 29.7) o Playwright (test --reporter=line --only-changed=REF, verificada con
  Playwright 1.55) lanzados directamente cuando el script es solo eso, y si no el script tal cual; los scripts
  typecheck y lint; tsc --noEmit (verificada con TypeScript 5.6) si hay tsconfig.json y no hay script; Playwright, si
  tiene su configuración y ningún script lo lanza. pnpm, yarn, bun o npm según el lockfile. El filtro por lo cambiado
  es el del propio runner; en --todo, sin filtro.
- Plugins de Claude Code (.claude-plugin/plugin.json): claude plugin validate --json y, si tiene pruebas *.test.ts o
  *.test.tsx, claude plugin test (los dos probados con su salida real).
- Documentos de la SF (un .html con la hoja del kit, data-kit) y páginas de diagramas (con una figura .d-gen): solo
  los que difieren de la base, también con --todo, y no los de _respaldo/ ni copias/. El documento, con
  comprobar_documento.py de la skill crear_documentos (que pasa también sus diagramas); la página de diagramas, con
  comprobar_diagramas.py (--oscuro si tiene paleta oscura). Abren un navegador: de uno en uno. Sus avisos (lo que la
  orden no sabe juzgar, como una caja lejos de la suya) salen como «con avisos, en el log». Las skills, junto a este
  archivo o, en la copia que deja el panel en ~/.claude/sf/comprobar.py, en la raíz de su primera línea.
  Al acabar, una sola captura de lo cambiado (decisión 485), solo si el cambio toca un documento (su .md o su .html)
  o un diagrama, o si la comprobación de un documento avisa o falla: la figura del .diagrama cambiado, la primera
  sección cambiada del .md o el principio de la página, a 1440 × 900. El resumen da su ruta en una línea
  («Captura: …»). En un cambio solo de código, ninguna; no hay opción para forzarla.
- Rust (Cargo.toml), Go (go.mod) y .NET (*.sln o un *.csproj de tests): cargo test, go test ./... y dotnet test,
  sin opciones de filtro y sin probar en este equipo, que no tiene sus toolchains; el resumen lee sus líneas de
  totales documentadas (test result:, ok y FAIL por paquete, Passed! y Failed!). Corren siempre.

La caché (lo que ya pasó, y lo que tardó cada test de pytest, para partir los archivos lentos) va en la carpeta
temporal del sistema (sf-comprobar), fuera del repositorio; también los logs, de los que se guardan los 30 últimos. Lo
que tardó cada test lo comparten los worktrees: uno recién creado ya reparte bien.
Las duraciones de cada comprobación, en lo visto; sin .sf/ o sin develop (un proyecto sin la SF), lo visto también
va allí.

Uso:
  python -I -X utf8 comprobar.py [--repo RUTA] [--base develop] [--todo] [--sin-cache] [--seleccion]
                                 [--archivos A [B …]] [--trabajos N] [--plazo SEGUNDOS] [--json]
  python -I -X utf8 comprobar.py --lanzar "ORDEN" [--nombre N] [--cubre P [P …]] [--carpeta C] [--lector L]
  python -I -X utf8 comprobar.py --olvidar NOMBRE
  python -I -X utf8 comprobar.py --proponer [--escribir]
      --todo        lanza todas las comprobaciones, sin seleccionar por lo cambiado (con la caché, salvo --sin-cache).
      --sin-cache   no se fía de lo que ya pasó. Antes de dejar una tarea lista para probar: --todo --sin-cache.
      --seleccion   solo la ronda 1: la lista de lo que correría y lo que se saltaría, con su porqué; no lanza nada.
      --archivos    los archivos cambiados (relativos a la raíz o absolutos), en lugar de compararlos con la base
                    (en una deliberativa, sin rama).
      --trabajos    cuántas partes a la vez (por defecto, la mitad de los núcleos del equipo).
      --plazo       segundos para todo (por defecto 570, dentro de los 10 minutos de una orden).
      --json        lo mismo, para otra herramienta.
      --lanzar      solo esa orden propia, ahora y sin caché, y la anota en lo visto: desde entonces corre en cada
                    vuelta, seleccionada por lo que cubre (sin --cubre, siempre). Para depurar un fallo, la orden suelta.
      --olvidar     la quita de lo visto.
      --proponer    no lanza nada: dice qué declarar en .sf/comprobar.json (lo que cubre cada detectada que no lo
                    dice, y las lanzadas a mano); --escribir lo guarda, sin tocar lo ya declarado.
  Sale con 0 si todo pasa (o no había nada que lanzar), con 1 si algo falla o no se pudo lanzar, con 2 si la carpeta
  no es un repositorio git y con 3 si nada falla pero algo no terminó en su plazo.
"""

from __future__ import annotations

import argparse
import ast
import concurrent.futures
import contextlib
import datetime
import hashlib
import json
import locale
import math
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

VERSION = 1  # entra en el hash de la caché: si cambia cómo se lanza algo, se sube y nada se da por pasado
PLAZO_TOTAL = 570
PLAZO_PARTE = 540
LOGS_GUARDADOS = 30
FALLOS_MOSTRADOS = 8
SIN_TERMINAR_MOSTRADAS = 4  # con su orden; las demás, por su nombre
LARGO_ORDEN = 24000  # Windows no acepta líneas de órdenes de más de 32.767 caracteres
SIN_MIRAR = {'node_modules', '.venv', 'venv', 'env', '__pycache__', 'site-packages', 'dist', 'build', 'target',
             '.git', '.tox', '.mypy_cache', '.pytest_cache'}
WINDOWS = os.name == 'nt'
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07')
DECLARACION = '.sf/comprobar.json'  # lo que el proyecto declara; se versiona
VISTAS = 'sf/comprobaciones-vistas.json'  # lo que la orden ha visto lanzar, en develop (decisión 457)
VISTAS_ANTES = '.sf/comprobaciones-vistas.json'  # donde iba antes, fuera de git: se pasa a VISTAS
# La primera línea de la copia que deja el panel en ~/.claude/sf/comprobar.py: «# sf-plugin: <raíz del plugin>».
MARCA_PLUGIN = '# sf-plugin: '


def raiz_plugin() -> Path:
    """La raíz del plugin: la que lleva la primera línea de la copia del panel o, sin ella, la de este archivo, que está
    en su tools/. Todo lo del plugin (cola.py, las skills, {plugin}) se busca desde aquí: junto a la copia no está, y
    el cola.py que hay a su lado es solo el lanzador."""
    aqui = Path(__file__).resolve()
    try:
        with open(aqui, encoding='utf-8') as f:
            primera = f.readline().rstrip('\r\n')
    except OSError:
        primera = ''
    return Path(primera[len(MARCA_PLUGIN):].strip()) if primera.startswith(MARCA_PLUGIN) else aqui.parents[1]


PLUGIN = raiz_plugin()


# ── El repositorio: sus archivos, su estado y lo cambiado ──

def git(raiz: Path, *args: str) -> tuple[int, str]:
    r = subprocess.run(['git', '-C', str(raiz), '-c', 'core.quotepath=off', *args], capture_output=True)
    return r.returncode, r.stdout.decode('utf-8', 'replace')


def lista_z(texto: str) -> list[str]:
    return [x for x in texto.split('\0') if x]


def contenido_id(ruta: Path) -> str:
    """El id de un archivo del árbol de trabajo, igual que el de git para el mismo contenido."""
    try:
        datos = ruta.read_bytes()
    except OSError:
        return 'borrado'
    return hashlib.sha1(b'blob %d\0' % len(datos) + datos).hexdigest()


class Proyecto:
    """Los archivos del repositorio (los de git y los nuevos sin ignorar), el id de cada uno y lo cambiado."""

    def __init__(self, raiz: Path, base: str = 'develop', archivos: list[str] | None = None, todo: bool = False):
        self.raiz = raiz
        _, ls = git(raiz, 'ls-files', '-s', '-z')
        self.estado: dict[str, str] = {}
        for linea in lista_z(ls):
            meta, _, ruta = linea.partition('\t')
            if ruta not in (VISTAS, VISTAS_ANTES):
                self.estado[ruta] = meta.split()[1] if len(meta.split()) > 1 else ''
        # Los nuevos, sin lo que dejan las herramientas aunque el proyecto no lo ignore (__pycache__, node_modules…)
        # ni lo que anota esta orden (lo visto lanzar), que no es un cambio del proyecto
        nuevos = [r for r in lista_z(git(raiz, 'ls-files', '-o', '--exclude-standard', '-z')[1])
                  if _mirable(r) and r not in (VISTAS, VISTAS_ANTES)]
        self.nuevos = nuevos
        sucios = [r for r in lista_z(git(raiz, 'diff', '--name-only', '--no-renames', '-z')[1])
                  if r not in (VISTAS, VISTAS_ANTES)]
        for ruta in set(nuevos) | set(sucios):
            self.estado[ruta] = contenido_id(raiz / ruta)
        self.archivos = sorted(r for r, i in self.estado.items() if i != 'borrado')
        self.base = base
        self.aviso = ''
        self.cambiados: list[str] = []
        # Lo que difiere de la base, también con --todo: un documento solo se comprueba si cambió.
        self.diferentes: list[str] = []
        self.desde: str | None = None  # el commit con que se compara (la base de la rama); sin él, HEAD
        if archivos is not None:
            self.cambiados = sorted({self.relativa(a) for a in archivos})
            self.diferentes = self.cambiados
            return
        ref = self.referencia(base)
        if ref is not None:
            codigo, mb = git(raiz, 'merge-base', 'HEAD', ref)
            desde = mb.strip() if codigo == 0 and mb.strip() else ref
            self.desde = desde
            diff = lista_z(git(raiz, 'diff', '--name-only', '--no-renames', '-z', desde)[1])
            self.diferentes = sorted(set(diff) | set(nuevos))
        else:
            self.diferentes = sorted(set(nuevos) | set(sucios))  # sin la base, lo que no tiene commit
        if todo:
            self.cambiados = None  # todo
        elif ref is None:
            self.aviso = f'sin la rama {base}: se lanza todo'
            self.cambiados = None  # todo
        else:
            self.cambiados = self.diferentes

    def distinto_de_develop(self) -> list[str]:
        """Lo que esta copia tiene distinto de develop, en su punta: lo que cambia la rama, lo que aún no tiene de
        develop y lo que no tiene commit. Sin lo visto, que no es del proyecto."""
        codigo, diff = git(self.raiz, 'diff', '--name-only', '--no-renames', '-z', 'refs/heads/develop')
        if codigo:
            return []
        return sorted((set(lista_z(diff)) | set(self.nuevos)) - {VISTAS, VISTAS_ANTES})

    def referencia(self, base: str) -> str | None:
        for ref in (base, f'origin/{base}'):
            if git(self.raiz, 'rev-parse', '--verify', '-q', ref + '^{commit}')[0] == 0:
                return ref
        return None

    def relativa(self, ruta: str) -> str:
        p = Path(ruta)
        if p.is_absolute():
            try:
                return p.resolve().relative_to(self.raiz.resolve()).as_posix()
            except ValueError:
                return p.as_posix()
        return p.as_posix()

    def que_cubre(self, cubre: list[str]) -> list[str]:
        regex = [patron(p) for p in cubre]
        return [r for r in self.estado if any(x.match(r) for x in regex)]

    def huella(self, cubre: list[str] | None) -> str:
        """El hash de los archivos que cubre una comprobación (todos, si no dice qué cubre)."""
        rutas = sorted(self.estado) if cubre is None else sorted(self.que_cubre(cubre))
        h = hashlib.sha256()
        for r in rutas:
            h.update(f'{r}\0{self.estado[r]}\n'.encode('utf-8'))
        return h.hexdigest()


_PATRONES: dict[str, re.Pattern] = {}


def patron(p: str) -> re.Pattern:
    """Un patrón de rutas (posix, relativo a la raíz) como expresión regular: ** cualquier número de carpetas, *
    dentro de una, ? un carácter y {a,b} alternativas. Una carpeta (acabada en / o sin comodines) vale por todo lo
    que hay dentro."""
    if p in _PATRONES:
        return _PATRONES[p]
    q = p.replace('\\', '/')
    while q.startswith('./'):
        q = q[2:]
    if q.endswith('/'):
        q += '**'
    salida, i = '', 0
    while i < len(q):
        c = q[i]
        if q.startswith('**/', i):
            salida += '(?:.*/)?'
            i += 3
            continue
        if q.startswith('**', i):
            salida += '.*'
            i += 2
            continue
        if c == '*':
            salida += '[^/]*'
        elif c == '?':
            salida += '[^/]'
        elif c == '{':
            fin = q.find('}', i)
            if fin > i:
                salida += '(?:' + '|'.join(re.escape(x) for x in q[i + 1:fin].split(',')) + ')'
                i = fin + 1
                continue
            salida += re.escape(c)
        else:
            salida += re.escape(c)
        i += 1
    if not any(ch in q for ch in '*?{'):
        salida += '(?:/.*)?'
    _PATRONES[p] = re.compile(salida + r'\Z')
    return _PATRONES[p]


# ── Las comprobaciones y sus fuentes ──

@dataclass
class Comprobacion:
    """Una comprobación: un test, un archivo de tests o una orden. `nombre` la identifica (y la caché y las fuentes
    la reconocen por él); `grupo`, cómo sale en el resumen, que junta las del mismo grupo en una línea.

    orden: la lista de argumentos (o una cadena, que se lanza con el intérprete de órdenes).
    carpeta: dónde se lanza, relativa a la raíz.
    cubre: patrones de los archivos de los que depende; None si no lo dice, y entonces corre siempre.
    lector: cómo se lee su salida (pytest, unittest, vitest, jest, playwright, claude_test, claude_validate, tsc,
        cargo, go, dotnet o generico).
    reparto: 'archivo' si se puede partir por tests (pytest); None si no (o si ya reparte el runner).
    filtro: argumentos que se añaden fuera de --todo para que el runner filtre por lo cambiado; {base} es la rama.
    navegador: abre un navegador; de estas, solo una a la vez.
    sustituye: patrones de nombres de comprobaciones de menos prioridad que esta reemplaza (una declarada que
        lanza toda la suite puede quitar las detectadas archivo por archivo).
    """
    nombre: str
    grupo: str
    orden: list[str] | str
    carpeta: str = ''
    cubre: list[str] | None = None
    lector: str = 'generico'
    reparto: str | None = None
    filtro: list[str] | None = None
    plazo: int = PLAZO_PARTE
    navegador: bool = False
    archivo: str | None = None
    origen: str = 'detectado'
    sustituye: list[str] = field(default_factory=list)
    peso: float = 10.0


@dataclass
class Contexto:
    raiz: Path
    proyecto: Proyecto
    base: str
    todo: bool
    sin_cache: bool
    trabajos: int
    carpeta_tmp: Path
    avisos: list[str] = field(default_factory=list)  # salen en el resumen, como «Aviso: …»
    ajustes: list[tuple[int, dict]] = field(default_factory=list)  # lo declarado sin orden, con su número
    comprobaciones: list[Comprobacion] | None = None  # todas las de esta vez; None si no son todas (--lanzar)
    _declaracion: dict | None = None
    _vistas: dict | None = None
    en_develop: str = ''  # el hash del commit de lo visto en develop, si esta vez lo hubo


Fuente = Callable[[Contexto], 'list[Comprobacion]']
FUENTES: list[tuple[int, str, Fuente]] = []
AL_TERMINAR: list[Callable[[Contexto, list], None]] = []


def registrar_fuente(prioridad: int, nombre: str, funcion: Fuente) -> None:
    """Añade una fuente de comprobaciones. Menos es más prioridad: declarado 10, visto 20, detectado 30."""
    FUENTES.append((prioridad, nombre, funcion))
    FUENTES.sort(key=lambda f: f[0])


def juntar(ctx: Contexto) -> list[Comprobacion]:
    """Las comprobaciones de todas las fuentes; con el mismo nombre, la de más prioridad. Sin las que la declaración
    manda ignorar, sin las detectadas si dice «detectar»: false, y con sus ajustes (lo declarado sin orden)."""
    datos = declaracion(ctx) or {}
    ignoradas = [_patron_nombre(p) for p in datos.get('ignorar') or [] if isinstance(p, str)]
    elegidas: dict[str, Comprobacion] = {}
    sustituidas: list[re.Pattern] = []
    for _, origen, funcion in FUENTES:
        if origen == 'detectado' and datos.get('detectar') is False:
            continue
        for c in funcion(ctx):
            c.origen = origen
            if (c.nombre in elegidas or any(x.match(c.nombre) for x in sustituidas)
                    or any(x.match(c.nombre) for x in ignoradas)):
                continue
            elegidas[c.nombre] = c
        sustituidas += [_patron_nombre(p) for c in elegidas.values() for p in c.sustituye]
    for i, ajuste in ctx.ajustes:
        afectadas = [c for n, c in elegidas.items() if _patron_nombre(ajuste['nombre']).match(n)]
        if not afectadas:
            ctx.avisos.append(f'{DECLARACION}, comprobación {i}: no hay ninguna «{ajuste["nombre"]}» que ajustar '
                              '(sin orden, solo cambia una detectada o vista)')
        for c in afectadas:
            _ajustar(c, ajuste)
    return list(elegidas.values())


def _patron_nombre(p: str) -> re.Pattern:
    return re.compile(''.join('.*' if ch == '*' else re.escape(ch) for ch in p) + r'\Z')


# ── Lo declarado: .sf/comprobar.json ──
#
# {"comprobaciones": [
#    {"nombre": "e2e", "orden": "npm run e2e", "carpeta": "web", "cubre": ["web/src/**"], "plazo": 300},
#    {"nombre": "vitest (web)", "cubre": ["web/src/**", "web/package.json"]}],
#  "ignorar": ["npm run lint*"], "detectar": true}
#
# Con orden, la comprobación es del proyecto y manda sobre la vista o la detectada del mismo nombre. Sin orden, es
# un ajuste: cambia lo que cubre (cubre, o cubre_tambien para añadir), el grupo, el plazo o si abre un navegador de
# la detectada o vista que se llame así (el nombre admite *). En la orden, {python} es el intérprete del proyecto y
# {plugin} la carpeta del plugin sf. «ignorar» quita las que se llamen así, de cualquier fuente; «detectar»: false
# apaga la detección por el stack. Lo que no se entiende se avisa y no cuenta.

CAMPOS_DECLARADOS = {'nombre': str, 'orden': (str, list), 'grupo': str, 'carpeta': str, 'cubre': (list, type(None)),
                     'cubre_tambien': list, 'lector': str, 'plazo': (int, float), 'filtro': list, 'navegador': bool,
                     'sustituye': list, 'nota': str}
CAMPOS_AJUSTE = {'nombre', 'cubre', 'cubre_tambien', 'grupo', 'plazo', 'navegador', 'nota'}


def declaracion(ctx: Contexto) -> dict | None:
    """.sf/comprobar.json, leída una vez por vuelta; None si no hay o no se entiende (y entonces se avisa)."""
    if ctx._declaracion is None:
        ctx._declaracion = {}
        ruta = ctx.raiz / DECLARACION
        if ruta.is_file():
            try:
                datos = json.loads(ruta.read_text(encoding='utf-8'))
            except (OSError, ValueError) as e:
                datos = None
                ctx.avisos.append(f'{DECLARACION} no se entiende ({_corta(str(e), 80)}): no cuenta lo declarado')
            if datos is not None and not (isinstance(datos, dict)
                                          and isinstance(datos.get('comprobaciones', []), list)):
                ctx.avisos.append(f'{DECLARACION} no tiene la forma {{"comprobaciones": [...]}}: '
                                  'no cuenta lo declarado')
                datos = None
            ctx._declaracion = datos or {}
    return ctx._declaracion or None


def _error_declarada(e) -> str:
    """Qué le falta o le sobra a una comprobación declarada (o vista); '' si vale."""
    if not isinstance(e, dict):
        return 'no es un objeto'
    if not isinstance(e.get('nombre'), str) or not e['nombre'].strip():
        return 'le falta el nombre'
    for campo, valor in e.items():
        tipo = CAMPOS_DECLARADOS.get(campo)
        if tipo is None:
            return f'campo desconocido «{campo}»'
        if (isinstance(valor, bool) and campo == 'plazo') or not isinstance(valor, tipo):
            return f'«{campo}» no tiene el tipo que toca'
        if isinstance(valor, list) and not all(isinstance(x, str) for x in valor):
            return f'«{campo}» debe ser una lista de textos'
    if 'orden' in e:
        if not e['orden']:
            return 'la orden está vacía'
        if e.get('lector', 'generico') not in LECTORES:
            return f'lector desconocido «{e["lector"]}» (valen: {", ".join(sorted(LECTORES))})'
    else:
        sobran = sorted(set(e) - CAMPOS_AJUSTE)
        if sobran:
            return f'sin orden solo ajusta {", ".join(sorted(CAMPOS_AJUSTE - {"nombre"}))}; sobra «{sobran[0]}»'
    return ''


def _orden_con_marcas(orden: list[str] | str, carpeta: Path) -> list[str] | str:
    """La orden con {python} y {plugin} cambiados por sus rutas (entre comillas si es una cadena)."""
    valores = {'{python}': python_del_proyecto(carpeta), '{plugin}': str(PLUGIN)}
    if isinstance(orden, list):
        salida = []
        for x in orden:
            for marca, valor in valores.items():
                x = x.replace(marca, valor)
            salida.append(x)
        return salida
    for marca, valor in valores.items():
        citado = subprocess.list2cmdline([valor]) if WINDOWS else shlex.quote(valor)
        orden = orden.replace(marca, citado)
    return orden


def comprobacion_de(e: dict, raiz: Path) -> Comprobacion:
    """Una comprobación a partir de su definición (declarada o vista), ya validada."""
    carpeta = e.get('carpeta', '').strip('/')
    cubre = None if e.get('cubre') is None else list(e['cubre']) + list(e.get('cubre_tambien') or [])
    return Comprobacion(e['nombre'], e.get('grupo') or e['nombre'], _orden_con_marcas(e['orden'], raiz / carpeta),
                        carpeta, cubre, e.get('lector', 'generico'), filtro=e.get('filtro'),
                        plazo=int(e.get('plazo', PLAZO_PARTE)), navegador=bool(e.get('navegador', False)),
                        sustituye=list(e.get('sustituye') or []))


def fuente_declarada(ctx: Contexto) -> list[Comprobacion]:
    salida = []
    for i, e in enumerate((declaracion(ctx) or {}).get('comprobaciones') or [], 1):
        error = _error_declarada(e)
        if not error and e.get('carpeta') and not (ctx.raiz / e['carpeta']).is_dir():
            error = f'no existe la carpeta «{e["carpeta"]}»'
        if error:
            nombre = f' («{e["nombre"]}»)' if isinstance(e, dict) and isinstance(e.get('nombre'), str) else ''
            ctx.avisos.append(f'{DECLARACION}, comprobación {i}{nombre}: {error}; no cuenta')
        elif 'orden' in e:
            salida.append(comprobacion_de(e, ctx.raiz))
        else:
            ctx.ajustes.append((i, e))
    return salida


def _ajustar(c: Comprobacion, ajuste: dict) -> None:
    if 'cubre' in ajuste:
        c.cubre = list(ajuste['cubre']) if ajuste['cubre'] is not None else None
    if ajuste.get('cubre_tambien') and c.cubre is not None:
        c.cubre = c.cubre + [x for x in ajuste['cubre_tambien'] if x not in c.cubre]
    if 'grupo' in ajuste:
        c.grupo = ajuste['grupo']
    if 'plazo' in ajuste:
        c.plazo = int(ajuste['plazo'])
    if 'navegador' in ajuste:
        c.navegador = bool(ajuste['navegador'])
    if not c.origen.endswith('+declarado'):
        c.origen += '+declarado'


# ── Lo visto lanzar: sf/comprobaciones-vistas.json, en develop (decisión 457) ──
#
# Al acabar, la orden anota cada comprobación que lanzó: su origen, lo que cubre, cuánto tardó (la última vez y la
# media), cuántas veces, cuándo se lanzó y cuándo pasó por última vez. Las duraciones sirven de peso (lo que más
# tarda, primero, y qué archivos de pytest se parten). Lo lanzado con --lanzar, que no se declara ni se detecta, se
# anota entero (orden, carpeta, cubre, lector) y desde entonces es una fuente más (prioridad 20): corre en cada vuelta
# hasta que se olvida (--olvidar), se declara o deja de poderse lanzar. Las de otro origen no se reofrecen: su orden
# la da su fuente, que la tiene al día; se borran cuando su fuente ya no las da.
#
# En un proyecto con la SF (con .sf/ y develop), lo visto es de todo el proyecto: vive en sf/ de develop, compartido
# por todos sus worktrees y máquinas. Se hace commit en develop, sin cambiar la rama activa, solo cuando cambia lo que
# importa (la «estructura»: qué comprobaciones hay, lo que cubre cada una y las órdenes propias). Las duraciones y
# los resultados no: se guardan en la carpeta común de git (git rev-parse --git-common-dir), que comparten los
# worktrees sin ensuciar ninguna copia de trabajo, y viajan con el siguiente commit. Lo que se guarda describe
# develop: un cambio de una comprobación que viene de lo que esta copia tiene distinto de develop (la rama la cambia,
# o aún no tiene lo último de develop) no se anota hasta que llega a develop; así dos ramas no se lo cambian una a otra
# en cada vuelta. Si el commit no se puede hacer, lo que falta por guardar se queda también en la carpeta común («sin
# guardar»), la orden ya lo usa y se vuelve a intentar en la vuelta siguiente, aunque la caché salte los tests. Lo de
# antes (.sf/comprobaciones-vistas.json de cada worktree y de la carpeta principal, o la carpeta
# temporal) se pasa al nuevo sitio y se borra. Sin la SF (sin .sf/ o sin develop), todo va en la carpeta temporal.

VOLATILES = ('segundos', 'media', 'veces', 'lanzada', 'pasada', 'resultado')
DEFINICION = ('orden', 'grupo', 'carpeta', 'cubre', 'lector', 'plazo')
TITULO_VISTAS = 'Comprobar: lo visto lanzar, al día'


def _vistas_tmp(raiz: Path, tmp: Path) -> Path:
    clave = hashlib.sha256(str(raiz.resolve()).lower().encode('utf-8')).hexdigest()[:16]
    return tmp / f'vistas-{clave}.json'


def ruta_vistas(raiz: Path, tmp: Path) -> Path:
    """Dónde va lo visto sin la SF: la carpeta temporal. Con la SF, en develop (VISTAS) y lo pendiente en
    carpeta_comun()."""
    return _vistas_tmp(raiz, tmp)


def carpeta_comun(raiz: Path) -> Path | None:
    """La carpeta común de git, la misma desde todos los worktrees (la .git de la carpeta principal)."""
    codigo, salida = git(raiz, 'rev-parse', '--git-common-dir')
    if codigo or not salida.strip():
        return None
    p = Path(salida.strip())
    return (p if p.is_absolute() else raiz / p).resolve()


def compartido(raiz: Path) -> bool:
    """Si lo visto va en develop: un proyecto con la SF (.sf/) y con la rama develop."""
    return ((raiz / '.sf').is_dir() and carpeta_comun(raiz) is not None
            and git(raiz, 'rev-parse', '--verify', '-q', 'refs/heads/develop^{commit}')[0] == 0)


def _de_develop(raiz: Path) -> dict:
    codigo, texto = git(raiz, 'show', f'refs/heads/develop:{VISTAS}')
    try:
        datos = json.loads(texto) if codigo == 0 else {}
    except ValueError:
        datos = {}
    cs = datos.get('comprobaciones') if isinstance(datos, dict) else None
    return {n: e for n, e in cs.items() if isinstance(e, dict)} if isinstance(cs, dict) else {}


def _rutas_antiguas(raiz: Path, tmp: Path) -> list[Path]:
    """Lo visto de antes de la decisión 457: .sf/ de esta copia y de la carpeta principal, y la carpeta temporal."""
    rutas = [raiz / VISTAS_ANTES]
    comun = carpeta_comun(raiz)
    if comun is not None and comun.name == '.git':
        rutas.append(comun.parent / VISTAS_ANTES)
    rutas.append(_vistas_tmp(raiz, tmp))
    vistas_ = []
    for r in rutas:
        if r.is_file() and not any(r.resolve() == x.resolve() for x in vistas_):
            vistas_.append(r)
    return vistas_


def _con_volatiles(antes: dict | None, e: dict) -> dict:
    """Lo anotado de una comprobación, con las duraciones y el resultado que ya tenía."""
    return {**{k: x for k, x in (antes or {}).items() if k in VOLATILES}, **e}


@dataclass
class Visto:
    """Lo visto de un proyecto con la SF: lo de develop (base), lo pendiente de viajar (duraciones y resultados, por
    nombre), lo de antes (antiguas), aún sin pasar, y lo que una vuelta anterior no pudo guardar en develop
    (sin_guardar: lo anotado de cada una, o None si había que quitarla)."""
    base: dict
    pendiente: dict
    antiguas: dict
    rutas_antiguas: list[Path]
    ruta_pendiente: Path
    sin_guardar: dict = field(default_factory=dict)

    def al_guardar(self) -> dict:
        """Lo de develop, con lo que no se pudo guardar."""
        cs = {n: dict(e) for n, e in self.base.items()}
        for n, e in self.sin_guardar.items():
            if e is None:
                cs.pop(n, None)
            else:
                cs[n] = _con_volatiles(cs.get(n), e)
        return cs

    def todo(self) -> dict:
        """Lo que la orden usa: lo de develop, con lo sin guardar, las propias de antes y las duraciones al día."""
        cs = self.al_guardar()
        for n, e in self.antiguas.items():
            if n in self.sin_guardar and self.sin_guardar[n] is None:
                continue
            destino = cs.get(n)
            if destino is None:
                destino = cs[n] = dict(e) if e.get('origen') == 'visto' else {}
            for k in VOLATILES:
                if k in e and k not in destino:
                    destino[k] = e[k]
        for n, v in self.pendiente.items():
            cs.setdefault(n, {}).update(v)
        return cs


def cargar_visto(raiz: Path, tmp: Path) -> Visto:
    comun = carpeta_comun(raiz)
    ruta_p = comun / 'sf-comprobaciones-vistas.json'
    guardado = leer_cache(ruta_p)
    p = guardado.get('comprobaciones')
    sin_guardar = guardado.get('sin_guardar')
    sin_guardar = {n: e for n, e in sin_guardar.items() if e is None or isinstance(e, dict)} \
        if isinstance(sin_guardar, dict) else {}
    pendiente = {n: {k: v[k] for k in VOLATILES if k in v} for n, v in (p or {}).items() if isinstance(v, dict)}
    antiguas: dict = {}
    rutas = _rutas_antiguas(raiz, tmp)
    for r in rutas:
        for n, e in (leer_cache(r).get('comprobaciones') or {}).items():
            if isinstance(e, dict) and n not in antiguas:
                antiguas[n] = e
    return Visto(_de_develop(raiz), pendiente, antiguas, rutas, ruta_p, sin_guardar)


def leer_vistas(raiz: Path, tmp: Path) -> dict:
    """Lo visto: con la SF, lo de develop con lo pendiente; sin ella, lo de la carpeta temporal."""
    if compartido(raiz):
        return {'comprobaciones': cargar_visto(raiz, tmp).todo()}
    datos = leer_cache(_vistas_tmp(raiz, tmp))
    if not isinstance(datos.get('comprobaciones'), dict):
        datos['comprobaciones'] = {}
    return datos


def vistas(ctx: Contexto) -> dict:
    if ctx._vistas is None:
        ctx._vistas = leer_vistas(ctx.raiz, ctx.carpeta_tmp)
    return ctx._vistas


def definicion(c: Comprobacion) -> dict:
    """Lo que hace falta para volver a lanzar una comprobación vista."""
    d = {'orden': c.orden, 'grupo': c.grupo, 'carpeta': c.carpeta, 'cubre': c.cubre, 'lector': c.lector}
    if c.plazo != PLAZO_PARTE:
        d['plazo'] = c.plazo
    return d


def fuente_vista(ctx: Contexto) -> list[Comprobacion]:
    salida = []
    for nombre, v in sorted(vistas(ctx)['comprobaciones'].items()):
        if not isinstance(v, dict) or v.get('origen') != 'visto':
            continue
        e = {'nombre': nombre, **{k: v[k] for k in DEFINICION if k in v}}
        if _error_declarada(e) or 'orden' not in e or (e.get('carpeta') and not (ctx.raiz / e['carpeta']).is_dir()):
            continue
        salida.append(comprobacion_de(e, ctx.raiz))
    return salida


def duraciones_vistas(ctx: Contexto) -> dict[str, float]:
    return {n: float(v['segundos']) for n, v in vistas(ctx)['comprobaciones'].items()
            if isinstance(v, dict) and isinstance(v.get('segundos'), (int, float))}


def _al_dia(antes: dict, r, ahora: str) -> dict:
    """Las duraciones y el resultado de una comprobación, con lo de esta vez."""
    e = dict(antes)
    if not r.problema:
        veces = e.get('veces') if isinstance(e.get('veces'), int) else 0
        media = float(e['media']) if isinstance(e.get('media'), (int, float)) else r.segundos
        n = min(veces, 9)  # la media de las diez últimas, más o menos
        e.update(segundos=round(r.segundos, 1), media=round((media * n + r.segundos) / (n + 1), 1), veces=veces + 1)
    elif r.sin_terminar:  # tarda al menos esto: sin anotarlo, la vez siguiente se repartiría igual de mal
        antes_ = e.get('segundos') if isinstance(e.get('segundos'), (int, float)) else 0
        e['segundos'] = max(antes_, round(r.segundos, 1))
    e['lanzada'] = ahora
    if r.ok:
        e['pasada'] = ahora
    e['resultado'] = 'pasa' if r.ok else (r.problema or 'falla')
    return e


def registro(c: Comprobacion) -> dict:
    """Lo que se anota de una comprobación, sin sus duraciones: entera si es propia; si no, su origen, su grupo, lo
    que cubre y su archivo de tests."""
    origen = c.origen.split('+')[0]
    if origen == 'visto':
        return {'origen': origen, **definicion(c)}
    e = {'origen': origen, 'grupo': c.grupo, 'cubre': c.cubre}
    if c.archivo:
        e['archivo'] = f'{c.carpeta}/{c.archivo}' if c.carpeta else c.archivo
    return e


def estructura(cs: dict) -> str:
    """Lo que importa de lo visto, lo que pide commit: qué comprobaciones hay, lo que cubre cada una y las órdenes
    propias enteras."""
    return json.dumps({n: {k: e.get(k) for k in (DEFINICION if e.get('origen') == 'visto' else ('cubre',))}
                       for n, e in cs.items() if e.get('origen')}, sort_keys=True, ensure_ascii=False)


def _patrones(e: dict) -> list[str] | None:
    """Los archivos de los que depende lo anotado de una comprobación; None si no se sabe (todos)."""
    cubre, archivo = e.get('cubre'), e.get('archivo')
    if cubre is None and not archivo:
        return None
    return list(cubre or []) + ([archivo] if archivo else [])


def afectada(difiere: list[str], *entradas: dict | None) -> bool:
    """Si lo anotado de una comprobación puede venir de lo que esta copia tiene distinto de develop."""
    if not difiere:
        return False
    regex = []
    for e in entradas:
        if e is None:
            continue
        p = _patrones(e)
        if p is None:
            return True
        regex += [patron(x) for x in p]
    return any(x.match(r) for r in difiere for x in regex)


def _cola():
    import importlib.util
    ruta = PLUGIN / 'tools' / 'cola.py'
    if not ruta.is_file():
        raise FileNotFoundError(f'no está {ruta_visible(ruta)}; con el plugin sf activo, /reload-plugins rehace la '
                                'copia de comprobar.py')
    spec = importlib.util.spec_from_file_location('cola_sf', ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _worktree_de_develop(raiz: Path) -> Path | None:
    """La copia de trabajo que tiene develop activa, si alguna la tiene."""
    _, salida = git(raiz, 'worktree', 'list', '--porcelain')
    for bloque in re.split(r'\n\s*\n', salida.replace('\r\n', '\n')):
        lineas = bloque.split('\n')
        if 'branch refs/heads/develop' in lineas:
            m = re.search(r'^worktree (.+)$', bloque, re.M)
            if m and Path(m.group(1)).is_dir():
                return Path(m.group(1))
    return None


def titulo_vistas(antes: dict, despues: dict) -> str:
    nuevas = [n for n in despues if despues[n].get('origen') and n not in antes]
    quitadas = [n for n in antes if antes[n].get('origen') and n not in despues]
    cambian = [n for n in despues if n in antes and estructura({n: antes[n]}) != estructura({n: despues[n]})]
    partes = [f'{len(x)} {p if len(x) > 1 else s}' for x, s, p in
              ((nuevas, 'nueva', 'nuevas'), (quitadas, 'quitada', 'quitadas'), (cambian, 'cambia', 'cambian'))
              if x]
    return TITULO_VISTAS + (f' ({", ".join(partes)})' if partes else '')


def commit_vistas(raiz: Path, contenido: dict, titulo: str) -> str:
    """El commit de lo visto en develop, sin cambiar la rama activa (con commit_en_develop de cola.py). Si develop está
    activa en una copia de trabajo, el commit se hace allí, normal. Devuelve su hash corto; Rechazo si no se pudo."""
    cola = _cola()
    coautor = cola.configuracion(raiz).get('coautor')
    mensaje = titulo + (f'\n\n{coautor}' if coautor else '')
    datos = (json.dumps(contenido, ensure_ascii=False, indent=1) + '\n').encode('utf-8')
    donde = _worktree_de_develop(raiz)
    _, hash_ = cola.commit_en_develop(donde or raiz, 'develop' if donde else 'otra', {VISTAS: datos}, mensaje)
    return hash_


def _guardar_pendiente(ruta: Path, pendiente: dict, sin_guardar: dict | None = None) -> None:
    if pendiente or sin_guardar:
        datos = {'version': 1, 'comprobaciones': dict(sorted(pendiente.items()))}
        if sin_guardar:
            datos['sin_guardar'] = dict(sorted(sin_guardar.items()))
        guardar_cache(ruta, datos)
    else:
        ruta.unlink(missing_ok=True)


def _falta_guardar(base: dict, nuevo: dict) -> dict:
    """Lo que cambia entre lo de develop y lo que se quería guardar, sin duraciones: None, lo que se quita."""
    return {n: {k: x for k, x in nuevo[n].items() if k not in VOLATILES} if n in nuevo else None
            for n in {*base, *nuevo}
            if estructura({n: base.get(n, {})}) != estructura({n: nuevo.get(n, {})})}


def _motivo(e: Exception) -> str:
    """Por qué falló algo, en una línea."""
    if isinstance(e, OSError):
        return _corta(str(e.strerror or e), 300)
    return _corta(str(e) if type(e).__name__ == 'Rechazo' else f'{type(e).__name__}: {e}', 300)


def anotar_compartido(ctx: Contexto, resultados: list, olvidar_: str | None = None) -> bool:
    """Anota lo lanzado (o olvida una propia) en lo visto de develop. Lee develop otra vez si otra vuelta hizo su
    commit mientras tanto. Si no se puede guardar, lo avisa y lo deja para la vuelta siguiente. Devuelve si había algo
    que olvidar; OSError si ni siquiera se pudo dejar para después."""
    difiere = ctx.proyecto.distinto_de_develop()
    ahora = datetime.datetime.now().isoformat(timespec='seconds')
    actuales = None if ctx.comprobaciones is None else {c.nombre for c in ctx.comprobaciones}
    error = ''
    for _ in range(3):
        v = cargar_visto(ctx.raiz, ctx.carpeta_tmp)
        nuevo = v.al_guardar()
        for c in ctx.comprobaciones or []:  # lo que no se pudo guardar, como lo da hoy su fuente
            if c.nombre in v.sin_guardar and not afectada(difiere, registro(c)):
                nuevo[c.nombre] = _con_volatiles(v.base.get(c.nombre), registro(c))
        pendiente = {n: dict(x) for n, x in v.pendiente.items()}
        for n, e in v.antiguas.items():  # lo de antes: las propias, enteras; de las demás, sus duraciones
            if n in v.sin_guardar and v.sin_guardar[n] is None:
                continue
            if e.get('origen') == 'visto' and n not in nuevo:
                nuevo[n] = {k: e[k] for k in ('origen', *DEFINICION) if k in e}
            if n not in pendiente and not any(k in v.base.get(n, {}) for k in VOLATILES):
                vol = {k: e[k] for k in VOLATILES if k in e}
                if vol:
                    pendiente[n] = vol
        habia = olvidar_ is not None and (nuevo.pop(olvidar_, None) is not None)
        if olvidar_ is not None:
            habia = (pendiente.pop(olvidar_, None) is not None) or habia
        for r in resultados:
            c = r.comprobacion
            visto = c.origen.split('+')[0] == 'visto'
            if visto and r.problema.startswith('no se pudo lanzar'):
                nuevo.pop(c.nombre, None)  # una orden que ya no existe no se reofrece
                pendiente.pop(c.nombre, None)
                continue
            antes = nuevo.get(c.nombre)
            pendiente[c.nombre] = _al_dia({**_con_volatiles(antes, {}), **pendiente.get(c.nombre, {})}, r, ahora)
            reg = registro(c)
            if visto or not afectada(difiere, antes, reg):
                nuevo[c.nombre] = _con_volatiles(antes, reg)
        if actuales is not None:  # las que su fuente ya no da, fuera (las propias se quedan)
            for n in [n for n, e in nuevo.items() if n not in actuales and e.get('origen') != 'visto'
                      and not afectada(difiere, e)]:
                del nuevo[n]
            for n in [n for n in pendiente if n not in nuevo and n not in actuales]:
                del pendiente[n]
        try:
            if estructura(nuevo) != estructura(v.base):
                contenido = {'version': 2, 'comprobaciones': {n: {**e, **pendiente.get(n, {})}
                                                              for n, e in sorted(nuevo.items())}}
                ctx.en_develop = commit_vistas(ctx.raiz, contenido, titulo_vistas(v.base, nuevo))
                pendiente = {n: x for n, x in pendiente.items() if n not in nuevo}
            _guardar_pendiente(v.ruta_pendiente, pendiente)
        except Exception as e:  # nada de esto cambia el resultado de las pruebas: se avisa y queda para después
            error = _motivo(e)
            if type(e).__name__ == 'Rechazo':  # de cola.py: develop cambió mientras tanto, o git no pudo
                continue
            break
        for r in v.rutas_antiguas:
            r.unlink(missing_ok=True)
        ctx._vistas = {'comprobaciones': Visto(nuevo if ctx.en_develop else v.base, pendiente, {}, [],
                                               v.ruta_pendiente).todo()}
        return habia
    sin_guardar = {} if ctx.en_develop else _falta_guardar(v.base, nuevo)
    try:
        _guardar_pendiente(v.ruta_pendiente, pendiente, sin_guardar)
    except OSError as e:
        raise OSError(f'{error}; tampoco se pudo dejar para la próxima vuelta: {_motivo(e)}') from e
    ctx.avisos.append(f'no se pudo anotar lo visto en develop ({error}): se intentará en la próxima vuelta')
    v.pendiente, v.sin_guardar = pendiente, sin_guardar
    ctx._vistas = {'comprobaciones': v.todo()}
    return habia


def anotar_vistas(ctx: Contexto, resultados: list) -> None:
    """Anota lo lanzado en lo visto: con la SF, en develop; sin ella, en la carpeta temporal."""
    if compartido(ctx.raiz):
        anotar_compartido(ctx, resultados)
        return
    ruta = _vistas_tmp(ctx.raiz, ctx.carpeta_tmp)
    datos = leer_vistas(ctx.raiz, ctx.carpeta_tmp)
    cs = datos['comprobaciones']
    ahora = datetime.datetime.now().isoformat(timespec='seconds')
    for r in resultados:
        c = r.comprobacion
        visto = c.origen.split('+')[0] == 'visto'
        if visto and r.problema.startswith('no se pudo lanzar'):
            cs.pop(c.nombre, None)
            continue
        antes = cs.get(c.nombre) if isinstance(cs.get(c.nombre), dict) else {}
        cs[c.nombre] = {**_al_dia({k: x for k, x in antes.items() if k in VOLATILES}, r, ahora), **registro(c)}
    if ctx.comprobaciones is not None:
        actuales = {c.nombre for c in ctx.comprobaciones}
        for n in [n for n, v in cs.items()
                  if n not in actuales and not (isinstance(v, dict) and v.get('origen') == 'visto')]:
            del cs[n]
    datos['version'] = 2
    datos['comprobaciones'] = dict(sorted(cs.items()))
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        guardar_cache(ruta, datos)
    except OSError as e:
        ctx.avisos.append(f'no se pudo anotar lo visto en {ruta.name}: {e.strerror or e}')
    ctx._vistas = datos


registrar_fuente(10, 'declarado', fuente_declarada)
registrar_fuente(20, 'visto', fuente_vista)
AL_TERMINAR.append(anotar_vistas)


# ── Detección por el stack ──

def ejecutable(nombre: str, *carpetas: Path) -> str | None:
    """Un ejecutable de node_modules/.bin o del sistema."""
    for c in carpetas:
        for sufijo in (('.cmd', '.exe', '') if WINDOWS else ('',)):
            p = c / 'node_modules' / '.bin' / (nombre + sufijo)
            if p.is_file():
                return str(p)
    return None


def detectar(ctx: Contexto) -> list[Comprobacion]:
    salida: list[Comprobacion] = []
    for detector in DETECTORES:
        salida += detector(ctx)
    return salida


def _carpeta(ruta: str) -> str:
    """La carpeta de un archivo, relativa a la raíz ('' en la raíz)."""
    return ruta.rsplit('/', 1)[0] if '/' in ruta else ''


def _mirable(ruta: str) -> bool:
    return not any(parte in SIN_MIRAR for parte in ruta.split('/')[:-1])


# Python

_PYTHON_OK: dict[str, bool] = {}


def python_del_proyecto(carpeta: Path) -> str:
    for venv in ('.venv', 'venv'):
        for p in (carpeta / venv / 'Scripts' / 'python.exe', carpeta / venv / 'bin' / 'python'):
            if p.is_file():
                return str(p)
    return sys.executable


def tiene_pytest(python: str) -> bool:
    if python not in _PYTHON_OK:
        r = subprocess.run([python, '-c', 'import pytest'], capture_output=True)
        _PYTHON_OK[python] = r.returncode == 0
    return _PYTHON_OK[python]


CONFIG_PYTHON = ('pyproject.toml', 'pytest.ini', 'setup.cfg', 'tox.ini')
ES_TEST_PY = re.compile(r'(^|/)(test_[^/]*|[^/]*_test)\.py$')


def detectar_python(ctx: Contexto) -> list[Comprobacion]:
    proyecto = ctx.proyecto
    tests = [r for r in proyecto.archivos if ES_TEST_PY.search(r) and _mirable(r)]
    if not tests:
        return []
    indice = Indice(proyecto)
    salida = []
    for t in tests:
        texto = _leer(ctx.raiz / t)
        if not re.search(r'\bunittest\b|\bpytest\b|^\s*def test', texto, re.M):
            continue
        carpeta = _raiz_python(ctx.raiz, t)
        python = python_del_proyecto(ctx.raiz / carpeta)
        desde = Path(t).relative_to(carpeta).as_posix() if carpeta else t
        dir_test = Path(t).parent.as_posix()
        grupo = f'tests de Python ({dir_test})' if dir_test != '.' else 'tests de Python'
        cubre = indice.cubre_test(t)
        if cubre is not None:
            cubre += [f'{carpeta}/{c}' if carpeta else c for c in CONFIG_PYTHON]
            cubre += [p for p in _conftests(t)]
        n = max(1, len(re.findall(r'^\s*(?:async\s+)?def test', texto, re.M)))
        if tiene_pytest(python):
            orden = [python, '-X', 'utf8', '-m', 'pytest', '-q', '-rfE', '--tb=short', '--color=no',
                     '-p', 'no:cacheprovider', '--durations=0', '--durations-min=0.5', desde]
            salida.append(Comprobacion(f'pytest {t}', grupo, orden, carpeta, cubre, 'pytest', 'archivo',
                                       archivo=desde, peso=0.4 * n))
        else:
            orden = [python, '-X', 'utf8', '-m', 'unittest', 'discover', '-s', str(Path(desde).parent),
                     '-p', Path(t).name, '-t', str(Path(desde).parent)]
            salida.append(Comprobacion(f'unittest {t}', grupo, orden, carpeta, cubre, 'unittest',
                                       archivo=desde, peso=0.4 * n))
    return salida


def _raiz_python(raiz: Path, test: str) -> str:
    """La carpeta del proyecto de Python de un test: la más cercana con su configuración; si no, la raíz."""
    partes = Path(test).parts[:-1]
    for i in range(len(partes), 0, -1):
        carpeta = Path(*partes[:i])
        if any((raiz / carpeta / c).is_file() for c in CONFIG_PYTHON):
            return carpeta.as_posix()
    return ''


def _conftests(test: str) -> list[str]:
    partes = Path(test).parts[:-1]
    return [Path(*partes[:i], 'conftest.py').as_posix() for i in range(len(partes) + 1)]


def detectar_ruff(ctx: Contexto) -> list[Comprobacion]:
    pyproject = _leer(ctx.raiz / 'pyproject.toml')
    if '[tool.ruff' not in pyproject and not any((ctx.raiz / c).is_file() for c in ('ruff.toml', '.ruff.toml')):
        return []
    ruff = shutil.which('ruff', path=str(Path(python_del_proyecto(ctx.raiz)).parent)) or shutil.which('ruff')
    if not ruff:
        return []
    return [Comprobacion('ruff', 'ruff', [ruff, 'check', '.', '--output-format', 'concise'], '',
                         ['**/*.py', '**/*.pyi', 'pyproject.toml', 'ruff.toml', '.ruff.toml'], 'ruff', peso=2)]


def _leer(ruta: Path) -> str:
    try:
        return ruta.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return ''


class Indice:
    """Lo que nombra cada archivo de Python del proyecto, para saber qué cubre un test.

    De cada archivo se leen sus importaciones (de módulos del proyecto), las rutas que construye desde __file__
    (Path(__file__).resolve().parents[1] / 'tools' / 'cola.py', y las constantes hechas de otras), los glob,
    rglob e iterdir sobre esas rutas (que dan un patrón), las rutas pasadas a os.walk o os.listdir y los nombres de
    archivo que escribe ('estilo_documento.css'). Los glob sobre algo que no sale de __file__ (una carpeta
    temporal) no cuentan. Se sigue de forma transitiva por los .py del proyecto que nombra."""

    MARCAS = ('glob', 'rglob', 'iterdir')

    def __init__(self, proyecto: Proyecto):
        self.proyecto = proyecto
        self.raiz = proyecto.raiz.resolve()
        self.por_nombre: dict[str, list[str]] = {}
        self.por_modulo: dict[str, list[str]] = {}
        for r in proyecto.archivos:
            nombre = r.rsplit('/', 1)[-1]
            self.por_nombre.setdefault(nombre, []).append(r)
            if nombre.endswith('.py'):
                modulo = r.rsplit('/', 2)[-2] if nombre == '__init__.py' and '/' in r else nombre[:-3]
                self.por_modulo.setdefault(modulo, []).append(r)
        self._nombra: dict[str, tuple[set[str], set[str]]] = {}

    def cubre_test(self, test: str) -> list[str] | None:
        """Lo que nombra el test y, de forma transitiva, lo que nombran los módulos del proyecto que usa y sus
        conftest.py (las fixtures de pytest suelen ser las que importan la aplicación)."""
        conftests = {c for c in _conftests(test) if c in self.proyecto.estado}
        archivos, patrones = {test} | conftests, set()
        pendientes, vistos = [test, *sorted(conftests)], set()
        while pendientes:
            r = pendientes.pop()
            if r in vistos:
                continue
            vistos.add(r)
            a, p = self.nombra(r)
            archivos |= a
            patrones |= p
            pendientes += [x for x in a if x.endswith('.py') and x not in vistos]
        if archivos <= {test} | conftests and not patrones:
            return None
        return sorted(archivos) + sorted(patrones)

    def nombra(self, r: str) -> tuple[set[str], set[str]]:
        if r in self._nombra:
            return self._nombra[r]
        archivos: set[str] = set()
        patrones: set[str] = set()
        self._nombra[r] = (archivos, patrones)
        try:
            arbol = ast.parse(_leer(self.proyecto.raiz / r))
        except (SyntaxError, ValueError):
            return archivos, patrones
        rutas = _Rutas(self.proyecto.raiz / r, arbol)
        for n in ast.walk(arbol):
            if isinstance(n, ast.Import):
                for a in n.names:
                    for parte in a.name.split('.'):
                        archivos.update(self.por_modulo.get(parte, ()))
            elif isinstance(n, ast.ImportFrom):
                for parte in (n.module or '').split('.') + [a.name for a in n.names]:
                    archivos.update(self.por_modulo.get(parte, ()))
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 300:
                for nombre in re.findall(r'[\w.-]+\.[A-Za-z][A-Za-z0-9]{0,7}\b', n.value):
                    archivos.update(self.por_nombre.get(nombre.rsplit('/', 1)[-1], ()))
            elif isinstance(n, ast.Call):
                f = n.func
                if isinstance(f, ast.Attribute) and f.attr in self.MARCAS:
                    base = rutas.valor(f.value)
                    if base is not None:
                        patron_arg = n.args[0].value if n.args and isinstance(n.args[0], ast.Constant) else '*'
                        rel = self._relativa(base)
                        if rel is not None and isinstance(patron_arg, str):
                            pre = f'{rel}/' if rel else ''
                            patrones.add(pre + ('**/' if f.attr == 'rglob' else '') + patron_arg)
                elif (isinstance(f, ast.Attribute) and f.attr in ('walk', 'listdir', 'scandir')
                      and isinstance(f.value, ast.Name) and f.value.id == 'os' and n.args):
                    base = rutas.valor(n.args[0])
                    rel = self._relativa(base) if base is not None else None
                    if rel is not None:
                        patrones.add(f'{rel}/**' if rel else '**')
        for valor in rutas.todas():
            rel = self._relativa(valor)
            if rel and rel in self.proyecto.estado:
                archivos.add(rel)
        archivos.discard(r)
        return archivos, patrones

    def _relativa(self, ruta: Path) -> str | None:
        try:
            rel = Path(os.path.normpath(str(ruta))).relative_to(self.raiz)
        except ValueError:
            try:
                rel = Path(os.path.normpath(str(ruta))).relative_to(self.proyecto.raiz)
            except ValueError:
                return None
        return '' if str(rel) == '.' else rel.as_posix()


class _Rutas:
    """Evalúa, sin ejecutar nada, las rutas que un archivo construye desde __file__."""

    def __init__(self, archivo: Path, arbol: ast.AST):
        self.archivo = Path(os.path.abspath(str(archivo)))
        self.nombres: dict[str, Path] = {}
        self.valores: list[Path] = []
        cuerpo = getattr(arbol, 'body', [])
        otras = [n for n in ast.walk(arbol) if isinstance(n, ast.Assign)]
        for n in [x for x in cuerpo if isinstance(x, ast.Assign)] + otras:
            if len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                nombre = n.targets[0].id
                v = self.valor(n.value)
                if v is not None and nombre not in self.nombres:
                    self.nombres[nombre] = v
        for n in ast.walk(arbol):
            if isinstance(n, (ast.BinOp, ast.Call)):
                v = self.valor(n)
                if v is not None:
                    self.valores.append(v)

    def todas(self) -> list[Path]:
        return self.valores + list(self.nombres.values())

    def valor(self, n: ast.AST) -> Path | None:
        if isinstance(n, ast.Name):
            if n.id == '__file__':
                return self.archivo
            return self.nombres.get(n.id)
        if isinstance(n, ast.Call):
            f = n.func
            nombre = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ''
            if nombre in ('Path', 'PurePath') and len(n.args) == 1:
                return self.valor(n.args[0])
            if isinstance(f, ast.Attribute) and f.attr in ('resolve', 'absolute') and not n.args:
                return self.valor(f.value)
            if isinstance(f, ast.Attribute) and f.attr == 'joinpath':
                base = self.valor(f.value)
                partes = [a.value for a in n.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                return base.joinpath(*partes) if base is not None and len(partes) == len(n.args) else None
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Attribute) and f.value.attr == 'path':
                if f.attr in ('dirname',) and n.args:
                    v = self.valor(n.args[0])
                    return v.parent if v is not None else None
                if f.attr in ('abspath', 'realpath', 'normpath') and n.args:
                    return self.valor(n.args[0])
                if f.attr == 'join' and n.args:
                    base = self.valor(n.args[0])
                    resto = [a.value for a in n.args[1:] if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                    return base.joinpath(*resto) if base is not None and len(resto) == len(n.args) - 1 else None
            return None
        if isinstance(n, ast.Attribute) and n.attr == 'parent':
            v = self.valor(n.value)
            return v.parent if v is not None else None
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Attribute) and n.value.attr == 'parents':
            v = self.valor(n.value.value)
            indice = n.slice.value if isinstance(n.slice, ast.Constant) else None  # 3.9+: el índice va tal cual
            if v is not None and isinstance(indice, int) and 0 <= indice < len(v.parents):
                return v.parents[indice]
            return None
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
            v = self.valor(n.left)
            if v is not None and isinstance(n.right, ast.Constant) and isinstance(n.right.value, str):
                return v / n.right.value
        return None


# Node

ES_TEST_BUN = re.compile(r'(^|/)[^/]+[._-](test|spec)\.(ts|tsx|js|jsx|mjs|cjs)$')
LOCKS = (('pnpm-lock.yaml', 'pnpm'), ('yarn.lock', 'yarn'), ('bun.lockb', 'bun'), ('bun.lock', 'bun'))
SCRIPT_DIRECTO = re.compile(r'^\s*(vitest(?:\s+run)?|jest|playwright\s+test)(\s+[^&|;<>]*)?\s*$')


def gestor(raiz: Path, carpeta: Path) -> str:
    for c in (carpeta, raiz):
        for lock, nombre in LOCKS:
            if (c / lock).is_file():
                return nombre
    return 'npm'


def detectar_node(ctx: Contexto) -> list[Comprobacion]:
    salida = []
    for r in ctx.proyecto.archivos:
        if not (r == 'package.json' or r.endswith('/package.json')) or not _mirable(r) or r.count('/') > 3:
            continue
        try:
            paquete = json.loads(_leer(ctx.raiz / r))
        except ValueError:
            continue
        if not isinstance(paquete, dict):
            continue
        carpeta = Path(r).parent.as_posix()
        carpeta = '' if carpeta == '.' else carpeta
        dir_abs = ctx.raiz / carpeta
        donde = f' ({carpeta})' if carpeta else ''
        pm = gestor(ctx.raiz, dir_abs)
        pm_exe = shutil.which(pm) or pm
        scripts = paquete.get('scripts') if isinstance(paquete.get('scripts'), dict) else {}
        deps = {**(paquete.get('dependencies') or {}), **(paquete.get('devDependencies') or {})}
        test = str(scripts.get('test') or '')
        lanza_playwright = any('playwright test' in str(s) for s in scripts.values())
        if test and 'no test specified' not in test:
            salida.append(_node_test(ctx, test, pm_exe, carpeta, dir_abs, donde))
        elif pm == 'bun' and any(ES_TEST_BUN.search(x) for x in ctx.proyecto.archivos
                                 if (not carpeta or x.startswith(carpeta + '/')) and _mirable(x)):
            salida.append(Comprobacion(f'bun test{donde}', f'tests de bun{donde}', [pm_exe, 'test'], carpeta,
                                       lector='bun', peso=20))
        for nombre in ('typecheck', 'type-check', 'check-types', 'types'):
            if nombre in scripts:
                salida.append(Comprobacion(f'{pm} run {nombre}{donde}', f'{nombre}{donde}',
                                           [pm_exe, 'run', nombre], carpeta, lector='tsc', peso=8))
                break
        else:
            tsc = ejecutable('tsc', dir_abs, ctx.raiz)
            if (dir_abs / 'tsconfig.json').is_file() and tsc:
                pre = f'{carpeta}/' if carpeta else ''
                cubre = [f'{pre}**/*.{{ts,tsx,mts,cts}}', f'{pre}**/tsconfig*.json', f'{pre}package.json']
                salida.append(Comprobacion(f'tsc{donde}', f'tsc{donde}', [tsc, '--noEmit', '-p', '.'], carpeta,
                                           cubre, 'tsc', peso=8))
        if 'lint' in scripts:
            salida.append(Comprobacion(f'{pm} run lint{donde}', f'lint{donde}', [pm_exe, 'run', 'lint'], carpeta,
                                       peso=6))
        config_pw = any((dir_abs / f'playwright.config.{e}').is_file() for e in ('ts', 'js', 'mjs', 'cjs', 'mts'))
        if config_pw and not lanza_playwright and ('@playwright/test' in deps or ejecutable('playwright', dir_abs)):
            pw = ejecutable('playwright', dir_abs, ctx.raiz)
            if pw:
                salida.append(Comprobacion(f'playwright{donde}', f'Playwright{donde}',
                                           [pw, 'test', '--reporter=line'], carpeta, lector='playwright',
                                           filtro=['--only-changed={base}'], navegador=True, peso=60))
    return salida


def _node_test(ctx: Contexto, test: str, pm_exe: str, carpeta: str, dir_abs: Path, donde: str) -> Comprobacion:
    m = SCRIPT_DIRECTO.match(test)
    if m:
        partes = m.group(1).split()
        resto = (m.group(2) or '').split()
        exe = ejecutable(partes[0], dir_abs, ctx.raiz)
        if exe:
            if partes[0] == 'vitest':
                return Comprobacion(f'vitest{donde}', f'tests de vitest{donde}', [exe, 'run', *resto], carpeta,
                                    lector='vitest', filtro=['--changed', '{base}'], peso=20)
            if partes[0] == 'jest':
                return Comprobacion(f'jest{donde}', f'tests de jest{donde}', [exe, *resto, '--ci'], carpeta,
                                    lector='jest', filtro=['--changedSince={base}'], peso=20)
            return Comprobacion(f'playwright{donde}', f'Playwright{donde}',
                                [exe, 'test', *resto, '--reporter=line'], carpeta, lector='playwright',
                                filtro=['--only-changed={base}'], navegador=True, peso=60)
    lector = 'vitest' if 'vitest' in test else 'jest' if 'jest' in test else (
        'playwright' if 'playwright' in test else 'generico')
    # «bun test» es el runner de bun, no el script: el script se lanza con «bun run test»
    orden = [pm_exe, 'run', 'test'] if Path(pm_exe).stem.lower() == 'bun' else [pm_exe, 'test']
    return Comprobacion(f'test{donde}', f'test{donde}', orden, carpeta, lector=lector,
                        navegador=lector == 'playwright', peso=20)


# Plugins de Claude Code

def detectar_plugins(ctx: Contexto) -> list[Comprobacion]:
    claude = shutil.which('claude')
    if not claude:
        return []
    salida = []
    for r in ctx.proyecto.archivos:
        if not r.endswith('.claude-plugin/plugin.json') or not _mirable(r):
            continue
        carpeta = Path(r).parent.parent.as_posix()
        carpeta = '' if carpeta == '.' else carpeta
        pre = f'{carpeta}/' if carpeta else ''
        donde = f' ({carpeta})' if carpeta else ''
        salida.append(Comprobacion(f'claude plugin validate{donde}', f'claude plugin validate{donde}',
                                   [claude, 'plugin', 'validate', carpeta or '.', '--json'], '',
                                   [f'{pre}.claude-plugin/**', f'{pre}hooks/**', f'{pre}skills/**/SKILL.md',
                                    f'{pre}commands/**', f'{pre}agents/**', f'{pre}*.json', f'{pre}types/**',
                                    f'{pre}README.md'], 'claude_validate', peso=3))
        pruebas = [x for x in ctx.proyecto.archivos if x.startswith(pre) and re.search(r'\.test\.tsx?$', x)]
        if pruebas:
            salida.append(Comprobacion(f'claude plugin test{donde}', f'claude plugin test{donde}',
                                       [claude, 'plugin', 'test', carpeta or '.'], '',
                                       [f'{pre}**/*.{{ts,tsx,js,mjs,cjs,json}}'], 'claude_test', peso=70))
    return salida


# Rust, Go y .NET (sin probar en este equipo: corren siempre, sin filtro)

def detectar_compilados(ctx: Contexto) -> list[Comprobacion]:
    salida = []
    archivos = ctx.proyecto.archivos
    carpetas = {_carpeta(r) for r in archivos if r.rsplit('/', 1)[-1] == 'Cargo.toml' and _mirable(r)}
    raices = [d for d in carpetas if not any(o != d and (o == '' or d.startswith(o + '/')) for o in carpetas)]
    for carpeta in sorted(raices)[:3]:
        workspace = '[workspace]' in _leer(ctx.raiz / carpeta / 'Cargo.toml')
        donde = f' ({carpeta})' if carpeta else ''
        salida.append(Comprobacion(f'cargo test{donde}', f'cargo test{donde}',
                                   ['cargo', 'test'] + (['--workspace'] if workspace else []), carpeta,
                                   lector='cargo', peso=60))
    for g in [r for r in archivos if r.rsplit('/', 1)[-1] == 'go.mod' and _mirable(r)][:3]:
        carpeta = _carpeta(g)
        donde = f' ({carpeta})' if carpeta else ''
        salida.append(Comprobacion(f'go test{donde}', f'go test{donde}', ['go', 'test', './...'], carpeta,
                                   lector='go', peso=30))
    slns = [r for r in archivos if r.endswith('.sln') and _mirable(r)]
    proyectos_test = [r for r in archivos if r.endswith('.csproj') and _mirable(r)
                      and 'Microsoft.NET.Test.Sdk' in _leer(ctx.raiz / r)]
    if slns or proyectos_test:
        objetivo = slns[0] if slns else proyectos_test[0]
        salida.append(Comprobacion('dotnet test', 'dotnet test', ['dotnet', 'test', objetivo], '',
                                   lector='dotnet', peso=60))
    return salida


# Documentos y diagramas de la SF (skills crear_documentos y diagramas): solo los que cambiaron, también con --todo

COMPROBAR_DOCUMENTO = 'crear_documentos/scripts/comprobar_documento.py'
COMPROBAR_DIAGRAMAS = 'diagramas/scripts/comprobar_diagramas.py'
ES_DOCUMENTO = re.compile(r'<style data-kit=')  # la hoja del kit, que pone documento_a_html.py
ES_DIAGRAMA = re.compile(r'<figure class="diagrama d-gen')  # una figura de generar_diagrama.py
SIN_DOCUMENTOS = {'_respaldo', 'copias'}  # versiones anteriores y copias repartidas: no se comprueban


def carpeta_skills() -> Path | None:
    """Las skills del plugin, si están."""
    skills = PLUGIN / 'skills'
    return skills if (skills / COMPROBAR_DOCUMENTO).is_file() else None


def detectar_documentos(ctx: Contexto) -> list[Comprobacion]:
    """Cada .html cambiado que es un documento de la SF, con comprobar_documento.py (que pasa también sus diagramas),
    o una página de diagramas, con comprobar_diagramas.py. Abren un navegador: de uno en uno."""
    html = [r for r in ctx.proyecto.diferentes if r.endswith('.html') and r in ctx.proyecto.archivos
            and _mirable(r) and not SIN_DOCUMENTOS & set(r.split('/')[:-1])]
    skills = carpeta_skills() if html else None
    if not skills:
        return []
    salida = []
    for r in html:
        texto = _leer(ctx.raiz / r)
        if ES_DOCUMENTO.search(texto):
            orden = [sys.executable, '-I', '-X', 'utf8', str(skills / COMPROBAR_DOCUMENTO), r]
            salida.append(Comprobacion(f'documento {r}', 'documentos', orden, '', [r], 'documento', archivo=r,
                                       navegador=True, peso=15))
        elif ES_DIAGRAMA.search(texto):
            oscuro = ['--oscuro'] if '[data-theme="dark"]' in texto else []
            orden = [sys.executable, '-I', '-X', 'utf8', str(skills / COMPROBAR_DIAGRAMAS), r, *oscuro]
            salida.append(Comprobacion(f'diagramas {r}', 'páginas de diagramas', orden, '', [r], 'documento',
                                       archivo=r, navegador=True, peso=8))
    return salida


DETECTORES: list[Callable[[Contexto], list[Comprobacion]]] = [detectar_python, detectar_ruff, detectar_node,
                                                               detectar_plugins, detectar_compilados,
                                                               detectar_documentos]
registrar_fuente(30, 'detectado', detectar)


# ── Ronda 1: seleccionar ──

@dataclass
class Eleccion:
    comprobacion: Comprobacion
    corre: bool
    motivo: str
    huella: str = ''


def seleccionar(ctx: Contexto, comprobaciones: list[Comprobacion], cache: dict) -> tuple[list[Eleccion], list[str]]:
    """Qué corre y qué se salta, con su porqué, y los archivos cambiados que no cubre ninguna comprobación. Con los
    mismos archivos, el mismo registro y la misma caché, siempre la misma lista."""
    cambiados = ctx.proyecto.cambiados
    todo = ctx.todo or cambiados is None
    elecciones = []
    cubiertos: set[str] = set()
    for c in sorted(comprobaciones, key=lambda x: x.nombre):
        huella = hashlib.sha256(json.dumps([VERSION, c.orden, c.carpeta, c.filtro if not todo else None,
                                            ctx.proyecto.huella(c.cubre)]).encode('utf-8')).hexdigest()
        if todo:
            corre, motivo = True, 'todo'
        elif c.cubre is None:
            corre, motivo = True, 'no dice qué cubre'
        else:
            regex = [patron(p) for p in c.cubre]
            tocados = [r for r in cambiados if any(x.match(r) for x in regex)]
            cubiertos.update(tocados)
            if tocados:
                corre = True
                motivo = 'toca ' + tocados[0] + (f' y {len(tocados) - 1} más' if len(tocados) > 1 else '')
            else:
                corre, motivo = False, 'nada de lo que cubre cambió'
        if corre and not ctx.sin_cache:
            previo = cache.get('pasadas', {}).get(c.nombre)
            if previo and previo.get('huella') == huella:
                corre, motivo = False, f'ya pasó, sin cambios desde las {previo.get("hora", "?")}'
        elecciones.append(Eleccion(c, corre, motivo, huella))
    sin_cubrir = [] if todo else [r for r in cambiados if r not in cubiertos]
    return elecciones, sin_cubrir


# ── Ronda 2: ejecutar ──

@dataclass
class Parte:
    comprobacion: Comprobacion
    orden: list[str] | str
    etiqueta: str
    peso: float


@dataclass
class Salida:
    parte: Parte
    codigo: int | None
    segundos: float
    texto: str
    agotada: bool = False
    no_lanzada: str = ''
    inicio: float = 0.0
    fin: float = 0.0


def _codificacion_del_sistema() -> str:
    """La de las órdenes que no escriben en UTF-8 (en Windows, su página de códigos), también con -X utf8."""
    obtener = getattr(locale, 'getencoding', None)  # 3.11+: el modo UTF-8 no la cambia
    nombre = obtener() if obtener else ('cp1252' if WINDOWS else locale.getpreferredencoding(False))
    return 'cp1252' if WINDOWS and nombre.lower().replace('-', '') in ('utf8', '') else nombre


def decodificar(datos: bytes) -> str:
    """La salida de una orden como texto, línea a línea: en UTF-8 la que lo es y en la codificación del sistema la
    que no (una orden puede mezclarlas), sin romperse nunca."""
    try:
        texto = datos.decode('utf-8')
    except UnicodeDecodeError:
        otra = _codificacion_del_sistema()
        lineas = []
        for linea in datos.split(b'\n'):
            try:
                lineas.append(linea.decode('utf-8'))
            except UnicodeDecodeError:
                lineas.append(linea.decode(otra, 'replace'))
        texto = '\n'.join(lineas)
    return ANSI.sub('', texto).replace('\r\n', '\n')


def entorno() -> dict[str, str]:
    e = dict(os.environ)
    e.update({'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8', 'FORCE_COLOR': '0', 'CARGO_TERM_COLOR': 'never',
              'PY_COLORS': '0', 'COLUMNS': '200'})  # con 80 columnas, pytest corta el error del resumen
    e.pop('NO_COLOR', None)  # con FORCE_COLOR, node avisa en cada proceso si están los dos
    return e


def lanzar(orden: list[str] | str, cwd: Path, plazo: float,
           baja: bool = False) -> tuple[int | None, bytes, bool, str]:
    """Lanza una orden y espera como mucho `plazo` segundos; si no acaba, mata su árbol de procesos. Con `baja`,
    con menos prioridad (sus hijos la heredan), para que la parte más larga, que marca el total, no espere a las
    demás cuando todas compiten por el procesador."""
    if WINDOWS:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | (subprocess.BELOW_NORMAL_PRIORITY_CLASS if baja else 0)
        extra = {'creationflags': flags}
    else:
        extra = {'start_new_session': True}
        if baja and isinstance(orden, list) and shutil.which('nice'):
            orden = ['nice', '-n', '5', *orden]
    try:
        p = subprocess.Popen(orden, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, env=entorno(), shell=isinstance(orden, str), **extra)
    except OSError as e:
        return None, b'', False, f'{e.strerror or e}'
    try:
        datos, _ = p.communicate(timeout=max(1.0, plazo))
        return p.returncode, datos, False, ''
    except subprocess.TimeoutExpired:
        matar(p)
        try:
            datos, _ = p.communicate(timeout=10)
        except (subprocess.TimeoutExpired, ValueError):
            datos = b''
        return p.returncode, datos or b'', True, ''


def matar(p: subprocess.Popen) -> None:
    try:
        if WINDOWS:
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, signal.SIGKILL)
    except (OSError, ProcessLookupError):
        p.kill()


def recoger_pytest(ctx: Contexto, comprobaciones: list[Comprobacion]) -> dict[str, list[str]]:
    """Los ids de los tests de cada archivo de pytest, en una sola recogida por carpeta y por intérprete."""
    salida: dict[str, list[str]] = {}
    grupos: dict[tuple[str, str], list[Comprobacion]] = {}
    for c in comprobaciones:
        grupos.setdefault((c.carpeta, c.orden[0]), []).append(c)
    for (carpeta, python), cs in grupos.items():
        orden = [python, '-X', 'utf8', '-m', 'pytest', '--collect-only', '-q', '--color=no', '-p',
                 'no:cacheprovider', *[c.archivo for c in cs]]
        codigo, datos, _, _ = lanzar(orden, ctx.raiz / carpeta, 120)
        ids = [x.strip() for x in decodificar(datos).splitlines() if '::' in x and not x.startswith(' ')]
        for c in cs:
            propio = c.archivo.replace('\\', '/')
            for i in ids:
                fichero, _, resto = i.partition('::')
                fichero = fichero.replace('\\', '/')
                if propio == fichero or propio.endswith('/' + fichero) or fichero.endswith('/' + propio):
                    salida.setdefault(c.nombre, []).append(f'{c.archivo}::{resto}')
    return salida


def preparar(ctx: Contexto, elegidas: list[Comprobacion], duraciones: dict[str, float],
             tiempos: dict[str, dict[str, float]] | None = None) -> list[Parte]:
    """Las partes que se lanzan: una por comprobación, y los archivos de pytest que tardan más que la parte que
    toca a cada trabajo, repartidos en varias por lo que tardó cada test la última vez."""
    base = ctx.base
    todo = ctx.todo or ctx.proyecto.cambiados is None
    tiempos = tiempos or {}
    peso = {c.nombre: duraciones.get(c.nombre, c.peso) for c in elegidas}
    objetivo = max(10.0, sum(peso.values()) / max(1, ctx.trabajos))
    partibles = [c for c in elegidas if c.reparto == 'archivo' and c.lector == 'pytest'
                 and peso[c.nombre] > objetivo and isinstance(c.orden, list)]
    ids = recoger_pytest(ctx, partibles) if partibles else {}
    partes = []
    for c in elegidas:
        orden = c.orden
        if c.filtro and not todo and isinstance(orden, list):
            orden = orden + [x.replace('{base}', base) for x in c.filtro]
        tests = ids.get(c.nombre, [])
        n = min(len(tests), 16, math.ceil(peso[c.nombre] / objetivo)) if tests else 1
        if n <= 1:
            partes.append(Parte(c, orden, c.nombre, peso[c.nombre]))
            continue
        trozos = repartir(tests, tiempos.get(c.nombre, {}), n, objetivo, peso[c.nombre])
        if any(sum(len(t) + 3 for t in trozo) > LARGO_ORDEN for trozo, _ in trozos):
            partes.append(Parte(c, orden, c.nombre, peso[c.nombre]))  # no cabría en una línea de órdenes
            continue
        for k, (trozo, t) in enumerate(trozos, 1):
            partes.append(Parte(c, orden[:-1] + trozo, f'{c.nombre} [{k}/{len(trozos)}]', t))
    return sorted(partes, key=lambda p: (-p.peso, p.etiqueta))


def repartir(tests: list[str], tiempos: dict[str, float], n: int, objetivo: float,
             total: float) -> list[tuple[list[str], float]]:
    """Reparte los tests de un archivo en n trozos de duración parecida: cada clase va entera a un trozo (su
    setUpClass corre una vez) salvo que tarde más que el objetivo; el más largo primero, al trozo más corto.
    Determinista: con los mismos tests y tiempos, los mismos trozos, y cada uno en el orden del archivo."""
    conocidos = [tiempos[t] for t in tests if t in tiempos]
    resto = max(0.0, total - sum(conocidos))
    desconocidos = len(tests) - len(conocidos)
    defecto = max(0.05, resto / desconocidos) if desconocidos else 0.05
    unidades: dict[str, list[str]] = {}
    for t in tests:
        trozos = t.split('::')
        unidades.setdefault('::'.join(trozos[:2]) if len(trozos) > 2 else t, []).append(t)
    lista: list[tuple[list[str], float]] = []
    for miembros in unidades.values():
        duracion = sum(tiempos.get(m, defecto) for m in miembros)
        if duracion > objetivo and len(miembros) > 1:
            lista += [([m], tiempos.get(m, defecto)) for m in miembros]
        else:
            lista.append((miembros, duracion))
    cajas: list[list] = [[0.0, i, []] for i in range(n)]
    for miembros, duracion in sorted(lista, key=lambda x: -x[1]):
        caja = min(cajas, key=lambda c: (c[0], c[1]))
        caja[0] += duracion
        caja[2] += miembros
    orden = {t: i for i, t in enumerate(tests)}
    return [(sorted(c[2], key=orden.get), c[0]) for c in sorted(cajas, key=lambda c: c[1]) if c[2]]


def tiempos_pytest(c: Comprobacion, texto: str) -> dict[str, float]:
    """Lo que tardó cada test (preparar, correr y recoger), de las líneas de --durations."""
    salida: dict[str, float] = {}
    for m in re.finditer(r'^\s*([\d.]+)s (?:setup|call|teardown)\s+(\S.*?)\s*$', texto, re.M):
        _, _, resto = m.group(2).partition('::')
        if resto:
            clave = f'{c.archivo}::{resto}'
            salida[clave] = round(salida.get(clave, 0.0) + float(m.group(1)), 2)
    return salida


def ejecutar(ctx: Contexto, partes: list[Parte], plazo_total: float) -> list[Salida]:
    """Lanza las partes a la vez, la que más tarda primero; la más larga, con la prioridad normal, y las demás, con
    menos, para que el total sea el de la más larga y no el de todas peleando por el procesador."""
    inicio = time.monotonic()
    navegador = threading.Semaphore(1)
    larga = max(partes, key=lambda p: p.peso) if len(partes) > 1 else None

    def una(parte: Parte) -> Salida:
        resta = plazo_total - (time.monotonic() - inicio)
        if resta <= 1:
            return Salida(parte, None, 0.0, '', agotada=True)
        candado = navegador if parte.comprobacion.navegador else None
        if candado:
            candado.acquire()
        try:
            t0 = time.monotonic()
            resta = plazo_total - (t0 - inicio)
            codigo, datos, agotada, error = lanzar(parte.orden, ctx.raiz / parte.comprobacion.carpeta,
                                                   min(parte.comprobacion.plazo, resta),
                                                   baja=larga is not None and parte is not larga)
            t1 = time.monotonic()
            return Salida(parte, codigo, t1 - t0, decodificar(datos), agotada, error, t0, t1)
        finally:
            if candado:
                candado.release()

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, ctx.trabajos)) as ex:
        return list(ex.map(una, partes))


# ── Leer cada salida ──

@dataclass
class Lectura:
    ok: bool
    total: int | None = None
    fallidos: int = 0
    fallos: list[tuple[str, str]] = field(default_factory=list)
    nota: str = ''


def _cuenta(texto: str, palabra: str) -> int:
    return sum(int(x) for x in re.findall(rf'(\d+) {palabra}\b', texto))


def _corta(texto: str, largo: int = 160) -> str:
    texto = ' '.join(texto.split())
    return texto if len(texto) <= largo else texto[:largo - 1] + '…'


def leer_pytest(texto: str, codigo: int | None) -> Lectura:
    final = ''
    for linea in reversed(texto.splitlines()):
        if re.search(r'\d+ (passed|failed|error|errors|skipped|deselected)\b|no tests ran', linea):
            final = linea
            break
    pasados, fallidos = _cuenta(final, 'passed'), _cuenta(final, 'failed') + _cuenta(final, 'errors?')
    fallos = []
    for linea in texto.splitlines():
        m = re.match(r'(FAILED|ERROR) (\S+)(?: - (.*))?$', linea)
        if m:
            fallos.append((m.group(2), _corta(m.group(3) or _primer_error(texto, m.group(2)) or m.group(1).lower())))
    ok = codigo in (0, 5)
    return Lectura(ok, pasados + fallidos + _cuenta(final, 'skipped'), max(fallidos, len(fallos)) if not ok else 0,
                   fallos, 'sin tests' if codigo == 5 else '')


def fallos_a_medias(texto: str) -> int:
    """Los fallos que pytest ya había dado cuando se cortó, en sus líneas de progreso («..F.s [ 40%]»): su resumen, que
    es donde dice cuáles, no llegó a salir."""
    return sum(len(re.findall('[FE]', m.group(1))) for m in re.finditer(r'^([.FEsxXpuP,-]+)(?: +\[ *\d+%\])?$', texto, re.M))


def _primer_error(texto: str, nodo: str) -> str:
    """La primera línea «E   …» del traceback de un test, cuando el resumen no trae su error."""
    nombre = nodo.rsplit('::', 1)[-1]
    m = re.search(r'^_{3,} .*?\b' + re.escape(nombre) + r'\b.*? _{3,}$', texto, re.M)
    if not m:
        return ''
    e = re.search(r'^E\s+(.+)$', texto[m.end():], re.M)
    return e.group(1) if e else ''


def leer_unittest(texto: str, codigo: int | None) -> Lectura:
    m = re.search(r'^Ran (\d+) tests?', texto, re.M)
    fallos = []
    bloques = re.split(r'^={50,}\n', texto, flags=re.M)
    for b in bloques[1:]:
        cab = re.match(r'(FAIL|ERROR): (\S+) \((.+?)\)', b)
        if cab:
            trozos = b.split('-' * 70)
            lineas = [x for x in (trozos[1] if len(trozos) > 1 else b).strip().splitlines() if x.strip()]
            error = next((x for x in reversed(lineas) if re.match(r'\w*(Error|Exception)\b', x.strip())),
                         lineas[-1] if lineas else '')
            completo = cab.group(3) if cab.group(3).endswith('.' + cab.group(2)) else f'{cab.group(3)}.{cab.group(2)}'
            fallos.append((completo, _corta(error)))
    ok = codigo == 0
    return Lectura(ok, int(m.group(1)) if m else None, 0 if ok else max(1, len(fallos)), fallos)


def leer_vitest(texto: str, codigo: int | None) -> Lectura:
    tests = re.search(r'^\s*Tests\s+(.*)$', texto, re.M)
    linea = tests.group(1) if tests else ''
    fallos = []
    for m in re.finditer(r'^\s*FAIL\s+(\S+ > .+)$', texto, re.M):
        resto = texto[m.end():].lstrip('\n').splitlines()
        fallos.append((m.group(1).strip(), _corta(next((x for x in resto if x.strip()), ''))))
    ok = codigo == 0
    total = _cuenta(linea, 'passed') + _cuenta(linea, 'failed') + _cuenta(linea, 'skipped')
    nota = 'ningún test tocado por lo cambiado' if 'No test files found' in texto else ''
    return Lectura(ok, total if tests else None, 0 if ok else max(_cuenta(linea, 'failed'), len(fallos), 1),
                   _unicos(fallos), nota)


def leer_jest(texto: str, codigo: int | None) -> Lectura:
    tests = re.search(r'^Tests:\s+(.*)$', texto, re.M)
    linea = tests.group(1) if tests else ''
    fallos = []
    for m in re.finditer(r'^\s*● (.+)$', texto, re.M):
        resto = texto[m.end():].lstrip('\n').splitlines()
        fallos.append((m.group(1).strip(), _corta(next((x for x in resto if x.strip()), ''))))
    ok = codigo == 0
    nota = 'ningún test tocado por lo cambiado' if 'No tests found related' in texto else ''
    return Lectura(ok, _cuenta(linea, 'total') if tests else None,
                   0 if ok else max(_cuenta(linea, 'failed'), len(fallos), 1), fallos, nota)


def leer_playwright(texto: str, codigo: int | None) -> Lectura:
    fallos = []
    for m in re.finditer(r'^\s*\d+\) (.+?)\s*─*$', texto, re.M):
        resto = texto[m.end():].lstrip('\n').splitlines()
        fallos.append((m.group(1).strip(), _corta(next((x for x in resto if x.strip()), ''))))
    pasados = sum(int(x) for x in re.findall(r'^\s*(\d+) passed', texto, re.M))
    fallidos = sum(int(x) for x in re.findall(r'^\s*(\d+) failed', texto, re.M))
    ok = codigo == 0
    return Lectura(ok, pasados + fallidos or None, 0 if ok else max(fallidos, len(fallos), 1), _unicos(fallos))


def leer_claude_test(texto: str, codigo: int | None) -> Lectura:
    lineas = texto.splitlines()
    fallos = []
    for i, linea in enumerate(lineas):
        m = re.match(r'\(fail\) (.+?)(?: \[[\d.]+m?s\])?$', linea.strip())
        if m:
            error = next((x.strip() for x in lineas[i + 1:i + 6] if x.strip()), '')
            fallos.append((m.group(1), _corta(error)))
    total = re.search(r'Ran (\d+) tests?', texto)
    ok = codigo == 0
    fallidos = re.search(r'^\s*(\d+) fail\b', texto, re.M)
    n = int(fallidos.group(1)) if fallidos else len(fallos)
    if not ok and not fallos:
        fallos = [('', _corta(x)) for x in [y for y in lineas if y.strip()][-3:]]
    return Lectura(ok, int(total.group(1)) if total else None, 0 if ok else max(n, 1), fallos)


def leer_claude_validate(texto: str, codigo: int | None) -> Lectura:
    inicio = texto.find('{')
    try:
        datos = json.loads(texto[inicio:]) if inicio >= 0 else None
    except ValueError:
        datos = None
    if not isinstance(datos, dict):
        return leer_generico(texto, codigo)
    piezas = [datos.get('manifest') or {}] + list(datos.get('contents') or [])
    errores = [(Path(str(p.get('file', ''))).name, _mensaje(e)) for p in piezas for e in (p.get('errors') or [])]
    avisos = sum(len(p.get('warnings') or []) for p in piezas)
    directorio = len(((datos.get('directory') or {}).get('findings')) or [])
    notas = []
    if avisos:
        notas.append(f'{avisos} aviso' + ('s' if avisos > 1 else ''))
    if directorio:
        notas.append(f'{directorio} aviso' + ('s' if directorio > 1 else '') + ' del directorio de plugins')
    ok = codigo == 0 and bool(datos.get('success', True))
    return Lectura(ok, None, 0 if ok else max(1, len(errores)), [(a, _corta(m)) for a, m in errores],
                   ', '.join(notas))


def _mensaje(e) -> str:
    if isinstance(e, dict):
        return str(e.get('message') or e.get('msg') or json.dumps(e, ensure_ascii=False))
    return str(e)


def leer_tsc(texto: str, codigo: int | None) -> Lectura:
    errores = re.findall(r'^(.+?\(\d+,\d+\)): error (TS\d+: .*)$', texto, re.M)
    ok = codigo == 0
    fallos = [(a, _corta(b)) for a, b in errores] or ([] if ok else _ultimas(texto))
    return Lectura(ok, None, 0 if ok else max(1, len(errores)), fallos)


def leer_ruff(texto: str, codigo: int | None) -> Lectura:
    errores = re.findall(r'^(\S.*?:\d+:\d+): (.+)$', texto, re.M)
    ok = codigo == 0
    return Lectura(ok, None, 0 if ok else max(1, len(errores)), [(a, _corta(b)) for a, b in errores])


def leer_cargo(texto: str, codigo: int | None) -> Lectura:
    pasados = _cuenta(texto, 'passed')
    fallidos = _cuenta(texto, 'failed')
    fallos = [(m, '') for m in re.findall(r'^test (\S+) \.\.\. FAILED$', texto, re.M)]
    ok = codigo == 0
    return Lectura(ok, pasados + fallidos if 'test result:' in texto else None,
                   0 if ok else max(fallidos, len(fallos), 1), fallos or ([] if ok else _ultimas(texto)))


def leer_go(texto: str, codigo: int | None) -> Lectura:
    fallos = [(m, '') for m in re.findall(r'^\s*--- FAIL: (\S+)', texto, re.M)]
    paquetes = len(re.findall(r'^ok\s+\S+', texto, re.M))
    ok = codigo == 0
    return Lectura(ok, None, 0 if ok else max(len(fallos), 1), fallos or ([] if ok else _ultimas(texto)),
                   f'{paquetes} paquetes' if paquetes else '')


def leer_dotnet(texto: str, codigo: int | None) -> Lectura:
    total = sum(int(x) for x in re.findall(r'Total:\s*(\d+)', texto))
    fallidos = sum(int(x) for x in re.findall(r'Failed:\s*(\d+)', texto))
    fallos = [(m, '') for m in re.findall(r'^\s*Failed (\S+) \[', texto, re.M)]
    ok = codigo == 0
    return Lectura(ok, total or None, 0 if ok else max(fallidos, len(fallos), 1),
                   fallos or ([] if ok else _ultimas(texto)))


def leer_generico(texto: str, codigo: int | None) -> Lectura:
    ok = codigo == 0
    return Lectura(ok, None, 0 if ok else 1, [] if ok else _ultimas(texto))


def leer_documento(texto: str, codigo: int | None) -> Lectura:
    """comprobar_documento.py y comprobar_diagramas.py: «✕ …» es un error y «· …» un aviso de lo que la orden no sabe
    juzgar (una caja lejos, un mensaje de la consola), que pide mirar la figura; las capturas no cuentan."""
    lineas = [x.strip() for x in texto.splitlines()]
    errores = [x[1:].strip() for x in lineas if x.startswith('✕')]
    avisos = [x for x in lineas if x.startswith('·') and not x.startswith('· captura:')]
    ok = codigo == 0
    return Lectura(ok, None, 0 if ok else max(1, len(errores)),
                   [('', _corta(e)) for e in errores] or ([] if ok else _ultimas(texto)),
                   'con avisos, en el log' if avisos else '')


def _ultimas(texto: str, n: int = 3) -> list[tuple[str, str]]:
    return [('', _corta(x)) for x in [y for y in texto.splitlines() if y.strip()][-n:]]


def _unicos(fallos: list[tuple[str, str]]) -> list[tuple[str, str]]:
    vistos, salida = set(), []
    for f in fallos:
        if f[0] not in vistos:
            vistos.add(f[0])
            salida.append(f)
    return salida


LECTORES: dict[str, Callable[[str, 'int | None'], Lectura]] = {
    'pytest': leer_pytest, 'unittest': leer_unittest, 'vitest': leer_vitest, 'jest': leer_jest,
    'playwright': leer_playwright, 'claude_test': leer_claude_test, 'claude_validate': leer_claude_validate,
    'bun': leer_claude_test, 'tsc': leer_tsc, 'ruff': leer_ruff, 'cargo': leer_cargo, 'go': leer_go, 'dotnet': leer_dotnet,
    'documento': leer_documento, 'generico': leer_generico}


# ── El resumen ──

@dataclass
class Resultado:
    """Lo que dio una comprobación entera (todas sus partes)."""
    comprobacion: Comprobacion
    ok: bool
    segundos: float
    total: int | None
    fallidos: int
    fallos: list[tuple[str, str]]
    nota: str
    problema: str = ''  # «no terminó en N s» o «no se pudo lanzar: …»
    salidas: list[Salida] = field(default_factory=list)

    @property
    def sin_terminar(self) -> bool:
        return any(s.agotada for s in self.salidas)

    @property
    def falla(self) -> bool:
        """Si algo falló de verdad o no se pudo lanzar; lo que solo agotó su plazo no ha fallado."""
        return self.fallidos > 0 or any(s.no_lanzada for s in self.salidas)


def juntar_salidas(salidas: list[Salida]) -> list[Resultado]:
    por: dict[str, list[Salida]] = {}
    for s in salidas:
        por.setdefault(s.parte.comprobacion.nombre, []).append(s)
    resultados = []
    for ss in por.values():
        c = ss[0].parte.comprobacion
        lector = LECTORES.get(c.lector, leer_generico)
        lecturas = [lector(s.texto, s.codigo) for s in ss if not s.no_lanzada and not s.agotada]
        problema = ''
        if any(s.no_lanzada for s in ss):
            problema = 'no se pudo lanzar: ' + next(s.no_lanzada for s in ss if s.no_lanzada)
        elif any(s.agotada for s in ss):
            agotadas = [s for s in ss if s.agotada]
            lanzadas = [s for s in agotadas if s.fin]
            problema = (f'no terminó en {round(max(s.segundos for s in lanzadas))} s' if lanzadas
                        else 'no terminó: se acabó el plazo antes de lanzarla')
            if len(ss) > 1:
                problema += f' ({len(agotadas)} de sus {len(ss)} partes)'
        totales = [x.total for x in lecturas if x.total is not None]
        for x, s in zip(lecturas, [s for s in ss if not s.no_lanzada and not s.agotada]):
            if not x.ok:
                x.fallidos = max(1, x.fallidos)
                if not x.fallos:
                    x.fallos = _ultimas(s.texto)
            if c.lector == 'documento':  # los errores de un documento, bajo su ruta
                x.fallos = [(n or c.archivo or '', e) for n, e in x.fallos]
        antes = sum(fallos_a_medias(s.texto) for s in ss if s.agotada) if c.lector == 'pytest' else 0
        if antes:
            problema += f', y antes de cortarse ya había {antes} {"fallo" if antes == 1 else "fallos"} (al lanzarla sola dice cuáles)'
        resultados.append(Resultado(
            c, not problema and all(x.ok for x in lecturas), sum(s.segundos for s in ss),
            (sum(totales) + antes) if totales else None, sum(x.fallidos for x in lecturas) + antes,
            [f for x in lecturas for f in x.fallos], next((x.nota for x in lecturas if x.nota), ''), problema, ss))
    return resultados


def segundos(s: float) -> str:
    if s < 100:
        return f'{round(s)} s'
    minutos, resto = divmod(round(s), 60)
    return f'{minutos} min' + (f' {resto} s' if resto else '')


def orden_suelta(c: Comprobacion) -> str:
    """La orden de una comprobación entera, para lanzarla sola, sin enseñar la carpeta del usuario."""
    if isinstance(c.orden, str):
        return c.orden
    partes = list(c.orden)
    exe = Path(partes[0])
    corto = next((n for n in (exe.stem, exe.name) if (w := shutil.which(n)) and Path(w).resolve() == exe.resolve()), None)
    partes[0] = corto or partes[0]
    casa = Path.home()

    def visible(x: str) -> str:
        y = x.replace(os.sep, '/') if os.path.isabs(x) else x
        for raiz in {casa.as_posix(), casa.resolve().as_posix()}:
            if y.lower().startswith(raiz.lower() + '/'):
                return '"$HOME' + y[len(raiz):] + '"'
        return y if re.fullmatch(r'[\w@%+=:,./\\-]+', y) else shlex.quote(y)
    return ' '.join(visible(x) for x in partes)


def hora(iso: str) -> str:
    return iso[11:16] if len(iso) >= 16 else iso


def lineas_resumen(ctx: Contexto, elecciones: list[Eleccion], resultados: list[Resultado], sin_cubrir: list[str],
                   paredes: dict[str, float], log: str) -> list[str]:
    """Pocas líneas: una por grupo que corrió (Comprobado, Falla o Sin terminar, con sus fallos y lo que no acabó
    debajo), una por grupo que se saltó entero (Sin lanzar) y las que avisan."""
    lineas = [f'Aviso: {a}' for a in ([ctx.proyecto.aviso] if ctx.proyecto.aviso else []) + ctx.avisos]
    grupos: dict[str, list[Eleccion]] = {}
    for e in elecciones:
        grupos.setdefault(e.comprobacion.grupo, []).append(e)
    por_nombre = {r.comprobacion.nombre: r for r in resultados}
    fallan, a_medias, pasan, saltan = [], [], [], []
    for grupo, es in sorted(grupos.items()):
        corridos = [por_nombre[e.comprobacion.nombre] for e in es if e.comprobacion.nombre in por_nombre]
        saltados = [e for e in es if not e.corre]
        if corridos:
            (pasan if all(r.ok for r in corridos) else fallan if any(r.falla for r in corridos) else a_medias).append(
                _linea_grupo(grupo, es, corridos, saltados, paredes.get(grupo, 0.0)))
        if saltados and not corridos:
            cuantos = f'{len(es)} archivos de ' if len(es) > 1 else ''
            saltan.append(f'Sin lanzar: {cuantos}{grupo}: {_motivos(saltados)}')
        elif saltados:
            saltan.append(f'Sin lanzar: {len(saltados)} de {len(es)} archivos de {grupo}: {_motivos(saltados)}')
    for bloque in fallan + a_medias:
        lineas += bloque
    for bloque in pasan:
        lineas += bloque
    lineas += saltan
    if sin_cubrir:
        muestra = ', '.join(sin_cubrir[:3]) + (f' y {len(sin_cubrir) - 3} más' if len(sin_cubrir) > 3 else '')
        sin_decir = any(e.comprobacion.cubre is None for e in elecciones)
        lineas.append(f'Sin ningún test que diga cubrirlo: {muestra}'
                      + (' (corren los que no dicen qué cubren)' if sin_decir else ''))
    if not elecciones:
        lineas.append('Sin comprobaciones: no se ha detectado ningún test ni comprobación en este proyecto')
    if log:
        lineas.append(f'Log: {log}')
    return lineas


def _cuantos(grupo: str, n: int, de: int | None = None) -> str:
    """«38 tests de Python (backend)» o «claude plugin test (plugins/sf): 528 tests», con «1 de» si hace falta."""
    cifra = f'{n} de {de}' if de is not None else f'{n}'
    if grupo.startswith('tests de'):
        return f'{cifra} {"test" + grupo[5:] if n == 1 and de is None else grupo}'
    return f'{grupo}: {cifra} test' + ('' if n == 1 and de is None else 's')


def _linea_grupo(grupo: str, es: list[Eleccion], corridos: list[Resultado], saltados: list[Eleccion],
                 pared: float) -> list[str]:
    total = sum(r.total for r in corridos if r.total is not None)
    hay_total = any(r.total is not None for r in corridos)
    fallidos = sum(r.fallidos for r in corridos)
    en = f', en {len(corridos)} de {len(es)} archivos' if len(es) > 1 and saltados else ''
    tiempo = f' · {segundos(pared)}'
    notas = sorted({r.nota for r in corridos if r.nota})
    nota = f' ({"; ".join(notas)})' if notas else ''
    if all(r.ok for r in corridos):
        if hay_total:
            return [f'Comprobado: {_cuantos(grupo, total)}{en}, sin fallos{nota}{tiempo}']
        return [f'Comprobado: {grupo}{en}, sin errores{nota}{tiempo}']
    problemas = [f'{r.comprobacion.nombre}: {r.problema}' for r in corridos if r.problema and not r.sin_terminar]
    # Lo que no terminó: cada una con su orden, primero lo que ya había fallado y lo que más tardó; si son muchas, las
    # demás, por su nombre (sus órdenes, en el log)
    quedan = sorted((r for r in corridos if r.sin_terminar), key=lambda r: (-r.fallidos, -r.segundos))
    for r in quedan[:SIN_TERMINAR_MOSTRADAS]:
        donde = f' (en {r.comprobacion.carpeta})' if r.comprobacion.carpeta else ''
        problemas += [f'{r.comprobacion.nombre}: {r.problema}', f'  sola{donde}: {orden_suelta(r.comprobacion)}']
    if len(quedan) > SIN_TERMINAR_MOSTRADAS:
        problemas.append(f'y {len(quedan) - SIN_TERMINAR_MOSTRADAS} más sin terminar (sus órdenes, en el log): '
                         + ', '.join(r.comprobacion.nombre.rsplit('/', 1)[-1] for r in quedan[SIN_TERMINAR_MOSTRADAS:]))
    cortados = sum(r.sin_terminar for r in corridos)
    de = f'{cortados} de {len(corridos)} archivos' if len(corridos) > 1 else ''
    if any(r.falla for r in corridos):
        cabeza = f'Falla: {_cuantos(grupo, fallidos, total)}' if hay_total and total else f'Falla: {grupo}'
        cabeza += en + (f'; y sin terminar{", " + de if de else ""}' if cortados else '')
    else:
        resto = (f'; los {total} tests que acabaron' if total != 1 else '; el test que acabó') + ', sin fallos' if total else ''
        cabeza = f'Sin terminar: {grupo}{", " + de if de else en}: no está comprobado{resto}'
    bloque = [cabeza + tiempo]
    fallos = [f for r in corridos if not r.ok for f in r.fallos]
    previo = None
    for nombre, error in fallos[:FALLOS_MOSTRADOS]:
        if nombre and nombre != previo:  # varios errores del mismo archivo, bajo una sola línea con su nombre
            bloque.append(f'  {nombre}')
        previo = nombre
        if error:
            bloque.append(f'    {error}' if nombre else f'  {error}')
    if len(fallos) > FALLOS_MOSTRADOS:
        bloque.append(f'  … y {len(fallos) - FALLOS_MOSTRADOS} más (en el log)')
    bloque += [f'  {p}' for p in problemas]
    return bloque


def _motivos(saltados: list[Eleccion]) -> str:
    sin_cambios = [e for e in saltados if e.motivo.startswith('nada')]
    pasadas = [e for e in saltados if e.motivo.startswith('ya pasó')]
    if len(saltados) == 1:
        return saltados[0].motivo
    cuando = max((e.motivo.rsplit(' ', 1)[-1] for e in pasadas), default='')
    if not pasadas:
        return 'nada de lo que cubren cambió'
    if not sin_cambios:
        return f'ya pasaron sin cambios (la última, a las {cuando})'
    return (f'{len(sin_cambios)}, nada de lo que cubren cambió; '
            f'{len(pasadas)} ya pasaron sin cambios (la última, a las {cuando})')


# ── La captura de lo cambiado (decisión 485) ──
# Una sola imagen, y solo si el cambio toca un documento de la SF (su .md o su .html) o un diagrama, o si la
# comprobación de un documento avisa o falla; en un cambio solo de código, ninguna. Del diagrama cambiado, su figura;
# de un .md, la primera sección que cambia; si no, el principio de la página. A 1440 × 900, en claro.

CAPTURA_ANCHO, CAPTURA_ALTO = 1440, 900
CAPTURA_PLAZO = 60_000  # ms por paso del navegador
REF_DIAGRAMA = re.compile(r'^!\[[^\]]*\]\(([^)\s]+\.diagrama)\)\s*$', re.M)  # «![](diagramas/x.diagrama)»
TITULO_MD = re.compile(r'^(#{1,6})\s+(.*?)\s*$')


@dataclass
class Captura:
    """Qué capturar: la página y, dentro, la figura (su número entre las del documento) o la sección."""
    pagina: str
    figura: int | None = None
    seccion: str = ''  # el id del título ({#id}) o, sin él, vacío
    textos: list[str] = field(default_factory=list)  # las partes del título, para buscarlo sin id


def _fuera(r: str) -> bool:
    return bool(SIN_DOCUMENTOS & set(r.split('/')[:-1])) or not _mirable(r)


def _es_pagina(ctx: Contexto, r: str) -> bool:
    """Un documento de la SF o una página de diagramas, en el repositorio."""
    if not r.endswith('.html') or r not in ctx.proyecto.archivos or _fuera(r):
        return False
    texto = _leer(ctx.raiz / r)
    return bool(ES_DOCUMENTO.search(texto) or ES_DIAGRAMA.search(texto))


def _html_de(r: str) -> str:
    return r[:-len(Path(r).suffix)] + '.html'


def _seccion_cambiada(ctx: Contexto, md: str) -> tuple[str, list[str]] | None:
    """El título bajo el que está la primera línea cambiada del .md (frente a la base; sin ella, a HEAD); None si es
    el título del documento, si no hay ninguno encima o si el archivo es nuevo."""
    if md in ctx.proyecto.nuevos:
        return None
    codigo, diff = git(ctx.raiz, 'diff', '-U0', '--no-renames', ctx.proyecto.desde or 'HEAD', '--', md)
    m = re.search(r'^@@ -\d+(?:,\d+)? \+(\d+)', diff, re.M) if codigo == 0 else None
    if not m:
        return None
    lineas = _leer(ctx.raiz / md).splitlines()
    for linea in reversed(lineas[:max(1, int(m.group(1)))]):
        t = TITULO_MD.match(linea)
        if t:
            if len(t.group(1)) == 1:
                return None
            ident = re.search(r'\{#([\w-]+)\}', t.group(2))
            textos = [x.strip() for x in re.sub(r'\{#[^}]*\}', '', t.group(2)).split('|') if x.strip()]
            return (ident.group(1) if ident else '', textos)
    return None


def que_capturar(ctx: Contexto, resultados: list[Resultado]) -> Captura | None:
    """Lo que se captura, o None si el cambio no toca ningún documento ni diagrama y ningún documento avisa."""
    cambiados = [r for r in ctx.proyecto.diferentes if not _fuera(r)]
    candidatas: list[Captura] = []
    diagramas = [r for r in cambiados if r.endswith('.diagrama') and r in ctx.proyecto.archivos]
    if diagramas:
        mds = [r for r in ctx.proyecto.archivos if r.endswith('.md') and not _fuera(r)
               and _es_pagina(ctx, _html_de(r))]
        for d in diagramas:
            if _es_pagina(ctx, _html_de(d)):  # su página suelta, la de generar_diagrama.py -o
                candidatas.append(Captura(_html_de(d), figura=0))
            for md in mds:
                refs = [os.path.normpath(os.path.join(os.path.dirname(md), x)).replace('\\', '/')
                        for x in REF_DIAGRAMA.findall(_leer(ctx.raiz / md))]
                if d in refs:
                    candidatas.append(Captura(_html_de(md), figura=refs.index(d)))
    for md in [r for r in cambiados if r.endswith('.md') and _es_pagina(ctx, _html_de(r))]:
        seccion = _seccion_cambiada(ctx, md)
        candidatas.append(Captura(_html_de(md), seccion=seccion[0], textos=seccion[1]) if seccion
                          else Captura(_html_de(md)))
    candidatas += [Captura(r) for r in cambiados if _es_pagina(ctx, r)]
    avisan = [r.comprobacion.archivo for r in resultados
              if r.comprobacion.lector == 'documento' and r.comprobacion.archivo and (not r.ok or r.nota)]
    if avisan:
        return next((c for c in candidatas if c.pagina in avisan), Captura(avisan[0]))
    return candidatas[0] if candidatas else None


BUSCAR_SECCION = """([id, textos]) => {
  let el = id ? document.getElementById(id) : null;
  if (!el && textos.length) {
    const tit = [...document.querySelectorAll('h1, h2, h3, h4, h5, h6, summary')];
    el = tit.find(h => textos.some(t => h.textContent.includes(t))) || null;
  }
  if (!el) return false;
  for (let p = el; p; p = p.parentElement) if (p.tagName === 'DETAILS') p.open = true;
  (el.tagName === 'DETAILS' ? (el.querySelector('summary') || el) : el).scrollIntoView({block: 'start'});
  window.scrollBy(0, -16);
  return true;
}"""
ABRIR_FIGURA = 'f => { for (let p = f; p; p = p.parentElement) if (p.tagName === "DETAILS") p.open = true; }'
# Las cabeceras pegadas (sticky, como el índice) van en su sitio, para que no tapen lo capturado; con `true`, lo fijo
# (la columna de herramientas) se oculta. El título fijo de la sección abierta (lectura.js) se anula con CSS.
SIN_PEGADOS = """ocultar => { for (const e of document.querySelectorAll('body *')) {
  const pos = getComputedStyle(e).position;
  if (pos === 'sticky') e.style.setProperty('position', 'relative', 'important');
  else if (pos === 'fixed' && ocultar) e.style.setProperty('visibility', 'hidden', 'important');
} }"""


def _navegador(pw):
    for canal in (None, 'chrome', 'msedge'):
        try:
            return pw.chromium.launch(channel=canal) if canal else pw.chromium.launch()
        except Exception:  # noqa: BLE001 — se prueba el siguiente
            continue
    raise RuntimeError('no hay navegador (python -m playwright install chromium, o Chrome)')


def capturar(ctx: Contexto, que: Captura) -> Path:
    """La captura, con Playwright, en la carpeta temporal (se guardan las 30 últimas). Devuelve dónde quedó."""
    from playwright.sync_api import sync_playwright
    destino = ctx.carpeta_tmp / f'captura-{datetime.datetime.now():%Y-%m-%d-%H%M%S-%f}.png'
    with sync_playwright() as pw:
        nav = _navegador(pw)
        try:
            p = nav.new_page(viewport={'width': CAPTURA_ANCHO, 'height': CAPTURA_ALTO})
            p.set_default_timeout(CAPTURA_PLAZO)
            p.goto((ctx.raiz / que.pagina).resolve().as_uri(), wait_until='load')
            p.add_style_tag(content='*, *::before, *::after { transition: none !important; animation: none !important; }'
                                    ' html { scroll-behavior: auto !important; }'
                                    ' details > summary { transform: none !important; }')
            figuras = p.locator('figure.diagrama')
            una_figura = que.figura is not None and figuras.count() > que.figura
            p.evaluate(SIN_PEGADOS, una_figura)
            if una_figura:
                figura = figuras.nth(que.figura)
                figura.evaluate(ABRIR_FIGURA)
                figura.scroll_into_view_if_needed()
                figura.screenshot(path=str(destino))
            else:
                if que.seccion or que.textos:
                    p.evaluate(BUSCAR_SECCION, [que.seccion, que.textos])
                p.screenshot(path=str(destino))
        finally:
            nav.close()
    for vieja in sorted(ctx.carpeta_tmp.glob('captura-*.png'))[:-LOGS_GUARDADOS]:
        try:
            vieja.unlink()
        except OSError:
            pass
    return destino


def captura_de_lo_cambiado(ctx: Contexto, resultados: list[Resultado]) -> tuple[str, str | None]:
    """La línea del resumen («Captura: …») y la ruta, o ('', None) si no toca capturar."""
    que = que_capturar(ctx, resultados)
    if que is None:
        return '', None
    donde = que.pagina + (f', figura {que.figura + 1}' if que.figura is not None
                          else f', sección «{que.textos[0] if que.textos else que.seccion}»'
                          if que.seccion or que.textos else '')
    try:
        ruta = capturar(ctx, que)
    except Exception as e:  # noqa: BLE001 — sin navegador o sin Playwright, lo comprobado sigue valiendo
        motivo = (str(e).strip().splitlines() or [type(e).__name__])[0]
        return f'Captura: no se pudo ({donde}): {_corta(motivo)}', None
    return f'Captura: {ruta_visible(ruta)} ({donde})', str(ruta)


# ── La caché, los logs y la orden ──

def carpeta_tmp() -> Path:
    c = Path(os.environ.get('SF_COMPROBAR_TMP') or Path(tempfile.gettempdir()) / 'sf-comprobar')
    c.mkdir(parents=True, exist_ok=True)
    return c


def archivo_cache(tmp: Path, raiz: Path) -> Path:
    clave = hashlib.sha256(str(raiz.resolve()).lower().encode('utf-8')).hexdigest()[:16]
    return tmp / f'cache-{clave}.json'


def archivo_tiempos(tmp: Path, raiz: Path) -> Path:
    """Lo que tardó cada test, uno para todos los worktrees del repositorio."""
    clave = hashlib.sha256(str(carpeta_comun(raiz) or raiz.resolve()).lower().encode('utf-8')).hexdigest()[:16]
    return tmp / f'tiempos-{clave}.json'


def leer_cache(ruta: Path) -> dict:
    try:
        datos = json.loads(ruta.read_text(encoding='utf-8'))
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def guardar_cache(ruta: Path, cache: dict) -> None:
    tmp = ruta.with_suffix(f'.{os.getpid()}.tmp')
    tmp.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding='utf-8')
    os.replace(tmp, ruta)


def ruta_visible(ruta: Path) -> str:
    """La ruta del log como se enseña: con ~ en lugar de la carpeta del usuario, para que no salga su nombre."""
    casa = Path.home()
    try:
        return str(Path('~') / ruta.resolve().relative_to(casa.resolve()))
    except ValueError:
        return str(ruta)


def escribir_log(tmp: Path, ctx: Contexto, elecciones: list[Eleccion], salidas: list[Salida],
                 sin_cubrir: list[str]) -> Path:
    ahora = datetime.datetime.now()
    ruta = tmp / f'{ahora:%Y-%m-%d-%H%M%S}-{os.getpid()}.log'
    trozos = [f'comprobar.py · {ahora:%Y-%m-%d %H:%M:%S} · {ctx.raiz.name}',
              f'base: {ctx.base} · todo: {ctx.todo} · sin caché: {ctx.sin_cache} · trabajos: {ctx.trabajos}', '']
    cambiados = ctx.proyecto.cambiados
    trozos.append('Cambiados: ' + ('todos' if cambiados is None else str(len(cambiados))))
    trozos += [f'  {c}' for c in (cambiados or [])[:300]]
    trozos += ['', 'Ronda 1, selección:']
    for e in elecciones:
        trozos.append(f'  {"corre" if e.corre else "salta"}  {e.comprobacion.nombre} [{e.comprobacion.origen}]'
                      f': {e.motivo}')
    if sin_cubrir:
        trozos += ['', 'Sin ningún test que diga cubrirlos:'] + [f'  {r}' for r in sin_cubrir]
    trozos += ['', 'Ronda 2, ejecución:']
    for s in salidas:
        orden = s.parte.orden if isinstance(s.parte.orden, str) else subprocess.list2cmdline(s.parte.orden)
        estado = 'no lanzada: ' + s.no_lanzada if s.no_lanzada else 'agotada' if s.agotada else f'código {s.codigo}'
        trozos += ['', '=' * 100, f'{s.parte.etiqueta} · {estado} · {s.segundos:.1f} s',
                   f'$ {orden}', f'(en {s.parte.comprobacion.carpeta or "."})', '-' * 100, s.texto.rstrip()]
    ruta.write_text('\n'.join(trozos) + '\n', encoding='utf-8')
    logs = sorted(tmp.glob('*.log'))
    for viejo in logs[:-LOGS_GUARDADOS]:
        try:
            viejo.unlink()
        except OSError:
            pass
    return ruta


def trabajos_por_defecto() -> int:
    """La mitad de los núcleos, y al menos dos. Cada parte suele ser más de un proceso (el runner y el navegador, git o
    node que abre): con una por núcleo se estorban, tardan más en total y agotan su plazo (en un equipo de 24, 6 min 24 s
    con 24 partes y 4 min 38 s con 12)."""
    return max(2, (os.cpu_count() or 4) // 2)


def comprobar(raiz: Path, base: str = 'develop', todo: bool = False, sin_cache: bool = False,
              solo_seleccion: bool = False, archivos: list[str] | None = None, trabajos: int | None = None,
              plazo: float = PLAZO_TOTAL, lanzar: Comprobacion | None = None) -> dict:
    """Las dos rondas. Devuelve lo que se enseña: las líneas, la selección, los resultados, el log y el código.
    Con `lanzar`, solo esa comprobación, sin seleccionar ni fiarse de la caché, y queda anotada como vista."""
    tmp = carpeta_tmp()
    proyecto = Proyecto(raiz, base, archivos, todo or lanzar is not None)
    ctx = Contexto(raiz, proyecto, base, todo, sin_cache or lanzar is not None, trabajos or trabajos_por_defecto(), tmp)
    ruta_cache = archivo_cache(tmp, raiz)
    cache = leer_cache(ruta_cache)
    if lanzar is not None:
        lanzar.origen = 'visto'
        comprobaciones = [lanzar]
    else:
        comprobaciones = juntar(ctx)
        ctx.comprobaciones = comprobaciones
    elecciones, sin_cubrir = seleccionar(ctx, comprobaciones, cache)
    seleccion = [{'nombre': e.comprobacion.nombre, 'grupo': e.comprobacion.grupo, 'corre': e.corre,
                  'motivo': e.motivo, 'origen': e.comprobacion.origen, 'cubre': e.comprobacion.cubre}
                 for e in elecciones]
    if solo_seleccion:
        lineas = [f'Aviso: {a}' for a in ([proyecto.aviso] if proyecto.aviso else []) + ctx.avisos]
        lineas += [f'{"corre" if e.corre else "salta"}  {e.comprobacion.nombre} [{e.comprobacion.origen}]: '
                   f'{e.motivo}' for e in elecciones]
        if sin_cubrir:
            lineas.append(f'Sin ningún test que diga cubrirlo: {", ".join(sin_cubrir)}')
        return {'lineas': lineas, 'seleccion': seleccion, 'sin_cubrir': sin_cubrir, 'resultados': [],
                'log': None, 'codigo': 0, 'avisos': ctx.avisos}
    elegidas = [e.comprobacion for e in elecciones if e.corre]
    duraciones = {**cache.pop('duraciones', {}), **duraciones_vistas(ctx)}  # las de la caché, de antes de lo visto
    ruta_tiempos = archivo_tiempos(tmp, raiz)
    tiempos = {**cache.pop('tiempos', {}), **leer_cache(ruta_tiempos)}  # los de la caché, de antes de compartirlos
    partes = preparar(ctx, elegidas, duraciones, tiempos)
    inicio = time.monotonic()
    salidas = ejecutar(ctx, partes, plazo - (time.monotonic() - inicio) - 5)
    resultados = juntar_salidas(salidas)
    paredes = _paredes(salidas)
    ahora = datetime.datetime.now().isoformat(timespec='seconds')
    pasadas = cache.setdefault('pasadas', {})
    huellas = {e.comprobacion.nombre: e.huella for e in elecciones}
    for r in resultados:
        nombre = r.comprobacion.nombre
        if r.ok:
            pasadas[nombre] = {'huella': huellas[nombre], 'hora': hora(ahora), 'fecha': ahora}
        else:
            pasadas.pop(nombre, None)
        if r.comprobacion.lector == 'pytest':
            medidos = {}
            for s in r.salidas:
                medidos.update(tiempos_pytest(r.comprobacion, s.texto))
            tiempos[nombre] = {**tiempos.get(nombre, {}), **medidos}
    corridas = {r.comprobacion.nombre for r in resultados}  # de las demás, lo que haya dejado otra vuelta mientras
    guardar_cache(ruta_tiempos, {**tiempos, **{n: x for n, x in leer_cache(ruta_tiempos).items() if n not in corridas}})
    guardar_cache(ruta_cache, cache)
    log = escribir_log(tmp, ctx, elecciones, salidas, sin_cubrir)
    for funcion in AL_TERMINAR:
        try:
            funcion(ctx, resultados)
        except Exception as e:  # el resumen sale siempre; sin la caché de esta vez, la próxima vuelta lo repite
            ctx.avisos.append(f'no se pudo terminar {funcion.__name__} ({_motivo(e)}): se intentará en la próxima '
                              'vuelta, que repite estas comprobaciones')
            for r in resultados:
                pasadas.pop(r.comprobacion.nombre, None)
            with contextlib.suppress(OSError):
                guardar_cache(ruta_cache, cache)
    visible = ruta_visible(log)
    lineas = lineas_resumen(ctx, elecciones, resultados, sin_cubrir, paredes, visible)
    linea_captura, captura = captura_de_lo_cambiado(ctx, resultados) if lanzar is None else ('', None)
    if linea_captura:
        lineas.insert(-1, linea_captura)
    if lanzar is not None and lanzar.nombre in vistas(ctx)['comprobaciones']:
        lineas.insert(-1, f'Anotada: «{lanzar.nombre}», que desde ahora corre en cada vuelta (--olvidar para quitarla)')
    if ctx.en_develop:
        lineas.insert(-1, f'Lo visto lanzar, al día en develop ({ctx.en_develop}): {VISTAS}')
    codigo = 0 if all(r.ok for r in resultados) else 1 if any(r.falla for r in resultados) else 3
    return {'lineas': lineas, 'seleccion': seleccion, 'sin_cubrir': sin_cubrir, 'codigo': codigo,
            'avisos': ctx.avisos,
            'log': str(log), 'log_visible': visible, 'cambiados': proyecto.cambiados, 'captura': captura,
            'resultados': [{'nombre': r.comprobacion.nombre, 'grupo': r.comprobacion.grupo, 'ok': r.ok,
                            'segundos': round(r.segundos, 1), 'total': r.total, 'fallidos': r.fallidos,
                            'fallos': [list(f) for f in r.fallos], 'nota': r.nota, 'problema': r.problema,
                            'sin_terminar': r.sin_terminar,
                            'partes': len(r.salidas)} for r in resultados]}


def _paredes(salidas: list[Salida]) -> dict[str, float]:
    """El tiempo de reloj de cada grupo: del primero que empezó al último que acabó (las partes van a la vez)."""
    por: dict[str, tuple[float, float]] = {}
    for s in salidas:
        if not s.fin:
            continue
        g = s.parte.comprobacion.grupo
        a, b = por.get(g, (s.inicio, s.fin))
        por[g] = (min(a, s.inicio), max(b, s.fin))
    return {g: b - a for g, (a, b) in por.items()}


LECTOR_DE_ORDEN = (('pytest', 'pytest'), ('unittest', 'unittest'), ('vitest', 'vitest'), ('jest', 'jest'),
                   ('playwright', 'playwright'), ('cargo test', 'cargo'), ('go test', 'go'), ('dotnet test', 'dotnet'),
                   ('bun test', 'bun'), ('tsc', 'tsc'), ('ruff', 'ruff'))


def a_mano(orden: str, nombre: str | None = None, cubre: list[str] | None = None, carpeta: str = '',
           lector: str | None = None) -> Comprobacion:
    """La comprobación de --lanzar: una orden propia, con el lector que se deduce de su texto si no se dice."""
    lector = lector or next((l for clave, l in LECTOR_DE_ORDEN if clave in orden), 'generico')
    nombre = nombre or orden
    return Comprobacion(nombre, nombre, orden, carpeta.strip('/'), cubre, lector, origen='visto')


def olvidar(raiz: Path, nombre: str) -> dict:
    tmp = carpeta_tmp()
    if compartido(raiz):
        ctx = Contexto(raiz, Proyecto(raiz, todo=True), 'develop', True, True, 1, tmp)
        try:
            habia = anotar_compartido(ctx, [], nombre)
        except OSError as e:
            return {'lineas': [f'No se pudo olvidar «{nombre}»: {_motivo(e)}'], 'codigo': 1}
        if not habia:
            return {'lineas': [f'Aviso: {a}' for a in ctx.avisos] + [f'Sin anotar: «{nombre}» no está en lo visto'],
                    'codigo': 1}
        lineas = [f'Aviso: {a}' for a in ctx.avisos] + [f'Olvidada: «{nombre}»']
        if ctx.en_develop:
            lineas.append(f'Lo visto lanzar, al día en develop ({ctx.en_develop})')
        return {'lineas': lineas, 'codigo': 0}
    ruta = _vistas_tmp(raiz, tmp)
    datos = leer_vistas(raiz, tmp)
    if datos['comprobaciones'].pop(nombre, None) is None:
        return {'lineas': [f'Sin anotar: «{nombre}» no está en lo visto'], 'codigo': 1}
    guardar_cache(ruta, datos)
    return {'lineas': [f'Olvidada: «{nombre}»'], 'codigo': 0}


# Lo que cubre, por el stack, lo que corre siempre porque la detección no lo sabe: se propone, no se supone.
CUBRE_POR_STACK = {
    'cargo': ['**/*.rs', '**/Cargo.toml', 'Cargo.lock', '**/tests/**', '**/build.rs'],
    'go': ['**/*.go', '**/go.mod', '**/go.sum', '**/testdata/**'],
    'dotnet': ['**/*.{cs,fs,vb,csproj,fsproj,vbproj,sln,props,targets}', '**/appsettings*.json'],
    'node': ['**/*.{js,jsx,ts,tsx,mjs,cjs,mts,cts,vue,svelte,astro,json,css,scss,html}'],
}


def cubre_propuesto(c: Comprobacion) -> list[str] | None:
    """Lo que se propone que cubra una detectada que no lo dice: su carpeta, si no está en la raíz; en la raíz, lo
    del stack. Los tests de Python que no nombran nada del proyecto, nada: no se puede saber."""
    if c.lector in ('pytest', 'unittest'):
        return None
    if c.carpeta:
        return [f'{c.carpeta}/**']
    if c.lector in CUBRE_POR_STACK:
        return list(CUBRE_POR_STACK[c.lector])
    if c.lector in ('vitest', 'jest', 'playwright', 'tsc', 'bun', 'generico'):
        return list(CUBRE_POR_STACK['node'])
    return None


def proponer(raiz: Path, escribir: bool = False) -> dict:
    """La declaración que se propone a partir de lo detectado y lo visto: lo declarado ya se queda como está; se
    añade lo que cubre cada detectada que no lo dice y, enteras, las lanzadas a mano. Lo que ya dice qué cubre no se
    declara: la detección lo sigue al día. Con `escribir`, la guarda en .sf/comprobar.json si añade algo."""
    tmp = carpeta_tmp()
    ctx = Contexto(raiz, Proyecto(raiz, todo=True), 'develop', True, True, 1, tmp)
    datos = declaracion(ctx) or {}
    declaradas = list(datos.get('comprobaciones') or [])
    ya = {e['nombre'] for e in declaradas if isinstance(e, dict) and isinstance(e.get('nombre'), str)}
    ignoradas = [_patron_nombre(x) for x in datos.get('ignorar') or [] if isinstance(x, str)]
    detectadas = sorted(detectar(ctx), key=lambda c: c.nombre)
    nuevas, saben, siempre = [], [], []
    for c in detectadas:
        if c.nombre in ya or any(x.match(c.nombre) for x in ignoradas):
            continue
        if c.cubre is not None:
            saben.append(c.nombre)
            continue
        cubre = cubre_propuesto(c)
        if cubre:
            nuevas.append({'nombre': c.nombre, 'cubre': cubre})
        else:
            siempre.append(c.nombre)
    for c in fuente_vista(ctx):
        if c.nombre not in ya and not any(x.match(c.nombre) for x in ignoradas):
            nuevas.append({'nombre': c.nombre, **{k: v for k, v in definicion(c).items()
                                                   if v not in (None, '') and not (k == 'grupo' and v == c.nombre)
                                                   and not (k == 'lector' and v == 'generico')}})
    propuesta = {**datos, 'comprobaciones': declaradas + nuevas}
    lineas = [f'Aviso: {a}' for a in ctx.avisos]
    lineas.append(f'Detectadas: {len(detectadas)} comprobaciones; declaradas ya: {len(declaradas)}')
    if nuevas:
        lineas.append(f'Se propone declarar {len(nuevas)}:')
        for e in nuevas:
            que = f'orden {e["orden"]}' if 'orden' in e else 'cubre ' + ', '.join(e['cubre'])
            lineas.append(f'  {e["nombre"]}: {que}')
    else:
        lineas.append('Nada que proponer: lo detectado ya dice qué cubre, o no se puede saber')
    if saben:
        lineas.append(f'Ya dicen qué cubren, sin declararlas: {len(saben)}')
    if siempre:
        muestra = ', '.join(siempre[:4]) + (f' y {len(siempre) - 4} más' if len(siempre) > 4 else '')
        lineas.append(f'Corren siempre (no se sabe qué cubren): {muestra}')
    if escribir and nuevas:
        ruta = raiz / DECLARACION
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(propuesta, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        lineas.append(f'Escrita: {DECLARACION}')
    return {'lineas': lineas, 'propuesta': propuesta, 'nuevas': nuevas, 'codigo': 0}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog='comprobar.py', description=__doc__.split('\n\n')[0])
    ap.add_argument('--repo', default='.', help='el proyecto (por defecto, la carpeta actual)')
    ap.add_argument('--base', default='develop', help='la rama con la que se compara lo cambiado')
    ap.add_argument('--todo', action='store_true', help='todas las comprobaciones, sin seleccionar')
    ap.add_argument('--sin-cache', action='store_true', help='sin fiarse de lo que ya pasó')
    ap.add_argument('--seleccion', action='store_true', help='solo la ronda 1: qué correría y por qué')
    ap.add_argument('--archivos', nargs='+', help='los archivos cambiados, en lugar de compararlos con la base')
    ap.add_argument('--trabajos', type=int, help='partes a la vez (por defecto, la mitad de los núcleos)')
    ap.add_argument('--plazo', type=float, default=PLAZO_TOTAL, help='segundos para todo (570)')
    ap.add_argument('--json', action='store_true', help='la salida en JSON')
    ap.add_argument('--lanzar', metavar='ORDEN', help='lanza solo esta orden propia y la anota como vista')
    ap.add_argument('--nombre', help='con --lanzar, cómo se llama (por defecto, la orden)')
    ap.add_argument('--cubre', nargs='+', metavar='PATRON', help='con --lanzar, lo que cubre')
    ap.add_argument('--carpeta', default='', help='con --lanzar, dónde se lanza (relativa a la raíz)')
    ap.add_argument('--lector', choices=sorted(LECTORES), help='con --lanzar, cómo se lee su salida')
    ap.add_argument('--olvidar', metavar='NOMBRE', help='quita de lo visto una comprobación lanzada a mano')
    ap.add_argument('--proponer', action='store_true', help='la declaración que se propone, sin lanzar nada')
    ap.add_argument('--escribir', action='store_true', help='con --proponer, la guarda en .sf/comprobar.json')
    a = ap.parse_args(argv)
    codigo, raiz = git(Path(a.repo), 'rev-parse', '--show-toplevel')
    if codigo:
        print(f'No es un repositorio git: {a.repo}', file=sys.stderr)
        return 2
    raiz = Path(raiz.strip())
    if a.olvidar:
        r = olvidar(raiz, a.olvidar)
    elif a.proponer:
        r = proponer(raiz, a.escribir)
    else:
        mano = a_mano(a.lanzar, a.nombre, a.cubre, a.carpeta, a.lector) if a.lanzar else None
        r = comprobar(raiz, a.base, a.todo, a.sin_cache, a.seleccion, a.archivos, a.trabajos, a.plazo, mano)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print('\n'.join(r['lineas']))
    return r['codigo']


if __name__ == '__main__':
    for _flujo in (sys.stdout, sys.stderr):
        if hasattr(_flujo, 'reconfigure'):
            _flujo.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
