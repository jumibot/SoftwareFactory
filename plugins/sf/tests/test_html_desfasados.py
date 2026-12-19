"""Pruebas de `documento_a_html.py --comprobar` (tarea 470): HTML desfasados de su .md y .md de documento sin HTML.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_html_desfasados.py"
"""
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills' / 'crear_documentos' / 'scripts'))
from html_desfasados import motivo  # noqa: E402

GENERADOR = Path(__file__).resolve().parents[1] / 'skills' / 'crear_documentos' / 'scripts' / 'documento_a_html.py'
CABECERA = '---\ndestino: proyecto\nherramientas: ninguna\n---\n# Doc\n\n'


def huella(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def pie(md: Path, extra: str = '') -> str:
    return f'<footer><p class="procedencia">Generado el 01/01/2026 · fuente {md.name} · huella {huella(md)}{extra}</p></footer>'


class Comprobar(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.raiz = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def doc(self, nombre='a', texto=CABECERA + 'Uno.\n', html=True, carpeta=None):
        d = self.raiz / (carpeta or '')
        d.mkdir(parents=True, exist_ok=True)
        md = d / f'{nombre}.md'
        md.write_text(texto, encoding='utf-8')
        if html:
            md.with_suffix('.html').write_text(pie(md), encoding='utf-8')
        return md

    def correr(self):
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), '--comprobar', str(self.raiz)],
                           capture_output=True, text=True, encoding='utf-8')
        return r.returncode, r.stdout

    def test_al_dia_sale_con_cero(self):
        self.doc()
        codigo, salida = self.correr()
        self.assertEqual(codigo, 0, salida)

    def test_html_desfasado(self):
        md = self.doc()
        md.write_text(CABECERA + 'Dos.\n', encoding='utf-8')
        codigo, salida = self.correr()
        self.assertEqual(codigo, 1)
        self.assertIn('a.html', salida)

    def test_md_sin_html_y_material_sin_html(self):
        self.doc('sin', html=False)
        self.doc('nota', texto='# Nota\n\nMaterial de trabajo, sin cabecera.\n', html=False)
        codigo, salida = self.correr()
        self.assertEqual(codigo, 1)
        self.assertIn('sin.md', salida)
        self.assertNotIn('nota.md', salida)

    def test_respaldo_y_html_ajeno_no_cuentan(self):
        md = self.doc(carpeta='_respaldo')
        md.write_text(CABECERA + 'Otro.\n', encoding='utf-8')
        self.doc('b', html=False, carpeta='_respaldo')
        (self.raiz / 'index.html').write_text('<html>sin pie del generador</html>', encoding='utf-8')
        (self.raiz / 'plantilla').mkdir()
        self.doc('p', html=False, carpeta='assets')
        codigo, salida = self.correr()
        self.assertEqual(codigo, 0, salida)

    def test_dibujo_cambiado_deja_viejo_el_html(self):
        d = self.raiz / 'fig.diagrama'
        d.write_text('uno', encoding='utf-8')
        md = self.doc(texto=CABECERA + '![](fig.diagrama)\n', html=False)
        sys.path.insert(0, str(GENERADOR.parent))
        try:
            import diagramas_recurso
            h = diagramas_recurso.huella_dibujos(md)
        finally:
            sys.path.pop(0)
        self.assertEqual(len(h), 12)
        md.with_suffix('.html').write_text(pie(md, f' · dibujos {h}'), encoding='utf-8')
        self.assertEqual(self.correr()[0], 0)
        d.write_text('dos', encoding='utf-8')
        codigo, salida = self.correr()
        self.assertEqual(codigo, 1)
        self.assertIn('dibujo', salida)

    def test_html_antiguo_con_dibujos_solo_avisa(self):
        (self.raiz / 'fig.diagrama').write_text('uno', encoding='utf-8')
        self.doc(texto=CABECERA + '![](fig.diagrama)\n')
        codigo, salida = self.correr()
        self.assertEqual(codigo, 0, salida)
        self.assertIn('Aviso', salida)

    def test_los_finales_de_linea_no_cuentan(self):
        md = self.doc(texto=CABECERA + 'Uno.\nDos.\n')
        md.write_bytes(md.read_bytes().replace(b'\n', b'\r\n'))  # un checkout con CRLF
        codigo, salida = self.correr()
        self.assertEqual(codigo, 0, salida)
        md.with_suffix('.html').write_text(pie(md), encoding='utf-8')  # y el pie de un HTML generado con CRLF (huella antigua)
        self.assertEqual(self.correr()[0], 0)

    def regenerar(self, *rutas):
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), '--regenerar', *map(str, rutas)],
                           capture_output=True, text=True, encoding='utf-8')
        return r.returncode, r.stdout + r.stderr

    def test_regenerar_con_el_perfil_de_cada_tipo(self):
        informe = self.doc('inf', texto=CABECERA.replace('---\n# Doc', 'tipo: Informe de análisis\n---\n# Doc') + 'Uno.\n')
        fund = self.doc('fun', texto=CABECERA.replace('---\n# Doc', 'tipo: Documento fundacional\n---\n# Doc') + 'Uno.\n')
        raro = self.doc('raro', texto=CABECERA.replace('---\n# Doc', 'tipo: Cosa rara\n---\n# Doc') + 'Uno.\n')
        sin = self.doc('sin', texto=CABECERA.replace('---\n# Doc', 'tipo: Informe\n---\n# Doc') + 'Uno.\n', html=False)
        for m in (informe, fund, raro):
            m.write_text(m.read_text(encoding='utf-8') + 'Cambio.\n', encoding='utf-8')
        viejo = raro.with_suffix('.html').read_text(encoding='utf-8')
        codigo, salida = self.regenerar(self.raiz)
        self.assertEqual(codigo, 1, salida)  # «raro» no se sabe de qué tipo es
        self.assertIn('No se toca', salida)
        self.assertEqual(raro.with_suffix('.html').read_text(encoding='utf-8'), viejo)
        self.assertIn('Regenerado', salida)
        self.assertIn('Informe de análisis', informe.with_suffix('.html').read_text(encoding='utf-8'))
        self.assertIn('Documento fundacional', fund.with_suffix('.html').read_text(encoding='utf-8'))
        self.assertTrue(sin.with_suffix('.html').is_file())
        self.assertTrue((self.raiz / '_respaldo' / 'inf_antes-regenerar.html').is_file())
        self.assertTrue((self.raiz / '_respaldo' / 'fun_antes-regenerar.md').is_file())
        self.assertEqual(self.correr()[1].count('raro'), 1)  # solo el no tocado sigue desfasado
        # el tipo también lo dice el HTML anterior (su skill), y una segunda vuelta no choca con el respaldo
        informe.write_text(informe.read_text(encoding='utf-8') + 'Otra.\n', encoding='utf-8')
        self.assertEqual(self.regenerar(informe)[0], 0)
        self.assertTrue((self.raiz / '_respaldo' / 'inf_antes-regenerar-2.html').is_file())

    def test_no_escribe_nada(self):
        md = self.doc()
        md.write_text(CABECERA + 'Dos.\n', encoding='utf-8')
        antes = sorted((p.name, p.read_bytes()) for p in self.raiz.iterdir())
        self.correr()
        self.assertEqual(antes, sorted((p.name, p.read_bytes()) for p in self.raiz.iterdir()))


