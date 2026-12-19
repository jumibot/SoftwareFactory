"""Pruebas de tools/procedencia.py: de qué carpeta, rama y tarea es la pantalla de una aplicación en marcha, y a qué dirección
va su API (tarea 577, decisión 599). Un servidor hace de Vite: da el package.json de su carpeta con el ETag de Vite (tamaño
y fecha). Las carpetas de trabajo son de git, de verdad.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_procedencia.py"
"""
import functools
import http.client
import http.server
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_sf_proxy import git, sp  # noqa: E402

import procedencia as pr  # noqa: E402  (sf_proxy ya ha puesto tools/ en la ruta)


class DeVite(http.server.SimpleHTTPRequestHandler):
    """Lo que hace Vite: lo estático de su raíz con ETag W/"tamaño-fecha en ms"; lo demás, el index. Con `base`, un 404."""
    base = '/'

    def log_message(self, *_):
        pass

    def do_GET(self):
        self.server.vistas.append(self.path)
        if not self.path.startswith(self.base):
            cuerpo = f'The server is configured with a public base URL of {self.base} - did you mean to visit {self.base}x instead?'.encode()
            archivo = Path('x.txt')
            self.send_response(404)
        else:
            archivo = Path(self.directory) / self.path[len(self.base):]
            if archivo.is_file():
                st = archivo.stat()
                cuerpo = archivo.read_bytes()
                self.send_response(200)
                self.send_header('ETag', f'W/"{st.st_size}-{round(st.st_mtime_ns / 1e6)}"')
            else:
                archivo = Path(self.directory) / 'index.html'
                cuerpo = archivo.read_bytes() if archivo.is_file() else b'<!doctype html><html><head></head><body>App</body></html>'
                self.send_response(200)
                self.send_header('ETag', 'W/"d8-G7tscchbvnQi6tYCDFYHpdL9PSk"')
        self.send_header('Content-Type', self.guess_type(str(archivo)))
        self.send_header('Content-Length', str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)


