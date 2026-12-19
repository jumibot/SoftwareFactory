"""Pruebas de la comprobación de un documento con una sola orden (crear_documentos/scripts/comprobar_documento.py):
un documento pequeño correcto pasa y uno con un bloque demasiado ancho da sus desbordes, en pantalla y en A4.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_comprobar_documento.py"
"""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills' / 'crear_documentos' / 'scripts'
GENERADOR = SCRIPTS / 'documento_a_html.py'
spec = importlib.util.spec_from_file_location('comprobar_documento', SCRIPTS / 'comprobar_documento.py')
cdoc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cdoc)

MD = """---
destino: proyecto
herramientas: todas
---
# Prueba de la comprobación

## Uno | Primera {{#uno}}

Entrada con un [enlace a la segunda](#dos) y otro [de fuera](https://example.com).

::: tarjetas 2

### Qué es {{color=turquesa icono=documento}}

Para quién
:   El equipo.

### Estado {{color=naranja icono=check}}

Fecha
:   Hoy.

:::

{extra}

## Dos | Segunda {{#dos}}

| Columna | Otra |
|---|---|
| a | b |

```python
def f(**kw):
    return kw
```
"""

ANCHO = '<div class="demasiado-ancho" style="width: 900px">Un bloque de 900 px.</div>'

PORTADA_OSCURA = """---
destino: proyecto
herramientas: ninguna
portada: oscura
---
# Prueba de la portada oscura

Entrada con `código en línea` en la portada.

## Uno | Primera {#uno}

Texto.
"""

PARRAFO = ('<p>Àlex abrió el portátil con el café todavía caliente y repasó la cola: un bug en el gemelo, una petición de '
           'Laura y tres tareas a medias que nadie había vuelto a mirar desde el viernes por la tarde.</p>')
HISTORIA = """---
destino: proyecto
herramientas: ninguna
---
# Prueba de la historia: abrir en el lector

<div class="lector" data-titulo="Historia · prólogo" data-al-abrir="historia" data-marca="/SF" data-invitacion="Pulsa el logo">
<div class="libro">
<p class="libro-capitulo">Prólogo</p>
<p class="libro-titulo">Un lunes</p>
""" + '\n'.join([PARRAFO] * 24) + """
</div>
</div>

## Uno | Primera {#uno}

Texto de la primera sección.

<div class="caso">
<p class="caso-etiqueta">El caso · capítulo 1 · El martes</p>
<p>El martes, Àlex fijó el objetivo.</p>
</div>

<p class="palido" style="color:#dddddd">Texto pálido, para ver que el documento se mide.</p>

<figure class="vertical">
<svg viewBox="0 0 200 60" width="200" role="img" aria-label="Una caja" style="font-family:var(--fuente-texto)"><rect x="10" y="10" width="180" height="40" fill="none" stroke="#333333"/><text x="100" y="36" text-anchor="middle" font-size="16" fill="#222222">Caja</text></svg>
<figcaption>Una caja.</figcaption>
</figure>
"""

FRASE = 'La portada dice lo esencial del documento en pocas palabras, para que se lea de un vistazo. '


def con_portada(texto: str) -> str:
    return f"""---
destino: proyecto
herramientas: ninguna
---
# Prueba de la portada en tres líneas

{texto}

## Uno | Primera {{#uno}}

Texto.
"""


def hay_navegador() -> bool:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            cdoc.cd.navegador(pw).close()
        return True
    except BaseException:  # noqa: BLE001 — sin Playwright o sin navegador, se saltan
        return False


