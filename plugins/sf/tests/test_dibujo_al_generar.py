"""Una figura que no se puede dibujar detiene la generación (tarea 550, decisión 584): los errores salen al generar, no en
el navegador del lector. generar_diagrama.py y documento_a_html.py abren la página una vez, en un temporal, y solo la
dejan si cada figura se ha dibujado (motor.js y esquemas.js).

    python -I -X utf8 -m pytest -q plugins/sf/tests/test_dibujo_al_generar.py
"""
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

AQUI = Path(__file__).resolve().parent
SKILLS = AQUI.parent / 'skills'
CASOS = AQUI / 'diagramas' / 'motor'
EJEMPLOS = SKILLS / 'diagramas' / 'assets' / 'ejemplos'
GENERADOR = SKILLS / 'crear_documentos' / 'scripts' / 'documento_a_html.py'
sys.path[:0] = [str(SKILLS / 'diagramas' / 'scripts'), str(SKILLS / 'crear_documentos' / 'scripts')]
import comprobar_diagramas as cd  # noqa: E402
import diagramas_recurso as dr  # noqa: E402
import esquemas  # noqa: E402
import generar_diagrama as gd  # noqa: E402

# Casos que el motor no sabe dibujar, con su motivo (las referencias de test_motor_diagramas.py).
MALOS = {k: v['error'] for k, v in json.loads((CASOS / 'referencias.json').read_text(encoding='utf-8')).items() if 'error' in v}
MALO, MOTIVO = next(iter(MALOS.items()))
ANTES = 'el documento de antes'
# Un esquema que esquemas.js no puede dibujar: sin sus cajas.
ESQUEMA_ROTO = ('<figure class="diagrama esq-figura" id="esq-roto" data-esquema>'
                '<script type="application/json" class="esq-spec">{"tipo":"red","vista":"tecnica"}</script>'
                '<svg class="esq-svg" viewBox="0 0 400 400"><title>Roto</title></svg></figure>')


def hay_navegador() -> bool:
    try:
        with cd.playwright() as pw:
            cd.navegador(pw).close()
        return True
    except BaseException:  # noqa: BLE001 — sin Playwright o sin navegador, se saltan
        return False


class Caso(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def generar(self, texto: str, *opciones):
        """Página suelta, con un .html de antes: (código, lo que dice, la página que queda)."""
        datos, html = self.d / 'caso.diagrama', self.d / 'caso.html'
        datos.write_text(texto, encoding='utf-8')
        html.write_text(ANTES, encoding='utf-8')
        dice = io.StringIO()
        with contextlib.redirect_stderr(dice), contextlib.redirect_stdout(dice):
            codigo = gd.main([str(datos), *opciones])
        return codigo, dice.getvalue(), html.read_text(encoding='utf-8')

    def documento(self, cuerpo: str, *diagramas: Path, antes=True):
        for x in diagramas:
            (self.d / x.name).write_text(x.read_text(encoding='utf-8'), encoding='utf-8')
        md, html = self.d / 'doc.md', self.d / 'doc.html'
        md.write_text('---\ndestino: proyecto\nherramientas: recomendadas\n---\n# Prueba\n\n## Uno | Primera\n\n'
                      + '\n\n'.join([cuerpo, *(f'![]({x.name})' for x in diagramas)]) + '\n', encoding='utf-8')
        if antes:
            html.write_text(ANTES, encoding='utf-8')
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), str(md), '--identidad', 'ninguna', '--logo', 'ninguno'],
                           capture_output=True, text=True, encoding='utf-8')
        return r.returncode, r.stdout + r.stderr, html.read_text(encoding='utf-8') if html.exists() else None

    def sin_restos(self):
        self.assertEqual([p.name for p in self.d.iterdir() if '.tmp' in p.name], [])


@unittest.skipUnless(hay_navegador(), 'sin Playwright o sin navegador')
class LaFiguraQueNoSeDibujaDetiene(Caso):
    def test_pagina_suelta(self):
        for opciones in ((), ('--sin-comprobar',)):
            with self.subTest(opciones):
                codigo, dice, html = self.generar((CASOS / MALO).read_text(encoding='utf-8'), *opciones)
                self.assertEqual((codigo, html), (2, ANTES))
                self.assertIn(f'el motor no ha dibujado la figura «caso»: {MOTIVO}', dice)
                self.assertIn('queda el de antes', dice)
                self.sin_restos()

    def test_documento(self):
        codigo, dice, html = self.documento('Texto.', EJEMPLOS / 'proceso.diagrama', CASOS / MALO)
        self.assertEqual((codigo, html), (1, ANTES))
        self.assertIn(f'la figura «{Path(MALO).stem}»: {MOTIVO}', dice)          # cuál y por qué; la buena, no
        self.assertNotIn('la figura «proceso»', dice)
        self.sin_restos()
        (self.d / 'doc.html').unlink()
        self.assertIsNone(self.documento('Texto.', CASOS / MALO, antes=False)[2])     # sin uno de antes, ninguno

    def test_documento_con_un_esquema_que_falla(self):
        codigo, dice, html = self.documento(ESQUEMA_ROTO, EJEMPLOS / 'proceso.diagrama', EJEMPLOS / 'red-logica.diagrama')
        self.assertEqual((codigo, html), (1, ANTES))
        self.assertRegex(dice, r'la figura «esq-roto»: \S+')
        self.assertNotIn('«esq-red-logica»', dice)
        self.sin_restos()

    def test_esquema_suelto_que_falla(self):
        red = (EJEMPLOS / 'red-logica.diagrama').read_text(encoding='utf-8')
        with mock.patch.object(esquemas, 'bloque_html', lambda *a: (ESQUEMA_ROTO, [])):
            codigo, dice, html = self.generar(red)
        self.assertEqual((codigo, html), (2, ANTES))
        self.assertIn('la figura «esq-roto»', dice)

    def test_el_esquema_que_falla_no_ensena_nada_al_lector(self):
        _, css, js = esquemas.recursos()
        ruta = self.d / 'p.html'
        ruta.write_text(f'<!doctype html><style>{css}</style>{ESQUEMA_ROTO}<script>{js}</script>', encoding='utf-8')
        with cd.playwright() as pw:
            nav = cd.navegador(pw)
            pagina, consola = nav.new_page(), []
            pagina.on('console', lambda c: consola.append(c.text))
            pagina.on('pageerror', lambda e: consola.append(str(e)))
            pagina.goto(ruta.as_uri())
            alto, motivo = pagina.evaluate("(f => [f.getBoundingClientRect().height, f.dataset.motorError])(document.querySelector('figure'))")
            nav.close()
        self.assertEqual((alto, consola), (0, []))
        self.assertTrue(motivo)

    def test_una_excepcion_o_un_motor_que_falta(self):
        figura = '<figure class="diagrama d-gen d-motor" id="f"></figure>'
        for pagina, dice in ((f'{figura}<script>throw new Error("roto")</script>', 'error de JavaScript en la página: .*roto'),
                             (figura, 'la figura «f»: la página no lleva el motor')):
            with self.subTest(dice), self.assertRaisesRegex(cd.FiguraSinDibujar, dice):
                cd.escribir_dibujada(pagina, self.d / 'p.html')
        self.assertEqual(list(self.d.iterdir()), [])

    def test_una_pagina_que_no_acaba(self):
        with mock.patch.object(cd, 'PLAZO_DIBUJO', 1), self.assertRaisesRegex(cd.FiguraSinDibujar, 'no ha terminado de dibujarse'):
            cd.escribir_dibujada('<figure class="d-motor"></figure><script>const t = Date.now(); while (Date.now() - t < 4000);</script>', self.d / 'p.html')
        self.sin_restos()


