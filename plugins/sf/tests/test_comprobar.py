"""Pruebas de tools/comprobar.py: detectar las comprobaciones de un proyecto, seleccionar por lo cambiado, la caché,
lanzar a la vez (con los archivos lentos partidos), leer cada runner y el resumen, sobre repositorios temporales.

python -I -X utf8 -m pytest plugins/sf/tests/test_comprobar.py
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

HERRAMIENTA = Path(__file__).resolve().parents[1] / 'tools' / 'comprobar.py'
_spec = importlib.util.spec_from_file_location('comprobar_sf', HERRAMIENTA)
comprobar = importlib.util.module_from_spec(_spec)
sys.modules['comprobar_sf'] = comprobar  # las dataclasses buscan su módulo en sys.modules
_spec.loader.exec_module(comprobar)


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise AssertionError(f'git {" ".join(args)}: {r.stderr}')
    return r.stdout.strip()


MODULO = '''\
from pathlib import Path
OTRO = Path(__file__).resolve().parent / 'otro.py'

def doble(x):
    return 2 * x
'''
TEST_MODULO = '''\
import importlib.util
import unittest
from pathlib import Path

RUTA = Path(__file__).resolve().parents[1] / 'herramienta' / 'modulo.py'
_spec = importlib.util.spec_from_file_location('modulo', RUTA)
modulo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(modulo)


class Doble(unittest.TestCase):
    def test_dos(self):
        self.assertEqual(modulo.doble(1), 2)

    def test_tres(self):
        self.assertEqual(modulo.doble(2), 4)
'''
TEST_SOLO = '''\
import unittest


class Solo(unittest.TestCase):
    def test_suma(self):
        self.assertEqual(1 + 1, 2)
'''
TEST_DATOS = '''\
import json
import unittest
from pathlib import Path

DATOS = Path(__file__).resolve().parents[1] / 'datos'


class Datos(unittest.TestCase):
    def test_todos_son_json(self):
        for f in DATOS.glob('*.json'):
            json.loads(f.read_text(encoding='utf-8'))
'''


class Repo(unittest.TestCase):
    """Un proyecto de Python con tres archivos de tests, en develop y en una rama de tarea."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        self.tmp = self.base / 'tmp'
        self.repo = self.base / 'Demo'
        self.repo.mkdir()
        self._env = mock.patch.dict(os.environ, {'SF_COMPROBAR_TMP': str(self.tmp)})
        self._env.start()
        git(self.repo, 'init', '-q', '-b', 'develop')
        git(self.repo, 'config', 'user.email', 'prueba@example.com')
        git(self.repo, 'config', 'user.name', 'Prueba')
        git(self.repo, 'config', 'core.autocrlf', 'false')
        self.escribir('herramienta/modulo.py', MODULO)
        self.escribir('herramienta/otro.py', 'X = 1\n')
        self.escribir('datos/a.json', '{"a": 1}\n')
        self.escribir('README.md', 'Demo\n')
        self.escribir('tests/test_modulo.py', TEST_MODULO)
        self.escribir('tests/test_solo.py', TEST_SOLO)
        self.escribir('tests/test_datos.py', TEST_DATOS)
        self.escribir('.gitignore', '__pycache__/\n')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'uno')
        git(self.repo, 'checkout', '-q', '-b', 'feature/1-algo')

    def tearDown(self):
        self._env.stop()
        shutil.rmtree(self.base, ignore_errors=True)

    def escribir(self, ruta: str, texto: str):
        p = self.repo / ruta
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(texto, encoding='utf-8', newline='\n')

    def seleccion(self, **kw):
        r = comprobar.comprobar(self.repo, solo_seleccion=True, trabajos=2, **kw)
        return {e['nombre'].split('/')[-1] if e['nombre'].startswith(('pytest', 'unittest')) else e['nombre']: e
                for e in r['seleccion']}, r

    def correr(self, **kw):
        return comprobar.comprobar(self.repo, trabajos=2, **kw)


class Detectar(Repo):
    def test_un_archivo_de_tests_por_comprobacion_con_lo_que_cubre(self):
        sel, _ = self.seleccion(todo=True)
        self.assertEqual(sorted(sel), ['test_datos.py', 'test_modulo.py', 'test_solo.py'])
        cubre = sel['test_modulo.py']['cubre']
        # lo que nombra el test, y de forma transitiva lo que nombra el módulo
        for r in ('tests/test_modulo.py', 'herramienta/modulo.py', 'herramienta/otro.py', 'tests/conftest.py'):
            self.assertIn(r, cubre)
        self.assertNotIn('datos/a.json', cubre)
        self.assertEqual(sel['test_datos.py']['grupo'], 'tests de Python (tests)')
        self.assertIn('datos/*.json', sel['test_datos.py']['cubre'])  # el glob sobre una ruta de __file__
        self.assertIsNone(sel['test_solo.py']['cubre'])  # no nombra nada del proyecto: corre siempre

    def test_lo_que_importa_su_conftest(self):
        self.escribir('tests/conftest.py', 'import sys\nfrom pathlib import Path\n'
                      "sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'herramienta'))\n"
                      'import modulo\n')
        sel, _ = self.seleccion(todo=True)
        self.assertIn('herramienta/modulo.py', sel['test_solo.py']['cubre'])  # lo usa por su fixture
        (self.repo / 'tests' / 'conftest.py').write_text('import os\n', encoding='utf-8')
        self.assertIsNone(self.seleccion(todo=True)[0]['test_solo.py']['cubre'])  # un conftest que no nombra nada

    def test_sin_tests_lo_dice(self):
        for t in ('test_modulo.py', 'test_solo.py', 'test_datos.py'):
            (self.repo / 'tests' / t).unlink()
        r = self.correr()
        self.assertEqual(r['codigo'], 0)
        self.assertIn('Sin comprobaciones: no se ha detectado ningún test ni comprobación en este proyecto',
                      r['lineas'])

    def test_node_con_el_runner_y_su_filtro(self):
        self.escribir('web/package.json', json.dumps({'scripts': {'test': 'vitest', 'typecheck': 'tsc --noEmit',
                                                                  'lint': 'eslint .'}}))
        bin_ = self.repo / 'web' / 'node_modules' / '.bin'
        bin_.mkdir(parents=True)
        for nombre in ('vitest', 'vitest.cmd'):
            (bin_ / nombre).write_text('', encoding='utf-8')
        self.escribir('otro/package.json', json.dumps({'scripts': {'test': 'echo "Error: no test specified" && exit 1'}}))
        git(self.repo, 'add', 'web/package.json', 'otro/package.json')
        proyecto = comprobar.Proyecto(self.repo)
        ctx = comprobar.Contexto(self.repo, proyecto, 'develop', False, False, 2, self.tmp)
        cs = {c.nombre: c for c in comprobar.detectar_node(ctx)}
        self.assertEqual(sorted(cs), ['npm run lint (web)', 'npm run typecheck (web)', 'vitest (web)'])
        v = cs['vitest (web)']
        self.assertEqual((v.lector, v.carpeta, v.orden[1:], v.filtro), ('vitest', 'web', ['run'], ['--changed', '{base}']))
        partes = comprobar.preparar(ctx, [v], {})
        self.assertEqual(partes[0].orden[-2:], ['--changed', 'develop'])
        ctx.todo = True  # en la pasada completa, sin filtro
        self.assertEqual(comprobar.preparar(ctx, [v], {})[0].orden[1:], ['run'])

    def test_plugin_de_claude_code(self):
        self.escribir('mod/.claude-plugin/plugin.json', '{"name": "mod"}')
        self.escribir('mod/tests/a.test.ts', '')
        proyecto = comprobar.Proyecto(self.repo, todo=True)
        ctx = comprobar.Contexto(self.repo, proyecto, 'develop', False, False, 2, self.tmp)
        with mock.patch.object(comprobar.shutil, 'which', return_value='claude'):
            cs = {c.nombre: c for c in comprobar.detectar_plugins(ctx)}
        self.assertEqual(sorted(cs), ['claude plugin test (mod)', 'claude plugin validate (mod)'])
        self.assertEqual(cs['claude plugin validate (mod)'].orden, ['claude', 'plugin', 'validate', 'mod', '--json'])
        self.assertTrue(comprobar.patron(cs['claude plugin test (mod)'].cubre[0]).match('mod/hooks/panel.tsx'))

    def test_cargo_en_un_workspace_una_sola_vez(self):
        self.escribir('Cargo.toml', '[workspace]\nmembers = ["core"]\n')
        self.escribir('core/Cargo.toml', '[package]\nname = "core"\n')
        self.escribir('go/go.mod', 'module x\n')
        proyecto = comprobar.Proyecto(self.repo, todo=True)
        ctx = comprobar.Contexto(self.repo, proyecto, 'develop', False, False, 2, self.tmp)
        cs = {c.nombre: c for c in comprobar.detectar_compilados(ctx)}
        self.assertEqual(sorted(cs), ['cargo test', 'go test (go)'])
        self.assertEqual(cs['cargo test'].orden, ['cargo', 'test', '--workspace'])


