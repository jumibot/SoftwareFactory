"""Pruebas del recurso «Figura explicada» de crear_documentos (decisión 491): «::: columnas figura [NN]» pone la
explicación a la izquierda y la figura a la derecha, fija mientras se lee; en pantalla estrecha y al imprimir, apiladas
con la figura primero.

python -I -X utf8 -m pytest plugins/sf/tests/test_figura_explicada.py
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GENERADOR = Path(__file__).resolve().parents[1] / 'skills' / 'crear_documentos' / 'scripts' / 'documento_a_html.py'

MD = """---
destino: proyecto
herramientas: ninguna
---
# Prueba de figura explicada

## Uno | Primera {{#uno}}

Entradilla.

::: columnas {opciones}

{explicacion}

|||

<figure class="vertical"><svg viewBox="0 0 400 300" width="400" height="300" role="img" aria-label="Caja"><rect x="10" y="10" width="380" height="280" style="fill:var(--fondo)"/></svg><figcaption>La figura.</figcaption></figure>

:::

Después.
"""

EXPLICACION = '\n\n'.join(f'**{i}.** Marca {i}: ' + 'texto largo de la explicación de esta parte de la figura. ' * 12
                          for i in range(1, 9))


class Generador(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.md = Path(self._tmp.name) / 'doc.md'

    def tearDown(self):
        self._tmp.cleanup()

    def generar(self, opciones='figura', explicacion=EXPLICACION, ok=True):
        self.md.write_text(MD.format(opciones=opciones, explicacion=explicacion), encoding='utf-8')
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), str(self.md), '--estilo', 'ninguno'],
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode == 0, ok, r.stderr)
        return self.md.with_suffix('.html').read_text(encoding='utf-8') if ok else r.stdout + r.stderr

    def test_marcado_con_el_reparto_por_defecto_y_propio(self):
        h = self.generar()
        self.assertIn('<div class="columnas cols-2 figura-explicada" style="--explicacion:45%">', h)
        self.assertIn('<div class="columna explicacion">', h)
        self.assertIn('<div class="columna figura-fija">', h)
        self.assertIn('--explicacion:40%', self.generar('figura 40'))

    def test_reparto_fuera_de_rango_o_sin_dos_partes_se_detiene(self):
        self.assertIn('de 30 a 60', self.generar('figura 80', ok=False))
        self.md.write_text(MD.format(opciones='figura', explicacion='x').replace('|||', ''), encoding='utf-8')
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), str(self.md), '--estilo', 'ninguno'],
                           capture_output=True, text=True, encoding='utf-8')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('dos partes', r.stdout + r.stderr)

    def test_columnas_normales_sin_cambios(self):
        h = self.generar('')
        self.assertIn('<div class="columnas cols-2">', h)
        self.assertNotIn('figura-explicada"', h)

    def test_en_el_navegador_lado_a_lado_fija_y_apilada_en_movil_y_al_imprimir(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('sin Playwright')
        self.generar()
        with sync_playwright() as pw:
            nav = None
            for canal in (None, 'chrome', 'msedge'):
                try:
                    nav = pw.chromium.launch(channel=canal) if canal else pw.chromium.launch()
                    break
                except Exception:  # noqa: BLE001 — se prueba el siguiente
                    continue
            if not nav:
                self.skipTest('sin navegador')
            try:
                caja = "(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.width]; })"
                p = nav.new_page(viewport={'width': 1300, 'height': 700})
                p.goto(self.md.with_suffix('.html').resolve().as_uri())
                ex = p.evaluate(caja + "('.figura-explicada > .explicacion')")
                fi = p.evaluate(caja + "('.figura-explicada > .figura-fija')")
                self.assertLess(ex[0], fi[0])                      # explicación a la izquierda
                self.assertAlmostEqual(ex[2] / (ex[2] + fi[2]), 0.45, delta=0.04)
                # Bajando por la explicación, la figura sigue a la vista.
                p.evaluate("window.scrollTo(0, document.querySelector('.explicacion').getBoundingClientRect().bottom"
                           " + scrollY - 650)")
                fi2 = p.evaluate(caja + "('.figura-explicada > .figura-fija')")
                self.assertGreaterEqual(fi2[1], 0)
                self.assertLess(fi2[1], 200)
                p.set_viewport_size({'width': 390, 'height': 844})
                ex = p.evaluate(caja + "('.figura-explicada > .explicacion')")
                fi = p.evaluate(caja + "('.figura-explicada > .figura-fija')")
                self.assertLess(fi[1], ex[1])                      # apiladas, la figura primero
                self.assertEqual(p.evaluate("getComputedStyle(document.querySelector('.figura-fija')).position"), 'static')
                self.assertEqual(p.evaluate('document.documentElement.scrollWidth'), 390)
                p.set_viewport_size({'width': 1300, 'height': 700})
                p.emulate_media(media='print')
                ex = p.evaluate(caja + "('.figura-explicada > .explicacion')")
                fi = p.evaluate(caja + "('.figura-explicada > .figura-fija')")
                self.assertLess(fi[1], ex[1])
            finally:
                nav.close()


if __name__ == '__main__':
    unittest.main()
