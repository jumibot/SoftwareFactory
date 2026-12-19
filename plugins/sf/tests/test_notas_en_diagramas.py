"""Anotar o citar un texto dentro de un diagrama no lo hace desaparecer (tarea 573): un <mark> no se pinta en un SVG y se
llevaba el texto. La nota (herramientas.js) y la fuente que cita una referencia (lectura.js) se señalan con una capa de
rectángulos que no toca el texto; la de la nota se pulsa, destella, se conserva al guardar y se vuelve a poner si el
dibujo se rehace o cambia de ancho. Los documentos guardados con el <mark> viejo dentro del SVG se arreglan al abrirlos.

    python -I -X utf8 -m pytest -q plugins/sf/tests/test_notas_en_diagramas.py
"""
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / 'skills' / 'diagramas' / 'scripts')]
import comprobar_diagramas as cd  # noqa: E402
from test_carpetas_al_abrirlas import FIGURA  # noqa: E402
from test_dibujo_al_generar import Caso, hay_navegador  # noqa: E402

SVGS = "[...document.querySelectorAll('svg text')].map(t => t.innerHTML).join('|')"   # el texto de los diagramas
ANCHO = """t => [...document.querySelectorAll('svg text')].filter(x => x.textContent === t && x.getClientRects().length).map(x => x.getBBox().width)"""
# Selecciona el texto de un <text> visible del diagrama, como lo haría el lector, y pulsa «Anotar».
SELECCIONAR = """t => { const x = [...document.querySelectorAll('svg text')].find(x => x.textContent === t && x.getClientRects().length);
  const r = document.createRange(); r.selectNodeContents(x); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }"""
# Las capas de nota que se ven tienen ya sus rectángulos (y hay alguna).
CON_RECTANGULOS = "[...document.querySelectorAll('.nota-svg')].filter(g => g.querySelector('rect') && g.ownerSVGElement.getClientRects().length).length"
LISTA = "!!window.herramientasDocumento && !!document.querySelector('.dc-guardar')"
GUARDAR = """() => { window.showSaveFilePicker = async () => ({ createWritable: async () => ({ write: async t => { window.copia = t; }, close: async () => {} }) }); }"""


