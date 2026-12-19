"""Pruebas del front de las preguntas (tools/kit_documentos/respuestas.js, tarea 475; decisiones 417 y 419): el generador
común lo pone con alguna pregunta abierta; en el navegador, se elige y se matiza, el borrador queda en el navegador,
«Enviar todas» manda todo junto por sf_proxy en una petición numerada y cada ficha dice su estado. Desde el disco se
lee igual, pero no se contesta: solo dice cómo (decisión 434).

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_respuestas.py"
"""
import importlib.util
import json
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
INFORME = PLUGIN / 'skills' / 'informe_deliberativa' / 'scripts' / 'informe_to_html.py'
DECISION = PLUGIN / 'skills' / 'crear_documentos' / 'scripts' / 'decision_to_html.py'
PLANTILLA_DECISION = PLUGIN / 'skills' / 'crear_documentos' / 'assets' / 'decision' / 'plantilla.md'
_spec = importlib.util.spec_from_file_location('sf_proxy', PLUGIN / 'tools' / 'sf_proxy.py')
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)

MD = """---
destino: proyecto
herramientas: ninguna
version: Versión 1.2 · 27/11/2026
estado: Propuesta · Tarea 475
---
# Un informe

## Por decidir | Lo que falta | Por decidir {#por-decidir}

::: preguntas 2 plegables

### Cómo se envía (7) {recomendada=A} {: #p7}

Contexto.

Opción A
:   **Todo a la vez.** Un mensaje.

Opción B
:   **Cada respuesta.** Muchos.

Recomendación
:   **A.**

### Si recibe (8) {recomendada=B} {: #p8}

Opción A
:   **Solo envía.**

Opción B
:   **Recibe el estado.**

### Ya decidida (6) {estado=decidida elegida=A recomendada=A} {: #p6}

Opción A
:   Uno.

Opción B
:   Dos.

Decisión
:   **A.**

:::
"""


def generar(md: Path, texto: str = MD, generador: Path = INFORME) -> str:
    md.write_text(texto, encoding='utf-8')
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(generador), str(md), '--identidad', 'ninguna', '--logo', 'ninguno'],
                       capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, r.stderr
    return md.with_suffix('.html').read_text(encoding='utf-8')