class Seleccionar(Repo):
    def test_corre_lo_que_toca_lo_cambiado_y_lo_que_no_dice_que_cubre(self):
        self.escribir('herramienta/otro.py', 'X = 2\n')  # sin commit: también cuenta
        sel, r = self.seleccion()
        self.assertEqual((sel['test_modulo.py']['corre'], sel['test_modulo.py']['motivo']),
                         (True, 'toca herramienta/otro.py'))
        self.assertEqual((sel['test_solo.py']['corre'], sel['test_solo.py']['motivo']), (True, 'no dice qué cubre'))
        self.assertEqual((sel['test_datos.py']['corre'], sel['test_datos.py']['motivo']),
                         (False, 'nada de lo que cubre cambió'))
        self.assertEqual(r['sin_cubrir'], [])

    def test_lo_cambiado_en_la_rama_frente_a_develop(self):
        self.escribir('datos/b.json', '{}\n')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'dos')
        sel, _ = self.seleccion()
        self.assertTrue(sel['test_datos.py']['corre'])
        self.assertFalse(sel['test_modulo.py']['corre'])

    def test_lo_que_no_cubre_ningun_test_se_avisa(self):
        self.escribir('README.md', 'Demo 2\n')
        _, r = self.seleccion()
        self.assertEqual(r['sin_cubrir'], ['README.md'])

    def test_determinista(self):
        self.escribir('herramienta/modulo.py', MODULO + '\n')
        self.assertEqual(self.seleccion()[1]['seleccion'], self.seleccion()[1]['seleccion'])

    def test_archivos_nombrados_en_lugar_de_la_rama(self):
        sel, _ = self.seleccion(archivos=[str(self.repo / 'datos' / 'a.json')])
        self.assertTrue(sel['test_datos.py']['corre'])
        self.assertFalse(sel['test_modulo.py']['corre'])

    def test_sin_develop_lanza_todo(self):
        git(self.repo, 'branch', '-m', 'develop', 'otra')
        sel, r = self.seleccion()
        self.assertTrue(all(e['corre'] for e in sel.values()))
        self.assertEqual(r['seleccion'][0]['motivo'], 'todo')


class Ejecutar(Repo):
    def test_pasa_y_la_cache_lo_salta_la_vez_siguiente(self):
        self.escribir('herramienta/otro.py', 'X = 2\n')
        r = self.correr()
        self.assertEqual(r['codigo'], 0, r['lineas'])
        self.assertRegex(r['lineas'][0], r'^Comprobado: 3 tests de Python \(tests\), en 2 de 3 archivos, sin fallos · \d+ s$')
        self.assertEqual(r['lineas'][1], 'Sin lanzar: 1 de 3 archivos de tests de Python (tests): nada de lo que cubre cambió')
        self.assertTrue(r['lineas'][-1].startswith('Log: '))
        self.assertTrue(Path(r['log']).is_file())
        segunda = self.correr()
        self.assertEqual(segunda['resultados'], [])
        self.assertRegex(segunda['lineas'][0], r'^Sin lanzar: 3 archivos de tests de Python \(tests\): 1, nada de lo '
                                               r'que cubren cambió; 2 ya pasaron sin cambios \(la última, a las \d\d:\d\d\)$')
        self.assertEqual(len(self.correr(sin_cache=True)['resultados']), 2)
        self.escribir('herramienta/otro.py', 'X = 3\n')  # otro hash: vuelve a correr
        self.assertEqual(len(self.correr()['resultados']), 2)

    def test_todo_sin_cache_lanza_todo(self):
        r = self.correr(todo=True, sin_cache=True)
        self.assertEqual(r['codigo'], 0, r['lineas'])
        self.assertEqual(len(r['resultados']), 3)
        self.assertRegex(r['lineas'][0], r'^Comprobado: 4 tests de Python \(tests\), sin fallos')

    def test_un_fallo_con_su_nombre_y_su_error(self):
        self.escribir('herramienta/modulo.py', MODULO.replace('2 * x', '3 * x'))
        r = self.correr()
        self.assertEqual(r['codigo'], 1)
        self.assertRegex(r['lineas'][0], r'^Falla: 2 de 3 tests de Python \(tests\), en 2 de 3 archivos · \d+ s$')
        self.assertIn('  tests/test_modulo.py::Doble::test_dos', r['lineas'])
        self.assertIn('    AssertionError: 3 != 2', r['lineas'])
        # lo que falla no queda en la caché
        self.assertEqual(len(self.correr()['resultados']), 1)

    def test_archivo_lento_partido_en_trozos(self):
        self.escribir('tests/test_lento.py', 'import unittest\n\n\n' + ''.join(
            f'class C{i}(unittest.TestCase):\n    def test_a(self):\n        pass\n\n    def test_b(self):\n        pass\n\n\n'
            for i in range(3)))
        vistas = comprobar.ruta_vistas(self.repo, comprobar.carpeta_tmp())  # sin .sf/, en la carpeta temporal
        vistas.write_text(json.dumps({'comprobaciones': {'pytest tests/test_lento.py': {
            'origen': 'detectado', 'segundos': 100}}}), encoding='utf-8')
        r = comprobar.comprobar(self.repo, todo=True, trabajos=3)
        self.assertEqual(r['codigo'], 0, r['lineas'])
        lento = next(x for x in r['resultados'] if x['nombre'] == 'pytest tests/test_lento.py')
        self.assertEqual((lento['partes'], lento['total']), (3, 6))  # una clase entera por trozo
        self.assertIn('Comprobado: 10 tests de Python (tests), sin fallos', r['lineas'][0])

    def test_sin_terminar_y_sin_poder_lanzar(self):
        def fuente(ctx):
            return [comprobar.Comprobacion('espera', 'espera', [sys.executable, '-c', 'import time; time.sleep(60)'],
                                           plazo=2),
                    comprobar.Comprobacion('no existe', 'no existe', ['orden-que-no-existe-sf']),
                    comprobar.Comprobacion('pytest *', 'nada', [sys.executable, '-c', ''], sustituye=['pytest *'])]
        comprobar.registrar_fuente(10, 'declarado', fuente)
        try:
            r = self.correr(todo=True)
        finally:
            comprobar.FUENTES[:] = [f for f in comprobar.FUENTES if f[2] is not fuente]
        self.assertEqual(r['codigo'], 1)
        self.assertEqual(sorted(x['nombre'] for x in r['resultados']), ['espera', 'no existe', 'pytest *'])
        texto = '\n'.join(r['lineas'])
        self.assertRegex(texto, r'Sin terminar: espera: no está comprobado · \d+ s\n  espera: no terminó en \d+ s\n    sola: \S+ -c ')
        self.assertNotIn('Falla: espera', texto)
        self.assertIn('  no existe: no se pudo lanzar', texto)
        self.assertIn('Comprobado: nada, sin errores', texto)
        self.assertTrue(all(e['origen'] == 'declarado' for e in r['seleccion']))

    def test_lo_que_no_termina_no_es_un_fallo_ni_esta_comprobado(self):
        lento = 'import time\nimport unittest\n\n\nclass Lento(unittest.TestCase):\n    def test_a(self):\n        pass\n\n    def test_b(self):\n        time.sleep(60)\n'
        self.escribir('tests/test_lento.py', lento)
        self.escribir('.sf/comprobar.json', json.dumps({'comprobaciones': [{'nombre': 'pytest tests/test_lento.py', 'plazo': 8}]}))
        r = self.correr(todo=True)
        texto = '\n'.join(r['lineas'])
        self.assertEqual(r['codigo'], 3, texto)                 # ni 0, que es que pasa, ni 1, que es que falla
        self.assertNotIn('Comprobado:', texto)                  # los demás del grupo pasan, pero el grupo no está comprobado
        self.assertNotIn('Falla:', texto)
        self.assertRegex(texto, r'Sin terminar: tests de Python \(tests\), 1 de 4 archivos: no está comprobado; '
                                r'los 4 tests que acabaron, sin fallos')
        self.assertRegex(texto, r'  pytest tests/test_lento.py: no terminó en \d+ s\n    sola: \S+ .*-m pytest .* tests/test_lento.py')
        self.assertNotIn(str(Path.home()), texto)
        e = next(x for x in r['resultados'] if 'lento' in x['nombre'])
        self.assertEqual((e['ok'], e['sin_terminar'], e['fallidos']), (False, True, 0))
        # tardó al menos eso, para repartirlo mejor la vez siguiente; y la caché no lo da por pasado
        visto = comprobar.leer_vistas(self.repo, self.tmp)['comprobaciones']['pytest tests/test_lento.py']
        self.assertGreaterEqual(visto['segundos'], 7)
        sel, _ = self.seleccion(todo=True)
        self.assertEqual([n for n, x in sel.items() if x['corre']], ['test_lento.py'])
        # con un fallo antes de cortarse, falla: no se queda en «sin terminar»
        self.escribir('tests/test_lento.py', lento.replace('        pass\n', '        self.fail()\n', 1))
        r = self.correr(todo=True)
        texto = '\n'.join(r['lineas'])
        self.assertEqual(r['codigo'], 1, texto)
        self.assertRegex(texto, r'Falla: .*; y sin terminar')
        self.assertIn('antes de cortarse ya había 1 fallo', texto)

    def test_a_la_vez_la_mitad_de_los_nucleos(self):
        for nucleos, partes in ((24, 12), (8, 4), (2, 2), (1, 2), (None, 2)):
            with mock.patch.object(comprobar.os, 'cpu_count', return_value=nucleos):
                self.assertEqual(comprobar.trabajos_por_defecto(), partes)

    def test_lo_que_el_plazo_no_deja_ni_lanzar(self):
        c = comprobar.Comprobacion('pytest t/test_a.py', 'tests', [sys.executable, 'x'], lector='pytest')
        partes = [comprobar.Parte(c, c.orden, f'{c.nombre} [{i}/2]', 1.0) for i in (1, 2)]
        pasa = comprobar.Salida(partes[0], 0, 3.0, '3 passed in 1.00s\n', inicio=1.0, fin=4.0)
        r, = comprobar.juntar_salidas([pasa, comprobar.Salida(partes[1], None, 0.0, '', agotada=True)])
        self.assertFalse(r.ok)
        self.assertEqual((r.sin_terminar, r.falla, r.total), (True, False, 3))
        self.assertEqual(r.problema, 'no terminó: se acabó el plazo antes de lanzarla (1 de sus 2 partes)')

    def test_muchas_sin_terminar_caben_en_pocas_lineas(self):
        rs = []
        for i in range(7):
            c = comprobar.Comprobacion(f'pytest t/test_{i}.py', 'tests', ['python', f't/test_{i}.py'], lector='pytest')
            rs += comprobar.juntar_salidas([comprobar.Salida(comprobar.Parte(c, c.orden, c.nombre, 1.0), None, float(i), '',
                                                             agotada=True, fin=1.0)])
        bloque = comprobar._linea_grupo('tests', [None] * 7, rs, [], 9.0)
        self.assertEqual(len(bloque), 10)
        self.assertIn('pytest t/test_6.py: no terminó en 6 s', bloque[1])   # la que más tardó, primero
        self.assertEqual(bloque[-1], '  y 3 más sin terminar (sus órdenes, en el log): test_2.py, test_1.py, test_0.py')

    def test_lo_que_tardo_cada_test_lo_comparten_los_worktrees(self):
        wt = self.base / 'Demo-wt'
        git(self.repo, 'worktree', 'add', '-q', '-b', 'sub-1', str(wt), 'develop')
        self.assertEqual(comprobar.archivo_tiempos(self.tmp, wt), comprobar.archivo_tiempos(self.tmp, self.repo))
        ruta = comprobar.archivo_tiempos(self.tmp, self.repo)
        self.tmp.mkdir(exist_ok=True)
        comprobar.guardar_cache(ruta, {'pytest tests/test_solo.py': {'tests/test_solo.py::Solo::test_suma': 9.0}})
        with mock.patch.object(comprobar, 'preparar', wraps=comprobar.preparar) as preparar:
            comprobar.comprobar(wt, todo=True, trabajos=2)
        self.assertEqual(preparar.call_args.args[3]['pytest tests/test_solo.py'], {'tests/test_solo.py::Solo::test_suma': 9.0})
        self.assertIn('pytest tests/test_solo.py', comprobar.leer_cache(ruta))


