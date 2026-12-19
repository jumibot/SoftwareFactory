"""Un ejemplo de código con «## », «### », «- » o «::: » dentro de una valla no parte el documento (tarea 583).

python -I -X utf8 -m pytest plugins/sf/tests/test_codigo_con_encabezados.py
"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GENERADOR = Path(__file__).resolve().parents[1] / 'skills' / 'crear_documentos' / 'scripts' / 'documento_a_html.py'
F = '`' * 3

MD = f"""---
destino: proyecto
herramientas: ninguna
---
# Prueba

## Uno | Primera {{#uno}}

Texto previo.

{F}markdown
---
name: ejemplo
---
## Referencias
### Subtítulo falso
#### Otro
- elemento
::: tarjetas 2
{F}

## Dos | Segunda {{#dos}}

Texto final.
"""


class CodigoConEncabezados(unittest.TestCase):
    def generar(self, md: str) -> str:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            (Path(t) / 'docs').mkdir()
            src = Path(t) / 'docs' / 'doc.md'
            src.write_text(md, encoding='utf-8')
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), str(src)],
                               capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stderr)
            return src.with_suffix('.html').read_text(encoding='utf-8')

    def comprobar(self, h: str):
        self.assertEqual(len(re.findall(r'<h2[ >]', h)), 2, 'solo las dos secciones reales')
        self.assertNotIn('id="referencias"', h)
        self.assertEqual(len(re.findall(r'<h3[ >]', h)), 0)
        self.assertEqual(len(re.findall(r'<h4[ >]', h)), 0)
        self.assertNotIn('<li>elemento', h)
        self.assertNotIn('\ue000', h)
        self.assertIn('## Referencias', h)
        self.assertIn('### Subtítulo falso', h)
        self.assertIn('- elemento', h)

    def test_valla_de_tres_acentos(self):
        self.comprobar(self.generar(MD))

    def test_valla_de_virgulillas(self):
        self.comprobar(self.generar(MD.replace(F, '~' * 3)))

    def test_valla_de_mas_de_tres_signos_con_otra_dentro(self):
        md = MD.replace(f'{F}markdown', '`' * 5 + 'markdown').replace(f'::: tarjetas 2\n{F}',
                                                                       f'::: tarjetas 2\n{F}\n' + '`' * 5)
        self.comprobar(self.generar(md))

    def test_valla_sangrada_en_una_lista(self):
        codigo = MD[MD.index(f'{F}markdown'):MD.index('\n## Dos')]
        md = MD.replace(codigo, '- Paso:\n\n' + ''.join(f'  {x}\n' for x in codigo.strip().split('\n')))
        h = self.generar(md)
        self.assertEqual(len(re.findall(r'<h2[ >]', h)), 2)
        self.assertNotIn('id="referencias"', h)
        self.assertNotIn('<h3', h)

    def test_fuera_del_codigo_sigue_partiendo(self):
        sin_codigo = MD[:MD.index(f'{F}markdown')] + MD[MD.index('\n## Dos'):]
        h = self.generar(sin_codigo + '\n## Tres | Tercera {#tres}\n\nMás.\n')
        self.assertEqual(len(re.findall(r'<h2[ >]', h)), 3)


if __name__ == '__main__':
    unittest.main()
