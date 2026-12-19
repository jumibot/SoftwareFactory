"""Pruebas de separar_listas (crear_documentos/scripts/documento_a_html.py): una lista pegada a la línea de encima es una
lista en todo el documento, y no se toca lo que no lo es.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_listas_pegadas.py"
"""
import importlib.util
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills' / 'crear_documentos' / 'scripts'
sys.path.insert(0, str(SCRIPTS))
_spec = importlib.util.spec_from_file_location('documento_a_html', SCRIPTS / 'documento_a_html.py')
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)


class ListasPegadas(unittest.TestCase):
    def test_lista_pegada_en_cualquier_parte(self):
        self.assertEqual(gen.separar_listas("Lo que hay:\n- a\n- b"), "Lo que hay:\n\n- a\n- b")
        self.assertEqual(gen.separar_listas("Pasos:\n1. uno\n2. dos"), "Pasos:\n\n1. uno\n2. dos")
        self.assertIn("<ul>", gen.a_html("Lo que hay:\n- a\n- b"))

    def test_no_se_toca_lo_que_no_es_una_lista_pegada(self):
        for md in ("```\ntexto\n- a\n```",                      # código
                   "~~~\ntexto\n- a\n~~~",
                   "<div>\ntexto\n- a\n</div>",                 # HTML
                   "| a | b |\n|---|---|\n| 1 | 2 |",           # tabla
                   "> cita\n- a",                               # cita
                   "- a\n  continúa\n- b",                      # lista con continuación
                   "- a\ncontinúa perezosa\n- b",
                   "- a\n  - anidada\n  - otra",
                   "Texto\n\n- ya separada",
                   "*cursiva* y más\n*otra cursiva*",
                   "texto\n*cursiva* seguida",
                   "en\n2026. Fin del párrafo",                 # número con punto que no es 1
                   "en\n10. Fin",
                   "texto\n***",                                # línea horizontal
                   "texto\n* * *",
                   "# Título\n- a",
                   "texto\n    - código con sangría",
                   "::: tarjetas\n- a\n:::"):
            self.assertEqual(gen.separar_listas(md), md, md)


if __name__ == '__main__':
    unittest.main()