class Fuentes(Repo):
    def test_manda_la_de_mas_prioridad(self):
        declarada = comprobar.Comprobacion('pytest tests/test_solo.py', 'declarados', ['x'], cubre=['tests/**'])

        def fuente(ctx):
            return [declarada]
        comprobar.registrar_fuente(10, 'declarado', fuente)
        try:
            sel, _ = self.seleccion(todo=True)
        finally:
            comprobar.FUENTES[:] = [f for f in comprobar.FUENTES if f[2] is not fuente]
        self.assertEqual((sel['test_solo.py']['grupo'], sel['test_solo.py']['origen']), ('declarados', 'declarado'))
        self.assertEqual(sel['test_modulo.py']['origen'], 'detectado')


class Declarar(Repo):
    """Lo declarado en .sf/comprobar.json, la primera fuente."""

    def declarar(self, datos):
        texto = datos if isinstance(datos, str) else json.dumps(datos)
        self.escribir('.sf/comprobar.json', texto)
        self.escribir('.gitignore', '__pycache__/\n.sf/comprobaciones-vistas.json\n')

    def test_una_orden_propia_con_lo_que_cubre(self):
        self.declarar({'comprobaciones': [
            {'nombre': 'datos válidos', 'orden': ['{python}', '-c', 'print("ok")'], 'cubre': ['datos/**']}]})
        sel, _ = self.seleccion(archivos=['datos/a.json'])
        self.assertEqual((sel['datos válidos']['corre'], sel['datos válidos']['origen']), (True, 'declarado'))
        sel, _ = self.seleccion(archivos=['README.md'])
        self.assertFalse(sel['datos válidos']['corre'])
        r = self.correr(archivos=['datos/a.json'], sin_cache=True)
        self.assertEqual(r['codigo'], 0, r['lineas'])
        self.assertIn('Comprobado: datos válidos, sin errores', '\n'.join(r['lineas']))

    def test_manda_sobre_la_detectada_y_la_ajusta(self):
        self.declarar({'comprobaciones': [
            {'nombre': 'pytest tests/test_solo.py', 'cubre': ['tests/test_solo.py'], 'grupo': 'el solo'},
            {'nombre': 'pytest tests/test_datos.py', 'cubre_tambien': ['README.md']}]})
        sel, r = self.seleccion(archivos=['README.md'])
        self.assertEqual((sel['test_solo.py']['corre'], sel['test_solo.py']['grupo']), (False, 'el solo'))
        self.assertEqual(sel['test_solo.py']['origen'], 'detectado+declarado')
        self.assertTrue(sel['test_datos.py']['corre'])  # ahora también cubre el README
        self.assertIn('datos/*.json', sel['test_datos.py']['cubre'])  # sin perder lo detectado
        self.assertEqual(r['sin_cubrir'], [])

    def test_ignorar_y_sin_detectar(self):
        self.declarar({'comprobaciones': [], 'ignorar': ['pytest tests/test_d*']})
        sel, _ = self.seleccion(todo=True)
        self.assertEqual(sorted(sel), ['test_modulo.py', 'test_solo.py'])
        self.declarar({'detectar': False, 'comprobaciones': [{'nombre': 'x', 'orden': 'echo x'}]})
        sel, _ = self.seleccion(todo=True)
        self.assertEqual(sorted(sel), ['x'])

    def test_lo_que_no_se_entiende_se_avisa_y_no_cuenta(self):
        self.declarar({'comprobaciones': [
            {'orden': 'echo'}, {'nombre': 'a', 'orden': 'echo', 'lector': 'nose'},
            {'nombre': 'b', 'orden': 'echo', 'carpeta': 'no-existe'}, {'nombre': 'c', 'orden': 'echo', 'raro': 1},
            {'nombre': 'd', 'cubre': ['x'], 'orden_mal': 'echo'}, {'nombre': 'nadie', 'cubre': ['x']},
            {'nombre': 'bien', 'orden': 'echo'}]})
        sel, r = self.seleccion(todo=True)
        self.assertIn('bien', sel)
        self.assertFalse({'a', 'b', 'c', 'd'} & set(sel))
        avisos = '\n'.join(r['lineas'])
        for texto in ('comprobación 1: le falta el nombre', 'comprobación 2 («a»): lector desconocido «nose»',
                      'comprobación 3 («b»): no existe la carpeta «no-existe»', 'campo desconocido «raro»',
                      'comprobación 6: no hay ninguna «nadie» que ajustar'):
            self.assertIn(texto, avisos)
        self.declarar('{ roto')
        _, r = self.seleccion(todo=True)
        self.assertTrue(any(x.startswith('Aviso: .sf/comprobar.json no se entiende') for x in r['lineas']))
        self.assertEqual(len(r['seleccion']), 3)  # se sigue con lo detectado