def servir(prueba, carpeta, base='/'):
    clase = type('DeViteConBase', (DeVite,), {'base': base})
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(clase, directory=str(carpeta)))
    s.vistas = []
    threading.Thread(target=s.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
    prueba.addCleanup(lambda: (s.shutdown(), s.server_close()))
    return s, f'http://127.0.0.1:{s.server_address[1]}'


def proyecto(raiz: Path, config: str = "export default { server: { proxy: { '/api': 'http://localhost:8000' } } }\n"):
    """Un repositorio con la aplicación en web/, en develop, y la carpeta de trabajo de la tarea 12 en sub-12."""
    principal, tarea = raiz / 'demo', raiz / 'demo-wt-12'
    (principal / 'web').mkdir(parents=True)
    (principal / 'web' / 'package.json').write_text('{"name": "demo"}\n', encoding='utf-8')
    (principal / 'web' / 'vite.config.ts').write_text(config, encoding='utf-8')
    git(principal, 'init', '-q', '-b', 'develop')
    git(principal, 'add', '-A')
    git(principal, 'commit', '-q', '-m', 'inicio')
    git(principal, 'worktree', 'add', '-q', '-b', 'sub-12', str(tarea))
    for i, carpeta in enumerate((principal, tarea)):  # fechas distintas, como en dos carpetas hechas en momentos distintos
        os.utime(carpeta / 'web' / 'package.json', ns=(10**18, (1_700_000_000_123 + i * 5000) * 10**6))
    return principal, tarea


class ConCarpeta(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name).resolve()


class LaPantalla(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.principal, self.tarea = proyecto(self.raiz)

    def mirar(self, destino, antes=None):
        return pr.procedencia(destino, sp.carpetas_de(sp.carpeta_git(self.principal)[1]), antes)

    def test_la_carpeta_la_rama_y_la_tarea_de_la_que_sirve_y_no_de_otra(self):
        _, d = servir(self, self.tarea / 'web')
        o, _ = self.mirar(d)
        self.assertEqual(o['pantalla'], {'carpeta': 'demo-wt-12/web', 'rama': 'sub-12', 'commit': '', 'tarea': 12, 'git': True})
        self.assertEqual(o['api']['destinos'][0]['direccion'], 'http://localhost:8000')
        self.assertNotIn(str(self.raiz), json.dumps(o))
        self.assertNotIn(self.raiz.as_posix(), json.dumps(o))
        _, d = servir(self, self.principal / 'web')
        o, _ = self.mirar(d)
        self.assertEqual((o['pantalla']['rama'], o['pantalla']['tarea']), ('develop', None))

    def test_al_cambiar_de_rama_se_pone_al_dia_y_sin_rama_da_el_commit(self):
        _, d = servir(self, self.tarea / 'web')
        _, antes = self.mirar(d)
        git(self.tarea, 'checkout', '-q', '-b', 'feature/34-otra-cosa')
        o, antes = self.mirar(d, antes)
        self.assertEqual((o['pantalla']['rama'], o['pantalla']['tarea']), ('feature/34-otra-cosa', 34))
        git(self.tarea, 'checkout', '-q', '--detach')
        o, _ = self.mirar(d, antes)
        self.assertEqual((o['pantalla']['rama'], len(o['pantalla']['commit'])), ('', 7))

    def test_si_vite_se_arranca_desde_otra_carpeta_en_el_mismo_puerto_lo_ve(self):
        _, d = servir(self, self.tarea / 'web')
        _, antes = self.mirar(d)
        _, otro = servir(self, self.principal / 'web')
        self.assertEqual(self.mirar(otro, antes)[0]['pantalla']['rama'], 'develop')

    def test_con_base_la_pregunta_bajo_ella(self):
        s, d = servir(self, self.tarea / 'web', '/app/')
        self.assertEqual(self.mirar(d)[0]['pantalla']['tarea'], 12)
        self.assertEqual(s.vistas, ['/package.json', '/app/package.json'])

    def test_lo_que_no_se_sabe_se_dice(self):
        fuera = self.raiz / 'ajena'
        fuera.mkdir()
        self.assertIn('no la sirve Vite', self.mirar(servir(self, fuera)[1])[0]['pantalla']['motivo'])
        (fuera / 'package.json').write_text('{"name": "demo"}\n', encoding='utf-8')   # lo mismo, escrito en otro momento
        o, antes = self.mirar(servir(self, fuera)[1])
        self.assertIn('ninguna carpeta', o['pantalla']['motivo'])
        self.assertEqual(antes[0], 'sin')   # no vuelve a buscar enseguida
        self.assertTrue(o['api']['motivo'])
        s = http.server.HTTPServer(('127.0.0.1', 0), DeVite)
        puerto = s.server_address[1]
        s.server_close()
        self.assertIn('no responde', self.mirar(f'http://127.0.0.1:{puerto}')[0]['pantalla']['motivo'])

    def test_con_dos_carpetas_iguales_no_elige(self):
        st = (self.principal / 'web' / 'package.json').stat()
        os.utime(self.tarea / 'web' / 'package.json', ns=(st.st_atime_ns, st.st_mtime_ns))
        self.assertIn('varias', self.mirar(servir(self, self.tarea / 'web')[1])[0]['pantalla']['motivo'])

    def test_un_proyecto_sin_git_dice_su_carpeta(self):
        suelta = self.raiz / 'suelta'
        suelta.mkdir()
        (suelta / 'package.json').write_text('{}', encoding='utf-8')
        o, _ = pr.procedencia(servir(self, suelta)[1], [(suelta, None)])
        self.assertEqual((o['pantalla']['carpeta'], o['pantalla']['rama'], o['pantalla']['git']), ('suelta', '', False))

    def test_la_tarea_solo_de_los_nombres_de_rama_de_la_sf(self):
        for rama, tarea in (('sub-12', 12), ('sub-12-web', 12), ('feature/7-x', 7), ('feature/7', 7), ('develop', None),
                            ('feature/2fa', None), ('release-12', None), ('sub-x', None)):
            self.assertEqual(pr.tarea_de(rama), tarea, rama)


class LaApi(ConCarpeta):
    def api(self, config, nombre='vite.config.ts', **archivos):
        for viejo in self.raiz.iterdir():
            viejo.unlink()
        (self.raiz / 'package.json').write_text('{}', encoding='utf-8')
        (self.raiz / nombre).write_text(config, encoding='utf-8')
        for n, texto in archivos.items():
            (self.raiz / n.replace('_', '.')).write_text(texto, encoding='utf-8')
        return pr.api_de(self.raiz)

    def direcciones(self, *args, **mas):
        a = self.api(*args, **mas)
        return [(d['rutas'], d['direccion'], d['local'], d['variables']) for d in a['destinos']] or a['motivo']

    def test_textos_literales_con_comentarios_y_lo_demas_de_una_configuracion(self):
        a = self.direcciones("""
            import { defineConfig } from 'vite'  // server: { proxy: { '/no': 'http://no' } }
            const re = /[/'"{]/g
            export default defineConfig({
              plugins: [react(), { name: 'x', configureServer(server: ViteDevServer) { server.middlewares.use(() => {}) } }],
              test: { server: { deps: { inline: ['x'] } } },
              /* proxy: {} */
              server: { port: 5173, proxy: {
                '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true, rewrite: (p) => p.replace(/^\\/api/, '') },
                '/ws': { target: `ws://[::1]:8000`, ws: true },
                '/media': 'https://usuario:clave@datos.example:8443/ruta?clave=x' } },
            })""")
        self.assertEqual(a, [(['/api'], 'http://127.0.0.1:8000', True, []), (['/ws'], 'ws://[::1]:8000', True, []),
                             (['/media'], 'https://datos.example:8443', False, [])])

    ENTORNO = """
        export default defineConfig(({ mode }) => {
          const env = loadEnv(mode, process.cwd(), 'VITE_');
          const destino = env.VITE_API || 'http://127.0.0.1:8000'
          const puerto = 9000
          return { server: { proxy: { '/api': { target: destino }, '/v2': `http://localhost:${puerto}` } } }
        })"""

    def test_una_variable_se_busca_en_los_env_y_se_nombra(self):
        self.assertEqual(self.direcciones(self.ENTORNO), [(['/api'], 'http://127.0.0.1:8000', True, ['VITE_API']),
                                                          (['/v2'], 'http://localhost:9000', True, [])])
        a = self.direcciones(self.ENTORNO, _env='VITE_API=http://localhost:1\nSECRETO=abc\n', _env_local='VITE_API="http://192.0.2.7:8000" # la otra\n')
        self.assertEqual(a[0], (['/api'], 'http://192.0.2.7:8000', False, ['VITE_API']))

    def test_process_env_no_toma_los_env_y_sin_valor_no_se_sabe(self):
        c = "export default { server: { proxy: { '/api': process.env.API_URL ?? 'http://localhost:3000' } } }"
        self.assertEqual(self.direcciones(c, _env='API_URL=http://192.0.2.7\n'), [(['/api'], 'http://localhost:3000', True, ['API_URL'])])
        a = self.api("export default { server: { proxy: { '/api': { target: process.env.API_URL } } } }")
        self.assertIsNone(a['destinos'][0]['direccion'])
        self.assertIn('API_URL', a['destinos'][0]['motivo'])

    def test_lo_que_no_se_lee_con_seguridad_no_se_afirma(self):
        for c in ("export default { server: { proxy: { '/api': calcular() } } }",
                  "let d = 'http://localhost:1'\nexport default { server: { proxy: { '/api': d } } }",
                  "export default { server: { proxy: { '/api': si ? 'http://localhost:1' : 'http://localhost:2' } } }",
                  "export default { server: { proxy: { '/api': { ...base } } } }"):
            self.assertIsNone((self.api(c)['destinos'] or [{'direccion': None}])[0]['direccion'], c)
        for c in ("export default mergeConfig(base, { server: { proxy: { '/api': 'http://localhost:1' } } })",
                  "export default { ...base, server: { proxy: { '/api': 'http://localhost:1' } } }",
                  "export default { ...base }", "import { proxy } from './p'\nexport default { server: { proxy } }",
                  "export default dev ? { server: { proxy: {} } } : { server: {} }",
                  "export default ({ mode }) => { if (mode === 'x') { return {} } return { server: { proxy: { '/api': 'http://localhost:1' } } } }",
                  "const c = { server: { port: 1 } }\nc.server.proxy = {}\nexport default c",
                  "export default { server: { proxy: { '/api': 'http://localhost:1' }", "export default { a: 'sin cerrar }", "'"):
            a = self.api(c)
            self.assertEqual((a['destinos'], bool(a['motivo'])), ([], True), c)

    def test_sin_proxy_sin_configuracion_y_con_otra(self):
        self.assertEqual(self.api("export default { server: { port: 1 } }"), {'archivo': 'vite.config.ts', 'destinos': [], 'motivo': ''})
        self.assertEqual(self.api('x', nombre='otro.txt'), {'archivo': '', 'destinos': [], 'motivo': ''})
        a = self.api("export default {}", package_json='{"scripts": {"dev": "vite --config otra.ts"}}')
        self.assertIn('--config', a['motivo'])

    def test_una_const_aparte_y_el_archivo_que_usa_vite(self):
        c = "const proxy = { '/api': 'http://localhost:1' } as const\nconst server = { proxy }\nexport default { server }"
        self.assertEqual(self.direcciones(c), [(['/api'], 'http://localhost:1', True, [])])
        a = self.api("export default { server: { proxy: { '/a': 'http://localhost:1' } } }", **{'vite_config_js': "export default {}"})
        self.assertEqual((a['archivo'], a['destinos']), ('vite.config.js', []))


class PorSfProxy(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.principal, self.tarea = proyecto(self.raiz)
        self.srv = sp.Servidor(0, lambda x: None, sp.Registro(None, str(self.principal)))
        threading.Thread(target=self.srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
        self.addCleanup(lambda: (self.srv.shutdown(), self.srv.server_close()))
        self.vite, d = servir(self, self.tarea / 'web')
        self.token = self.srv.estado.registrar_aplicacion(d, 'Demo', d)[0].token

    def pedir(self, metodo='GET', **cabeceras):
        c = http.client.HTTPConnection('127.0.0.1', self.srv.puerto, timeout=5)
        c.request(metodo, '/sf/procedencia', headers={k.replace('_', '-'): v for k, v in cabeceras.items()})
        r = c.getresponse()
        cuerpo = json.loads(r.read())
        c.close()
        return r.status, cuerpo, r

    def test_solo_con_el_token_de_la_aplicacion_y_nunca_llega_a_ella(self):
        st, o, r = self.pedir(X_SF_Token=self.token)
        self.assertEqual((st, o['pantalla']['tarea']), (200, 12))
        self.assertIsNone(r.getheader('Access-Control-Allow-Origin'))
        for cabeceras in ({}, {'X_SF_Token': 'otro'}):
            st, o, _ = self.pedir(**cabeceras)
            self.assertEqual((st, 'pantalla' in o), (401, False))
        self.assertEqual(self.pedir(X_SF_Token=self.token, Origin='https://ajena.example')[0], 403)
        self.assertEqual(self.pedir(X_SF_Token=self.token, Sec_Fetch_Site='cross-site')[0], 403)
        self.assertEqual(self.pedir(X_SF_Token=self.token, Host='192.0.2.7')[0], 403)
        self.assertEqual(self.pedir('POST', X_SF_Token=self.token)[0], 405)
        self.assertEqual(set(self.vite.vistas), {'/package.json'})

    def test_el_proyecto_puede_ser_una_subcarpeta_del_repositorio(self):
        self.srv.registro.proyecto = str(self.principal / 'web')
        self.assertEqual(self.pedir(X_SF_Token=self.token)[1]['pantalla']['rama'], 'sub-12')

    def test_un_documento_no_la_tiene(self):
        html = self.principal / 'web' / 'index.html'
        html.write_text('<title>x</title>', encoding='utf-8')
        p, _ = self.srv.estado.registrar(html, html.parent, 'x', 'x')
        self.assertEqual(self.pedir(X_SF_Token=p.token)[0], 404)


if __name__ == '__main__':
    unittest.main()
