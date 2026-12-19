"""Cada combinación de carpetas de un diagrama se dibuja la primera vez que se abre (skill diagramas, motor.js y
diagramas.js; tarea 550). Al cargar, solo lo que se ve; lo que se abre es idéntico a lo que se dibujaría de entrada, y
nada de lo que hacía la figura entera se pierde: imprimir, buscar, anotar, guardar, teclado, recorrido y comentarios. Al
generar y en comprobar_diagramas.py se dibujan todas: el fallo de una cerrada sale ahí.

    python -I -X utf8 -m pytest -q plugins/sf/tests/test_carpetas_al_abrirlas.py
"""
import contextlib
import io
import re
import sys
import time
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / 'skills' / 'diagramas' / 'scripts')]
import comprobar_diagramas as cd  # noqa: E402
import generar_diagrama as gd  # noqa: E402
from test_dibujo_al_generar import ANTES, Caso, hay_navegador  # noqa: E402
from test_motor_diagramas import CASOS, NODE, modelo, motor  # noqa: E402
from test_respuestas import MD, Navegador, generar  # noqa: E402

FIGURA = '''tipo: proceso
titulo: Preparar un pedido
descripcion: Del aviso a la entrega.
opciones: cerrados
nodos:
  a1: Recibir | el aviso del cliente
  a2: Apuntar | en la hoja
  b1: Apartar | del estante
  b2: Embalar | con su etiqueta | nuevo
  c1: Cargar | en la furgoneta
  c2: Entregar | zanahorias en mano
zonas:
  za: OFICINA | a1, a2
  zb: ALMACÉN | b1, b2
  zc: REPARTO | c1, c2
flechas:
  inicio > a1
  a1 > a2
  a2 > b1: LISTA | flujo
  b1 > b2
  b2 > c1: CAJA | flujo
  c1 > c2
fichas:
  a1: Llega por teléfono.
  b1: De uno en uno.
  c2: Firma quien lo recibe.
recorrido:
  a1: Empieza aquí.
  b2 > c1: Ya embalado.
  c2: Y acaba aquí.
'''
VISTAS = {'cerrado', 'b0', 'b1', 'b2', 'b0-1', 'b0-2', 'b1-2', 'todo'}
PENDIENTES = "[...document.querySelectorAll('.d-vista[data-pendiente]')].map(d => d.dataset.vista)"
VISTA = "document.querySelector('.d-vista:not([hidden])').dataset.vista"
# Lo de cada combinación, sin las marcas que pone y quita el uso (d-on…).
CONTENIDO = r"""() => Object.fromEntries([...document.querySelectorAll('.d-vista')].map(d => [d.dataset.vista,
  d.innerHTML.replace(/ *\b(d-on|d-vecino|d-visto|d-entra)\b/g, '').replace(/ +"/g, '"').replace(/ data-marca="[^"]*"/g, '').replace(/-m-on\)/g, '-m)')]))"""


@unittest.skipUnless(NODE, 'sin Node')
class Identicas(unittest.TestCase):
    def test_abiertas_de_la_ultima_a_la_primera_la_figura_es_la_entera(self):
        """Carácter a carácter, en todas las figuras de referencia."""
        rutas = sorted(CASOS.glob('*.diagrama'))
        con = 0
        for p, r in zip(rutas, motor([{'modelo': gd.modelo_json(modelo(p)), 'abriendo': True} for p in rutas])):
            if 'entera' not in r:
                continue
            with self.subTest(p.name):
                con += 1
                self.assertGreater(r['pendientes'], 0)
                self.assertEqual(r['html'], r['entera'])
                self.assertEqual(r['nuevo'] == 'nuevo', r['conNuevo'])      # el botón «Solo lo nuevo», cuando salía
                ids = re.findall(r'\sid="([^"]+)"', r['html'])
                self.assertEqual(len(ids), len(set(ids)))
        self.assertGreater(con, 20)