class RepoSF(Repo):
    """El proyecto, con la SF, y lo visto que hay en develop y pendiente."""

    def setUp(self):
        super().setUp()
        self.escribir('.sf/proyecto.json', '{"coautor": "Co-Authored-By: Prueba <p@example.com>"}\n')
        self.antes = self.repo / '.sf' / 'comprobaciones-vistas.json'  # donde iba antes de la decisión 457

    def leer(self):
        """Lo visto en develop."""
        texto = subprocess.run(['git', '-C', str(self.repo), 'show', 'develop:sf/comprobaciones-vistas.json'],
                               capture_output=True, text=True, encoding='utf-8')
        return json.loads(texto.stdout)['comprobaciones'] if texto.returncode == 0 else {}

    def pendiente(self):
        ruta = comprobar.carpeta_comun(self.repo) / 'sf-comprobaciones-vistas.json'
        return json.loads(ruta.read_text(encoding='utf-8'))['comprobaciones'] if ruta.is_file() else {}

    def commits(self):
        return int(git(self.repo, 'rev-list', '--count', 'develop'))


class Vistas(RepoSF):
    """Lo visto lanzar, en sf/comprobaciones-vistas.json de develop: la segunda fuente y las duraciones (457)."""

    def test_anota_en_develop_sin_cambiar_de_rama(self):
        r = self.correr(todo=True, sin_cache=True)
        self.assertEqual(r['codigo'], 0, r['lineas'])
        v = self.leer()['pytest tests/test_modulo.py']
        self.assertEqual((v['origen'], v['veces'], v['resultado']), ('detectado', 1, 'pasa'))
        self.assertIn('herramienta/modulo.py', v['cubre'])
        self.assertEqual(v['archivo'], 'tests/test_modulo.py')
        self.assertIsInstance(v['segundos'], float)
        self.assertNotIn('orden', v)  # su orden la da la detección
        self.assertEqual(git(self.repo, 'branch', '--show-current'), 'feature/1-algo')
        self.assertFalse((self.repo / 'sf').exists())  # la copia de trabajo de la rama, sin tocar
        self.assertNotIn(' sf/', ' ' + git(self.repo, 'status', '--porcelain'))
        mensaje = git(self.repo, 'log', '-1', '--format=%B', 'develop')
        self.assertTrue(mensaje.startswith('Comprobar: lo visto lanzar, al día (3 nuevas)'), mensaje)
        self.assertIn('Co-Authored-By: Prueba <p@example.com>', mensaje)
        self.assertTrue(any(x.startswith('Lo visto lanzar, al día en develop (') for x in r['lineas']), r['lineas'])
        self.assertEqual(self.pendiente(), {})

    def test_las_duraciones_viajan_con_el_siguiente_commit(self):
        self.correr(todo=True, sin_cache=True)
        n = self.commits()
        r = self.correr(todo=True, sin_cache=True)
        self.assertEqual(self.commits(), n)  # solo duraciones: sin commit
        self.assertFalse(any(x.startswith('Lo visto lanzar') for x in r['lineas']))
        self.assertEqual(self.pendiente()['pytest tests/test_modulo.py']['veces'], 2)
        self.assertEqual(self.leer()['pytest tests/test_modulo.py']['veces'], 1)
        visto = comprobar.leer_vistas(self.repo, self.tmp)['comprobaciones']
        self.assertEqual(visto['pytest tests/test_modulo.py']['veces'], 2)  # la orden ya las usa
        orden = f'"{sys.executable}" -c "print(1)"'
        comprobar.comprobar(self.repo, trabajos=2, lanzar=comprobar.a_mano(orden, 'propia'))  # una orden propia
        self.assertEqual(self.commits(), n + 1)
        self.assertEqual(self.leer()['pytest tests/test_modulo.py']['veces'], 2)  # viajó con él
        self.assertEqual(self.pendiente(), {})
        self.assertIn('(1 nueva)', git(self.repo, 'log', '-1', '--format=%s', 'develop'))

    def test_lo_que_cambia_la_rama_espera_a_develop(self):
        self.correr(todo=True, sin_cache=True)
        n = self.commits()
        self.escribir('tests/test_nuevo.py', TEST_SOLO)
        self.escribir('herramienta/modulo.py', MODULO + '\nimport json\n')
        (self.repo / 'tests' / 'test_datos.py').unlink()
        r = self.correr(todo=True, sin_cache=True)
        self.assertEqual(r['codigo'], 0, r['lineas'])
        self.assertEqual(self.commits(), n)  # todo viene de la rama: nada que anotar en develop
        self.assertNotIn('pytest tests/test_nuevo.py', self.leer())
        self.assertIn('pytest tests/test_datos.py', self.leer())
        self.assertIn('pytest tests/test_nuevo.py', self.pendiente())  # su duración sí, para pesar
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'rama')
        git(self.repo, 'checkout', '-q', 'develop')
        git(self.repo, 'merge', '-q', '--no-edit', 'feature/1-algo')
        git(self.repo, 'checkout', '-q', '-b', 'feature/2-otra')
        self.escribir('.sf/proyecto.json', '{}\n')
        self.correr(todo=True)
        self.assertIn('pytest tests/test_nuevo.py', self.leer())  # ya en develop: se anota
        self.assertNotIn('pytest tests/test_datos.py', self.leer())
        self.assertIn('(1 nueva, 1 quitada)', git(self.repo, 'log', '-1', '--format=%s', 'develop'))

    def test_con_develop_activa_el_commit_es_normal(self):
        git(self.repo, 'checkout', '-q', 'develop')
        r = self.correr(todo=True, sin_cache=True)
        self.assertEqual(r['codigo'], 0, r['lineas'])
        self.assertIn('pytest tests/test_solo.py', self.leer())
        self.assertTrue((self.repo / 'sf' / 'comprobaciones-vistas.json').is_file())
        self.assertNotIn(' sf/', ' ' + git(self.repo, 'status', '--porcelain'))  # con su commit, sin cambios

    def test_desde_un_worktree_lo_comparten(self):
        wt = self.base / 'Demo-wt'
        git(self.repo, 'worktree', 'add', '-q', '-b', 'sub-1', str(wt), 'develop')
        (wt / '.sf').mkdir()
        (wt / '.sf' / 'proyecto.json').write_text('{}\n', encoding='utf-8')
        self.assertEqual(comprobar.carpeta_comun(wt), comprobar.carpeta_comun(self.repo))
        r = comprobar.comprobar(wt, todo=True, sin_cache=True, trabajos=2)
        self.assertEqual(r['codigo'], 0, r['lineas'])
        self.assertIn('pytest tests/test_modulo.py', self.leer())
        self.assertNotIn(' sf/', ' ' + git(wt, 'status', '--porcelain'))
        comprobar.comprobar(wt, todo=True, sin_cache=True, trabajos=2)
        visto = comprobar.leer_vistas(self.repo, self.tmp)['comprobaciones']  # desde la carpeta principal
        self.assertEqual(visto['pytest tests/test_modulo.py']['veces'], 2)

    def test_lo_de_antes_se_pasa_y_se_borra(self):
        self.antes.write_text(json.dumps({'comprobaciones': {
            'propia': {'origen': 'visto', 'orden': 'echo x', 'segundos': 7.0},
            'pytest tests/test_modulo.py': {'origen': 'detectado', 'segundos': 3.0, 'veces': 4}}}), encoding='utf-8')
        sel, _ = self.seleccion(todo=True)
        self.assertEqual(sel['propia']['origen'], 'visto')
        self.correr(todo=True, sin_cache=True)
        self.assertFalse(self.antes.exists())
        visto = self.leer()
        self.assertEqual(visto['propia']['orden'], 'echo x')
        self.assertEqual(visto['pytest tests/test_modulo.py']['veces'], 5)

    def test_lo_visto_no_cuenta_como_cambio(self):
        self.escribir('sf/comprobaciones-vistas.json', '{}\n')
        _, r = self.seleccion()
        self.assertNotIn('sf/comprobaciones-vistas.json', r['sin_cubrir'])
        self.assertEqual(comprobar.Proyecto(self.repo).distinto_de_develop(), ['.sf/proyecto.json'])

    def test_lanzada_a_mano_queda_y_corre_en_cada_vuelta(self):
        orden = f'"{sys.executable}" -c "print(1)"'
        r = comprobar.comprobar(self.repo, trabajos=2, lanzar=comprobar.a_mano(orden, 'propia', ['datos/**']))
        self.assertEqual(r['codigo'], 0, r['lineas'])
        self.assertIn('Anotada: «propia», que desde ahora corre en cada vuelta (--olvidar para quitarla)', r['lineas'])
        v = self.leer()['propia']
        self.assertEqual((v['origen'], v['orden'], v['cubre']), ('visto', orden, ['datos/**']))
        sel, _ = self.seleccion(archivos=['datos/a.json'])
        self.assertEqual((sel['propia']['corre'], sel['propia']['origen']), (False, 'visto'))
        self.assertTrue(sel['propia']['motivo'].startswith('ya pasó'))  # --lanzar también deja la caché
        sel, _ = self.seleccion(archivos=['datos/a.json'], sin_cache=True)
        self.assertEqual((sel['propia']['corre'], sel['propia']['motivo']), (True, 'toca datos/a.json'))
        n = self.commits()
        self.assertEqual(comprobar.olvidar(self.repo, 'propia')['lineas'][0], 'Olvidada: «propia»')
        self.assertEqual(self.commits(), n + 1)
        self.assertNotIn('propia', self.leer())
        self.assertNotIn('propia', self.seleccion(todo=True)[0])
        self.assertEqual(comprobar.olvidar(self.repo, 'propia')['codigo'], 1)

    def test_la_declarada_manda_sobre_la_vista(self):
        self.antes.write_text(json.dumps({'comprobaciones': {'propia': {'origen': 'visto', 'orden': 'echo visto'}}}),
                              encoding='utf-8')
        self.escribir('.sf/comprobar.json', json.dumps({'comprobaciones': [{'nombre': 'propia', 'orden': 'echo d'}]}))
        sel, _ = self.seleccion(todo=True)
        self.assertEqual(sel['propia']['origen'], 'declarado')

    def test_la_que_ya_no_se_puede_lanzar_se_olvida(self):
        self.antes.write_text(json.dumps({'comprobaciones': {'vieja': {'origen': 'visto',
                                                                       'orden': ['orden-que-no-existe-sf']}}}),
                              encoding='utf-8')
        r = self.correr(todo=True)
        self.assertEqual(r['codigo'], 1)
        self.assertNotIn('vieja', self.leer())

    def test_al_incorporarse_trae_lo_visto_sin_sf(self):
        anterior = comprobar._vistas_tmp(self.repo, self.tmp)
        anterior.parent.mkdir(parents=True, exist_ok=True)
        anterior.write_text(json.dumps({'comprobaciones': {'propia': {'origen': 'visto', 'orden': 'echo x',
                                                                      'segundos': 7.0}}}), encoding='utf-8')
        sel, _ = self.seleccion(todo=True)
        self.assertIn('propia', sel)
        self.correr(todo=True)
        self.assertEqual(self.leer()['propia']['veces'], 1)
        self.assertFalse(anterior.exists())

    def test_sin_la_sf_en_la_carpeta_temporal(self):
        shutil.rmtree(self.repo / '.sf')
        self.correr(todo=True)
        self.assertEqual(self.leer(), {})
        visto = json.loads(comprobar._vistas_tmp(self.repo, self.tmp).read_text(encoding='utf-8'))
        self.assertIn('pytest tests/test_modulo.py', visto['comprobaciones'])

    def test_el_lector_sale_de_la_orden(self):
        self.assertEqual(comprobar.a_mano('python -m pytest -q x').lector, 'pytest')
        self.assertEqual(comprobar.a_mano('cargo test --all').lector, 'cargo')
        self.assertEqual(comprobar.a_mano('make check').lector, 'generico')


