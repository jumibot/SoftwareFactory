"""Respalda un documento antes de sustituirlo por una versión nueva («Antes de sustituir un documento, se respalda en
_respaldo/», decisión 217).

    python respaldar.py <documento>.md <motivo>

Copia el .md, y su .html si lo tiene, a la subcarpeta _respaldo/ de la misma carpeta, como
<nombre>_antes-<motivo>.<ext>. El motivo son una o dos palabras de lo que cambia la versión nueva («rediseno»,
«sin-mapa»); si ya empieza por «antes», no se repite («antes-rediseno» da <nombre>_antes-rediseno). Volver
atrás es copiar de vuelta la versión respaldada, sin tocar git.

Si ya hay un respaldo con ese nombre, lleva detrás «-2», «-3»… (decisión 393). «cola.py documento» respalda sola, con
estos mismos nombres, la versión de develop.
"""
import re
import shutil
import sys
import unicodedata
from pathlib import Path


def motivo_limpio(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto.strip().lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^\w-]+", "-", t).strip("-")
    t = re.sub(r"^(?:antes(?:-+|$))+", "", t)  # el nombre ya lleva «_antes-»: que no salga «_antes-antes-»
    if not t:
        sys.exit("El motivo no puede quedar vacío: una o dos palabras de lo que cambia la versión nueva.")
    return t


def nombres_de_respaldo(tronco: str, motivo: str, extensiones: list[str], existe) -> list[str]:
    """Los nombres del respaldo de <tronco>, uno por extensión y con el mismo número: <tronco>_antes-<motivo> o, si ya
    existe alguno, con «-2», «-3»… (decisión 393). `existe` dice si un nombre está cogido."""
    base, n = f"{tronco}_antes-{motivo_limpio(motivo)}", 1
    while any(existe(f"{base}{'' if n == 1 else f'-{n}'}{x}") for x in (".md", ".html")):
        n += 1
    return [f"{base}{'' if n == 1 else f'-{n}'}{x}" for x in extensiones]


def respaldar(md: Path, motivo: str) -> list[Path]:
    if not md.is_file():
        sys.exit(f"No encuentro el documento: {md}")
    carpeta = md.parent / "_respaldo"
    origenes = [x for x in (md, md.with_suffix(".html")) if x.is_file()]
    destinos = [carpeta / x for x in nombres_de_respaldo(md.stem, motivo, [x.suffix for x in origenes],
                                                         lambda x: (carpeta / x).exists())]
    carpeta.mkdir(exist_ok=True)
    for o, d in zip(origenes, destinos):
        shutil.copy2(o, d)
    return destinos


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__.strip().splitlines()[2].strip())
    for d in respaldar(Path(sys.argv[1]), sys.argv[2]):
        print(d)


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows sin UTF-8: «✕» no la corta
        if hasattr(_flujo, 'reconfigure'):
            _flujo.reconfigure(encoding='utf-8')
    main()