@unittest.skipUnless(hay_navegador(), 'sin Playwright o sin navegador')
class AnotarEnUnDiagrama(Caso):
    def abrir(self, ancho=1440, html=None):
        if html is None:
            (self.d / 'pedido.diagrama').write_text(FIGURA, encoding='utf-8')
            codigo, dice, _ = self.documento('Oficina, en el texto.\n\nUna fuente que lo dice.[[E1]](#src-E1 "Fuente"){: .ref}\n\n::: fuentes\n\nFuente uno.\n{: #src-E1}\n\n:::',
                                             self.d / 'pedido.diagrama')
            self.assertEqual(codigo, 0, dice)
            html = self.d / 'doc.html'
        pw = cd.playwright()
        self.pw = pw.start()
        self.addCleanup(self.pw.stop)
        self.nav = cd.navegador(self.pw)
        self.addCleanup(self.nav.close)
        self.p = self.nav.new_page(viewport={'width': ancho, 'height': 900})
        self.fallos = []
        self.p.on('pageerror', lambda e: self.fallos.append(str(e)))
        self.p.goto(Path(html).resolve().as_uri())
        self.p.wait_for_selector('input[name="buscar-documento"]', state='attached')
        self.p.wait_for_function(LISTA)
        return self.p

    def tearDown(self):
        self.assertEqual(self.fallos, [])

    def anotar(self, texto='OFICINA'):
        p = self.p
        p.evaluate(SELECCIONAR, texto)
        p.wait_for_selector('.boton-anotar:not([hidden])')
        p.locator('.boton-anotar').click()
        p.wait_for_function(CON_RECTANGULOS)

    def guardar(self):
        p = self.p
        p.evaluate(GUARDAR)
        p.evaluate("document.querySelector('.dc-guardar').click()")
        p.wait_for_function('window.copia', timeout=5000)
        return p.evaluate('window.copia')

    def test_anotar_un_texto_del_diagrama_lo_senala_sin_tocar_el_texto(self):
        p = self.abrir()
        ancho = p.evaluate(ANCHO, 'OFICINA')
        self.assertTrue(ancho and ancho[0] > 30)
        p.evaluate('window.sfMotor.completar(document)')                        # anotar dibuja las combinaciones que faltaban
        antes = p.evaluate(SVGS)
        self.anotar()
        self.assertEqual(p.evaluate(ANCHO, 'OFICINA'), ancho)                  # antes pasaba a 0
        self.assertEqual(p.evaluate("document.querySelectorAll('svg mark').length"), 0)
        self.assertGreater(p.evaluate("[...document.querySelectorAll('.nota-svg')].filter(g => g.querySelector('rect') && g.ownerSVGElement.getClientRects().length).length"), 0)
        self.assertEqual(p.evaluate(SVGS), antes)
        self.assertEqual(p.locator('li.nt-nota[data-id]').count(), 1)

    def test_pulsar_la_marca_lleva_a_su_nota_e_ir_a_ella_la_destella(self):
        p = self.abrir()
        self.anotar()
        p.keyboard.type('Una nota')
        p.evaluate("document.activeElement.blur()")
        p.evaluate("[...document.querySelectorAll('.nota-svg')].find(g => g.ownerSVGElement.getClientRects().length)._texto.scrollIntoView({ block: 'center', behavior: 'instant' })")
        c = p.evaluate("(() => { const r = [...document.querySelectorAll('.nota-svg rect')].find(r => r.ownerSVGElement.getClientRects().length).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        p.mouse.click(*c)
        self.assertTrue(p.evaluate("document.activeElement.matches('li.nt-nota textarea')"))
        p.evaluate("document.activeElement.blur()")
        p.evaluate("document.querySelector('.nt-ir').click()")
        self.assertGreater(p.locator('.nota-svg.destello').count(), 0)
        p.wait_for_function("!document.querySelector('.nota-svg.destello')")
        self.assertEqual(p.locator('.nota-svg.destello').count(), 0)

    def test_se_conserva_al_guardar_y_volver_a_abrir(self):
        p = self.abrir()
        self.anotar()
        copia = self.guardar()
        self.assertNotIn('<g class="nota-svg', copia)
        self.assertIn('"cita"', copia)
        guardado = self.d / 'guardado.html'
        guardado.write_text(copia, encoding='utf-8')
        p2 = self.nav.new_page(viewport={'width': 1440, 'height': 900})
        p2.on('pageerror', lambda e: self.fallos.append(str(e)))
        p2.goto(guardado.resolve().as_uri())
        p2.wait_for_selector('input[name="buscar-documento"]', state='attached')
        p2.wait_for_function(LISTA)
        p2.wait_for_function(CON_RECTANGULOS)
        self.assertEqual(p2.evaluate("document.querySelectorAll('svg mark').length"), 0)
        self.assertGreater(p2.evaluate("[...document.querySelectorAll('.nota-svg rect')].filter(r => r.ownerSVGElement.getClientRects().length).length"), 0)
        self.assertGreater(p2.evaluate(ANCHO, 'OFICINA')[0], 30)

    def test_un_documento_guardado_con_el_mark_viejo_dentro_del_svg_se_ve_bien(self):
        p = self.abrir()
        ancho = p.evaluate(ANCHO, 'OFICINA')
        copia = self.guardar()
        viejo = copia.replace('>OFICINA</text>', '><mark class="nota-cita" data-nota="x1">OFICINA</mark></text>', 1)
        self.assertNotEqual(viejo, copia)
        (self.d / 'viejo.html').write_text(viejo, encoding='utf-8')
        p2 = self.nav.new_page(viewport={'width': 1440, 'height': 900})
        p2.on('pageerror', lambda e: self.fallos.append(str(e)))
        p2.goto((self.d / 'viejo.html').resolve().as_uri())
        p2.wait_for_selector('input[name="buscar-documento"]', state='attached')
        p2.wait_for_function(LISTA)
        self.assertEqual(p2.evaluate("document.querySelectorAll('svg mark').length"), 0)
        self.assertEqual(p2.evaluate(ANCHO, 'OFICINA'), ancho)

    def test_al_rehacerse_el_dibujo_o_cambiar_de_ancho_la_marca_vuelve_a_ponerse(self):
        p = self.abrir()
        self.anotar()
        visibles = "[...document.querySelectorAll('.nota-svg')].filter(g => g.querySelector('rect') && g.ownerSVGElement.getClientRects().length).length"
        self.assertGreater(p.evaluate(visibles), 0)
        p.set_viewport_size({'width': 375, 'height': 800})
        p.wait_for_function(CON_RECTANGULOS)
        self.assertGreater(p.evaluate(visibles), 0)
        p.set_viewport_size({'width': 1440, 'height': 900})
        p.wait_for_function(CON_RECTANGULOS)
        self.assertGreater(p.evaluate(visibles), 0)
        # el motor rehace el dibujo: el SVG se sustituye por una copia nueva
        p.evaluate("""() => { const s = document.querySelector('.nota-svg').ownerSVGElement, v = s.parentElement;
          const fresco = s.cloneNode(true); fresco.querySelectorAll('.nota-svg').forEach(g => g.remove()); v.replaceChild(fresco, s); }""")
        p.wait_for_function(CON_RECTANGULOS)
        self.assertGreater(p.evaluate(visibles), 0)
        self.assertEqual(p.evaluate("document.querySelectorAll('svg mark').length"), 0)

    def test_la_marca_sigue_al_plegar_otra_carpeta_y_al_reabrir_con_otra_combinacion(self):
        p = self.abrir()
        p.evaluate('window.sfMotor.completar(document)')
        vistas = p.evaluate("[...document.querySelectorAll('figure.diagrama > .d-vista')].filter(v => [...v.querySelectorAll('svg text')].some(t => t.textContent === 'OFICINA')).map(v => v.dataset.vista)")
        self.assertGreater(len(vistas), 2)
        self.anotar()
        # el mismo texto en cada combinación de carpetas de la figura lleva su marca
        con = p.evaluate("[...document.querySelectorAll('figure.diagrama > .d-vista')].filter(v => v.querySelector('.nota-svg')).map(v => v.dataset.vista)")
        self.assertEqual(sorted(con), sorted(vistas))
        visible = "(() => { const v = [...document.querySelectorAll('figure.diagrama > .d-vista')].find(v => !v.hidden); return [...v.querySelectorAll('.nota-svg')].filter(g => g.querySelector('rect') && g.ownerSVGElement.getClientRects().length).length })()"
        otra = [v for v in vistas if p.evaluate("v => document.querySelector(`figure.diagrama > .d-vista[data-vista=\"${v}\"]`).hidden", v)][0]
        for v in (otra, vistas[0]):                                         # se pliega (o despliega) otra carpeta: otro dibujo, el mismo diagrama
            p.evaluate("v => window.sfDiagramas.ensenar(`figure.diagrama > .d-vista[data-vista=\"${v}\"]`)", v)
            p.wait_for_function(visible)
        copia = self.guardar()
        (self.d / 'otra.html').write_text(copia, encoding='utf-8')
        p2 = self.nav.new_page(viewport={'width': 1440, 'height': 900})
        p2.on('pageerror', lambda e: self.fallos.append(str(e)))
        p2.goto((self.d / 'otra.html').resolve().as_uri())
        p2.wait_for_function(LISTA)
        p2.evaluate("v => window.sfDiagramas.ensenar(`figure.diagrama > .d-vista[data-vista=\"${v}\"]`)", otra)
        p2.wait_for_function(visible)

    def test_modo_oscuro_y_movil_se_ve(self):
        p = self.abrir(ancho=375)
        self.anotar()
        for modo in ('oscuro', 'claro'):
            p.evaluate(f"document.documentElement.dataset.modo = '{modo}'")
            c = p.evaluate("(() => { const r = [...document.querySelectorAll('.nota-svg rect')].find(r => r.ownerSVGElement.getClientRects().length); const s = getComputedStyle(r); return [s.fill, s.fillOpacity, r.getBoundingClientRect().width]; })()")
            self.assertNotEqual(c[0], 'none')
            self.assertGreater(c[2], 5)

    def test_la_fuente_que_cita_una_referencia_dentro_de_un_diagrama_no_lo_borra(self):
        p = self.abrir()
        p.evaluate("""() => { const ref = document.querySelector('a.ref'), par = ref.closest('p');
          par.insertAdjacentHTML('afterbegin', '<svg id="mini" width="200" height="40" viewBox="0 0 200 40"><text x="5" y="25">Lo que respalda la fuente</text></svg> '); }""")
        ancho = p.evaluate("document.querySelector('#mini text').getBBox().width")
        p.locator('a.ref').first.focus()
        p.wait_for_function("document.querySelectorAll('#mini .fuente-svg rect').length")
        self.assertEqual(p.evaluate("document.querySelector('#mini text').getBBox().width"), ancho)
        self.assertEqual(p.evaluate("document.querySelectorAll('svg mark').length"), 0)
        self.assertGreater(p.evaluate("document.querySelectorAll('#mini .fuente-svg rect').length"), 0)
        p.locator('a.ref').first.blur()
        p.wait_for_function("!document.querySelector('.fuente-svg')")
        self.assertEqual(p.locator('.fuente-svg').count(), 0)


if __name__ == '__main__':
    unittest.main()
