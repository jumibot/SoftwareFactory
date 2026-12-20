"""Generador común de los documentos de la SF: convierte un .md a HTML con maqueta editorial.

Uso:
    python <skills>/crear_documentos/scripts/documento_a_html.py <documento>.md [--perfil <perfil.json>]
        [--estilo <ruta>|ninguno] [--tema <nombre>|<ruta .json>] [--identidad <carpeta>|ninguna] [--logo <ruta>|ninguno]
        [--producto "..."] [--tipo "..."] [--destino proyecto|usuario] [--herramientas "..."]
    python <skills>/crear_documentos/scripts/documento_a_html.py --comprobar [<proyecto>]
    python <skills>/crear_documentos/scripts/documento_a_html.py --regenerar [<proyecto>|<documento>.md ...]

Genera el .html junto al .md. La sintaxis de los recursos está en la skill crear_documentos (SKILL.md,
«Catálogo de recursos»). Cada tipo de documento (fundacional, informe…) tiene su perfil (perfil.json en su skill):
su tipo por defecto, los recursos del catálogo que usa y sus propios CSS y JS. Sin perfil, todos los recursos.
El aspecto lo fija el estilo del proyecto, docs/identidad/estilo.json (scripts/estilo_proyecto.py, decisiones 316 a 323);
sin él, los valores por defecto de un tema (scripts/tema_identidad.py), con un aviso.
Paquetes de Python necesarios: markdown, Pillow (solo si hay un logo que no es SVG).
"""

from __future__ import annotations

import argparse, html as html_mod, json, re, sys
from pathlib import Path

import collections
import markdown

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from tema_identidad import (BASE, BLANCO, CLAVES_IDENTIDAD, NEGRO, bloque_kit, buscar_identidad, cargar_tema,  # noqa: E402
                            colores_a_variables, contraste, destino_documento, diagramas_estilos, diagramas_scripts, enlaces_externos,
                            herramientas_activas, huella_md, kit_estilos, legible, legible_sobre_su_fondo, kit_scripts, luminancia,
                            lector_estilos, lector_scripts,
                            logo_data_uri, oscuro_de, procedencia, traducir_colores, variables_css)
import diagramas_recurso  # noqa: E402
import estilo_proyecto  # noqa: E402
from resaltar_codigo import resaltar  # noqa: E402  coloreado de sintaxis de los bloques de código

ASSETS = AQUI.parent / "assets"
RUTA_CSS = "skills/crear_documentos/assets/estilo_documento.css"
CSS = (BASE / RUTA_CSS).read_text(encoding="utf-8")
# Bloques «::: tipo» del catálogo. Un perfil elige cuáles usa su tipo de documento.
BLOQUES = ("tarjetas", "fichas", "columnas", "fuentes", "preguntas", "infografia")
PERMITIDOS = set(BLOQUES)  # los que deja usar el perfil del tipo de documento (main)
NOMBRE_PERFIL = ""
CARPETA_DOC = Path(".")  # la carpeta del .md: las rutas de las infografías son relativas a ella (main)
# Cómo se lee el tipo de documento (perfil.json): «subsecciones»: «plegables» pliega cada ### (abierta) y cada ####
# (plegada) del cuerpo de una sección; «anclas»: «sin-tildes» calcula los id como la maqueta antigua de la visión, para
# que los enlaces a sus secciones sigan valiendo al migrarla (decisión 309).
SUBSECCIONES = "no"
ANCLAS = "con-tildes"
USADOS: "collections.Counter[str]" = collections.Counter()  # id calculados, para no repetir ninguno
NARRATIVA_CSS = "skills/crear_documentos/assets/narrativa.css"
EXTENSIONES = ["tables", "fenced_code", "sane_lists", "attr_list", "md_in_html", "def_list"]
esc = html_mod.escape


# --- Cabecera de datos -------------------------------------------------------------------------

def leer_cabecera(raw: str) -> tuple[dict, str]:
    """Datos de portada entre dos líneas «---» al principio (clave: valor, una por línea)."""
    datos = {}
    m = re.match(r"---\s*\n(.*?)\n---\s*\n", raw, re.S)
    if not m:
        return datos, raw
    for linea in m.group(1).splitlines():
        if ":" in linea:
            k, v = linea.split(":", 1)
            datos[k.strip().lower()] = v.strip()
    return datos, raw[m.end():]


# --- Código del documento --------------------------------------------------------------------
# Todo lo que parte el Markdown por líneas (secciones «## », título, «::: bloques», «###» de tarjetas, listas) debe ver
# el código de una valla como texto opaco: una línea «## …» de un ejemplo no es un encabezado. Un solo sitio lo
# garantiza: proteger_codigo() marca cada línea de dentro de una valla (``` o ~~~, de tres signos o más, también
# sangrada) con un carácter invisible al principio, de modo que ninguna expresión que busque «^…» la reconozca, y
# a_html() lo quita justo antes de convertir a HTML. Las líneas de las vallas no se marcan.
MARCA_CODIGO = "\ue000"
RE_VALLA = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")


def proteger_codigo(md: str) -> str:
    """Marca con MARCA_CODIGO las líneas de dentro de las vallas de código (se cierran con una valla del mismo signo,
    igual o más larga y sin texto detrás; sin cierre, valen hasta el final)."""
    out, valla = [], None
    for linea in md.split("\n"):
        m = RE_VALLA.match(linea)
        if valla is None:
            if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
                valla = m.group(1)
            out.append(linea)
        elif m and m.group(1)[0] == valla[0] and len(m.group(1)) >= len(valla) and not m.group(2).strip():
            valla = None
            out.append(linea)
        else:
            out.append(MARCA_CODIGO + linea)
    return "\n".join(out)


def quitar_marcas_de_codigo(md: str) -> str:
    return md.replace(MARCA_CODIGO, "")


# --- Bloques «::: tipo» -----------------------------------------------------------------------

def arbol_bloques(lineas: list[str]) -> list:
    """Agrupa los bloques «::: tipo args» … «:::» (anidables) en nodos (tipo, args, hijos)."""
    raiz, pila = [], []
    actual = raiz
    for linea in lineas:
        m = re.match(r"^:::\s*(\w+)\s*(.*?)\s*$", linea)
        if m:
            nodo = (m.group(1).lower(), m.group(2), [])
            actual.append(nodo)
            pila.append(actual)
            actual = nodo[2]
        elif re.match(r"^:::\s*$", linea) and pila:
            actual = pila.pop()
        else:
            actual.append(linea)
    return raiz


def trocear(hijos: list, por_titulo: bool) -> tuple[list, list[list]]:
    """Separa los hijos de un bloque en piezas: en cada título (### o ####) o en cada línea «|||»."""
    intro, piezas, nivel = [], [], None
    for h in hijos:
        corta = False
        if isinstance(h, str):
            if por_titulo:
                t = re.match(r"^(#{3,4})\s", h)
                if t and (nivel is None or len(t.group(1)) == nivel):
                    nivel = len(t.group(1))
                    corta = True
            elif h.strip() == "|||":
                piezas.append([])
                continue
        if corta:
            piezas.append([h])
        elif piezas:
            piezas[-1].append(h)
        elif por_titulo:
            intro.append(h)
        else:
            piezas.append([h])
    return intro, piezas


# --- Tarjetas con color, icono y plegado ----------------------------------------------------------
# «#### Título {color=turquesa icono=codigo}» en la primera línea de una tarjeta: cabecera con el color
# de fondo y el icono; «::: tarjetas 3 plegables»: cada tarjeta es un <details> con la cabecera siempre a la vista.

OSCURO = {}  # la paleta oscura del documento, para los colores de las tarjetas en oscuro (la fija main)
COLORES = {"turquesa": "#1f7a7a", "naranja": "#a6501a", "verde": "#1f812d", "frambuesa": "#be185d",
           **estilo_proyecto.SIGNIFICADO}  # y los de significado (correcto, aviso, error, info), que fija el estilo
# «tarjetas.color: unico» del estilo: las tarjetas con color van todas en un color del tema, el rol de «tarjetas.tono»
# (primario-texto por defecto), con texto blanco a 4,5:1 o más en claro y en oscuro; los de significado se quedan,
# porque dicen algo. La fija main; sin él, cada una el suyo. Va como rgb() para que no pase a variable del tema, que
# en oscuro cambiaría y dejaría el texto blanco sin contraste.
COLOR_UNICO = ""
SOBRIAS = False  # «tarjetas.cabecera: sobria»: las de significado llevan su clase, para su borde de color
PLEGAR_TODAS = False  # «tarjetas.plegado: todas»: toda tarjeta de «::: tarjetas» con título es plegable, la diga o no el .md
ICONOS = {  # trazos de 24 × 24, sin relleno
    "codigo": '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>',
    "dialogo": '<path d="M4 5h11a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H9l-4 3v-3H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z"/><path d="M19 9h1a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-1v3l-3-3h-3"/>',
    "documento": '<path d="M6 2h8l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M14 2v5h5M8 13h8M8 17h6"/>',
    "rama": '<circle cx="6" cy="5" r="2.2"/><circle cx="6" cy="19" r="2.2"/><circle cx="18" cy="7" r="2.2"/><path d="M6 7.2v9.6M18 9.2c0 5-12 3-12 7.6"/>',
    "carpeta": '<path d="M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "lupa": '<circle cx="11" cy="11" r="7"/><path d="M21 21l-5-5"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/>',
    "aviso": '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.01"/>',
}


