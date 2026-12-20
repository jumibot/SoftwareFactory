"""Pruebas de la web en caliente con todo lo que está en curso (tarea 598, decisión 609; tools/mezcla.py y
tools/previsualizacion.py). Los repositorios son de git, de verdad. EnElNavegador usa además Vite, React y Chromium de verdad,
con sf_proxy delante: instala Vite en un proyecto temporal y, sin npm o sin red, se salta.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_previsualizacion.py"
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_respuestas import Navegador  # noqa: E402
from test_sf_proxy import git, sp  # noqa: E402

import mezcla as mz  # noqa: E402  (sf_proxy ya ha puesto tools/ en la ruta)
import previsualizacion as pv  # noqa: E402

PAQUETE = {'name': 'web', 'private': True, 'type': 'module', 'scripts': {'dev': 'vite'},
           'dependencies': {'react': '19.2.0', 'react-dom': '19.2.0'}, 'devDependencies': {'vite': '7.3.0', '@vitejs/plugin-react': '5.1.0'}}


def pieza(nombre, titulo, mas=''):
    return (f'export default function {nombre}() {{\n  return (\n    <section data-pieza="{nombre}">\n      <h2>{titulo}</h2>\n'
            f'{mas}    </section>\n  )\n}}\n')


def escribir(raiz, archivos):
    for ruta, contenido in archivos.items():
        (raiz / ruta).parent.mkdir(parents=True, exist_ok=True)
        (raiz / ruta).write_text(contenido if isinstance(contenido, str) else json.dumps(contenido, indent=2) + '\n', encoding='utf-8', newline='\n')


def confirmar(raiz, archivos, mensaje='cambio'):
    escribir(raiz, archivos)
    git(raiz, 'add', '-A')
    git(raiz, 'commit', '-q', '-m', mensaje)


class Proyecto(unittest.TestCase):
    """Un proyecto con la web en web/ y la API en api/, en develop, y su cola."""

    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.repo = self.base / 'demo'
        self.repo.mkdir()
        git(self.repo, 'init', '-q', '-b', 'develop')
        git(self.repo, 'config', 'core.autocrlf', 'false')
        confirmar(self.repo, {
            'web/package.json': PAQUETE, 'api/main.py': 'VERSION = 1\n', 'README.md': 'Demo\n',
            '.gitignore': 'node_modules\n.sf/peticiones.json\n.env.local\n',
            'web/vite.config.js': "import { defineConfig } from 'vite'\nimport react from '@vitejs/plugin-react'\n"
                                  "export default defineConfig({ plugins: [react()], server: { proxy: { '/api': 'http://localhost:8000' } } })\n",
            'web/index.html': '<!doctype html><html><head><title>Demo</title></head><body><div id="root"></div>'
                              '<script type="module" src="/src/main.jsx"></script></body></html>\n',
            'web/src/main.jsx': "import { createRoot } from 'react-dom/client'\nimport App from './App.jsx'\ncreateRoot(document.getElementById('root')).render(<App />)\n",
            'web/src/App.jsx': "import Cabecera from './Cabecera.jsx'\nimport Lista from './Lista.jsx'\nimport Pie from './Pie.jsx'\n\n"
                               'export default function App() {\n  return (\n    <main>\n      <Cabecera />\n      <Lista />\n      <Pie />\n    </main>\n  )\n}\n',
            **{f'web/src/{n}.jsx': pieza(n, f'{n} de develop') for n in ('Cabecera', 'Lista', 'Pie')},
        }, 'inicio')
        self.tareas = {}

    def tarea(self, n, texto='Una tarea', estado='en-curso', pasos=()):
        """La tarea con su rama y la carpeta de su subagente, como las deja cola.py. Devuelve esa carpeta."""
        wt = self.base / f'demo-wt-{n}'
        if not wt.exists():
            git(self.repo, 'branch', f'feature/{n}-x', 'develop')
            git(self.repo, 'worktree', 'add', '-q', '-b', f'sub-{n}', str(wt), f'feature/{n}-x')
        self.tareas[n] = {'id': n, 'texto': texto, 'estado': estado, 'rama': f'feature/{n}-x', 'pasos': [{'texto': p, 'estado': 'pendiente'} for p in pasos],
                          'historial': [{'evento': 'subagente', 'detalle': f'../demo-wt-{n} · sub-{n}'}]}
        self.guardar_cola()
        return wt

    def guardar_cola(self):
        (self.repo / '.sf').mkdir(exist_ok=True)
        pv.escribir(self.repo / '.sf' / 'peticiones.json', {'peticiones': list(self.tareas.values())})

    def retoques(self, n=598):
        return self.tarea(n, 'Retoques de la web', pasos=['Cambiar el pie (c3)'])


class LaMezcla(Proyecto):
    def setUp(self):
        super().setUp()
        self.datos = self.base / 'datos'
        self.datos.mkdir()
        self.m = mz.Mezcla(self.repo, self.repo / '.git', self.repo, self.datos, 'web')

    def hacer(self):
        return self.m.hacer(self.m.mirar())

    def ver(self, hecha, ruta):
        return git(self.repo, 'show', f'{hecha["commit"]}:{ruta}')

    def ids(self, lista):
        return [x['id'] for x in lista]

    def test_junta_las_tareas_con_commit_y_los_retoques_tambien_sin_el(self):
        confirmar(self.tarea(283), {'web/src/Cabecera.jsx': pieza('Cabecera', 'De la 283')})
        otra = self.tarea(287)
        confirmar(otra, {'web/src/Lista.jsx': pieza('Lista', 'De la 287')})
        escribir(otra, {'web/src/Lista.jsx': 'a medias ((('})
        wt = self.retoques()
        escribir(wt, {'web/src/Pie.jsx': pieza('Pie', 'Retocado'), 'web/src/Nuevo.jsx': 'export default 1\n', 'node_modules/x.js': 'no'})
        antes = {r: git(self.repo, 'rev-parse', r) for r in ('develop', 'sub-283', 'sub-287', 'sub-598')}
        indice = (self.repo / '.git' / 'worktrees' / 'demo-wt-598' / 'index').read_bytes()
        h = self.hacer()
        self.assertEqual((self.ids(h['dentro']), h['fuera']), ([598, 283, 287], []))
        self.assertIn('De la 283', self.ver(h, 'web/src/Cabecera.jsx'))
        self.assertIn('De la 287', self.ver(h, 'web/src/Lista.jsx'))
        self.assertIn('Retocado', self.ver(h, 'web/src/Pie.jsx'))
        self.assertIn('export', self.ver(h, 'web/src/Nuevo.jsx'))
        self.assertNotIn('node_modules', git(self.repo, 'ls-tree', '-r', '--name-only', h['commit']))
        # Nada cambia en las ramas ni en el índice de la carpeta del subagente.
        self.assertEqual(antes, {r: git(self.repo, 'rev-parse', r) for r in antes})
        self.assertEqual((self.repo / '.git' / 'worktrees' / 'demo-wt-598' / 'index').read_bytes(), indice)
        self.assertEqual(h['commit'], self.hacer()['commit'])   # lo mismo, el mismo commit

    def test_la_que_choca_se_queda_fuera_con_su_motivo_y_las_demas_siguen(self):
        confirmar(self.tarea(283), {'web/src/Cabecera.jsx': pieza('Cabecera', 'De la 283')})
        confirmar(self.tarea(290), {'web/src/Cabecera.jsx': pieza('Cabecera', 'De la 290'), 'web/src/Lista.jsx': pieza('Lista', 'De la 290')})
        confirmar(self.tarea(287), {'web/src/Pie.jsx': pieza('Pie', 'De la 287')})
        h = self.hacer()
        self.assertEqual(self.ids(h['dentro']), [283, 287])
        self.assertEqual(h['fuera'][0]['id'], 290)
        self.assertEqual(h['fuera'][0]['motivo'], 'choca con la 283 en web/src/Cabecera.jsx')
        self.assertIn('Lista de develop', self.ver(h, 'web/src/Lista.jsx'))   # no entra a medias
        confirmar(self.repo, {'web/src/Cabecera.jsx': pieza('Cabecera', 'Otra en develop')})
        self.assertEqual({f['motivo'] for f in self.hacer()['fuera']}, {'choca con develop en web/src/Cabecera.jsx'})

    def test_una_tarea_nueva_no_echa_a_la_que_ya_se_ve_y_los_retoques_van_primero(self):
        confirmar(self.tarea(290), {'web/src/Cabecera.jsx': pieza('Cabecera', 'De la 290')})
        self.assertEqual(self.ids(self.hacer()['dentro']), [290])
        confirmar(self.tarea(283), {'web/src/Cabecera.jsx': pieza('Cabecera', 'De la 283')})
        self.assertEqual(self.ids(self.hacer()['dentro']), [290])
        escribir(self.retoques(), {'web/src/Cabecera.jsx': pieza('Cabecera', 'Retocada')})
        h = self.hacer()
        self.assertEqual((self.ids(h['dentro']), sorted(self.ids(h['fuera']))), ([598], [283, 290]))

    def test_solo_las_que_tocan_la_web_y_avisa_de_las_que_tocan_tambien_la_api(self):
        confirmar(self.tarea(1), {'api/main.py': 'VERSION = 2\n'})
        confirmar(self.tarea(2), {'README.md': 'Otra cosa\n'})
        confirmar(self.tarea(3), {'web/src/Pie.jsx': pieza('Pie', 'Con la API'), 'api/nuevo.py': 'x = 1\n', 'docs/nota.md': 'nota\n'})
        self.tarea(4)   # sin cambios todavía
        confirmar(self.tarea(5, estado='en-cola'), {'web/src/Lista.jsx': pieza('Lista', 'Guardada en cola')})
        h = self.hacer()
        self.assertEqual((self.ids(h['dentro']), h['sinWeb']), ([3], [1, 2]))
        self.assertEqual(h['api'], [{'id': 1, 'carpetas': ['api']}, {'id': 3, 'carpetas': ['api']}])

    def test_la_de_retoques_es_la_de_los_comentarios_salvo_que_cambie_la_api(self):
        wt = self.tarea(7, pasos=['Que el listado pagine, también en la API (c1)', 'Y esto (c2)'])
        confirmar(wt, {'api/main.py': 'VERSION = 3\n'})
        self.tarea(8, pasos=['Nada'])
        self.assertIsNone(self.m.mirar()[1])
        self.retoques(9)
        self.assertEqual(self.m.mirar()[1], 9)

    def test_una_version_rota_se_queda_fuera_o_deja_la_anterior_que_iba_bien(self):
        wt = self.tarea(283)
        confirmar(wt, {'web/src/Cabecera.jsx': pieza('Cabecera', 'Va bien')})
        bien = self.hacer()['dentro'][0]['version']
        confirmar(wt, {'web/src/Cabecera.jsx': 'export default ((('})
        mal = self.hacer()['dentro'][0]['version']
        self.m.rotas[283] = {tuple(mal): 'no compila (web/src/Cabecera.jsx: x)'}
        h = self.hacer()
        self.assertEqual((h['dentro'], h['fuera'][0]['motivo']), ([], 'no compila (web/src/Cabecera.jsx: x)'))
        self.m.buenas[283] = tuple(bien)
        h = self.hacer()
        self.assertIn('Va bien', self.ver(h, 'web/src/Cabecera.jsx'))
        self.assertIn('se ve su versión anterior', h['dentro'][0]['nota'])
        confirmar(wt, {'web/src/Cabecera.jsx': pieza('Cabecera', 'Arreglada')})
        h = self.hacer()
        self.assertIn('Arreglada', self.ver(h, 'web/src/Cabecera.jsx'))
        self.assertNotIn('nota', h['dentro'][0])

    def test_con_un_merge_a_medias_en_la_carpeta_de_retoques_solo_entra_lo_que_tiene_commit(self):
        wt = self.retoques()
        confirmar(wt, {'web/src/Pie.jsx': pieza('Pie', 'Con commit')})
        confirmar(self.repo, {'web/src/Pie.jsx': pieza('Pie', 'En develop')})
        subprocess.run(['git', '-C', str(wt), '-c', 'user.name=p', '-c', 'user.email=p@example.com', 'merge', 'develop'], capture_output=True)
        self.assertIn('<<<<<<<', (wt / 'web/src/Pie.jsx').read_text(encoding='utf-8'))
        self.assertEqual(self.m.mirar()[2][598], (git(wt, 'rev-parse', 'HEAD'),))

    def test_de_que_tarea_es_una_linea_solo_si_es_seguro(self):
        confirmar(self.tarea(283, 'El buscador'), {'web/src/Cabecera.jsx': pieza('Cabecera', 'Cabecera de develop', '      <input aria-label="Buscar" />\n'),
                                                   'web/src/Buscador.jsx': pieza('Buscador', 'Solo de la 283')})
        escribir(self.retoques(), {'web/src/Pie.jsx': pieza('Pie', 'Retocado')})
        h = self.hacer()
        self.assertEqual(self.m.de_quien(h, 'web/src/Cabecera.jsx', 5), {'id': 283, 'texto': 'El buscador', 'retoques': False, 'por': 'linea'})
        self.assertEqual(self.m.de_quien(h, 'web/src/Cabecera.jsx', 4), {'id': None})   # ya estaba en develop
        self.assertEqual(self.m.de_quien(h, 'web/src/Pie.jsx', 4)['id'], 598)
        self.assertEqual(self.m.de_quien(h, 'web/src/Buscador.jsx', 0)['por'], 'archivo')   # sin línea, si el archivo es solo suyo
        for ruta, linea in (('web/src/Cabecera.jsx', 0), ('web/src/Cabecera.jsx', 2), ('web/src/NoEsta.jsx', 1), ('web/src/Pie.jsx', 99)):
            self.assertIsNone(self.m.de_quien(h, ruta, linea), (ruta, linea))


class LaAplicacion(Proyecto):
    def app(self, carpeta='web'):
        return mz.Aplicacion(self.repo, 'develop', carpeta)

    def test_el_guion_que_arranca_vite(self):
        for guion, es, solo in (('vite', True, True), ('vite --port 3000', True, True), ('vite dev', True, True), ('cross-env A=1 vite', True, True),
                                ('concurrently "vite" "node api.js"', True, False), ('vite build && node x', False, False), ('vitest', False, False),
                                ('next dev', False, False), ('npm run api & vite', True, False)):
            with self.subTest(guion):
                self.assertEqual(mz.es_vite(guion), es)
                if es:
                    self.assertEqual(mz.solo_vite(guion), solo)

    def test_con_varias_hay_que_decir_cual_y_se_recuerda(self):
        confirmar(self.repo, {'admin/package.json': PAQUETE, 'api/package.json': {'name': 'api', 'scripts': {'dev': 'node .'}}})
        with self.assertRaisesRegex(pv.NoSePuede, 'admin, web'):
            pv.Gestor(self.repo)
        g = pv.Gestor(self.repo, 'web')
        g.carpeta.apuntar(aplicacion='web')
        self.assertEqual(pv.Gestor(self.repo).aplicacion, 'web')

    def test_lo_que_no_se_puede_se_dice_y_no_deja_nada(self):
        confirmar(self.repo, {'web/package.json': {'name': 'web', 'scripts': {'dev': 'next dev'}}})
        with self.assertRaisesRegex(pv.NoSePuede, 'ninguna aplicación de Vite'):
            pv.Gestor(self.repo)
        with self.assertRaisesRegex(pv.NoSePuede, 'no es un repositorio'):
            pv.Gestor(self.base)
        self.assertFalse((self.base / 'demo-previsualizacion').exists())
        self.assertFalse((self.repo / '.git' / pv.DATOS).exists())

    def test_un_paquete_hermano_que_usa_la_web_tambien_es_de_la_web(self):
        confirmar(self.repo, {'web/package.json': {**PAQUETE, 'dependencies': {'@demo/ui': 'workspace:*'}}, 'paquetes/ui/package.json': {'name': '@demo/ui'},
                              'paquetes/otro/package.json': {'name': '@demo/otro'}, 'pnpm-lock.yaml': 'lockfileVersion: 9\n', 'package.json': {'name': 'raiz'}})
        a = self.app()
        self.assertEqual((a.gestor, a.carpeta_bloqueo), ('pnpm', ''))
        self.assertEqual([a.es_suyo(x) for x in ('web/src/App.jsx', 'paquetes/ui/Boton.jsx', 'paquetes/otro/x.js', 'pnpm-lock.yaml', 'api/main.py')], [True, True, False, True, False])

    def test_con_la_web_en_la_raiz_no_son_suyos_los_documentos_ni_el_servidor(self):
        confirmar(self.repo, {'package.json': PAQUETE, 'funciones/pyproject.toml': 'x\n'})
        a = self.app('')
        self.assertEqual([a.es_suyo(x) for x in ('src/App.jsx', 'index.html', 'docs/a.html', 'LEEME.md', 'api/main.py', 'funciones/x.py', 'sf/propuestas.md')],
                         [True, True, False, False, False, False, False])


class LaCarpeta(Proyecto):
    def setUp(self):
        super().setUp()
        self.c = pv.Carpeta(self.repo, self.repo / '.git')
        self.c.datos.mkdir()

    def poner(self, rama='develop'):
        self.c.crear()
        return self.c.poner(git(self.repo, 'rev-parse', rama))

    def test_escribe_solo_lo_que_cambia(self):
        self.poner()
        raiz = self.c.raiz
        for a in raiz.rglob('*.jsx'):
            os.utime(a, (1, 1))
        wt = self.tarea(283)
        confirmar(wt, {'web/src/Cabecera.jsx': pieza('Cabecera', 'De la 283'), 'web/src/Nuevo.jsx': 'export default 1\n'})
        self.assertEqual(sorted(self.poner('sub-283')), ['web/src/Cabecera.jsx', 'web/src/Nuevo.jsx'])
        self.assertIn('De la 283', (raiz / 'web/src/Cabecera.jsx').read_text(encoding='utf-8'))
        self.assertEqual((raiz / 'web/src/Lista.jsx').stat().st_mtime, 1)
        self.poner()
        self.assertFalse((raiz / 'web/src/Nuevo.jsx').exists())
        self.assertEqual(git(raiz, 'status', '--porcelain'), '')
        self.assertEqual(git(self.repo, 'branch', '--show-current'), 'develop')

    def test_lo_que_alguien_cambie_en_ella_se_aparta_antes_de_escribir_encima(self):
        self.poner()
        escribir(self.c.raiz, {'web/src/Cabecera.jsx': 'a mano\n', 'web/src/Lista.jsx': 'esto no se pisa\n', 'web/src/Nuevo.jsx': 'nuevo a mano\n'})
        confirmar(self.tarea(283), {'web/src/Cabecera.jsx': pieza('Cabecera', 'De la 283'), 'web/src/Nuevo.jsx': 'export default 1\n'})
        self.poner('sub-283')
        guardados = {p.name: p.read_text(encoding='utf-8') for p in (self.c.datos / 'apartado').rglob('*.jsx')}
        self.assertEqual(guardados, {'Cabecera.jsx': 'a mano\n', 'Nuevo.jsx': 'nuevo a mano\n'})
        self.assertIn('De la 283', (self.c.raiz / 'web/src/Cabecera.jsx').read_text(encoding='utf-8'))
        self.assertEqual((self.c.raiz / 'web/src/Lista.jsx').read_text(encoding='utf-8'), 'esto no se pisa\n')
        with self.assertRaisesRegex(pv.NoSePuede, 'no son de ninguna tarea'):
            self.c.quitar()

    def test_un_commit_hecho_en_ella_o_algo_en_su_indice_tampoco_se_pierde(self):
        self.poner()
        confirmar(self.c.raiz, {'web/src/Pie.jsx': 'con commit\n'})
        suyo = git(self.c.raiz, 'rev-parse', 'HEAD')
        confirmar(self.tarea(283), {'web/src/Pie.jsx': pieza('Pie', 'De la 283')})
        self.poner('sub-283')
        self.assertIn(suyo, git(self.repo, 'for-each-ref', '--format=%(objectname)', 'refs/sf/apartado'))
        self.assertIn('De la 283', (self.c.raiz / 'web/src/Pie.jsx').read_text(encoding='utf-8'))
        escribir(self.c.raiz, {'web/src/Pie.jsx': 'en el índice\n'})
        git(self.c.raiz, 'add', '-A')
        self.poner()
        self.assertIn('en el índice\n', [p.read_text(encoding='utf-8') for p in (self.c.datos / 'apartado').rglob('Pie.jsx')])

    def test_copia_los_env_sin_git_y_no_los_que_lo_estan(self):
        confirmar(self.repo, {'web/.env': 'VITE_A=1\n'})
        escribir(self.repo, {'web/.env.local': 'VITE_API=http://localhost:9\n'})
        self.poner()
        self.c.poner_env({'', 'web'})
        self.assertEqual((self.c.raiz / 'web/.env.local').read_text(encoding='utf-8'), 'VITE_API=http://localhost:9\n')
        self.assertEqual(git(self.c.raiz, 'status', '--porcelain'), '')

    def test_solo_quita_la_carpeta_que_creo_la_sf(self):
        ajena = self.base / 'demo-previsualizacion'
        escribir(ajena, {'mio.txt': 'importante'})
        with self.assertRaisesRegex(pv.NoSePuede, 'no ha creado la SF'):
            self.c.crear()
        with self.assertRaises(pv.NoSePuede):
            self.c.quitar()
        self.assertTrue((ajena / 'mio.txt').exists())
        shutil.rmtree(ajena)
        self.poner()
        otro = pv.Candado(self.c.datos / 'candado')
        self.assertTrue(otro.tomar())
        with self.assertRaisesRegex(pv.NoSePuede, 'la está usando'):
            self.c.quitar()
        otro.soltar()
        self.assertIn('Quitada', self.c.quitar())
        self.assertFalse(ajena.exists())
        self.assertFalse(self.c.datos.exists())
        self.assertEqual(len(git(self.repo, 'worktree', 'list').splitlines()), 1)


class DosSesiones(Proyecto):
    def test_la_segunda_ensena_lo_que_dice_la_primera_y_no_toca_nada(self):
        primera = pv.Gestor(self.repo)
        self.assertTrue(primera.candado.tomar())
        primera.decir('lista')
        vistos = []
        segunda = pv.Gestor(self.repo, al_cambiar=vistos.append)
        self.assertFalse(segunda.candado.tomar())
        segunda.seguir_a_otra()
        self.assertEqual((vistos[0]['estado'], vistos[0]['deOtra'], segunda.estado), ('lista', True, 'ajena'))
        self.assertEqual(segunda.resumen(), vistos[0])   # también lo que pregunta el kit, no «solo develop»
        primera.parar()
        self.assertTrue(segunda.candado.tomar())
        segunda.parar()


def instalado():
    """Una web de prueba con sus dependencias ya bajadas (package-lock.json), o None sin npm o sin red."""
    npm = shutil.which('npm')
    cache = Path(tempfile.gettempdir()) / 'sf-test-vite-7.3.0.json'
    if npm and not cache.is_file():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            escribir(Path(t), {'package.json': PAQUETE})
            r = subprocess.run([npm, 'install', '--package-lock-only', '--no-audit', '--no-fund'], cwd=t, capture_output=True, timeout=180)
            if r.returncode == 0:
                cache.write_bytes((Path(t) / 'package-lock.json').read_bytes())
    return cache.read_text(encoding='utf-8') if npm and cache.is_file() else None


class EnElNavegador(Proyecto, Navegador):
    """El recorrido entero: dos tareas y la de retoques a la vez, con Vite, sf_proxy y el kit de verdad."""

    @classmethod
    def setUpClass(cls):
        cls.bloqueo = instalado()
        if not cls.bloqueo:
            raise unittest.SkipTest('sin npm o sin red para instalar Vite')
        super().setUpClass()

    def arrancar(self, puerto=0):
        # Navegador.setUp lo arranca antes de que haya proyecto: aquí se arranca a mano.
        self.srv = None

    def encender(self, puerto=0, previas=None):
        import threading
        srv = sp.Servidor(puerto, self.lineas.append, sp.Registro(None, str(self.repo)), esperar=5 if puerto else 0)
        if previas:
            srv.estado.restaurar(previas)
            srv.recuperar_previa()
        threading.Thread(target=srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
        return srv

    def parar(self):
        for s in self.encendidos:
            s.del_todo = True
            s.shutdown()
            s.server_close()

    def setUp(self):
        self.encendidos = []
        super().setUp()
        parche = mock.patch.object(pv, 'PUERTO', 5673)   # ni el de Vite ni el de una sesión de verdad
        parche.start()
        self.addCleanup(parche.stop)
        confirmar(self.repo, {'web/package-lock.json': self.bloqueo})

    def registrar(self, srv):
        import http.client
        c = http.client.HTTPConnection('127.0.0.1', srv.puerto, timeout=60)
        c.request('POST', '/_mod/registrar', json.dumps({'previsualizacion': True, 'nombre': 'Demo'}), {'X-SF-Clave': srv.clave})
        r = c.getresponse()
        datos = json.loads(r.read())
        c.close()
        return r.status, datos

    def pie(self, p):
        return p.evaluate("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.origen').textContent")

    def ver(self, p, texto, plazo=15):
        p.wait_for_function('t => document.body.innerText.includes(t)', arg=texto, timeout=plazo * 1000)

    def test_se_ven_todas_a_la_vez_y_nada_tumba_la_web_ni_cambia_la_direccion(self):
        una = self.tarea(283, 'El buscador')
        confirmar(una, {'web/src/Cabecera.jsx': pieza('Cabecera', 'Cabecera de la 283', '      <button>Buscar</button>\n')})
        dos = self.tarea(287, 'La lista')
        confirmar(dos, {'web/src/Lista.jsx': pieza('Lista', 'Lista de la 287')})
        ret = self.retoques()
        escribir(ret, {'web/src/Pie.jsx': pieza('Pie', 'Pie retocado')})
        srv = self.encender()
        self.encendidos.append(srv)
        codigo, datos = self.registrar(srv)
        self.assertEqual(codigo, 200, datos)
        self.assertEqual(datos['previsualizacion']['estado'], 'preparando')
        p = self.ctx.new_page()
        p.goto(datos['url'])
        self.assertIn('web en caliente', p.inner_text('body').lower())   # mientras se prepara, lo dice y se pone sola
        for t in ('Cabecera de la 283', 'Lista de la 287', 'Pie retocado'):
            self.ver(p, t, 120)
        self.assertTrue(any('Instalando las dependencias' in x['previsualizacion']['mensaje'] for x in self.lineas if x.get('tipo') == 'previsualizacion'))
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.origen').textContent.includes('develop + 598, 283, 287')")
        gestor, direccion, turno = srv.previa, srv.previa.direccion, srv.previa.turno

        # Un retoque aparece al guardar, sin commit y sin recargar la página.
        p.evaluate('window.__misma = true')
        escribir(ret, {'web/src/Pie.jsx': pieza('Pie', 'Otro retoque')})
        t0 = time.monotonic()
        self.ver(p, 'Otro retoque', 10)
        print(f'Del guardado a la pantalla: {time.monotonic() - t0:.1f} s', file=sys.stderr)
        self.assertTrue(p.evaluate('window.__misma === true'))
        # Las demás, solo con commit.
        escribir(una, {'web/src/Cabecera.jsx': pieza('Cabecera', 'Aún sin commit')})
        escribir(ret, {'web/src/Pie.jsx': pieza('Pie', 'Tercer retoque')})
        self.ver(p, 'Tercer retoque')
        self.assertIn('Cabecera de la 283', p.inner_text('body'))
        git(una, 'checkout', '--', '.')

        # Un comentario sobre un elemento de la 283 lo dice; uno sobre el pie es de los retoques.
        p.get_by_text('Buscar', exact=True).click(modifiers=['Control', 'Shift'])
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.donde').textContent.includes('de la tarea 283')")
        p.locator('textarea').fill('Más grande')
        p.locator('.enviar').click()
        self.assertTrue(self.esperar(self.peticiones))
        mensaje = json.loads(self.peticiones()[0]['cuerpo'])['texto']
        self.assertIn('De la tarea 283 («El buscador»), en curso', mensaje)
        self.assertIn('no a la de retoques', mensaje)

        # Un guardado que no compila no tumba la web: sigue lo anterior, se dice y, arreglado, entra.
        escribir(ret, {'web/src/Pie.jsx': 'export default ((('})
        self.assertTrue(self.esperar(lambda: any('versión anterior' in (d.get('nota') or '') for d in gestor.resumen()['tareas']), 15), gestor.resumen())
        self.ver(p, 'Tercer retoque')
        self.assertFalse(p.evaluate("!!document.querySelector('vite-error-overlay')"))
        escribir(ret, {'web/src/Pie.jsx': pieza('Pie', 'Arreglado')})
        self.ver(p, 'Arreglado')

        # Una que choca se queda fuera y se avisa; las otras siguen.
        confirmar(dos, {'web/src/Cabecera.jsx': pieza('Cabecera', 'La 287 también la cambia')})
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.origen').textContent.includes('choca con la 283 en web/src/Cabecera.jsx')", timeout=20000)
        self.ver(p, 'Lista de develop')
        self.assertIn('Cabecera de la 283', p.inner_text('body'))
        self.assertIn('1 fuera', p.locator('.sin-ver').inner_text())

        # Cerrar la 283 (squash en develop, sin su rama ni su carpeta): lo suyo se sigue viendo, ahora desde develop.
        git(self.repo, 'merge', '-q', '--squash', 'sub-283')
        git(self.repo, 'commit', '-q', '-m', 'La 283')
        git(self.repo, 'worktree', 'remove', '--force', str(una))
        git(self.repo, 'branch', '-D', 'sub-283', 'feature/283-x')
        del self.tareas[283]
        self.guardar_cola()
        self.assertTrue(self.esperar(lambda: [d['id'] for d in gestor.resumen()['tareas']] == [598], 20), gestor.resumen())
        self.ver(p, 'Cabecera de la 283')
        self.assertIn('Arreglado', p.inner_text('body'))
        # Cambiar de rama en la carpeta del proyecto (Activar rama) no la toca.
        git(self.repo, 'checkout', '-q', 'feature/287-x')
        escribir(ret, {'web/src/Pie.jsx': pieza('Pie', 'Con otra rama activa')})
        self.ver(p, 'Con otra rama activa')
        self.assertEqual((gestor.direccion, gestor.turno, gestor.estado), (direccion, turno, 'lista'))   # el mismo Vite desde el principio
        self.assertTrue(p.evaluate('location.origin') == srv.origen)

        # Si Vite se para, vuelve solo, en la misma dirección.
        with mock.patch.object(gestor, 'latir'):
            pv.escribir(gestor.datos / 'arriendo.json', {'turno': 'otro', 'latido': 'x'})
            self.assertTrue(self.esperar(lambda: not pv.contesta(gestor.puerto), 15))
        self.assertTrue(self.esperar(lambda: gestor.turno not in ('', turno) and gestor.estado == 'lista', 60), gestor.resumen())
        self.assertEqual(gestor.direccion, direccion)
        p.reload()
        self.ver(p, 'Con otra rama activa')

        # Tras recargar los plugins, el sf_proxy nuevo encuentra el mismo Vite en marcha y la pestaña sigue.
        turno, previas = gestor.turno, json.loads(json.dumps(srv.estado.instantanea()))
        self.encendidos.remove(srv)
        srv.shutdown()
        srv.server_close()
        nuevo = self.encender(srv.puerto, previas)
        self.encendidos.append(nuevo)
        self.assertTrue(self.esperar(lambda: nuevo.previa.estado == 'lista', 60), nuevo.previa.resumen())
        self.assertEqual((nuevo.previa.turno, nuevo.previa.direccion), (turno, direccion))
        escribir(ret, {'web/src/Pie.jsx': pieza('Pie', 'Tras recargar')})
        self.ver(p, 'Tras recargar')
        # Al cerrar la sesión, Vite se para.
        self.encendidos.remove(nuevo)
        nuevo.del_todo = True
        nuevo.shutdown()
        nuevo.server_close()
        self.assertTrue(self.esperar(lambda: not pv.contesta(nuevo.previa.puerto if nuevo.previa else int(direccion.rsplit(':', 1)[1])), 15))

    def test_las_dependencias_y_la_configuracion_de_una_tarea(self):
        srv = self.encender()
        self.encendidos.append(srv)
        datos = self.registrar(srv)[1]
        p = self.ctx.new_page()
        p.goto(datos['url'])
        self.ver(p, 'Pie de develop', 120)
        g = srv.previa
        direccion = g.direccion
        # Una dependencia nueva, sin el archivo de bloqueo al día: se instala, se dice, y la pestaña abierta vuelve sola.
        una = self.tarea(283)
        paquete = {**PAQUETE, 'dependencies': {**PAQUETE['dependencies'], 'clsx': '2.1.1'}}
        confirmar(una, {'web/package.json': paquete, 'web/src/Cabecera.jsx': "import clsx from 'clsx'\n" + pieza('Cabecera', "{clsx('Con', 'clsx')}")})
        self.ver(p, 'Con clsx', 120)
        dicho = [x['previsualizacion']['mensaje'] for x in self.lineas if x.get('tipo') == 'previsualizacion']
        self.assertTrue(any('npm install --no-package-lock' in x for x in dicho), dicho)
        # Una configuración de Vite que no arranca, o unas dependencias que no existen, dejan fuera solo a su tarea.
        otra = self.tarea(287)
        confirmar(otra, {'web/vite.config.js': 'export default {{{\n'})
        self.assertTrue(self.esperar(lambda: [f['id'] for f in g.resumen()['fuera']] == [287] and g.estado == 'lista', 60), g.resumen())
        self.assertIn('Vite', g.resumen()['fuera'][0]['motivo'])
        tercera = self.tarea(290)
        confirmar(tercera, {'web/package.json': json.dumps(paquete, indent=2).replace('"react": ', '"sf-paquete-que-no-existe-598": "1.0.0",\n    "react": ') + '\n'})
        self.assertTrue(self.esperar(lambda: 290 in [f['id'] for f in g.resumen()['fuera']] and g.estado == 'lista', 120), g.resumen())
        p.reload()
        self.ver(p, 'Pie de develop', 30)
        self.assertEqual(g.direccion, direccion)


if __name__ == '__main__':
    unittest.main()
