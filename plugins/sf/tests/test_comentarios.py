"""Pruebas de los comentarios en la página (tools/kit_documentos/comentarios.js, tarea 475): Ctrl+Mayús+clic en una página conectada
abre una ventana para comentar un punto; al enviarlo llega a Claude por sf_proxy con la sección, el elemento y el texto
cercano; sin conexión se guarda y se envía al reconectar. Desde el disco no hace nada.

python -I -X utf8 -m pytest plugins/sf/tests/test_comentarios.py
"""
import http.client
import json
import re
import tempfile
import time
import unittest
from pathlib import Path

from test_respuestas import MD, Navegador, generar, INFORME
from test_sf_proxy import git


def cuerpo(peticion):
    return json.loads(peticion['cuerpo'])


class Generador(unittest.TestCase):
    def test_todo_documento_con_secciones_lleva_el_kit_y_sus_datos_una_sola_vez(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            md = Path(t) / 'informe.md'
            con = generar(md)
            sin = generar(md, '---\ndestino: proyecto\nherramientas: ninguna\nversion: Versión 1.0\n---\n# Un informe\n\n## Resumen | R | R {#resumen}\n\nTexto.\n')
        for h in (con, sin):
            self.assertIn('data-kit="tools/kit_documentos/comentarios.js"', h)
            self.assertIn('data-kit="tools/kit_documentos/comentarios.css"', h)
            self.assertEqual(h.count('id="sf-documento"'), 1)
        self.assertNotIn('data-kit="tools/kit_documentos/respuestas.js"', sin)


class Comentar(Navegador):
    def comentar(self, p, texto='Cambia este párrafo.', selector='#p7 .tarjeta-cuerpo p'):
        p.evaluate("document.querySelector('#p7').open = true")
        p.locator(selector).first.click(modifiers=['Control', 'Shift'])
        p.wait_for_selector('.sf-cm-ventana', state='visible')
        p.locator('.sf-cm-texto').fill(texto)

    def test_ctrl_clic_abre_la_ventana_con_el_sitio_y_escape_la_cierra(self):
        p, _ = self.abrir()
        self.comentar(p)
        self.assertEqual(p.locator('.sf-cm-marca').count(), 1)
        donde = p.locator('.sf-cm-donde').inner_text()
        self.assertIn('Por decidir ›', donde)
        self.assertIn('ficha de pregunta', donde)
        self.assertIn('› párrafo: Contexto.', donde)
        self.assertEqual(p.locator('.sf-cm-ventana').get_attribute('role'), 'dialog')
        self.assertTrue(p.evaluate("document.activeElement.classList.contains('sf-cm-texto')"))
        p.keyboard.press('Escape')
        self.assertEqual(p.locator('.sf-cm-ventana').count(), 0)
        self.assertEqual(p.locator('.sf-cm-marca').count(), 0)

    def test_un_clic_normal_no_abre_nada_y_desde_el_disco_tampoco(self):
        p, _ = self.abrir()
        p.evaluate("document.querySelector('#p7').open = true")
        p.locator('#p7 .tarjeta-cuerpo p').first.click()
        self.assertEqual(p.locator('.sf-cm-ventana').count(), 0)
        p.locator('#p7 .tarjeta-cuerpo p').first.click(modifiers=['Control'])   # Ctrl+clic solo, tampoco: hace falta Mayús
        self.assertEqual(p.locator('.sf-cm-ventana').count(), 0)
        disco = self.ctx.new_page()
        disco.goto(self.html.as_uri())
        disco.evaluate("document.querySelector('#p7').open = true")
        disco.locator('#p7 .tarjeta-cuerpo p').first.click(modifiers=['Control', 'Shift'])
        self.assertEqual(disco.locator('.sf-cm-ventana').count(), 0)

    def test_ctrl_intro_envia_con_el_sitio_exacto(self):
        p, _ = self.abrir()
        self.comentar(p, 'Mejor dos opciones.')
        p.keyboard.press('Control+Enter')
        self.assertTrue(self.esperar(lambda: any(x['camino'] == '/api/comentarios' for x in self.peticiones())))
        c = cuerpo([x for x in self.peticiones() if x['camino'] == '/api/comentarios'][0])
        self.assertEqual(c['comentario'], 'Mejor dos opciones.')
        self.assertEqual(c['sitio']['seccion'], {'titulo': 'Por decidir', 'ancla': '#por-decidir'})
        self.assertEqual(c['sitio']['dentro']['tipo'], 'ficha de pregunta')
        self.assertIn('Cómo se envía', c['sitio']['dentro']['texto'])
        self.assertEqual(c['sitio']['elemento'], {'tipo': 'párrafo', 'texto': 'Contexto.', 'id': ''})
        self.assertIn('Contexto', c['sitio']['cerca'])
        t = c['texto']
        self.assertTrue(t.startswith('Comentario desde la página «Un informe»'), t)
        self.assertIn('en «Por decidir» (#por-decidir) › «ficha de pregunta: Cómo se envía', t)
        self.assertIn('Mejor dos opciones.', t)
        p.wait_for_selector('.sf-cm-ventana', state='detached', timeout=4000)  # «Enviado a Claude.» y se cierra

    def test_abrir_otro_comentario_justo_tras_enviar_no_lo_cierra_ni_pierde_lo_escrito(self):
        p, _ = self.abrir()
        self.comentar(p, 'Uno.')
        p.keyboard.press('Control+Enter')
        p.wait_for_function("document.querySelector('.sf-cm-estado').textContent.includes('Enviado')")
        self.comentar(p, 'Otro a medias.', '#p7 .tarjeta-cuerpo')   # antes de los 0,9 s del cierre del primero
        time.sleep(1.5)
        self.assertEqual(p.locator('.sf-cm-ventana').count(), 1)
        self.assertEqual(p.locator('.sf-cm-texto').input_value(), 'Otro a medias.')

    def test_al_cerrarse_sola_tras_enviar_no_quita_el_foco_de_donde_ya_se_escribe(self):
        """Tarea 592: la ventana se cierra 0,9 s después de enviar; si ya se está en otro sitio, el foco se queda allí."""
        p, _ = self.abrir()
        self.comentar(p, 'Uno.')
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        area = p.locator('#p7 .sf-matiz textarea')
        area.wait_for(state='visible')
        p.locator('.sf-cm-texto').focus()
        p.keyboard.press('Control+Enter')
        p.wait_for_function("document.querySelector('.sf-cm-estado').textContent.includes('Enviado')")
        area.focus()
        p.keyboard.type('a medias')
        p.keyboard.press('Home')
        self.assertEqual(p.locator('.sf-cm-ventana').count(), 1)   # aún no se ha cerrado
        p.wait_for_selector('.sf-cm-ventana', state='detached', timeout=4000)
        p.keyboard.type('Sigo ')
        self.assertEqual(area.input_value(), 'Sigo a medias')

    def test_al_cerrarse_con_el_foco_dentro_lo_devuelve_a_donde_estaba(self):
        p, _ = self.abrir()
        p.evaluate("document.querySelector('#p7').open = true")
        for como in ('Control+Enter', 'Enviar', 'Escape'):
            with self.subTest(como):
                p.locator('#p7 .tarjeta-cabecera').focus()
                p.evaluate("() => { const r = document.querySelector('#p7 .tarjeta-cuerpo p'); comentariosDocumento.abrir({ target: r, clientX: 200, clientY: 200, pageX: 200, pageY: 200 }); }")
                p.locator('.sf-cm-texto').fill('Otro.')
                p.locator('.sf-cm-enviar').click() if como == 'Enviar' else p.keyboard.press(como)   # «Enviar» queda desactivado: el foco cae en la página
                p.wait_for_selector('.sf-cm-ventana', state='detached', timeout=4000)
                self.assertTrue(p.evaluate("document.activeElement.matches('#p7 .tarjeta-cabecera')"))

    def test_sin_conexion_se_guarda_y_se_envia_al_reconectar(self):
        p, _ = self.abrir()
        p.route('**/api/comentarios', lambda ruta: ruta.abort())
        self.comentar(p, 'Para luego.')
        p.locator('.sf-cm-enviar').click()
        p.wait_for_function("document.querySelector('.sf-cm-estado').textContent.includes('Sin conexión')")
        self.assertTrue(p.locator('.sf-cm-copiar').is_visible())
        self.assertEqual(len(p.evaluate("JSON.parse(localStorage.getItem('sf-comentarios:informe.html'))")), 1)
        self.assertIn('1 comentario sin enviar', p.locator('.sf-cm-pendientes').inner_text())
        self.assertEqual([x for x in self.peticiones() if x['camino'] == '/api/comentarios'], [])
        p.unroute('**/api/comentarios')   # vuelve la conexión: el reintento (cada 5 s) lo envía
        self.assertTrue(self.esperar(lambda: any(x['camino'] == '/api/comentarios' for x in self.peticiones()), 12))
        p.wait_for_selector('.sf-cm-pendientes', state='detached', timeout=4000)
        self.assertEqual(p.evaluate("JSON.parse(localStorage.getItem('sf-comentarios:informe.html'))"), [])


class RegeneradoEnOtraCarpeta(Navegador):
    """Tarea 531, de punta a punta: la página se abre desde la carpeta principal y el documento se regenera en un worktree."""

    def setUp(self):
        super().setUp()
        self.repo = self.raiz / 'repo'
        self.repo.mkdir()
        generar(self.repo / 'informe.md')
        git(self.repo, 'init', '-q', '-b', 'develop')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'uno')
        git(self.repo, 'worktree', 'add', '-q', '-b', 'sub', str(self.raiz / 'wt'))
        self.html = self.repo / 'informe.html'

    def abrir(self):
        c = http.client.HTTPConnection('127.0.0.1', self.srv.puerto, timeout=10)
        c.request('POST', '/_mod/registrar', json.dumps({'archivo': str(self.html), 'nombre': 'informe.html'}), {'X-SF-Clave': self.srv.clave})
        r = json.loads(c.getresponse().read())
        c.close()
        p = self.ctx.new_page()
        p.goto(r['url'])
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        p.evaluate("window.sinRecargar = true; document.querySelector('#p7').open = true")
        return p, r

    def regenerar(self, texto):
        generar(self.raiz / 'wt' / 'informe.md', MD.replace('version: Versión 1.2', 'version: Versión 1.3').replace('Contexto.', texto, 1))
        return time.monotonic()

    def ventana(self, p, texto):
        p.locator('#p7 .tarjeta-cuerpo p').first.click(modifiers=['Control', 'Shift'])
        p.locator('.sf-cm-texto').fill(texto)

    def test_comentar_regenerar_en_el_worktree_y_verlo_en_la_misma_pestana(self):
        p, r = self.abrir()
        self.ventana(p, 'Cambia el contexto.')
        p.keyboard.press('Control+Enter')
        self.assertTrue(self.esperar(lambda: bool(self.peticiones())))
        self.assertIn('con la ruta «informe.html»', cuerpo(self.peticiones()[0])['texto'])
        p.wait_for_selector('.sf-cm-ventana', state='detached', timeout=4000)
        # Claude contesta con la ruta de antes, «en curso»; el cambio llega en la otra carpeta.
        self.srv.estado.avisar('Lo cambio.', archivo=self.html, para='comentario', ref='c1', estado='en-curso')
        p.wait_for_function("document.querySelector('.sf-cm-lista').textContent.includes('En curso')", timeout=8000)
        t = self.regenerar('Contexto nuevo.')
        p.wait_for_function("document.querySelector('#p7 .tarjeta-cuerpo').textContent.includes('Contexto nuevo')", timeout=10000, polling=50)
        print(f'\nTIEMPO regenerado-visto: {time.monotonic() - t:.2f} s')
        self.assertTrue(p.evaluate('window.sinRecargar === true'))
        self.assertIn(r['token'], p.url)
        self.assertEqual(p.locator('.sf-toast-pregunta').count(), 0)
        # Sigue conectada: otro aviso, ahora con la ruta nueva, llega a su comentario y lo resuelve; y otro comentario se envía.
        self.assertTrue(p.evaluate('window.sfActualizar.conectada'))
        self.assertEqual(self.srv.estado.avisar('Ya está.', archivo=self.raiz / 'wt' / 'informe.html', para='comentario', ref='c1'), 1)
        p.wait_for_function("document.querySelector('.sf-cm-lista').textContent.includes('Ya está.')", timeout=8000)
        p.wait_for_function("document.querySelector('.sf-cm-lista').textContent.includes('Resuelto')", timeout=4000)
        self.ventana(p, 'Otro.')
        p.keyboard.press('Control+Enter')
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 2))

    def test_un_borrador_a_medias_se_conserva_y_no_pierde_el_foco(self):
        p, _ = self.abrir()
        self.ventana(p, 'Estoy escribiendo')
        self.regenerar('Contexto nuevo.')
        self.assertTrue(self.esperar(lambda: self.srv.estado.paginas[str(self.html)].archivo != self.html))
        p.wait_for_timeout(2500)
        p.keyboard.type(' esto')
        self.assertEqual(p.locator('.sf-cm-texto').input_value(), 'Estoy escribiendo esto')
        self.assertEqual(p.locator('.sf-toast-pregunta').count(), 0)
        self.assertIn('Contexto.', p.locator('#p7 .tarjeta-cuerpo').text_content())
        p.keyboard.press('Control+Enter')   # al enviarlo, se pone al día
        p.wait_for_function("document.querySelector('#p7 .tarjeta-cuerpo').textContent.includes('Contexto nuevo')", timeout=10000)
        self.assertTrue(p.evaluate('window.sinRecargar === true'))


