"""Pruebas de actualizar_copia.py (kit_documentos): un documento ya generado se pone al día con la versión actual de
los archivos del kit que lleva (data-kit) sin tocar su contenido; los marcadores de color de una plantilla
({{primario}}, {{oscuro}}…) se rellenan con el tema del propio documento; y el bloque de un archivo que ya no existe
(estilo_base.css de la maqueta antigua de la visión, retirada con el generador único) se deja como está.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_*.py"
"""
import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
GENERADOR = PLUGIN / 'skills' / 'documento_vision' / 'scripts' / 'doc_to_html.py'
ACTUALIZAR = PLUGIN / 'tools' / 'kit_documentos' / 'actualizar_copia.py'
ESTILO = 'skills/crear_documentos/assets/estilo_documento.css'
BLOQUE = re.compile(r'(<style data-kit="' + re.escape(ESTILO) + r'">)(.*?)(</style>)', re.S)


def ejecutar(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, '-I', '-X', 'utf8', *map(str, args)], capture_output=True, text=True,
                          encoding='utf-8')


def modulo():
    spec = importlib.util.spec_from_file_location('actualizar_copia', ACTUALIZAR)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class PoneAlDia(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        md = Path(self._tmp.name) / 'vision.md'
        md.write_text('<!-- destino: proyecto -->\n<!-- herramientas: ninguna -->\n# Prueba\n\n## Uno\n\nTexto.\n',
                      encoding='utf-8')
        r = ejecutar(GENERADOR, md, '--identidad', 'ninguna', '--logo', 'ninguno', '--tema', 'teal')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.html = md.with_suffix('.html')

    def tearDown(self):
        self._tmp.cleanup()

    def envejecer(self) -> None:
        """Deja el estilo como en una copia vieja: otro cuerpo, para que haya que ponerlo al día."""
        texto = self.html.read_text(encoding='utf-8')
        self.html.write_text(BLOQUE.sub(lambda m: m.group(1) + '\n/* estilo viejo */\n' + m.group(3), texto, count=1),
                             encoding='utf-8')

    def test_pone_al_dia_el_estilo(self):
        generado = self.html.read_text(encoding='utf-8')
        self.envejecer()
        r = ejecutar(ACTUALIZAR, self.html)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('actualizado: estilo_documento.css', r.stdout)
        # Queda como lo deja el generador.
        self.assertEqual(BLOQUE.search(self.html.read_text(encoding='utf-8')).group(2).strip(),
                         BLOQUE.search(generado).group(2).strip())

    def test_al_dia_no_cambia(self):
        antes = self.html.read_text(encoding='utf-8')
        r = ejecutar(ACTUALIZAR, self.html)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('sin cambios', r.stdout)
        self.assertEqual(self.html.read_text(encoding='utf-8'), antes)

    def test_archivo_retirado_se_deja(self):
        texto = self.html.read_text(encoding='utf-8').replace(
            '</head>', '<style data-kit="skills/documento_vision/assets/estilo_base.css">\n.viejo {}\n</style>\n</head>', 1)
        self.html.write_text(texto, encoding='utf-8')
        r = ejecutar(ACTUALIZAR, self.html)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('desconocido (se deja): estilo_base.css', r.stdout)
        self.assertIn('.viejo {}', self.html.read_text(encoding='utf-8'))


class Diagramas(unittest.TestCase):
    """Los bloques de la skill diagramas: el motor que dibuja las figuras en la página y los de los esquemas."""
    ASSETS = 'skills/diagramas/assets/'

    def documento(self, *bloques) -> str:
        return ('<html><head></head><body><figure class="diagrama d-gen d-motor" id="x"><script type="application/json" '
                'class="d-modelo">{}</script></figure>\n' + '\n'.join(bloques) + '\n</body></html>')

    def bloque(self, nombre, cuerpo='/* viejo */', marcado=True) -> str:
        e = 'style' if nombre.endswith('.css') else 'script'
        return f'<{e}' + (f' data-kit="{self.ASSETS}{nombre}"' if marcado else '') + f'>\n{cuerpo}\n</{e}>'

    def test_pone_al_dia_el_motor_y_los_esquemas(self):
        m = modulo()
        nombres = ('motor.js', 'esquemas.css', 'esquemas.js')
        iconos = f'<svg style="position:absolute" data-kit="{self.ASSETS}esquemas-iconos.svg"><defs><symbol id="viejo"></symbol></defs></svg>'
        html, cambios = m.actualizar(self.documento(*map(self.bloque, nombres), iconos))
        self.assertEqual(cambios, {self.ASSETS + n: 'actualizado' for n in (*nombres, 'esquemas-iconos.svg')})
        for n in nombres:
            self.assertIn(m.actual(self.ASSETS + n), html)
        self.assertNotIn('id="viejo"', html)
        self.assertIn('<symbol ', html)
        self.assertEqual(m.actualizar(html)[0], html)       # al día, no cambia
        self.assertEqual(m.sin_kit(html), m.sin_kit(self.documento(*map(self.bloque, nombres), iconos)))

    def test_reconoce_las_copias_sin_marca(self):
        m = modulo()
        nombres = ('motor.js', 'esquemas.css', 'esquemas.js', 'diagramas.js')
        doc = self.documento(*(self.bloque(n, m.actual(self.ASSETS + n), marcado=False) for n in nombres))
        self.assertEqual(m.marcar(doc)[1], [self.ASSETS + n for n in nombres])

    def test_el_motor_que_falta_va_antes_de_diagramas_js(self):
        m = modulo()
        html, cambios = m.actualizar(self.documento(self.bloque('diagramas.js')))
        self.assertEqual(cambios[self.ASSETS + 'motor.js'], 'nuevo')
        self.assertLess(html.index('assets/motor.js">'), html.index('assets/diagramas.js">'))
        sin_figuras = self.documento(self.bloque('diagramas.js')).replace(' d-motor', '')
        self.assertNotIn('assets/motor.js', m.actualizar(sin_figuras)[0])


class LasFigurasSeDibujan(unittest.TestCase):
    """Con un motor nuevo, la copia pasa por la misma comprobación que al generar: si una figura no se dibuja, el archivo
    queda como estaba."""

    def poner_al_dia(self, roto=False, navegador=True):
        sys.path.insert(0, str(PLUGIN / 'skills' / 'diagramas' / 'scripts'))
        import generar_diagrama as gd
        m = gd.modelo(gd.leer('tipo: proceso\nnodos:\n  a: Pedir la pieza\n  b: Enviar la pieza\nflechas:\n  a > b\n'))
        otra = dict(m, id='otra')
        if roto:
            otra['nodos'] = {n: dict(x, nombre='Internacionalizaciónautomáticamente' * 2) for n, x in m['nodos'].items()}
        motor, montar = ('<script data-kit="skills/diagramas/assets/%s.js">\n%s\n</script>' % (n, t) for n, t in
                         (('motor', '/* viejo */'), ('diagramas', '/* viejo */')))
        html = ('<!doctype html><html lang="es"><head><meta charset="utf-8"><title>x</title></head><body>'
                + gd.contenedor(dict(m, id='buena')) + gd.contenedor(otra) + motor + montar + '</body></html>')
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / 'doc.html'
            ruta.write_text(html, encoding='utf-8')
            antes = ('import runpy, sys; sys.argv = sys.argv[1:]; ' + ('' if navegador else "sys.modules['playwright.sync_api'] = None; ")
                     + "runpy.run_path(sys.argv[0], run_name='__main__')")
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-c', antes, str(ACTUALIZAR), str(ruta)], capture_output=True,
                               text=True, encoding='utf-8')
            if 'Aviso: las figuras quedan' in r.stderr and navegador:
                self.skipTest('sin Playwright o sin navegador')
            nuevo = ruta.read_text(encoding='utf-8')
            return r, None if nuevo == html else nuevo, sorted(p.name.split('__')[0] for p in Path(d).rglob('*'))

    def test_si_se_dibujan_lo_escribe(self):
        r, nuevo, archivos = self.poner_al_dia()
        self.assertEqual((r.returncode, r.stderr), (0, ''))
        self.assertIn('sfMotor', nuevo)
        self.assertEqual(archivos, ['copias', 'doc', 'doc.html'])

    def test_si_una_no_se_dibuja_queda_como_estaba_y_dice_cual(self):
        r, nuevo, archivos = self.poner_al_dia(roto=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn('✕ el motor no ha dibujado la figura «otra»: fallo de la skill: no sabe dibujar la vertical (', r.stderr)
        self.assertNotIn('«buena»', r.stderr)
        self.assertIn('no se toca nada', r.stderr)
        self.assertNotIn('escrito', r.stdout)
        self.assertIsNone(nuevo)
        self.assertEqual(archivos, ['doc.html'])           # ni copia ni temporales

    def test_sin_navegador_lo_escribe_y_avisa(self):
        r, nuevo, archivos = self.poner_al_dia(roto=True, navegador=False)
        self.assertEqual(r.returncode, 0)
        self.assertIn('Aviso: las figuras quedan SIN COMPROBAR', r.stderr)
        self.assertIn('sfMotor', nuevo)
        self.assertEqual(archivos, ['copias', 'doc', 'doc.html'])


class Marcadores(unittest.TestCase):
    """Los marcadores de color de una plantilla del kit se rellenan con el tema del documento, como hacían los
    generadores; sin el color de su tema, se dice cuál falta."""

    def test_rellena_con_el_tema_del_documento(self):
        m = modulo()
        colores = m.colores_tema('<style>\n:root { --primario: #00726b; --oscuro: #004d47; }\n</style>')
        cuerpo = "a { background: url(\"data:image/svg+xml;utf8,<svg stroke='{{primario}}'/>\"); } /* {{rol}} */"
        self.assertEqual(m.faltan_colores(cuerpo, colores), [])
        relleno = m.rellenar(cuerpo, colores)
        self.assertIn("stroke='%2300726b'", relleno)
        self.assertIn('{{rol}}', relleno)  # el del comentario no es un marcador de color

    def test_sin_tema_dice_que_falta(self):
        self.assertEqual(modulo().faltan_colores("x { stroke: '{{primario}}' }", {}), ['primario'])


class ResalteDeLoCambiado(unittest.TestCase):
    """El aura de lo cambiado al ponerse al día: un círculo de verdad centrado en lo que cambia, sin bordes rectos, que
    respira en ondas unos 9 s; sin ondas si se pide poco movimiento, y sin imprimirse."""
    KIT = PLUGIN / 'tools' / 'kit_documentos'

    def test_duracion_clase_y_circulo(self):
        js = (self.KIT / 'actualizar.js').read_text(encoding='utf-8')
        css = (self.KIT / 'actualizar.css').read_text(encoding='utf-8')
        self.assertRegex(js, r'DESTELLO = 9000')
        self.assertIn('sf-seccion-cambiada', js)
        self.assertIn('Math.max(r.width, r.height) * 1.2', js)   # diámetro fijo por el lado mayor
        self.assertIn('window.sfAura = aura', js)
        self.assertIn('.sf-auras { position: absolute; left: 0; top: 0; width: 100%; overflow: hidden; pointer-events: none; z-index: -1; }', css)
        aura = css[css.index('.sf-aura {'):]
        aura = aura[:aura.index('}')]
        self.assertIn('border-radius: 50%', aura)
        self.assertIn('radial-gradient(circle closest-side, color-mix(in srgb, var(--acento, #B36E1D)', aura)
        self.assertIn('transparent 82%)', aura)   # llega a transparente antes del borde del círculo
        self.assertIn('animation: sf-cambiada 9s ease-in-out both', aura)
        ondas = css[css.index('@keyframes sf-cambiada {'):css.index('@keyframes sf-cambiada-suave')]
        self.assertIn('0% { transform: scale(0);', ondas)
        self.assertEqual(ondas.count('transform: scale(1);'), 3)   # crece y se recoge tres veces
        self.assertEqual(ondas.count('transform: scale(.35);'), 2)
        self.assertIn('100% { transform: scale(1.05); opacity: 0; }', ondas)
        resalte = css[css.index('/* Lo que cambia al ponerse al día'):css.index('/* El led de conexión')]
        resalte = resalte[resalte.index('*/'):]
        for marco in ('box-shadow', 'outline', 'border:', 'inset', '::before'):
            self.assertNotIn(marco, resalte)

    def test_poco_movimiento_e_impresion(self):
        css = (self.KIT / 'actualizar.css').read_text(encoding='utf-8')
        self.assertIn('@media (prefers-reduced-motion: reduce) { .sf-aura { animation: sf-cambiada-suave 9s', css)
        i = css.index('@keyframes sf-cambiada-suave')
        suave = css[i:css.index('@media (prefers-reduced-motion', i)]
        self.assertEqual(suave.count('transform: scale(1);'), 3)   # sin ondas: el mismo tamaño
        self.assertIn('30% { transform: scale(1); opacity: .8; }', suave)
        self.assertRegex(css, r'@media print \{[^\n]*\.sf-auras')

    def test_en_el_navegador_sin_bordes_rectos(self):
        """En el pico de la primera onda, sobre una figura ancha y un párrafo: el aura es un círculo centrado en cada uno,
        del lado mayor × 1,2, se nota en el centro, casi nada en las esquinas del bloque y sin ningún borde recto."""
        try:
            from playwright.sync_api import sync_playwright
            from PIL import Image
        except ImportError:
            self.skipTest('sin Playwright o sin Pillow')
        import io
        kit = lambda n: (self.KIT / n).read_text(encoding='utf-8')
        html = ('<!doctype html><html><head><meta charset="utf-8"><style>:root{--acento:#B36E1D}body{margin:0;background:#fafaf7}'
                '.hoja{width:min(1240px,100% - 32px);margin:0 auto}figure{margin:0;height:300px}'
                'p{margin:200px 0;width:500px;height:120px}</style>'
                '<style>' + kit('actualizar.css') + '</style></head><body><div class="hoja"><figure id="f"></figure>'
                '<p id="p"></p><div style="height:2000px"></div></div><script>' + kit('actualizar.js') + '</script></body></html>')
        with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
            pagina = Path(d) / 'aura.html'
            pagina.write_text(html, encoding='utf-8')
            nav = None
            for canal in (None, 'chrome', 'msedge'):
                try:
                    nav = pw.chromium.launch(channel=canal) if canal else pw.chromium.launch()
                    break
                except Exception:  # noqa: BLE001 — se prueba el siguiente
                    continue
            if not nav:
                self.skipTest('sin navegador')
            try:
                p = nav.new_page(viewport={'width': 1600, 'height': 1000})
                p.goto(pagina.as_uri())
                for sel in ('#f', '#p'):
                    p.evaluate("s => { document.querySelectorAll('.sf-aura').forEach(a => a.remove()); window.sfAura(document.querySelector(s)); }", sel)
                    p.wait_for_function("document.querySelector('.sf-aura')")
                    # En el pico de la primera onda (16 % de 9 s), parada.
                    p.evaluate("document.getAnimations().forEach(a => { a.pause(); a.currentTime = 1440; })")
                    geo = p.evaluate("s => { const a = document.querySelector('.sf-aura').getBoundingClientRect(), b = document.querySelector(s).getBoundingClientRect();"
                                     " return [a.left, a.top, a.width, a.height, b.left, b.top, b.width, b.height]; }", sel)
                    al, at, aw, ah, bl, bt, bw, bh = geo
                    self.assertAlmostEqual(aw, ah, delta=1)                    # un círculo
                    self.assertAlmostEqual(aw, max(bw, bh) * 1.2, delta=2)    # del lado mayor × 1,2
                    self.assertAlmostEqual(al + aw / 2, bl + bw / 2, delta=1) # centrado en el bloque
                    self.assertAlmostEqual(at + ah / 2, bt + bh / 2, delta=1)
                    img = Image.open(io.BytesIO(p.screenshot())).convert('RGB')

                    def tinte(x, y):
                        x, y = int(min(max(x, 0), img.width - 1)), int(min(max(y, 0), img.height - 1))
                        return max(abs(c - f) for c, f in zip(img.getpixel((x, y)), (250, 250, 247)))
                    cx, cy = bl + bw / 2, bt + bh / 2
                    self.assertGreater(tinte(cx, cy), 25, sel)                 # se nota en el centro
                    for x, y in ((bl, bt), (bl + bw - 1, bt), (bl, bt + bh - 1), (bl + bw - 1, bt + bh - 1)):
                        self.assertLess(tinte(x, y), 12, (sel, 'esquina', x, y))   # casi nada en las esquinas
                    # Sin borde recto: a un lado y a otro de cada lado del bloque, el mismo tono.
                    for (x1, y1), (x2, y2) in (((bl - 3, cy), (bl + 3, cy)), ((bl + bw - 3, cy), (bl + bw + 3, cy)),
                                               ((cx, bt - 3), (cx, bt + 3)), ((cx, bt + bh - 3), (cx, bt + bh + 3))):
                        self.assertLess(abs(tinte(x1, y1) - tinte(x2, y2)), 5, (sel, x1, y1))
            finally:
                nav.close()


if __name__ == '__main__':
    unittest.main()