class Generador(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.md = Path(self.tmp.name) / 'informe.md'

    def tearDown(self):
        self.tmp.cleanup()

    def test_con_una_pregunta_abierta_lleva_el_kit_y_los_datos(self):
        h = generar(self.md)
        self.assertIn('data-kit="tools/kit_documentos/respuestas.js"', h)
        self.assertIn('data-kit="tools/kit_documentos/respuestas.css"', h)
        meta = json.loads(h.split('<script type="application/json" id="sf-documento">')[1].split('</script>')[0])
        self.assertEqual(meta['titulo'], 'Un informe')
        self.assertEqual(meta['version'], '1.2')
        self.assertEqual(meta['tarea'], '475')
        self.assertEqual(meta['skill'], 'informe_deliberativa')
        self.assertEqual(meta['fuente'], 'informe.md')
        self.assertIn('huella ' + meta['huella'], h)  # la del pie

    def test_una_pregunta_con_una_tarjeta_dentro_marca_sus_opciones(self):
        """La tarjeta de dentro no corta la pregunta: las opciones que van después se marcan igual."""
        md = MD.replace('::: preguntas 2 plegables', '::: preguntas 2').replace('Contexto.\n', 'Contexto.\n\n::: tarjetas\n\n#### Dentro {color=info}\n\nUna tarjeta.\n\n:::\n', 1)
        h = generar(self.md, md)
        i = h.index('id="p7"')
        p7 = h[i:h.index('id="p8"')]
        self.assertIn('Una tarjeta.', p7)
        self.assertIn('<dt class="opcion recomendada">Opción A', p7)
        self.assertIn('<dt class="opcion">Opción B', p7)
        self.assertIn('<dt class="recomendacion">', p7)

    def test_sin_preguntas_abiertas_no_lleva_el_kit_de_respuestas(self):
        h = generar(self.md, MD.replace('{recomendada=A} {: #p7}', '{estado=decidida elegida=A recomendada=A} {: #p7}')
                    .replace('{recomendada=B} {: #p8}', '{estado=separada destino=tarea_9 recomendada=B} {: #p8}'))
        self.assertNotIn('data-kit="tools/kit_documentos/respuestas.js"', h)
        self.assertNotIn('data-kit="tools/kit_documentos/respuestas.css"', h)
        self.assertEqual(h.count('id="sf-documento"'), 1)  # sí lleva los datos, para los comentarios (comentarios.js)

    def test_las_opciones_en_su_sitio_llevan_el_kit(self):
        """Una tarjeta con «pregunta=… opcion=…» es una opción en su sitio; con solo eso, la página ya se contesta."""
        h = generar(self.md, MD.split('## Por decidir')[0] + '## Ejemplos\n\n::: tarjetas 2\n\n'
                    '### Azul {pregunta=p9 opcion=A titulo=Qué_color}\n\nUno.\n\n### Rojo {pregunta=p9 opcion=B}\n\nDos.\n\n:::\n')
        self.assertIn('data-opcion="A" data-pregunta="p9" data-titulo="Qué color"', h)
        self.assertIn('data-kit="tools/kit_documentos/respuestas.js"', h)


def navegador(pw):
    for canal in (None, 'chrome', 'msedge'):
        try:
            return pw.chromium.launch(channel=canal) if canal else pw.chromium.launch()
        except Exception:  # noqa: BLE001 — se prueba el siguiente
            continue
    return None


class Navegador(unittest.TestCase):
    """Con sf_proxy de verdad (en un hilo) y la página generada, en Chromium."""

    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest('sin Playwright')
        cls.pw = sync_playwright().start()
        cls.nav = navegador(cls.pw)
        if not cls.nav:
            cls.pw.stop()
            raise unittest.SkipTest('sin navegador')

    @classmethod
    def tearDownClass(cls):
        cls.nav.close()
        cls.pw.stop()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.raiz = Path(self.tmp.name).resolve()
        self.md = self.raiz / 'informe.md'
        generar(self.md)
        self.html = self.md.with_suffix('.html')
        self.lineas = []
        self.arrancar()
        # Ancha, con la columna de las herramientas: toda página que se contesta lleva la barra (tarea 508).
        self.ctx = self.nav.new_context(viewport={'width': 1500, 'height': 900})
        self.ctx.grant_permissions(['clipboard-read', 'clipboard-write'])

    def arrancar(self, puerto=0):
        self.srv = sp.Servidor(puerto, self.lineas.append, sp.Registro(None, None))
        threading.Thread(target=self.srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()

    def parar(self):
        self.srv.shutdown()
        self.srv.server_close()

    def tearDown(self):
        self.ctx.close()
        self.parar()
        self.tmp.cleanup()

    def abrir(self):
        """Registra la página como lo hace el mod y la abre por su dirección con token."""
        p, _ = self.srv.estado.registrar(self.html, self.raiz, 'Un informe · Informe', 'informe.html')
        pagina = self.ctx.new_page()
        pagina.goto(f'{self.srv.origen}/p/{p.token}/informe.html')
        return pagina, p

    def sin_pestana_viva(self):
        """Como si la pestaña llevara rato sin consultar: abrir otra vez no la recarga (decisión 462), da un token nuevo."""
        for pagina in self.srv.estado.paginas.values():
            pagina.visto = None

    def esperar(self, condicion, plazo=6.0):
        fin = time.monotonic() + plazo
        while time.monotonic() < fin:
            if condicion():
                return True
            time.sleep(0.05)
        return False

    def peticiones(self):
        return [x for x in self.lineas if x.get('tipo') == 'peticion']



class EnElNavegador(Navegador):
    def test_se_elige_se_matiza_y_se_envia_todo_junto(self):
        p, reg = self.abrir()
        barra = p.locator('.herr-respuestas')  # con «herramientas: ninguna», la barra con solo «Respuestas»
        self.assertEqual(p.locator('html').get_attribute('data-herramientas'), 'respuestas')
        self.assertIn('Enviar todas', barra.inner_text())
        self.assertTrue(p.locator('.sf-enviar').is_disabled())
        # La decidida y ya aplicada no sale (decisión 511): ni su tarjeta ni en «Preguntas»; su ancla, sí.
        self.assertEqual(p.locator('.tarjeta#p6').count(), 0)
        self.assertEqual(p.locator('.pregunta-aplicada#p6').count(), 1)
        self.assertEqual(p.locator('.sf-lista .sf-ir-num').all_inner_texts(), ['7', '8'])
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        p.locator('#p8 dd.opcion').nth(0).click()  # pulsar en la opción también la elige
        p.locator('#p8 .sf-matiz textarea').fill('solo la primera vez')
        self.assertEqual(p.locator('#p7 .sf-estado').inner_text(), 'Pendiente envío · A')
        self.assertEqual(p.locator('#p8 .sf-estado').inner_text(), 'Pendiente envío · A')
        self.assertTrue(p.locator('.sf-enviar').is_enabled())
        self.assertNotIn('sin enviar', barra.inner_text())
        p.locator('.sf-enviar').click()
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 1))
        pet = self.peticiones()[0]
        self.assertEqual((pet['metodo'], pet['camino'], pet['n']), ('POST', '/api/respuestas', 1))
        cuerpo = json.loads(pet['cuerpo'])
        texto = cuerpo['texto']
        self.assertTrue(texto.startswith('Respuestas al documento «Un informe» (informe de la tarea 475, versión 1.2), '
                                         'enviadas desde la página:'), texto)
        self.assertIn('- Cómo se envía (pregunta 7): A, la recomendada (Todo a la vez).', texto)
        self.assertIn('- Si recibe (pregunta 8): A (Solo envía). Matiz: «solo la primera vez».', texto)
        self.assertNotIn('Ya decidida', texto)
        self.assertIn('Regístralas en el documento (una vuelta, con sf:informe_deliberativa)', texto)
        self.assertEqual([r['opcion'] for r in cuerpo['respuestas']], ['A', 'A'])
        p.wait_for_function("document.querySelector('#p7 .sf-estado').textContent === 'Enviada · A'")
        # El mod acusa: la ficha pasa a «Enviada» (clase en-el-chat) sola.
        self.srv.estado.acusar(pet['id'], 'en-el-chat')
        p.wait_for_function("(document.querySelector('#p7 .sf-estado.en-el-chat') || {}).textContent === 'Enviada · A'", timeout=8000)
        self.assertNotIn('2 de 2', barra.inner_text())
        # Cambiar una ya enviada: se manda solo esa, con la siguiente numeración, y lo dice.
        p.locator('#p8 .sf-elegir', has_text='Elegir B').click()
        self.assertIn('Cambiada desde que la enviaste (A)', p.locator('#p8 .sf-pie-ficha').inner_text())
        p.locator('.sf-enviar').click()
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 2))
        segunda = self.peticiones()[1]
        self.assertEqual(segunda['n'], 2)
        t2 = json.loads(segunda['cuerpo'])['texto']
        self.assertIn('- Si recibe (pregunta 8): B, la recomendada (Recibe el estado). Matiz: «solo la primera vez». '
                      'Cambia la que envié antes (A).', t2)
        self.assertNotIn('Cómo se envía', t2)

    def test_el_borrador_sigue_al_abrirla_otra_vez_con_otro_token(self):
        p, _ = self.abrir()
        p.locator('#p7 .sf-elegir', has_text='Elegir B').click()
        p.locator('#p7 .sf-matiz textarea').fill('con prisa')
        p.close()
        p2, _ = self.abrir()
        self.assertEqual(p2.locator('#p7 .sf-estado').inner_text(), 'Pendiente envío · B')
        self.assertEqual(p2.locator('#p7 .sf-matiz textarea').input_value(), 'con prisa')
        self.assertEqual(p2.locator('#p7 .sf-elegir[aria-pressed="true"]').inner_text(), 'Elegida B')

    def test_sin_sesion_se_guarda_aqui_y_se_reintenta(self):
        p, reg = self.abrir()
        puerto = self.srv.puerto
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        self.parar()  # la sesión se cierra: sf_proxy ya no contesta
        p.locator('.sf-enviar').click()
        p.wait_for_function("document.querySelector('#p7 .sf-estado').textContent === 'Guardada aquí · A'")
        self.assertIn('se reintenta', p.locator('.sf-local').inner_text())
        # Vuelve el mismo servidor (con la página registrada con el mismo token): el reintento la envía.
        viejo = self.srv.estado
        self.arrancar(puerto)
        self.assertEqual(self.srv.puerto, puerto)
        self.srv.estado = viejo
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 1, plazo=15))
        p.wait_for_function("document.querySelector('#p7 .sf-estado').textContent === 'Enviada · A'")

    def test_con_el_token_caducado_lo_dice_y_deja_copiar(self):
        p, reg = self.abrir()
        self.sin_pestana_viva()
        self.abrir()  # otra apertura: el token de la primera ya no vale
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        p.locator('.sf-enviar').click()
        p.wait_for_function("document.querySelector('.sf-cuenta').textContent.includes('ábrela de nuevo desde la SF')")
        self.assertEqual(p.locator('#p7 .sf-estado').inner_text(), 'Guardada aquí · A')
        self.assertTrue(p.locator('.sf-enviar').is_disabled())
        self.assertEqual(self.peticiones(), [])

    def test_desde_el_disco_se_lee_pero_no_se_contesta(self):
        p = self.ctx.new_page()
        p.goto(self.html.as_uri())
        self.assertEqual(p.locator('.sf-barra').inner_text().strip(), 'Para contestar, ábrela desde Claude.')
        # Ni Enviar, ni Copiar, ni Elegir, ni matiz, ni estado vivo: la marca del generador se queda.
        for control in ('.sf-enviar', '.sf-copiar', '.sf-elegir', '.sf-matiz', '.sf-pie-ficha', 'main .sf-estado'):
            self.assertEqual(p.locator(control).count(), 0, control)
        self.assertEqual(p.locator('#p7 .estado-pregunta').inner_text(), 'Abierta')
        # Pulsar en una opción no la elige ni guarda nada.
        p.evaluate("document.querySelector('#p8').open = true")
        p.locator('#p8 dd.opcion').nth(1).click()
        self.assertEqual(p.locator('.sf-marcada').count(), 0)
        self.assertEqual(p.evaluate("Object.keys(localStorage).filter(k => k.startsWith('sf-respuestas:')).length"), 0)
        self.assertEqual(p.evaluate("getComputedStyle(document.querySelector('#p8 dd.opcion')).cursor"), 'auto')
        self.assertFalse(p.evaluate('window.respuestasDocumento.conectada'))

    def test_copiar_solo_se_ve_sin_conexion(self):
        p, _ = self.abrir()
        p.locator('#p8 .sf-elegir', has_text='Elegir B').click()
        self.assertTrue(p.locator('.sf-copiar').is_hidden())  # conectada, se oculta
        p.route('**/sf/estado', lambda ruta: ruta.abort())
        p.evaluate('window.respuestasDocumento.consultar()')
        p.wait_for_selector('.sf-reconectar', state='visible')
        p.locator('.sf-copiar').click()
        p.wait_for_function("document.querySelector('.sf-local').textContent.startsWith('Copiadas')")
        copiado = p.evaluate('navigator.clipboard.readText()')
        self.assertIn('- Si recibe (pregunta 8): B, la recomendada (Recibe el estado).', copiado)
        self.assertIn('- Sin responder: Cómo se envía (pregunta 7).', copiado)

    def test_al_reconectar_se_borra_el_aviso_de_sin_conexion(self):
        p, _ = self.abrir()
        p.route('**/sf/estado', lambda ruta: ruta.abort())
        p.evaluate('window.respuestasDocumento.consultar()')
        p.wait_for_selector('.sf-reconectar', state='visible')
        p.locator('.sf-reconectar').click()
        p.wait_for_function("document.querySelector('.sf-local').textContent.includes('Sigue sin conexión')")
        self.assertIn('Sin conexión', p.locator('.sf-cuenta').inner_text())
        p.unroute('**/sf/estado')
        p.wait_for_selector('.sf-reconectar', state='hidden', timeout=12000)  # la consulta automática (5 s) reconecta
        self.assertTrue(p.locator('.sf-local').is_hidden())
        self.assertEqual(p.locator('.sf-local').inner_text().strip(), '')
        self.assertTrue(p.locator('.sf-cuenta').is_hidden())

    def test_abrirla_otra_vez_ofrece_recargar_y_conserva_lo_elegido(self):
        p, vieja = self.abrir()
        p.evaluate("document.querySelector('#p8').open = true")
        p.locator('#p8 .sf-elegir', has_text='Elegir B').click()
        p.wait_for_function('window.respuestasDocumento.conectada')
        time.sleep(0.3)
        pag, reutilizada = self.srv.estado.registrar(self.html, self.raiz, 'Un informe · Informe', 'informe.html')
        self.assertTrue(reutilizada)  # su pestaña consultó al cargar: está viva, no hace falta otra
        # No se recarga sola: pide con «Recargar» y «Más tarde» en el centro.
        p.wait_for_selector('.sf-toast-pregunta', state='visible', timeout=12000)
        self.assertEqual(p.locator('.sf-toast-pregunta').get_attribute('role'), 'dialog')
        self.assertIn('Hay una versión nueva de esta página', p.locator('.sf-toast-pregunta').inner_text())
        self.assertEqual(p.evaluate('window.SF.token'), vieja.token)
        # Más tarde: se cierra y queda la marca; mientras tanto, el token viejo sigue valiendo para enviar.
        p.locator('.sf-toast-luego').click()
        self.assertEqual(p.locator('.sf-toast-pregunta').count(), 0)
        marca = p.locator('.sf-recargar-marca')
        self.assertTrue(marca.is_visible())
        p.locator('.sf-enviar').click()
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 1))
        self.assertEqual(p.evaluate('window.SF.token'), vieja.token)
        # Recargar desde la marca: navega al token nuevo, lo elegido sigue marcado y «Página actualizada» se va solo.
        marca.click()
        p.wait_for_function("window.SF && window.SF.token !== %r" % vieja.token, timeout=8000)
        self.assertEqual(p.evaluate('window.SF.token'), pag.token)
        p.wait_for_selector('.sf-toast:has-text("Página actualizada")', state='visible')
        self.assertEqual(p.locator('.sf-toast').get_attribute('role'), 'status')
        p.evaluate("document.querySelector('#p8').open = true")
        self.assertEqual(p.locator('#p8 .sf-estado').inner_text(), 'Enviada · B')
        p.wait_for_selector('.sf-toast', state='detached', timeout=6000)

    def test_no_sale_al_imprimir_y_cabe_en_el_movil(self):
        p, _ = self.abrir()
        p.set_viewport_size({'width': 375, 'height': 800})
        p.evaluate("document.querySelector('#p7').open = true")  # en el móvil, las plegables empiezan plegadas
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        self.assertEqual(p.evaluate('document.documentElement.scrollWidth'), 375)
        p.emulate_media(media='print')
        self.assertFalse(p.locator('.sf-barra').is_visible())
        self.assertFalse(p.locator('#p7 .sf-elegir').first.is_visible())
        self.assertTrue(p.locator('#p7 .estado-pregunta:not(.sf-estado)').is_visible())
        self.assertEqual(p.locator('#p7 .estado-pregunta:not(.sf-estado)').inner_text(), 'Abierta')

    def test_una_decidida_al_regenerar_olvida_lo_guardado(self):
        p, _ = self.abrir()
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        p.close()
        generar(self.md, MD.replace('{recomendada=A} {: #p7}', '{estado=decidida elegida=A recomendada=A} {: #p7}'))
        p2, _ = self.abrir()
        self.assertEqual(p2.locator('#p7 .sf-elegir').count(), 0)
        guardado = p2.evaluate("JSON.parse(localStorage.getItem('sf-respuestas:informe.html'))")
        self.assertNotIn('p7', guardado['preguntas'])


    def test_una_por_aplicar_sale_y_no_se_contesta(self):
        generar(self.md, MD.replace('{recomendada=A} {: #p7}', '{estado=por-aplicar elegida=A recomendada=A} {: #p7}'))
        p, _ = self.abrir()
        self.assertEqual(p.locator('#p7 .estado-pregunta:not(.sf-estado)').inner_text(), 'Decidida · A · por aplicar')
        self.assertEqual(p.locator('#p7 .sf-elegir').count(), 0)
        self.assertEqual(p.locator('.sf-lista .sf-ir-num').all_inner_texts(), ['7', '8'])
        self.assertEqual(p.locator('.sf-lista .sf-ir-estado').first.inner_text(), 'Por aplicar')