class Estaticas(unittest.TestCase):
    def test_oscuro_y_diagramas_se_detectan(self):
        self.assertTrue(cdoc.tiene_oscuro(':root[data-theme="dark"] { --texto: #fff; }'))
        self.assertFalse(cdoc.tiene_oscuro(':root { --texto: #000; }'))
        self.assertTrue(cdoc.tiene_diagramas('<figure class="diagrama"><svg></svg></figure>'))
        self.assertFalse(cdoc.tiene_diagramas('<figure><img></figure><div><svg class="icono"></svg></div>'))

    def test_contraste_con_capas(self):
        gris = {'elemento': 'p', 'color': [0x77, 0x77, 0x77, 1], 'capas': [], 'px': 17, 'peso': 400}
        self.assertEqual(cdoc.contrastes([gris]), ['contraste 4,48:1 en p (mín. 4,5:1)'])
        self.assertEqual(cdoc.contrastes([dict(gris, px=24)]), [])   # grande: 3:1
        oscuro = dict(gris, color=[255, 255, 255, 1], capas=[[0, 0, 0, 1]])
        self.assertEqual(cdoc.contrastes([oscuro]), [])

    def test_el_generador_avisa_de_la_entradilla_larga_de_la_portada(self):
        with tempfile.TemporaryDirectory() as d:
            def avisos(texto):
                md = Path(d) / 'portada.md'
                md.write_text(con_portada(texto), encoding='utf-8')
                r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), str(md), '--identidad', 'ninguna',
                                    '--logo', 'ninguno', '--tema', 'tinta'], capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(r.returncode, 0, r.stderr)
                return r.stderr
            self.assertNotIn('entradilla de la portada', avisos(FRASE))
            self.assertIn('es larga (2 párrafos)', avisos(FRASE + '\n\n' + FRASE))
            largo = avisos(FRASE * 5)
            self.assertIn('palabras', largo)
            self.assertIn('recuadro introductorio', largo)
            # Un recuadro antes de la primera sección no es portada: no cuenta.
            self.assertNotIn('entradilla de la portada', avisos(FRASE + '\n\n> **Antes de empezar**\n> ' + FRASE * 4))


EJEMPLOS = SCRIPTS.parent.parent / 'diagramas' / 'assets' / 'ejemplos'
GRAFICO = ('<figure class="vertical"><svg viewBox="0 0 200 60" width="200" role="img" aria-label="Una caja" '
           'style="font-family:var(--fuente-texto)"><rect x="10" y="10" width="180" height="40" fill="none" stroke="#333333"/>'
           '<text x="100" y="36" text-anchor="middle" font-size="16" fill="#222222">Caja</text></svg><figcaption>Una caja.</figcaption></figure>')


