"""El diagrama como recurso del catálogo (decisión 314): el .md nombra su .diagrama y el generador lo dibuja.

Una línea sola, fuera del código, con la forma de una imagen cuyo archivo acaba en .diagrama:

    ![](diagramas/flujo.diagrama)

se sustituye, en cada generación, por la <figure> que dibuja el motor de la skill de diagramas
(`diagramas/scripts/generar_diagrama.py --fragmento --tema ""`): sin tema propio, la figura toma el estilo del
documento (decisión 307). La ruta es relativa a la carpeta del .md. El texto entre corchetes no se usa: el título,
la descripción y el pie salen de los datos del diagrama. El id de la figura es el nombre del archivo.
"""
import functools
import importlib.util
import re
import subprocess
import sys
import tempfile
from pathlib import Path

MOTOR = Path(__file__).resolve().parents[2] / "diagramas" / "scripts" / "generar_diagrama.py"
COMPROBADOR = MOTOR.with_name("comprobar_diagramas.py")
REFERENCIA = re.compile(r"^ {0,3}!\[[^\]\n]*\]\(\s*(?:<([^>\n]+\.diagrama)>|([^)\s]+\.diagrama))\s*\)\s*$")
VALLA = re.compile(r"^\s*(```|~~~)")


class ErrorDiagrama(Exception):
    pass


def referencias(md: str) -> list[tuple[int, str]]:
    """(número de línea, ruta) de cada referencia a un .diagrama, fuera de los bloques de código."""
    out, en_codigo = [], None
    for n, linea in enumerate(md.split("\n"), 1):
        v = VALLA.match(linea)
        if v:
            en_codigo = None if en_codigo == v.group(1) else (en_codigo or v.group(1))
            continue
        if en_codigo:
            continue
        m = REFERENCIA.match(linea)
        if m:
            out.append((n, m.group(1) or m.group(2)))
    return out


def huella_dibujos(md: Path) -> str:
    """Huella (12 caracteres) de los .diagrama que cita el .md, o "" si no cita ninguno. Un cambio en un dibujo
    deja viejo el HTML aunque el .md no cambie (tarea 470)."""
    import hashlib
    rutas = sorted({(md.parent / r).resolve() for _, r in referencias(md.read_text(encoding="utf-8"))})
    if not rutas:
        return ""
    h = hashlib.sha256()
    for r in rutas:
        h.update(r.name.encode("utf-8") + b"\0" + (r.read_bytes().replace(b"\r\n", b"\n") if r.is_file() else b"") + b"\0")
    return h.hexdigest()[:12]


def dibujar(ruta: Path) -> str:
    """La <figure> del .diagrama, del motor de la skill de diagramas, sin tema (la del documento)."""
    if not ruta.is_file():
        raise ErrorDiagrama(f"no existe {ruta}")
    with tempfile.TemporaryDirectory() as d:
        salida = Path(d) / "figura.html"
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(MOTOR), str(ruta), "--fragmento", "--tema", "",
                            "-o", str(salida)], capture_output=True, text=True, encoding="utf-8")
        avisos = [x for x in r.stderr.splitlines() if x.strip()]
        if r.returncode != 0 or not salida.is_file():
            raise ErrorDiagrama(f"{ruta.name}: " + ("; ".join(avisos) or f"el motor salió con {r.returncode}"))
        for a in avisos:  # p. ej. «sin horizontal»: el diagrama sale, solo en vertical
            print(f"Aviso ({ruta.name}): {a.lstrip('· ')}", file=sys.stderr)
        return salida.read_text(encoding="utf-8").strip()


@functools.lru_cache(maxsize=None)
def comprobador():
    """comprobar_diagramas.py, la herramienta de la skill de diagramas que abre la página en el navegador."""
    spec = importlib.util.spec_from_file_location("comprobar_diagramas", COMPROBADOR)
    cd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cd)
    return cd


def escribir(pagina: str, salida: Path) -> None:
    """Escribe el documento. Si tiene figuras que dibuja el navegador, lo abre una vez (la herramienta de la skill de
    diagramas): si una no se dibuja, ErrorDiagrama con cuál y por qué, sin dejar el documento nuevo ni tocar el de antes."""
    cd = comprobador()
    try:
        avisos = cd.escribir_dibujada(pagina, salida)
    except cd.FiguraSinDibujar as e:
        raise ErrorDiagrama("No se pudo dibujar un diagrama del documento:\n  " + "\n  ".join(str(e).splitlines())) from e
    for a in avisos or []:  # p. ej. «sin horizontal»: el diagrama sale, solo en vertical
        print(f"Aviso: {a}", file=sys.stderr)


def expandir(md: str, carpeta: Path, desplazamiento: int = 0) -> str:
    """El .md con cada referencia a un .diagrama sustituida por su figura. Se detiene si falta uno o el motor falla.
    desplazamiento: líneas de la cabecera de datos, para que los errores digan la línea del archivo."""
    refs = dict(referencias(md))
    if not refs:
        return md
    lineas = md.split("\n")
    errores = []
    for n, rel in refs.items():
        try:
            lineas[n - 1] = dibujar((carpeta / rel).resolve())
        except ErrorDiagrama as e:
            errores.append(f"línea {n + desplazamiento}: {e}")
    if errores:
        raise ErrorDiagrama("No se pudo dibujar un diagrama del documento:\n  " + "\n  ".join(errores))
    return "\n".join(lineas)
