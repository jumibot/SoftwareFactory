"""Pruebas del estado de un documento (decisión 486): la «version» de la cabecera va breve, pequeña y tenue arriba a la
derecha de la portada, sin ocupar líneas, con el historial como enlace; el generador avisa de un párrafo «Estado:» en
la portada.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_estado_documento.py"
"""
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CREAR = Path(__file__).resolve().parents[1] / 'skills' / 'crear_documentos'
GENERADOR = CREAR / 'scripts' / 'documento_a_html.py'
CSS = (CREAR / 'assets' / 'estilo_documento.css').read_text(encoding='utf-8')
spec = importlib.util.spec_from_file_location('documento_a_html', GENERADOR)
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)
spec_e = importlib.util.spec_from_file_location('estilo_proyecto', CREAR / 'scripts' / 'estilo_proyecto.py')
estilo_proyecto = importlib.util.module_from_spec(spec_e)
spec_e.loader.exec_module(estilo_proyecto)

MD = """---
destino: proyecto
herramientas: ninguna
{extra}---
# Prueba

{portada}

## Uno | Primera {{#uno}}

Texto.
{fin}"""


class Generado(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.md = Path(self._tmp.name) / 'doc.md'

    def tearDown(self):
        self._tmp.cleanup()

    def generar(self, extra='', portada='Entradilla breve.', fin=''):
        self.md.write_text(MD.format(extra=extra, portada=portada, fin=fin), encoding='utf-8')
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), str(self.md)],
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.stderr = r.stderr
        return self.md.with_suffix('.html').read_text(encoding='utf-8')

    def test_version_arriba_a_la_derecha_y_primera_de_la_portada(self):
        h = self.generar('version: 29-11-2026 · sf 2.0.1\n')
        self.assertIn('<div class="portada-dentro"><p class="portada-estado">29-11-2026 · sf 2.0.1</p>', h)
        self.assertIn('29-11-2026 · sf 2.0.1', re.search(r'<footer class="pie">.*?</footer>', h, re.S).group(0))

    def test_sin_version_no_hay_estado(self):
        self.assertNotIn('class="portada-estado"', self.generar())

    def test_enlaza_la_seccion_historial(self):
        h = self.generar('version: 29-11-2026 · sf 2.0.1\n', fin='\n## Historial\n\n- 29-11-2026: algo.\n')
        self.assertIn('<p class="portada-estado"><a href="#historial" title="Ver el historial">29-11-2026 · sf 2.0.1</a></p>', h)

    def test_la_clave_historial_manda(self):
        h = self.generar('version: 2.0 · 29/11/2026\nhistorial: cambios.html\n', fin='\n## Historial\n\nNada.\n')
        self.assertIn('<a href="cambios.html" title="Ver el historial">2.0 · 29/11/2026</a>', h)

    def test_version_solo_numero_lleva_v(self):
        self.assertIn('<p class="portada-estado">v1</p>', self.generar('version: 1\n'))

    def test_compacta_sin_linea_de_version_bajo_el_titulo(self):
        h = self.generar('version: Versión 1.0\nportada: compacta\n')
        self.assertNotIn('portada-datos', h)
        self.assertIn('<p class="portada-estado">Versión 1.0</p>', h)

    def test_aviso_del_parrafo_estado_en_la_portada(self):
        for linea in ('**Estado:** 27 de noviembre de 2026, plugin `sf` 1.9.12 (ver «Historial»).',
                      'Estado: borrador.', '**Estado del documento:** en uso.'):
            self.generar(portada='Entradilla.\n\n' + linea)
            self.assertIn('«Estado: …»', self.stderr, linea)
            self.assertIn('version: 29-11-2026 · sf 2.0.1', self.stderr)
        self.generar(portada='Entradilla sobre el estado: nada que ver.')
        self.assertNotIn('«Estado: …»', self.stderr)


class Piezas(unittest.TestCase):
    def test_version_del_mensaje_de_respuestas(self):
        def version(v):
            with tempfile.TemporaryDirectory() as d:
                src = Path(d) / 'x.md'
                src.write_text('x', encoding='utf-8')
                bloque = gen.datos_respuestas('T', 'Doc', {'version': v}, src, {})
            return json.loads(re.search(r'>(.*)</script>', bloque).group(1))['version']
        self.assertEqual(version('Versión 2.3 · 27/11/2026'), '2.3')
        self.assertEqual(version('29-11-2026 · sf 2.0.1'), '2.0.1')
        self.assertEqual(version('1'), '1')

    def test_css_con_variables_sin_lineas_y_en_a4(self):
        regla = re.search(r'\n\.portada-estado \{(.*?)\}', CSS, re.S).group(1)
        self.assertIn('position: absolute', regla)      # no ocupa líneas
        self.assertIn('right: 0', regla)
        self.assertIn('color: var(--texto-suave)', regla)
        self.assertNotRegex(regla, r'#[0-9a-fA-F]{3,6}|rgb')  # nada fijo: variables del estilo
        self.assertIn('.oscura .portada-estado { color: var(--tenue); }', CSS)
        self.assertIn('.oscura .portada-estado { color: var(--primario); }', CSS)  # en oscuro, como la marca
        self.assertIn('.portada-estado, .oscura .portada-estado { position: static;', CSS[CSS.index('@media print {\n  @page'):])

    def test_portada_destacada_con_el_color_del_texto(self):
        css = estilo_proyecto.css_parametros({'version': 1, 'portada': {'forma': 'oscura', 'fondo': 'primario'}})
        self.assertIn('.portada.oscura .portada-estado { color: var(--sobre-cabecera); }', css)


if __name__ == '__main__':
    unittest.main()
