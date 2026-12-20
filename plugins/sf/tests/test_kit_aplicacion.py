"""Pruebas del kit de comentarios para una aplicación en marcha (tools/kit_aplicacion/kit.js, tarea 558; informe «Comentar
una aplicación web en marcha»): una aplicación React mínima (tests/aplicacion_react, React 18 en desarrollo) con el kit dentro,
con el kit que sf_proxy de verdad le mete (tarea 557: /__sf/kit.js = window.SF + comentarios.js + kit_aplicacion/kit.js). En Chromium: la ventanita en un shadow DOM, el modo señalar (Ctrl+Mayús+clic, Alt+↑), las pistas del
elemento con el componente y su archivo, el envío numerado, el borrador y el reintento al reconectar.

React se baja una vez de npm (npm pack react@18.3.1 react-dom@18.3.1) a una carpeta temporal; sin npm o sin red, se salta.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_kit_aplicacion.py"
"""
import base64
import functools
import http.server
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from test_procedencia import proyecto, servir
from test_respuestas import PLUGIN, Navegador, sp

import entrada_movil as em  # (sf_proxy ya ha puesto tools/ en la ruta)

KIT = PLUGIN / 'tools' / 'kit_aplicacion' / 'kit.js'
APP = Path(__file__).resolve().parent / 'aplicacion_react'
CACHE = Path(tempfile.gettempdir()) / 'sf-test-react-18.3.1'


def react():
    """Los dos UMD de desarrollo de React 18 (de npm, una vez), o None."""
    nombres = {'react.development.js': 'react', 'react-dom.development.js': 'react-dom'}
    if all((CACHE / n).is_file() for n in nombres):
        return CACHE
    npm = shutil.which('npm')
    if not npm:
        return None
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            subprocess.run([npm, 'pack', 'react@18.3.1', 'react-dom@18.3.1', '--silent'], cwd=t, check=True, capture_output=True, timeout=120)
            CACHE.mkdir(exist_ok=True)
            for nombre, paquete in nombres.items():
                tgz = next(Path(t).glob(paquete + '-18.3.1.tgz'))
                with tarfile.open(tgz) as z:
                    (CACHE / nombre).write_bytes(z.extractfile('package/umd/' + nombre).read())
    except (OSError, subprocess.SubprocessError, StopIteration, KeyError):
        return None
    return CACHE


