"""Pruebas del recurso «Figura explicada» de crear_documentos (decisión 491): «::: columnas figura [NN]» pone la
explicación a la izquierda y la figura a la derecha, fija mientras se lee; en pantalla estrecha y al imprimir, apiladas
con la figura primero.

python -I -X utf8 -m pytest plugins/sf/tests/test_figura_explicada.py
"""
import os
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

    def _navegar(self, accion):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('sin Playwright')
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
                accion(nav)
            finally:
                nav.close()

    CAJA = "(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })"

    def test_en_el_navegador_lado_a_lado_y_apilada_en_movil_y_al_imprimir(self):
        self.generar()

        def accion(nav):
            p = nav.new_page(viewport={'width': 1300, 'height': 700})
            p.goto(self.md.with_suffix('.html').resolve().as_uri())
            ex = p.evaluate(self.CAJA + "('.figura-explicada > .explicacion')")
            fi = p.evaluate(self.CAJA + "('.figura-explicada > .figura-fija')")
            self.assertLess(ex[0], fi[0])                      # explicación a la izquierda
            self.assertAlmostEqual(ex[2] / (ex[2] + fi[2]), 0.45, delta=0.04)
            self.assertAlmostEqual(ex[3], fi[3], delta=1)      # columnas del mismo alto
            p.set_viewport_size({'width': 390, 'height': 844})
            ex = p.evaluate(self.CAJA + "('.figura-explicada > .explicacion')")
            fi = p.evaluate(self.CAJA + "('.figura-explicada > .figura-fija')")
            self.assertLess(fi[1], ex[1])                      # apiladas, la figura primero
            self.assertEqual(p.evaluate("getComputedStyle(document.querySelector('.figura-pegada')).position"), 'static')
            self.assertEqual(p.evaluate('document.documentElement.scrollWidth'), 390)
            p.set_viewport_size({'width': 1300, 'height': 700})
            p.emulate_media(media='print')
            ex = p.evaluate(self.CAJA + "('.figura-explicada > .explicacion')")
            fi = p.evaluate(self.CAJA + "('.figura-explicada > .figura-fija')")
            self.assertLess(fi[1], ex[1])
        self._navegar(accion)

    def test_figura_centrada_en_lo_visible_de_su_columna_con_explicacion_larga_y_corta(self):
        carpeta = os.environ.get('SF_CAPTURAS')
        # Título de sección fijo bajo el menú, como en los documentos con estilo propio: lo visible empieza bajo él.
        fijo = ("(() => { let y = 0; for (const e of document.querySelectorAll('.menu, .seccion-titulo')) {"
                " const r = e.getBoundingClientRect(); if (r.top <= 1 && r.bottom > 0) y = Math.max(y, r.bottom); } return y; })()")

        def estado(p):
            col = p.evaluate(self.CAJA + "('.figura-explicada > .figura-fija')")
            fig = p.evaluate(self.CAJA + "('.figura-pegada')")
            return col, fig, p.evaluate(fijo)

        def asentada(p):
            # Espera a la condición, no a un tiempo: letra cargada y, durante 5 fotogramas seguidos, ni el scroll
            # (el documento desplaza en suave) ni la figura se mueven.
            p.evaluate("document.fonts.ready")
            p.wait_for_function("""() => {
                const f = document.querySelector('.figura-pegada'), clave = scrollY + '|' + f.style.transform + '|' + f.getBoundingClientRect().top;
                const w = window.__asent || (window.__asent = {clave: null, n: 0});
                w.n = w.clave === clave ? w.n + 1 : 0; w.clave = clave;
                return w.n >= 5;
            }""", polling='raf', timeout=15000)
            p.evaluate("delete window.__asent")

        def a_la_posicion(p, col_top):
            p.evaluate(f"window.scrollTo({{top: scrollY + document.querySelector('.figura-fija').getBoundingClientRect().top - ({col_top}), behavior: 'instant'}})")
            asentada(p)

        def comprobar(p, nombre, larga):
            p.add_style_tag(content='.seccion-titulo { position: sticky; top: 45px; background: #fff; z-index: 9; }')
            p.goto(self.md.with_suffix('.html').resolve().as_uri())
            p.add_style_tag(content='.seccion-titulo { position: sticky; top: 45px; background: #fff; z-index: 9; }')
            asentada(p)
            if larga:
                h = p.evaluate(self.CAJA + "('.figura-pegada')")[3]
                col = p.evaluate(self.CAJA + "('.figura-explicada > .figura-fija')")
                self.assertGreater(col[3], 2 * h)
                posiciones = {'entrando': 800 - h - 120, 'a mitad': None, 'saliendo': -(col[3] - h - 120)}
                for nom, pos in posiciones.items():
                    if pos is None:
                        pos = -(col[3] - 800) / 2
                    a_la_posicion(p, pos)
                    col, fig, cab = estado(p)
                    v0, v1 = max(col[1], cab), min(col[1] + col[3], 800)
                    self.assertAlmostEqual(fig[1] + fig[3] / 2, (v0 + v1) / 2, delta=4, msg=nom)
                    self.assertGreaterEqual(fig[1], max(col[1], cab) - 1, nom)     # ni fuera de su columna ni bajo el título
                    self.assertLessEqual(fig[1] + fig[3], col[1] + col[3] + 1, nom)
                a_la_posicion(p, -(col[3] - 800) / 2)
            else:
                p.evaluate("document.querySelector('.figura-explicada').scrollIntoView({block: 'center', behavior: 'instant'})")
                asentada(p)
                ex = p.evaluate(self.CAJA + "('.figura-explicada > .explicacion')")
                fig = p.evaluate(self.CAJA + "('.figura-pegada')")
                self.assertAlmostEqual(fig[1] + fig[3] / 2, ex[1] + ex[3] / 2, delta=3)
            if carpeta:
                os.makedirs(carpeta, exist_ok=True)
                p.screenshot(path=os.path.join(carpeta, nombre))

        def accion(nav):
            p = nav.new_page(viewport={'width': 1300, 'height': 800})
            comprobar(p, 'figura_larga.png', True)
        self.generar()
        self._navegar(accion)
        corta = chr(10).join(f'**{i}.** Marca {i}.' + chr(10) for i in range(1, 6))

        def accion_corta(nav):
            p = nav.new_page(viewport={'width': 1300, 'height': 800})
            comprobar(p, 'figura_corta.png', False)
        self.generar(explicacion=corta)
        self._navegar(accion_corta)


if __name__ == '__main__':
    unittest.main()