class PonerseAlDia(Navegador):
    def cambiar(self, texto):
        time.sleep(0.05)   # que la fecha del archivo cambie
        generar(self.md, MD.replace('version: Versión 1.2', 'version: Versión 1.3').replace('Contexto.', texto, 1))

    def test_con_un_comentario_reciente_se_aplica_solo_por_secciones_sin_recargar(self):
        p, _ = self.abrir()
        p.evaluate('window.sinRecargar = true')
        p.evaluate("document.querySelector('#p7').open = true")
        p.locator('#p7 .tarjeta-cuerpo p').first.click(modifiers=['Control', 'Shift'])
        p.locator('.sf-cm-texto').fill('Cambia el contexto.')
        p.keyboard.press('Control+Enter')
        self.assertTrue(self.esperar(lambda: any(x['camino'] == '/api/comentarios' for x in self.peticiones())))
        p.wait_for_selector('.sf-cm-ventana', state='detached', timeout=4000)
        self.cambiar('Contexto nuevo, ya cambiado.')
        p.wait_for_function("document.querySelector('#p7 .tarjeta-cuerpo').textContent.includes('Contexto nuevo')", timeout=10000)
        self.assertEqual(p.locator('.sf-toast-pregunta').count(), 0)       # sin pedir permiso
        self.assertTrue(p.evaluate('window.sinRecargar === true'))          # sin recargar
        self.assertEqual(p.locator('details.seccion.sf-seccion-cambiada').count(), 1)   # y con un destello en lo que cambió

    def test_actualizar_justo_cuando_claude_vuelve_a_abrirla_acaba_en_la_direccion_nueva(self):
        """Tarea 566: entre dos consultas, la pestaña aún no sabe que su dirección ha cambiado."""
        p, vieja = self.abrir()
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        self.cambiar('Contexto nuevo, ya cambiado.')
        p.wait_for_selector('.sf-toast-pregunta', state='visible', timeout=12000)
        nueva, reutilizada = self.srv.estado.registrar(self.html, self.raiz, 'Un informe · Informe', 'informe.html')
        self.assertTrue(reutilizada)
        p.locator('.sf-toast-si').click()
        p.wait_for_function('t => window.SF && window.SF.token === t', arg=nueva.token, timeout=8000)
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true', timeout=8000)
        self.assertIn('Contexto nuevo', p.locator('#p7 .tarjeta-cuerpo').text_content())
        self.assertIsNone(self.srv.estado.anterior(vieja.token))   # y el token viejo deja de valer

    def test_reabierta_dos_veces_seguidas_va_a_la_ultima_direccion(self):
        p, vieja = self.abrir()
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        registrar = lambda: self.srv.estado.registrar(self.html, self.raiz, 'Un informe · Informe', 'informe.html')[0]
        registrar()
        p.wait_for_selector('.sf-toast-pregunta', state='visible', timeout=12000)   # ya conoce la primera dirección nueva
        ultima = registrar()
        p.locator('.sf-toast-si').click()
        p.wait_for_function('t => window.SF && window.SF.token === t', arg=ultima.token, timeout=8000)

    def test_si_su_token_ya_no_vale_se_queda_en_la_pagina_y_lo_dice(self):
        p, _ = self.abrir()
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        self.cambiar('Contexto nuevo, ya cambiado.')
        p.wait_for_selector('.sf-toast-pregunta', state='visible', timeout=12000)
        self.sin_pestana_viva()   # Claude la abre en otra pestaña: el token de esta no vale ya para nada
        self.srv.estado.registrar(self.html, self.raiz, 'Un informe · Informe', 'informe.html')
        p.locator('.sf-toast-si').click()
        p.wait_for_selector('.sf-toast:has-text("ya no está conectada")', timeout=8000)
        self.assertGreater(p.locator('details.seccion').count(), 0)
        self.assertFalse(p.evaluate('window.sfActualizar.conectada'))

    def test_tras_ponerse_al_dia_los_mensajes_dicen_la_version_que_se_ve(self):
        """Tarea 592: también la huella de las respuestas, que dice sobre qué versión se contestó."""
        huella = lambda: json.loads(re.search(r'id="sf-documento">(.*?)</script>', self.html.read_text(encoding='utf-8')).group(1))['huella']
        p, _ = self.abrir()
        vieja = huella()
        p.evaluate('window.sinRecargar = true')
        p.evaluate("sessionStorage.setItem('sf-comentario-enviado:informe.html', String(Date.now()))")   # se aplica solo
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        self.cambiar('Contexto nuevo.')
        self.assertNotEqual(huella(), vieja)
        p.wait_for_function("document.querySelector('#p7 .tarjeta-cuerpo').textContent.includes('Contexto nuevo')", timeout=10000)
        self.assertTrue(p.evaluate('window.sinRecargar === true'))
        p.evaluate("document.querySelector('#p7').open = true")
        p.locator('#p7 .tarjeta-cuerpo p').first.click(modifiers=['Control', 'Shift'])
        p.locator('.sf-cm-texto').fill('Otro.')
        p.keyboard.press('Control+Enter')
        p.wait_for_selector('.sf-cm-ventana', state='detached', timeout=4000)
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        p.locator('.sf-enviar').click()
        self.assertTrue(self.esperar(lambda: len(self.peticiones()) == 2))
        comentario, respuestas = map(cuerpo, self.peticiones())
        with self.subTest('comentario'):
            self.assertIn('versión 1.3', comentario['texto'].splitlines()[0])
        with self.subTest('respuestas'):
            self.assertEqual((respuestas['version'], respuestas['huella']), ('1.3', huella()))
            self.assertIn('la versión 1.3 generada de informe.md con la huella ' + huella(), respuestas['texto'])

    def test_dos_actualizaciones_no_duplican_escuchas(self):
        p, _ = self.abrir()
        p.evaluate('window.sinRecargar = true')
        p.evaluate("sessionStorage.setItem('sf-comentario-enviado:informe.html', String(Date.now()))")   # un comentario reciente: se aplica solo
        for k in (1, 2):
            self.cambiar('Contexto %d.' % k)
            p.wait_for_function("document.querySelector('#p7 .tarjeta-cuerpo').textContent.includes('Contexto %d.')" % k, timeout=10000)
        self.assertTrue(p.evaluate('window.sinRecargar === true'))
        p.evaluate("document.querySelector('#p7').open = true")
        # Elegir una opción una sola vez la marca; con las escuchas duplicadas se marcaría y se desmarcaría.
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        self.assertEqual(p.locator('#p7 .sf-estado').inner_text(), 'Pendiente envío · A')
        self.assertEqual(p.locator('#p7 .sf-elegir').count(), 2)
        self.assertEqual(p.locator('.plegar-tarjetas').count(), 1)        # el botón de plegar tarjetas no se duplica
        antes = p.evaluate("[...document.querySelectorAll('details.tarjeta.plegable')].map(d => d.open)")
        p.locator('.plegar-tarjetas').click()
        despues = p.evaluate("[...document.querySelectorAll('details.tarjeta.plegable')].map(d => d.open)")
        self.assertNotEqual(antes, despues)                                # un clic plega o despliega, una sola vez