@unittest.skipUnless(hay_navegador(), 'sin Playwright o sin navegador')
class EnElNavegador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls._tmp.name)
        cls.bien = cls.generar('bien', '')
        cls.mal = cls.generar('mal', ANCHO)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    @classmethod
    def generar(cls, nombre: str, extra: str, texto: str = '') -> Path:
        md = cls.dir / f'{nombre}.md'
        md.write_text(texto or MD.format(extra=extra), encoding='utf-8')
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), str(md), '--identidad', 'ninguna',
                            '--logo', 'ninguno', '--tema', 'tinta'], capture_output=True, text=True, encoding='utf-8')
        assert r.returncode == 0, r.stderr + r.stdout
        return md.with_suffix('.html')

    def test_el_correcto_pasa_en_las_cuatro_vistas_y_en_a4(self):
        pdf = self.dir / 'bien.pdf'
        res = cdoc.comprobar(self.bien, pdf)
        self.assertEqual(cdoc.errores(res), [])
        self.assertEqual([(v['vista'], v['modo']) for v in res['vistas']],
                         [('escritorio', 'claro'), ('móvil', 'claro'), ('escritorio', 'oscuro'), ('móvil', 'oscuro')])
        self.assertTrue(pdf.is_file())
        self.assertGreaterEqual(res['a4']['paginas'], 2)   # la portada, sola, y el cuerpo
        self.assertIsNone(res['diagramas'])                # sin diagramas, no se pasa su comprobación
        self.assertEqual(cdoc.main([str(self.bien), '--pdf', str(pdf)]), 0)

    def test_el_desborde_sale_en_el_movil_y_en_a4_y_no_en_el_escritorio(self):
        res = cdoc.comprobar(self.mal, self.dir / 'mal.pdf')
        lista = cdoc.errores(res)
        movil = [e for e in lista if e.startswith('móvil (390 px)')]
        self.assertTrue(any('se sale de la pantalla div.demasiado-ancho' in e for e in movil), lista)
        self.assertTrue(any(e.startswith('móvil (390 px), oscuro') for e in movil), lista)
        self.assertFalse([e for e in lista if e.startswith('escritorio')], lista)
        self.assertTrue(any(e.startswith('A4: se corta por la derecha div.demasiado-ancho') for e in lista), lista)
        self.assertEqual(cdoc.main([str(self.mal), '--pdf', str(self.dir / 'mal.pdf')]), 1)

    def test_la_seccion_seleccionada_se_mide_en_claro_y_oscuro(self):
        res = cdoc.comprobar(self.bien, self.dir / 'bien.pdf')
        self.assertEqual([v['modo'] for v in res['seleccion']], ['claro', 'oscuro'])
        # Un título con el foco que se queda con fondo claro en oscuro (el fallo de la 458) no pasa.
        html = self.generar('foco-claro', '<style>:root[data-theme="dark"] .seccion-titulo:focus { background: #fafafa !important; }</style>')
        lista = cdoc.errores(cdoc.comprobar(html, self.dir / 'foco-claro.pdf'))
        self.assertTrue(any(e.startswith('sección seleccionada, oscuro: contraste') for e in lista), lista)
        self.assertFalse([e for e in lista if e.startswith('sección seleccionada, claro')], lista)

    def test_el_codigo_en_linea_se_lee_sobre_la_portada_oscura(self):
        # El fondo suave del código es claro y el texto de la portada oscura, blanco: sin su regla, 1,08:1.
        html = self.generar('portada-oscura', '', PORTADA_OSCURA)
        lista = cdoc.errores(cdoc.comprobar(html, self.dir / 'portada-oscura.pdf'))
        self.assertFalse([e for e in lista if 'code' in e], lista)

    def test_el_documento_que_abre_en_la_historia_se_mide(self):
        # Con data-al-abrir="historia", la capa del lector oculta el documento: se mide después de salir de ella. Y el
        # prólogo, antes de la primera sección, no entra en la portada, que cabe sola en la primera página del A4.
        html = self.generar('historia', '', HISTORIA)
        res = cdoc.comprobar(html, self.dir / 'historia.pdf')
        lista = cdoc.errores(res)
        self.assertTrue(any('p.palido' in e and e.startswith('escritorio (1300 px), claro: contraste') for e in lista), lista)
        self.assertTrue(res['diagramas'], 'sin la comprobación de los diagramas')
        self.assertTrue(all(len(m['figuras']) == 1 for m in res['diagramas']), res['diagramas'])
        self.assertLessEqual(res['a4']['portada']['alto'], cdoc.A4_ALTO)
        self.assertFalse([e for e in lista if e.startswith('A4: la portada')], lista)

    def test_la_portada_de_mas_de_tres_lineas_es_error_en_escritorio(self):
        corta = cdoc.comprobar(self.generar('portada-corta', '', con_portada(FRASE)), self.dir / 'corta.pdf', False)
        self.assertLessEqual(corta['vistas'][0]['portada_lineas'], cdoc.PORTADA_LINEAS)
        self.assertFalse([e for e in cdoc.errores(corta) if 'portada ocupa' in e])
        larga = cdoc.comprobar(self.generar('portada-larga', '', con_portada(FRASE * 6)), self.dir / 'larga.pdf', False)
        lista = [e for e in cdoc.errores(larga) if 'portada ocupa' in e]
        self.assertEqual(len(lista), 1, lista)   # una vez, en escritorio y en claro; en móvil, solo aviso
        self.assertTrue(lista[0].startswith('escritorio (1300 px), claro: el texto de la portada ocupa'), lista)
        movil = next(v for v in larga['vistas'] if v['vista'] == 'móvil')
        self.assertGreater(movil['portada_lineas'], larga['vistas'][0]['portada_lineas'])


if __name__ == '__main__':
    unittest.main()