def mezclar(hex_color: str, con: str, t: float) -> str:
    a = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(con[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


# Los tipos de tarea de la cola (cola.py); el generador no lee la cola, que no está en git: «tarea-tipo» de la cabecera.
TIPOS_TAREA = ("deliberar", "investigar", "diseñar", "especificar", "implementar", "corregir", "documentar")


def numero_tarea(datos: dict) -> str:
    """Número de la tarea del documento: el campo «tarea» de la cabecera o, si no, el «Tarea N» del «estado». Vacío si no hay."""
    m = re.search(r"\d+", str(datos.get("tarea", ""))) or re.search(r"(?<!\w)Tarea\s+(\d+)", str(datos.get("estado", "")))
    return (m.group(1) if m and m.groups() else m.group(0)) if m else ""


OPCIONES_TARJETA = {"color", "icono", "pregunta", "opcion", "titulo"}

# «::: preguntas»: cada tarjeta es una pregunta con opciones («Opción A» / «:   …»), recomendación y estado.
# Solo se ven las abiertas y las decididas o separadas que aún no están aplicadas en el documento («por-aplicar»):
# una decidida o separada ya está en el texto, en el historial y en sf/decisiones, y no sale (decisión 511).
ESTADOS = {"abierta": "Abierta", "por-aplicar": "Por aplicar", "decidida": "Decidida", "separada": "Separada"}
OCULTOS = {"decidida", "separada"}
OPCIONES_PREGUNTA = {"icono", "estado", "recomendada", "elegida", "destino"}
OCULTAS: set[str] = set()  # los id de las preguntas que no salen: sus opciones en su sitio dejan de serlo


def svg_icono(icono: str) -> str:
    return (f'<svg class="tarjeta-icono" viewBox="0 0 24 24" width="26" height="26" aria-hidden="true" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONOS[icono]}</svg>')


def opciones_pregunta(opciones: dict, titulo: str) -> tuple[str, str, str]:
    """Clases, atributos y marca de estado de una pregunta. Valida estado, recomendada, elegida y destino."""
    estado = opciones.get("estado", "abierta").lower()
    if estado not in ESTADOS:
        sys.exit(f"Estado de pregunta no válido: «{estado}» en «{titulo}». Posibles: {', '.join(ESTADOS)}.")
    if "elegida" in opciones and estado not in ("decidida", "por-aplicar"):
        sys.exit(f"«elegida» solo vale con estado=decidida o estado=por-aplicar: «{titulo}».")
    if "destino" in opciones and estado not in ("separada", "por-aplicar"):
        sys.exit(f"«destino» solo vale con estado=separada o estado=por-aplicar: «{titulo}».")
    if estado == "por-aplicar" and ("elegida" in opciones) == ("destino" in opciones):
        sys.exit(f"Una pregunta por aplicar lleva «elegida=…» (decidida) o «destino=…» (separada): «{titulo}».")
    if estado == "abierta" and "recomendada" not in opciones:
        print(f"Aviso: la pregunta «{titulo}» está abierta y no tiene opción recomendada (recomendada=…).", file=sys.stderr)
    # Por aplicar: con la marca y el aspecto de la decidida o la separada que es, y «por aplicar» detrás.
    clase = ("decidida" if "elegida" in opciones else "separada") if estado == "por-aplicar" else estado
    marca = ESTADOS[clase]
    if opciones.get("elegida"):
        marca += f" · {opciones['elegida']}"
    elif opciones.get("destino"):
        marca += f" · {opciones['destino'].replace('_', ' ')}"
    if estado == "por-aplicar":
        marca += " · por aplicar"
        clase += " por-aplicar"
    datos = "".join(f' data-{k}="{esc(opciones[k])}"' for k in ("recomendada", "elegida") if opciones.get(k))
    return f" pregunta {clase}", datos, f'<span class="estado-pregunta {clase}">{esc(marca)}</span>'


def tarjeta(clase: str, piezas: list, plegable: bool, pregunta: bool = False) -> list[str]:
    """Una tarjeta. Sin color ni plegado, como siempre: <article> con su Markdown. Una pregunta lleva siempre cabecera."""
    titulo = piezas[0] if piezas and isinstance(piezas[0], str) else ""
    m = re.match(r"^(#{3,4})\s+(.*?)\s*\{(?![:#.])([^}]*)\}\s*(\{:?\s*#[\w-]+\s*\})?\s*$", titulo)
    opciones = {}
    validas = OPCIONES_PREGUNTA if pregunta else OPCIONES_TARJETA
    if m:
        opciones = dict(re.findall(r"(\w+)=(\S+)", m.group(3)))
        desconocidas = set(opciones) - validas
        if desconocidas:
            sys.exit(f"Opción de {'pregunta' if pregunta else 'tarjeta'} desconocida: {', '.join(sorted(desconocidas))}. "
                     f"Posibles: {', '.join(sorted(validas))}.")
    if not opciones and not plegable and not pregunta:
        return ["", f'<article class="{clase}" markdown="1">', ""] + emitir(piezas) + ["", "</article>", ""]
    if m:
        nivel, texto, ident = m.group(1), m.group(2), m.group(4)
    else:
        t = re.match(r"^(#{3,4})\s+(.*?)\s*(\{:?\s*#[\w-]+\s*\})?\s*$", titulo)
        if not t:
            que = "pregunta" if pregunta else "tarjeta con color o plegable"
            sys.exit(f"Una {que} empieza por su título ### o ####: «{titulo}»")
        nivel, texto, ident = t.group(1), t.group(2), t.group(3)
    ident = re.search(r"#([\w-]+)", ident).group(1) if ident else ""
    if pregunta and opciones.get("estado", "abierta").lower() in OCULTOS:
        # Decidida o separada y ya aplicada: no sale (decisión 511). Su ancla queda, para los enlaces que la citan.
        opciones_pregunta(opciones, texto)  # se valida igual
        if not ident:
            return []
        OCULTAS.add(ident)
        return ["", f'<div class="pregunta-aplicada" id="{ident}"></div>', ""]
    estilo, clases, datos, marca = "", clase + " con-cabecera", "", ""
    color = opciones.get("color")
    if color:
        if COLOR_UNICO and color not in estilo_proyecto.SIGNIFICADO:
            color = COLOR_UNICO
        color = COLORES.get(color, color)
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            sys.exit(f"Color de tarjeta no válido: «{opciones['color']}». Posibles: {', '.join(COLORES)} o #rrggbb.")
        fondo = f"rgb({' '.join(str(int(color[i:i + 2], 16)) for i in (1, 3, 5))})" if color == COLOR_UNICO else color
        estilo = (f' style="--c:{fondo};--c-oscuro:{mezclar(color, "#000000", .35)};'
                  f'--c-borde:{mezclar(color, "#ffffff", .7)};--c-suave:{mezclar(color, "#ffffff", .9)}')
        if OSCURO:  # en oscuro, los campos y los chips con el color aclarado hasta 4,5:1 (decisión 350)
            # Los chips (dd > ul > li) llevan ese color sobre su propio fondo, más claro que la página: cuenta también.
            claro = legible_sobre_su_fondo(color, [OSCURO["pagina"], OSCURO["superficie"], OSCURO["fondo-suave"]],
                                           OSCURO["superficie"], .16)
            estilo += (f';--c-oscuro-o:{claro};--c-borde-o:{mezclar(OSCURO["pagina"], claro, .55)};'
                       f'--c-suave-o:{mezclar(OSCURO["superficie"], claro, .16)}')
        estilo += '"'
        clases += " con-color"
        if SOBRIAS and opciones["color"] in estilo_proyecto.SIGNIFICADO:
            clases += " con-significado"
    if pregunta:
        extra, datos, marca = opciones_pregunta(opciones, texto)
        clases += extra
    elif "pregunta" in opciones or "opcion" in opciones:
        # Una tarjeta que es una opción de una pregunta, para elegirla en su sitio (respuestas.js).
        if not ("pregunta" in opciones and "opcion" in opciones):
            sys.exit(f"Una tarjeta opción lleva «pregunta=…» y «opcion=…» a la vez: «{texto}».")
        datos = "".join(f' data-{k}="{esc(opciones[k].replace("_", " ") if k == "titulo" else opciones[k])}"'
                        for k in ("pregunta", "opcion", "titulo") if k in opciones)
    icono = opciones.get("icono")
    if icono and icono not in ICONOS:
        sys.exit(f"Icono de tarjeta desconocido: «{icono}». Posibles: {', '.join(ICONOS)}.")
    svg = svg_icono(icono) if icono else ""
    h = f"h{len(nivel)}"
    texto_html = re.sub(r"^<p>|</p>$", "", markdown.markdown(texto).strip())
    cabecera = f'{svg}<{h} class="tarjeta-titulo">{texto_html}</{h}>{marca}'
    id_attr = f' id="{ident}"' if ident else ""
    if plegable:
        clases += " plegable"
        return (["", f'<details class="{clases}"{id_attr}{estilo}{datos} open markdown="1">',
                 f'<summary class="tarjeta-cabecera">{cabecera}</summary>', "", '<div class="tarjeta-cuerpo" markdown="1">', ""]
                + emitir(piezas[1:]) + ["", "</div>", "</details>", ""])
    return (["", f'<article class="{clases}"{id_attr}{estilo}{datos} markdown="1">',
             f'<div class="tarjeta-cabecera">{cabecera}</div>', "", '<div class="tarjeta-cuerpo" markdown="1">', ""]
            + emitir(piezas[1:]) + ["", "</div>", "</article>", ""])


def marcar_preguntas(h: str) -> str:
    """En cada pregunta, los campos «Opción X» se marcan como opciones; la recomendada y la elegida llevan su marca, y
    «Recomendación» y «Decisión» se destacan. Comprueba que la recomendada y la elegida existen."""
    def una(m):
        html = m.group(0)
        apertura = html[:html.index(">") + 1]
        rec = re.search(r'data-recomendada="([^"]+)"', apertura)
        ele = re.search(r'data-elegida="([^"]+)"', apertura)
        rec, ele = (rec.group(1) if rec else None), (ele.group(1) if ele else None)
        letras = []

        def opcion(om):
            letra = om.group(1)
            letras.append(letra)
            clases, marcas = ["opcion"], []
            if letra == rec:
                clases.append("recomendada")
                marcas.append('<span class="marca-opcion recomendada">Recomendada</span>')
            if letra == ele:
                clases.append("elegida")
                marcas.append('<span class="marca-opcion elegida">Elegida</span>')
            if ele and letra != ele:
                clases.append("descartada")
            c = " ".join(clases)
            return f'<dt class="{c}">Opción {letra}{"".join(marcas)}</dt>\n<dd class="{c}">'

        html = re.sub(r"<dt>Opción\s+([A-Za-z0-9]+)\s*</dt>\s*<dd>", opcion, html)

        def campo(cm):
            c = "recomendacion" if cm.group(1) == "Recomendación" else "decision"
            return f'<dt class="{c}">{cm.group(1)}</dt>\n<dd class="{c}">'

        html = re.sub(r"<dt>(Recomendación|Decisión)</dt>\s*<dd>", campo, html)
        titulo = re.search(r'class="tarjeta-titulo">(.*?)</h[34]>', html, re.S)
        titulo = re.sub(r"<[^>]+>", "", titulo.group(1)) if titulo else ""
        for nombre, letra in (("recomendada", rec), ("elegida", ele)):
            if letra and letra not in letras:
                sys.exit(f"La pregunta «{titulo}» da {nombre}={letra}, pero no tiene «Opción {letra}». "
                         f"Opciones: {', '.join(letras) or 'ninguna'}.")
        return html
    # El cierre es el de su misma etiqueta, no el primero: una pregunta puede llevar dentro otra tarjeta.
    salida, pos = [], 0
    for ap in re.finditer(r'<(article|details) class="tarjeta[^"]*\bpregunta\b[^"]*"[^>]*>', h):
        if ap.start() < pos:
            continue
        nivel, fin = 0, None
        for t in re.finditer(rf"<(/?){ap.group(1)}\b", h[ap.start():]):
            nivel += -1 if t.group(1) else 1
            if nivel == 0:
                fin = ap.start() + t.end() + 1  # tras el «>» del cierre
                break
        if fin is None:
            continue
        salida += [h[pos:ap.start()], una(re.match(r"(?s).*", h[ap.start():fin]))]
        pos = fin
    return "".join(salida) + h[pos:]


def emitir(nodos: list) -> list[str]:
    """Convierte el árbol a Markdown con <div markdown="1">, que entiende md_in_html."""
    out = []
    for n in nodos:
        if isinstance(n, str):
            out.append(n)
            continue
        tipo, args, hijos = n
        if tipo in BLOQUES and tipo not in PERMITIDOS:
            sys.exit(f"El {NOMBRE_PERFIL or 'perfil'} no usa el recurso «::: {tipo}». Recursos de este tipo de documento: "
                     f"{', '.join(b for b in BLOQUES if b in PERMITIDOS)}. Si le hace falta, se añade a su perfil.json.")
        abre = lambda cls, tag="div": ["", f'<{tag} class="{cls}" markdown="1">', ""]
        cierra = lambda tag="div": ["", f"</{tag}>", ""]
        if tipo in ("tarjetas", "fichas", "preguntas"):
            opciones = args.split()
            cols = next((a for a in opciones if a in ("1", "2", "3")), "3" if tipo == "tarjetas" else "2")
            plegables = "plegables" in opciones
            intro, piezas = trocear(hijos, por_titulo=True)
            out += emitir(intro)
            clase = "tarjeta ficha" if tipo == "fichas" else "tarjeta"
            def con_titulo(p):  # «tarjetas.plegado: todas»: solo las que empiezan por su título
                return bool(p and isinstance(p[0], str) and re.match(r"^#{3,4}\s+\S", p[0]))
            hechas = [tarjeta(clase, p, plegables or (PLEGAR_TODAS and tipo == "tarjetas" and con_titulo(p)),
                              pregunta=tipo == "preguntas") for p in piezas]
            # Las anclas de las preguntas que no salen van fuera de la rejilla; sin ninguna tarjeta, no hay rejilla.
            visibles = [h for h in hechas if any(x.startswith(("<article", "<details")) for x in h)]
            for h in hechas:
                if h not in visibles:
                    out += h
            if visibles or not piezas:
                out += abre(f"{'tarjetas preguntas' if tipo == 'preguntas' else tipo} cols-{cols}")
                for h in visibles:
                    out += h
                out += cierra()
        elif tipo == "columnas":
            _, piezas = trocear(hijos, por_titulo=False)
            opciones = args.split()
            if "figura" in opciones:
                # Figura explicada (decisión 491): la explicación a la izquierda y la figura a la derecha, fija mientras se lee.
                if len(piezas) != 2:
                    sys.exit("«::: columnas figura» lleva dos partes separadas por «|||»: la explicación y la figura.")
                pct = next((a for a in opciones if a.isdigit()), "45")
                if not 30 <= int(pct) <= 60:
                    sys.exit(f"«::: columnas figura {pct}»: el ancho de la explicación va de 30 a 60 (%).")
                out += ["", f'<div class="columnas cols-2 figura-explicada" style="--explicacion:{pct}%" markdown="1">', ""]
                out += abre("columna explicacion") + emitir(piezas[0]) + cierra()
                out += abre("columna figura-fija") + abre("figura-pegada") + emitir(piezas[1]) + cierra() + cierra()
                out += cierra()
                continue
            out += abre(f"columnas cols-{len(piezas) or 1}")
            for p in piezas:
                out += abre("columna") + emitir(p) + cierra()
            out += cierra()
        elif tipo == "fuentes":
            out += abre("fuentes") + emitir(hijos) + cierra()
        elif tipo == "infografia":
            out += ["", infografia(args, hijos), ""]
        else:
            sys.exit(f"Bloque desconocido «::: {tipo}». Posibles: {', '.join(BLOQUES)}.")
    return out


# «::: infografia <ruta.html> [alto=640]» y, dentro, el pie: la infografía técnica en un marco a lo ancho de la columna,
# con su pie y un enlace para abrirla aparte; al imprimir, su imagen fija (<ruta>.png, de imagen_fija.py) (decisión 315).
def infografia(args: str, hijos: list) -> str:
    partes = args.split()
    ruta = next((a for a in partes if not a.startswith("alto=")), "")
    alto = next((a[5:] for a in partes if a.startswith("alto=")), "640")
    if not ruta.endswith(".html"):
        sys.exit("«::: infografia» necesita la ruta de la página de la infografía (.html), relativa al documento: "
                 "«::: infografia infografias/equipo.html alto=640».")
    if not alto.isdigit() or not 360 <= int(alto) <= 1200:
        sys.exit(f"«::: infografia {args}»: «alto» es un número de píxeles de 360 a 1200 (por defecto, 640).")
    pagina = CARPETA_DOC / ruta
    if not pagina.is_file():
        sys.exit(f"«::: infografia»: no encuentro {pagina}. La ruta es relativa a la carpeta del documento.")
    titulo = re.search(r"<title>(.*?)</title>", pagina.read_text(encoding="utf-8"), re.S)
    titulo = html_mod.unescape(titulo.group(1).strip()) if titulo else Path(ruta).stem
    pie_md = "\n".join(h for h in hijos if isinstance(h, str)).strip()
    if any(not isinstance(h, str) for h in hijos):
        sys.exit("«::: infografia» solo lleva dentro el pie, sin otros bloques.")
    pie = re.sub(r"^<p>|</p>$", "", markdown.markdown(pie_md, extensions=EXTENSIONES).strip()) if pie_md else ""
    fija = Path(ruta).with_suffix(".png").as_posix()
    if (CARPETA_DOC / fija).is_file():
        imagen = f'<img class="infografia-fija" src="{esc(fija)}" alt="Vista principal de {esc(titulo)}">'
    else:
        imagen = ""
        print(f"Aviso: la infografía {ruta} no tiene su imagen fija ({fija}): al imprimir solo sale el pie. "
              "Se guarda con infografia_tecnica/scripts/imagen_fija.py.", file=sys.stderr)
    abrir = f'<a class="infografia-abrir" href="{esc(ruta)}" target="_blank" rel="noopener">Abrir aparte ↗</a>'
    direccion = f'<span class="infografia-direccion">{esc(ruta)}</span>'
    return (f'<figure class="infografia" style="--infografia-alto: {alto}px">'
            f'<div class="infografia-marco"><iframe src="{esc(ruta)}" title="{esc(titulo)}" loading="lazy" '
            f'allow="fullscreen"></iframe></div>{imagen}'
            f'<figcaption>{pie}{" · " if pie else ""}{abrir}{direccion}</figcaption></figure>')


def a_html(md: str) -> str:
    md = quitar_marcas_de_codigo("\n".join(emitir(arbol_bloques(separar_listas(md).splitlines()))))
    return cifras_en_fila(cifras_de_listas(marcar_preguntas(markdown.Markdown(extensions=EXTENSIONES).convert(md))))


def cifras_en_fila(html: str) -> str:
    """Dos o más cifras destacadas seguidas (<p class="metrica">) van en un <div class="metricas"> que las reparte en fila."""
    return re.sub(r'(?:<p class="metrica">(?:(?!</p>).)*</p>\s*){2,}', lambda m: f'<div class="metricas">{m.group(0).strip()}</div>'+'\n', html, flags=re.S)


# Contestar en la página las preguntas abiertas (tarea 475, decisiones 417 y 419): tools/kit_documentos/respuestas.js.
RESPUESTAS_CSS = "tools/kit_documentos/respuestas.css"
RESPUESTAS_JS = "tools/kit_documentos/respuestas.js"
# Comentar un punto de la página con Ctrl+Mayús+clic, en una página conectada (tarea 475): tools/kit_documentos/comentarios.js.
COMENTARIOS_CSS = "tools/kit_documentos/comentarios.css"
COMENTARIOS_JS = "tools/kit_documentos/comentarios.js"
# Poner al día la página abierta cuando Claude la regenera, por secciones (tarea 475): tools/kit_documentos/actualizar.js.
ACTUALIZAR_CSS = "tools/kit_documentos/actualizar.css"
ACTUALIZAR_JS = "tools/kit_documentos/actualizar.js"
RE_ABIERTA = re.compile(r'<(?:article|details) class="tarjeta[^"]*\bpregunta abierta\b')


def datos_respuestas(nombre: str, tipo: str, datos: dict, src: Path, perfil: dict) -> str:
    """El bloque JSON #sf-documento con lo que lleva el mensaje de las respuestas: título, tipo, versión, tarea, fuente,
    huella del .md (la del pie), la skill del tipo de documento (la carpeta de su perfil, si es una skill) y, si la
    cabecera lo da («al-responder: …»), la última línea del mensaje: lo que ha de hacer Claude con ellas."""
    import hashlib
    carpeta = perfil.get("_carpeta")
    skill = carpeta.name if carpeta and (carpeta / "SKILL.md").is_file() else ""
    version = datos.get("version", "")
    # «Versión 2.3 · 27/11/2026» → 2.3; «29-11-2026 · sf 2.0.1» → 2.0.1: primero el número con punto
    numero = re.search(r"\d+(?:\.\d+)+", version) or re.search(r"\d+", version)
    meta = {"titulo": nombre, "tipo": tipo, "version": numero.group(0) if numero else version, "tarea": numero_tarea(datos),
            "fuente": src.name, "huella": huella_md(src), "skill": skill,
            "alResponder": datos.get("al-responder", "")}
    js = json.dumps(meta, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/json" id="sf-documento">{js}</script>'


def cifras_de_listas(html: str) -> str:
    """Cada lista numerada lleva en --cifras las del número más largo que pinta (dos como mínimo: «01»), para que su
    sangría le reserve el ancho sin un límite fijo de cifras (1000 elementos, o más)."""
    etiqueta = re.compile(r"<(/?)(ol|ul|li)\b([^>]*)>")
    pila, cuentas = [], {}
    for m in etiqueta.finditer(html):
        cierre, nombre, attrs = m.groups()
        if nombre in ("ol", "ul") and not cierre:
            inicio = re.search(r'\bstart="(-?\d+)"', attrs)
            pila.append([m.start(), nombre, int(inicio.group(1)) if inicio else 1, 0])
        elif nombre in ("ol", "ul") and pila:
            pos, tipo, inicio, n = pila.pop()
            if tipo == "ol":
                cuentas[pos] = max(2, len(str(abs(inicio + max(n, 1) - 1))))
        elif nombre == "li" and not cierre and pila:
            pila[-1][3] += 1
    if not any(c > 2 for c in cuentas.values()):
        return html
    partes, ultimo = [], 0
    for pos in sorted(cuentas):
        if cuentas[pos] > 2:
            partes += [html[ultimo:pos + 3], f' style="--cifras: {cuentas[pos]}"']
            ultimo = pos + 3
    return "".join(partes) + html[ultimo:]


# --- Retoques del HTML ---------------------------------------------------------------------------

def slug(texto: str) -> str:
    t = re.sub(r"<[^>]+>", "", texto).lower()
    t = re.sub(r"[^\w\s-]", "", t, flags=re.U)
    return re.sub(r"[\s_]+", "-", t).strip("-")


def slug_sin_tildes(texto: str) -> str:
    """El id de un título como lo calculaba la maqueta antigua de la visión (carcasa.py): sin el número de sección del
    principio («1.2 »), vocales sin tilde y el resto de signos como «-». Así un enlace a una sección sobrevive a la
    migración."""
    t = re.sub(r"<[^>]+>", "", texto).strip()
    t = re.sub(r"^\d+(?:\.\d+)*\s+", "", t).lower()
    for vocales, v in (("àáâãäå", "a"), ("èéêë", "e"), ("ìíîï", "i"), ("òóôõö", "o"), ("ùúûü", "u")):
        t = re.sub(f"[{vocales}]", v, t)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "section"


def id_calculado(texto: str) -> str:
    """El id de un título sin {#id}: el slug del perfil y, si ya se usó, con «-1», «-2»…"""
    base = slug_sin_tildes(texto) if ANCLAS == "sin-tildes" else slug(texto)
    n = USADOS[base]
    USADOS[base] += 1
    return base if n == 0 else f"{base}-{n}"


VACIAS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


def titulos_de_primer_nivel(h: str) -> list[tuple[int, int, str]]:
    """(inicio, fin, nivel) de cada <h3> y <h4> que no está dentro de otro elemento (tarjetas, recuadros, escenas…)."""
    hondo, res = 0, []
    for m in re.finditer(r"<!--.*?-->|<(/?)([a-zA-Z][\w:-]*)\b[^>]*?(/?)>", h, re.S):
        if m.group(0).startswith("<!--"):
            continue
        cierre, etiqueta, sola = m.group(1), m.group(2).lower(), m.group(3)
        if cierre:
            hondo = max(0, hondo - (etiqueta in ETIQUETAS_HTML))
            continue
        if hondo == 0 and etiqueta in ("h3", "h4"):
            fin = h.find(f"</{etiqueta}>", m.end())
            if fin >= 0:
                res.append((m.start(), fin + len(etiqueta) + 3, etiqueta))
        # Un «<tarea>» suelto del texto no es HTML: no abre nada (avisar_etiquetas_sueltas ya lo avisa).
        if not sola and etiqueta not in VACIAS and etiqueta in ETIQUETAS_HTML:
            hondo += 1
    return res


def plegar_subsecciones(cuerpo: str) -> str:
    """Cada ### de primer nivel abre una subsección plegable, abierta, hasta el siguiente ###; cada #### abre un detalle
    plegado hasta el siguiente #### o ###. El id va en el <details>, con el del título o calculado."""
    titulos = titulos_de_primer_nivel(cuerpo)
    if not titulos:
        return cuerpo
    out, abiertos = [cuerpo[:titulos[0][0]]], []
    for i, (ini, fin, nivel) in enumerate(titulos):
        m = re.match(rf"<{nivel}([^>]*)>(.*)</{nivel}>", cuerpo[ini:fin], re.S)
        ident = re.search(r'\bid="([^"]+)"', m.group(1))
        ident = ident.group(1) if ident else id_calculado(m.group(2))
        # Una opción en su sitio ({: data-pregunta="p7" data-opcion="A"}) sigue siéndolo en su subsección plegable.
        datos = "".join(f' {a}' for a in re.findall(r'\bdata-(?:pregunta|opcion|titulo)="[^"]*"', m.group(1)))
        # Un ### cierra la subsección abierta y su detalle; un ####, solo el detalle.
        while abiertos and (nivel == "h3" or abiertos[-1] == 4):
            out.append("</details>")
            abiertos.pop()
        if nivel == "h3":
            out.append(f'<details id="{ident}"{datos} class="subseccion" open><summary class="subseccion-summary">{m.group(2)}</summary>')
            abiertos.append(3)
        else:
            out.append(f'<details id="{ident}"{datos} class="subsubseccion"><summary class="subsubseccion-summary">{m.group(2)}</summary>')
            abiertos.append(4)
        out.append(cuerpo[fin:titulos[i + 1][0] if i + 1 < len(titulos) else len(cuerpo)])
    out += ["</details>"] * len(abiertos)
    return "".join(out)


# Colores del .md al tema: los de un rol escritos con los valores de los temas teal o morado (los gráficos SVG de la
# visión) pasan a las variables del tema, para que sigan los colores del documento. El código y los diagramas del
# catálogo, que ya usan las variables, no se tocan.
PROTEGIDOS = re.compile(r'<pre\b.*?</pre>|<code\b.*?</code>|<figure class="diagrama\b.*?</figure>', re.S)


def colores_al_tema(h: str, tema: dict) -> str:
    partes, ultimo = [], 0
    for m in PROTEGIDOS.finditer(h):
        partes += [traducir_colores(colores_a_variables(h[ultimo:m.start()]), tema), m.group(0)]
        ultimo = m.end()
    partes.append(traducir_colores(colores_a_variables(h[ultimo:]), tema))
    return "".join(partes)


SVG_BLOQUE = re.compile(r'<svg\b.*?</svg>', re.S)
SVG_ETIQUETA = re.compile(r'<(rect|text|g)\b([^>]*?)(/?)>|</(g)>')
SVG_RELLENO = re.compile(r'\bfill="([^"]+)"|\bstyle="[^"]*?\bfill:\s*([^;"]+)')


def _atributo(atributos: str, nombre: str):
    m = re.search(rf'\b{nombre}="([^"]*)"', atributos)
    try:
        return float(m.group(1)) if m else None
    except ValueError:
        return None


def _relleno(atributos: str) -> str:
    m = SVG_RELLENO.search(atributos)
    return ((m.group(1) or m.group(2)) if m else "").strip()


def _fondo_oscuro(relleno: str):
    """El color de un relleno en la página oscura: un #rrggbb fijo, un rol del tema (en su valor oscuro) o None."""
    if re.fullmatch(r"#[0-9a-fA-F]{6}", relleno):
        return relleno.lower()
    m = re.fullmatch(r"var\(--([\w-]+)\)", relleno)
    return OSCURO.get(m.group(1)) if m else None


def texto_svg_en_oscuro(h: str) -> tuple:
    """El texto de los esquemas SVG escritos a mano en el .md lleva su color fijo (#1f7a7a, var(--oscuro)) y, sobre la
    página oscura o sobre una caja que se oscurece, no se lee. Cada <text> cuyo color no llega a 4,5:1 sobre su caja
    (la más pequeña que lo contiene) o sobre la página, en oscuro, recibe una clase, y el CSS que sale lo aclara (o lo
    oscurece, si la caja es clara y fija) lo justo. Devuelve (html, css)."""
    reglas = {}
    pagina = OSCURO.get("pagina", "#1b1d2c") if OSCURO else None

    def svg(m):
        if not OSCURO:
            return m.group(0)
        # Solo cuenta lo que está fuera de un <g transform>: dentro, las coordenadas son otras.
        cajas, pila = [], []
        for e in SVG_ETIQUETA.finditer(m.group(0)):
            if e.group(4):
                if pila:
                    pila.pop()
            elif e.group(1) == "g":
                if not e.group(3):
                    pila.append("transform=" in e.group(2))
            elif e.group(1) == "rect" and not any(pila):
                x, y = (_atributo(e.group(2), k) or 0.0 for k in ("x", "y"))
                an, al = (_atributo(e.group(2), k) for k in ("width", "height"))
                fondo = _fondo_oscuro(_relleno(e.group(2)))
                if None not in (an, al) and fondo:
                    cajas.append((an * al, x, y, an, al, fondo))
        profundidad = []

        def texto(e):
            if e.group(4):
                if profundidad:
                    profundidad.pop()
                return e.group(0)
            if e.group(1) == "g":
                if not e.group(3):
                    profundidad.append("transform=" in e.group(2))
                return e.group(0)
            if e.group(1) != "text" or any(profundidad):
                return e.group(0)
            atributos = e.group(2)
            color = _relleno(atributos)
            propio = OSCURO.get("oscuro") if color == "var(--oscuro)" else (color.lower() if re.fullmatch(r"#[0-9a-fA-F]{6}", color) else None)
            if not propio:
                return e.group(0)
            x, y = _atributo(atributos, "x"), _atributo(atributos, "y")
            fondo = pagina
            if x is not None and y is not None:
                dentro = [c for c in cajas if c[1] <= x <= c[1] + c[3] and c[2] <= y <= c[2] + c[4]]
                if dentro:
                    fondo = min(dentro)[5]
            if contraste(propio, fondo) >= 4.5:
                return e.group(0)
            hacia = BLANCO if luminancia(fondo) < .4 else NEGRO
            nuevo = legible(propio, [fondo], hacia)
            clave = f"{propio[1:]}-{fondo[1:]}"
            reglas[clave] = nuevo
            if re.search(r'class="', atributos):
                atributos = re.sub(r'class="', f'class="ts-{clave} ', atributos, count=1)
            else:
                atributos += f' class="ts-{clave}"'
            return f"<text{atributos}{e.group(3)}>"

        return SVG_ETIQUETA.sub(texto, m.group(0))

    h = SVG_BLOQUE.sub(svg, h)
    css = "\n    ".join(f':root[data-theme="dark"] text.ts-{k} {{ fill: {v} !important; }}' for k, v in sorted(reglas.items()))
    return h, css


# Clases de los recursos que vienen de la visión (assets/narrativa.css): su estilo solo entra si el documento los usa.
USA_NARRATIVA = re.compile(r'class="(?:escena|caso|expediente|aviso-ficcion|ficha|comparativa|faq|ejemplo|subseccion|'
                           r'subsubseccion)\b|<figure(?:\s|>)')
# Lo narrativo que puede ir antes de la primera sección y no es portada (un prólogo en el lector, una escena, un caso).
RELATO_ANTES = re.compile(r'<div\b[^>]*\bclass="(?:lector|libro|escena|caso)\b')


def recuadros(h: str) -> str:
    """Citas → recuadros. «[!aviso]» o «[!decision]» en la primera línea eligen la variante;
    una primera línea solo en negrita es la etiqueta; sin nada de eso, es una cita destacada."""
    def uno(m):
        cuerpo = m.group(1).strip()
        variante = ""
        v = re.match(r"<p>\[!(aviso|decision|decisión)\]\s*(?:<br\s*/?>)?\s*", cuerpo)
        if v:
            variante = " " + v.group(1).replace("decisión", "decision")
            cuerpo = "<p>" + cuerpo[v.end():]
            cuerpo = re.sub(r"^<p>\s*</p>\s*", "", cuerpo)
        e = re.match(r"<p><strong>([^<]*?)</strong>\s*(?:<br\s*/?>|\n)\s*(.*)", cuerpo, re.S)
        if e:
            resto = e.group(2).strip()
            resto = ("<p>" + resto) if resto and not resto.startswith("<") else resto
            return f'<aside class="recuadro{variante}"><p class="recuadro-etiqueta">{e.group(1)}</p>{resto}</aside>'
        if variante or cuerpo.startswith("<p><strong>") or "<h3" in cuerpo or "<h4" in cuerpo:
            return f'<aside class="recuadro{variante}">{cuerpo}</aside>'
        return f'<blockquote class="destacado">{cuerpo}</blockquote>'
    return re.sub(r"<blockquote>(.*?)</blockquote>", uno, h, flags=re.S)


COLUMNA_CORTA = 8  # caracteres: una columna cuyas celdas son todas así de cortas (un número, un estado) no pide ancho


def etiquetar_tablas(h: str) -> str:
    """data-label en cada celda con el texto de su cabecera, para las fichas apiladas en el móvil, y clase «corta»
    en las celdas de las columnas de contenido breve, para que el ancho vaya a las columnas de texto."""
    def texto(x):
        return re.sub(r"<[^>]+>", "", x).strip()

    def una(tm):
        tabla = tm.group(0)
        heads = [texto(x) for x in re.findall(r"<th[^>]*>(.*?)</th>", tabla, re.S)]
        filas = [re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S) for r in re.findall(r"<tr>.*?</tr>", tabla, re.S)]
        n = len(heads)
        cortas = set()
        if n > 1:
            for i in range(n):
                cs = [f[i] for f in filas if i < len(f)]
                if cs and all(len(texto(c)) <= COLUMNA_CORTA and "<br" not in c for c in cs):
                    cortas.add(i)
        def clase(attrs, i):
            if i not in cortas:
                return attrs
            if 'class="' in attrs:
                return attrs.replace('class="', 'class="corta ', 1)
            return attrs + ' class="corta"'
        def fila(rm):
            k = iter(range(10 ** 6))
            def td(c):
                i = next(k)
                return f'<td{clase(c.group(1), i)} data-label="{heads[i] if i < n else ""}">'
            def th(c):
                return f'<th{clase(c.group(1), next(k))}>'
            r = re.sub(r"<th([^>]*)>", th, rm.group(0))
            k = iter(range(10 ** 6))
            return re.sub(r"<td([^>]*)>", td, r)
        return re.sub(r"<tr>.*?</tr>", fila, tabla, flags=re.S)
    return re.sub(r"<table>.*?</table>", una, h, flags=re.S)


def cabecera_seccion(linea: str) -> tuple[str, str, str, str]:
    """«Etiqueta | Título | Menú {#id}» → (etiqueta, título, menú, id). Sin «|», la sección no tiene etiqueta: ""."""
    ident = ""
    m = re.search(r"\s*\{:?\s*#([\w-]+)\s*\}\s*$", linea)
    if m:
        ident, linea = m.group(1), linea[:m.start()]
    partes = [p.strip() for p in linea.split("|")]
    etiqueta = partes[0] if len(partes) > 1 else ""
    titulo = partes[1] if len(partes) > 1 and partes[1] else partes[0]
    menu = partes[2] if len(partes) > 2 else ""
    return etiqueta, titulo, menu, ident or slug(titulo)


# Una sección de pendientes («Pendiente», «Pendientes», «Por decidir», «Lo que queda por decidir»…, en la etiqueta o
# en el título) lleva la clase «pendientes»: cada punto suyo (cada ### o, sin ###, cada elemento de sus listas) sale en
# «Preguntas» de la barra y se contesta con texto libre (respuestas.js). Si ya lleva «::: preguntas», son ellas.
RE_TITULO_PENDIENTES = re.compile(r"^(pendientes?|por decidir|lo que queda por decidir|queda por decidir)\b", re.I)
RE_PREGUNTA = re.compile(r'class="(?:tarjeta[^"]*\bpregunta\b|pregunta-aplicada")')
RE_INSITU = re.compile(r'\sdata-pregunta="[^"]+"[^>]*\sdata-opcion="|\sdata-opcion="[^"]+"[^>]*\sdata-pregunta="')
RE_PENDIENTES = re.compile(r'<details class="seccion\b[^"]*\bpendientes\b')


def sin_opciones_de_ocultas(html: str) -> str:
    """Una opción en su sitio (data-pregunta y data-opcion) de una pregunta que ya no sale deja de serlo (decisión 511)."""
    def etiqueta(m):
        t = m.group(0)
        if re.search(r'\sdata-pregunta="([^"]*)"', t).group(1) not in OCULTAS:
            return t
        return re.sub(r'\sdata-(?:pregunta|opcion|titulo)="[^"]*"', "", t)
    return re.sub(r'<[a-zA-Z][^<>]*\sdata-pregunta="[^"]*"[^<>]*>', etiqueta, html) if OCULTAS else html


def titulo_de_pendientes(etiqueta: str, titulo: str) -> bool:
    return any(RE_TITULO_PENDIENTES.match(re.sub(r"<[^>]+>", "", x).strip()) for x in (etiqueta, titulo) if x)


def es_de_pendientes(etiqueta: str, titulo: str, cuerpo: str) -> bool:
    return titulo_de_pendientes(etiqueta, titulo) and not RE_PREGUNTA.search(cuerpo)


def separar_listas(md: str) -> str:
    """Una lista pegada a la línea de antes («Lo más inmediato:» y debajo «- …») es una lista, como en GitHub, y no
    un párrafo con guiones: se le pone delante la línea en blanco. Vale en todo el documento. Empieza una lista «- »,
    «* », «+ » o «1. » (como GitHub, una numerada solo interrumpe un párrafo si empieza en 1). No se toca dentro del
    código, de un bloque de HTML, de una tabla, de una cita ni de una lista (sus líneas siguientes, con o sin sangría,
    son suyas hasta la línea en blanco), ni una línea con sangría, un campo, una cabecera o una línea horizontal."""
    out, en_codigo, antes, en_bloque = [], False, "", False
    for linea in md.split("\n"):
        if linea.lstrip().startswith(("```", "~~~")):
            en_codigo = not en_codigo
        elif not en_codigo:
            if not linea.strip():
                en_bloque = False
            else:
                lista = re.match(r"([-*+]|1\.) \S", linea) and not re.match(r"([-*_] ?){3,}$", linea.strip())
                if (lista and not en_bloque and antes.strip() and not antes[0].isspace()
                        and not re.match(r"([-*+]|\d+[.)])\s|[|>:<#]", antes)):
                    out.append("")
                if lista or re.match(r"\s*(?:[-*+]|\d+[.)])\s|[|>:<]", linea):
                    en_bloque = True
        out.append(linea)
        antes = linea
    return "\n".join(out)


def seccion(n: int, etiqueta: str, titulo: str, ident: str, cuerpo_md: str, estilo: dict | None = None) -> str:
    cuerpo = resaltar(recuadros(a_html(cuerpo_md)))
    # El primer párrafo sin clase de la sección es la entradilla.
    cuerpo = re.sub(r"^\s*<p>", '<p class="entradilla">', cuerpo, count=1)
    if SUBSECCIONES == "plegables":
        cuerpo = plegar_subsecciones(cuerpo)
    # Sección plegable: por defecto, solo la primera abierta al cargar (secciones.plegado); se abre o pliega tocando el
    # título (assets/plegado.js añade el resto; al imprimir se abre todo).
    plegado = estilo_proyecto.param(estilo, "secciones", "plegado", "primera")
    abierta = " open" if plegado == "todas" or plegado == "primera" and n == 1 else ""
    # Forma de la cabecera (secciones.cabecera, decisión 321): «01 / ETIQUETA» sobre el título, por defecto; sin
    # etiqueta, número y título (306); o solo el título.
    forma = estilo_proyecto.param(estilo, "secciones", "cabecera", "numero-etiqueta")
    if forma == "numero-etiqueta" and etiqueta:
        clase, cabecera = "seccion-titulo", f'<span class="etiqueta">{n:02d} / {etiqueta}</span><h2>{titulo}</h2>'
    elif forma == "titulo":
        clase, cabecera = "seccion-titulo sin-etiqueta", f"<h2>{titulo}</h2>"
    else:
        clase, cabecera = ("seccion-titulo sin-etiqueta",
                           f'<h2><span class="seccion-numero">{n:02d}</span> {titulo}</h2>')
    # Con una serie de colores en el estilo, cada sección toma el suyo (las variables de .bloque-N).
    serie = " bloque-" + str(n) if estilo and estilo.get("colores", {}).get("serie") else ""
    serie += " pendientes" if es_de_pendientes(etiqueta, titulo, cuerpo) else ""
    return (f'<details class="seccion{serie}" id="{ident}"{abierta}><summary class="{clase}">{cabecera}</summary>'
            f'<div class="seccion-cuerpo">{cuerpo}</div></details>')


def lineas_lema(lema: str) -> list[str]:
    """« // » fuerza el salto; si no lo hay, cada frase va en su línea."""
    if "//" in lema:
        return [x.strip() for x in lema.split("//")]
    return re.split(r"(?<=[.!?])\s+", lema.strip())


# --- Avisos del generador ------------------------------------------------------------------------
# Markdown deja pasar el HTML en bruto: un «<documento>» escrito en el texto se toma por una etiqueta y no se ve.
ETIQUETAS_HTML = set("""a abbr article aside audio b bdi bdo blockquote br button canvas caption cite code col colgroup dd del
details dfn div dl dt em fieldset figcaption figure footer form h1 h2 h3 h4 h5 h6 header hr i iframe img input ins kbd label
legend li main mark meter nav ol optgroup option output p picture pre progress q s samp script section select small source
span strong style sub summary sup table tbody td template textarea tfoot th thead time tr u ul var video wbr
svg g defs symbol use marker path rect circle ellipse line polyline polygon text tspan textpath title desc image pattern
lineargradient radialgradient stop clippath mask filter foreignobject""".split())


PORTADA_PALABRAS = 60  # más que esto en la entradilla de la portada ya no cabe en tres líneas


def aviso_portada_larga(portada_md: str) -> str:
    """La entradilla de la portada tiene como máximo tres líneas (decisión 482): avisa si es claramente larga."""
    bloques = [b for b in re.split(r"\n\s*\n", portada_md.strip()) if b.strip()]
    texto = re.sub(r"<[^>]+>|\{:[^}]*\}|[*_`#>\[\]]|\(\S*\)", " ", portada_md)
    palabras = len(re.findall(r"\w+", texto))
    if len(bloques) <= 1 and palabras <= PORTADA_PALABRAS:
        return ""
    motivo = f"{len(bloques)} párrafos" if len(bloques) > 1 else f"{palabras} palabras"
    return (f"Aviso: la entradilla de la portada es larga ({motivo}). La portada tiene como máximo tres líneas de "
            "texto: lo demás va en un recuadro introductorio antes de la primera sección («> **Etiqueta**» y su texto, "
            "tras la entradilla).")


# El estado del documento (decisión 486): la «version» de la cabecera, breve («29-11-2026 · sf 2.0.1»), en letra
# pequeña y tenue arriba a la derecha de la portada, sin ocupar líneas; con el historial como enlace si lo hay.
RE_HISTORIAL = re.compile(r"^historial\b", re.I)
RE_ESTADO_PARRAFO = re.compile(r"^(?:\*\*|__)?Estado\b[^:\n]{0,40}:", re.I)


def estado_portada(datos: dict, secciones: list) -> str:
    """<p class="portada-estado"> con la versión de la cabecera; vacío sin versión. Enlaza al historial: la clave
    «historial» de la cabecera o, si no, la sección «Historial» del documento."""
    version = str(datos.get("version", "")).strip()
    if not version:
        return ""
    texto = esc(f"v{version}" if version.isdigit() else version)
    destino = datos.get("historial") or next((f"#{i}" for (_, t, _, i), _ in secciones if RE_HISTORIAL.match(t)), "")
    if destino:
        texto = f'<a href="{esc(destino)}" title="Ver el historial">{texto}</a>'
    return f'<p class="portada-estado">{texto}</p>'


def aviso_estado_en_portada(portada_md: str) -> str:
    """Un párrafo «Estado: …» en la portada ocupa líneas suyas (decisión 486): se sugiere la clave de la cabecera."""
    if not any(RE_ESTADO_PARRAFO.match(b.strip()) for b in re.split(r"\n\s*\n", portada_md) if b.strip()):
        return ""
    return ("Aviso: la portada lleva un párrafo «Estado: …». El estado va breve arriba a la derecha (decisión 486): "
            "quítalo y escríbelo en la cabecera, «version: 29-11-2026 · sf 2.0.1»; el historial se enlaza solo.")


def avisar_etiquetas_sueltas(raw: str, desplazamiento: int = 0) -> list[str]:
    """Los «<…>» del texto que no son HTML conocido se pierden al generar: se avisa con su línea, fuera del código."""
    avisos, en_codigo = [], False
    for n, linea in enumerate(raw.splitlines(), 1 + desplazamiento):
        if re.match(r"^\s*(```|~~~)", linea):
            en_codigo = not en_codigo
            continue
        if en_codigo or linea.startswith("    ") and not linea.lstrip().startswith((":", "-", "*")):
            continue
        sin_codigo = re.sub(r"`[^`]*`", "", linea)
        for m in re.finditer(r"<(/?)([^\s<>/!]+)[^<>]*>", sin_codigo):
            nombre = m.group(2)
            if re.match(r"(https?|mailto|ftp):", nombre) or nombre.lower() in ETIQUETAS_HTML:
                continue
            avisos.append(f"línea {n}: «{m.group(0)}»")
    return avisos


def iconos_propios(identidad: dict, carpeta: Path) -> None:
    """«iconos» de identidad.json: nombre → trazos SVG de 24 × 24 o ruta a un .svg. Se suman a ICONOS."""
    for nombre, valor in identidad.get("iconos", {}).items():
        if not re.fullmatch(r"[\w-]+", nombre):
            sys.exit(f"Nombre de icono no válido en identidad.json: «{nombre}» (letras, cifras, - o _).")
        if valor.strip().endswith(".svg"):
            ruta = carpeta / valor.strip()
            if not ruta.is_file():
                sys.exit(f"No encuentro el icono «{nombre}» de identidad.json: {ruta}")
            m = re.search(r"<svg\b[^>]*>(.*)</svg>", ruta.read_text(encoding="utf-8"), re.S)
            if not m:
                sys.exit(f"El icono «{nombre}» ({ruta}) no es un SVG.")
            valor = m.group(1).strip()
        ICONOS[nombre] = valor


# --- Página ---------------------------------------------------------------------------------------

def cargar_perfil(ruta: str | None) -> dict:
    """Perfil de un tipo de documento: {"tipo", "recursos", "css", "js"}. Las rutas, relativas al perfil."""
    if not ruta:
        return {}
    r = Path(ruta)
    if not r.is_file():
        sys.exit(f"No encuentro el perfil del tipo de documento: {r}")
    perfil = json.loads(r.read_text(encoding="utf-8"))
    malas = set(perfil) - {"tipo", "recursos", "css", "js", "descripcion", "subsecciones", "anclas", "destino", "herramientas"}
    if malas:
        sys.exit(f"{r} usa claves desconocidas: {', '.join(sorted(malas))}. "
                 "Posibles: tipo, recursos, css, js, descripcion, subsecciones, anclas, destino, herramientas.")
    for clave, posibles in (("subsecciones", ("no", "plegables")), ("anclas", ("con-tildes", "sin-tildes"))):
        if perfil.get(clave, posibles[0]) not in posibles:
            sys.exit(f"{r}: «{clave}» no válido: «{perfil[clave]}». Posibles: {', '.join(posibles)}.")
    desconocidos = set(perfil.get("recursos", BLOQUES)) - set(BLOQUES)
    if desconocidos:
        sys.exit(f"{r}: recursos desconocidos: {', '.join(sorted(desconocidos))}. Catálogo: {', '.join(BLOQUES)}.")
    perfil["_carpeta"] = r.parent
    return perfil


def bloque_propio(ruta: Path) -> str:
    """CSS o JS propio de un tipo de documento. Con data-kit si vive en el plugin, para actualizar_copia.py."""
    try:
        return bloque_kit(ruta.resolve().relative_to(BASE.resolve()).as_posix())
    except ValueError:
        etiqueta = "style" if ruta.suffix == ".css" else "script"
        return f"<{etiqueta}>\n{ruta.read_text(encoding='utf-8').rstrip()}\n</{etiqueta}>"


# Claves de la cabecera del .md que fijan el aspecto: son del estilo del proyecto (decisión 318). Las de la lectura
# (destino, herramientas, menu) siguen siendo de cada documento. scripts/convertir_cabecera.py las quita al migrar.
ASPECTO_CABECERA = ("portada", "tema", "logo")


def imagen_logo(ruta: Path, placa: bool = False, modo: str = "") -> str:
    """<img> del logo a 40 px de alto, con ancho y alto explícitos para que la portada no salte al cargar. SVG o imagen.
    «modo» (claro u oscuro): el logo solo se ve en ese modo de «Lectura»."""
    if not ruta.is_file():
        sys.exit(f"No encuentro el logo: {ruta}")
    clases = " ".join(x for x in ("placa" if placa else "", f"logo-{modo}" if modo else "") if x)
    clase = f' class="{clases}"' if clases else ""
    if ruta.suffix.lower() == ".svg":
        import base64
        texto = ruta.read_text(encoding="utf-8")
        caja = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)\s*"', texto)
        ancho_alto = (float(caja.group(1)), float(caja.group(2))) if caja else None
        if not ancho_alto:
            w = re.search(r'<svg\b[^>]*\bwidth="([\d.]+)', texto)
            h = re.search(r'<svg\b[^>]*\bheight="([\d.]+)', texto)
            ancho_alto = (float(w.group(1)), float(h.group(1))) if w and h else (1, 1)
        ancho = round(ancho_alto[0] * 40 / ancho_alto[1])
        uri = "data:image/svg+xml;base64," + base64.b64encode(texto.encode("utf-8")).decode()
        return f'<img{clase} src="{uri}" alt="" width="{ancho}" height="40">'
    from PIL import Image
    with Image.open(ruta) as im:
        ancho = round(im.width * 40 / im.height)
    return f'<img{clase} src="{logo_data_uri(ruta)}" alt="" width="{ancho}" height="40">'


def elegir_tema(args, identidad: dict, ruta_id: Path | None, src: Path, ruta_estilo: Path | None, estilo: dict | None):
    """El tema del documento: el del estilo del proyecto o, sin estilo.json, los valores por defecto de un tema (323):
    --tema (muestras y pruebas), el más cercano al color de sesión del proyecto o «morado». Sin estilo, un aviso."""
    if estilo:
        if args.tema:
            print(f"Aviso: --tema {args.tema} no se usa: el aspecto lo fija el estilo del proyecto ({ruta_estilo}).",
                  file=sys.stderr)
        return estilo_proyecto.tema_del_estilo(estilo, ruta_estilo), ""
    return estilo_proyecto.tema_sin_estilo(src, args.tema)


def main():
    global PERMITIDOS, NOMBRE_PERFIL, CARPETA_DOC, SUBSECCIONES, ANCLAS, COLOR_UNICO, PLEGAR_TODAS, SOBRIAS
    OCULTAS.clear()
    ap = argparse.ArgumentParser(description="Documento .md → HTML editorial (generador común de crear_documentos)")
    ap.add_argument("md", nargs="*", help="el documento .md; con --comprobar, la carpeta del proyecto; con --regenerar, "
                    "carpetas o documentos (por defecto, la carpeta actual)")
    ap.add_argument("--regenerar", action="store_true", help="regenera los HTML desfasados (los de --comprobar) con el perfil de "
                    "su tipo, tomado del HTML anterior o de la cabecera del .md; antes respalda en _respaldo/ y no toca el "
                    "que no sepa de qué tipo es")
    ap.add_argument("--comprobar", action="store_true", help="no genera nada: lista los HTML cuya huella no corresponde a su .md "
                    "(o a un .diagrama que cita) y los .md de documento sin HTML; sale con 1 si hay alguno. Salta _respaldo/ "
                    "y el material sin HTML (decisión 514)")
    ap.add_argument("--perfil", default=None, help="perfil.json del tipo de documento (lo pasa el generador de cada skill de tipo)")
    ap.add_argument("--estilo", default=None, help="estilo.json del proyecto o 'ninguno'; por defecto, el de la carpeta de "
                    "--identidad o docs/identidad/estilo.json subiendo desde el .md")
    ap.add_argument("--tema", default=None, help="sin estilo del proyecto, para muestras y pruebas: tema de crear_documentos "
                    "(assets/temas/) o ruta a un .json; por defecto, el del color de sesión del proyecto")
    ap.add_argument("--identidad", default=None, help="carpeta con identidad.json; por defecto se busca docs/identidad/ subiendo desde el .md")
    # El catálogo de temas (fijar_estilo) enseña cada tema tal cual: su contraste insuficiente se avisa sin detenerse.
    ap.add_argument("--contraste-avisa", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--logo", default=None, help="ruta del logo; 'ninguno' para no ponerlo")
    ap.add_argument("--producto", default=None, help="nombre del producto; por defecto, el del estilo, el de la identidad o el título")
    ap.add_argument("--tipo", default=None, help="tipo de documento; por defecto, el de la cabecera del .md, el del perfil o «Documento»")
    ap.add_argument("--destino", default=None, help="proyecto o usuario; manda sobre la cabecera, el estilo y la identidad. Sin destino, error")
    ap.add_argument("--herramientas", default=None, help="recomendadas, todas, ninguna, una lista o cambios («+leyenda -tablas»); "
                    "manda sobre la cabecera, el estilo y la identidad. Sin herramientas, error")
    args = ap.parse_args()
    if args.comprobar:
        import html_desfasados
        sys.exit(html_desfasados.informar(Path(args.md[0] if args.md else ".")))
    if args.regenerar:
        import html_desfasados
        sys.exit(html_desfasados.regenerar([Path(x) for x in args.md]))
    if len(args.md) != 1:
        ap.error("falta el documento .md (uno solo)")
    args.md = args.md[0]
    perfil = cargar_perfil(args.perfil)
    PERMITIDOS = set(perfil.get("recursos", BLOQUES))
    NOMBRE_PERFIL = perfil.get("tipo", "").lower()
    SUBSECCIONES, ANCLAS = perfil.get("subsecciones", "no"), perfil.get("anclas", "con-tildes")

    src = Path(args.md)
    CARPETA_DOC = src.resolve().parent
    ruta_id = buscar_identidad(src, args.identidad)
    identidad = json.loads(ruta_id.read_text(encoding="utf-8")) if ruta_id else {}
    desconocidas = set(identidad) - CLAVES_IDENTIDAD
    if desconocidas:
        sys.exit(f"{ruta_id} usa claves desconocidas: {', '.join(sorted(desconocidas))}")
    if estilo_proyecto.aviso_tema_identidad(identidad, ruta_id):  # el aspecto solo se ajusta en estilo.json
        print(estilo_proyecto.aviso_tema_identidad(identidad, ruta_id), file=sys.stderr)
    def archivos(clave):
        v = identidad.get(clave, [])
        return [ruta_id.parent / x for x in ([v] if isinstance(v, str) else v)]
    # El estilo del proyecto (decisiones 316 y 317): once grupos de parámetros con sus valores resueltos.
    ruta_estilo = estilo_proyecto.buscar_estilo(src, args.identidad, args.estilo)
    estilo = estilo_proyecto.cargar(ruta_estilo) if ruta_estilo else None
    tema, aviso_sin_estilo = elegir_tema(args, identidad, ruta_id, src, ruta_estilo, estilo)
    COLORES.update(estilo_proyecto.significado(estilo))
    if estilo_proyecto.param(estilo, "tarjetas", "color", "variado") == "unico":
        tono = estilo_proyecto.param(estilo, "tarjetas", "tono", "primario-texto")
        COLOR_UNICO = tema["colores"].get(tono) or tema["colores"]["primario"]
        if contraste("#ffffff", COLOR_UNICO) < 4.5:
            sys.exit(f"tarjetas.tono «{tono}» ({COLOR_UNICO}) no lleva texto blanco a 4,5:1 "
                     f"({contraste('#ffffff', COLOR_UNICO):.2f}:1). Elige otro: {', '.join(estilo_proyecto.TONOS_TARJETA)}.")
    SOBRIAS = estilo_proyecto.param(estilo, "tarjetas", "cabecera", "color") == "sobria"
    PLEGAR_TODAS = estilo_proyecto.param(estilo, "tarjetas", "plegado", "documento") == "todas"
    OSCURO.update(tema["colores-oscuro"])
    # Contraste (decisión 320): un texto por debajo de 4,5:1 (3:1 el grande) detiene el generador; un borde o una línea
    # por debajo de 3:1, solo avisa. Sin estilo.json, el tema por defecto no bloquea (323): todo va en el aviso.
    errores, avisos_linea = estilo_proyecto.comprobar_contraste(tema, estilo)
    if estilo and errores and args.contraste_avisa:
        print("Aviso: contraste insuficiente en el estilo:\n  " + "\n  ".join(errores), file=sys.stderr)
    elif estilo and errores:
        sys.exit(f"Contraste insuficiente en el estilo del proyecto ({ruta_estilo}); se fija en su skill o a mano:\n  "
                 + "\n  ".join(errores))
    if aviso_sin_estilo:
        notas = errores + avisos_linea
        print(aviso_sin_estilo + (" Contraste del tema que el estilo tendrá que mejorar:\n  " + "\n  ".join(notas)
                                  if notas else ""), file=sys.stderr)
    elif avisos_linea:
        print("Aviso: bordes y líneas con poco contraste en el estilo del proyecto:\n  " + "\n  ".join(avisos_linea),
              file=sys.stderr)
    css_proyecto = "".join(f"\n  <style>\n{p.read_text(encoding='utf-8')}\n  </style>" for p in archivos("css"))
    js_proyecto = "".join(f"\n<script>\n{p.read_text(encoding='utf-8')}\n</script>" for p in archivos("js"))
    # Logo: --logo, los archivos que cita el estilo (316) o el de identidad.json.
    logo, logo_oscuro, placa = None, None, False
    logo_estilo = estilo_proyecto.param(estilo, "identidad", "logo")
    if args.logo and args.logo != "ninguno":
        logo = Path(args.logo)
    elif args.logo != "ninguno" and logo_estilo:
        lista = [logo_estilo] if isinstance(logo_estilo, str) else logo_estilo
        logo = ruta_estilo.parent / lista[0]
        for x in lista:
            if not (ruta_estilo.parent / x).is_file():
                sys.exit(f"No encuentro el logo «{x}» que cita {ruta_estilo}: {ruta_estilo.parent / x}")
    elif args.logo != "ninguno" and identidad.get("logo"):
        logo = ruta_id.parent / identidad["logo"]
    oscuro_estilo = estilo_proyecto.param(estilo, "identidad", "logo-oscuro")
    if logo and oscuro_estilo == "placa":
        placa = True
    elif logo and oscuro_estilo:
        logo_oscuro = ruta_estilo.parent / oscuro_estilo

    if ruta_id:
        iconos_propios(identidad, ruta_id.parent)
    texto_md = src.read_text(encoding="utf-8")
    datos, raw = leer_cabecera(texto_md)
    lineas_cabecera = texto_md[:len(texto_md) - len(raw)].count("\n")
    raw = proteger_codigo(raw)  # el código de las vallas no se parte ni se reconoce como encabezado, bloque o lista
    # Un .md de la maqueta antigua de la visión lleva las opciones de lectura en comentarios antes del título
    # («<!-- destino: … -->»): valen como si estuvieran en la cabecera, y convertir_cabecera.py las pasa a ella (309).
    titulo_md = re.search(r"^#\s", raw, re.M)
    comentarios = re.findall(r"<!--\s*(destino|herramientas)\s*:\s*(.*?)\s*-->", raw[:titulo_md.start()] if titulo_md else "")
    for clave, valor in comentarios:
        datos.setdefault(clave, valor)
    if comentarios:
        print("Aviso: las opciones de lectura van en comentarios antes del título; al migrar el documento, "
              "scripts/convertir_cabecera.py las pasa a la cabecera «---».", file=sys.stderr)
    sueltas = avisar_etiquetas_sueltas(raw, lineas_cabecera)
    if sueltas:
        print("Aviso: estos «<…>» no son HTML y no se verán en el documento. Escríbelos entre comillas invertidas "
              "(`<nombre>`) o con &lt; y &gt;:\n  " + "\n  ".join(sueltas), file=sys.stderr)
    # Diagramas, recurso del catálogo (decisión 314): «![](x.diagrama)» en su línea lo dibuja el motor de la skill.
    try:
        raw = diagramas_recurso.expandir(raw, src.parent, lineas_cabecera)
    except diagramas_recurso.ErrorDiagrama as e:
        sys.exit(str(e))
    aspecto = [f"«{k}: {datos[k]}»" for k in ASPECTO_CABECERA if k in datos]
    if aspecto:
        efecto = ("se ignora: manda el estilo del proyecto" if estilo else
                  "vale mientras el proyecto no tenga estilo.json")
        print(f"Aviso: la cabecera del .md fija el aspecto ({', '.join(aspecto)}); el aspecto es del estilo del proyecto "
              f"(decisión 318) y {efecto}. Al migrar el documento, scripts/convertir_cabecera.py quita la clave.",
              file=sys.stderr)
    tipo = args.tipo or datos.get("tipo") or perfil.get("tipo") or "Documento"
    h1 = re.search(r"^#\s+(.+)$", raw, re.M)
    if not h1:
        sys.exit("El documento necesita un título «# Nombre del proyecto».")
    nombre = h1.group(1).strip()
    producto = (args.producto if args.producto is not None else
                estilo_proyecto.param(estilo, "identidad", "producto", identidad.get("producto", nombre)))
    partes = re.split(r"^##\s+(.+)$", raw[h1.end():], flags=re.M)
    portada_md, secciones = partes[0], [(cabecera_seccion(c), md) for c, md in zip(partes[1::2], partes[2::2])]
    USADOS.clear()
    if ANCLAS == "sin-tildes":  # el id de cada sección sin {#id}, como lo calculaba la visión
        secciones = [((e, t, menu, i if re.search(r"\{:?\s*#[\w-]+\s*\}\s*$", c) else id_calculado(t)), md)
                     for c, ((e, t, menu, i), md) in zip(partes[1::2], secciones)]
    # Las citas «>» antes de la primera sección son avisos de alcance global: van al principio, fuera de las secciones.
    bloques = re.split(r"\n\s*\n", portada_md.strip()) if portada_md.strip() else []
    avisos_md = [b for b in bloques if b.lstrip().startswith(">")]  # cada cita, su recuadro: juntas, Markdown las une
    # Un lector, una página de libro, una escena o un caso antes de la primera sección (el prólogo de una novela) no son
    # portada: van al principio del cuerpo, tras los avisos, para que la portada quepa sola en la primera página del A4.
    relato = [b for b in bloques if RELATO_ANTES.match(b.lstrip())]
    portada_md = "\n\n".join(b for b in bloques if not b.lstrip().startswith(">") and b not in relato)
    if aviso_portada_larga(portada_md):
        print(aviso_portada_larga(portada_md), file=sys.stderr)
    if aviso_estado_en_portada(portada_md):
        print(aviso_estado_en_portada(portada_md), file=sys.stderr)
    avisos = (f'<div class="avisos-globales">{"".join(recuadros(a_html(x)) for x in avisos_md)}</div>'
              if avisos_md else "")
    avisos += a_html("\n\n".join(relato)) if relato else ""

    # Portada. Con «antetitulo», el nombre es el titular y el lema va debajo; sin él, el lema es el titular.
    # Su forma la da el estilo (portada.forma); sin estilo.json, la cabecera del .md, como antes.
    # «compacta»: sin antetítulo ni tipo y la raya pegada al título. La versión, arriba a la derecha (486).
    forma_md = datos.get("portada", "").lower()
    forma = (estilo_proyecto.param(estilo, "portada", "forma", "clara") if estilo else
             (forma_md if forma_md in ("oscura", "compacta") else "clara"))
    oscura = forma == "oscura"
    compacta = forma == "compacta"
    fondo_primario = oscura and estilo_proyecto.param(estilo, "portada", "fondo") == "primario"
    con_linea = estilo_proyecto.param(estilo, "portada", "linea", "si") not in ("no", False)
    marca = esc(datos.get("antetitulo") or producto)  # sin antetítulo, el producto (por defecto, el título)
    if logo:  # alto de 40 px, como en el CSS
        if fondo_primario and logo_oscuro:
            # La cabecera destacada (351) puede ser clara u oscura según el modo: el logo que va con su texto en cada uno
            claro_en = {m: luminancia(c["sobre-cabecera"]) < .4 for m, c in (("claro", tema["colores"]),
                                                                           ("oscuro", tema["colores-oscuro"]))}
            marca = "".join(imagen_logo(logo if claro_en[m] else logo_oscuro, modo=m) for m in ("claro", "oscuro")) + marca
        elif oscura or not (logo_oscuro or placa):
            marca = imagen_logo(logo_oscuro if oscura and logo_oscuro else logo, placa=oscura and placa) + marca
        else:  # portada clara: en el modo oscuro de «Lectura», el logo para fondo oscuro o en su placa (347)
            marca = (imagen_logo(logo, modo="claro") + imagen_logo(logo_oscuro or logo, placa=not logo_oscuro, modo="oscuro")
                     + marca)
    lema = "<br>".join(esc(x) for x in lineas_lema(datos["lema"])) if datos.get("lema") else ""
    clase_portada = {"oscura": " oscura", "compacta": " compacta"}.get(forma, "")
    p = [f'<header class="portada{clase_portada}"><div class="portada-dentro">{estado_portada(datos, secciones)}']
    if not compacta:
        p.append(f'<p class="marca">{marca}</p>')
    tarea = numero_tarea(datos)
    if tarea:
        tipo_tarea = str(datos.get("tarea-tipo", "")).strip().lower()
        if tipo_tarea and tipo_tarea not in TIPOS_TAREA:
            print(f"Aviso: «tarea-tipo: {tipo_tarea}» no es un tipo de tarea ({', '.join(TIPOS_TAREA)}); no sale en la portada.",
                  file=sys.stderr)
            tipo_tarea = ""
        rotulo = f"Tarea {esc(tarea)}" + (f" · {tipo_tarea.capitalize()}" if tipo_tarea else "")
        p.append(f'<p class="tipo-doc portada-tarea">{rotulo}</p>')
    if datos.get("antetitulo"):
        p.append(f'<h1 class="titular">{esc(nombre)}' + (f'<span class="lema">{lema}</span>' if lema else "") + "</h1>")
    else:
        p.append(f'<h1 class="titular">{lema or esc(nombre)}</h1>')
    if not datos.get("antetitulo") and not compacta:
        p.append(f'<p class="tipo-doc">{esc(tipo)}</p>')
    if datos.get("subtitulo"):
        p.append(f'<p class="subtitulo">{esc(datos["subtitulo"])}</p>')
    enlace = estilo_proyecto.param(estilo, "identidad", "enlace")
    if not oscura and con_linea:
        p.append('<hr class="portada-linea">')
    if enlace:
        visible = re.sub(r"^https?://(www\.)?", "", enlace).rstrip("/")
        p.append(f'<p class="enlace-proyecto"><a href="{esc(enlace)}">{esc(visible)}</a></p>')
    if portada_md.strip():
        p.append(f'<div class="idea">{a_html(portada_md)}</div>')
    # Portada sobria: la versión, arriba a la derecha y en el pie; el estado, al pie; las cifras ya no se muestran.
    version = datos.get("version", "")
    if datos.get("cifras"):
        print("Aviso: la portada ya no muestra «cifras»; se ignoran. Si una cifra argumenta, va en el texto.", file=sys.stderr)
    p.append("</div></header>")

    # Menú fijo: por defecto solo los botones (las secciones ya se ven como títulos plegables).
    # Con «menu: secciones», también los enlaces de las secciones con tercera parte en su título; con «menu: no», sin menú.
    # Lo fija el documento; si no, el estilo (lectura.menu).
    opcion_menu = str(datos.get("menu", estilo_proyecto.param(estilo, "lectura", "menu", "botones"))).lower()
    enlaces = [(ident, menu) for (_, _, menu, ident), _ in secciones if menu] if opcion_menu == "secciones" else []
    nav = ""
    if secciones and opcion_menu not in ("no", "false"):
        nav = ('<nav class="menu" aria-label="Secciones del documento"><div class="menu-dentro">'
               + "".join(f'<a href="#{i}">{esc(t)}</a>' for i, t in enlaces)
               + '<span class="menu-botones"><button type="button" class="plegar">Plegar todo</button>'
               + '<button type="button" class="imprimir" onclick="window.print()">Imprimir / PDF</button></span></div></nav>')

    cuerpo = "".join(seccion(n, e, t, i, md, estilo) for n, ((e, t, _, i), md) in enumerate(secciones, 1))
    cuerpo = estilo_proyecto.aplicar_diagramas(colores_al_tema(etiquetar_tablas(cuerpo), tema), estilo)
    cuerpo = sin_opciones_de_ocultas(cuerpo)
    cuerpo, css_svg = texto_svg_en_oscuro(cuerpo)
    css_svg = f'\n  <style data-svg-oscuro>\n    {css_svg}\n  </style>' if css_svg else ""
    portada_y_cuerpo = "".join(p) + avisos + cuerpo  # un .lector o una escena pueden ir antes de la primera sección
    css_narrativa = "\n  " + bloque_kit(NARRATIVA_CSS) if USA_NARRATIVA.search(portada_y_cuerpo) else ""
    js = "\n" + bloque_kit("skills/crear_documentos/assets/plegado.js") + kit_scripts() if secciones else ""
    js += "\n" + bloque_kit("skills/crear_documentos/assets/fichas.js") if 'class="fichas' in cuerpo else ""
    js += "\n" + bloque_kit("skills/crear_documentos/assets/codigo.js") if 'class="codigo"' in cuerpo else ""
    js += "\n" + bloque_kit("skills/crear_documentos/assets/figura.js") if "figura-explicada" in cuerpo else ""
    # Con alguna pregunta abierta, se contesta en la página (tarea 475): el kit de respuestas y los datos del documento
    # que lleva el mensaje (título, versión, huella del .md), y la skill de su tipo, que registra las respuestas.
    # actualizar.js va antes que las piezas que lo usan (respuestas y comentarios): ellas lo encuentran en window.sfTrabajo.
    if secciones:
        js += "\n" + bloque_kit(ACTUALIZAR_JS)
    # Los datos del documento (#sf-documento) van una sola vez, antes de las piezas que los leen; «Comentarios» antes que
    # «Respuestas», para que su herramienta salga encima en la columna lateral.
    css_respuestas = ""
    css_comentarios = ""
    contestable = RE_ABIERTA.search(cuerpo) or RE_PENDIENTES.search(cuerpo) or RE_INSITU.search(cuerpo)
    if contestable or secciones:
        js += "\n" + datos_respuestas(nombre, tipo, datos, src, perfil)
    if secciones:
        css_comentarios = "\n  " + bloque_kit(COMENTARIOS_CSS) + "\n  " + bloque_kit(ACTUALIZAR_CSS)
        js += "\n" + bloque_kit(COMENTARIOS_JS)
    if contestable:
        css_respuestas = "\n  " + bloque_kit(RESPUESTAS_CSS)
        js += "\n" + bloque_kit(RESPUESTAS_JS)
    # Lo propio del tipo de documento (perfil.json): después de lo común, antes de lo del proyecto.
    css_tipo = "".join("\n  " + bloque_propio(perfil["_carpeta"] / x) for x in perfil.get("css", []))
    js += "".join("\n" + bloque_propio(perfil["_carpeta"] / x) for x in perfil.get("js", []))
    # Si falta el destino o las herramientas, herramientas_activas se detiene con las opciones: no se elige por el autor.
    # Orden: la orden, la cabecera del .md, el perfil del tipo (la página de decisión trae los suyos), el estilo del
    # proyecto (lectura) y identidad.json.
    lectura = (estilo or {}).get("lectura", {})
    destino = args.destino or datos.get("destino", perfil.get("destino", lectura.get("destino", identidad.get("destino"))))
    activas = herramientas_activas(args.herramientas or datos.get("herramientas", perfil.get("herramientas", lectura.get(
        "herramientas", identidad.get("herramientas")))), destino)
    # Toda página con algo que contestar (preguntas, pendientes u opciones en su sitio) lleva la barra con «Preguntas»,
    # aunque diga «herramientas: ninguna» (decisión del propietario, tarea 508): entonces, solo esa. Sin nada que
    # contestar, se respeta al autor.
    if contestable and activas == "ninguna":
        activas = "respuestas"
    pie_texto = datos.get("pie", "")
    url_fuentes = tema["tipografias"]["url"]
    fuentes = ('  <link rel="preconnect" href="https://fonts.googleapis.com">\n'
               '  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
               f'  <link href="{url_fuentes}" rel="stylesheet">\n') if url_fuentes else ""
    css_estilo = estilo_proyecto.css_parametros(estilo)
    css_estilo = f'\n  <style data-estilo="v{estilo["version"]}">\n    {css_estilo}\n  </style>' if css_estilo else ""
    color_tema = (tema["colores"]["cabecera"] if fondo_primario else tema["colores"]["oscuro"]) if oscura else "#ffffff"
    # El pie cita la versión del estilo con que se generó (decisión 322).
    origen = procedencia(src) + (f" · estilo v{estilo['version']}" if estilo else "")

    page = f"""<!DOCTYPE html>
<html lang="es" data-destino="{destino_documento(destino)}" data-herramientas="{activas}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(nombre)} · {esc(tipo)}</title>
  <meta name="theme-color" content="{color_tema}">
{fuentes}  <style>
    {variables_css(tema)}
  </style>
  <style data-kit="{RUTA_CSS}">
{CSS}
  </style>{css_narrativa}{css_estilo}{kit_estilos()}{lector_estilos(portada_y_cuerpo)}{diagramas_estilos(cuerpo)}{css_svg}{css_respuestas}{css_comentarios}{css_tipo}{css_proyecto}
</head>
<body>
<a class="saltar" href="#contenido">Saltar al contenido</a>
{''.join(p)}
{nav}
<div class="hoja">
  <main id="contenido" tabindex="-1">{avisos}{cuerpo}</main>
  <footer class="pie"><p>{esc(" · ".join(x for x in (producto, tipo, version, datos.get("estado", "")) if x))}</p>{f"<p>{esc(pie_texto)}</p>" if pie_texto else ""}<p class="procedencia">{esc(origen)}</p></footer>
</div>{js}{lector_scripts(portada_y_cuerpo)}{diagramas_scripts(cuerpo, activas, bool(secciones))}{js_proyecto}
</body>
</html>
"""
    page = enlaces_externos(page)
    out = src.with_suffix(".html")
    # Un id repetido rompe los enlaces internos (p. ej. una sección {#contenido} choca con <main id="contenido">).
    vistos = collections.Counter(re.findall(r'\sid="([^"]+)"', page))
    repetidos = sorted(i for i, n in vistos.items() if n > 1)
    if repetidos:
        sys.exit("Ids repetidos en la página: " + ", ".join(repetidos) + ". Cambia el {#id} de la sección o del elemento.")
    # Las figuras las dibuja el navegador: si alguna no se puede dibujar, no se deja el documento nuevo (decisión 584).
    try:
        diagramas_recurso.escribir(page, out)
    except diagramas_recurso.ErrorDiagrama as e:
        sys.exit(f"{e}\nNo se ha generado {out}" + (": queda el de antes." if out.exists() else "."))
    print(out, "· estilo:", f"{ruta_estilo} v{estilo['version']}" if estilo else "ninguno",
          "· tema:", tema.get("nombre", args.tema), "· identidad:", ruta_id or "ninguna", "· secciones:", len(secciones))


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows sin UTF-8: «✕» no la corta
        if hasattr(_flujo, 'reconfigure'):
            _flujo.reconfigure(encoding='utf-8')
    main()
