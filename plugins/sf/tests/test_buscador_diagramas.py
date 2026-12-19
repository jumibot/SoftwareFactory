"""El buscador del documento (tools/kit_documentos/herramientas.js) señala lo encontrado dentro de un diagrama sin tocar
sus textos (tarea 569): un <mark> no se pinta en un SVG y se llevaba el texto. Con rectángulos en una capa que se quita al
cerrar la búsqueda; las combinaciones de carpetas y las vistas en pestañas se enseñan al ir a un resultado.

    python -I -X utf8 -m pytest -q plugins/sf/tests/test_buscador_diagramas.py
"""
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / 'skills' / 'diagramas' / 'scripts')]
import comprobar_diagramas as cd  # noqa: E402
from test_carpetas_al_abrirlas import FIGURA  # noqa: E402
from test_dibujo_al_generar import EJEMPLOS, Caso, hay_navegador  # noqa: E402

BUSCAR = """q => { const c = document.querySelector('input[name="buscar-documento"]'); c.value = q; document.querySelector('.bd-cuenta').textContent = ''; c.dispatchEvent(new Event('input')); }"""
SVGS = "[...document.querySelectorAll('svg')].map(s => s.outerHTML).join('\\n')"
# Lo que ve el lector de cada <text>: su caja, con el texto tal cual.
# La búsqueda (que arranca con retardo) ya contó, o ya limpió si estaba vacía y todas las capas que se ven tienen sus rectángulos.
RECTANGULOS = """hay => (hay ? !!document.querySelector('.bd-cuenta').textContent : !document.querySelector('.bd-svg-hit, mark.bd-hit')) && [...document.querySelectorAll('.bd-svg-hit')].every(g => !g.ownerSVGElement.getClientRects().length || g.closest('[hidden]') || g._texto.matches('.d-plegado') || g.querySelector('rect'))"""
ANCHO = """t => [...document.querySelectorAll('svg text')].filter(x => x.textContent === t && x.getClientRects().length).map(x => x.getBBox().width)"""