class Motivo(unittest.TestCase):
    """El motivo de un fallo del generador es el mensaje, no la última línea de su salida (585)."""

    def test_sys_exit_con_mensaje_largo(self):
        self.assertEqual(motivo('Falta elegir destino del documento.\nCatálogo:\n  a\n  b\n', 1),
                         'Falta elegir destino del documento.')

    def test_avisos_previos_no_son_el_motivo(self):
        salida = 'Aviso: contraste insuficiente:\n  detalle uno\n  detalle dos\nAviso: otro.\nNo encuentro el logo: x\n  más\n'
        self.assertEqual(motivo(salida, 1), 'No encuentro el logo: x')

    def test_excepcion_con_traza(self):
        salida = 'Aviso: algo\nTraceback (most recent call last):\n  File "x.py", line 1\nValueError: roto\n'
        self.assertEqual(motivo(salida, 1), 'ValueError: roto')

    def test_sin_salida(self):
        self.assertEqual(motivo('', 3), 'el generador sale con 3')

    def test_generador_real_sin_destino(self):
        with tempfile.TemporaryDirectory() as d:
            md = Path(d) / 'a.md'
            md.write_text('---\nherramientas: ninguna\n---\n# Doc\n\nUno.\n', encoding='utf-8')
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), str(md)],
                               capture_output=True, text=True, encoding='utf-8')
            self.assertNotEqual(r.returncode, 0)
            self.assertTrue(motivo(r.stderr or r.stdout, r.returncode).startswith('Falta elegir destino del documento.'))


if __name__ == '__main__':
    unittest.main()
