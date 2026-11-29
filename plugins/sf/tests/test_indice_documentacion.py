"""El índice de la documentación (docs/indice-de-la-documentacion.md) y su script.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_indice_documentacion.py"

Comprueba que el listado de informes sale de sf/informes/, que el índice real está al día y que ninguno de sus enlaces
apunta a una ruta que no existe.
"""
import importlib.util
import re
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

    def test_mismo_recurso_en_todos_los_apartados(self):
        texto = mod.INDICE.read_text(encoding='utf-8')
        self.assertNotIn('::: tarjetas', texto)  # lo mismo va con lo mismo: tablas en todos los apartados (513)
        skills = RAIZ / 'plugins' / 'sf' / 'skills'
        for d in sorted(p.name for p in skills.iterdir() if (p / 'SKILL.md').exists()):
            self.assertIn(f'skills/{d}/SKILL.md)', texto, f'Falta la skill {d} en «Documentos del plugin»')

    def test_informes_por_tipo_y_otros(self):
        def cab(tipo):
            return f'---\nantetitulo: SF · {tipo}\n---\n'
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            (raiz / 'a.md').write_text(cab('Informe de análisis · Noviembre 2026') + '# A\n', encoding='utf-8')
            (raiz / 'b.md').write_text(cab('Informe de diseño · Octubre 2026') + '# B\n', encoding='utf-8')
            (raiz / 'c.md').write_text('# C sin tipo\n', encoding='utf-8')
            (raiz / 'd.md').write_text(cab('Informe de análisis · Octubre 2026') + '# D\n', encoding='utf-8')
            anterior, mod.INFORMES = mod.INFORMES, raiz
            try:
                texto = mod.con_cifras(mod.listado())
            finally:
                mod.INFORMES = anterior
        secciones = [l for l in texto.split('\n') if l.startswith('## ')]
        self.assertEqual(secciones, ['## Informe de análisis (2)', '## Informe de diseño (1)', '## Otros (1)'])  # Otros, al final
        self.assertEqual(texto.count('| Informe | Fecha |'), 3)  # el mismo grid en todas
        self.assertIn('| [C sin tipo](../sf/informes/c.md) | — |', texto)

    def test_indice_real_con_una_seccion_por_tipo(self):
        texto = mod.INDICE.read_text(encoding='utf-8').replace('\r\n', '\n')
        self.assertNotIn('### Informes\n', texto)


    def test_cifras_en_los_titulos(self):
        texto = '# T\n\n## Uno\n\n| A | B |\n| --- | --- |\n| x | y |\n| z | w |\n\n## Dos (9)\n\n| A |\n| --- |\n| q |\n'
        con = mod.con_cifras(texto)
        self.assertIn('## Uno (2)\n', con)
        self.assertIn('## Dos (1)\n', con)
        self.assertEqual(mod.con_cifras(con), con)

    def test_todas_las_secciones_del_indice_real_llevan_cifra(self):
        titulos = re.findall(r'^## (.+?)\r?$', mod.INDICE.read_text(encoding='utf-8'), re.M)
        self.assertTrue(titulos)
        for t in titulos:
            self.assertRegex(t, r' \(\d+\)$')


if __name__ == '__main__':
    unittest.main()
