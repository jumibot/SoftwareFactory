"""Pone el tema del proyecto a documentos .html ya generados, para verlos desde el panel (decisión 468, punto 5).

Un documento se genera con el estilo que encuentra subiendo desde su .md, que puede ser el de otra carpeta. Abierto
desde el panel (Abrir de una tarea o el árbol de documentos), se ve con el del proyecto, su identidad: el panel saca
el documento a una copia temporal y esta herramienta le añade, al final del <head>, un <style data-tema-proyecto> con
las variables del tema del proyecto (claras y oscuras), los parámetros de su estilo y su letra. El original no cambia.

  python -I -X utf8 tema_proyecto.py --identidad <carpeta> [--proyecto <raíz>] archivo.html...

  --identidad  la carpeta donde se busca docs/identidad/ (o doc/identidad/): la copia temporal, con lo de la rama o de
               develop, o la carpeta del proyecto. Con estilo.json, su tema; sin él, el del color de sesión del
               proyecto (como el generador, decisión 323).
  --proyecto   la carpeta del proyecto, para el color de sesión de .sf/proyecto.json; por omisión, --identidad.

Cada .html se reescribe en su sitio; si ya lleva el tema puesto, se cambia por el nuevo. Salida: una línea JSON,
{"ok": true, "tema": "…", "archivos": N} o {"ok": false, "error": "…"}. Lo que el estilo fija en la estructura de la
página (la portada, el logo) queda como se generó: solo cambian los colores, la letra y los parámetros de CSS.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills' / 'crear_documentos' / 'scripts'
SUBCARPETAS = ('docs/identidad', 'doc/identidad')
MARCA = 'data-tema-proyecto'
PUESTO = (re.compile(r'\s*<style\b[^>]*\b' + MARCA + r'\b[^>]*>.*?</style>', re.S | re.I),
          re.compile(r'\s*<link\b[^>]*\b' + MARCA + r'\b[^>]*>', re.I))


def buscar(carpeta: Path, nombre: str) -> Path | None:
    for sub in SUBCARPETAS:
        ruta = carpeta / sub / nombre
        if ruta.is_file():
            return ruta
    return None


def tema_del_proyecto(carpeta: Path, proyecto: Path) -> tuple[dict, dict | None]:
    """El tema y el estilo del proyecto: los de estilo.json o, sin él, el tema por defecto que elegiría el generador."""
    import estilo_proyecto
    ruta_estilo = buscar(carpeta, 'estilo.json')
    if ruta_estilo:
        estilo = estilo_proyecto.cargar(ruta_estilo)
        return estilo_proyecto.tema_del_estilo(estilo, ruta_estilo), estilo
    # tema_sin_estilo busca el color de sesión subiendo desde el .md: uno de mentira, en la carpeta del proyecto.
    tema, _ = estilo_proyecto.tema_sin_estilo(proyecto / 'documento.md', None)
    return tema, None


def css_del_tema(tema: dict, estilo: dict | None, con_bloques: bool) -> str:
    import estilo_proyecto
    from tema_identidad import _decl, derivar_oscuro, variables_css
    css = variables_css(tema)
    # Sin serie en el proyecto, los bloques que el documento coloreó con la serie de su carpeta vuelven a los colores
    # del proyecto: si no, sus reglas .bloque-N, que van después, seguirían mandando.
    if con_bloques and not tema.get('serie'):
        c = tema['colores']
        oscuro = tema.get('colores-oscuro') or derivar_oscuro(c, {})
        css += '\n    ' + ' '.join(f'.bloque-{n} {{ {_decl(c)} }}' for n in range(1, 41))
        css += '\n    @media screen { ' + ' '.join(f':root[data-theme="dark"] .bloque-{n} {{ {_decl(oscuro)} }}' for n in range(1, 41)) + ' }'
    return css + ('\n    ' + estilo_proyecto.css_parametros(estilo) if estilo else '')


def con_tema(html: str, css: str, url_fuentes: str | None) -> str:
    """El html con el tema del proyecto al final del <head> (después de lo que ya tiene, para que mande), sin el que
    llevara puesto de antes."""
    for quitar in PUESTO:
        html = quitar.sub('', html)
    bloque = ''
    if url_fuentes:
        bloque += f'\n  <link {MARCA} href="{url_fuentes}" rel="stylesheet">'
    bloque += f'\n  <style {MARCA}>\n    {css}\n  </style>\n'
    m = re.search(r'</head\s*>', html, re.I)
    return html[:m.start()] + bloque + html[m.start():] if m else bloque + html


def main() -> int:
    ap = argparse.ArgumentParser(description='Pone el tema del proyecto a documentos .html ya generados (decisión 468).')
    ap.add_argument('--identidad', required=True)
    ap.add_argument('--proyecto', default=None)
    ap.add_argument('archivos', nargs='+')
    args = ap.parse_args()
    sys.path.insert(0, str(SCRIPTS))
    carpeta = Path(args.identidad)
    try:
        tema, estilo = tema_del_proyecto(carpeta, Path(args.proyecto) if args.proyecto else carpeta)
        url = (tema.get('tipografias') or {}).get('url')
        for archivo in args.archivos:
            ruta = Path(archivo)
            html = ruta.read_text(encoding='utf-8')
            css = css_del_tema(tema, estilo, bool(re.search(r'\bbloque-\d', html)))
            ruta.write_text(con_tema(html, css, url), encoding='utf-8')
    except SystemExit as e:  # estilo_proyecto se detiene con un estilo.json roto
        print(json.dumps({'ok': False, 'error': str(e.code)}, ensure_ascii=False))
        return 1
    except Exception as e:  # noqa: BLE001 — el panel abre el documento tal cual y dice por qué
        print(json.dumps({'ok': False, 'error': f'{type(e).__name__}: {e}'}, ensure_ascii=False))
        return 1
    print(json.dumps({'ok': True, 'tema': tema.get('nombre', ''), 'archivos': len(args.archivos)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows sin UTF-8: «✕» no la corta
        if hasattr(_flujo, 'reconfigure'):
            _flujo.reconfigure(encoding='utf-8')
    sys.exit(main())