MD_CON_HERRAMIENTAS = MD.replace('herramientas: ninguna', 'herramientas: buscador lectura cabecera tablas')


class ConHerramientas(Navegador):
    """Una página con la columna lateral de herramientas (comentarios y respuestas)."""

    def setUp(self):
        super().setUp()
        generar(self.md, MD_CON_HERRAMIENTAS)
        self.ctx.close()   # con columna lateral: una pantalla de 1500 px
        self.ctx = self.nav.new_context(viewport={'width': 1500, 'height': 900})
        self.ctx.grant_permissions(['clipboard-read', 'clipboard-write'])

    def comentar(self, p, texto='Cambia esto.'):
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')   # ya hizo su primera consulta
        p.evaluate("document.querySelector('#p7').open = true")
        p.locator('#p7 .tarjeta-cuerpo p').first.click(modifiers=['Control', 'Shift'])
        p.locator('.sf-cm-texto').fill(texto)
        p.keyboard.press('Control+Enter')
        self.assertTrue(self.esperar(lambda: any(x['camino'] == '/api/comentarios' for x in self.peticiones())))



class ClaudeEstaConEllo(ConHerramientas):
    """El indicador «Claude está con ello…» en la cabecera de la herramienta, también plegada (comentarios y respuestas)."""

    def test_tras_comentar_sale_en_la_cabecera_aun_plegada_y_acaba_con_el_aviso_de_claude(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p)
        ind = p.locator('.herr-comentarios .herr-cabecera .sf-trabajo')
        ind.wait_for(state='visible')
        self.assertEqual(ind.locator('.sf-trabajo-texto').inner_text(), 'Claude está con ello…')
        self.assertTrue(ind.locator('.sf-trabajo-barra').is_visible())
        self.assertEqual(ind.get_attribute('role'), 'status')
        self.assertEqual(p.locator('.herr-respuestas .sf-trabajo').is_visible(), False)   # solo en la suya
        p.locator('.herr-comentarios .herr-plegar').click()                                  # plegada, se sigue viendo
        self.assertTrue(ind.is_visible())
        # Llega un aviso de Claude para la página (la herramienta con «aviso»): termina, con su texto.
        self.srv.estado.avisar('Ya lo he cambiado: ahora son dos opciones.')
        p.wait_for_function("document.querySelector('.herr-comentarios .sf-trabajo-texto').textContent === 'Claude ha respondido.'", timeout=10000)
        self.assertEqual(ind.get_attribute('data-estado'), 'aviso')
        self.assertIn('Ya lo he cambiado', p.locator('.herr-comentarios .sf-cm-item-resp').inner_text())   # su respuesta, junto al comentario
        self.assertFalse(ind.locator('.sf-trabajo-barra').is_visible())

    def test_sin_nada_tras_un_rato_dice_sin_respuesta_todavia(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        p.evaluate('window.sfTrabajo.espera = 800')
        self.comentar(p)
        p.wait_for_function("document.querySelector('.herr-comentarios .sf-trabajo-texto').textContent === 'Sin respuesta todavía.'", timeout=6000)
        self.assertFalse(p.locator('.herr-comentarios .sf-trabajo-barra').is_visible())

    def test_otra_puesta_al_dia_no_lo_acaba_y_la_que_cita_el_comentario_si(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p)
        time.sleep(0.05)
        generar(self.md, MD_CON_HERRAMIENTAS.replace('version: Versión 1.2', 'version: Versión 1.3').replace('Contexto.', 'Contexto cambiado.', 1))
        p.wait_for_function("document.querySelector('#p7 .tarjeta-cuerpo').textContent.includes('Contexto cambiado')", timeout=12000)
        texto = "document.querySelector('.herr-comentarios .sf-trabajo-texto').textContent"
        self.assertEqual(p.evaluate(texto), 'Claude está con ello…')
        self.srv.estado.avisar('Hecho.', para='comentario', ref='c1')
        p.wait_for_function(f"{texto} === 'Claude ha respondido.'", timeout=10000)

    def test_las_respuestas_tambien_lo_enseñan_en_su_herramienta(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-respuestas .sf-elegir, .herr-respuestas', state='attached')
        p.evaluate("document.querySelector('#p7').open = true")
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        p.locator('.herr-respuestas .sf-enviar').click()
        ind = p.locator('.herr-respuestas .herr-cabecera .sf-trabajo')
        ind.wait_for(state='visible')
        self.assertEqual(ind.locator('.sf-trabajo-texto').inner_text(), 'Claude está con ello…')


DIAGRAMA = (Path(__file__).resolve().parents[1] / 'skills' / 'diagramas' / 'assets' / 'ejemplos' / 'arquitectura.diagrama')
SECCION_DIAGRAMA = '\n## Arquitectura | La arquitectura | Arquitectura {#arquitectura}\n\nUn diagrama.\n\n![](diagramas/a.diagrama)\n'


def diagrama_cambiado():
    """El diagrama de ejemplo con el texto de un nodo cambiado; falla al momento si ese texto ya no está."""
    texto = DIAGRAMA.read_text(encoding='utf-8')
    if 'Tienda web | instalada' not in texto:
        raise AssertionError('el diagrama de ejemplo ya no contiene «Tienda web | instalada»: elegir otro nodo en diagrama_cambiado()')
    return texto.replace('Tienda web | instalada', 'Tienda web | instalada y cambiada')


class ConDiagramas(Navegador):
    """Un diagrama nuevo o cambiado, puesto al día en la página abierta, se ve igual que en una carga entera."""

    def preparar(self, con_diagrama):
        (self.raiz / 'diagramas').mkdir(exist_ok=True)
        (self.raiz / 'diagramas' / 'a.diagrama').write_text(DIAGRAMA.read_text(encoding='utf-8'), encoding='utf-8')
        generar(self.md, MD + (SECCION_DIAGRAMA if con_diagrama else ''))

    def relleno(self, p):
        return p.evaluate("""() => {
            const vis = sel => [...document.querySelectorAll(sel)].find(e => e.getBoundingClientRect().width > 0);
            const caja = vis('figure.diagrama .d-caja'), nombre = vis('figure.diagrama .d-nn');
            return [getComputedStyle(caja).fill, getComputedStyle(nombre).fill, getComputedStyle(caja).strokeWidth];
        }""")

    def test_un_diagrama_nuevo_no_cabe_en_las_secciones_y_la_pagina_se_recarga_con_su_estilo(self):
        self.preparar(False)
        p, _ = self.abrir()
        p.evaluate('window.sinRecargar = true')
        p.evaluate("sessionStorage.setItem('sf-comentario-enviado:informe.html', String(Date.now()))")   # un comentario reciente: se aplica solo
        time.sleep(0.05)
        self.preparar(True)
        p.wait_for_selector('figure.diagrama .d-caja', state='attached', timeout=15000)
        self.assertFalse(p.evaluate('window.sinRecargar === true'), 'pedía estilos que la página no tenía: recarga entera')
        nueva = self.relleno(p)
        entera = self.ctx.new_page()
        entera.goto(p.url)
        entera.wait_for_selector('figure.diagrama .d-caja', state='attached')
        self.assertEqual(nueva, self.relleno(entera))
        self.assertNotIn('rgb(0, 0, 0)', nueva[:2])          # ni cajas ni letras negras: llevan el tema

    def test_un_diagrama_cambiado_se_sustituye_por_secciones_con_su_estilo_y_su_ficha(self):
        self.preparar(True)
        p, _ = self.abrir()
        p.wait_for_selector('figure.diagrama .d-caja', state='attached')
        antes = self.relleno(p)
        p.evaluate('window.sinRecargar = true')
        p.evaluate("sessionStorage.setItem('sf-comentario-enviado:informe.html', String(Date.now()))")
        time.sleep(0.05)
        texto = diagrama_cambiado()
        (self.raiz / 'diagramas' / 'a.diagrama').write_text(texto, encoding='utf-8')
        generar(self.md, MD + SECCION_DIAGRAMA)
        p.wait_for_function("document.querySelector('figure.diagrama').textContent.includes('instalada y cambiada')", timeout=15000)
        self.assertTrue(p.evaluate('window.sinRecargar === true'), 'se sustituye la sección, sin recargar')
        self.assertEqual(self.relleno(p), antes)
        hechos = p.locator('.sf-cambios-hechos').text_content()
        self.assertIn('diagrama «%s»' % re.search(r'^titulo:\s*(.+)$', DIAGRAMA.read_text(encoding='utf-8'), re.M).group(1).strip(), hechos)      # la figura, por su título y no por sus datos
        self.assertNotIn('{', hechos)
        # La figura nueva funciona: pulsar una caja abre su ficha en el HUD (diagramas.js la reinicializó).
        p.evaluate("[...document.querySelectorAll('figure.diagrama [data-nodo]')].find(e => e.getBoundingClientRect().width > 0).dispatchEvent(new MouseEvent('click', { bubbles: true }))")
        p.wait_for_function("[...document.querySelectorAll('figure.diagrama .d-hud')].some(h => !h.hidden)", timeout=5000)

    def test_reabierta_con_el_diagrama_cambiado_acaba_en_la_direccion_nueva_con_su_figura_y_su_ficha(self):
        """Con la tarea 566: Claude regenera el documento y lo vuelve a abrir (token nuevo); «Actualizar» pregunta la
        dirección, y en la página nueva el motor dibuja la figura y su ficha se abre."""
        self.preparar(True)
        p, vieja = self.abrir()
        p.wait_for_selector('figure.diagrama .d-caja', state='attached')
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        time.sleep(0.05)
        (self.raiz / 'diagramas' / 'a.diagrama').write_text(
            diagrama_cambiado(), encoding='utf-8')
        generar(self.md, MD + SECCION_DIAGRAMA)
        nueva, reutilizada = self.srv.estado.registrar(self.html, self.raiz, 'Un informe · Informe', 'informe.html')
        self.assertTrue(reutilizada)
        self.assertNotEqual(nueva.token, vieja.token)
        p.wait_for_selector('.sf-toast-pregunta', state='visible', timeout=12000)
        p.locator('.sf-toast-si').click()
        p.wait_for_function('t => window.SF && window.SF.token === t', arg=nueva.token, timeout=8000)
        self.assertIn(nueva.token, p.url)
        p.wait_for_selector('figure.diagrama .d-caja', state='attached')
        self.assertIn('instalada y cambiada', p.locator('figure.diagrama').text_content())
        self.assertEqual(p.locator('figure.d-motor, [data-motor-error]').count(), 0)     # dibujada, no su contenedor
        p.evaluate("document.querySelector('#arquitectura').open = true")
        p.locator('figure.diagrama [data-nodo]:visible').first.click()
        p.locator('figure.diagrama .d-hud:visible h4').wait_for(timeout=5000)
        p.keyboard.press('Escape')
        self.assertEqual(p.locator('figure.diagrama .d-hud:visible').count(), 0)

    def test_un_esquema_cambiado_se_dibuja_en_su_seccion_sin_recargar(self):
        md = MD + SECCION_DIAGRAMA
        (self.raiz / 'diagramas').mkdir(exist_ok=True)
        fuente, destino = DIAGRAMA.with_name('infraestructura.diagrama').read_text(encoding='utf-8'), self.raiz / 'diagramas' / 'a.diagrama'
        titulo = next(x for x in fuente.splitlines() if x.startswith('titulo:'))
        destino.write_text(fuente, encoding='utf-8')
        generar(self.md, md)
        p, _ = self.abrir()
        p.wait_for_selector('figure[data-esquema] svg [data-nodo], figure[data-esquema] svg rect', state='attached')
        p.evaluate('window.sinRecargar = true')
        p.evaluate("sessionStorage.setItem('sf-comentario-enviado:informe.html', String(Date.now()))")
        time.sleep(0.05)
        destino.write_text(fuente.replace(titulo, titulo + ' (cambiado)'), encoding='utf-8')
        generar(self.md, md)
        p.wait_for_function("document.querySelector('figure[data-esquema] svg title').textContent.includes('(cambiado)')", timeout=15000)
        self.assertTrue(p.evaluate('window.sinRecargar === true'), 'se sustituye la sección, sin recargar')
        self.assertTrue(p.evaluate("!!document.querySelector('figure[data-esquema]')._esq && document.querySelectorAll('figure[data-esquema] svg rect').length > 0"))
        self.assertIsNone(p.locator('figure[data-esquema]').first.get_attribute('data-motor-error'))


class Avisos(ConHerramientas):
    """El aviso de Claude va a su herramienta: junto a su comentario, o a «Respuestas»; y «Comentarios» sale antes."""

    def test_comentarios_va_encima_de_respuestas(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.assertTrue(p.evaluate("document.querySelector('.herr-comentarios').compareDocumentPosition(document.querySelector('.herr-respuestas')) & Node.DOCUMENT_POSITION_FOLLOWING"))

    def test_el_mensaje_lleva_la_referencia_y_el_aviso_con_ella_va_junto_a_su_comentario(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Primero.')
        envio = [x for x in self.peticiones() if x['camino'] == '/api/comentarios'][0]
        ref = cuerpo(envio)['ref'] if 'ref' in cuerpo(envio) else None
        texto = cuerpo(envio)['texto']
        import re
        ref = re.search(r'referencia (c\d+)', texto).group(1)
        self.assertIn('«para» = comentario y «ref» = ' + ref, texto)
        self.assertIn('mcp__sf__abrir_pagina', texto)
        self.srv.estado.avisar('Recibido: lo reviso.', None, None, 'comentario', ref)
        p.wait_for_function("document.querySelector('.herr-comentarios .sf-cm-item-resp') && document.querySelector('.herr-comentarios .sf-cm-item-resp').textContent === 'Claude: Recibido: lo reviso.'", timeout=10000)
        self.assertEqual(p.locator('.herr-comentarios .sf-trabajo').get_attribute('data-estado'), 'aviso')   # el indicador acaba
        self.assertEqual(p.locator('.herr-respuestas .sf-claude').is_visible(), False)                     # y no sale en «Respuestas»

    def test_un_aviso_para_respuestas_sale_en_respuestas(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-respuestas')
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        self.srv.estado.avisar('Registradas.', None, None, 'respuestas')
        p.wait_for_function("document.querySelector('.herr-respuestas .sf-claude').textContent === 'Registradas.'", timeout=10000)
        self.assertEqual(p.locator('.herr-comentarios .sf-cm-item-resp').count(), 0)

    def test_sin_para_va_al_ultimo_envio_pendiente(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Otro.')
        self.srv.estado.avisar('Hecho, sin más datos.')
        p.wait_for_function("document.querySelector('.herr-comentarios .sf-cm-item-resp') && document.querySelector('.herr-comentarios .sf-cm-item-resp').textContent === 'Claude: Hecho, sin más datos.'", timeout=10000)


class QuitarComentarios(ConHerramientas):
    """Quitar un comentario o todos de la lista y del navegador (no deshace nada en Claude), con «Deshacer» unos segundos."""

    def guardados(self, p):
        return p.evaluate("[JSON.parse(localStorage.getItem('sf-comentarios-enviados:informe.html') || '[]').length, JSON.parse(localStorage.getItem('sf-comentarios:informe.html') || '[]').length]")

    def test_quitar_uno_y_deshacer_y_limpiar_todos(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Uno.')
        p.wait_for_selector('.sf-cm-ventana', state='detached', timeout=4000)
        p.locator('#p7 .tarjeta-cuerpo p').first.click(modifiers=['Control', 'Shift'])
        p.locator('.sf-cm-texto').fill('Dos.')
        p.keyboard.press('Control+Enter')
        p.wait_for_function("document.querySelectorAll('.herr-comentarios .sf-cm-fila').length === 2", timeout=8000)
        self.assertEqual(self.guardados(p), [2, 0])
        # Una × quita ese comentario, de la lista y del navegador; «Deshacer» lo devuelve.
        p.locator('.herr-comentarios .sf-cm-quitar').first.click()
        self.assertEqual(p.locator('.herr-comentarios .sf-cm-fila').count(), 1)
        self.assertEqual(self.guardados(p), [1, 0])
        self.assertIn('Comentario quitado', p.locator('.sf-cm-deshacer').inner_text())
        p.locator('.sf-cm-deshacer-b').click()
        self.assertEqual(p.locator('.herr-comentarios .sf-cm-fila').count(), 2)
        self.assertEqual(self.guardados(p), [2, 0])
        # «Limpiar todos» quita los dos; no se envía nada más a Claude, que no se entera.
        enviadas = len([x for x in self.peticiones() if x['camino'] == '/api/comentarios'])
        p.locator('.sf-cm-limpiar').click()
        self.assertEqual(p.locator('.herr-comentarios .sf-cm-fila').count(), 0)
        self.assertEqual(self.guardados(p), [0, 0])
        self.assertEqual(len([x for x in self.peticiones() if x['camino'] == '/api/comentarios']), enviadas)

    def test_un_comentario_sin_enviar_se_quita_y_no_se_envia_al_reconectar(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        p.route('**/api/comentarios', lambda ruta: ruta.abort())
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        p.evaluate("document.querySelector('#p7').open = true")
        p.locator('#p7 .tarjeta-cuerpo p').first.click(modifiers=['Control', 'Shift'])
        p.locator('.sf-cm-texto').fill('Para luego.')
        p.locator('.sf-cm-enviar').click()
        p.wait_for_selector('.herr-comentarios .sf-cm-item-estado.sin-enviar')
        p.locator('.sf-cm-cerrar').click()
        self.assertEqual(self.guardados(p), [0, 1])
        p.locator('.herr-comentarios .sf-cm-quitar').first.click()
        self.assertEqual(self.guardados(p), [0, 0])
        self.assertEqual(p.locator('.sf-cm-pendientes').count(), 0)
        p.unroute('**/api/comentarios')
        time.sleep(6)   # pasa el reintento (cada 5 s): no hay nada que enviar
        self.assertEqual([x for x in self.peticiones() if x['camino'] == '/api/comentarios'], [])


class TarjetasPlegables(ConHerramientas):
    """Cada comentario de la lista se pliega por su cabecera (teclado y toque); los resueltos salen plegados, también al recargar."""

    def test_en_curso_hasta_que_se_aplica_la_version_nueva(self):
        """Tarea 517: un aviso con estado en-curso deja la tarjeta «En curso» (abierta, también al recargar); pasa a
        «Resuelto» cuando la página aplica una versión nueva vista después de ese aviso, no antes."""
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        self.comentar(p, 'Cambia el contexto.')
        chip = "(document.querySelector('.herr-comentarios .sf-cm-item-estado') || {}).textContent"
        self.srv.estado.avisar('Lo cambio: el contexto, más corto.', para='comentario', estado='en-curso')
        p.wait_for_function(f"{chip} === 'En curso'", timeout=10000)
        self.assertEqual(p.locator('.herr-comentarios .sf-cm-item-cab').first.get_attribute('aria-expanded'), 'true')
        self.assertTrue(p.locator('.herr-comentarios .sf-cm-item-estado.en-curso').is_visible())
        # El aviso con la lista de cambios (sin estado) no lo resuelve: sigue «En curso».
        self.srv.estado.avisar('Hecho: el contexto, más corto.', para='comentario')
        p.wait_for_function("(document.querySelector('.herr-comentarios .sf-cm-item-resp') || {}).textContent === 'Claude: Hecho: el contexto, más corto.'", timeout=10000)
        self.assertEqual(p.evaluate(chip), 'En curso')
        p.reload()   # sobrevive a recargar
        p.wait_for_function(f"{chip} === 'En curso'", timeout=10000)
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        time.sleep(0.3)   # que haya tomado la huella de lo que se ve
        # Llega la versión nueva y no se aplica todavía (sin comentario reciente, se ofrece): sigue «En curso».
        p.evaluate("sessionStorage.removeItem('sf-comentario-enviado:informe.html')")
        p.evaluate('window.sinRecargar = true')
        time.sleep(0.05)
        generar(self.md, MD_CON_HERRAMIENTAS.replace('version: Versión 1.2', 'version: Versión 1.3').replace('Contexto.', 'Contexto corto.', 1))
        p.wait_for_selector('.sf-toast-pregunta', state='visible', timeout=10000)
        self.assertEqual(p.evaluate(chip), 'En curso')
        p.locator('.sf-toast-si').click()
        p.wait_for_function(f"{chip} === 'Resuelto'", timeout=10000)
        self.assertTrue(p.evaluate('window.sinRecargar === true'))
        # Un aviso sin estado (solo una respuesta) resuelve al momento, como antes.
        self.comentar(p, 'Otra cosa.')
        self.assertTrue(self.esperar(lambda: sum(x['camino'] == '/api/comentarios' for x in self.peticiones()) == 2))
        p.wait_for_function(f"{chip} === 'Anotado'", timeout=10000)
        self.srv.estado.avisar('Entendido.', para='comentario')
        p.wait_for_function(f"{chip} === 'Resuelto'", timeout=10000)

    CHIPS = "[...document.querySelectorAll('.herr-comentarios .sf-cm-item-estado')].map(e => e.textContent).join()"

    def test_lo_que_pasa_mientras_se_recarga_sale_en_su_tarjeta(self):
        """Tarea 530: el estado lo da sf_proxy al cargar; antes, un aviso que llegaba durante la recarga se perdía."""
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Una pregunta.')
        self.comentar(p, 'Un cambio.')
        p.wait_for_function(f"{self.CHIPS} === 'Anotado,Anotado'", timeout=10000)
        p.goto('about:blank')   # la página no está cuando llegan los avisos
        self.srv.estado.avisar('Sí, es así.', para='comentario', ref='c1', estado='resuelto')
        self.srv.estado.avisar('Lo cambio, unos 2 minutos.', para='comentario', ref='c2', estado='en-curso')
        p.route('**/sf/estado', lambda ruta: ruta.abort())   # sin consultar: basta con lo que trae la página
        p.go_back()
        p.wait_for_function(f"{self.CHIPS} === 'En curso,Resuelto'", timeout=10000)
        self.assertEqual(p.locator('.herr-comentarios .sf-cm-item-resp').first.inner_text(), 'Claude: Lo cambio, unos 2 minutos.')
        p.unroute('**/sf/estado')
        # Se regenera con la página cerrada: al abrirla con un token nuevo enseña ya el cambio, y queda resuelto.
        p.close()
        self.sin_pestana_viva()
        time.sleep(0.05)
        generar(self.md, MD_CON_HERRAMIENTAS.replace('Contexto.', 'Contexto corto.', 1))
        self.srv.estado.avisar('Hecho.', para='comentario', ref='c2')
        p, _ = self.abrir()
        p.wait_for_function(f"{self.CHIPS} === 'Resuelto,Resuelto'", timeout=10000)

    NOTAS = "[...document.querySelectorAll('.herr-comentarios .sf-cm-item-nota')].map(e => e.textContent)"

    def regenerar(self, texto):
        time.sleep(0.05)
        generar(self.md, MD_CON_HERRAMIENTAS.replace('Contexto.', texto, 1))

    def test_otra_puesta_al_dia_no_resuelve_y_la_cita_que_llega_despues_si(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        for i, ref in enumerate(('c1', 'c2'), 1):
            self.comentar(p, f'Cambio {i}.')
            self.assertTrue(self.esperar(lambda: ref in self.srv.estado.comentarios.get('informe.html', {})))
            self.srv.estado.avisar('Lo cambio.', para='comentario', ref=ref, estado='en-curso')
        p.wait_for_function(f"{self.CHIPS} === 'En curso,En curso'", timeout=10000)
        p.evaluate('window.sinRecargar = true')
        self.regenerar('Contexto ajeno.')
        p.wait_for_function("(document.querySelector('.sf-cambios-hechos-titulo') || {}).textContent === 'Otra puesta al día'", timeout=12000)
        self.assertIn('siguen pendientes', p.locator('.sf-cambios-hechos .sf-toast-cita').inner_text())
        p.wait_for_function(f"{self.NOTAS}.every(t => t.includes('no ha dicho (todavía) que sea por este comentario'))", timeout=10000)
        self.assertEqual(p.evaluate(self.CHIPS), 'En curso,En curso')
        self.assertEqual(p.evaluate('window.sfTrabajo.estado.estado'), 'trabajando')   # tampoco cierra «Claude está con ello…»
        # La cita llega después de enseñarse: resuelve solo el suyo, y deja de ser «otra».
        self.srv.estado.avisar('Hecho.', para='comentario', ref='c1')
        p.wait_for_function(f"{self.CHIPS} === 'En curso,Resuelto'", timeout=10000)
        self.srv.estado.avisar('Hecho también.', para='comentario', ref='c2')
        p.wait_for_function(f"{self.CHIPS} === 'Resuelto,Resuelto'", timeout=10000)
        p.wait_for_function("document.querySelector('.sf-cambios-hechos-titulo').textContent === 'Lo que ha cambiado'", timeout=10000)
        self.assertFalse(p.locator('.sf-cambios-hechos .sf-toast-cita').is_visible())
        self.assertTrue(p.evaluate('window.sinRecargar === true'))

    def test_el_aviso_de_la_version_nueva_dice_a_que_comentario_responde(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        self.comentar(p, 'Más corto.')
        self.srv.estado.avisar('Lo cambio.', para='comentario', ref='c1', estado='en-curso')
        p.wait_for_function(f"{self.CHIPS} === 'En curso'", timeout=10000)
        p.evaluate("sessionStorage.removeItem('sf-comentario-enviado:informe.html')")   # sin comentario reciente, se ofrece
        self.regenerar('Contexto corto.')
        p.wait_for_selector('.sf-toast-pregunta .sf-toast-cita', state='visible', timeout=12000)
        self.assertIn('Otra puesta al día', p.locator('.sf-toast-pregunta .sf-toast-cita').inner_text())
        self.srv.estado.avisar('Hecho.', para='comentario', ref='c1')
        p.wait_for_function("document.querySelector('.sf-toast-pregunta .sf-toast-cita').textContent === 'Responde a tu comentario «Más corto.».'", timeout=10000)
        self.assertEqual(p.evaluate(self.CHIPS), 'En curso')   # citada, pero aún no se enseña
        self.assertIn('ya está en el documento', p.evaluate(self.NOTAS)[0])
        p.locator('.sf-toast-si').click()
        p.wait_for_function(f"{self.CHIPS} === 'Resuelto'", timeout=10000)

    def test_una_version_citada_que_se_ve_igual_tambien_resuelve(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        self.comentar(p, 'Un cambio.')
        self.srv.estado.avisar('Lo cambio.', para='comentario', ref='c1', estado='en-curso')
        p.wait_for_function(f"{self.CHIPS} === 'En curso'", timeout=10000)
        self.regenerar('Contexto.')   # el mismo HTML, escrito otra vez
        self.srv.estado.avisar('Ya estaba.', para='comentario', ref='c1')
        p.wait_for_function(f"{self.CHIPS} === 'Resuelto'", timeout=12000)

    PASAN = "m => { const r = Date.now; Date.now = () => r() + m * 60000; document.dispatchEvent(new Event('visibilitychange')); }"

    def nota(self, p, trozo):
        p.wait_for_function(f"t => ({self.NOTAS}[0] || '').includes(t)", arg=trozo, timeout=10000)

    def test_la_tarjeta_dice_en_que_va_con_su_estimacion_tambien_al_reabrir(self):
        """Tarea 528: anotado, en curso con lo que calcula Claude, pasado de lo previsto y resuelto."""
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Un cambio.')
        p.wait_for_function(f"{self.CHIPS} === 'Anotado'", timeout=10000)
        self.srv.estado.acusar(self.peticiones()[-1]['id'], 'en-el-chat')
        self.nota(p, 'Ha llegado a Claude hace un momento y espera a que lo tome.')
        self.srv.estado.avisar('Lo cambio.', para='comentario', ref='c1', estado='en-curso', estimacion=[5, 10])
        self.nota(p, 'Claude calcula de 5 a 10 min (lo dijo hace un momento).')
        p.close()
        self.sin_pestana_viva()
        p, _ = self.abrir()
        self.nota(p, 'Claude calcula de 5 a 10 min')
        p.evaluate(self.PASAN, 10)   # en el límite todavía no se ha pasado
        self.nota(p, 'Claude calcula de 5 a 10 min (lo dijo hace 10 min).')
        p.evaluate(self.PASAN, 4)
        self.nota(p, 'Tarda más de lo previsto: Claude calculó de 5 a 10 min, hace 14 min. Sigue en curso.')
        self.assertEqual(p.evaluate(self.CHIPS), 'En curso')
        self.srv.estado.avisar('Hecho.', para='comentario', ref='c1', estado='resuelto')
        p.wait_for_function(f"{self.CHIPS} === 'Resuelto'", timeout=10000)
        self.assertEqual(p.evaluate(self.NOTAS), [''])

    def test_la_tarjeta_dice_en_que_anda_el_subagente_y_la_cabecera_no_dice_que_ha_terminado(self):
        """Tarea 535."""
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Un cambio.')
        self.assertTrue(self.esperar(lambda: self.peticiones()))
        id_ = self.peticiones()[-1]['id']
        estado = self.srv.estado
        estado.avisar('Lo cambio.', para='comentario', ref='c1', estado='en-curso', estimacion=[5, 10])
        estado.poner_paso('informe.html', 'c1', 'cambiando')
        self.nota(p, 'Ahora está haciendo el cambio. Claude calcula de 5 a 10 min')
        estado.avisar('Claude ha acabado con lo que enviaste: si lo ha registrado…', id_=id_)   # acaba el turno del principal
        cabecera = lambda t: p.wait_for_function("t => document.querySelector('.herr-comentarios .sf-trabajo-texto').textContent === t", arg=t, timeout=10000)
        cabecera('Claude sigue con ello: mira su tarjeta.')
        estado.poner_paso('informe.html', 'c1', 'comprobando')
        self.nota(p, 'Ahora está comprobando el resultado.')
        self.assertEqual(p.evaluate(self.CHIPS), 'En curso')
        estado.poner_paso('informe.html', 'c1', None)   # acaba el subagente
        p.wait_for_function(f"{self.NOTAS}[0].startsWith('Claude calcula')", timeout=10000)
        estado.avisar('Hecho.', para='comentario', ref='c1', estado='resuelto')
        cabecera('Claude ha respondido.')
        self.assertEqual(p.evaluate(self.NOTAS), [''])

    def test_en_curso_sin_estimacion_y_sin_conexion(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Un cambio.')
        self.srv.estado.avisar('Lo cambio.', para='comentario', ref='c1', estado='en-curso')
        self.nota(p, 'Claude lo tomó hace un momento, sin decir cuánto tardará.')
        p.route('**/sf/estado', lambda ruta: ruta.abort())
        self.nota(p, 'no se sabe cómo va')
        p.unroute('**/sf/estado')
        self.nota(p, 'Claude lo tomó')

    def test_ponerse_al_dia_no_mueve_el_foco_ni_lo_desplazado(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        for i in range(1, 9):
            self.comentar(p, f'Cambio {i}.')
            self.assertTrue(self.esperar(lambda: f'c{i}' in self.srv.estado.comentarios.get('informe.html', {})))
        p.wait_for_function("document.querySelectorAll('.herr-comentarios .sf-cm-fila').length === 8")
        p.wait_for_function("JSON.parse(localStorage.getItem('sf-comentarios-enviados:informe.html')).every(c => c.t)", timeout=10000)   # ya los ha visto sf_proxy
        caja = """() => { let e = document.querySelector('.sf-cm-lista');
          while (e && !(e.scrollHeight > e.clientHeight + 40 && /auto|scroll/.test(getComputedStyle(e).overflowY))) e = e.parentElement;
          return e || document.scrollingElement; }"""
        p.evaluate(f"() => {{ window.caja = ({caja})(); window.fila = document.querySelectorAll('.sf-cm-fila')[5]; fila.querySelector('.sf-cm-item-donde').focus(); window.antes = [caja.scrollTop, scrollY]; }}")
        self.assertGreater(p.evaluate('antes[0]'), 0)   # hay algo desplazado que conservar
        donde = "(() => { const a = document.activeElement, li = a.closest('li'); return [a.className, li && li.dataset.clave, caja.scrollTop, scrollY].join(); })()"
        antes = p.evaluate(donde)
        self.assertTrue(antes.startswith('sf-cm-item-donde,c3,'), antes)
        p.evaluate(self.PASAN, 3)   # solo pasa el tiempo: la tarjeta es la misma
        self.nota(p, 'hace 3 min')
        self.assertTrue(p.evaluate('fila.isConnected'))
        self.assertEqual(p.evaluate(donde), antes)
        self.srv.estado.avisar('Lo cambio.', para='comentario', ref='c1', estado='en-curso', estimacion=[2, 2])   # la última: se pinta otra vez
        p.wait_for_function(f"{self.CHIPS}.endsWith('En curso')", timeout=10000)
        self.assertEqual(p.evaluate(donde), antes)

    def test_la_lista_de_preguntas_conserva_el_foco_al_repintarse(self):
        p, _ = self.abrir()
        p.evaluate("document.querySelector('#p7').open = true")
        p.locator('#p7 .sf-elegir', has_text='Elegir A').click()
        p.locator('.herr-respuestas .sf-enviar').click()
        p.wait_for_function("document.querySelector('#p7 .sf-estado').textContent === 'Enviada · A'")
        p.evaluate("() => { window.boton = document.querySelectorAll('.sf-ir')[1]; boton.focus(); }")
        self.srv.estado.acusar(self.peticiones()[-1]['id'], 'en-el-chat')
        p.wait_for_function('!boton.isConnected', timeout=10000)   # se ha pintado otra vez
        self.assertTrue(p.evaluate("document.activeElement === document.querySelectorAll('.sf-ir')[1]"))

    def test_a_375_de_ancho_la_nota_cabe_en_su_tarjeta(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Un cambio.')
        self.srv.estado.avisar('Lo cambio.', para='comentario', ref='c1', estado='en-curso', estimacion=[5, 10])
        self.nota(p, 'Claude calcula')
        p.set_viewport_size({'width': 375, 'height': 800})
        p.evaluate(self.PASAN, 30)
        self.nota(p, 'Tarda más de lo previsto')
        if not p.locator('.sf-cm-item-nota').is_visible():
            p.evaluate("document.querySelector('[aria-controls=herr-comentarios]').click()")   # en pantalla pequeña, tras su botón
        nota = p.locator('.sf-cm-item-nota')
        nota.wait_for(state='visible')
        self.assertTrue(nota.evaluate("e => { const r = e.getBoundingClientRect(), f = e.closest('li').getBoundingClientRect(); return r.left >= f.left && r.right <= f.right && f.right <= innerWidth && e.scrollWidth <= e.clientWidth; }"))
        self.assertLessEqual(p.evaluate('document.documentElement.scrollWidth'), 375)

    def test_sin_contestar_de_una_sesion_anterior_tampoco_promete_nada(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Una pregunta.')
        p.wait_for_function(f"{self.CHIPS} === 'Anotado'", timeout=10000)
        self.srv.estado.comentarios.clear()
        p.reload()
        self.nota(p, 'sesión anterior de Claude, que no llegó a contestarlo')

    def test_pasado_un_rato_la_cabecera_no_contradice_a_la_tarjeta(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        p.evaluate('window.sfTrabajo.espera = 1500')
        self.comentar(p, 'Un cambio.')
        self.srv.estado.avisar('Lo cambio.', para='comentario', ref='c1', estado='en-curso', estimacion=[5, 10])
        p.wait_for_function("document.querySelector('.herr-comentarios .sf-trabajo-texto').textContent === 'Sigue en curso: mira su tarjeta.'", timeout=12000)

    def test_en_curso_de_una_sesion_anterior_lo_dice(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Un cambio.')
        self.srv.estado.avisar('Lo cambio.', para='comentario', ref='c1', estado='en-curso')
        p.wait_for_function(f"{self.CHIPS} === 'En curso'", timeout=10000)
        self.srv.estado.comentarios.clear()   # lo que sabe un sf_proxy de otra sesión
        p.reload()
        p.wait_for_function(f"{self.NOTAS}[0].includes('sesión anterior')", timeout=10000)

    def test_sigue_igual_tras_relanzar_sf_proxy_y_lo_resuelto_aqui_no_vuelve_atras(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Un cambio.')
        self.srv.estado.avisar('Lo cambio.', para='comentario', ref='c1', estado='en-curso')
        p.wait_for_function(f"{self.CHIPS} === 'En curso'", timeout=10000)
        p.wait_for_function("JSON.parse(localStorage.getItem('sf-comentarios-enviados:informe.html'))[0].t > 0")
        foto, puerto = json.loads(json.dumps(self.srv.estado.instantanea())), self.srv.puerto
        self.parar()
        self.arrancar(puerto)
        self.assertEqual(self.srv.puerto, puerto)
        self.srv.estado.restaurar(foto)
        self.srv.estado.avisar('Hecho.', para='comentario', ref='c1', estado='resuelto')
        # En la prueba, el servidor viejo sigue atendiendo las conexiones ya abiertas (es un hilo, no un proceso que muere):
        # otro contexto, con lo que guardó el navegador, va por fuerza al nuevo.
        direccion, guardado = p.url, self.ctx.storage_state()
        self.ctx.close()
        self.ctx = self.nav.new_context(viewport={'width': 1500, 'height': 900}, storage_state=guardado)
        p = self.ctx.new_page()
        p.goto(direccion)
        p.wait_for_function(f"{self.CHIPS} === 'Resuelto'", timeout=10000)
        # Un estado más viejo que el de la página, o el de otro comentario con la misma referencia, no la cambia.
        p.evaluate("""() => {
          const c = JSON.parse(localStorage.getItem('sf-comentarios-enviados:informe.html'))[0];
          const decir = x => document.dispatchEvent(new CustomEvent('sf-comentarios', { detail: { c1: { estado: 'en-curso', respuesta: 'No.', ...x } } }));
          decir({ t: c.t - 1, id: c.id }); decir({ t: c.t + 1e6, id: c.id + 1 });
        }""")
        self.assertEqual(p.evaluate(self.CHIPS), 'Resuelto')

    def test_se_pliega_por_la_cabecera_y_el_resuelto_sale_plegado_tambien_al_recargar(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        self.comentar(p, 'Primero.')
        fila, cab = p.locator('.herr-comentarios .sf-cm-fila').first, p.locator('.herr-comentarios .sf-cm-item-cab').first
        fila.wait_for()
        self.assertEqual(cab.get_attribute('aria-expanded'), 'true')            # sin resolver, desplegado
        self.assertTrue(fila.locator('.sf-cm-item-donde').is_visible())
        cab.focus(); p.keyboard.press('Enter')                                   # con teclado
        self.assertEqual(cab.get_attribute('aria-expanded'), 'false')
        self.assertFalse(fila.locator('.sf-cm-item-donde').is_visible())
        self.assertTrue(fila.locator('.sf-cm-item-texto').is_visible())         # plegado, se sigue viendo su texto
        cab.click()
        self.assertEqual(cab.get_attribute('aria-expanded'), 'true')
        # Llega la respuesta de Claude: resuelto, se pliega solo.
        self.srv.estado.avisar('Hecho.')
        p.wait_for_function("(document.querySelector('.herr-comentarios .sf-cm-item-estado') || {}).textContent === 'Resuelto'", timeout=10000)
        self.assertEqual(p.locator('.herr-comentarios .sf-cm-item-cab').first.get_attribute('aria-expanded'), 'false')
        p.locator('.herr-comentarios .sf-cm-item-cab').first.click()             # se puede abrir para leer la respuesta
        self.assertTrue(p.locator('.herr-comentarios .sf-cm-item-resp').first.is_visible())
        p.reload()
        p.wait_for_selector('.herr-comentarios .sf-cm-fila')
        self.assertEqual(p.locator('.herr-comentarios .sf-cm-item-cab').first.get_attribute('aria-expanded'), 'false')
        self.assertTrue(p.locator('.herr-comentarios .sf-cm-fila').first.evaluate("e => e.classList.contains('plegada')"))