class SePoneAlDia(Navegador):
    """Decisión 419: la página pregunta a sf_proxy cada pocos segundos y se pone al día en su sitio."""

    def test_ensena_los_avisos_de_claude(self):
        p, _ = self.abrir()
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')   # ya hizo su primera consulta (los avisos de antes de abrir no cuentan)
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        p.locator('.sf-enviar').click()
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 1))
        self.srv.estado.avisar('Claude está con lo que enviaste.', self.peticiones()[0]['id'])
        p.wait_for_function("document.querySelector('.sf-claude').textContent === 'Claude está con lo que enviaste.'", timeout=8000)
        self.assertTrue(p.locator('.sf-claude').is_visible())

    def test_la_version_nueva_pone_en_su_sitio_las_decididas_y_ofrece_el_resto(self):
        p, _ = self.abrir()
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        p.locator('#p8 .sf-elegir', has_text='Elegir B').click()
        p.locator('.sf-enviar').click()
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 1))
        p.evaluate('window.sinRecargar = true')
        # Claude registra la 7 y regenera el documento; la 8 cambia de texto y sale una pregunta nueva.
        time.sleep(0.05)  # que la fecha del archivo cambie
        generar(self.md, MD.replace('version: Versión 1.2', 'version: Versión 1.3')
                .replace('{recomendada=A} {: #p7}', '{estado=decidida elegida=A recomendada=A} {: #p7}')
                .replace('Opción A\n:   **Solo envía.**', 'Opción A\n:   **Solo envía, sin recibir.**')
                .replace('### Ya decidida', '### Nueva (9) {recomendada=A} {: #p9}\n\nOpción A\n:   Sí.\n\n### Ya decidida'))
        # El aviso del centro, con «Actualizar» y «Más tarde» (la barra ya no lleva el texto antiguo).
        p.wait_for_selector('.sf-toast-pregunta', state='visible', timeout=10000)
        self.assertIn('Hay una versión nueva de esta página', p.locator('.sf-toast-pregunta').inner_text())
        self.assertEqual(p.locator('.sf-toast-si').inner_text(), 'Actualizar')
        # Antes de actualizar, dice qué trae: la sección y, dentro, las preguntas que cambian y la que se añade.
        self.assertEqual(p.locator('.sf-toast-cambios li').all_inner_texts(),
                         ['«Lo que falta»: cambia pregunta «Si recibe (8)», se añade pregunta «Nueva (9)», se quita pregunta «Cómo se envía (7)»'])
        self.assertEqual(p.locator('.sf-nueva').count(), 0)
        self.assertTrue(p.evaluate('window.sinRecargar === true'))
        p.locator('.sf-toast-si').click()
        # Se sustituye solo la sección que cambió, en su sitio, sin recargar: la 7, decidida, ya no sale (decisión 511) ni
        # en «Preguntas», y deja su ancla; la 8, con su nota y lo enviado intacto; la 9, nueva.
        p.wait_for_selector('#p9 .sf-elegir', timeout=8000)
        self.assertEqual(p.locator('.tarjeta#p7').count(), 0)
        self.assertEqual(p.locator('.pregunta-aplicada#p7').count(), 1)
        self.assertEqual(p.locator('.sf-lista .sf-ir-num').all_inner_texts(), ['8', '9'])
        self.assertIn('ha cambiado en la versión nueva', p.locator('#p8 .sf-pie-ficha').inner_text())
        self.assertEqual(p.locator('#p8 .sf-estado').inner_text(), 'Enviada · B')
        self.assertTrue(p.evaluate('window.sinRecargar === true'))
        guardado = p.evaluate("JSON.parse(localStorage.getItem('sf-respuestas:informe.html'))")
        self.assertEqual(sorted(guardado['preguntas']), ['p8'])

    def test_lo_cambiado_fuera_de_la_vista_tiene_enlace_y_pastilla(self):
        """Tarea 517: tras aplicar la versión nueva, cada cambio de la lista lleva a su sección, y una pastilla en el borde
        («1 cambio ↓») avisa de lo cambiado fuera de la vista, lleva a ello y se apaga al verlo; la lectura no se mueve sola."""
        relleno = '\n'.join(f'Párrafo de relleno {i}.\n' for i in range(80))
        lejos = '\n## Lejos | Lejos | L {#lejos}\n\nAl final.\n'
        generar(self.md, MD + '\n## Relleno | Relleno | R {#relleno}\n\n' + relleno + lejos)
        p, _ = self.abrir()
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        time.sleep(0.3)   # que haya tomado la huella de lo que se ve
        arriba = p.evaluate('scrollY')
        generar(self.md, MD + '\n## Relleno | Relleno | R {#relleno}\n\n' + relleno + lejos.replace('Al final.', 'Al final, cambiado.'))
        p.wait_for_selector('.sf-toast-pregunta', state='visible', timeout=10000)
        self.assertEqual(p.locator('.sf-toast-cambios a.sf-cambio-ir').get_attribute('href'), '#lejos')
        p.locator('.sf-toast-si').click()
        p.wait_for_selector('.sf-cambios-pastilla:not([hidden])', timeout=8000)
        self.assertEqual(p.evaluate('scrollY'), arriba)   # no se mueve sola
        self.assertEqual(p.locator('.sf-cambios-pastilla').inner_text(), '1 cambio ↓')
        self.assertEqual(p.locator('.sf-cambios-pastilla').get_attribute('data-lado'), 'abajo')
        self.assertEqual(p.locator('.sf-cambios-hechos a.sf-cambio-ir').inner_text(), '«Lejos»')
        p.locator('.sf-cambios-pastilla').click()
        p.wait_for_selector('.sf-cambios-pastilla', state='hidden', timeout=8000)
        self.assertTrue(p.evaluate("(() => { const r = document.getElementById('lejos').getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; })()"))
        p.wait_for_selector('.sf-aura', state='attached', timeout=4000)   # su aura, al llegar
        # El enlace de la lista también lleva a la sección, desde arriba.
        p.evaluate('window.scrollTo(0, 0)')
        p.locator('.sf-cambios-hechos a.sf-cambio-ir').click()
        p.wait_for_function("(() => { const r = document.getElementById('lejos').getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; })()", timeout=8000)
        p.locator('.sf-cambios-cerrar').click()
        self.assertEqual(p.locator('.sf-cambios-hechos').count(), 0)

    def test_el_aviso_lista_las_secciones_que_se_anaden_se_quitan_o_cambian(self):
        vieja = '\n## Vieja | Vieja | V {#vieja}\n\nSe irá.\n'
        otra = '\n## Otra | Otra | O {#otra}\n\nUno.\n\nDos.\n\n| a | b |\n|---|---|\n| 1 | 2 |\n'
        generar(self.md, MD + vieja + otra)
        p, _ = self.abrir()
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        time.sleep(0.3)   # que haya tomado la huella de lo que se ve
        generar(self.md, MD.replace('version: Versión 1.2', 'version: Versión 1.3')
                + otra.replace('Dos.', 'Dos, cambiado.').replace('| 1 | 2 |', '| 1 | 3 |')
                + '\n## Nueva | Nueva | N {#nueva}\n\nRecién llegada.\n')
        p.wait_for_selector('.sf-toast-pregunta', state='visible', timeout=10000)
        # La portada cambia (la versión) y los números de las secciones se corren: eso no sale en la lista.
        self.assertEqual(p.locator('.sf-toast-cambios li').all_inner_texts(), [
            '«Otra»: cambia párrafo «Dos, cambiado.», tabla «a»',
            'Se añade la sección «Nueva»',
            'Se quita la sección «Vieja»'])

    def test_el_aviso_de_version_nueva_es_ancho_y_cabe_en_el_movil(self):
        p, _ = self.abrir()
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        lista = "[1, 2, 3, 4, 5, 6, 7, 8].map(n => ({ que: 'nueva', titulo: 'Sección con un título bastante largo para leer bien número ' + n }))"
        for ancho, caja in ((1440, 'ancho'), (375, 'movil')):
            p.set_viewport_size({'width': ancho, 'height': 900})
            p.evaluate("() => window.sfActualizar.ofrecer('entera', %s)" % lista)
            p.wait_for_selector('.sf-toast-pregunta', state='visible', timeout=10000)
            w = p.evaluate("document.querySelector('.sf-toast-pregunta').getBoundingClientRect().width")
            if caja == 'ancho':
                self.assertGreaterEqual(w, 700)
                self.assertLessEqual(w, 760.5)
            else:
                self.assertLessEqual(w, 375 * 0.92 + 0.5)
            self.assertEqual(p.evaluate('document.documentElement.scrollWidth'), ancho)

    def test_con_muchos_cambios_pone_un_maximo_y_cuantos_mas(self):
        p, _ = self.abrir()
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        p.evaluate("""() => {
            const parte = n => ({ tipo: 'párrafo', nombre: 'P' + n });
            const lista = [{ que: 'cambiada', titulo: 'Grande', antes: '', partes: { cambia: [1, 2, 3, 4].map(parte), entra: [parte(5)], sale: [] } }]
              .concat([1, 2, 3, 4, 5, 6].map(n => ({ que: 'nueva', titulo: 'S' + n })));
            window.sfActualizar.ofrecer('entera', lista);
        }""")
        self.assertEqual(p.locator('.sf-toast-cambios li').all_inner_texts(), [
            '«Grande»: cambia párrafo «P1», párrafo «P2», párrafo «P3» y 2 más',
            'Se añade la sección «S1»', 'Se añade la sección «S2»', 'Se añade la sección «S3»', 'Se añade la sección «S4»',
            'y 2 secciones más'])

    def test_con_una_sesion_nueva_dice_que_ya_no_esta_conectada(self):
        p, _ = self.abrir()
        self.sin_pestana_viva()
        self.abrir()  # otra apertura de la misma página: el token de la primera deja de valer
        p.wait_for_function("document.querySelector('.sf-cuenta').textContent.includes('ábrela de nuevo desde la SF')", timeout=8000)
        self.assertTrue(p.locator('.sf-enviar').is_disabled())