@unittest.skipUnless(hay_navegador(), 'sin Playwright o sin navegador')
class BuscarEnUnDiagrama(Caso):
    def setUp(self):
        super().setUp()
        archivos = [EJEMPLOS / n for n in ('arquitectura.diagrama', 'red.diagrama', 'infraestructura.diagrama')]
        for n in ('red-logica', 'red-topologica', 'red-flujo'):             # las otras vistas de red.diagrama, junto a él
            (self.d / f'{n}.diagrama').write_text((EJEMPLOS / f'{n}.diagrama').read_text(encoding='utf-8'), encoding='utf-8')
        (self.d / 'pedido.diagrama').write_text(FIGURA, encoding='utf-8')       # con carpetas: cada combinación se dibuja aparte
        archivos.append(self.d / 'pedido.diagrama')
        # una caja desplegada con una línea en dos <tspan>
        red = archivos[1].read_text(encoding='utf-8')
        archivos[1] = self.d / 'datos' / 'red.diagrama'
        archivos[1].parent.mkdir()
        archivos[1].write_text(red.replace('  nginx: nginx | sirve la web | icono=proxy', '  nginx: nginx | icono=contenedor | lineas=img servidor:1.27 | desplegada'), encoding='utf-8')
        codigo, dice, _ = self.documento('Oficina, en el texto.\n\nUna tilde: ALMACEN.', *archivos)
        self.assertEqual(codigo, 0, dice)
        pw = cd.playwright()
        self.pw = pw.start()
        self.addCleanup(self.pw.stop)
        self.nav = cd.navegador(self.pw)
        self.addCleanup(self.nav.close)
        self.p = self.nav.new_page(viewport={'width': 1440, 'height': 900})
        self.fallos = []
        self.p.on('pageerror', lambda e: self.fallos.append(str(e)))
        self.p.goto((self.d / 'doc.html').resolve().as_uri())
        self.p.wait_for_selector('input[name="buscar-documento"]', state='attached')

    def tearDown(self):
        self.assertEqual(self.fallos, [])

    def buscar(self, q):
        self.p.evaluate(BUSCAR, q)
        self.p.wait_for_function(RECTANGULOS, arg=bool(q.strip()))          # buscó (con retardo) y colocó los rectángulos en el siguiente fotograma

    def test_el_texto_no_cambia_y_al_cerrar_la_busqueda_el_svg_queda_como_estaba(self):
        p = self.p
        self.buscar('zz')                                                   # buscar dibuja las combinaciones que faltaban: se parte de ahí
        self.buscar('')
        antes = p.evaluate(SVGS)
        ancho = p.evaluate(ANCHO, 'OFICINA')
        self.assertTrue(ancho and ancho[0] > 30)
        self.buscar('oficina')
        self.assertEqual(p.evaluate(ANCHO, 'OFICINA'), ancho)               # antes pasaba a 0
        self.assertGreater(p.locator('.bd-svg-hit').count(), 0)
        self.assertEqual(p.evaluate("[...document.querySelectorAll('svg mark')].length"), 0)
        self.assertGreater(p.evaluate("[...document.querySelectorAll('.bd-svg-hit')].filter(g => g.querySelector('rect')).length"), 0)
        self.buscar('')
        self.assertEqual(p.locator('.bd-svg-hit').count(), 0)
        self.assertEqual(p.evaluate(SVGS), antes)
        self.buscar('almacen')                                              # otra búsqueda y vuelta
        self.buscar('')
        self.assertEqual(p.evaluate(SVGS), antes)

    def test_el_resultado_actual_se_distingue_y_el_mismo_texto_de_las_combinaciones_cuenta_una_vez(self):
        p = self.p
        self.buscar('embalar')                                              # la caja «Embalar» de las 8 combinaciones, en 3 anchos
        copias = p.locator('.bd-svg-hit').count()
        grupos = p.evaluate("[...document.querySelectorAll('.bd-svg-hit')].filter(g => g._grupo[0] === g).length")
        self.assertGreater(copias, 3)
        self.assertEqual(grupos, 1)
        n = int(p.evaluate("document.querySelector('.bd-cuenta').textContent").split()[0])
        for _ in range(n):
            p.locator('.bd-sig').click()
            if p.locator('.bd-svg-hit.actual').count():
                break
        self.assertEqual(p.locator('.bd-svg-hit.actual').count(), copias)    # todas las copias, la actual
        grosor = p.evaluate("""() => { const g = document.querySelector('.bd-svg-hit.actual rect'), o = document.querySelector('.bd-svg-hit:not(.actual) rect') || g;
          return [getComputedStyle(g).strokeWidth, getComputedStyle(g).strokeDasharray]; }""")
        p.evaluate("document.querySelectorAll('.bd-svg-hit.actual').forEach(g => g.classList.remove('actual'))")
        normal = p.evaluate("(() => { const o = document.querySelector('.bd-svg-hit rect'); return [getComputedStyle(o).strokeWidth, getComputedStyle(o).strokeDasharray]; })()")
        self.assertNotEqual(grosor[0], normal[0])                           # no solo el color: grosor y trazo distintos
        self.assertNotEqual(grosor[1], normal[1])

    def test_ir_a_un_resultado_en_una_carpeta_cerrada_la_abre_y_lo_pinta_a_la_vista(self):
        p = self.p
        self.buscar('zanahoria')                                            # no existe: sin resultados
        self.buscar('catalogo de trabajo')                                  # texto de una caja, con tilde en el original
        n = int(p.evaluate("document.querySelector('.bd-cuenta').textContent").split()[0])
        self.assertGreaterEqual(n, 1)
        p.locator('.bd-sig').click()
        visibles = """() => [...document.querySelectorAll('.bd-svg-hit.actual')].filter(g => g.querySelector('rect') && g.ownerSVGElement.getClientRects().length && !g.closest('[hidden]'))
          .map(g => { const r = g.querySelector('rect').getBoundingClientRect(); return [r.width, r.height, r.top >= 0 && r.bottom <= innerHeight]; })"""
        # la página se desplaza con suavidad hasta el resultado: se espera a verlo, y se comprueba lo mismo
        p.wait_for_function("f => { const v = eval(f)(); return v.length && v[0][0] > 10 && v[0][2]; }", arg=visibles)
        v = p.evaluate(visibles)
        self.assertTrue(v and v[0][0] > 10 and v[0][2])

    def test_una_coincidencia_en_varios_tspan_o_textos_tambien_se_ve(self):
        p = self.p
        self.buscar('img servidor')                                         # <tspan>img </tspan><tspan>servidor:1.27</tspan>
        self.assertEqual(p.evaluate("document.querySelector('.bd-cuenta').textContent"), '2 resultados')   # en el dibujo y en su ficha
        p.locator('.bd-sig').click()
        self.assertGreaterEqual(p.evaluate("document.querySelector('.bd-svg-hit.actual').querySelectorAll('rect').length"), 2)   # un rectángulo por trozo
        self.assertGreater(p.locator('.bd-svg-hit').count(), 0)
        self.buscar('')
        self.assertEqual(p.locator('.bd-svg-hit').count(), 0)

    def test_una_vista_en_pestana_se_abre_al_ir_a_su_resultado(self):
        p = self.p
        self.buscar('')
        oculta = p.evaluate("""() => { const t = [...document.querySelectorAll('.vistas-panel[hidden] svg text')].find(x => x.textContent.trim().length > 4); return t && t.textContent.trim(); }""")
        self.assertTrue(oculta)
        self.buscar(oculta)
        n = int(p.evaluate("document.querySelector('.bd-cuenta').textContent").split()[0])
        for _ in range(n):
            p.locator('.bd-sig').click()
            if p.evaluate("""() => { const g = document.querySelector('.bd-svg-hit.actual'); return !!g && !g.closest('[hidden]') }"""):
                break
        else:
            self.fail('no se llegó a la vista')
        self.assertGreater(p.evaluate("document.querySelector('.bd-svg-hit.actual').querySelectorAll('rect').length"), 0)

    def test_guardar_con_una_busqueda_abierta_no_lleva_las_marcas(self):
        p = self.p
        self.buscar('oficina')
        p.evaluate("() => { window.showSaveFilePicker = async () => ({ createWritable: async () => ({ write: async t => { window.copia = t; }, close: async () => {} }) }); }")
        p.evaluate("document.querySelector('.dc-guardar').click()")
        p.wait_for_function('window.copia', timeout=5000)
        self.assertNotIn('class="bd-svg-hit', p.evaluate('window.copia'))


if __name__ == '__main__':
    unittest.main()