class Anotar(unittest.TestCase):
    FIG = '<figure class="diagrama d-gen d-motor" id="{}"{}><script></script></figure>'

    def test_los_hechos_van_en_su_contenedor_en_lugar_de_los_de_antes(self):
        html = self.FIG.format('a', ' data-motor-vistas="viejo"') + self.FIG.format('b', '')
        out = cd.anotar(html, [['a', '[{"h":1}]']])
        self.assertEqual(out, self.FIG.format('a', ' data-motor-vistas="[{&quot;h&quot;:1}]"') + self.FIG.format('b', ''))
        self.assertEqual(cd.anotar(out), self.FIG.format('a', '') + self.FIG.format('b', ''))

    def test_dos_figuras_con_el_mismo_id_y_hechos_distintos_van_sin_ellos(self):
        html = self.FIG.format('a', '') * 2
        self.assertEqual(cd.anotar(html, [['a', '1'], ['a', '2']]), html)
        self.assertEqual(cd.anotar(html, [['a', '1'], ['a', '1']]).count('data-motor-vistas="1"'), 2)


@unittest.skipUnless(hay_navegador(), 'sin Playwright o sin navegador')
class EnLaPagina(Caso):
    def setUp(self):
        super().setUp()
        codigo, dice, self.html = self.generar(FIGURA, '--sin-comprobar')
        self.assertEqual(codigo, 0, dice)
        self.ruta = self.d / 'caso.html'
        pw = cd.playwright()
        self.nav = cd.navegador(pw.start())
        self.addCleanup(pw._playwright.stop if hasattr(pw, '_playwright') else pw.stop)
        self.addCleanup(self.nav.close)

    def abrir(self, ancho=1440, entera=False, ruta=None):
        p = self.nav.new_page(viewport={'width': ancho, 'height': 900})
        self.fallos = []
        p.on('pageerror', lambda e: self.fallos.append(str(e)))
        if entera:
            p.add_init_script(cd.ENTERO)
        p.goto((ruta or self.ruta).resolve().as_uri())
        return p

    def ver(self, p, sel):
        return next(x for x in p.locator(sel).all() if x.is_visible())

    def test_al_cargar_solo_lo_que_se_ve_y_lo_demas_al_abrirlo_una_vez(self):
        for ancho in (375, 1440):
            p = self.abrir(ancho)
            self.assertEqual(set(p.evaluate(PENDIENTES)), VISTAS - {'cerrado'})
            self.ver(p, '[data-nodo="_b1"]').click()
            self.assertEqual(p.evaluate(VISTA), 'b1')
            self.ver(p, '[data-nodo="_b0"]').click()
            self.assertEqual(p.evaluate(VISTA), 'b0-1')
            self.assertEqual(set(p.evaluate(PENDIENTES)), VISTAS - {'cerrado', 'b1', 'b0-1'})
            p.evaluate("document.querySelector('.d-vista[data-vista=\"b1\"] svg').marca = 1")
            self.ver(p, '.d-vista[data-vista="b0-1"] .d-zona-g[data-bloque="0"]').click()
            self.assertEqual(p.evaluate(VISTA), 'b1')
            self.assertEqual(p.evaluate("document.querySelector('.d-vista[data-vista=\"b1\"] svg').marca"), 1)    # la misma
            p.evaluate('sfMotor.completar()')
            self.assertEqual(p.evaluate(PENDIENTES), [])
            self.assertEqual(p.evaluate("(i => i.length - new Set(i).size)([...document.querySelectorAll('[id]')].map(e => e.id))"), 0)
            # con sus gestos puestos, cada una es como la de la página que las dibuja todas al cargar
            p.mouse.move(1, 1)
            self.assertEqual(p.evaluate(CONTENIDO), self.abrir(ancho, entera=True).evaluate(CONTENIDO))
            self.assertEqual(self.fallos, [])

    def test_sin_navegador_al_generar_se_dibujan_todas_al_cargar(self):
        self.ruta.write_text(cd.anotar(self.html), encoding='utf-8')
        p = self.abrir()
        self.assertEqual(p.evaluate(PENDIENTES), [])
        self.assertGreater(p.evaluate("document.querySelectorAll('.d-vista[data-vista=\"todo\"] svg').length"), 0)

    def test_al_imprimir_todo_abierto(self):
        p = self.abrir()
        p.pdf(path=str(self.d / 'a.pdf'))
        self.assertNotIn('todo', p.evaluate(PENDIENTES))
        p = self.abrir()
        p.emulate_media(media='print')
        # el navegador avisa del cambio de medio en el fotograma siguiente: se dibuja entonces
        p.locator('.d-vista[data-vista="todo"] svg:visible').first.wait_for()
        self.assertEqual(p.evaluate(VISTA), 'cerrado')                 # en pantalla, como estaba

    def test_teclado_foco_ficha_y_escape_en_una_recien_dibujada(self):
        p = self.abrir()
        activo = "(a => [a.closest('.d-vista').dataset.vista, a.dataset.nodo || 'zona ' + a.dataset.bloque])(document.activeElement)"
        self.ver(p, '[data-nodo="_b2"]').focus()
        p.keyboard.press('Enter')
        self.assertEqual(p.evaluate(activo), ['b2', 'zona 2'])
        nodo = self.ver(p, '.d-vista[data-vista="b2"] [data-nodo="c2"]')
        self.assertEqual((nodo.get_attribute('role'), nodo.get_attribute('aria-label')), ('button', 'Entregar: ver su ficha'))
        nodo.focus()
        p.keyboard.press('Enter')
        self.assertIn('Firma quien lo recibe', p.locator('.d-hud').inner_text())
        self.assertEqual(nodo.get_attribute('aria-expanded'), 'true')
        p.keyboard.press('Escape')
        self.assertFalse(p.locator('.d-hud').is_visible())
        self.assertEqual(p.evaluate(activo), ['b2', 'c2'])
        self.ver(p, '.d-vista[data-vista="b2"] .d-zona-g[data-bloque="2"]').focus()
        p.keyboard.press('Enter')
        self.assertEqual(p.evaluate(activo), ['cerrado', '_b2'])

    def test_la_ficha_abierta_sigue_resaltada_en_la_que_se_abre(self):
        p = self.abrir()
        self.ver(p, '[data-nodo="_b0"]').click()
        self.ver(p, '.d-vista[data-vista="b0"] [data-nodo="a1"]').click()
        self.ver(p, '.d-vista[data-vista="b0"] [data-nodo="_b1"]').click()
        n = self.ver(p, '.d-vista[data-vista="b0-1"] [data-nodo="a1"]')
        self.assertIn('d-on', n.get_attribute('class'))
        self.assertEqual(n.get_attribute('aria-expanded'), 'true')

    def test_el_recorrido_dibuja_lo_que_le_falta_y_sigue_al_cambiar_de_carpetas(self):
        p = self.abrir()
        p.locator('.d-rec:not(.d-bloques-b):not(.d-nuevo-b)').click()
        self.assertEqual(p.evaluate(VISTA), 'todo')
        self.assertIn('d-on', self.ver(p, '.d-vista[data-vista="todo"] [data-nodo="a1"]').get_attribute('class'))
        p.keyboard.press('ArrowRight')
        # cerrar una carpeta abre una combinación sin dibujar: sale con el paso puesto
        self.ver(p, '.d-vista[data-vista="todo"] .d-zona-g[data-bloque="0"]').click()
        self.assertEqual(p.evaluate(VISTA), 'b1-2')
        self.assertTrue(p.evaluate("[...document.querySelectorAll('.d-vista[data-vista=\"b1-2\"] path.d-on')].some(f => f.dataset.de === 'b2' && f.dataset.a === 'c1')"))
        self.assertIn('d-vecino', self.ver(p, '.d-vista[data-vista="b1-2"] [data-nodo="b2"]').get_attribute('class'))
        p.locator('.d-hud .d-cerrar').click()
        self.assertEqual(p.locator('.d-on, .d-visto').count(), 0)

    def test_solo_lo_nuevo_sale_aunque_lo_nuevo_este_sin_dibujar(self):
        p = self.abrir()
        self.assertEqual(p.locator('.d-vista [data-nodo].nuevo').count(), 0)
        p.locator('.d-nuevo-b').click()
        self.ver(p, '[data-nodo="_b1"]').click()
        self.assertGreater(p.locator('.d-vista[data-vista="b1"] [data-nodo="b2"].nuevo').count(), 0)

    def test_la_ruta_de_un_comentario_abre_su_combinacion(self):
        ruta = "#caso > div:nth-child(%d) > svg:nth-child(2) > title:nth-child(1)"
        p = self.abrir()
        k = p.evaluate("[...document.querySelector('#caso').children].findIndex(e => e.dataset.vista === 'b0-2') + 1")
        self.assertIsNone(p.query_selector(ruta % k))
        p.evaluate('r => sfDiagramas.ensenar(r)', ruta % k)
        self.assertEqual(p.evaluate(VISTA), 'b0-2')
        self.assertIsNotNone(p.query_selector(ruta % k))