@unittest.skipUnless(hay_navegador(), 'sin Playwright o sin navegador')
class RecuentoDeFiguras(unittest.TestCase):
    """Tarea 500: el recuento cuenta todas las figuras (gráfico suelto, diagrama del motor, esquema de esquemas.js) y dice
    cuál no se ha podido comprobar y por qué."""

    def generar(self, cuerpo: str):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(d, ignore_errors=True))
        for x in ('proceso.diagrama', 'red.diagrama', 'red-topologica.diagrama', 'red-logica.diagrama', 'red-flujo.diagrama'):
            (d / x).write_text((EJEMPLOS / x).read_text(encoding='utf-8'), encoding='utf-8')
        md = d / 'doc.md'
        md.write_text('---\ndestino: proyecto\nherramientas: ninguna\n---\n# Varias figuras\n\n## Uno | Primera {#uno}\n\n' + cuerpo + '\n',
                      encoding='utf-8')
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), str(md), '--identidad', 'ninguna', '--logo', 'ninguno'],
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return d / 'doc.html', d

    def test_cuenta_las_figuras_de_todos_los_tipos(self):
        html, d = self.generar(GRAFICO + '\n\n![](proceso.diagrama)\n\n![](red.diagrama)')
        res = cdoc.comprobar(html, d / 'doc.pdf')
        fg = res['figuras']
        self.assertEqual((fg['total'], fg['comprobadas'], fg['sin_comprobar']), (6, 6, []), fg)
        self.assertEqual(fg['tipos'], {'gráfico': 1, 'diagrama': 1, 'esquema': 4})   # la red y sus tres vistas

    def test_un_documento_solo_con_esquemas_se_comprueba(self):
        html, d = self.generar('![](red.diagrama)')
        res = cdoc.comprobar(html, d / 'doc.pdf')
        self.assertIsNotNone(res['diagramas'], 'un documento con solo un esquema no se ha comprobado')
        self.assertEqual((res['figuras']['total'], res['figuras']['comprobadas']), (4, 4), res['figuras'])

    def test_la_que_no_se_puede_comprobar_se_dice_con_su_motivo(self):
        oculta = '<div hidden>' + GRAFICO + '</div>'
        html, d = self.generar(GRAFICO + '\n\n' + oculta)
        res = cdoc.comprobar(html, d / 'doc.pdf')
        fg = res['figuras']
        self.assertEqual((fg['total'], fg['comprobadas']), (2, 1), fg)
        self.assertIn('hidden', fg['sin_comprobar'][0]['motivo'])
        lista = cdoc.errores(res)
        self.assertTrue(any('no se ha podido comprobar la figura 2' in e and 'oculto' in e for e in lista), lista)



@unittest.skipUnless(hay_navegador(), 'sin Playwright o sin navegador')
class FiguraVerticalCentrada(unittest.TestCase):
    """Una figura vertical (SVG a mano de 560 como mucho) sale centrada y su pie, centrado bajo ella: en ancho, a 375 px y al imprimir."""

    def test_la_figura_y_su_pie_comparten_centro(self):
        with tempfile.TemporaryDirectory() as t:
            md = Path(t) / 'doc.md'
            md.write_text('---\ndestino: proyecto\nherramientas: ninguna\n---\n# Figura\n\n## Uno | Primera {#uno}\n\n' + GRAFICO + '\n',
                          encoding='utf-8')
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), str(md), '--identidad', 'ninguna', '--logo', 'ninguno'],
                               capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with cdoc.cd.playwright() as pw:
                nav = cdoc.cd.navegador(pw)
                try:
                    for ancho in (1280, 375):
                        p = nav.new_page(viewport={'width': ancho, 'height': 900})
                        cdoc.cd.abrir(p, md.with_suffix('.html'), [], False)
                        for medio in ('screen', 'print'):
                            p.emulate_media(media=medio)
                            s, c = p.evaluate("""() => { const f = document.querySelector('figure.vertical');
                                const m = e => { const r = e.getBoundingClientRect(); return (r.left + r.right) / 2; };
                                return [m(f.querySelector('svg')), m(f.querySelector('figcaption'))]; }""")
                            self.assertAlmostEqual(s, c, delta=2, msg=f'{ancho} px, {medio}: figura {s}, pie {c}')
                            if medio == 'screen':
                                col = p.evaluate("""() => { const r = document.querySelector('figure.vertical').parentElement.getBoundingClientRect();
                                    return (r.left + r.right) / 2; }""")
                                self.assertAlmostEqual(s, col, delta=2, msg=f'{ancho} px: la figura no está centrada en la columna')
                finally:
                    nav.close()
