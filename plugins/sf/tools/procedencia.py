"""De dónde salen la pantalla y la API de una aplicación en marcha (tarea 577, decisión 599). Lo usa sf_proxy.

La pantalla: de qué carpeta, rama y tarea. Vite no dice desde qué carpeta sirve sin ensuciar su consola, así que se
reconoce: sirve tal cual el package.json de su raíz, con un ETag que lleva el tamaño y la fecha de modificación, en
milisegundos, del archivo. Se compara con los package.json de las carpetas de trabajo del repositorio de la sesión: la que
coincide es la suya. No lanza nada, vale igual en Windows, macOS y Linux y, si Vite está en otra máquina detrás de un puerto
reenviado, no coincide ninguna y no se afirma nada. Con dos iguales, tampoco. La rama se lee del HEAD de esa carpeta.

La API: el server.proxy del vite.config de esa carpeta, leído como texto; nunca se ejecuta. Solo se entiende lo que se lee
con seguridad: textos literales, const, plantillas con ellos y variables de entorno con un valor por omisión. De los
archivos .env solo se toma la variable que nombra el proxy. Si depende de una, el resultado la nombra: el entorno con el que
se arrancó Vite puede decir otra cosa. Lo demás, «no se sabe», con el motivo.

Nunca salen de aquí la ruta entera de la carpeta, ni el usuario, la clave, la ruta o la consulta de una dirección.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import ssl
import time
import urllib.parse
from pathlib import Path

LOCALES = ('localhost', '127.0.0.1', '::1')
# Los nombres que busca Vite, en su orden: usa el primero que haya.
CONFIGURACIONES = tuple(f'vite.config.{x}' for x in ('js', 'mjs', 'ts', 'cjs', 'mts', 'cts'))
ESPERA = 2.0
OTRA_BUSQUEDA = 20.0  # segundos entre dos búsquedas de una carpeta que no aparece
FONDO = 4  # niveles de subcarpetas en que se busca la aplicación
MAX_CARPETAS = 3000
MAX_CONFIGURACION = 200_000
MAX_RUTAS = 12
SIN_MIRAR = {'node_modules', 'dist', 'build', 'out', 'target', 'vendor', 'venv', '__pycache__'}
ETAG = re.compile(r'^(?:W/)?"(\d+)-(\d+)"$')
BASE_DE_VITE = re.compile(r'public base URL of (/\S*)')
TAREA = re.compile(r'^(?:feature/|sub-)(\d+)(?=$|[-_])')


# ── La carpeta que sirve Vite ──
def _pedir(destino: str, camino: str) -> tuple[int, str, bytes]:
    """(código, ETag, principio del cuerpo) de una petición a la aplicación, que es de esta máquina."""
    d = urllib.parse.urlsplit(destino)
    if d.scheme == 'https':
        c = http.client.HTTPSConnection(d.hostname, d.port or 443, timeout=ESPERA, context=ssl._create_unverified_context())
    else:
        c = http.client.HTTPConnection(d.hostname, d.port or 80, timeout=ESPERA)
    try:
        c.request('GET', camino, headers={'Accept': '*/*', 'Accept-Encoding': 'identity'})
        r = c.getresponse()
        return r.status, r.getheader('ETag') or '', r.read(2000)
    finally:
        c.close()


def huella_servida(destino: str) -> tuple[int, int] | None:
    """(tamaño, fecha en ms) del package.json que sirve la aplicación, o None si no lo sirve como Vite. Lanza OSError o
    HTTPException si no responde."""
    codigo, etag, cuerpo = _pedir(destino, '/package.json')
    if codigo == 404:  # con «base», Vite dice cuál es
        m = BASE_DE_VITE.search(cuerpo.decode('utf-8', 'replace'))
        if m:
            codigo, etag, _ = _pedir(destino, m.group(1).rstrip('/') + '/package.json')
    m = ETAG.match(etag) if codigo == 200 else None
    return (int(m.group(1)), int(m.group(2))) if m else None


def es_la_servida(carpeta: Path, huella: tuple[int, int]) -> bool:
    try:
        st = (carpeta / 'package.json').stat()
    except OSError:
        return False
    return st.st_size == huella[0] and abs(st.st_mtime_ns / 1e6 - huella[1]) <= 1


def con_package(raiz: Path) -> list[Path]:
    """Las carpetas con package.json de una carpeta de trabajo, sin entrar en dependencias, en lo generado, en carpetas
    ocultas ni en otra carpeta de trabajo que haya dentro."""
    halladas, nivel, vistas = [], [raiz], 0
    for _ in range(FONDO + 1):
        siguiente = []
        for carpeta in nivel:
            vistas += 1
            if vistas > MAX_CARPETAS:
                return halladas
            try:
                with os.scandir(carpeta) as entradas:
                    for e in entradas:
                        if e.name == 'package.json':
                            halladas.append(carpeta)
                        elif (not e.name.startswith('.') and e.name.lower() not in SIN_MIRAR
                                and e.is_dir(follow_symlinks=False) and not os.path.exists(os.path.join(e.path, '.git'))):
                            siguiente.append(Path(e.path))
            except OSError:
                continue
        nivel = siguiente
    return halladas


def rama_de(git: Path) -> tuple[str, str]:
    """(rama, commit en corto si no hay rama) de una carpeta de trabajo, por el HEAD de su carpeta de git."""
    try:
        cabeza = (git / 'HEAD').read_text(encoding='utf-8').strip()
    except (OSError, ValueError):
        return '', ''
    if cabeza.startswith('ref: refs/heads/'):
        rama = cabeza[len('ref: refs/heads/'):]
        return ('', '') if rama == '.invalid' else (rama, '')  # .invalid: el formato reftable no lo dice aquí
    return '', cabeza[:7] if re.fullmatch(r'[0-9a-f]{40,64}', cabeza) else ''


def tarea_de(rama: str) -> int | None:
    m = TAREA.match(rama)
    return int(m.group(1)) if m else None


# ── El vite.config, leído sin ejecutarlo ──
class NoSeLee(Exception):
    """La configuración no se puede leer con seguridad; el mensaje, en español, es el motivo."""


NO_SE_ENTIENDE = 'su configuración no se puede leer con seguridad sin ejecutarla'
ABRE, CIERRA = {'(': ')', '[': ']', '{': '}'}, {')', ']', '}'}
PIEZA = re.compile(r'''(?P<nada>\s+|//[^\n]*|/\*.*?\*/)|(?P<s>'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*")'''
                   r'''|(?P<i>[\w$]+)|(?P<p>\?\?|\|\||\?\.|=>|\.\.\.|.)''', re.S)
EXPRESION_REGULAR = re.compile(r'/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/\w*')


def piezas(texto: str) -> list[tuple[str, str, bool]]:
    """El código en piezas (clase, valor, si empieza línea): s, texto; t, plantilla; i, nombre o número; r, expresión
    regular; p, signo. Sin comentarios."""
    salida, n, linea = [], 0, True
    while n < len(texto):
        if texto[n] == '`':
            fin = n + 1
            while fin < len(texto) and texto[fin] != '`':
                fin += 2 if texto[fin] == '\\' else 1
            if fin >= len(texto) or re.search(r'\$\{[^}]*$', texto[n + 1:fin]):  # sin cerrar, o con otra plantilla dentro
                raise NoSeLee(NO_SE_ENTIENDE)
            salida.append(('t', texto[n + 1:fin], linea))
            n, linea = fin + 1, False
            continue
        if texto[n] == '/' and texto[n:n + 2] not in ('//', '/*'):
            previa = salida[-1] if salida else ('p', '(', True)
            m = EXPRESION_REGULAR.match(texto, n)
            if m and (previa[0] == 'p' and previa[1] not in (')', ']', '}') or previa[1] == 'return'):
                salida.append(('r', m.group(), linea))
                n, linea = m.end(), False
                continue
        m = PIEZA.match(texto, n)
        n = m.end()
        if m.lastgroup == 'nada':
            linea = linea or '\n' in m.group()
            continue
        if m.group() in ('"', "'"):  # un texto sin cerrar
            raise NoSeLee(NO_SE_ENTIENDE)
        salida.append((m.lastgroup, m.group()[1:-1] if m.lastgroup == 's' else m.group(), linea))
        linea = False
    return salida


class Configuracion:
    """El vite.config en piezas, con su anidamiento, y lo poco que se resuelve de él."""

    def __init__(self, texto: str, carpeta: Path):
        self.carpeta = carpeta
        self.p = piezas(texto)
        self.dentro: list[int] = []  # para cada pieza, el sitio del signo que la encierra, o -1
        self.cierre: dict[int, int] = {}
        pila: list[int] = []
        for i, (clase, valor, _) in enumerate(self.p):
            if clase == 'p' and valor in CIERRA:
                if not pila or ABRE[self.p[pila[-1]][1]] != valor:
                    raise NoSeLee(NO_SE_ENTIENDE)
                self.cierre[pila.pop()] = i
            self.dentro.append(pila[-1] if pila else -1)
            if clase == 'p' and valor in ABRE:
                pila.append(i)
        if pila:
            raise NoSeLee(NO_SE_ENTIENDE)

    def es(self, i: int, *valores: str) -> bool:
        return 0 <= i < len(self.p) and self.p[i][0] in 'pi' and self.p[i][1] in valores

    def propiedades(self, llave: int) -> dict[str, tuple[int, int]]:
        """Las propiedades de un objeto: nombre → (desde, hasta) de su valor. NoSeLee si trae algo que no sea
        «nombre: valor», «nombre» o un método."""
        salida, i, fin = {}, llave + 1, self.cierre[llave]
        while i < fin:
            hasta = i
            while hasta < fin and not self.es(hasta, ','):
                hasta = self.cierre.get(hasta, hasta) + 1
            clase, valor, _ = self.p[i]
            if clase not in 'si':  # ...otro, [calculada]
                raise NoSeLee(NO_SE_ENTIENDE)
            if self.es(i + 1, ':'):
                salida[valor] = (i + 2, hasta)
            elif hasta == i + 1:
                salida[valor] = (i, hasta)
            i = hasta + 1
        return salida

    def constante(self, nombre: str) -> tuple[int, int] | None:
        """(desde, hasta) del valor de «const nombre = …», si solo hay una."""
        sitios = [i for i, x in enumerate(self.p) if x[:2] == ('i', nombre) and self.es(i - 1, 'const', 'let', 'var')]
        if len(sitios) != 1 or not self.es(sitios[0] - 1, 'const'):
            return None
        i = sitios[0] + 1
        while i < len(self.p) and not self.es(i, '=', ';', '=>'):  # salta el tipo
            i = self.cierre.get(i, i) + 1
        if not self.es(i, '='):
            return None
        desde = hasta = i + 1
        while hasta < len(self.p) and not self.es(hasta, ';', ',') and hasta not in self.cierre.values():
            sigue = self.es(hasta, '||', '??', '+', '.', '?.', '?', ':', 'as') or (
                hasta > desde and self.es(hasta - 1, '||', '??', '+', '.', '?.', '?', ':', '=', '!', 'await'))
            if hasta > desde and self.p[hasta][2] and not sigue:
                break
            hasta = self.cierre.get(hasta, hasta) + 1
        return desde, hasta

    def objeto(self, desde: int, hasta: int, vistas: tuple = ()) -> int:
        """El sitio de la llave del objeto que hay en ese valor, o en la const que nombra."""
        if self.es(desde, '{') and (self.cierre[desde] == hasta - 1 or self.es(self.cierre[desde] + 1, 'as', 'satisfies')):
            return desde
        if hasta == desde + 1 and self.p[desde][0] == 'i' and self.p[desde][1] not in vistas:
            otra = self.constante(self.p[desde][1])
            if otra:
                return self.objeto(*otra, (*vistas, self.p[desde][1]))
        raise NoSeLee(NO_SE_ENTIENDE)

    def variable(self, desde: int, hasta: int) -> tuple[str, str | None] | None:
        """(nombre, su valor en los .env o None) si es una variable de entorno: process.env.X, o env.X con
        const env = loadEnv(…)."""
        trozo = [x[1] for x in self.p[desde:hasta]]
        if len(trozo) > 3 and trozo[-1] == ']' and trozo[-3] == '[' and self.p[hasta - 2][0] == 's':
            nombre, antes = trozo[-2], trozo[:-3]
        elif len(trozo) > 2 and trozo[-2] in ('.', '?.'):
            nombre, antes = trozo[-1], trozo[:-2]
        else:
            return None
        if antes and antes[-1] == '?.':
            antes = antes[:-1]
        if antes == ['process', '.', 'env']:
            # Vite no pone los .env en process.env antes de leer su configuración; dotenv, sí.
            return nombre, self.de_los_env(nombre) if any('dotenv' in x[1] for x in self.p if x[0] == 's') else None
        sitio = self.constante(antes[0]) if len(antes) == 1 else None
        if not sitio or not self.es(sitio[0], 'loadEnv') or not self.es(sitio[0] + 1, '('):
            return None
        argumentos, i, cierra = [], sitio[0] + 2, self.cierre[sitio[0] + 1]
        while i < cierra:
            j = i
            while j < cierra and not self.es(j, ','):
                j = self.cierre.get(j, j) + 1
            argumentos.append(self.p[i:j])
            i = j + 1
        donde = ''.join(x[1] for x in argumentos[1]) if len(argumentos) > 1 else ''
        prefijos = argumentos[2] if len(argumentos) > 2 else [('s', 'VITE_', False)]
        if donde not in ('process.cwd()', '__dirname', 'import.meta.dirname', '.', './', '') or len(prefijos) != 1 or prefijos[0][0] != 's':
            raise NoSeLee(f'depende de la variable {nombre}, que no se sabe de dónde sale')
        return nombre, self.de_los_env(nombre) if nombre.startswith(prefijos[0][1]) else None

    def de_los_env(self, nombre: str) -> str | None:
        """El valor de una variable en los .env que lee Vite al desarrollar; el último manda. De los demás, nada."""
        hallado = None
        for archivo in ('.env', '.env.local', '.env.development', '.env.development.local'):
            try:
                texto = (self.carpeta / archivo).read_text(encoding='utf-8-sig')
            except (OSError, ValueError):
                continue
            for m in re.finditer(rf'^[ \t]*(?:export[ \t]+)?{re.escape(nombre)}[ \t]*=[ \t]*(.*)$', texto, re.M):
                valor = m.group(1).strip()
                entre = re.match(r'''(["'`])(.*?)\1''', valor)
                hallado = entre.group(2) if entre else re.sub(r'\s*#.*$', '', valor)
                if '$' in hallado:  # se compone con otras variables
                    raise NoSeLee(f'depende de la variable {nombre}, que se compone con otras')
        return hallado

    def texto(self, desde: int, hasta: int, variables: list[str], vistas: tuple = ()) -> str:
        """El texto que vale esa expresión. Apunta en `variables` las de entorno de las que depende."""
        while self.es(desde, '(') and self.cierre[desde] == hasta - 1:
            desde, hasta = desde + 1, hasta - 1
        for i in range(desde, hasta):
            if self.dentro[i] == self.dentro[desde] and self.es(i, 'as'):
                hasta = i
                break
        if self.es(hasta - 1, '!'):
            hasta -= 1
        if hasta <= desde:
            raise NoSeLee(NO_SE_ENTIENDE)
        signos = [i for i in range(desde, hasta) if self.dentro[i] == self.dentro[desde] and self.p[i][0] == 'p']
        for i in signos:
            if self.es(i, '?', '=>', ':'):
                raise NoSeLee(NO_SE_ENTIENDE)
        o = next((i for i in signos if self.es(i, '||', '??')), None)
        if o is not None:
            de_entorno = self.variable(desde, o)
            if not de_entorno:
                raise NoSeLee(NO_SE_ENTIENDE)
            variables.append(de_entorno[0])
            vale = de_entorno[1] is not None and (de_entorno[1] or self.es(o, '??'))
            return de_entorno[1] if vale else self.texto(o + 1, hasta, variables, vistas)
        mas = next((i for i in signos if self.es(i, '+')), None)
        if mas is not None:
            return self.texto(desde, mas, variables, vistas) + self.texto(mas + 1, hasta, variables, vistas)
        clase, valor, _ = self.p[desde]
        if hasta == desde + 1:
            if clase == 's' and '\\' not in valor:
                return valor
            if clase == 'i' and valor.isdigit():
                return valor
            if clase == 't' and '\\' not in valor:
                return self.plantilla(valor, variables, vistas)
            if clase == 'i' and valor not in vistas:
                otra = self.constante(valor)
                if otra:
                    return self.texto(*otra, variables, (*vistas, valor))
        de_entorno = self.variable(desde, hasta)
        if de_entorno:
            variables.append(de_entorno[0])
            if de_entorno[1]:
                return de_entorno[1]
            raise NoSeLee(f'depende de la variable {de_entorno[0]}, que no se ve desde aquí')
        raise NoSeLee(NO_SE_ENTIENDE)

    def plantilla(self, valor: str, variables: list[str], vistas: tuple) -> str:
        """Una plantilla: sus ${…}, resueltos como si estuvieran escritos aparte, en la misma configuración."""
        def resuelta(m: re.Match) -> str:
            nuevas = piezas(m.group(1))
            if any(x[1] in ABRE or x[1] in CIERRA for x in nuevas if x[0] == 'p'):
                raise NoSeLee(NO_SE_ENTIENDE)
            desde = len(self.p)
            self.p += nuevas
            self.dentro += [-2] * len(nuevas)
            try:
                return self.texto(desde, len(self.p), variables, vistas)
            finally:
                del self.p[desde:], self.dentro[desde:]
        salida = re.sub(r'\$\{([^{}]*)\}', resuelta, valor)
        if '${' in salida:
            raise NoSeLee(NO_SE_ENTIENDE)
        return salida

    def proxy(self) -> int | None:
        """El sitio de la llave de server.proxy, o None si no lo hay. NoSeLee si no está claro cuál se usa."""
        servidores = []
        for i, (clase, valor, _) in enumerate(self.p):
            if valor == 'server' and clase in 'si' and self.es(self.dentro[i], '{') and self.es(i - 1, '{', ',') and self.es(i + 1, ':', ',', '}'):
                fuera = self.dentro[i] - 1
                if self.es(fuera, ':'):  # dentro de otra propiedad (test.server, de Vitest)
                    continue
                if self.es(fuera, '?'):
                    raise NoSeLee('su configuración cambia según el caso')
                if self.es(fuera, 'return') and any(self.es(j, 'if', 'switch') and self.dentro[j] == self.dentro[fuera]
                                                    for j in range(len(self.p))):
                    raise NoSeLee('su configuración cambia según el caso')
                servidores.append(i)
            if valor == 'proxy' and clase == 'i' and self.es(i - 1, '.', '?.'):
                raise NoSeLee('su configuración cambia el proxy sobre la marcha')
        if any(x[:2] == ('i', 'mergeConfig') for x in self.p):
            raise NoSeLee('su configuración se junta con la de otro archivo')
        if len(servidores) > 1:
            raise NoSeLee('su configuración cambia según el caso')
        if not servidores:
            if any(self.es(i, '...') for i in range(len(self.p))) or not any(self.es(i, 'default', 'exports') for i in range(len(self.p))):
                raise NoSeLee(NO_SE_ENTIENDE)
            return None
        i = servidores[0]
        encierra = self.dentro[i]
        if any(self.es(j, '...') and self.dentro[j] == encierra for j in range(len(self.p))):
            raise NoSeLee('su configuración se junta con la de otro archivo')
        valores = self.propiedades(encierra)['server']
        suyas = self.propiedades(self.objeto(*valores))
        return self.objeto(*suyas['proxy']) if 'proxy' in suyas else None


def origen_de(url: str) -> str | None:
    """Solo protocolo, máquina y puerto de una dirección: sin usuario, clave, ruta ni consulta."""
    try:
        p = urllib.parse.urlsplit(url.strip())
        puerto = p.port
    except ValueError:
        return None
    host = (p.hostname or '').lower()
    if p.scheme not in ('http', 'https', 'ws', 'wss') or not re.fullmatch(r'[\w.:-]+', host):
        return None
    return f'{p.scheme}://{f"[{host}]" if ":" in host else host}' + (f':{puerto}' if puerto else '')


def es_local(origen: str) -> bool:
    return (urllib.parse.urlsplit(origen).hostname or '') in LOCALES


def api_de(carpeta: Path) -> dict:
    """A dónde manda la API el Vite de esa carpeta: {"archivo", "destinos": [{"rutas", "direccion", "local", "variables"}],
    "motivo"}. Un destino sin «direccion» no se sabe, y lleva su «motivo». Sin destinos ni motivo, Vite no reenvía nada."""
    archivo = next((carpeta / n for n in CONFIGURACIONES if (carpeta / n).is_file()), None)
    try:
        guiones = json.loads((carpeta / 'package.json').read_text(encoding='utf-8-sig')).get('scripts') or {}
        otra = any(re.search(r'\bvite\b[^&|;]*\s(?:--config|-c)\b', str(x)) for x in guiones.values())
    except (OSError, ValueError, AttributeError):
        otra = False
    if otra:
        return {'archivo': '', 'destinos': [], 'motivo': 'el proyecto puede arrancar Vite con otra configuración (--config)'}
    if not archivo:
        return {'archivo': '', 'destinos': [], 'motivo': ''}
    salida: dict = {'archivo': archivo.name, 'destinos': [], 'motivo': ''}
    try:
        if archivo.stat().st_size > MAX_CONFIGURACION:
            raise NoSeLee(NO_SE_ENTIENDE)
        c = Configuracion(archivo.read_text(encoding='utf-8-sig'), carpeta)
        llave = c.proxy()
        entradas = c.propiedades(llave) if llave is not None else {}
    except NoSeLee as err:
        return {**salida, 'motivo': str(err)}
    except (OSError, ValueError, KeyError, IndexError, RecursionError):
        return {**salida, 'motivo': NO_SE_ENTIENDE}
    por_destino: dict[tuple, dict] = {}
    for ruta, (desde, hasta) in entradas.items():
        variables: list[str] = []
        direccion, motivo = None, ''
        try:
            if c.es(desde, '{'):
                suyas = c.propiedades(desde)
                if 'target' not in suyas:
                    raise NoSeLee(NO_SE_ENTIENDE)
                desde, hasta = suyas['target']
            direccion = origen_de(c.texto(desde, hasta, variables))
            motivo = '' if direccion else NO_SE_ENTIENDE
        except NoSeLee as err:
            motivo = str(err)
        except (ValueError, KeyError, IndexError, RecursionError):
            motivo = NO_SE_ENTIENDE
        variables = sorted(set(variables))
        d = por_destino.setdefault((direccion, motivo, tuple(variables)), {
            'rutas': [], 'direccion': direccion, 'local': es_local(direccion) if direccion else None,
            'variables': variables, 'motivo': motivo})
        if len(d['rutas']) < MAX_RUTAS:
            d['rutas'].append(ruta[:80])
    salida['destinos'] = list(por_destino.values())
    return salida


# ── Todo junto ──
def procedencia(destino: str, carpetas: list[tuple[Path, Path | None]], antes: tuple | None = None) -> tuple[dict, tuple | None]:
    """De dónde salen la pantalla y la API de la aplicación que sirve `destino`, buscando en `carpetas`, pares (carpeta de
    trabajo, su carpeta de git o None). `antes`, lo hallado la vez anterior, evita buscar otra vez. Devuelve (lo que
    se enseña, lo hallado)."""
    def no_se_sabe(motivo: str) -> tuple[dict, None]:
        return {'pantalla': {'motivo': motivo}, 'api': {'archivo': '', 'destinos': [], 'motivo': 'no se sabe de qué carpeta es la pantalla'}}, None
    try:
        huella = huella_servida(destino)
    except (OSError, http.client.HTTPException, ValueError):
        return no_se_sabe('la aplicación no responde')
    if not huella:
        return no_se_sabe('no la sirve Vite, o no desde la carpeta de un proyecto')
    if antes and antes[0] == 'sin' and antes[1] == huella and time.monotonic() - antes[2] < OTRA_BUSQUEDA:
        return no_se_sabe(antes[3])[0], antes
    if not (antes and antes[0] in carpetas and es_la_servida(antes[1], huella)):
        halladas = [(c, sub) for c in carpetas for sub in con_package(c[0]) if es_la_servida(sub, huella)]
        if len(halladas) != 1:
            motivo = 'hay varias carpetas iguales' if halladas else 'no es ninguna carpeta de este proyecto en este equipo'
            return no_se_sabe(motivo)[0], ('sin', huella, time.monotonic(), motivo)
        antes = halladas[0]
    (raiz, git), carpeta = antes
    rama, commit = rama_de(git) if git else ('', '')
    relativa = carpeta.relative_to(raiz).as_posix()
    pantalla = {'carpeta': raiz.name + ('' if relativa == '.' else f'/{relativa}'), 'rama': rama, 'commit': commit,
                'tarea': tarea_de(rama), 'git': git is not None}
    return {'pantalla': pantalla, 'api': api_de(carpeta)}, antes