# El motor, con una combinación cerrada que no se puede dibujar.
ROTO = ("      verificar(Lv);\n", "      if (nombre === 'b0-1') throw new Error_('no cabe');\n      verificar(Lv);\n")


@unittest.skipUnless(hay_navegador(), 'sin Playwright o sin navegador')
class ElFalloDeUnaCerrada(Caso):
    def pagina(self, motor_roto=True):
        m = gd.modelo(gd.leer(FIGURA))
        m['id'] = 'caso'
        html = gd.pagina(m, 'tinta').replace('\r\n', '\n')
        self.assertEqual(html.count(ROTO[0]), 1)
        return html.replace(*ROTO) if motor_roto else html

    def test_sale_al_generar_y_no_toca_la_pagina_de_antes(self):
        salida = self.d / 'p.html'
        salida.write_text(ANTES, encoding='utf-8')
        entera = lambda ruta, vistas: cd.comprobar(ruta, [375], 6.5, exigir=True, vistas=vistas)
        for probar in (cd.probar_dibujo, entera):
            with self.assertRaisesRegex(cd.FiguraSinDibujar, 'la figura «caso»: no cabe'):
                cd.escribir_dibujada(self.pagina(), salida, probar)
            self.assertEqual(salida.read_text(encoding='utf-8'), ANTES)
            self.sin_restos()

    def test_sale_en_el_comprobador_y_tambien_unos_hechos_que_no_son_los_suyos(self):
        salida = self.d / 'p.html'
        with contextlib.redirect_stderr(io.StringIO()):
            cd.escribir_dibujada(self.pagina(False), salida)
        buena = salida.read_text(encoding='utf-8')
        self.assertEqual(cd.comprobar(salida, [375], 6.5)[0]['interaccion'], [])
        salida.write_text(buena.replace(*ROTO), encoding='utf-8')
        self.assertIn('el motor no ha dibujado la figura «caso»: no cabe', cd.comprobar(salida, [375], 6.5)[0]['interaccion'])
        salida.write_text(buena.replace('&quot;dx&quot;:0', '&quot;dx&quot;:1'), encoding='utf-8')
        self.assertIn('hay que volver a generarlo', ' '.join(cd.comprobar(salida, [375], 6.5)[0]['interaccion']))


