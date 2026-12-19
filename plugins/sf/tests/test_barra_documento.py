"""La barra del documento (tools/kit_documentos/herramientas.js) es la misma en todos: engranaje, chincheta, plegar todo,
imprimir y «Guardar», con notas o sin ellas. Con la columna de herramientas (pantalla grande) va en su cabecera; sin
ella, en el menú, y «Plegar todo» e «Imprimir / PDF» ya no salen como botones de texto, sino solo como iconos de la barra.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_barra_documento.py"
"""
import tempfile
import unittest
from pathlib import Path

from test_respuestas import generar, navegador

MD = """---
destino: proyecto
herramientas: {herramientas}
version: Versión 1.0
{menu}---
# Un informe

## Resumen | R | R {{#resumen}}

Texto del resumen.

## Detalle | D | D {{#detalle}}

Texto del detalle.
"""

# Lo que se ve en la barra, de izquierda a derecha (la última clase de cada botón).
VISIBLES = """() => [...document.querySelectorAll('.barra-doc button')].filter(b => b.offsetParent !== null)
  .map(b => b.classList.contains('dc-guardar') ? 'guardar' : b.classList.contains('dc-config') ? 'config'
    : b.classList.contains('dc-anclar') ? 'chincheta' : b.classList.contains('dc-imprimir') ? 'imprimir' : 'plegar')"""
TEXTO_MENU = """() => [...document.querySelectorAll('.menu-botones > .plegar, .menu-botones > .imprimir')]
  .filter(b => b.offsetParent !== null).length"""


class Barra(unittest.TestCase):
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
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        raiz = Path(cls.tmp.name)
        cls.html = {}
        for nombre, herramientas, menu in (('sin-notas', 'buscador lectura', ''), ('con-notas', 'recomendadas', ''),
                                           ('sin-menu', 'buscador lectura', 'menu: no\n')):
            md = raiz / f'{nombre}.md'
            generar(md, MD.format(herramientas=herramientas, menu=menu))
            cls.html[nombre] = md.with_suffix('.html')

    @classmethod
    def tearDownClass(cls):
        cls.nav.close()
        cls.pw.stop()
        cls.tmp.cleanup()

    def abrir(self, nombre, ancho):
        p = self.nav.new_page(viewport={'width': ancho, 'height': 800})
        self.addCleanup(p.close)
        p.goto(self.html[nombre].as_uri())
        p.wait_for_selector('.barra-doc .dc-guardar')
        return p

    def test_con_la_columna_la_barra_es_la_misma_con_notas_o_sin_ellas(self):
        for nombre in ('sin-notas', 'con-notas'):
            with self.subTest(nombre):
                p = self.abrir(nombre, 1600)
                self.assertEqual(p.evaluate(VISIBLES), ['config', 'chincheta', 'plegar', 'imprimir', 'guardar'])
                self.assertEqual(p.evaluate(TEXTO_MENU), 0)

    def test_sin_la_columna_plegar_e_imprimir_van_solo_como_iconos(self):
        for nombre in ('sin-notas', 'con-notas'):
            with self.subTest(nombre):
                p = self.abrir(nombre, 1000)
                self.assertEqual(p.evaluate(VISIBLES), ['config', 'plegar', 'imprimir', 'guardar'])
                self.assertEqual(p.evaluate(TEXTO_MENU), 0)

    def test_el_icono_pliega_y_despliega_todo(self):
        p = self.abrir('sin-notas', 1000)
        abiertas = "() => [...document.querySelectorAll('details.seccion')].filter(d => d.open).length"
        icono = p.locator('.barra-doc .dc-atajo:not(.dc-imprimir)')
        antes = p.evaluate(abiertas)
        icono.click()
        self.assertNotEqual(p.evaluate(abiertas), antes)
        self.assertIn(icono.get_attribute('aria-label'), ('Plegar todo', 'Desplegar todo'))

    def test_sin_menu_el_engranaje_no_se_sale_de_la_pagina(self):
        for ancho in (1440, 375):
            for tema in ('light', 'dark'):
                with self.subTest(ancho=ancho, tema=tema):
                    p = self.abrir('sin-menu', ancho)
                    p.evaluate(f"document.documentElement.setAttribute('data-theme', '{tema}')")
                    izq = p.evaluate("document.querySelector('.dc-config').getBoundingClientRect().left")
                    self.assertGreaterEqual(izq, 0)


if __name__ == '__main__':
    unittest.main()