class Silencioso(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


class Aplicacion(Navegador):
    """La aplicación React la sirve un servidor local cualquiera (como Vite) y sf_proxy de verdad la reenvía en la raíz de su
    puerto metiéndole el kit (tarea 557)."""

    @classmethod
    def setUpClass(cls):
        cls.react = react()
        if not cls.react:
            raise unittest.SkipTest('sin npm o sin red para bajar React')
        super().setUpClass()

    def setUp(self):
        super().setUp()
        self.web = self.raiz / 'web'
        self.web.mkdir()
        for n in ('index.html', 'app.js'):
            shutil.copy(APP / n, self.web / n)
        for n in ('react.development.js', 'react-dom.development.js'):
            shutil.copy(self.react / n, self.web / n)
        self.app = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Silencioso, directory=str(self.web)))
        threading.Thread(target=self.app.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
        self.addCleanup(lambda: (self.app.shutdown(), self.app.server_close()))
        self.direccion = f'http://127.0.0.1:{self.app.server_address[1]}'
        self.errores = []

    def abrir_app(self, contexto=None):
        p, _ = self.srv.estado.registrar_aplicacion(self.direccion, 'Clínica de prueba', self.direccion)
        pagina = (contexto or self.ctx).new_page()
        pagina.on('pageerror', lambda e: self.errores.append(str(e)))
        pagina.goto(self.srv.origen + '/')
        pagina.wait_for_selector('[data-testid=guardar]')
        pagina.wait_for_function('window.sfAplicacion && window.sfAplicacion.conectada === true')
        return pagina, p

    def senalar_guardar(self, p):
        p.locator('[data-testid=guardar]').click(modifiers=['Control', 'Shift'])
        p.wait_for_function('window.sfAplicacion.elegido')

    def peticiones(self):
        return [x for x in self.lineas if x.get('tipo') == 'peticion']

    def esperar(self, condicion, segundos=10):
        fin = time.time() + segundos
        while time.time() < fin:
            if condicion():
                return True
            time.sleep(0.1)
        return False


class Ventanita(Aplicacion):
    def test_vive_en_un_shadow_dom_y_los_estilos_de_la_aplicacion_no_la_tocan(self):
        p, _ = self.abrir_app()
        self.assertEqual(p.evaluate("document.getElementById('sf-kit-aplicacion').shadowRoot.mode"), 'open')
        fondo = p.evaluate("getComputedStyle(document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.lanzador')).backgroundColor")
        self.assertEqual(fondo, 'rgb(28, 28, 36)')   # la aplicación pinta todos sus botones de verde con !important
        self.assertEqual(p.evaluate("getComputedStyle(document.querySelector('[data-testid=guardar]')).backgroundColor"), 'rgb(0, 255, 0)')
        self.assertIsNone(p.evaluate("document.querySelector('.lanzador')"))   # nada del kit en el DOM de la aplicación
        self.assertEqual(self.errores, [])

    def test_el_boton_abre_la_lista_vacia_y_se_cierra(self):
        p, _ = self.abrir_app()
        p.locator('.lanzador').click()
        self.assertTrue(p.locator('.panel').is_visible())
        self.assertTrue(p.locator('.vacio').is_visible())
        p.locator('.cerrar').click()
        self.assertFalse(p.locator('.panel').is_visible())


class Senalar(Aplicacion):
    def test_ctrl_mayus_clic_elige_el_elemento_sin_que_la_aplicacion_lo_reciba(self):
        p, _ = self.abrir_app()
        self.senalar_guardar(p)
        self.assertEqual(p.evaluate('window.__pulsaciones'), 0)   # el clic no llegó al botón
        self.assertTrue(p.locator('.form').is_visible())
        self.assertIn('botón: Guardar', p.locator('.donde').inner_text())
        self.assertTrue(p.locator('.marco').evaluate("e => e.classList.contains('visible')"))
        p.locator('[data-testid=guardar]').click()   # sin teclas, la aplicación sigue funcionando
        self.assertEqual(p.evaluate('window.__pulsaciones'), 1)

    def test_resalta_al_pasar_con_ctrl_mayus_y_no_sin_ellas(self):
        p, _ = self.abrir_app()
        caja = p.locator('[data-testid=guardar]').bounding_box()
        p.mouse.move(caja['x'] + 5, caja['y'] + 5)
        self.assertFalse(p.locator('.marco').evaluate("e => e.classList.contains('visible')"))
        p.keyboard.down('Control'); p.keyboard.down('Shift')
        p.mouse.move(caja['x'] + 6, caja['y'] + 6)
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.marco').classList.contains('visible')")
        self.assertIn('botón: Guardar', p.locator('.rotulo').inner_text())
        p.keyboard.up('Shift'); p.keyboard.up('Control')
        p.wait_for_function("!document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.marco').classList.contains('visible')")

    def test_el_boton_senalar_vale_igual_y_escape_cancela(self):
        p, _ = self.abrir_app()
        p.locator('.lanzador').click()
        p.locator('.senalar').click()
        self.assertEqual(p.locator('.senalar').get_attribute('aria-pressed'), 'true')
        p.keyboard.press('Escape')
        self.assertEqual(p.locator('.senalar').get_attribute('aria-pressed'), 'false')
        p.locator('.senalar').click()
        p.locator('#nombre').click()
        p.wait_for_function('window.sfAplicacion.elegido')
        self.assertIn('campo: Nombre', p.locator('.donde').inner_text())

    def test_alt_flecha_arriba_sube_al_contenedor_y_alt_abajo_vuelve(self):
        p, _ = self.abrir_app()
        self.senalar_guardar(p)
        p.keyboard.press('Alt+ArrowUp')
        self.assertEqual(p.evaluate('window.sfAplicacion.elegido.tagName'), 'DIV')
        p.keyboard.press('Alt+ArrowUp')
        self.assertEqual(p.evaluate('window.sfAplicacion.elegido.className'), 'acciones')
        self.assertIn('div', p.locator('.donde').inner_text())
        p.keyboard.press('Alt+ArrowDown'); p.keyboard.press('Alt+ArrowDown')
        self.assertEqual(p.evaluate("window.sfAplicacion.elegido.getAttribute('data-testid')"), 'guardar')

    def test_alt_flecha_arriba_tambien_sube_mientras_se_pasa_el_raton(self):
        p, _ = self.abrir_app()
        caja = p.locator('[data-testid=guardar]').bounding_box()
        p.keyboard.down('Control'); p.keyboard.down('Shift')
        p.mouse.move(caja['x'] + 6, caja['y'] + 6)
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.marco').classList.contains('visible')")
        p.keyboard.down('Alt'); p.keyboard.press('ArrowUp'); p.keyboard.up('Alt')
        p.mouse.move(caja['x'] + 7, caja['y'] + 7)   # moverse dentro del mismo elemento no deshace la subida
        p.mouse.click(caja['x'] + 7, caja['y'] + 7)
        p.keyboard.up('Shift'); p.keyboard.up('Control')
        p.wait_for_function('window.sfAplicacion.elegido')
        self.assertEqual(p.evaluate('window.sfAplicacion.elegido.tagName'), 'DIV')


class Pistas(Aplicacion):
    def test_las_pistas_del_boton_con_su_componente_y_su_archivo(self):
        p, _ = self.abrir_app()
        s = p.evaluate("window.sfAplicacion.pistas(document.querySelector('[data-testid=guardar]'))")
        self.assertEqual(s['elemento']['etiqueta'], 'button')
        self.assertEqual(s['elemento']['rol'], 'button')
        self.assertEqual(s['elemento']['nombre'], 'Guardar')
        self.assertEqual(s['resumen'], 'botón: Guardar')
        self.assertEqual(s['atributos']['data-testid'], 'guardar')
        self.assertEqual(s['selector'], 'button[data-testid="guardar"]')
        self.assertEqual(s['pantalla']['titulo'], 'Clinica de prueba')
        self.assertEqual(s['pantalla']['ruta'], '/')
        self.assertEqual(s['tituloCercano'], 'Ficha del paciente')
        c = s['componente']
        self.assertEqual(c['nombre'], 'BotonGuardar')
        self.assertEqual(c['archivo'], 'src/components/BotonGuardar.jsx')
        self.assertEqual(c['linea'], 7)
        self.assertEqual(c['dentroDe'], 'FormularioPaciente')
        self.assertEqual(c['cadena'], ['App', 'PacientesPagina', 'FormularioPaciente', 'BotonGuardar'])
        self.assertEqual(c['archivos']['FormularioPaciente'], 'src/pages/FormularioPaciente.jsx:12')
        self.assertEqual(c['archivos']['PacientesPagina'], 'src/pages/Pacientes.jsx:5')

    def test_un_campo_se_nombra_por_su_etiqueta_y_su_selector_usa_el_id(self):
        p, _ = self.abrir_app()
        s = p.evaluate("window.sfAplicacion.pistas(document.querySelector('#nombre'))")
        self.assertEqual(s['elemento']['nombre'], 'Nombre')
        self.assertEqual(s['selector'], '#nombre')
        self.assertEqual(s['componente']['nombre'], 'FormularioPaciente')

    def test_sin_react_no_hay_componente_y_el_resto_de_pistas_sirven(self):
        p, _ = self.abrir_app()
        s = p.evaluate("""(() => { const e = document.createElement('p'); e.textContent = 'Hola'; document.body.appendChild(e);
          return window.sfAplicacion.pistas(e); })()""")
        self.assertIsNone(s['componente'])
        self.assertEqual(s['elemento']['texto'], 'Hola')

    def test_react_19_no_guarda_el_archivo_sino_la_pila_de_quien_lo_creo(self):
        p, _ = self.abrir_app()
        pila = ('Error: react-stack-top-frame\n    at exports.jsxDEV (http://127.0.0.1:5173/node_modules/.vite/deps/react_jsx-dev-runtime.js?v=abc:250:41)\n'
                '    at Formulario (http://127.0.0.1:5173/src/pages/Formulario.tsx?t=17123:31:7)\n    at renderWithHooks (http://127.0.0.1:5173/node_modules/.vite/deps/react-dom_client.js:11:1)')
        r = p.evaluate('p => window.sfAplicacion.desdePila(p)', pila)
        # La línea de la pila es la del código transformado por Vite: no se da como la del archivo (tarea 566).
        self.assertEqual(r, {'archivo': 'src/pages/Formulario.tsx', 'ruta': '/src/pages/Formulario.tsx', 'linea': 0, 'servido': {'url': 'http://127.0.0.1:5173/src/pages/Formulario.tsx?t=17123', 'linea': 31, 'columna': 7}})
        firefox = 'jsxDEV@http://127.0.0.1:5173/node_modules/.vite/deps/react_jsx-dev-runtime.js:250:41\nFormulario@http://127.0.0.1:5173/src/pages/Formulario.tsx?t=1:44:9'
        r = p.evaluate('p => window.sfAplicacion.desdePila(p)', firefox)
        self.assertEqual((r['archivo'], r['linea'], r['servido']['linea']), ('src/pages/Formulario.tsx', 0, 44))
        # Una fibra de React 19 (solo _debugStack), con su componente dueño.
        c = p.evaluate("""p => { const el = document.createElement('span'); document.body.appendChild(el);
          function Tarjeta() {} function Lista() {}
          const lista = { tag: 0, type: Lista, return: null, child: null };
          const tarjeta = { tag: 0, type: Tarjeta, return: lista, child: null };
          el.__reactFiber$x = { tag: 5, type: 'span', return: tarjeta, _debugOwner: tarjeta, _debugStack: { stack: p } };
          return window.sfAplicacion.componente(el); }""", pila)
        self.assertEqual(c['nombre'], 'Tarjeta')
        self.assertEqual(c['archivo'], 'src/pages/Formulario.tsx')
        self.assertEqual(c['cadena'], ['Lista', 'Tarjeta'])
        self.assertEqual(c['dentroDe'], 'Lista')
        self.assertEqual(c['linea'], 0)

    ORIGINAL = "import x from 'x'\n\nexport default function Ficha() {\n  return (\n    <p>Hola</p>\n  )\n}\n"
    # Lo que sirve Vite: más líneas que el original; el elemento, en la 6 (desde 1), columna 2 (desde 0).
    SERVIDO = 'const a = 1;\nconst b = 2;\nconst c = 3;\nfunction Ficha() {\n  return (\n  _jsxDEV("p", {}));\n}\n'

    def modulo_servido(self, fuente='Ficha.jsx', mappings=''):
        (self.web / 'src').mkdir(exist_ok=True)
        mapa = {'version': 3, 'sources': [fuente], 'sourcesContent': [self.ORIGINAL], 'names': [], 'mappings': mappings}
        b = base64.b64encode(json.dumps(mapa).encode()).decode()
        (self.web / 'src' / 'Ficha.jsx').write_text(self.SERVIDO + '//# sourceMappingURL=data:application/json;base64,' + b, encoding='utf-8')

    # Un elemento de React 19 en la página: su fibra solo lleva la pila, con el sitio del código servido.
    FIBRA = """async linea => { await (await fetch('/src/Ficha.jsx?t=1', { cache: 'reload' })).text();   // el navegador ya cargó el módulo
      const el = document.createElement('p'); el.id = 'de19'; el.textContent = 'Hola'; document.body.appendChild(el);
      function Ficha() {}
      const ficha = { tag: 0, type: Ficha, return: null, child: null };
      const pila = 'Error\\n    at Ficha (' + location.origin + '/src/Ficha.jsx?t=1:' + linea + ':3)';
      el.__reactFiber$x = { tag: 5, type: 'p', return: ficha, _debugOwner: ficha, _debugStack: { stack: pila } };
      ficha.child = el.__reactFiber$x; }"""

    def comentar_de19(self, p, linea=6):
        p.evaluate(self.FIBRA, linea)
        p.locator('#de19').click(modifiers=['Control', 'Shift'])
        p.locator('textarea').fill('Cámbialo.')
        p.locator('textarea').press('Control+Enter')
        self.assertTrue(self.esperar(lambda: self.peticiones()))
        return json.loads(self.peticiones()[-1]['cuerpo'])

    def test_con_react_19_la_linea_es_la_del_original_por_el_mapa_de_fuentes(self):
        self.modulo_servido(mappings=';;;;;EAII')   # columna 2 → fuente 0, línea +4 (la 5), columna +4: el «<» de <p>
        p, _ = self.abrir_app()
        c = self.comentar_de19(p)
        self.assertEqual((c['sitio']['componente']['archivo'], c['sitio']['componente']['linea']), ('src/Ficha.jsx', 5))
        self.assertIn('(`Ficha` en `src/Ficha.jsx:5`)', c['texto'])
        self.assertIn('Ficha = src/Ficha.jsx:5; la línea es aproximada', c['texto'])

    def test_tras_un_cambio_en_caliente_la_linea_es_la_del_archivo_de_ahora(self):
        """React 19 conserva la pila de la versión anterior del módulo."""
        original = self.ORIGINAL
        # Líneas nuevas por encima → corrida; el propio elemento cambiado → la misma; quitado, o con dudas → sin línea.
        casos = {'encima': ('// uno\n// dos\n' + original, 7), 'el propio': (original.replace('>Hola<', '>Adiós<'), 5),
                 'encima y el propio': ('// uno\n// dos\n' + original.replace('>Hola<', '>Adiós<'), 7),
                 'quitado': (original.replace('    <p>Hola</p>\n', '    <b>Otro</b>\n'), 0),
                 'cambiado y movido': (original.replace('    <p>Hola</p>', '    <div>\n      <p>Adiós</p>\n    </div>'), 0)}
        for nombre, (ahora, linea) in casos.items():
            with self.subTest(nombre):
                self.modulo_servido(mappings=';;;;;EAII')
                p, _ = self.abrir_app(self.nav.new_context())
                p.evaluate(self.FIBRA, 6)
                self.ORIGINAL = ahora
                self.modulo_servido(mappings=';;;;;EAII')
                self.ORIGINAL = original
                c = p.evaluate("async () => (await window.sfAplicacion.lineas(window.sfAplicacion.pistas(document.querySelector('#de19')))).componente")
                self.assertEqual((c['archivo'], c['linea']), ('src/Ficha.jsx', linea))
                p.context.close()

    def test_si_la_linea_del_original_no_es_segura_no_se_da(self):
        casos = {'sin mapa': None, 'el sitio no crea un elemento': {'mappings': ';;;;;EAEA'}, 'mapa de otro archivo': {'mappings': ';;;;;EAII', 'fuente': 'Otro.jsx'},
                 'sin nada en esa línea': {'mappings': ';;EAII'}}
        for nombre, caso in casos.items():
            with self.subTest(nombre):
                self.modulo_servido(**(caso or {}))
                if caso is None:
                    (self.web / 'src' / 'Ficha.jsx').write_text(self.SERVIDO, encoding='utf-8')
                p, _ = self.abrir_app(self.nav.new_context())
                antes = len(self.peticiones())
                c = self.comentar_de19(p)
                self.assertTrue(self.esperar(lambda: len(self.peticiones()) > antes))
                c = json.loads(self.peticiones()[-1]['cuerpo'])
                self.assertEqual((c['sitio']['componente']['archivo'], c['sitio']['componente']['linea']), ('src/Ficha.jsx', 0))
                self.assertIn('(`Ficha` en `src/Ficha.jsx`)', c['texto'])
                self.assertNotIn('aproximada', c['texto'])
                p.context.close()


class Envio(Aplicacion):
    def comentar(self, p, texto='Haz este botón más pequeño.'):
        self.senalar_guardar(p)
        p.locator('textarea').fill(texto)
        p.locator('textarea').press('Control+Enter')

    def test_el_comentario_llega_a_sf_proxy_numerado_con_todas_las_pistas(self):
        p, _ = self.abrir_app()
        self.comentar(p)
        self.assertTrue(self.esperar(lambda: self.peticiones()))
        pet = self.peticiones()[0]
        self.assertEqual((pet['camino'], pet['n']), ('/api/comentarios', 1))
        cuerpo = json.loads(pet['cuerpo'])
        self.assertEqual(cuerpo['comentario'], 'Haz este botón más pequeño.')
        self.assertEqual(cuerpo['sitio']['componente']['archivo'], 'src/components/BotonGuardar.jsx')
        t = cuerpo['texto']
        self.assertIn('Comentario desde la aplicación «Clínica de prueba» (' + self.direccion + '), pantalla', t)
        self.assertIn('«botón: Guardar» (`BotonGuardar` en `src/components/BotonGuardar.jsx:7`, dentro de `FormularioPaciente`)', t)
        self.assertIn('Selector: `button[data-testid="guardar"]`', t)
        self.assertIn('App › PacientesPagina › FormularioPaciente › BotonGuardar', t)
        self.assertIn('referencia c1', t)
        self.assertIn('la url «' + self.direccion + '»', t)
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.chip')?.textContent === 'Anotado'")
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.form').hidden")

    def test_la_respuesta_de_claude_pasa_por_en_curso_y_resuelto(self):
        p, _ = self.abrir_app()
        self.comentar(p)
        self.assertTrue(self.esperar(lambda: self.peticiones()))
        id_ = self.peticiones()[0]['id']
        self.assertEqual(self.srv.estado.avisar('Voy a ello.', id_=id_, para='comentario', ref='c1', estado='en-curso'), 1)
        p.locator('.lanzador').click()
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.chip')?.textContent === 'En curso'", timeout=10000)
        self.assertIn('Claude: Voy a ello.', p.locator('.resp').inner_text())
        self.srv.estado.avisar('Hecho: botón más pequeño.', id_=id_, para='comentario', ref='c1', estado='resuelto')
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.chip')?.textContent === 'Resuelto'", timeout=10000)
        self.assertIn('Hecho: botón más pequeño.', p.locator('.resp').inner_text())

    CHIPS = "[...document.getElementById('sf-kit-aplicacion').shadowRoot.querySelectorAll('.lista .chip')].map(x => x.textContent)"
    LISTA = "document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.lista').textContent"

    def test_un_aviso_sin_estado_no_resuelve_lo_que_esta_en_curso(self):
        p, _ = self.abrir_app()
        self.comentar(p)
        self.assertTrue(self.esperar(lambda: self.peticiones()))
        avisar = lambda texto, **k: self.srv.estado.avisar(texto, archivo=self.direccion, para='comentario', ref='c1', **k)
        avisar('Voy a ello.', estado='en-curso')
        p.locator('.lanzador').click()
        p.wait_for_function(self.CHIPS + "[0] === 'En curso'", timeout=10000)
        avisar('He cambiado el tamaño.')
        p.wait_for_function(self.LISTA + ".includes('He cambiado el tamaño.')", timeout=10000)
        self.assertEqual(p.evaluate(self.CHIPS), ['En curso'])
        avisar('Hecho.', estado='resuelto')
        p.wait_for_function(self.CHIPS + "[0] === 'Resuelto'", timeout=10000)

    def test_al_recargar_la_tarjeta_sale_como_la_lleva_sf_proxy(self):
        p, _ = self.abrir_app()
        self.comentar(p)
        p.wait_for_function(self.CHIPS + ".join() === 'Anotado'", timeout=10000)
        p.goto('about:blank')
        self.srv.estado.avisar('Voy a ello.', archivo=self.direccion, para='comentario', ref='c1', estado='en-curso')
        p.route('**/sf/estado', lambda ruta: ruta.abort())   # basta con lo que trae /__sf/kit.js
        p.goto(self.srv.origen + '/')
        p.wait_for_function("document.getElementById('sf-kit-aplicacion') && " + self.CHIPS + ".join() === 'En curso'", timeout=10000)
        p.unroute('**/sf/estado')
        # Sin aviso (los de la aplicación se numeran por sesión): basta con el estado.
        self.srv.estado.paginas[self.direccion].avisos.clear()
        self.srv.estado.avisar('Hecho.', archivo=self.direccion, para='comentario', ref='c1', estado='resuelto')
        self.srv.estado.paginas[self.direccion].avisos.clear()
        p.wait_for_function(self.CHIPS + ".join() === 'Resuelto'", timeout=10000)

    def test_la_tarjeta_dice_en_que_va_y_no_mueve_el_foco_a_375(self):
        """Tarea 528: lo mismo que en los documentos, dentro de la ventanita."""
        ctx = self.nav.new_context(viewport={'width': 375, 'height': 800})
        self.addCleanup(ctx.close)
        p, _ = self.abrir_app(ctx)
        self.comentar(p)
        self.assertTrue(self.esperar(lambda: self.peticiones()))
        self.srv.estado.acusar(self.peticiones()[0]['id'], 'en-el-chat')
        p.wait_for_function("!window.sfAplicacion.elegido", timeout=5000)
        if not p.locator('.panel').is_visible():
            p.locator('.lanzador').click()
        va = lambda trozo: p.wait_for_function("t => document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.va').textContent.includes(t)", arg=trozo, timeout=10000)
        va('Ha llegado a Claude hace un momento y espera a que lo tome.')
        p.locator('.lista .ir').focus()
        self.srv.estado.avisar('Voy a ello.', archivo=self.direccion, para='comentario', ref='c1', estado='en-curso', estimacion=[2, 2])
        va('Claude calcula unos 2 min')
        foco = "document.getElementById('sf-kit-aplicacion').shadowRoot.activeElement?.className"
        self.assertEqual(p.evaluate(foco), 'ir')
        nombre = self.srv.estado.aplicacion().nombre
        self.assertTrue(self.srv.estado.poner_paso(nombre, 'c1', 'cambiando'))   # el subagente (tarea 535)
        va('Ahora está haciendo el cambio. Claude calcula unos 2 min')
        self.assertEqual(p.evaluate(foco), 'ir')
        self.srv.estado.poner_paso(nombre, 'c1', None)
        p.evaluate("() => { const r = Date.now; Date.now = () => r() + 5 * 60000; document.dispatchEvent(new Event('visibilitychange')); }")
        va('Tarda más de lo previsto: Claude calculó unos 2 min, hace 5 min. Sigue en curso.')
        self.assertTrue(p.locator('.va').evaluate("e => e.scrollWidth <= e.clientWidth && e.getBoundingClientRect().right <= innerWidth"))
        self.assertEqual(p.evaluate(foco), 'ir')
        p.reload()
        p.wait_for_function("document.getElementById('sf-kit-aplicacion')?.shadowRoot.querySelector('.va')")
        va('Claude calcula unos 2 min')
        self.srv.estado.avisar('Hecho.', archivo=self.direccion, para='comentario', ref='c1', estado='resuelto')
        p.wait_for_function(self.CHIPS + "[0] === 'Resuelto'", timeout=10000)
        self.assertEqual(p.evaluate("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.va').hidden"), True)
        self.assertEqual(self.errores, [])

    def test_un_aviso_general_solo_contesta_al_envio_que_espera(self):
        p, _ = self.abrir_app()
        self.comentar(p, 'Uno.')
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 1))
        p.wait_for_function("!window.sfAplicacion.elegido", timeout=5000)
        self.comentar(p, 'Dos.')
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 2))
        p.wait_for_function(self.CHIPS + ".join() === 'Anotado,Anotado'", timeout=5000)
        # Como en los documentos: sin destino, va al último envío que espera respuesta…
        self.srv.estado.avisar('Contesto al segundo.')
        p.wait_for_function(self.CHIPS + ".join() === 'Resuelto,Anotado'", timeout=10000)
        # …y, si ya no espera ninguno, no resuelve otro: sale como aviso de la aplicación.
        self.srv.estado.avisar('Voy a reiniciar el servidor.')
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.general').textContent === 'Claude: Voy a reiniciar el servidor.'", timeout=10000)
        self.assertEqual(p.evaluate(self.CHIPS), ['Resuelto', 'Anotado'])
        self.assertNotIn('reiniciar', p.evaluate(self.LISTA))

    def test_sin_conexion_queda_guardado_y_sale_solo_al_reconectar(self):
        p, _ = self.abrir_app()
        self.ctx.set_offline(True)
        self.comentar(p)
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.chip')?.textContent === 'Sin enviar'")
        self.assertIn('Sin conexión', p.locator('.estado').inner_text())
        self.assertEqual(self.peticiones(), [])
        self.assertIn('Haz este botón', p.evaluate("localStorage.getItem(Object.keys(localStorage).find(k => k.startsWith('sf-comentarios:')))"))
        self.ctx.set_offline(False)
        self.assertTrue(self.esperar(lambda: self.peticiones(), 15))
        p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.chip')?.textContent === 'Anotado'", timeout=10000)

    def test_la_numeracion_sigue_la_de_sf_proxy_aunque_la_pagina_se_recargue(self):
        p, _ = self.abrir_app()
        self.comentar(p, 'Uno.')
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 1))
        p.reload(); p.wait_for_function('window.sfAplicacion')
        self.comentar(p, 'Dos.')
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 2))
        self.assertEqual([x['n'] for x in self.peticiones()], [1, 2])
        self.assertEqual(json.loads(self.peticiones()[1]['cuerpo'])['sitio']['pantalla']['ruta'], '/')
        self.assertIn('referencia c2', json.loads(self.peticiones()[1]['cuerpo'])['texto'])

    def test_lo_que_se_escribia_sobrevive_a_una_recarga_de_la_pagina(self):
        p, _ = self.abrir_app()
        self.senalar_guardar(p)
        p.locator('textarea').fill('Esto a medias')
        time.sleep(0.5)
        p.reload()
        p.wait_for_function('window.sfAplicacion && window.sfAplicacion.elegido')
        self.assertEqual(p.locator('textarea').input_value(), 'Esto a medias')
        self.assertIn('botón: Guardar', p.locator('.donde').inner_text())
        p.locator('.cancelar').click()
        p.reload(); p.wait_for_function('window.sfAplicacion')
        self.assertIsNone(p.evaluate('window.sfAplicacion.elegido'))


