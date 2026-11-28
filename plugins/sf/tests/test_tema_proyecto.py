"""Pruebas de tools/tema_proyecto.py: el tema del proyecto en las copias de los documentos que abre el panel (468).

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_*.py"
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
HERRAMIENTA = PLUGIN / 'tools' / 'tema_proyecto.py'
# El estilo de la propia SF, como estilo de un proyecto de prueba.
ESTILO_SF = PLUGIN.parents[1] / 'docs' / 'identidad' / 'estilo.json'
HTML = ('<!DOCTYPE html><html><head><style>:root { --primario: #124571; }</style></head>'
        '<body><section class="bloque-1">a</section></body></html>')


class TemaProyecto(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.raiz = Path(self._tmp.name)
        self.doc = self.raiz / 'sf' / 'informes' / 'a.html'
        self.doc.parent.mkdir(parents=True)
        self.doc.write_text(HTML, encoding='utf-8')

    def tearDown(self):
        self._tmp.cleanup()

    def correr(self, *archivos: Path) -> tuple[int, dict]:
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(HERRAMIENTA), '--identidad', str(self.raiz),
                            *[str(a) for a in archivos or (self.doc,)]], capture_output=True, text=True, encoding='utf-8')
        return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])

    def con_estilo(self) -> None:
        carpeta = self.raiz / 'docs' / 'identidad'
        carpeta.mkdir(parents=True)
        shutil.copy(ESTILO_SF, carpeta / 'estilo.json')
        for logo in json.loads(ESTILO_SF.read_text(encoding='utf-8'))['identidad'].get('logo', []):
            shutil.copy(ESTILO_SF.parent / logo, carpeta / logo)

    def test_con_estilo_pone_sus_colores_al_final_del_head(self):
        self.con_estilo()
        codigo, j = self.correr()
        self.assertEqual(codigo, 0, j)
        self.assertTrue(j['ok'])
        html = self.doc.read_text(encoding='utf-8')
        puesto = html.index('<style data-tema-proyecto>')
        # Después de lo que trae el documento, para mandar sobre su tema; antes del cierre del <head>.
        self.assertGreater(puesto, html.index('--primario: #124571'))
        self.assertLess(puesto, html.index('</head>'))
        primario = json.loads(ESTILO_SF.read_text(encoding='utf-8'))['colores']['primario']
        self.assertIn(f'--primario: {primario};', html[puesto:])
        self.assertIn(':root[data-theme="dark"]', html[puesto:])
        # Sin serie en el estilo, los bloques vuelven a los colores del proyecto.
        self.assertIn('.bloque-1 {', html[puesto:])

    def test_dos_veces_deja_un_solo_tema(self):
        self.con_estilo()
        self.correr()
        self.correr()
        html = self.doc.read_text(encoding='utf-8')
        self.assertEqual(html.count('<style data-tema-proyecto>'), 1)
        self.assertLessEqual(html.count('<link data-tema-proyecto'), 1)

    def test_sin_estilo_el_tema_por_defecto_como_el_generador(self):
        codigo, j = self.correr()
        self.assertEqual(codigo, 0, j)
        self.assertIn('<style data-tema-proyecto>', self.doc.read_text(encoding='utf-8'))

    def test_un_estilo_roto_no_toca_el_documento_y_dice_por_que(self):
        carpeta = self.raiz / 'docs' / 'identidad'
        carpeta.mkdir(parents=True)
        (carpeta / 'estilo.json').write_text('{ roto', encoding='utf-8')
        codigo, j = self.correr()
        self.assertEqual(codigo, 1)
        self.assertFalse(j['ok'])
        self.assertIn('estilo.json', j['error'])
        self.assertEqual(self.doc.read_text(encoding='utf-8'), HTML)


if __name__ == '__main__':
    unittest.main()
