"""Los scripts que se lanzan como programa escriben en UTF-8 aunque la consola no lo sea (en Windows, cp1252),
para que un símbolo como «✕» no los corte (575). No cambia nada al importarlos ni al redirigir la salida.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_consola_windows.py"
"""
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
# Fuera de la lista, a propósito, los de skills/diagramas (los cubre su propia tarea).
EXCLUIDOS = {'diagramas'}
# sf_proxy.py es un servidor que se queda esperando: no se puede lanzar con --help (reconfigura stdout en main).
SIN_LANZAR = {'sf_proxy.py'}
SCRIPTS = sorted(
    p for p in list(PLUGIN.glob('skills/*/scripts/*.py')) + list(PLUGIN.glob('tools/*.py'))
    + list(PLUGIN.glob('tools/kit_documentos/*.py'))
    if p.parts[-3] not in EXCLUIDOS and p.name not in SIN_LANZAR and re.search(r"^if __name__ == ['\"]__main__['\"]:", p.read_text(encoding='utf-8'), re.M))

# Lanza el script como programa (run_name='__main__') con --help y dice con qué codificación habría escrito.
CONDUCTOR = (
    "import os, runpy, sys\n"
    "sys.argv = [sys.argv[1], '--help']\n"
    "try:\n    runpy.run_path(sys.argv[0], run_name='__main__')\n"
    "except SystemExit:\n    pass\n"
    "except BaseException as e:\n    os.write(2, ('FALLO ' + repr(e)).encode())\n"
    "os.write(1, ('\\nCODIFICACION ' + sys.stdout.encoding + ' ' + sys.stderr.encoding).encode())\n")


def lanzar(script: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONIOENCODING='cp1252', PYTHONUTF8='0')
    return subprocess.run([sys.executable, '-I', '-c', CONDUCTOR, str(script)], env=env,
                          capture_output=True, timeout=60, cwd=str(PLUGIN), stdin=subprocess.DEVNULL)


class ConsolaWindows(unittest.TestCase):
    def test_hay_scripts(self):
        self.assertGreater(len(SCRIPTS), 15)

    def test_como_programa_escriben_utf8(self):
        for script in SCRIPTS:
            with self.subTest(script=script.name):
                r = lanzar(script)
                self.assertNotIn(b'FALLO', r.stderr, r.stderr.decode('utf-8', 'replace'))
                self.assertIn(b'CODIFICACION utf-8 utf-8', r.stdout, r.stdout.decode('cp1252', 'replace'))

    def test_al_redirigir_a_un_archivo_no_cambia_la_importacion(self):
        # Importado como módulo, no toca la salida.
        codigo = ("import importlib.util, sys\n"
                  "s = importlib.util.spec_from_file_location('m', sys.argv[1])\n"
                  "m = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n"
                  "print(sys.stdout.encoding)\n")
        env = dict(os.environ, PYTHONIOENCODING='cp1252', PYTHONUTF8='0')
        r = subprocess.run([sys.executable, '-I', '-c', codigo, str(PLUGIN / 'skills/crear_documentos/scripts/comprobar_documento.py')],
                           env=env, capture_output=True, timeout=120)
        self.assertEqual(r.stdout.strip(), b'cp1252', r.stderr.decode('utf-8', 'replace'))


if __name__ == '__main__':
    unittest.main()
