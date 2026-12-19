"""Tarea 524: una página abierta con sf_proxy desde la carpeta de un subagente (su worktree) sigue conectada cuando el
cierre de la tarea, con cola.py de verdad, hace el squash en develop y quita esa carpeta. Todo sobre un repositorio
temporal con su propia cola: nunca la de este repositorio.

python -I -X utf8 -m unittest plugins/sf/tests/test_cierre_pagina.py
"""
import contextlib
import http.client
import importlib.util
import io
import json
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / 'tools'


def _cargar(nombre):
    spec = importlib.util.spec_from_file_location(nombre, TOOLS / f'{nombre}.py')
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


cola = _cargar('cola')
sp = _cargar('sf_proxy')

DOC = 'sf/informes/Informe.html'
PAGINA = '<!doctype html><html><head><meta charset="utf-8"><title>Informe</title></head><body>Hola</body></html>'


def git(carpeta, *args):
    r = subprocess.run(['git', '-C', str(carpeta), *args], capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, f'git {" ".join(args)}: {r.stderr}'
    return r.stdout.strip()


def con(texto):
    return PAGINA.replace('Hola', texto)


class Reloj:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class CierreConPaginaAbierta(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        base = Path(self.tmp.name).resolve()
        self.repo = base / 'proyecto'
        (self.repo / 'sf' / 'informes').mkdir(parents=True)
        (self.repo / '.sf').mkdir()
        git(self.repo, 'init', '-q', '-b', 'develop')
        for k, v in (('user.name', 'Prueba'), ('user.email', 'prueba@example.com'), ('core.autocrlf', 'false'),
                     ('commit.gpgsign', 'false'), ('core.hooksPath', '.sin-hooks')):
            git(self.repo, 'config', k, v)
        (self.repo / '.gitignore').write_text('.sf/\n', encoding='utf-8')
        (self.repo / 'sf' / 'informes' / 'estilo.css').write_text('a', encoding='utf-8')
        (self.repo / '.sf' / 'peticiones.json').write_text('{"ultimo": 10, "peticiones": []}\n', encoding='utf-8')
        (self.repo / DOC).write_text(con('v1'), encoding='utf-8')
        git(self.repo, 'add', '.')
        git(self.repo, 'commit', '-q', '-m', 'Inicio')
        # La tarea 11, con su rama activa en la carpeta principal y un subagente en su worktree.
        self.orden('crear', 'Tarea', '--en-curso', '--descripcion', 'Probar.')
        self.orden('rama', '11', 'tarea')
        self.wt = base / 'proyecto-wt-11'
        git(self.repo, 'worktree', 'add', '-q', '-b', 'sub-11', str(self.wt), 'feature/11-tarea')
        git(self.wt, 'config', 'core.hooksPath', '.sin-hooks')
        self.orden('subagente', '11', '--worktree', self.wt.as_posix(), '--rama', 'sub-11')
        self.doc, self.otro = self.repo / DOC, self.wt / DOC
        # El servidor real, con su reloj controlado.
        self.lineas, self.reloj = [], Reloj()
        self.srv = sp.Servidor(0, lambda x: self.lineas.append(x), sp.Registro(None, None), self.reloj)
        threading.Thread(target=self.srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
        self.origen = f'http://127.0.0.1:{self.srv.puerto}'

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    # ---- cola.py ----
    def orden(self, *args, ok=True):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            cola.main(['--raiz', str(self.repo), '--json', *args])
        r = json.loads(salida.getvalue())
        self.assertEqual(r['ok'], ok, r['mensaje'])
        return r['mensaje']

    def tarea_lista(self, regenerar='v2'):
        """El subagente regenera el documento y lo registra; el principal lo trae a la rama de la tarea y la deja lista."""
        if regenerar:
            self.otro.write_text(con(regenerar), encoding='utf-8')
            git(self.wt, 'commit', '-qam', 'Documento')
            git(self.repo, 'merge', '-q', '--ff-only', 'sub-11')
        self.orden('listo', '11', '--prueba', 'mirar el informe')

    # ---- sf_proxy ----
    def pedir(self, metodo, camino, cuerpo=None, cabeceras=None):
        c = http.client.HTTPConnection('127.0.0.1', self.srv.puerto, timeout=5)
        datos = cuerpo.encode('utf-8') if isinstance(cuerpo, str) else cuerpo
        c.request(metodo, camino, body=datos, headers={'Host': f'127.0.0.1:{self.srv.puerto}', **(cabeceras or {})})
        r = c.getresponse()
        texto = r.read()
        c.close()
        return r.status, texto

    def mod(self, orden, datos):
        st, t = self.pedir('POST', f'/_mod/{orden}', json.dumps(datos), {'X-SF-Clave': self.srv.clave})
        return st, json.loads(t)

    def abrir(self, archivo):
        st, r = self.mod('registrar', {'archivo': str(archivo), 'nombre': DOC})
        self.assertEqual(st, 200, r)
        return r

    def estado(self, r):
        self.reloj.t += 2
        st, t = self.pedir('GET', '/sf/estado', cabeceras={'X-SF-Token': r['token']})
        self.assertEqual(st, 200, t)
        return json.loads(t)

    def ve(self, r):
        st, t = self.pedir('GET', r['url'][len(self.origen):])
        return st, t.decode('utf-8')

    def cuerpo(self, r):
        self.estado(r)
        st, t = self.ve(r)
        self.assertEqual(st, 200)
        return t.split('<body>')[1].split('</body>')[0]

    def comenta(self, r, n):
        st, t = self.pedir('POST', '/api/respuestas', '{"a": 1}', {
            'X-SF-Token': r['token'], 'X-SF-N': str(n), 'Origin': self.origen, 'Content-Type': 'application/json'})
        return st

    def pagina(self, r):
        return self.srv.estado.pagina(r['token'])

    # ---- los casos ----
    def comprobar_conectada(self, r, esperado, n):
        self.assertEqual(self.cuerpo(r), esperado)
        self.assertEqual(self.pagina(r).archivo, self.doc)
        self.assertEqual(self.comenta(r, n), 202)  # un comentario después del cierre llega
        # El aviso de vuelta, por la ruta vieja (la del worktree borrado) y por la nueva.
        for i, ruta in enumerate((self.otro, self.doc), 1):
            self.assertEqual(self.mod('aviso', {'texto': f'Hecho {i}', 'archivo': ruta.as_posix(), 'para': 'comentario',
                                                'ref': 'c1'}), (200, {'paginas': 1}))
        self.assertEqual([a['texto'] for a in self.estado(r)['avisos']], ['Hecho 1', 'Hecho 2'])

    def test_cerrar_deja_la_pagina_conectada_en_develop(self):
        r = self.abrir(self.otro)
        self.assertEqual(self.comenta(r, 1), 202)           # antes del cierre
        self.otro.write_text(con('v2'), encoding='utf-8')   # el subagente regenera el documento
        self.assertEqual(self.cuerpo(r), 'v2')
        git(self.wt, 'commit', '-qam', 'Documento')
        git(self.repo, 'merge', '-q', '--ff-only', 'sub-11')
        self.orden('listo', '11', '--prueba', 'mirar')
        antes = self.estado(r)['version']
        mensaje = self.orden('cerrar', '11')
        self.assertIn('Cerrada la 11 en develop', mensaje)
        self.assertFalse(self.wt.exists(), mensaje)          # Windows ha dejado quitarlo con sf_proxy en marcha
        self.assertEqual(git(self.repo, 'branch', '--show-current'), 'develop')
        self.comprobar_conectada(r, 'v2', 2)
        self.assertNotEqual(self.estado(r)['version'], '')
        self.assertTrue(antes)

    def test_a_observacion_tambien(self):
        r = self.abrir(self.otro)
        self.tarea_lista('v2')
        self.estado(r)
        mensaje = self.orden('a-observacion', '11')
        self.assertIn('en observación', mensaje)
        self.assertFalse(self.wt.exists(), mensaje)
        self.comprobar_conectada(r, 'v2', 1)

    def test_pagina_en_segundo_plano_sin_consultar_durante_el_cierre(self):
        r = self.abrir(self.otro)
        self.tarea_lista('v2')
        self.orden('cerrar', '11')
        self.reloj.t += 3600  # la pestaña no ha consultado en horas
        self.comprobar_conectada(r, 'v2', 1)

    def test_descartar_sin_el_documento_en_develop_lo_dice(self):
        nuevo_wt = self.wt / 'sf' / 'informes' / 'Nuevo.html'
        nuevo_wt.write_text(con('solo en la tarea'), encoding='utf-8')
        git(self.wt, 'add', '-A')
        git(self.wt, 'commit', '-qm', 'Nuevo')
        nombre = 'sf/informes/Nuevo.html'
        st, r = self.mod('registrar', {'archivo': str(nuevo_wt), 'nombre': nombre})
        self.assertEqual(st, 200, r)
        self.orden('descartar', '11')
        self.assertFalse(self.wt.exists())
        e = self.estado(r)
        self.assertTrue(e.get('sinDocumento'), e)            # la página puede decirlo, no queda muda
        st, texto = self.ve(r)
        self.assertEqual(st, 404)
        self.assertIn('ya no está', texto)
        self.assertEqual(self.comenta(r, 1), 202)            # y la conexión sigue viva: no hay otro token
        # Si el documento sí existe en develop, descartar la tarea también la deja en la versión de develop.

    def test_descartar_con_el_documento_en_develop_pasa_a_su_version(self):
        r = self.abrir(self.otro)
        self.otro.write_text(con('v2 sin cerrar'), encoding='utf-8')
        git(self.wt, 'commit', '-qam', 'Documento')
        self.assertEqual(self.cuerpo(r), 'v2 sin cerrar')
        self.orden('descartar', '11')
        self.assertFalse(self.wt.exists())
        self.comprobar_conectada(r, 'v1', 1)

    def test_si_windows_no_deja_quitar_la_carpeta_la_pagina_sigue_donde_estaba(self):
        r = self.abrir(self.otro)
        self.tarea_lista('v2')
        # Con la carpeta del subagente en uso, el cierre la deja con un aviso y no pierde nada.
        with open(self.otro.parent / 'abierto.tmp', 'w', encoding='utf-8') as f:
            f.write('x')
            mensaje = self.orden('cerrar', '11')
        if self.wt.exists():
            self.assertIn('Aviso', mensaje)
            self.assertEqual(self.cuerpo(r), 'v2')
        else:
            self.assertEqual(self.cuerpo(r), 'v2')
        self.assertEqual(self.comenta(r, 1), 202)


class AvisoEnElNavegador(unittest.TestCase):
    """El aviso «Este documento ya no existe» en un Chrome de verdad, contra un sf_proxy de prueba (nunca el de la sesión):
    sale una sola vez, no por un hueco de una pregunta, y al volver el documento la página se pone al día."""
    TEXTO = 'ya no existe en el proyecto'

    def setUp(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('sin Playwright')
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)
        self.nav = None
        for canal in ('chrome', 'msedge', None):
            try:
                self.nav = self.pw.chromium.launch(channel=canal) if canal else self.pw.chromium.launch()
                break
            except Exception:  # noqa: BLE001 — se prueba el siguiente
                continue
        if not self.nav:
            self.skipTest('sin navegador')
        self.addCleanup(self.nav.close)
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.html = Path(self.tmp.name).resolve() / 'Informe.html'
        self.html.write_text(self.documento('v1'), encoding='utf-8')
        self.srv = sp.Servidor(0, lambda x: None, sp.Registro(None, None))
        threading.Thread(target=self.srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    @staticmethod
    def documento(texto):
        return ('<!doctype html><html data-herramientas="buscador notas"><head><meta charset="utf-8"><title>Informe</title>'
                '<style data-kit="tools/kit_documentos/herramientas.css">.x{}</style></head><body><main><section id="s1"><h2>Uno</h2>'
                f'<p>{texto}</p></section></main>'
                '<script data-kit="tools/kit_documentos/herramientas.js">var s = 1;</script></body></html>')

    def abrir(self):
        c = http.client.HTTPConnection('127.0.0.1', self.srv.puerto, timeout=5)
        c.request('POST', '/_mod/registrar', json.dumps({'archivo': str(self.html), 'nombre': 'Informe.html', 'titulo': 'Informe'}),
                  {'Host': f'127.0.0.1:{self.srv.puerto}', 'X-SF-Clave': self.srv.clave})
        r = json.loads(c.getresponse().read())
        c.close()
        p = self.nav.new_page()
        self.addCleanup(p.close)
        p.add_init_script("window.__avisos = 0; new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => "
                          f"{{ if (n.classList && n.classList.contains('sf-toast') && n.textContent.includes('{self.TEXTO}')) window.__avisos++; }}))).observe(document, "
                          "{ childList: true, subtree: true });")
        p.goto(r['url'])
        p.wait_for_function("window.SF && document.querySelector('script[data-kit$=\"actualizar.js\"]')")
        return p

    def avisos(self, p):
        return p.evaluate('window.__avisos')

    def test_una_vez_sin_hueco_y_se_pone_al_dia_al_volver(self):
        p = self.abrir()
        # Un hueco de una sola pregunta (el archivo se reescribe un instante): no avisa.
        huecos = [1]

        def estado(ruta):
            r = ruta.fetch()
            if huecos and huecos.pop():
                datos = json.loads(r.text())
                datos.update(version='', sinDocumento=True)
                return ruta.fulfill(response=r, body=json.dumps(datos))
            ruta.fulfill(response=r)
        p.route('**/sf/estado', estado)
        p.wait_for_function('true', timeout=100)
        p.wait_for_timeout(5000)
        self.assertEqual(self.avisos(p), 0)
        p.unroute('**/sf/estado')
        # El documento desaparece de verdad: avisa, y una sola vez.
        self.html.unlink()
        p.wait_for_function(f"window.__avisos >= 1", timeout=15000)
        p.wait_for_timeout(5000)
        self.assertEqual(self.avisos(p), 1)
        # Vuelve, con otra versión: la página la ofrece o se pone al día.
        self.html.write_text(self.documento('v2 nuevo'), encoding='utf-8')
        p.wait_for_function("document.body.textContent.includes('v2 nuevo') || document.querySelector('.sf-toast-si, .sf-recargar-marca:not([hidden])')",
                            timeout=20000)


if __name__ == '__main__':
    unittest.main()
