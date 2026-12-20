"""Qué enseña la web en caliente (tarea 598, decisión 609): develop con las ramas de las tareas en curso que tocan la web,
juntas en un solo commit. Lo usa previsualizacion.py.

Solo lee: ni cambia una rama, ni toca la carpeta de trabajo de una tarea, ni su índice. La mezcla se calcula con «git
merge-tree --write-tree» (git 2.38) y queda en commits sueltos, que nadie apunta más que la carpeta de previsualización.

- De cada tarea entra lo que tiene con commit: su rama y la de su subagente. La de retoques entra además con lo guardado sin
  commit en la carpeta de su subagente (foto_de: un índice aparte y un commit suelto).
- La que choca se queda fuera entera, con su motivo, y las demás siguen. Los retoques van los primeros y las otras en el orden
  en que entraron: una nueva no echa a una que ya se ve.
- Una versión que rompió la web no vuelve a entrar; si de esa tarea se vio antes otra que iba bien, sigue esa.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from cola import subagentes_de

RETOQUE = re.compile(r'\bc\d{1,4}\b')  # la referencia de un comentario, en un paso de la tarea (decisión 589)
A_MEDIAS = ('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge', 'rebase-apply')
# Lo que no es ni de la web ni de la API: documentos, la SF, la integración continua.
DE_NADIE = re.compile(r'^(?:docs?|sf|\.[^/]+)/|(?:^|/)(?:LICENSE|\.gitignore|\.gitattributes|\.editorconfig)$|\.(?:md|txt)$', re.I)
# Con la aplicación en la raíz, las carpetas que no son suyas: por su nombre o porque llevan el manifiesto de otro proyecto.
SERVIDOR = re.compile(r'^(?:api|server|backend|servidor|supabase|functions)/', re.I)
MANIFIESTOS = {'package.json', 'pyproject.toml', 'requirements.txt', 'go.mod', 'cargo.toml', 'composer.json', 'pom.xml', 'gemfile'}
BLOQUEOS = (('pnpm-lock.yaml', 'pnpm'), ('yarn.lock', 'yarn'), ('bun.lock', 'bun'), ('bun.lockb', 'bun'), ('package-lock.json', 'npm'), ('npm-shrinkwrap.json', 'npm'))
CONFIGURACION = re.compile(r'(?:^|/)(?:vite|postcss|tailwind|svelte|babel)\.config\.\w+$|(?:^|/)(?:tsconfig[\w.]*\.json|\.postcssrc\S*|\.babelrc\S*)$')


class NoSePuede(Exception):
    """El mensaje, en español, es el motivo."""


def correr(raiz: Path, *args: str, indice: Path | None = None, entrada: bytes | None = None, entorno: dict | None = None,
           plazo: float = 120) -> subprocess.CompletedProcess:
    """Lanza git ahí: sin ventana, sin hooks, sin preguntar y sin tomar el bloqueo del índice de nadie."""
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    e.update(GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0', LC_ALL='C', **(entorno or {}))
    if indice is not None:
        e['GIT_INDEX_FILE'] = str(indice)
    try:
        return subprocess.run(['git', '-c', f'core.hooksPath={os.devnull}', '-c', 'core.quotePath=false', '-c', 'core.fsmonitor=false',
                               '-c', 'gc.auto=0', '-C', str(raiz), *args],
                              **({'input': entrada} if entrada is not None else {'stdin': subprocess.DEVNULL}), capture_output=True, env=e,
                              timeout=plazo, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (OSError, subprocess.SubprocessError) as err:
        return subprocess.CompletedProcess(args, 255, b'', str(err).encode('utf-8', 'replace'))


def texto(r: subprocess.CompletedProcess) -> str:
    return r.stdout.decode('utf-8', 'replace').strip()


def lista(r: subprocess.CompletedProcess) -> list[str]:
    return [x for x in r.stdout.decode('utf-8', 'surrogateescape').split('\0') if x] if r.returncode == 0 else []


def motivo_de(r: subprocess.CompletedProcess) -> str:
    return (r.stderr.decode('utf-8', 'replace').strip().splitlines() or ['git no ha dicho por qué'])[-1]


def leer_cola(raiz: Path) -> list[dict] | None:
    """Las tareas en curso de la cola del proyecto, que aquí solo se lee. None si no se puede leer ahora."""
    try:
        datos = json.loads((raiz / '.sf' / 'peticiones.json').read_text(encoding='utf-8-sig'))
        return [t for t in datos['peticiones'] if isinstance(t, dict) and isinstance(t.get('id'), int) and t.get('estado') == 'en-curso']
    except FileNotFoundError:
        return []
    except (OSError, ValueError, KeyError, TypeError):
        return None


def referencias(t: dict) -> int:
    """Cuántos pasos de la tarea llevan la referencia de un comentario."""
    return sum(1 for p in t.get('pasos') or [] if isinstance(p, dict) and RETOQUE.search(str(p.get('texto') or '')))


# ── La aplicación: en qué carpeta está y qué es suyo ──
def es_vite(guion: object) -> bool:
    """Si ese guion de package.json arranca el servidor de Vite, solo o con más cosas."""
    return isinstance(guion, str) and re.search(r'(?<![\w./@-])vite(?![\w/@:-])(?!\s+(?:build|preview|optimize)\b)', guion) is not None


def solo_vite(guion: str) -> bool:
    """Si es solo Vite: entonces admite detrás el puerto y la máquina."""
    return re.fullmatch(r'(?:cross-env\s+)?(?:[A-Z_][A-Z0-9_]*=\S*\s+)*(?:npx\s+)?vite(?:\s+[^&|;<>]*)?', guion.strip()) is not None


class Aplicacion:
    """La aplicación web de un proyecto, vista en un commit: su carpeta, su orden de desarrollo y qué archivos son suyos."""

    def __init__(self, repo: Path, commit: str, carpeta: str):
        self.repo, self.carpeta = repo, carpeta
        self.rutas = {}  # ruta → blob, solo de manifiestos y bloqueos
        for linea in lista(correr(repo, 'ls-tree', '-r', '-z', commit)):
            datos, _, ruta = linea.partition('\t')
            nombre = ruta.rpartition('/')[2].lower()
            if nombre in MANIFIESTOS or nombre == '.npmrc' or nombre == '.yarnrc.yml' or any(nombre == b for b, _ in BLOQUEOS):
                self.rutas[ruta] = datos.split()[-1]
        self.paquetes = {}
        for ruta in self.rutas:
            if ruta.rpartition('/')[2] == 'package.json' and 'node_modules/' not in ruta:
                self.paquetes[ruta.rpartition('/')[0]] = leer_json(repo, commit, ruta)
        if not isinstance(self.paquetes.get(carpeta), dict):
            raise NoSePuede(f'el package.json de {carpeta or "la raíz"} no está o no se puede leer')
        guion = (self.paquetes[carpeta].get('scripts') or {}).get('dev')
        self.guion = guion if isinstance(guion, str) else ''
        self.hermanas = self._hermanas()
        self.gestor, self.carpeta_bloqueo, self.bloqueo = self._gestor()

    def _hermanas(self) -> list[str]:
        """Las carpetas de los paquetes del propio repositorio que usa la aplicación, también a través de otro."""
        por_nombre = {p['name']: c for c, p in self.paquetes.items() if isinstance(p, dict) and isinstance(p.get('name'), str)}
        vistas, por_ver = {self.carpeta}, [self.carpeta]
        while por_ver:
            actual = por_ver.pop()
            paquete = self.paquetes.get(actual)
            for campo in ('dependencies', 'devDependencies', 'peerDependencies', 'optionalDependencies'):
                for nombre, version in ((paquete or {}).get(campo) or {}).items() if isinstance(paquete, dict) else ():
                    m = re.match(r'(?:file|link|portal):(.+)', str(version))
                    otra = os.path.normpath(os.path.join(actual, m.group(1))).replace('\\', '/').strip('.') if m else por_nombre.get(nombre)
                    if otra and otra in self.paquetes and otra not in vistas:
                        vistas.add(otra)
                        por_ver.append(otra)
        return sorted(vistas - {self.carpeta})

    def _gestor(self) -> tuple[str, str, str]:
        """(npm, pnpm, yarn o bun; la carpeta donde se instala; su archivo de bloqueo o ''): el bloqueo más cercano, hacia arriba."""
        carpeta = self.carpeta
        while True:
            for nombre, gestor in BLOQUEOS:
                ruta = f'{carpeta}/{nombre}' if carpeta else nombre
                if ruta in self.rutas:
                    return gestor, carpeta, ruta
            if not carpeta:
                break
            carpeta = carpeta.rpartition('/')[0]
        dicho = str((self.paquetes[self.carpeta] or {}).get('packageManager') or '').partition('@')[0]
        return (dicho if dicho in ('npm', 'pnpm', 'yarn', 'bun') else 'npm'), self.carpeta, ''

    def es_suyo(self, ruta: str) -> bool:
        """Si un archivo del repositorio es de la web."""
        for c in self.hermanas:
            if c and ruta.startswith(c + '/'):
                return True
        if self.carpeta:
            return ruta.startswith(self.carpeta + '/') or ruta in (self.bloqueo, 'package.json' if not self.carpeta_bloqueo else None)
        if DE_NADIE.search(ruta) or SERVIDOR.match(ruta):
            return False
        carpetas = ruta.split('/')[:-1]
        return not any(f'{"/".join(carpetas[:n])}/{m}' in {r.lower() for r in self.rutas} for n in range(1, len(carpetas) + 1) for m in MANIFIESTOS)

    def de_fuera(self, rutas: list[str]) -> list[str]:
        """Las carpetas de primer nivel (o archivos) con código que no es de la web: lo que la previsualización no enseña."""
        return sorted({r.partition('/')[0] for r in rutas if not self.es_suyo(r) and not DE_NADIE.search(r)})

    def huella_dependencias(self) -> str:
        """Lo que decide qué hay que instalar: el bloqueo y lo que piden los package.json de la web."""
        suyos = {}
        for c in {self.carpeta, self.carpeta_bloqueo, *self.hermanas}:
            p = self.paquetes.get(c)
            if isinstance(p, dict):
                suyos[c] = {k: p.get(k) for k in ('dependencies', 'devDependencies', 'peerDependencies', 'optionalDependencies', 'overrides',
                                                  'resolutions', 'pnpm', 'workspaces', 'packageManager') if p.get(k)}
        return json.dumps([self.gestor, self.carpeta_bloqueo, self.rutas.get(self.bloqueo, ''), suyos], sort_keys=True)

    def toca_dependencias(self, rutas: list[str]) -> bool:
        return any(r == self.bloqueo or (r.rpartition('/')[2] in ('package.json', '.npmrc') and self.es_suyo(r)) for r in rutas)


def leer_json(repo: Path, commit: str, ruta: str) -> object:
    try:
        return json.loads(correr(repo, 'show', f'{commit}:{ruta}').stdout.decode('utf-8-sig'))
    except ValueError:
        return None


def aplicaciones(repo: Path, commits: list[str]) -> list[str]:
    """Las carpetas con una aplicación de Vite (un package.json cuyo guion «dev» lo arranca) en alguno de esos commits; las
    del primero que tenga alguna."""
    for commit in commits:
        halladas = []
        for ruta in lista(correr(repo, 'ls-tree', '-r', '-z', '--name-only', commit)):
            if ruta.rpartition('/')[2] != 'package.json' or 'node_modules/' in ruta:
                continue
            p = leer_json(repo, commit, ruta)
            if isinstance(p, dict) and isinstance(p.get('scripts'), dict):
                deps = {**(p.get('dependencies') or {}), **(p.get('devDependencies') or {})}
                dev = p['scripts'].get('dev')
                if es_vite(dev) or (isinstance(dev, str) and 'vite' in deps and 'workspaces' not in p):
                    halladas.append(ruta.rpartition('/')[0])
        if halladas:
            return halladas
    return []


# ── Las ramas, leídas de sus archivos: se miran cada segundo ──
def ramas_de(comun: Path) -> dict[str, str]:
    """Cada rama local y su commit, sin lanzar git salvo si el repositorio usa el formato reftable."""
    if (comun / 'reftable').exists():
        r = correr(comun, 'for-each-ref', '--format=%(refname:lstrip=2) %(objectname)', 'refs/heads')
        return dict(x.rsplit(' ', 1) for x in texto(r).splitlines() if ' ' in x)
    ramas = {}
    try:
        for linea in (comun / 'packed-refs').read_text(encoding='utf-8').splitlines():
            sha, _, nombre = linea.partition(' ')
            if nombre.startswith('refs/heads/'):
                ramas[nombre[len('refs/heads/'):]] = sha
    except (OSError, ValueError):
        pass
    cabezas = comun / 'refs' / 'heads'
    for carpeta, _, archivos in os.walk(cabezas):
        for a in archivos:
            ruta = Path(carpeta) / a
            try:
                sha = ruta.read_text(encoding='utf-8').strip()
            except (OSError, ValueError):
                continue
            if re.fullmatch(r'[0-9a-f]{40,64}', sha):
                ramas[ruta.relative_to(cabezas).as_posix()] = sha
    return ramas


def carpetas_por_rama(comun: Path) -> dict[str, tuple[Path, Path]]:
    """rama → (su carpeta de trabajo, la carpeta de git de ella), sin la principal."""
    salida = {}
    try:
        suyas = list((comun / 'worktrees').iterdir())
    except OSError:
        return salida
    for suya in suyas:
        try:
            cabeza = (suya / 'HEAD').read_text(encoding='utf-8').strip()
            raiz = Path((suya / 'gitdir').read_text(encoding='utf-8').strip()).parent
        except (OSError, ValueError):
            continue
        if cabeza.startswith('ref: refs/heads/') and raiz.is_dir():
            salida[cabeza[len('ref: refs/heads/'):]] = (raiz, suya)
    return salida


def foto_de(carpeta: Path, suya: Path, indice: Path, cabeza: str) -> str:
    """Un commit suelto con lo que hay guardado en esa carpeta de trabajo, con o sin commit, sin tocar nada de ella; el de su
    rama si no hay nada más, o si tiene un merge a medias (llevaría las marcas del choque)."""
    if any((suya / x).exists() for x in A_MEDIAS):
        return cabeza
    marca = indice.with_name(indice.name + '.de')
    try:
        st = (suya / 'index').stat()
        de = f'{st.st_mtime_ns}-{st.st_size}-{cabeza}'
        if not indice.exists() or not marca.exists() or marca.read_text(encoding='utf-8') != de:
            shutil.copyfile(suya / 'index', indice)  # con las fechas que git ya tiene apuntadas, mirar lo cambiado es rápido
            marca.write_text(de, encoding='utf-8')
    except OSError:
        return cabeza
    if correr(carpeta, 'add', '-A', indice=indice).returncode:
        return cabeza
    arbol = texto(correr(carpeta, 'write-tree', indice=indice))
    if not arbol or arbol == texto(correr(carpeta, 'rev-parse', f'{cabeza}^{{tree}}')):
        return cabeza
    return juntar_commit(carpeta, arbol, [cabeza], 'Guardado sin commit')


def juntar_commit(repo: Path, arbol: str, padres: list[str], mensaje: str) -> str:
    """Un commit suelto. Su fecha es la del último de sus padres, así que lo mismo da siempre el mismo commit."""
    fecha = max(texto(correr(repo, 'show', '-s', '--format=%ct', '--no-walk', *padres)).split() or ['0'], key=int)
    quien = {f'GIT_{q}_{k}': v for q in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'Software Factory'), ('EMAIL', 'sf@localhost'), ('DATE', f'{fecha} +0000'))}
    r = correr(repo, 'commit-tree', arbol, *[x for p in padres for x in ('-p', p)], '-m', mensaje, entorno=quien)
    if r.returncode:
        raise NoSePuede(f'git no puede preparar la mezcla: {motivo_de(r)}')
    return texto(r)


class Mezcla:
    """La mezcla de develop con las tareas en curso de un proyecto. `datos`, la carpeta donde guarda sus índices."""

    def __init__(self, repo: Path, comun: Path, proyecto: Path, datos: Path, carpeta: str):
        self.repo, self.comun, self.proyecto, self.datos, self.carpeta = repo, comun, proyecto, datos, carpeta
        self.orden: list[int] = []
        self.rotas: dict[int, dict[tuple, str]] = {}  # tarea → cada versión que rompió la web y por qué
        self.buenas: dict[int, tuple] = {}  # tarea → la última versión que se vio y no la rompió
        self._cambios: dict[tuple, list[str]] = {}
        self._dentro: dict[tuple, bool] = {}
        self._firma_base: tuple = ()

    def es_antecesor(self, a: str, b: str) -> bool:
        clave = (a, b)
        if clave not in self._dentro:
            self._dentro[clave] = correr(self.repo, 'merge-base', '--is-ancestor', a, b).returncode == 0
        return self._dentro[clave]

    def cambios(self, base: str, punta: str) -> list[str]:
        """Los archivos que cambia una punta desde que salió de develop."""
        clave = (base, punta)
        if clave not in self._cambios:
            self._cambios[clave] = lista(correr(self.repo, 'diff', '--name-only', '-z', '--no-renames', f'{base}...{punta}'))
        return self._cambios[clave]

    def retoques(self, tareas: list[dict], app: Aplicacion | None, base: str, ramas: dict[str, str]) -> int | None:
        """La tarea de los retoques: la que más comentarios lleva en sus pasos, si no cambia también la API (esa va en su
        propia tarea, decisión 607)."""
        posibles = []
        for t in tareas:
            n = referencias(t)
            if n and app and any(app.de_fuera(self.cambios(base, p)) for p in self.puntas(t, ramas, base)):
                continue
            if n:
                posibles.append((-n, t['id']))
        return min(posibles)[1] if posibles else None

    def puntas(self, t: dict, ramas: dict[str, str], base: str) -> tuple:
        """Los commits que forman lo que lleva hecho una tarea: su rama y las de sus subagentes, sin los que ya están en otro
        ni en develop."""
        nombres = [t.get('rama'), *(aux for _, aux in subagentes_de(t)), f'sub-{t["id"]}']
        shas = list(dict.fromkeys(ramas[n] for n in nombres if n and n in ramas))
        shas = [s for s in shas if not self.es_antecesor(s, base)]
        return tuple(s for s in shas if not any(s != o and self.es_antecesor(s, o) for o in shas))

    def con_lo_guardado(self, t: dict, ramas: dict[str, str], base: str, carpetas: dict) -> tuple:
        """Las puntas de la tarea de retoques, con lo guardado sin commit en la carpeta de su subagente."""
        puntas = list(self.puntas(t, ramas, base))
        for n in dict.fromkeys([*(aux for _, aux in subagentes_de(t)), f'sub-{t["id"]}']):
            if n and n in ramas and n in carpetas:
                foto = foto_de(*carpetas[n], self.datos / f'indice-{t["id"]}', ramas[n])
                if foto != ramas[n]:
                    puntas = [p for p in puntas if p != ramas[n]] + [foto]
        return tuple(puntas)

    def mirar(self) -> tuple | None:
        """Lo que hay ahora: (develop, la tarea de retoques, {tarea: sus puntas}, las tareas). Dos miradas iguales, la misma
        mezcla. None si la cola no se puede leer en este momento."""
        tareas, ramas = leer_cola(self.proyecto), ramas_de(self.comun)
        if tareas is None:
            return None
        base = ramas.get('develop')
        if not base:
            raise NoSePuede('el repositorio no tiene rama develop')
        firma = (base, json.dumps([[t['id'], t.get('rama'), t.get('pasos')] for t in tareas], sort_keys=True), tuple(sorted(ramas.items())))
        if firma != self._firma_base:
            try:
                app = Aplicacion(self.repo, base, self.carpeta)
            except NoSePuede:
                app = None
            self._retoques, self._firma_base = self.retoques(tareas, app, base, ramas), firma
        carpetas = carpetas_por_rama(self.comun)
        puntas = {t['id']: (self.con_lo_guardado(t, ramas, base, carpetas) if t['id'] == self._retoques else self.puntas(t, ramas, base))
                  for t in tareas}
        return base, self._retoques, puntas, {t['id']: str(t.get('texto') or '') for t in tareas}

    def anadir(self, hasta: str, puntas: tuple) -> tuple[str, list[str], str]:
        """(la mezcla con esas puntas, los archivos que chocan, el motivo si git no puede por otra causa)."""
        for p in puntas:
            if self.es_antecesor(p, hasta):
                continue
            r = correr(self.repo, 'merge-tree', '--write-tree', '--no-messages', '--name-only', '-z', hasta, p)
            partes = r.stdout.decode('utf-8', 'surrogateescape').split('\0')
            if r.returncode == 1:
                return hasta, list(dict.fromkeys(x for x in partes[1:] if x)), ''
            if r.returncode:
                return hasta, [], motivo_de(r)
            hasta = juntar_commit(self.repo, partes[0], [hasta, p], 'Previsualización de la web en caliente')
        return hasta, [], ''

    def con_quien_choca(self, base: str, puntas: tuple, dentro: list[dict]) -> str:
        if self.anadir(base, puntas)[1]:
            return 'develop'
        for d in reversed(dentro):
            con_ella = self.anadir(base, tuple(d['version']))[0]
            if self.anadir(con_ella, puntas)[1]:
                return f'la {d["id"]}'
        return 'lo que traen juntas las demás'

    def hacer(self, visto: tuple) -> dict:
        """La mezcla de lo visto: {"commit", "base", "dentro", "fuera", "api", "sinWeb"}."""
        base, retoques, puntas, textos = visto
        self.orden = [i for i in self.orden if i in puntas] + sorted(i for i in puntas if i not in self.orden)
        salida: dict = {'commit': base, 'base': base, 'dentro': [], 'fuera': [], 'api': [], 'sinWeb': []}
        for i in sorted(self.orden, key=lambda i: i != retoques):  # los retoques, los primeros: se están pidiendo mirando la web
            suya = {'id': i, 'texto': textos[i], 'retoques': i == retoques}
            if not puntas[i]:
                continue
            candidatas = [puntas[i]]
            rota = self.rotas.get(i, {}).get(puntas[i])
            if rota:
                buena = self.buenas.get(i)
                candidatas = [buena] if buena and buena not in self.rotas[i] else []
            app = self.aplicacion(salida['commit'], puntas[i])
            archivos = sorted({a for p in puntas[i] for a in self.cambios(base, p)})
            if app and app.de_fuera(archivos):
                salida['api'].append({'id': i, 'carpetas': app.de_fuera(archivos)})
            if not app or not any(app.es_suyo(a) for a in archivos):
                salida['sinWeb'].append(i)
                continue
            if not candidatas:
                salida['fuera'].append({**suya, 'motivo': rota})
                continue
            commit, choca, otro = self.anadir(salida['commit'], candidatas[0])
            if choca or otro:
                motivo = f'choca con {self.con_quien_choca(base, candidatas[0], salida["dentro"])} en {en_corto(choca)}' if choca else f'git no la puede juntar: {otro}'
                salida['fuera'].append({**suya, 'motivo': motivo})
                continue
            salida['commit'] = commit
            salida['dentro'].append({**suya, 'version': list(candidatas[0]), 'archivos': sorted({a for p in candidatas[0] for a in self.cambios(base, p)}),
                                     **({'nota': f'se ve su versión anterior: la última {rota}'} if rota else {})})
        return salida

    def aplicacion(self, commit: str, puntas: tuple) -> Aplicacion | None:
        for c in (commit, *puntas):  # una aplicación que aún solo está en la rama de una tarea
            try:
                return Aplicacion(self.repo, c, self.carpeta)
            except NoSePuede:
                continue
        return None

    def de_quien(self, hecha: dict, ruta: str, linea: int) -> dict | None:
        """De qué tarea en curso es una línea de la mezcla (o un archivo, con línea 0), solo si es seguro: {"id", "texto",
        "retoques", "por": linea o archivo}. {"id": None}, si ya está en develop. None, si no se sabe."""
        base, commit = hecha['base'], hecha['commit']
        if correr(self.repo, 'cat-file', '-e', f'{commit}:{ruta}').returncode:
            return None
        en_develop = correr(self.repo, 'cat-file', '-e', f'{base}:{ruta}').returncode == 0
        if linea > 0:
            r = correr(self.repo, 'blame', '--porcelain', '-L', f'{linea},{linea}', commit, f'^{base}', '--', ruta) if commit != base else None
            if r is None:
                return {'id': None}
            lineas = r.stdout.decode('utf-8', 'replace').splitlines()
            if r.returncode or not lineas or '<' not in lineas[-1] and 'createElement' not in lineas[-1]:
                return None  # ahí no empieza un elemento: la línea no es fiable
            sha = lineas[0].split()[0]
            if 'boundary' in lineas or self.es_antecesor(sha, base):
                return {'id': None}
            suyas = [d for d in hecha['dentro'] if any(self.es_antecesor(sha, p) for p in d['version'])]
            por = 'linea'
        else:
            if en_develop:
                return None
            suyas, por = [d for d in hecha['dentro'] if ruta in d['archivos']], 'archivo'
        return {**{k: suyas[0][k] for k in ('id', 'texto', 'retoques')}, 'por': por} if len(suyas) == 1 else None


def en_corto(rutas: list[str]) -> str:
    return ', '.join(rutas[:3]) + (f' y {len(rutas) - 3} más' if len(rutas) > 3 else '')