class SinGuardar(RepoSF):
    """Si lo visto no se puede guardar en develop: el resumen y el resultado, igual, y otra vez en la vuelta siguiente
    aunque la caché salte los tests (tarea 561)."""

    def sin_cola(self, error=None):
        return mock.patch.object(comprobar, '_cola', side_effect=error or AttributeError('sin\nconfiguracion'))

    def avisos(self, r):
        return [x for x in r['lineas'] if x.startswith('Aviso: no se pudo')]

    def test_el_resumen_sale_y_la_vuelta_siguiente_lo_guarda(self):
        n = self.commits()
        with self.sin_cola():
            r = self.correr(todo=True)
        self.assertEqual(r['codigo'], 0, r['lineas'])
        self.assertEqual(self.avisos(r), ['Aviso: no se pudo anotar lo visto en develop (AttributeError: sin '
                                          'configuracion): se intentará en la próxima vuelta'])
        self.assertTrue(any(x.startswith('Comprobado: ') for x in r['lineas']), r['lineas'])
        self.assertEqual((self.commits(), self.leer()), (n, {}))
        self.assertEqual(self.pendiente()['pytest tests/test_modulo.py']['veces'], 1)  # las duraciones se quedan
        r = self.correr(todo=True)  # todo en la caché
        self.assertEqual((r['codigo'], r['resultados'], self.avisos(r)), (0, [], []))
        self.assertEqual(self.commits(), n + 1)
        v = self.leer()['pytest tests/test_modulo.py']
        self.assertEqual((v['origen'], v['veces'], v['resultado']), ('detectado', 1, 'pasa'))
        self.correr(todo=True)
        self.assertEqual(self.commits(), n + 1)  # ya no queda nada
        self.assertFalse((comprobar.carpeta_comun(self.repo) / 'sf-comprobaciones-vistas.json').exists())

    def test_un_test_que_falla_sigue_fallando(self):
        self.escribir('tests/test_solo.py', TEST_SOLO.replace('1 + 1, 2', '1 + 1, 3'))
        with self.sin_cola():
            r = self.correr(todo=True)
        self.assertEqual((r['codigo'], len(self.avisos(r))), (1, 1))
        self.assertTrue(any(x.startswith('Falla: ') for x in r['lineas']), r['lineas'])

    def test_un_rechazo_de_git_tambien_se_reintenta(self):
        Rechazo = type('Rechazo', (Exception,), {})
        with self.sin_cola(Rechazo('develop cambió')):
            r = self.correr(todo=True)
        self.assertEqual(self.avisos(r), ['Aviso: no se pudo anotar lo visto en develop (develop cambió): se intentará '
                                          'en la próxima vuelta'])
        self.correr(todo=True)
        self.assertEqual(len(self.leer()), 3)

    def test_la_lanzada_a_mano_y_la_olvidada(self):
        propia = comprobar.a_mano(f'"{sys.executable}" -c "print(1)"', 'propia', ['datos/**'])
        with self.sin_cola():
            r = comprobar.comprobar(self.repo, trabajos=2, lanzar=propia)
        self.assertEqual(r['codigo'], 0, r['lineas'])
        self.assertIn('Anotada: «propia», que desde ahora corre en cada vuelta (--olvidar para quitarla)', r['lineas'])
        self.assertEqual(self.seleccion(todo=True)[0]['propia']['origen'], 'visto')  # ya cuenta, aún sin guardar
        self.assertEqual(self.leer(), {})
        self.correr(todo=True)
        self.assertEqual(self.leer()['propia']['cubre'], ['datos/**'])
        with self.sin_cola():
            r = comprobar.olvidar(self.repo, 'propia')
        self.assertEqual((r['codigo'], r['lineas'][-1]), (0, 'Olvidada: «propia»'))
        self.assertNotIn('propia', self.seleccion(todo=True)[0])
        self.assertIn('propia', self.leer())
        self.correr(todo=True)
        self.assertNotIn('propia', self.leer())

    def test_si_tampoco_se_puede_dejar_para_despues_se_repiten(self):
        with self.sin_cola(), mock.patch.object(comprobar, '_guardar_pendiente', side_effect=OSError('disco lleno')):
            r = self.correr(todo=True)
        self.assertEqual((r['codigo'], len(self.avisos(r))), (0, 1), r['lineas'])
        self.assertIn('disco lleno', self.avisos(r)[0])
        self.assertTrue(any(x.startswith('Comprobado: ') for x in r['lineas']), r['lineas'])
        r = self.correr(todo=True)
        self.assertEqual(len(r['resultados']), 3)
        self.assertEqual(len(self.leer()), 3)