MD_PENDIENTES = """---
destino: proyecto
herramientas: todas
version: Versión 2 · 29/11/2026
---
# Una guía

## Instalar

- Esto no es pendiente.

## Pendiente

Lo más inmediato:
- Aprobar las propuestas de octubre.
- Decidir cómo se instala el kanban.

## Por decidir | Lo que queda | Por decidir {#por-decidir}

### Crear develop si no la hay

Desaparece.

### Escribir la configuración antes

Cambia de naturaleza.
"""


class Pendientes(Navegador):
    """Lo de una sección de pendientes («Pendiente», «Por decidir»…) sale en «Preguntas» y se contesta con texto libre."""

    def test_el_generador_marca_las_secciones_de_pendientes_y_pone_el_kit(self):
        h = generar(self.raiz / 'guia.md', MD_PENDIENTES)
        self.assertIn('data-kit="tools/kit_documentos/respuestas.js"', h)
        self.assertEqual(h.count('<details class="seccion pendientes"'), 2)
        self.assertNotIn('class="seccion pendientes" id="instalar"', h)
        # Una sección «Por decidir» con «::: preguntas» ya tiene sus preguntas: no se marca.
        self.assertNotIn('class="seccion pendientes"', generar(self.raiz / 'otro.md'))
        # Sin pendientes ni preguntas abiertas, sin kit de respuestas.
        sin = generar(self.raiz / 'nada.md', MD_PENDIENTES.split('## Pendiente')[0])
        self.assertNotIn('data-kit="tools/kit_documentos/respuestas.js"', sin)

    def test_cada_punto_sale_en_preguntas_y_se_contesta(self):
        md = self.raiz / 'guia.md'
        generar(md, MD_PENDIENTES)
        reg, _ = self.srv.estado.registrar(md.with_suffix('.html'), self.raiz, 'Una guía', 'guia.html')
        p = self.ctx.new_page()
        p.set_viewport_size({'width': 1500, 'height': 900})  # con la columna de las herramientas
        p.goto(f'{self.srv.origen}/p/{reg.token}/guia.html')
        nombres = p.locator('.sf-lista .sf-ir-pendiente .sf-ir-nombre').all_inner_texts()
        self.assertEqual(nombres, ['Aprobar las propuestas de octubre.', 'Decidir cómo se instala el kanban.',
                                   'Crear develop si no la hay', 'Escribir la configuración antes'])
        self.assertEqual(p.locator('.sf-lista .sf-ir-pendiente .sf-ir-estado').first.inner_text(), 'Sin contestar')
        # Desde la lista: abre su campo junto al punto; se escribe y se envía como las demás.
        p.locator('.sf-lista .sf-ir-pendiente').nth(1).click()
        campo = p.locator('#pendiente li').nth(1).locator('textarea')
        campo.wait_for(state='visible')
        campo.fill('con el MCP propio')
        self.assertEqual(p.locator('.sf-lista .sf-ir-pendiente .sf-ir-estado').nth(1).inner_text(), 'Pendiente envío')
        p.locator('.sf-enviar').click()
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 1))
        cuerpo = json.loads(self.peticiones()[0]['cuerpo'])
        self.assertIn('- Pendiente «Decidir cómo se instala el kanban» (sección «Pendiente»): «con el MCP propio».', cuerpo['texto'])
        self.assertNotIn('Sin responder', cuerpo['texto'])
        self.assertEqual([(r['libre'], r['matiz']) for r in cuerpo['respuestas']], [(True, 'con el MCP propio')])
        p.wait_for_function("[...document.querySelectorAll('.sf-ir-pendiente .sf-ir-estado')][1].textContent === 'Enviada'")
        # En la copia guardada no queda nada de esto.
        self.assertEqual(p.evaluate("(() => { const c = document.documentElement.cloneNode(true); "
                                    "window.alCopiarDocumento.forEach(f => f(c)); return c.querySelectorAll('.sf-pendiente').length; })()"), 0)

    def test_desde_el_disco_salen_en_la_lista_sin_controles(self):
        md = self.raiz / 'guia.md'
        generar(md, MD_PENDIENTES)
        p = self.ctx.new_page()
        p.goto(md.with_suffix('.html').as_uri())
        self.assertEqual(p.locator('.sf-lista .sf-ir-pendiente').count(), 4)
        self.assertEqual(p.locator('.sf-contestar, .sf-pendiente').count(), 0)