SOMBRA = "document.getElementById('sf-kit-aplicacion').shadowRoot"


class Comodidad(Aplicacion):
    """Tarea 568: comentar no estropea la aplicación (otra pantalla, diálogo abierto, menú) y el panel y el botón se mueven."""

    def comentar_guardar(self, p, texto='Más pequeño.'):
        self.senalar_guardar(p)
        p.locator('textarea').fill(texto)
        p.locator('textarea').press('Control+Enter')
        p.wait_for_function('!window.sfAplicacion.elegido', timeout=10000)

    def caja(self, p, selector='.panel'):
        time.sleep(0.4)   # la animación de entrada del panel
        return p.locator(selector).bounding_box()

    def arrastrar(self, p, de, a, pasos=8):
        p.mouse.move(*de)
        p.evaluate('window.__vistos = 0')   # lo que pasa al ir hacia el asa no cuenta: se cuenta desde que se pulsa
        p.mouse.down()
        p.mouse.move(*a, steps=pasos)
        p.mouse.up()

    def cabecera(self, p):
        c = self.caja(p)
        return (c['x'] + c['width'] / 2, c['y'] + 14)

    def test_ir_a_un_comentario_de_otra_pantalla_no_marca_nada(self):
        p, _ = self.abrir_app()
        self.comentar_guardar(p)
        p.evaluate("history.pushState({}, '', '/otra')")   # otra pantalla de la aplicación, con un elemento que el selector también encuentra
        p.locator('.ir').click()
        self.assertIn('otra pantalla (/)', p.locator('.nota').inner_text())
        self.assertFalse(p.locator('.marco').evaluate("e => e.classList.contains('visible')"))
        p.evaluate("history.pushState({}, '', '/?filtro=1')")   # la consulta no cambia de pantalla
        p.locator('.ir').click()
        self.assertTrue(p.locator('.marco').evaluate("e => e.classList.contains('visible')"))

    def test_escape_en_el_kit_no_cierra_el_dialogo_de_la_aplicacion(self):
        p, _ = self.abrir_app()
        p.evaluate("""() => { window.__cierres = 0;
          addEventListener('keydown', e => { if (e.key === 'Escape') window.__cierres++; }, true);   // otro oyente de captura en window, registrado después del kit
          document.addEventListener('keydown', e => { if (e.key === 'Escape') window.__cierres++; }); }""")
        self.senalar_guardar(p)
        p.keyboard.press('Escape')
        self.assertIsNone(p.evaluate('window.sfAplicacion.elegido'))   # el kit sí lo ha recibido
        p.evaluate('window.sfAplicacion.abrir()'); p.locator('.senalar').click()
        p.keyboard.press('Escape')
        p.keyboard.press('Escape')   # con el panel abierto y el foco dentro
        self.assertTrue(p.locator('.panel').is_hidden())
        self.assertEqual(p.evaluate('window.__cierres'), 0)
        p.keyboard.press('Escape')   # fuera del kit, la aplicación sigue recibiéndolo
        self.assertEqual(p.evaluate('window.__cierres'), 2)

    def test_tab_no_sale_del_cuadro_con_un_dialogo_que_retiene_el_foco(self):
        p, _ = self.abrir_app()
        p.evaluate("""() => { const d = document.createElement('div'); d.setAttribute('role', 'dialog'); d.innerHTML = '<input id="d1"><button id="d2">Vale</button>';
          document.body.append(d); const d1 = document.getElementById('d1');
          document.addEventListener('focusin', e => { if (!d.contains(e.target)) d1.focus(); });   // la trampa de foco
          document.addEventListener('keydown', e => { if (e.key === 'Tab') { e.preventDefault(); d1.focus(); } });
          d1.focus(); }""")
        self.senalar_guardar(p)
        self.assertEqual(p.evaluate(SOMBRA + '.activeElement.tagName'), 'TEXTAREA')
        p.keyboard.press('Tab')
        self.assertTrue(p.evaluate(SOMBRA + ".activeElement.classList.contains('enviar')"))
        p.keyboard.press('Shift+Tab')
        self.assertEqual(p.evaluate(SOMBRA + '.activeElement.tagName'), 'TEXTAREA')

    def test_tras_comentar_algo_de_la_derecha_el_panel_vuelve_a_la_derecha(self):
        p, _ = self.abrir_app()
        p.evaluate("""() => { const b = document.createElement('button'); b.id = 'derecha'; b.textContent = 'Der';
          b.style.cssText = 'position:fixed;right:20px;top:200px'; document.body.append(b); }""")
        p.locator('#derecha').click(modifiers=['Control', 'Shift'])
        p.wait_for_function('window.sfAplicacion.elegido')
        self.assertLess(self.caja(p)['x'], 750)   # mientras se escribe, deja ver el elemento
        p.locator('.cancelar').click()
        c = self.caja(p)
        self.assertGreater(c['x'], 750)   # y luego no se queda encima del menú
        self.assertIsNone(p.evaluate("document.getElementById('sf-kit-aplicacion').dataset.lado || null"))

    def test_el_panel_se_mueve_por_la_cabecera_sin_salir_de_la_pantalla_y_recuerda_su_sitio(self):
        p, _ = self.abrir_app()
        p.evaluate("""() => { window.__vistos = 0; document.body.insertAdjacentHTML('beforeend', '<p id="texto">Texto de la aplicación que no debe seleccionarse al arrastrar</p>');
          for (const t of ['pointerdown', 'pointermove', 'pointerup', 'mousedown', 'mousemove', 'mouseup', 'click']) document.addEventListener(t, () => window.__vistos++); }""")
        p.locator('.lanzador').click()
        antes = self.caja(p)
        self.arrastrar(p, self.cabecera(p), (400, 300))
        c = self.caja(p)
        self.assertLess(c['x'], antes['x'] - 300)
        self.assertLess(c['y'], antes['y'] - 100)
        self.assertEqual(p.evaluate('window.__vistos'), 0)   # la aplicación no se entera
        self.assertEqual(p.evaluate('getSelection().toString()'), '')
        self.arrastrar(p, self.cabecera(p), (-300, -200))   # más allá del borde
        c = self.caja(p)
        self.assertEqual((c['x'], c['y']), (8, 8))
        self.arrastrar(p, self.cabecera(p), (3000, 3000))
        c = self.caja(p)
        self.assertEqual((round(c['x'] + c['width']), round(c['y'] + c['height'])), (1500 - 8, 900 - 8))
        self.arrastrar(p, self.cabecera(p), (500, 400))
        c = self.caja(p)
        p.reload(); p.wait_for_function('window.sfAplicacion'); p.locator('.lanzador').click()
        r = self.caja(p)
        self.assertEqual((round(r['x']), round(r['y'])), (round(c['x']), round(c['y'])))
        p.set_viewport_size({'width': 600, 'height': 500})   # ya no cabe: se ve entera
        time.sleep(0.2)
        r = self.caja(p)
        self.assertTrue(r['x'] >= 8 and r['y'] >= 8 and r['x'] + r['width'] <= 600 - 8 and r['y'] + r['height'] <= 500 - 8, r)
        p.set_viewport_size({'width': 1500, 'height': 900})
        # Con el botón «Señalar» activo (el kit traga el ratón) el arrastre sigue funcionando.
        p.locator('.senalar').click()
        r = self.caja(p)
        self.arrastrar(p, (r['x'] + r['width'] / 2, r['y'] + 14), (700, 300))
        self.assertNotEqual(round(self.caja(p)['x']), round(r['x']))
        # Doble clic en la cabecera: vuelve al sitio inicial y lo olvida.
        c = self.cabecera(p)
        p.mouse.dblclick(*c)
        r = self.caja(p)
        self.assertEqual((r['x'] + r['width'], r['y'] + r['height']), (1500 - 16, 900 - 64))
        p.reload(); p.wait_for_function('window.sfAplicacion'); p.locator('.lanzador').click()
        self.assertEqual(self.caja(p)['x'] + self.caja(p)['width'], 1500 - 16)

    def test_el_panel_se_mueve_con_el_dedo_a_375_de_ancho(self):
        ctx = self.nav.new_context(viewport={'width': 375, 'height': 667}, has_touch=True)
        p, _ = self.abrir_app(ctx)
        p.locator('.lanzador').tap()
        c = self.caja(p)
        self.assertTrue(c['x'] >= 0 and c['x'] + c['width'] <= 375)   # usable: cabe entero
        cdp = ctx.new_cdp_session(p)
        x, y = c['x'] + c['width'] / 2, c['y'] + 14
        toque = lambda tipo, px, py: cdp.send('Input.dispatchTouchEvent', {'type': tipo, 'touchPoints': [] if tipo == 'touchEnd' else [{'x': px, 'y': py}]})
        toque('touchStart', x, y)
        for i in range(1, 9):
            toque('touchMove', x, y - 20 * i)
        toque('touchEnd', 0, 0)
        d = self.caja(p)
        self.assertLess(d['y'], c['y'] - 100)
        self.assertEqual(d['x'], c['x'])   # y no se sale por los lados
        self.assertEqual(p.evaluate('scrollY'), 0)

    def test_el_panel_cambia_de_tamano_por_su_esquina_con_un_minimo_y_sin_pasar_de_la_pantalla(self):
        p, _ = self.abrir_app()
        p.locator('.lanzador').click()
        antes = self.caja(p)
        esq = (antes['x'] + 8, antes['y'] + 8)
        self.arrastrar(p, esq, (esq[0] - 100, esq[1] - 60))
        c = self.caja(p)
        self.assertEqual((round(c['width']), round(c['height'])), (round(antes['width'] + 100), round(antes['height'] + 60)))
        self.assertEqual(round(c['x'] + c['width']), round(antes['x'] + antes['width']))   # la esquina de abajo a la derecha no se mueve
        esq = (c['x'] + 8, c['y'] + 8)
        self.arrastrar(p, esq, (-900, -900))   # más allá de la pantalla
        c = self.caja(p)
        self.assertEqual((c['x'], c['y']), (8, 8))
        esq = (c['x'] + 8, c['y'] + 8)
        self.arrastrar(p, esq, (1400, 850))   # más pequeño de lo que deja usarlo
        c = self.caja(p)
        self.assertEqual((c['width'], c['height']), (260, 200))
        self.assertEqual(p.evaluate('window.__x = 0'), 0)
        p.locator('.senalar').click()   # y sigue usándose
        self.assertEqual(p.locator('.senalar').get_attribute('aria-pressed'), 'true')
        p.reload(); p.wait_for_function('window.sfAplicacion'); p.locator('.lanzador').click()
        r = self.caja(p)
        self.assertEqual((r['width'], r['height']), (260, 200))
        # Sin arrastrar: las flechas en la esquina cambian el tamaño, Mayús+flechas lo mueven e Inicio lo restablece.
        p.locator('.agarre').focus()
        p.keyboard.press('ArrowLeft')
        self.assertEqual(self.caja(p)['width'], 276)
        p.keyboard.press('Shift+ArrowUp')
        self.assertEqual(self.caja(p)['y'], r['y'] - 16)
        p.keyboard.press('Home')
        c = self.caja(p)
        self.assertEqual((c['x'] + c['width'], c['y'] + c['height']), (1500 - 16, 900 - 64))
        self.assertEqual(p.evaluate('localStorage.getItem(Object.keys(localStorage).find(k => k.startsWith("sf-aplicacion-panel:")) || "x")'), None)

    def test_un_sitio_puesto_a_mano_manda_y_el_boton_se_mueve_sin_que_arrastrar_sea_pulsar(self):
        p, _ = self.abrir_app()
        p.evaluate("""() => { const b = document.createElement('button'); b.id = 'derecha'; b.textContent = 'Der';
          b.style.cssText = 'position:fixed;right:20px;top:200px'; document.body.append(b); }""")
        l = p.locator('.lanzador').bounding_box()
        self.arrastrar(p, (l['x'] + l['width'] / 2, l['y'] + l['height'] / 2), (300, 120))   # arrastrar no abre el panel
        self.assertTrue(p.locator('.panel').is_hidden())
        m = p.locator('.lanzador').bounding_box()
        self.assertLess(m['x'], 400)
        self.assertLess(m['y'], 200)
        time.sleep(0.4)
        p.locator('.lanzador').click()   # pulsar sí
        self.assertTrue(p.locator('.panel').is_visible())
        p.reload(); p.wait_for_function('window.sfAplicacion')
        self.assertEqual(round(p.locator('.lanzador').bounding_box()['x']), round(m['x']))
        p.locator('.lanzador').focus()
        p.keyboard.press('Shift+ArrowRight')
        self.assertEqual(round(p.locator('.lanzador').bounding_box()['x']), round(m['x']) + 16)
        # El panel puesto a mano en la izquierda no salta al comentar algo de la derecha.
        p.evaluate("""() => { const b = document.createElement('button'); b.id = 'derecha'; b.textContent = 'Der';
          b.style.cssText = 'position:fixed;right:20px;top:200px'; document.body.append(b); }""")
        p.evaluate('window.sfAplicacion.abrir()')
        self.arrastrar(p, self.cabecera(p), (300, 400))
        antes = self.caja(p)
        p.locator('#derecha').click(modifiers=['Control', 'Shift'])
        p.wait_for_function('window.sfAplicacion.elegido')
        self.assertEqual((self.caja(p)['x'], self.caja(p)['y']), (antes['x'], antes['y']))   # con el formulario abierto crece, pero no cambia de sitio
        p.keyboard.press('Escape')
        self.assertEqual((self.caja(p)['x'], self.caja(p)['y']), (antes['x'], antes['y']))
        p.locator('.lanzador').focus()
        p.keyboard.press('Home')
        self.assertEqual(round(p.locator('.lanzador').bounding_box()['x'] + p.locator('.lanzador').bounding_box()['width']), 1500 - 16)