class CopiaInstalada(RepoSF):
    """La orden como la deja el mod en ~/.claude/sf (copiarCola, hooks/cola.ts): comprobar.py con la raíz del plugin en
    su primera línea y, a su lado, un cola.py que es solo el lanzador (tarea 561)."""

    def instalar(self, raiz):
        sf = self.base / 'claude' / 'sf'
        sf.mkdir(parents=True, exist_ok=True)
        texto = HERRAMIENTA.read_text(encoding='utf-8')
        (sf / 'comprobar.py').write_text(f'# sf-plugin: {raiz}\n{texto}', encoding='utf-8')
        shutil.copyfile(HERRAMIENTA.parent / 'cola_sesion.py', sf / 'cola.py')
        return sf / 'comprobar.py'

    def lanzar(self, copia):
        return subprocess.run([sys.executable, '-I', '-X', 'utf8', str(copia), '--repo', str(self.repo), '--todo'],
                              capture_output=True, text=True, encoding='utf-8')

    def test_guarda_lo_visto_con_el_cola_del_plugin(self):
        r = self.lanzar(self.instalar(HERRAMIENTA.parents[1]))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Comprobado: ', r.stdout)
        self.assertIn('Lo visto lanzar, al día en develop (', r.stdout)
        self.assertNotIn('Aviso: no se pudo', r.stdout)
        self.assertEqual(len(self.leer()), 3)
        self.assertIn('Co-Authored-By: Prueba <p@example.com>', git(self.repo, 'log', '-1', '--format=%B', 'develop'))

    def test_sin_el_plugin_lo_dice_y_lo_guarda_al_volver(self):
        r = self.lanzar(self.instalar(self.base / 'no-esta'))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Comprobado: ', r.stdout)
        self.assertIn('/reload-plugins', r.stdout)
        self.assertEqual(self.leer(), {})
        r = self.lanzar(self.instalar(HERRAMIENTA.parents[1]))
        self.assertEqual((r.returncode, len(self.leer())), (0, 3), r.stdout + r.stderr)

    def test_la_marca_plugin_de_lo_declarado(self):
        self.escribir('.sf/comprobar.json', json.dumps({'comprobaciones': [
            {'nombre': 'version', 'orden': ['{python}', '-c', 'import sys; open(sys.argv[1]).close()',
                                            '{plugin}/tools/cola_sesion.py']}]}))
        r = self.lanzar(self.instalar(HERRAMIENTA.parents[1]))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class Proponer(Repo):
    def test_propone_lo_que_la_deteccion_no_sabe(self):
        self.escribir('web/package.json', json.dumps({'scripts': {'test': 'vitest', 'lint': 'eslint .'}}))
        bin_ = self.repo / 'web' / 'node_modules' / '.bin'
        bin_.mkdir(parents=True)
        for nombre in ('vitest', 'vitest.cmd'):
            (bin_ / nombre).write_text('', encoding='utf-8')
        self.escribir('Cargo.toml', '[package]\nname = "x"\n')
        r = comprobar.proponer(self.repo)
        nuevas = {e['nombre']: e['cubre'] for e in r['nuevas']}
        self.assertEqual(nuevas['vitest (web)'], ['web/**'])
        self.assertEqual(nuevas['npm run lint (web)'], ['web/**'])
        self.assertIn('**/*.rs', nuevas['cargo test'])
        self.assertNotIn('pytest tests/test_modulo.py', nuevas)  # ya dice qué cubre
        self.assertIn('Corren siempre (no se sabe qué cubren): pytest tests/test_solo.py', r['lineas'])
        self.assertFalse((self.repo / '.sf' / 'comprobar.json').exists())  # sin escribir, no escribe
        r = comprobar.proponer(self.repo, escribir=True)
        self.assertEqual(r['lineas'][-1], 'Escrita: .sf/comprobar.json')
        sel, _ = self.seleccion(archivos=['README.md'])
        self.assertEqual((sel['vitest (web)']['corre'], sel['vitest (web)']['origen']),
                         (False, 'detectado+declarado'))
        self.assertEqual(comprobar.proponer(self.repo)['nuevas'], [])  # ya está todo declarado

    def test_sin_nada_que_proponer(self):
        (self.repo / 'tests' / 'test_solo.py').unlink()
        r = comprobar.proponer(self.repo, escribir=True)
        self.assertIn('Nada que proponer: lo detectado ya dice qué cubre, o no se puede saber', r['lineas'])
        self.assertFalse((self.repo / '.sf' / 'comprobar.json').exists())


class Bun(Repo):
    def detectar(self, paquete, *archivos):
        self.escribir('app/package.json', json.dumps(paquete))
        self.escribir('app/bun.lock', '')
        for a in archivos:
            self.escribir(a, '')
        ctx = comprobar.Contexto(self.repo, comprobar.Proyecto(self.repo, todo=True), 'develop', True, False, 2,
                                 self.tmp)
        with mock.patch.object(comprobar.shutil, 'which', return_value='bun'):
            return {c.nombre: c for c in comprobar.detectar_node(ctx)}

    def test_el_script_con_bun_run(self):
        cs = self.detectar({'scripts': {'test': 'bun test --coverage && node x.js'}})
        self.assertEqual(cs['test (app)'].orden, ['bun', 'run', 'test'])

    def test_sin_script_su_runner(self):
        cs = self.detectar({}, 'app/src/a.test.ts')
        self.assertEqual((cs['bun test (app)'].orden, cs['bun test (app)'].lector), (['bun', 'test'], 'bun'))
        (self.repo / 'app' / 'src' / 'a.test.ts').unlink()
        self.assertEqual(self.detectar({}), {})


class OrdenEnUnProyecto(Repo):
    def test_proponer_lanzar_y_olvidar_desde_la_orden(self):
        def orden(*args):
            return subprocess.run([sys.executable, '-X', 'utf8', str(HERRAMIENTA), '--repo', str(self.repo), *args],
                                  capture_output=True, text=True, encoding='utf-8')
        r = orden('--proponer')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('Detectadas: 3 comprobaciones; declaradas ya: 0', r.stdout)
        r = orden('--lanzar', f'"{sys.executable}" -c "print(1)"', '--nombre', 'propia')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Anotada: «propia»', r.stdout)
        self.assertIn('Olvidada: «propia»', orden('--olvidar', 'propia').stdout)


class Repartir(unittest.TestCase):
    def test_clases_enteras_y_el_mas_largo_solo(self):
        tests = [f'a.py::C{c}::test_{t}' for c in range(4) for t in range(3)] + ['a.py::test_lento']
        tiempos = {'a.py::test_lento': 60.0, 'a.py::C0::test_0': 5.0}
        trozos = comprobar.repartir(tests, tiempos, 3, 20.0, 80.0)
        self.assertEqual(trozos[0], (['a.py::test_lento'], 60.0))
        juntos = [t for trozo, _ in trozos for t in trozo]
        self.assertEqual(sorted(juntos), sorted(tests))
        for trozo, _ in trozos:  # cada clase en un solo trozo
            clases = {t.split('::')[1] for t in trozo}
            for c in clases:
                self.assertEqual(sum(t.split('::')[1] == c for t in trozo), 3 if c.startswith('C') else 1)
        self.assertEqual(trozos, comprobar.repartir(tests, tiempos, 3, 20.0, 80.0))

    def test_tiempos_de_durations(self):
        c = comprobar.Comprobacion('pytest t/test_a.py', 'g', ['x'], archivo='t/test_a.py')
        texto = ('============ slowest durations ============\n'
                 '2.50s call     t/test_a.py::C::test_x\n'
                 '0.70s setup    t/test_a.py::C::test_x\n'
                 '1.00s call     test_a.py::test_y\n')
        self.assertEqual(comprobar.tiempos_pytest(c, texto), {'t/test_a.py::C::test_x': 3.2, 't/test_a.py::test_y': 1.0})


class Patrones(unittest.TestCase):
    def test_patrones(self):
        casos = [('src/**/*.py', 'src/a.py', True), ('src/**/*.py', 'src/x/y/a.py', True),
                 ('src/**/*.py', 'srcx/a.py', False), ('src/*.py', 'src/x/a.py', False),
                 ('docs/', 'docs/a/b.md', True), ('docs', 'docs/a.md', True), ('docs', 'docsx', False),
                 ('**/*.{ts,tsx}', 'a.tsx', True), ('**/*.{ts,tsx}', 'b/c.ts', True), ('**/*.{ts,tsx}', 'c.js', False),
                 ('./a.py', 'a.py', True), ('p/.claude-plugin/**', 'p/.claude-plugin/plugin.json', True),
                 ('t?st.py', 'test.py', True), ('**', 'x/y', True)]
        for p, ruta, sale in casos:
            with self.subTest(p=p, ruta=ruta):
                self.assertEqual(bool(comprobar.patron(p).match(ruta)), sale)