MD_INSITU = """---
tipo: Página de decisión
version: 1
---
# Títulos

## Elige | Los ejemplos | Elige {#elige}

### Ejemplo A {: #ejemplo-a data-pregunta="p1" data-opcion="A"}

Un título largo y explicado.

### Ejemplo B {: #ejemplo-b data-pregunta="p1" data-opcion="B"}

Corto.

::: preguntas 1

### Qué título (1) {recomendada=B} {: #p1}

Opción A
:   **Largo.**

Opción B
:   **Corto.**

:::

<div class="vista" data-pregunta="fondo" data-opcion="1" data-titulo="Qué fondo">Fondo claro</div>

<div class="vista" data-pregunta="fondo" data-opcion="2">Fondo oscuro</div>
"""


class PaginaDeDecision(Navegador):
    """Una página suelta que Claude prepara para decidir (p. ej. tres colores) lleva sus opciones y se contesta igual."""

    def test_la_plantilla_se_genera_y_se_contesta_como_un_informe(self):
        md = self.raiz / 'color.md'
        h = generar(md, PLANTILLA_DECISION.read_text(encoding='utf-8'), DECISION)
        self.assertIn('data-kit="tools/kit_documentos/respuestas.js"', h)
        self.assertIn('data-kit="skills/crear_documentos/assets/decision/decision.css"', h)
        self.assertEqual(h.split('<main')[1].count('<span class="muestra"'), 3)
        meta = json.loads(h.split('id="sf-documento">')[1].split('</script>')[0])
        self.assertEqual((meta['tipo'], meta['skill']), ('Página de decisión', ''))
        p, _ = self.srv.estado.registrar(md.with_suffix('.html'), self.raiz, 'Color', 'color.html')
        pagina = self.ctx.new_page()
        pagina.set_viewport_size({'width': 1500, 'height': 900})  # con la columna de las herramientas
        pagina.goto(f'{self.srv.origen}/p/{p.token}/color.html')
        # Sin escribir destino ni herramientas, las recomendadas del perfil: la barra con «Preguntas» (decisión 480).
        self.assertIn('data-herramientas="buscador', h)
        self.assertEqual(pagina.locator('.herr-respuestas .sf-lista .sf-ir').count(), 1)
        pagina.locator('#p1 .sf-elegir', has_text='Elegir C').click()
        pagina.locator('.sf-enviar').click()
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 1))
        texto = json.loads(self.peticiones()[0]['cuerpo'])['texto']
        self.assertTrue(texto.startswith('Respuestas al documento «Color del botón principal» (página de decisión, '
                                         'versión 1), enviadas desde la página:'), texto)
        self.assertIn('- Qué color lleva el botón principal (pregunta 1): C (Frambuesa).', texto)
        self.assertTrue(texto.endswith('Aplica la opción elegida y registra la decisión, si es una.'), texto)

    def test_se_elige_en_su_sitio(self):
        """Cada opción se elige en su propio ejemplo («Elegir esta»), queda marcada allí y en la ficha, el matiz va junto a
        ella y llega al chat como las demás; una pregunta sin ficha sale igual en «Preguntas»."""
        md = self.raiz / 'sitio.md'
        generar(md, MD_INSITU, DECISION)
        p, _ = self.srv.estado.registrar(md.with_suffix('.html'), self.raiz, 'Sitio', 'sitio.html')
        pagina = self.ctx.new_page()
        pagina.set_viewport_size({'width': 1500, 'height': 900})
        pagina.goto(f'{self.srv.origen}/p/{p.token}/sitio.html')
        nombres = pagina.locator('.herr-respuestas .sf-lista .sf-ir-nombre').all_inner_texts()
        self.assertEqual(nombres, ['Qué título', 'Qué fondo'])
        # La ficha tiene sus opciones; el ejemplo B, en su sitio, lleva «Elegir esta» en su cabecera.
        pagina.locator('#ejemplo-b .sf-elegir-insitu').click()
        self.assertEqual(pagina.locator('#p1 .sf-estado').inner_text(), 'Pendiente envío · B')
        self.assertEqual(pagina.locator('#p1 .sf-elegir[aria-pressed="true"]').inner_text(), 'Elegida B')
        self.assertIn('sf-elegida-insitu', pagina.locator('#ejemplo-b').get_attribute('class'))
        caja = pagina.locator('.sf-caja-insitu').first
        self.assertTrue(caja.is_visible())
        caja.locator('textarea').fill('más corto')
        self.assertEqual(pagina.locator('#p1 .sf-matiz textarea').input_value(), 'más corto')
        # La pregunta sin ficha: sus dos bloques; se elige el segundo, al pie del bloque.
        pagina.locator('.vista[data-opcion="2"] .sf-elegir-insitu').click()
        self.assertEqual(pagina.locator('.herr-respuestas .sf-ir-estado').nth(1).inner_text(), 'Pendiente envío')
        pagina.locator('.sf-enviar').click()
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 1))
        texto = json.loads(self.peticiones()[0]['cuerpo'])['texto']
        self.assertIn('- Qué título (pregunta 1): B, la recomendada (Corto). Matiz: «más corto».', texto)
        self.assertIn('- Qué fondo: 2 (Fondo oscuro).', texto)

    def test_desde_el_disco_dice_como_contestarla(self):
        md = self.raiz / 'color.md'
        generar(md, PLANTILLA_DECISION.read_text(encoding='utf-8'), DECISION)
        pagina = self.ctx.new_page()
        pagina.goto(md.with_suffix('.html').as_uri())
        self.assertEqual(pagina.locator('.sf-barra').inner_text().strip(), 'Para contestar, ábrela desde Claude.')
        self.assertEqual(pagina.locator('.sf-elegir, .sf-enviar, .sf-copiar, .sf-matiz').count(), 0)


if __name__ == '__main__':
    unittest.main()
