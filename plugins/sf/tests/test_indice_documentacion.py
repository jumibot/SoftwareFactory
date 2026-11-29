"""El índice de la documentación (docs/indice-de-la-documentacion.md) y su script.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_indice_documentacion.py"

Comprueba que el listado de informes sale de sf/informes/, que el índice real está al día y que ninguno de sus enlaces
apunta a una ruta que no existe.
"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('indice_documentacion', RAIZ / 'scripts' / 'indice_documentacion.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class Indice(unittest.TestCase):
    def test_datos_con_cabecera(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'a.md'
            p.write_text('---\nantetitulo: SF · Informe de diseño · Noviembre 2026\n---\n# El título\n', encoding='utf-8')
            self.assertEqual(mod.datos_informe(p), ('El título', 'Informe de diseño', 'Noviembre 2026'))

    def test_datos_sin_cabecera(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'b.md'
            p.write_text('# Solo título\n\ntexto', encoding='utf-8')
            self.assertEqual(mod.datos_informe(p), ('Solo título', '—', '—'))

    def test_enlaces_rotos(self):
        texto = '[a](arranque-claude.md) [b](no-existe.md) [c](https://x.y) [d](#ancla)\n```\n[e](tampoco.md)\n```'
        self.assertEqual(mod.enlaces_rotos(texto), ['no-existe.md'])

    def test_marcas_obligatorias(self):
        with self.assertRaises(SystemExit):
            mod.con_listado('sin marcas')

    def test_indice_real_al_dia(self):
        texto = mod.INDICE.read_text(encoding='utf-8')
        self.assertEqual(mod.con_listado(texto), texto, 'Ejecuta scripts/indice_documentacion.py')
        self.assertEqual(mod.enlaces_rotos(texto), [])


if __name__ == '__main__':
    unittest.main()
