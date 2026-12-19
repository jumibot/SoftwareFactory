"""Avisa de los HTML que no corresponden a su .md y de los .md de documento que no tienen HTML (tarea 470).

Uso (lo llama `documento_a_html.py --comprobar [carpeta]`): no escribe nada; sale con 1 si hay algún desfase.

Un documento del generador es un .md con la cabecera «---» de portada (destino, herramientas, version, tipo…) o con un
.html cuyo pie dice «fuente <nombre>.md · huella <12 caracteres>». No cuentan: _respaldo/, copias/, carpetas ocultas,
node_modules, assets/ (plantillas y muestras), tests/, ni el material de trabajo sin HTML (decisión 514: peticiones de diagramas, notas, plantillas, datos de
consulta), que no lleva esa cabecera. Un HTML sin ese pie no es del generador y no se mira.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import diagramas_recurso
import respaldar
from tema_identidad import huella_md

OMITIR = {"_respaldo", "copias", "node_modules", "__pycache__", "assets", "tests"}
CLAVES_PORTADA = {"destino", "herramientas", "version", "tipo", "antetitulo", "lema", "subtitulo", "estado", "producto"}
PIE = re.compile(r"fuente\s+(.+?)\s+·\s+huella\s+([0-9a-f]{12})(?:\s+·\s+dibujos\s+([0-9a-f]{12}))?")


def _recorrer(raiz: Path):
    for p in sorted(raiz.iterdir()):
        if p.name in OMITIR or p.name.startswith("."):
            continue
        if p.is_dir():
            yield from _recorrer(p)
        elif p.suffix in (".md", ".html"):
            yield p


def _es_documento(md: Path) -> bool:
    try:
        m = re.match(r"---\s*\n(.*?)\n---\s*\n", md.read_text(encoding="utf-8"), re.S)
    except (OSError, UnicodeDecodeError):
        return False
    if not m:
        return False
    claves = {l.split(":", 1)[0].strip().lower() for l in m.group(1).splitlines() if ":" in l}
    return bool(claves & CLAVES_PORTADA)


def revisar(raiz: Path) -> dict[str, list[str]]:
    """{"desfasados": [...], "sin_html": [...], "dibujos": [...], "sin_huella_de_dibujos": [...]}, rutas relativas a raiz."""
    raiz = raiz.resolve()
    r = {"desfasados": [], "sin_html": [], "dibujos": [], "sin_huella_de_dibujos": [], "_md": {}}
    rel = lambda p: p.relative_to(raiz).as_posix()
    for p in _recorrer(raiz):
        if p.suffix == ".html":
            try:
                pie = PIE.search(p.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):
                continue
            md = p.with_name(pie.group(1)) if pie else None
            if not pie or not md.is_file() or md.parent != p.parent:
                continue  # no es del generador, o su .md ya no está
            # La huella nueva no depende de CRLF/LF; la antigua era la de los bytes tal cual: vale cualquiera de las dos.
            if pie.group(2) not in (huella_md(md), hashlib.sha256(md.read_bytes()).hexdigest()[:12]):
                r["desfasados"].append(rel(p))
                r["_md"][rel(p)] = md
                continue
            actual = diagramas_recurso.huella_dibujos(md)
            if actual and pie.group(3) and actual != pie.group(3):
                r["dibujos"].append(rel(p))
                r["_md"][rel(p)] = md
            elif actual and not pie.group(3):
                r["sin_huella_de_dibujos"].append(rel(p))
        elif _es_documento(p) and not p.with_suffix(".html").is_file():
            r["sin_html"].append(rel(p))
            r["_md"][rel(p)] = p
    return r


def informar(raiz: Path) -> int:
    """Escribe la lista y devuelve el código de salida: 1 si hay desfasados o .md sin HTML; los avisos no lo cambian."""
    r = revisar(raiz)
    for clave, texto in (("desfasados", "HTML cuya huella no corresponde a su .md"),
                         ("dibujos", "HTML con un dibujo (.diagrama) cambiado desde que se generó"),
                         ("sin_html", ".md de documento sin HTML")):
        if r[clave]:
            print(f"{texto} ({len(r[clave])}):")
            print("".join(f"  {x}\n" for x in r[clave]), end="")
    if r["sin_huella_de_dibujos"]:
        print(f"Aviso: HTML con dibujos generado antes de que el pie llevara su huella; no se sabe si están al día "
              f"({len(r['sin_huella_de_dibujos'])}), se sabrá al regenerarlos:")
        print("".join(f"  {x}\n" for x in r["sin_huella_de_dibujos"]), end="")
    malos = r["desfasados"] + r["dibujos"] + r["sin_html"]
    print(f"{len(malos)} por regenerar." if malos else "Todos los HTML corresponden a su .md.")
    return 1 if malos else 0


# --- Regenerar ---------------------------------------------------------------------------------

SKILLS = Path(__file__).resolve().parents[2]
GENERADOR = Path(__file__).resolve().with_name("documento_a_html.py")
TIPOS_DE_CABECERA = (("informe", "informe_deliberativa"), ("documento fundacional", "documento_fundacional"),
                     ("documento de visión", "documento_vision"), ("cómo funciona", "documento_vision"),
                     ("documento explicativo", "documento_vision"))


def perfil_de(md: Path) -> tuple[Path | None, str]:
    """(perfil.json, de dónde sale) del tipo de un documento: la skill que dice su HTML anterior (#sf-documento) o,
    sin ella, el «tipo:» de la cabecera del .md. (None, motivo) si no se puede saber."""
    skill, origen = "", ""
    html = md.with_suffix(".html")
    if html.is_file():
        m = re.search(r'id="sf-documento">(.*?)</script>', html.read_text(encoding="utf-8", errors="replace"), re.S)
        if m:
            try:
                skill = json.loads(m.group(1)).get("skill", "")
            except ValueError:
                pass
        origen = "el HTML anterior"
    if not skill:
        cab = re.match(r"---\s*\n(.*?)\n---\s*\n", md.read_text(encoding="utf-8"), re.S)
        tipo = ""
        for linea in (cab.group(1).splitlines() if cab else []):
            if linea.lower().startswith("tipo:"):
                tipo = linea.split(":", 1)[1].strip().lower()
        skill = next((s for ini, s in TIPOS_DE_CABECERA if tipo.startswith(ini)), "")
        origen = "la cabecera del .md"
    perfil = SKILLS / skill / "perfil.json" if skill else None
    if perfil and perfil.is_file():
        return perfil, origen
    return None, "ni su HTML anterior ni la cabecera (tipo:) dicen de qué tipo es"


def motivo(salida: str, codigo: int) -> str:
    """El motivo de un fallo del generador, en una línea. Con traza (excepción), su última línea; si no, el mensaje
    de sys.exit: la primera línea que no sea un aviso («Aviso: …» y lo que lo continúa, con sangría)."""
    lineas = [x.rstrip() for x in salida.strip().splitlines() if x.strip()]
    if any(x.startswith("Traceback (most recent call last)") for x in lineas):
        return lineas[-1]
    aviso = False
    for x in lineas:
        if x.startswith("Aviso:"):
            aviso = True
        elif aviso and x[0].isspace():
            continue
        else:
            return x.strip()
    return f"el generador sale con {codigo}"


def generar(md: Path, perfil: Path) -> str | None:
    """Genera el HTML de `md` con el perfil de su tipo. Devuelve por qué no ha salido, o None."""
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(GENERADOR), str(md), "--perfil", str(perfil)],
                       capture_output=True, text=True, encoding="utf-8")
    if not r.returncode:
        return None
    return motivo(r.stderr or r.stdout, r.returncode)


def regenerar(rutas: list[Path]) -> int:
    """Regenera los HTML desfasados (y los .md sin HTML) bajo las carpetas o de los archivos dados, con el perfil de su tipo.
    Antes de escribir respalda; el que no sepa de qué tipo es, no lo toca. Devuelve 1 si alguno no se pudo regenerar."""
    pendientes: dict[Path, str] = {}
    for ruta in rutas or [Path(".")]:
        ruta = ruta.resolve()
        if ruta.is_file():
            md = ruta.with_suffix(".md")
            r = revisar(md.parent)
            for rel, m in r["_md"].items():
                if m.resolve() == md:
                    pendientes[m.resolve()] = rel
        else:
            r = revisar(ruta)
            pendientes.update({m.resolve(): rel for rel, m in r["_md"].items()})
    if not pendientes:
        print("Nada por regenerar.")
        return 0
    fallos = 0
    for md, rel in sorted(pendientes.items()):
        perfil, origen = perfil_de(md)
        if not perfil:
            print(f"No se toca {rel}: {origen}. Se regenera a mano con el generador de su tipo.")
            fallos += 1
            continue
        if md.with_suffix(".html").is_file():
            respaldar.respaldar(md, "regenerar")
        error = generar(md, perfil)
        if error:
            print(f"Falló {rel} ({perfil.parent.name}): {error}")
            fallos += 1
        else:
            print(f"Regenerado {rel} con {perfil.parent.name} (tipo según {origen}).")
    return 1 if fallos else 0