class Leer(unittest.TestCase):
    def test_salida_que_no_es_utf8_y_con_colores(self):
        self.assertEqual(comprobar.decodificar('\x1b[32mcanción ñ\x1b[0m\r\n'.encode('cp1252')).strip()[-1], 'ñ')
        self.assertEqual(comprobar.decodificar('\x1b[1A\x1b[2Kok ✓\r\n'.encode('utf-8')), 'ok ✓\n')

    def test_pytest(self):
        texto = ('..F\n=========================== short test summary info ============================\n'
                 'FAILED tests/test_a.py::C::test_x - AssertionError: 1 != 2\n1 failed, 2 passed in 0.12s\n')
        x = comprobar.leer_pytest(texto, 1)
        self.assertEqual((x.ok, x.total, x.fallidos, x.fallos),
                         (False, 3, 1, [('tests/test_a.py::C::test_x', 'AssertionError: 1 != 2')]))
        self.assertEqual(comprobar.leer_pytest('\nno tests ran in 0.01s\n', 5).nota, 'sin tests')

    def test_pytest_sin_el_error_en_el_resumen(self):
        texto = ('_________________ C.test_x _________________\n\n    def test_x(self):\n'
                 '>       self.assertEqual(1, 2)\nE       AssertionError: 1 != 2\n\n'
                 'FAILED tests/test_a.py::C::test_x\n1 failed in 0.1s\n')
        self.assertEqual(comprobar.leer_pytest(texto, 1).fallos, [('tests/test_a.py::C::test_x', 'AssertionError: 1 != 2')])

    def test_unittest(self):
        texto = ('.F\n======================================================================\n'
                 'FAIL: test_x (test_a.C.test_x)\n----------------------------------------------------------------------\n'
                 'Traceback (most recent call last):\n  File "t.py", line 3, in test_x\nAssertionError: 1 != 2\n\n'
                 '----------------------------------------------------------------------\nRan 2 tests in 0.001s\n\n'
                 'FAILED (failures=1)\n')
        x = comprobar.leer_unittest(texto, 1)
        self.assertEqual((x.total, x.fallidos, x.fallos), (2, 1, [('test_a.C.test_x', 'AssertionError: 1 != 2')]))

    # Las salidas de abajo son las de cada runner en un proyecto de prueba (sin colores).
    def test_vitest(self):
        texto = textwrap.dedent('''\
             FAIL  src/b.test.js > b falla
            AssertionError: expected 2 to be 3 // Object.is equality

             Test Files  1 failed | 1 passed (2)
                  Tests  1 failed | 2 passed (3)
            ''')
        x = comprobar.leer_vitest(texto, 1)
        self.assertEqual((x.total, x.fallidos, x.fallos),
                         (3, 1, [('src/b.test.js > b falla', 'AssertionError: expected 2 to be 3 // Object.is equality')]))
        self.assertEqual(comprobar.leer_vitest('No test files found, exiting with code 0\n', 0).nota,
                         'ningún test tocado por lo cambiado')

    def test_jest(self):
        texto = ('FAIL src/b.test.js\n  ● grupo › b falla\n\n    expect(received).toBe(expected) // Object.is equality\n\n'
                 'Tests:       1 failed, 2 passed, 3 total\n')
        x = comprobar.leer_jest(texto, 1)
        self.assertEqual((x.total, x.fallidos, x.fallos),
                         (3, 1, [('grupo › b falla', 'expect(received).toBe(expected) // Object.is equality')]))

    def test_playwright(self):
        texto = ('[3/3] tests\\b.spec.js:7:3 › grupo › b falla\n'
                 '  1) tests\\b.spec.js:7:3 › grupo › b falla ──────────────\n\n'
                 '    Error: expect(received).toBe(expected) // Object.is equality\n\n'
                 '  1 failed\n    tests\\b.spec.js:7:3 › grupo › b falla ──────\n  2 passed (571ms)\n')
        x = comprobar.leer_playwright(texto, 1)
        self.assertEqual((x.total, x.fallidos, x.fallos),
                         (3, 1, [('tests\\b.spec.js:7:3 › grupo › b falla',
                                  'Error: expect(received).toBe(expected) // Object.is equality')]))

    def test_claude_plugin_test(self):
        texto = ('tests\\a.test.ts:\n(pass) uno pasa [1.05ms]\n(fail) dos falla [0.31ms]\n'
                 '  AssertionError: expect(received).toBe()\n\n Expected: 3\n\n 1 pass\n 1 fail\n'
                 'Ran 2 tests across 1 file. [0.12s]\n')
        x = comprobar.leer_claude_test(texto, 1)
        self.assertEqual((x.total, x.fallidos, x.fallos),
                         (2, 1, [('dos falla', 'AssertionError: expect(received).toBe()')]))

    def test_claude_plugin_validate(self):
        datos = {'success': True, 'manifest': {'file': 'p/plugin.json', 'errors': [], 'warnings': []},
                 'contents': [{'file': 'p/hooks/hooks.json', 'errors': [], 'warnings': ['w']}],
                 'directory': {'findings': [{'code': 'ICON_MISSING'}]}}
        x = comprobar.leer_claude_validate(json.dumps(datos), 0)
        self.assertEqual((x.ok, x.nota), (True, '1 aviso, 1 aviso del directorio de plugins'))
        datos['success'] = False
        datos['manifest']['errors'] = [{'message': 'falta name'}]
        x = comprobar.leer_claude_validate(json.dumps(datos), 1)
        self.assertEqual((x.ok, x.fallos), (False, [('plugin.json', 'falta name')]))

    def test_ruff(self):
        x = comprobar.leer_ruff('a.py:1:8: F401 [*] `os` imported but unused\nFound 1 error.\n', 1)
        self.assertEqual(x.fallos, [('a.py:1:8', 'F401 [*] `os` imported but unused')])

    def test_tsc(self):
        x = comprobar.leer_tsc("src/a.ts(1,7): error TS2322: Type 'string' is not assignable to type 'number'.\n", 2)
        self.assertEqual(x.fallos, [('src/a.ts(1,7)', "TS2322: Type 'string' is not assignable to type 'number'.")])


    def test_documento(self):
        texto = ('Documento: a.html\n  ✕ desborde en móvil: tabla\n  ✕ contraste 3,1:1: p «x»\n'
                 '  · diagramas a 375 px, claro: figura 1: caja lejos\n2 error(es).\n')
        x = comprobar.leer_documento(texto, 1)
        self.assertEqual((x.ok, x.fallidos, x.fallos, x.nota), (
            False, 2, [('', 'desborde en móvil: tabla'), ('', 'contraste 3,1:1: p «x»')], 'con avisos, en el log'))
        x = comprobar.leer_documento('── 375 px, claro: 1 figura(s)\n  · captura: c.png\n  ✓ figura 1\nSin errores.\n', 0)
        self.assertEqual((x.ok, x.fallos, x.nota), (True, [], ''))  # una captura no es un aviso


DOC = '<!doctype html><html><head><style data-kit="x.css"></style></head><body><p>Hola</p></body></html>\n'
PAGINA_DIAGRAMA = ('<!doctype html><html><head><style>:root[data-theme="dark"]{}</style></head><body>'
                   '<figure class="diagrama d-gen" id="d"></figure></body></html>\n')
FALSO_COMPROBADOR = '''\
import sys
from pathlib import Path
texto = Path(sys.argv[1]).read_text(encoding='utf-8')
if 'roto' in texto:
    print('Documento: ' + sys.argv[1])
    print('  ✕ desborde en móvil: tabla')
    print('  ✕ contraste 2:1: p')
    sys.exit(1)
print('  · consola: aviso')
print('Sin errores.')
'''


