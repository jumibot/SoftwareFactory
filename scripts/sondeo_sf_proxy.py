"""Repite el sondeo de la tarea 475 con el Claude Code instalado: abre una sesión sin interfaz (claude -p, con un
modelo pequeño) con el mod de scripts/sondeo_sf_proxy cargado, y enseña lo que vio: si lanzó el hijo con
$.process.spawn, si $.http.fetch llegó a 127.0.0.1, si return() lo cierra con una lectura pendiente y si un hijo
lanzado desde un evento que ya ha vuelto sigue vivo hasta cerrar la sesión. Uso: python -I -X utf8 scripts/sondeo_sf_proxy.py"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

MOD = pathlib.Path(__file__).resolve().parent / 'sondeo_sf_proxy'


def main() -> int:
    claude = shutil.which('claude')
    if not claude:
        print('No encuentro claude en el PATH.')
        return 2
    with tempfile.TemporaryDirectory() as carpeta:
        subprocess.run([claude, '-p', '--plugin-dir', str(MOD), '--model', 'haiku', 'Responde solo: ok'],
                       cwd=carpeta, capture_output=True, text=True, timeout=300)
        resultado = pathlib.Path(carpeta, 'sondeo-sf-proxy.txt')
        if not resultado.exists():
            print('El mod no escribió nada: no se cargó o session.start no llegó a acabar.')
            return 1
        texto = resultado.read_text(encoding='utf-8')
    print(texto, end='')
    return 0 if 'fetch: 200' in texto else 1


if __name__ == '__main__':
    sys.exit(main())
