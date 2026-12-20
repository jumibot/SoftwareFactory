"""Comprueba que una infografía funciona sin conexión.

Abre el HTML en Chrome (o Edge) y en WebKit con todas las peticiones a internet
bloqueadas y dice, para cada navegador, si hay lienzo, qué versión de three.js
ha cargado y qué errores de página ha habido. Sirve para validar la versión
autónoma antes de compartirla como archivo.

También comprueba la letra (decisión 600): el archivo no debe nombrar ni pedir nada a Google Fonts ni a otro sitio
para la letra, y las letras que declara tienen que cargarse de verdad (document.fonts), no caer en la del sistema.

Simula un navegador sin import maps (HTMLScriptElement.supports('importmap') da false, y también sin supports) y
comprueba que se ve el aviso de «navegador demasiado antiguo» (role="alert") dentro de la pantalla; en los
navegadores normales no debe salir (lo cubre la comprobación de «aviso» de cada prueba).

Además prueba un iPhone simulado (WebKit de Playwright, 390 x 844, con toque) y su giro
a horizontal y de vuelta: el modelo tiene que seguir dibujado, sin avisos de error y sin
scroll. No es un iPhone real. Si WebKit no está instalado, avisa y no falla.

Uso:
    python -I scripts/comprobar_sin_red.py <infografia.html> [--espera 9] [--canal chrome|msedge]
    [--capturas <carpeta>]  guarda capturas del iPhone en vertical y en horizontal

Requiere Playwright (`pip install playwright` y `python -m playwright install webkit`).
Devuelve código 1 si algún navegador no dibuja la escena o da errores.
"""
import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def claros(png):
    """Píxeles claros en el centro de una captura (el modelo): si desaparece, caen a casi 0. -1 si no hay PIL."""
    try:
        from PIL import Image
        import io
    except ImportError:
        return -1
    im = Image.open(io.BytesIO(png)).convert("L")
    w, h = im.size
    centro = im.crop((w // 6, h // 6, w - w // 6, h - h // 6))
    claros_n = sum(centro.histogram()[151:])
    return round(1000 * claros_n / (centro.size[0] * centro.size[1]))   # por mil de la zona central


# Para medir, solo el lienzo: los rótulos claros contarían como modelo aunque este no se viera
SOLO_LIENZO = "#view > *:not(canvas) { opacity: 0 !important; }"

HOSTS_LETRA = ("fonts.googleapis.com", "fonts.gstatic.com")

# Carga cada letra declarada con @font-face y dice cuántas hay, cuáles cargan y cuáles fallan
LETRA = """async () => {
  const caras = [...document.fonts];
  const fallos = [];
  await Promise.all(caras.map(c => c.load().catch(e => fallos.push(c.family + ' ' + c.weight))));
  return { total: caras.length, cargadas: caras.filter(c => c.status === 'loaded').length,
           familias: [...new Set(caras.map(c => c.family.replace(/['"]/g, '')))], fallos };
}"""


def comprobar_letra(pagina, html, peticiones):
    """Letra dentro del archivo. Devuelve (bien, texto para el informe)."""
    texto = Path(html).read_text(encoding="utf-8", errors="replace")
    nombra = [h for h in HOSTS_LETRA if h in texto]
    estado = pagina.evaluate(LETRA)
    problemas = []
    if nombra:
        problemas.append("el archivo nombra " + ", ".join(nombra))
    if peticiones:
        problemas.append("pide letra fuera: " + ", ".join(sorted(set(peticiones))[:3]))
    if estado["total"] == 0:
        problemas.append("no declara ninguna letra con @font-face (¿depende de la del sistema o de un enlace?)")
    elif estado["cargadas"] < estado["total"] or estado["fallos"]:
        problemas.append(f"letra sin cargar: {estado['cargadas']} de {estado['total']}" +
                         (" (" + ", ".join(estado["fallos"][:3]) + ")" if estado["fallos"] else ""))
    resumen = (f"letra incrustada: {estado['cargadas']} de {estado['total']} cargadas "
               f"({', '.join(estado['familias']) or 'ninguna'})")
    return not problemas, resumen if not problemas else "letra FALLA: " + "; ".join(problemas) + " | " + resumen


def ruta_bloqueando(contexto, peticiones):
    """Bloquea toda petición a internet y apunta las que son de letra."""
    def manejar(r):
        u = r.request.url
        if u.startswith("http"):
            if any(h in u for h in HOSTS_LETRA) or r.request.resource_type == "font":
                peticiones.append(u)
            r.abort()
        else:
            r.continue_()
    contexto.route("**/*", manejar)


# Navegador antiguo simulado: sin soporte de import maps según supports(), o sin supports
ANTIGUO_SUPPORTS = """(() => { const o = HTMLScriptElement.supports.bind(HTMLScriptElement);
  HTMLScriptElement.supports = t => t === 'importmap' ? false : o(t); })();"""
ANTIGUO_SIN_SUPPORTS = "delete HTMLScriptElement.supports;"
AVISO = """() => { const e = document.querySelector('[data-clave="navegador-antiguo"]'); if (!e) return null;
  const r = e.getBoundingClientRect(), c = getComputedStyle(e);
  return { texto: e.textContent, rol: e.getAttribute('role'), visible: c.display !== 'none' && c.visibility !== 'hidden' && r.width > 0,
           dentro: r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight, ancho: Math.round(r.width) }; }"""


def comprobar_antiguo(pw, url, capturas):
    """Navegador sin import maps simulado, en un iPhone de 390 px. Devuelve True, False o None si no hay WebKit."""
    try:
        navegador = pw.webkit.launch()
    except Exception:
        return None
    bien = True
    # el segundo caso (sin supports) solo avisa cuando el módulo falla de verdad; Chrome moderno no falla: no se espera aviso
    for nombre, guion, esperado in (("supports dice que no", ANTIGUO_SUPPORTS, True),
                                    ("sin supports y el módulo no falla", ANTIGUO_SIN_SUPPORTS, False)):
        movil = dict(pw.devices["iPhone 13"]) if "iPhone 13" in pw.devices else {}
        movil["viewport"] = {"width": 390, "height": 844}
        contexto = navegador.new_context(**movil)
        contexto.add_init_script(guion)
        ruta_bloqueando(contexto, [])
        pagina = contexto.new_page()
        pagina.goto(url)
        pagina.wait_for_timeout(2500)
        a = pagina.evaluate(AVISO)
        if esperado:
            ok = bool(a) and a["visible"] and a["dentro"] and a["rol"] == "alert" and "demasiado antiguo" in a["texto"]
            print(f"webkit iPhone simulado | navegador antiguo ({nombre}): "
                  + (f"aviso visible, {a['ancho']} px de ancho, role=alert | {'bien' if ok else 'FALLA'}" if a else "SIN aviso | FALLA"))
            if capturas and a:
                Path(capturas).mkdir(parents=True, exist_ok=True)
                pagina.screenshot(path=str(Path(capturas) / "aviso-antiguo.png"))
        else:
            ok = a is None
            print(f"webkit iPhone simulado | navegador antiguo ({nombre}): {'sin aviso, bien' if ok else 'aviso de más | FALLA'}")
        bien = bien and ok
        contexto.close()
    navegador.close()
    return bien


ESTADO = """() => ({ aviso: !!document.querySelector('.err:not(.wait)'),
  scroll: document.documentElement.scrollWidth > innerWidth + 1 || document.documentElement.scrollHeight > innerHeight + 1 })"""


def comprobar_iphone(pw, url, html, espera_s, capturas):
    """iPhone simulado y giro. Devuelve True, False o None si WebKit no está instalado."""
    try:
        navegador = pw.webkit.launch()
    except Exception as e:  # WebKit no instalado: se avisa, no se falla
        print("AVISO iPhone simulado: no hay WebKit de Playwright; no se ha comprobado el móvil "
              "(instálalo con `python -m playwright install webkit`). " + str(e).splitlines()[0])
        return None
    movil = dict(pw.devices["iPhone 13"]) if "iPhone 13" in pw.devices else {}
    movil["viewport"] = {"width": 390, "height": 844}
    contexto = navegador.new_context(**movil)
    peticiones = []
    ruta_bloqueando(contexto, peticiones)
    pagina = contexto.new_page()
    errores = []
    pagina.on("pageerror", lambda e: errores.append(str(e)))
    pagina.goto(url)
    pagina.wait_for_timeout(espera_s * 1000)
    pasos = []
    for nombre, tam in (("vertical", (390, 844)), ("horizontal", (844, 390)), ("vertical al volver", (390, 844))):
        if pasos:
            pagina.set_viewport_size({"width": tam[0], "height": tam[1]})
            pagina.wait_for_timeout(2500)
        pasos.append((nombre, claros(pagina.screenshot(style=SOLO_LIENZO)), pagina.evaluate(ESTADO)))
        if capturas:
            Path(capturas).mkdir(parents=True, exist_ok=True)
            pagina.screenshot(path=str(Path(capturas) / f"iphone-{nombre.replace(' ', '-')}.png"))
    base = max(pasos[0][1], 1)
    if pasos[0][1] < 0:
        print("AVISO iPhone simulado: sin Pillow no se mide si el modelo sigue dibujado (`pip install pillow`).")
        base = 0
    bien = not errores
    for nombre, n, est in pasos:
        # solo falla si el modelo desaparece; que quede pequeño se ve en el número
        ok = (n < 0 or n > 0.1 * base) and not est["aviso"] and not est["scroll"]
        bien = bien and ok
        print(f"webkit iPhone simulado | {nombre}: claros {n} por mil | aviso: {'SÍ' if est['aviso'] else 'no'} | "
              f"scroll: {'SÍ' if est['scroll'] else 'no'} | {'bien' if ok else 'FALLA'}")
    letra_ok, letra_txt = comprobar_letra(pagina, html, peticiones)
    print("webkit iPhone simulado | " + letra_txt)
    bien = bien and letra_ok
    if errores:
        print("webkit iPhone simulado | errores: " + "; ".join(errores[:3]))
    navegador.close()
    return bien


def comprobar(html, espera_s, canal, capturas=None):
    url = Path(html).resolve().as_uri()
    todo_bien = True
    with sync_playwright() as pw:
        for motor in ("chromium", "webkit"):
            opciones = {"channel": canal} if motor == "chromium" else {}
            navegador = getattr(pw, motor).launch(**opciones)
            contexto = navegador.new_context(viewport={"width": 1400, "height": 900})
            # Bloquea todo lo que salga a la red: solo vale lo que va dentro del archivo.
            peticiones = []
            ruta_bloqueando(contexto, peticiones)
            pagina = contexto.new_page()
            errores = []
            pagina.on("pageerror", lambda e: errores.append(str(e)))
            pagina.goto(url)
            pagina.wait_for_timeout(espera_s * 1000)
            lienzo = pagina.evaluate("!!document.querySelector('canvas')")
            three = pagina.evaluate("window.__THREE__ || '?'")
            print(f"{motor}: sin red | lienzo: {'sí' if lienzo else 'NO'} | three.js: {three} | "
                  f"errores: {'; '.join(errores[:3]) if errores else 'ninguno'}")
            letra_ok, letra_txt = comprobar_letra(pagina, html, peticiones)
            print(f"{motor}: {letra_txt}")
            todo_bien = todo_bien and lienzo and not errores and letra_ok
            navegador.close()
        movil = comprobar_iphone(pw, url, html, espera_s, capturas)
        todo_bien = todo_bien and movil is not False
        antiguo = comprobar_antiguo(pw, url, capturas)
        todo_bien = todo_bien and antiguo is not False
    return todo_bien


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("html")
    p.add_argument("--espera", type=int, default=9, help="segundos de espera tras cargar (por defecto, 9)")
    p.add_argument("--canal", default="chrome", help="navegador instalado para Chromium: chrome o msedge")
    p.add_argument("--capturas", help="carpeta donde guardar las capturas del iPhone simulado")
    a = p.parse_args()
    sys.exit(0 if comprobar(a.html, a.espera, a.canal, a.capturas) else 1)


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows sin UTF-8: «✕» no la corta
        if hasattr(_flujo, 'reconfigure'):
            _flujo.reconfigure(encoding='utf-8')
    main()