class DeUnaTarea(Aplicacion):
    """La aplicación, en la carpeta de trabajo de la tarea 12."""
    FUERA = "export default { server: { proxy: { '/api': 'http://192.0.2.7:8000' } } }\n"

    def de_una_tarea(self, config=None):
        self.principal, self.tarea = proyecto(self.raiz, *([config] if config else []))
        for archivo in self.web.iterdir():
            shutil.copy(archivo, self.tarea / 'web' / archivo.name)
        self.srv.registro.proyecto = str(self.principal)
        _, self.direccion = servir(self, self.tarea / 'web')
        p, pagina = self.abrir_app()
        p.wait_for_selector('.origen:not([hidden])', state='attached')
        return p, pagina


class Procedencia(DeUnaTarea):
    """De dónde salen la pantalla y la API (tarea 577)."""

    def resumen(self, p):
        return p.locator('.origen summary').text_content()

    def test_al_pie_del_panel_y_al_dia_al_cambiar_de_rama(self):
        p, _ = self.de_una_tarea()
        self.assertTrue(p.locator('.origen').is_hidden())   # no estorba: está en el panel
        self.assertTrue(p.locator('.fuera-aviso').is_hidden())   # localhost: sin aviso
        p.locator('.lanzador').click()
        self.assertEqual(self.resumen(p), 'Pantalla: sub-12 (tarea 12) · API: http://localhost:8000')
        p.locator('.origen summary').click()
        detalle = p.locator('.origen dl').inner_text()
        for x in ('demo-wt-12/web', '/api → http://localhost:8000', 'puerto reenviado', 'según vite.config.ts'):
            self.assertIn(x, detalle)
        self.assertNotIn(self.raiz.name, detalle)
        subprocess.run(['git', 'checkout', '-q', '-b', 'feature/34-otra'], cwd=self.tarea, check=True)
        self.assertTrue(self.esperar(lambda: 'feature/34-otra (tarea 34)' in self.resumen(p) or p.wait_for_timeout(100)))
        self.assertTrue(p.locator('.origen dl').is_visible())   # ponerse al día no lo cierra
        self.assertEqual(self.errores, [])

    def test_avisa_al_abrir_si_la_api_esta_fuera_una_vez_y_sin_parar_la_aplicacion(self):
        p, _ = self.de_una_tarea(self.FUERA)
        aviso = p.locator('.fuera-aviso')
        aviso.wait_for(state='visible')
        self.assertIn('http://192.0.2.7:8000', aviso.inner_text())
        p.locator('[data-testid=guardar]').click()   # la aplicación sigue funcionando
        self.assertEqual(p.evaluate('window.__pulsaciones'), 1)
        p.reload(); aviso.wait_for(state='visible')   # una recarga antes de leerlo no se lo come
        aviso.locator('button').click()
        self.assertTrue(aviso.is_hidden())
        p.reload(); p.wait_for_selector('.origen:not([hidden])', state='attached')
        self.assertTrue(aviso.is_hidden())
        p.locator('.lanzador').click()
        self.assertEqual(p.locator('.origen .fuera').inner_text(), 'API: http://192.0.2.7:8000')   # y se puede consultar
        guardado = p.evaluate('JSON.stringify([{ ...localStorage }, { ...sessionStorage }, Object.keys(window.sfAplicacion)])')
        self.assertNotIn('192.0.2.7', guardado)
        self.assertNotIn('demo-wt-12', guardado)

    def test_abrir_el_panel_vale_por_el_aviso_y_si_la_api_cambia_avisa_otra_vez(self):
        p, _ = self.de_una_tarea(self.FUERA)
        aviso = p.locator('.fuera-aviso')
        aviso.wait_for(state='visible')
        p.locator('.lanzador').click()
        self.assertTrue(aviso.is_hidden())
        self.assertIn('lo que guardes se guarda allí', p.locator('.origen dl').inner_text())
        p.locator('.cerrar').click()
        (self.tarea / 'web' / 'vite.config.ts').write_text(self.FUERA.replace('2.7', '2.8'), encoding='utf-8')
        aviso.wait_for(state='visible')
        self.assertIn('http://192.0.2.8:8000', aviso.inner_text())

    def test_sin_saberlo_lo_dice(self):
        p, _ = self.abrir_app()   # un servidor que no es Vite
        p.locator('.lanzador').click()
        p.locator('.origen summary').wait_for(state='visible')
        self.assertEqual(self.resumen(p), 'Pantalla: no se sabe · API: no se sabe')
        self.assertTrue(p.locator('.fuera-aviso').is_hidden())


