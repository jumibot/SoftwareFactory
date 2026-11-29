"""Índice de la documentación de la SF (docs/indice-de-la-documentacion.md): lista los informes y comprueba los enlaces.

La tabla de qué es cada documento y cuándo abrirlo se escribe a mano. Solo el listado de informes sale de sf/informes/ (una sección por tipo, «Otros» para los que no lo declaran),
entre las marcas «<!-- informes:inicio -->» y «<!-- informes:fin -->», como el índice de decisiones. Si cambia un documento de sitio,
se actualiza a mano su fila.

Uso:
  python -I -X utf8 scripts/indice_documentacion.py              Rehace el listado de informes en el .md.
  python -I -X utf8 scripts/indice_documentacion.py --comprobar  No escribe: sale con 1 si el listado está desfasado o si
                                                                 un enlace relativo del .md apunta a una ruta que no existe.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import quote, unquote

RAIZ = Path(__file__).resolve().parent.parent
INDICE = RAIZ / 'docs' / 'indice-de-la-documentacion.md'
INFORMES = RAIZ / 'sf' / 'informes'
OTROS = 'Otros'
INICIO, FIN = '<!-- informes:inicio -->', '<!-- informes:fin -->'


def datos_informe(md: Path) -> tuple[str, str, str]:
    """Título, tipo y fecha de un informe: el primer «# …» y, si hay cabecera, el antetítulo «… · Tipo · Mes AAAA»."""
    texto = md.read_text(encoding='utf-8')
    cabecera = ''
    if texto.startswith('---'):
        fin = texto.find('\n---', 3)
        cabecera, texto = texto[3:fin], texto[fin + 4:]
    m = re.search(r'^# (.+)$', texto, re.M)
    titulo = m.group(1).strip() if m else md.stem
    tipo = fecha = '—'
    a = re.search(r'^antetitulo:\s*(.+)$', cabecera, re.M)
    if a:
        partes = [p.strip() for p in a.group(1).split('·')]
        if len(partes) >= 3:
            tipo, fecha = partes[-2], partes[-1]
    return titulo, tipo, fecha


def listado() -> str:
    """Una sección de primer nivel por tipo de informe (el del antetítulo), en tabla; los que no declaran tipo, en «Otros», al final."""
    porTipo: dict[str, list] = {}
    for p in sorted(INFORMES.glob('*.md'), key=lambda p: datos_informe(p)[0].lower()):
        titulo, tipo, fecha = datos_informe(p)
        porTipo.setdefault(tipo if tipo != '—' else OTROS, []).append((titulo, fecha, p.name))
    orden = sorted(porTipo, key=lambda t: (t == OTROS, t.lower()))
    bloques = []
    for tipo in orden:
        lineas = [f'## {tipo}', '', '| Informe | Fecha |', '| --- | --- |']
        for titulo, fecha, nombre in porTipo[tipo]:
            lineas.append(f'| [{titulo}](../sf/informes/{quote(nombre)}) | {fecha} |')
        bloques.append('\n'.join(lineas))
    return '\n\n'.join(bloques)


def con_listado(texto: str) -> str:
    i, f = texto.find(INICIO), texto.find(FIN)
    if i < 0 or f < i:
        raise SystemExit(f'Faltan las marcas {INICIO} y {FIN} en {INDICE.name}')
    return con_cifras(texto[:i + len(INICIO)] + '\n' + listado() + '\n' + texto[f:])


def con_cifras(texto: str) -> str:
    """Pone en el título de cada sección «## …» el número de documentos que engloba, entre paréntesis: las filas de su tabla."""
    partes = re.split(r'^(## [^\r\n]+)', texto, flags=re.M)
    for k in range(1, len(partes), 2):
        filas = [l for l in partes[k + 1].split('\n') if l.startswith('| ')]
        if len(filas) > 2:  # la cabecera y su raya no cuentan
            partes[k] = re.sub(r' \(\d+\)$', '', partes[k]) + f' ({len(filas) - 2})'
    return ''.join(partes)


def enlaces_rotos(texto: str) -> list[str]:
    sin_codigo = re.sub(r'```.*?```', '', texto, flags=re.S)
    rotos = []
    for destino in re.findall(r'\]\(([^)\s]+)\)', sin_codigo):
        if destino.startswith(('http', '#', 'mailto:')):
            continue
        ruta = unquote(destino.split('#')[0])
        if ruta and not (INDICE.parent / ruta).exists():
            rotos.append(destino)
    return rotos


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--comprobar', action='store_true')
    args = ap.parse_args(argv)
    texto = INDICE.read_text(encoding='utf-8')
    nuevo = con_listado(texto)
    if args.comprobar:
        problemas = [f'Enlace a una ruta que no existe: {r}' for r in enlaces_rotos(nuevo)]
        if nuevo != texto:
            problemas.append('El listado de informes está desfasado: ejecuta scripts/indice_documentacion.py')
        print('\n'.join(problemas) or 'Índice de la documentación al día')
        return 1 if problemas else 0
    if nuevo != texto:
        INDICE.write_text(nuevo, encoding='utf-8', newline='\n')
    print('Listado de informes al día')
    return 0


if __name__ == '__main__':
    sys.exit(main())