class EnUnDocumento(Navegador):
    """Con las herramientas del documento: buscar, guardar y los comentarios."""

    def setUp(self):
        super().setUp()
        (self.raiz / 'diagramas').mkdir(exist_ok=True)
        self.poner(FIGURA)

    def poner(self, figura):
        (self.raiz / 'diagramas' / 'a.diagrama').write_text(figura, encoding='utf-8')
        generar(self.md, MD.replace('version: Versión', 'herramientas: recomendadas\nversion: Versión', 1)
                + '\n## El pedido | El pedido | Pedido {#pedido}\n\nUn diagrama.\n\n![](diagramas/a.diagrama)\n')

    def test_buscar_encuentra_lo_de_las_carpetas_sin_abrir_y_la_copia_las_lleva_todas(self):
        p, _ = self.abrir()
        p.wait_for_selector('.d-vista', state='attached')
        self.assertEqual(len(p.evaluate(PENDIENTES)), len(VISTAS) - 1)
        p.evaluate("""() => { const c = document.querySelector('input[name="buscar-documento"]'); c.value = 'zanahorias'; c.dispatchEvent(new Event('input')); }""")
        p.wait_for_function("document.querySelectorAll('mark.bd-hit, .bd-svg-hit').length > 0", timeout=5000)
        self.assertIn('El pedido', p.evaluate("document.querySelector('.bd-resultados').textContent"))
        q, _ = self.abrir()
        q.wait_for_selector('.d-vista', state='attached')
        q.evaluate("() => { window.showSaveFilePicker = async () => ({ createWritable: async () => ({ write: async t => { window.copia = t; }, close: async () => {} }) }); }")
        q.evaluate("document.querySelector('.dc-guardar').click()")
        q.wait_for_function('window.copia', timeout=5000)
        copia = q.evaluate('window.copia')
        self.assertNotIn('data-pendiente=', re.sub(r'<script.*?</script>', '', copia, flags=re.S))
        self.assertEqual(q.evaluate("t => [...new DOMParser().parseFromString(t, 'text/html').querySelectorAll('.d-vista')].filter(d => d.querySelector('svg')).length", copia), len(VISTAS))

    def test_la_casilla_de_los_chips_vale_aunque_solo_los_lleven_las_carpetas_cerradas(self):
        self.poner(FIGURA.replace('b1: Apartar | del estante', 'b1: Apartar | del estante | chip=A_MANO'))
        p, _ = self.abrir()
        p.wait_for_selector('.d-vista', state='attached')
        self.assertEqual(p.locator('.d-chip').count(), 0)
        chips = p.locator('input[data-dg="chips"]')
        self.assertFalse(chips.evaluate('c => c.disabled'))
        chips.evaluate('c => c.click()')
        p.evaluate("document.querySelector('#pedido').open = true")
        next(x for x in p.locator('[data-nodo="_b1"]').all() if x.is_visible()).click()
        self.assertTrue(next(x for x in p.locator('.d-vista[data-vista="b1"] .d-chip').all() if x.is_visible()))

    def test_el_sitio_comentado_en_una_carpeta_se_encuentra_al_volver_y_tras_ponerse_al_dia(self):
        p, _ = self.abrir()
        p.wait_for_selector('.herr-comentarios')
        visible = lambda sel: next(x for x in p.locator(sel).all() if x.is_visible())
        p.evaluate("document.querySelector('#pedido').open = true")
        visible('[data-nodo="_b2"]').click()
        visible('.d-vista[data-vista="b2"] [data-nodo="c2"] text').click(modifiers=['Control', 'Shift'])
        p.locator('.sf-cm-texto').fill('Cambia esta caja.')
        p.keyboard.press('Control+Enter')
        p.wait_for_selector('.sf-cm-ventana', state='detached', timeout=5000)

        def vuelve():
            p.wait_for_selector('.herr-comentarios .sf-cm-item-ir, .herr-comentarios .sf-cm-fila button', state='attached')
            self.assertEqual(p.evaluate(VISTA), 'cerrado')
            self.assertIn('b2', p.evaluate(PENDIENTES))
            p.evaluate("[...document.querySelectorAll('.herr-comentarios button')].find(b => b.title === 'Ir a este punto de la página').click()")
            self.assertEqual(p.evaluate(VISTA), 'b2')
            self.assertEqual(p.evaluate("document.querySelector('.sf-cm-destello').closest('[data-nodo]').dataset.nodo"), 'c2')

        p.reload()
        p.wait_for_selector('.d-vista', state='attached')
        vuelve()
        # Claude cambia el diagrama: la sección se sustituye sin recargar, con las carpetas otra vez por dibujar
        p.wait_for_function('window.sfActualizar && window.sfActualizar.conectada === true')
        p.evaluate('window.sinRecargar = true')
        p.evaluate("sessionStorage.setItem('sf-comentario-enviado:informe.html', String(Date.now()))")
        time.sleep(0.05)
        self.poner(FIGURA.replace('Del aviso a la entrega', 'Del aviso a la entrega, en el día'))
        p.wait_for_function("document.querySelector('figure.diagrama').textContent.includes('en el día')", timeout=20000)
        self.assertTrue(p.evaluate('window.sinRecargar === true'))
        vuelve()
        # y lo abierto en la figura nueva funciona
        visible('.d-vista[data-vista="b2"] [data-nodo="c2"]').click()
        self.assertIn('Firma quien lo recibe', p.locator('figure.diagrama .d-hud').inner_text())


if __name__ == '__main__':
    unittest.main()