@unittest.skipUnless(hay_navegador(), 'sin Playwright o sin navegador')
class LaQueSeDibujaSale(Caso):
    def test_un_aviso_no_detiene(self):
        s16 = CASOS / 's16.diagrama'                                                  # no cabe en horizontal
        codigo, dice, html = self.generar(s16.read_text(encoding='utf-8'), '--sin-comprobar')
        self.assertEqual(codigo, 0)
        self.assertIn('· figura «caso»: sin horizontal: ', dice)
        self.assertIn('d-motor', html)
        codigo, dice, html = self.documento('Texto.', s16)
        self.assertEqual(codigo, 0, dice)
        self.assertIn('Aviso: figura «s16»: sin horizontal: ', dice)
        self.assertIn('id="s16"', html)
        self.sin_restos()

    def test_una_sola_apertura_con_varias_figuras(self):
        figuras = '\n\n'.join(dr.dibujar(EJEMPLOS / f'{x}.diagrama') for x in ('estados', 'proceso', 'piezas'))
        _, css, js = esquemas.recursos()
        pagina = (f'<!doctype html><meta charset="utf-8">{figuras}<script>{(SKILLS / "diagramas/assets/motor.js").read_text(encoding="utf-8")}</script>'
                  f'{esquemas.bloque_html(EJEMPLOS / "red.diagrama", "esq-red")[0]}<script>{js}</script>')
        comp, veces = dr.comprobador(), []
        abre = comp.navegador
        with mock.patch.object(comp, 'navegador', lambda pw: veces.append(1) or abre(pw)):
            dr.escribir(pagina, self.d / 'p.html')
        self.assertEqual(len(veces), 1)
        self.assertEqual((self.d / 'p.html').read_text(encoding='utf-8'), pagina)

    def test_la_pagina_suelta_se_dibuja_y_se_comprueba_en_la_misma_apertura(self):
        veces, abre = [], cd.navegador
        with mock.patch.object(cd, 'navegador', lambda pw: veces.append(1) or abre(pw)):
            codigo, dice, _ = self.generar((EJEMPLOS / 'estados.diagrama').read_text(encoding='utf-8'), '--capturas', str(self.d / 'c'))
        self.assertEqual((codigo, len(veces)), (0, 1), dice)
        self.assertIn('Sin errores.', dice)
        self.assertTrue((self.d / 'c' / 'caso-375-claro-1.png').is_file())            # con el nombre de la página, no del temporal


class SinNavegador(Caso):
    def test_se_genera_y_se_avisa(self):
        for nombre, quita in (('sin Playwright', mock.patch.dict(sys.modules, {'playwright.sync_api': None})),
                              ('sin navegador', mock.patch.object(cd, 'navegador', side_effect=cd.SinNavegador('No hay navegador')))):
            with self.subTest(nombre), quita:
                for opciones in ((), ('--sin-comprobar',)):
                    codigo, dice, html = self.generar((EJEMPLOS / 'proceso.diagrama').read_text(encoding='utf-8'), *opciones)
                    self.assertEqual(codigo, 0, dice)
                    self.assertIn('SIN COMPROBAR', dice)
                    self.assertNotIn('no ha dibujado', dice)
                    self.assertIn('d-motor', html)
        self.sin_restos()

    def test_un_documento_sin_figuras_no_abre_el_navegador(self):
        comp, err = dr.comprobador(), io.StringIO()
        with mock.patch.object(comp, 'playwright', side_effect=AssertionError('no tenía que abrirlo')), contextlib.redirect_stderr(err):
            dr.escribir('<!doctype html><p>figure.d-motor y data-esquema, solo nombrados</p>', self.d / 'p.html')
        self.assertTrue((self.d / 'p.html').is_file())
        self.assertEqual(err.getvalue(), '')


if __name__ == '__main__':
    unittest.main()