class Documentos(Repo):
    """Los documentos de la SF y las páginas de diagramas cambiados, con los comprobadores de sus skills."""

    def setUp(self):
        super().setUp()
        self.escribir('docs/viejo.html', DOC)
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'doc')
        git(self.repo, 'checkout', '-q', 'develop')
        git(self.repo, 'merge', '-q', '--ff-only', 'feature/1-algo')
        git(self.repo, 'checkout', '-q', 'feature/1-algo')
        self.skills = self.base / 'skills'
        for script in (comprobar.COMPROBAR_DOCUMENTO, comprobar.COMPROBAR_DIAGRAMAS):
            p = self.skills / script
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(FALSO_COMPROBADOR, encoding='utf-8')
        self._skills = mock.patch.object(comprobar, 'carpeta_skills', return_value=self.skills)
        self._skills.start()
        self._sin_navegador = mock.patch.object(comprobar, 'capturar', return_value=self.tmp / 'captura-x.png')
        self._sin_navegador.start()

    def tearDown(self):
        self._sin_navegador.stop()
        self._skills.stop()
        super().tearDown()

    def test_solo_los_cambiados_tambien_con_todo(self):
        self.escribir('docs/nuevo.html', DOC)
        self.escribir('docs/_respaldo/nuevo_antes-x.html', DOC)
        self.escribir('diagramas/flujo.html', PAGINA_DIAGRAMA)
        self.escribir('web/index.html', '<html><body>sin kit</body></html>\n')
        for kw in ({}, {'todo': True}):
            sel, r = self.seleccion(**kw)
            docs = {n: e for n, e in sel.items() if n.startswith(('documento', 'diagramas'))}
            self.assertEqual(sorted(docs), ['diagramas diagramas/flujo.html', 'documento docs/nuevo.html'])
            self.assertTrue(all(e['corre'] for e in docs.values()))
            self.assertEqual(docs['documento docs/nuevo.html']['cubre'], ['docs/nuevo.html'])
        proyecto = comprobar.Proyecto(self.repo, todo=True)
        ctx = comprobar.Contexto(self.repo, proyecto, 'develop', True, False, 2, self.tmp)
        cs = {c.nombre: c for c in comprobar.detectar_documentos(ctx)}
        self.assertTrue(all(c.navegador for c in cs.values()))
        self.assertEqual(cs['diagramas diagramas/flujo.html'].orden[-2:], ['diagramas/flujo.html', '--oscuro'])
        self.assertTrue(cs['documento docs/nuevo.html'].orden[-2].endswith('comprobar_documento.py'))

    def test_el_resumen_con_sus_errores_bajo_su_ruta(self):
        self.escribir('docs/nuevo.html', DOC.replace('Hola', 'roto'))
        self.escribir('docs/otro.html', DOC)
        r = self.correr()
        self.assertEqual(r['codigo'], 1)
        i = r['lineas'].index(next(x for x in r['lineas'] if x.startswith('Falla: documentos')))
        self.assertEqual(r['lineas'][i + 1:i + 4], ['  docs/nuevo.html', '    desborde en móvil: tabla',
                                                    '    contraste 2:1: p'])
        self.escribir('docs/nuevo.html', DOC)
        r = self.correr()
        self.assertTrue(any(x.startswith('Comprobado: documentos, en 1 de 2 archivos, sin errores (con avisos, en el log)')
                            for x in r['lineas']), r['lineas'])

    def test_las_skills_de_la_copia_del_panel(self):
        self._skills.stop()
        try:
            copia = self.base / 'sf' / 'comprobar.py'
            copia.parent.mkdir()
            copia.write_text(f'# sf-plugin: {self.base}\n' + HERRAMIENTA.read_text(encoding='utf-8'), encoding='utf-8')
            spec = importlib.util.spec_from_file_location('comprobar_copia', copia)
            modulo = importlib.util.module_from_spec(spec)
            sys.modules['comprobar_copia'] = modulo
            spec.loader.exec_module(modulo)
            self.assertEqual(modulo.carpeta_skills(), self.skills)
            self.assertEqual(comprobar.carpeta_skills(), HERRAMIENTA.parents[1] / 'skills')  # la del plugin
        finally:
            sys.modules.pop('comprobar_copia', None)
            self._skills.start()


CAPTURAR = comprobar.capturar  # la de verdad, antes de los dobles


class Capturas(Documentos):
    """Una sola captura de lo cambiado, solo si toca un documento o un diagrama o un documento avisa (decisión 485)."""

    def setUp(self):
        super().setUp()
        self.capturas = []

        def falsa(ctx, que):
            self.capturas.append(que)
            return self.tmp / 'captura-x.png'
        self._capturar = mock.patch.object(comprobar, 'capturar', side_effect=falsa)
        self._capturar.start()
        # Un documento con su .md, una sección con id y un diagrama, ya en develop
        self.escribir('docs/guia.md', '# Guía\n\nIntro.\n\n## Uno | Primera parte {#uno}\n\nTexto uno.\n\n'
                                      '![](diagramas/a.diagrama)\n\n## Dos\n\nTexto dos.\n\n![](diagramas/b.diagrama)\n')
        self.escribir('docs/guia.html', DOC)
        self.escribir('docs/diagramas/a.diagrama', 'tipo: proceso\n')
        self.escribir('docs/diagramas/b.diagrama', 'tipo: proceso\n')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'guia')
        git(self.repo, 'checkout', '-q', 'develop')
        git(self.repo, 'merge', '-q', '--ff-only', 'feature/1-algo')
        git(self.repo, 'checkout', '-q', 'feature/1-algo')

    def tearDown(self):
        self._capturar.stop()
        super().tearDown()

    def captura(self, r):
        return [x for x in r['lineas'] if x.startswith('Captura:')]

    def test_solo_codigo_sin_captura(self):
        self.escribir('herramienta/otro.py', 'X = 2\n')
        r = self.correr()
        self.assertEqual((self.captura(r), self.capturas, r['captura']), ([], [], None))

    def test_la_seccion_cambiada_del_md(self):
        self.escribir('docs/guia.md', _leer(self.repo / 'docs/guia.md').replace('Texto dos.', 'Texto dos, otro.'))
        r = self.correr()
        self.assertEqual(len(self.capturas), 1)
        self.assertEqual((self.capturas[0].pagina, self.capturas[0].seccion, self.capturas[0].textos),
                         ('docs/guia.html', '', ['Dos']))
        self.assertEqual(self.captura(r), [f'Captura: {comprobar.ruta_visible(self.tmp / "captura-x.png")} '
                                           '(docs/guia.html, sección «Dos»)'])
        self.assertEqual(r['lineas'][-1][:4], 'Log:')  # la captura, justo antes del log
        self.escribir('docs/guia.md', _leer(self.repo / 'docs/guia.md').replace('Texto uno.', 'Texto 1.'))
        self.correr()
        self.assertEqual((self.capturas[1].seccion, self.capturas[1].textos), ('uno', ['Uno', 'Primera parte']))

    def test_la_figura_del_diagrama_cambiado(self):
        self.escribir('docs/diagramas/b.diagrama', 'tipo: estados\n')
        r = self.correr()
        self.assertEqual([(c.pagina, c.figura) for c in self.capturas], [('docs/guia.html', 1)])
        self.assertTrue(self.captura(r)[0].endswith('(docs/guia.html, figura 2)'))

    def test_un_diagrama_que_ningun_documento_muestra_sin_captura(self):
        self.escribir('suelto/c.diagrama', 'tipo: proceso\n')
        self.correr()
        self.assertEqual(self.capturas, [])

    def test_la_del_documento_que_avisa(self):
        self.escribir('docs/guia.md', _leer(self.repo / 'docs/guia.md').replace('Texto dos.', 'Otro.'))
        self.escribir('docs/aviso.html', DOC)
        ctx = comprobar.Contexto(self.repo, comprobar.Proyecto(self.repo), 'develop', False, False, 2, self.tmp)
        c = comprobar.Comprobacion('documento docs/aviso.html', 'documentos', [], '', ['docs/aviso.html'],
                                   'documento', archivo='docs/aviso.html')
        avisa = comprobar.Resultado(c, True, 1.0, None, 0, [], 'con avisos, en el log')
        self.assertEqual(comprobar.que_capturar(ctx, []).pagina, 'docs/guia.html')
        self.assertEqual(comprobar.que_capturar(ctx, [avisa]).pagina, 'docs/aviso.html')
        calla = comprobar.Resultado(c, True, 1.0, None, 0, [], '')
        self.assertEqual(comprobar.que_capturar(ctx, [calla]).pagina, 'docs/guia.html')

    def test_si_no_se_puede_lo_dice_y_no_falla(self):
        self._capturar.stop()
        with mock.patch.object(comprobar, 'capturar', side_effect=RuntimeError('no hay navegador\nmás')):
            self.escribir('docs/guia.html', DOC.replace('Hola', 'Adiós'))
            r = self.correr()
        self._capturar.start()
        self.assertEqual(self.captura(r), ['Captura: no se pudo (docs/guia.html): no hay navegador'])
        self.assertEqual(r['codigo'], 0)

    @unittest.skipUnless(importlib.util.find_spec('playwright'), 'sin Playwright')
    def test_de_verdad_una_imagen(self):
        self.escribir('docs/guia.html', DOC.replace('Hola', 'Adiós'))
        ctx = comprobar.Contexto(self.repo, comprobar.Proyecto(self.repo), 'develop', False, False, 2, self.tmp)
        with mock.patch.object(comprobar, 'capturar', CAPTURAR):
            linea, ruta = comprobar.captura_de_lo_cambiado(ctx, [])
        if ruta is None and 'no se pudo' in linea:
            self.skipTest(linea)
        self.assertTrue(Path(ruta).read_bytes().startswith(b'\x89PNG'), linea)


def _leer(ruta: Path) -> str:
    return ruta.read_text(encoding='utf-8')


class Orden(unittest.TestCase):
    def test_fuera_de_un_repositorio(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, '-X', 'utf8', str(HERRAMIENTA), '--repo', d],
                               capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 2)

    def test_la_ruta_del_log_sin_la_carpeta_del_usuario(self):
        ruta = Path.home() / 'AppData' / 'x.log'
        self.assertEqual(comprobar.ruta_visible(ruta), str(Path('~') / 'AppData' / 'x.log'))


if __name__ == '__main__':
    unittest.main()