class EnElMovil(DeUnaTarea):
    """El botón «Ver en el móvil» (tarea 578), con la entrada en una dirección de este equipo, nunca en la red."""

    @classmethod
    def setUpClass(cls):
        if not next(em.openssls(), None):
            raise unittest.SkipTest('sin openssl')
        super().setUpClass()

    def abrir_panel(self, config=None):
        self.srv.movil.direccion = '127.0.0.1' if sys.platform == 'darwin' else '127.0.0.2'
        self.srv.movil.carpeta = self.raiz / 'movil'
        p, _ = self.de_una_tarea(config)
        p.locator('.lanzador').click()
        p.locator('.ver-movil').wait_for(state='visible')
        return p

    def test_el_boton_la_abre_ensena_el_qr_y_la_apaga(self):
        p = self.abrir_panel(self.FUERA)
        boton, ventana, en_red = p.locator('.ver-movil'), p.locator('.qr'), p.locator('.en-red')
        self.assertEqual((boton.inner_text(), ventana.is_visible(), en_red.is_visible()), ('Ver en el móvil', False, False))
        boton.click()
        ventana.wait_for(state='visible', timeout=60000)
        e = self.srv.movil.estado()
        self.assertEqual(p.locator('.qr path').evaluate("e => (e.getAttribute('d').match(/M/g) || []).length"), ''.join(e['qr']).count('1'))
        texto = ventana.inner_text()
        for x in (e['lugar'], 'http://192.0.2.7:8000', 'Avanzado', 'no comentar', '60 minutos'):
            self.assertIn(x, texto)
        caja = ventana.bounding_box()
        self.assertTrue(caja['x'] >= 0 and caja['y'] >= 0 and caja['x'] + caja['width'] <= 1500 and caja['y'] + caja['height'] <= 900, caja)
        self.assertTrue(en_red.is_visible())
        p.keyboard.press('Escape')
        self.assertTrue(ventana.is_hidden())
        self.assertTrue(p.locator('.panel').is_visible())
        p.reload()   # sigue encendida, y el kit lo sabe
        en_red.wait_for(state='visible')
        p.locator('.lanzador').click()
        p.locator('.ver-qr').click()
        self.assertTrue(ventana.is_visible())
        p.locator('.qr button', has_text='Ocultar').click()
        self.assertEqual(boton.inner_text(), 'Dejar de ver en el móvil')
        boton.click()
        en_red.wait_for(state='hidden')
        self.assertIsNone(self.srv.movil.entrada)
        self.assertEqual(boton.inner_text(), 'Ver en el móvil')
        self.assertEqual(self.errores, [])

    def test_si_no_se_puede_o_se_apaga_sola_lo_dice(self):
        p = self.abrir_panel()
        with mock.patch.object(em, 'openssls', lambda proyecto=None: iter(())):
            p.locator('.ver-movil').click()
            p.wait_for_function("document.getElementById('sf-kit-aplicacion').shadowRoot.querySelector('.movil p').textContent.includes('no hay openssl')")
        self.assertTrue(p.locator('.qr').is_hidden())
        p.locator('.ver-movil').click()
        p.locator('.qr').wait_for(state='visible', timeout=60000)
        self.srv.movil.apagar('Se ha apagado sola.')
        p.locator('.qr').wait_for(state='hidden')
        self.assertEqual(p.locator('.movil p').inner_text(), 'Se ha apagado sola.')

    def test_por_esa_entrada_la_aplicacion_va_sin_el_kit(self):
        p = self.abrir_panel()
        p.locator('.ver-movil').click()
        p.locator('.qr').wait_for(state='visible', timeout=60000)
        ctx = self.nav.new_context(ignore_https_errors=True, viewport={'width': 375, 'height': 740}, has_touch=True, is_mobile=True)
        self.addCleanup(ctx.close)
        m = ctx.new_page()
        m.goto(self.srv.movil.estado()['url'])
        m.locator('[data-testid=guardar]').click()
        self.assertEqual(m.evaluate('window.__pulsaciones'), 1)
        self.assertEqual(m.url, f"https://{self.srv.movil.estado()['lugar']}/")
        self.assertEqual(m.evaluate("[typeof window.SF, typeof window.sfAplicacion, !!document.getElementById('sf-kit-aplicacion'), document.cookie]"), ['undefined', 'undefined', False, ''])
        self.assertNotIn(self.srv.estado.aplicacion().token, m.content())


class Prudencia(Aplicacion):
    def test_en_un_documento_sin_aplicacion_en_window_sf_no_hace_nada(self):
        p, _ = self.abrir()   # una página de la SF (sin SF.aplicacion)
        p.add_script_tag(content=KIT.read_text(encoding='utf-8'))
        self.assertIsNone(p.evaluate('window.sfAplicacion || null'))
        self.assertIsNone(p.evaluate("document.getElementById('sf-kit-aplicacion')"))
        self.assertIsNone(p.evaluate('window.sfComentariosNucleo || null'))   # y comentarios.js sigue con su interfaz de documento
        self.assertTrue(p.evaluate('!!window.comentariosDocumento'))

    def test_sin_el_nucleo_de_comentarios_avisa_y_no_hace_nada(self):
        p, _ = self.abrir()
        p.evaluate("window.SF = { token: 't', aplicacion: 'http://localhost:1', pagina: 'x', api: '/api/' }")
        p.evaluate("delete window.sfComentariosNucleo")
        p.add_script_tag(content=KIT.read_text(encoding='utf-8'))
        self.assertIsNone(p.evaluate('window.sfAplicacion || null'))


if __name__ == '__main__':
    unittest.main()
