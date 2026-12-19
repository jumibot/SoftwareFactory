"""Los carriles con ficha, la impresión en A4 de una figura alta y las etiquetas junto a su decisión (tarea 492).

    python -I -X utf8 -m pytest -q plugins/sf/tests/test_diagramas_al_dia.py
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / 'skills' / 'diagramas' / 'scripts'))
import comprobar_diagramas as cd  # noqa: E402
import generar_diagrama as gd  # noqa: E402

CARPETAS = """tipo: proceso
titulo: Dos carpetas
nodos:
  a: Pedir la pieza | x
  b: Pedir el plano | x
  c: Montar la pieza | x
  d: Leer el plano | x
flechas:
  inicio > a
  a > b
  a > c: PIEZA
  b > d: PLANO
  c > d
zonas:
  uno: UNO | a, b | Pide lo que falta | plegada
  dos: DOS | c, d | Monta lo pedido | plegada
carriles:
  uno > dos: LO PEDIDO
fichas:
  a: Pide la pieza.
"""
PASOS = 22
ALTA = ('tipo: proceso\ntitulo: Muy alta\nopciones: completo\nnodos:\n' + ''.join(f'  p{i}: Hacer el paso {i} | con su detalle\n' for i in range(PASOS))
        + 'flechas:\n  inicio > p0\n' + ''.join(f'  p{i} > p{i + 1}: SIGUE\n' for i in range(PASOS - 1)))
def alta(pasos, titulo=True, notas=False):
    return (('tipo: proceso\n' + ('titulo: Muy alta\n' if titulo else '') + 'descripcion: Con su subtítulo\nopciones: completo\nnodos:\n')
            + ''.join(f'  p{i}: Hacer el paso {i} | con su detalle\n' for i in range(pasos))
            + 'flechas:\n  inicio > p0\n' + ''.join(f'  p{i} > p{i + 1}: SIGUE\n' for i in range(pasos - 1))
            + ('notas:\n  DESDE EL PASO 1: vuelve al paso 0\n  DESDE EL PASO 2: vuelve al paso 1\n' if notas else ''))
DECISION = """tipo: proceso
titulo: Una salida larga
nodos:
  a: ¿Ya pasó igual? | mira | dec
  b: Ejecutar los tests | todos
  c: Contar el resultado | queda en el log
flechas:
  inicio > a
  a > b: CAMBIÓ
  a > c: IGUAL
  b > c: RESULTADOS
"""
# Cada trozo, a qué altura corta y si el corte pasa por una caja
TROZOS = r"""() => { const f = document.querySelector('figure'), ts = [...f.querySelectorAll('.d-trozo svg')].filter(s => s.getBoundingClientRect().width);
  return { partes: ts.length, altos: ts.map(s => s.getBoundingClientRect().height), entera: [...f.querySelectorAll('svg.d-partida')].some(s => s.getBoundingClientRect().width),
    cortadas: ts.slice(1).flatMap(s => { const y = s.viewBox.baseVal.y; return [...s.querySelectorAll('rect.d-caja')].filter(r => +r.getAttribute('y') < y && +r.getAttribute('y') + +r.getAttribute('height') > y); }).length,
    cajas: new Set(ts.flatMap(s => { const v = s.viewBox.baseVal; return [...s.querySelectorAll('[data-nodo]')].filter(g => { const y = +g.querySelector('rect.d-caja').getAttribute('y'); return y >= v.y && y < v.y + v.height; }).map(g => g.dataset.nodo); })).size }; }"""


class Datos(unittest.TestCase):
    def test_una_seccion_repetida_es_un_error(self):
        with self.assertRaisesRegex(gd.Error, '«flechas:» ya está más arriba'):
            gd.leer(DECISION + 'flechas:\n  a > b\n')

    def test_actores_puede_ser_lista_y_seccion(self):
        self.assertEqual(len(gd.leer('actores: a, b\nactores:\n  a: A\n  b: B\n')['actores']), 2)


class EnLaPagina(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.pw = cd.playwright()
            cls.nav = cd.navegador(cls.pw.__enter__())
        except BaseException as e:  # noqa: BLE001 — sin Playwright o sin navegador, se salta
            raise unittest.SkipTest(str(e))
        cls.dir = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.nav.close()
        cls.pw.__exit__(None, None, None)
        cls.dir.cleanup()

    def pagina(self, datos, ancho=1000):
        ruta = Path(self.dir.name) / 'd.diagrama'
        ruta.write_text(datos, encoding='utf-8')
        sal = ruta.with_suffix('.html')
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', gd.__file__, str(ruta), '-o', str(sal), '--sin-comprobar'],
                           capture_output=True, text=True, encoding='utf-8', timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        p = self.nav.new_page(viewport={'width': ancho, 'height': 900})
        self.addCleanup(p.close)
        p.goto(sal.as_uri())
        return p

    def test_el_carril_de_varios_flujos_dice_cuales_son(self):
        p = self.pagina(CARPETAS)
        et = p.locator('.d-et-carril:visible').first
        self.assertGreaterEqual(et.bounding_box()['height'], 24)
        et.focus()
        p.keyboard.press('Enter')
        self.assertEqual(p.locator('.d-hud h4').inner_text(), 'UNO → DOS')
        self.assertEqual(p.locator('.d-hud li').all_inner_texts(),
                         ['Pedir la pieza → Montar la pieza: PIEZA', 'Pedir el plano → Leer el plano: PLANO'])
        self.assertEqual(et.get_attribute('aria-expanded'), 'true')
        p.keyboard.press('Escape')
        self.assertFalse(p.locator('.d-hud').is_visible())

    def test_una_figura_muy_alta_se_imprime_en_varias_paginas(self):
        p = self.pagina(ALTA, 680)
        p.emulate_media(media='print')
        p.evaluate("window.dispatchEvent(new Event('beforeprint'))")
        r = p.evaluate(TROZOS)
        self.assertGreater(r['partes'], 1)
        self.assertFalse(r['entera'])
        self.assertEqual(r['cortadas'], 0)
        self.assertEqual(r['cajas'], PASOS)
        self.assertLessEqual(max(r["altos"]), 961)
        p.evaluate("window.dispatchEvent(new Event('afterprint'))")
        self.assertEqual(p.locator('.d-partes, .d-partida, .d-en-partes').count(), 0)

    def test_cada_parte_llena_su_pagina_y_el_titulo_va_con_la_primera(self):
        # 2 y 3 partes, con y sin notas, con y sin título: cada parte (la primera con su cabecera, la última con el pie y las
        # notas) cabe en la hoja de 1001 px, la llena salvo una caja y su hueco, y ninguna corta una caja
        for pasos, titulo, notas in ((30, True, False), (30, False, True), (50, True, True), (50, False, False)):
            with self.subTest(pasos=pasos, titulo=titulo, notas=notas):
                p = self.pagina(alta(pasos, titulo, notas), 680)
                p.emulate_media(media='print')
                p.evaluate("window.dispatchEvent(new Event('beforeprint'))")
                r = p.evaluate("""() => { const f = document.querySelector('figure'), alt = e => e ? e.getBoundingClientRect().height : 0;
                  const ts = [...f.querySelectorAll('.d-trozo')].filter(t => t.getBoundingClientRect().width);
                  const n = f.querySelector('.d-notas-svg:not([style*="none"])');
                  return { antes: getComputedStyle(f).breakBefore, cab: alt(f.querySelector(':scope > .d-cabecera')), pie: alt(f.querySelector(':scope > .d-pie')),
                    notas: n && n.getBoundingClientRect().width ? alt(n) : 0, altos: ts.map(t => t.getBoundingClientRect().height),
                    cortadas: ts.slice(1).flatMap(t => { const s = t.querySelector('svg'), y = s.viewBox.baseVal.y; return [...s.querySelectorAll('rect.d-caja')].filter(r => +r.getAttribute('y') < y && +r.getAttribute('y') + +r.getAttribute('height') > y); }).length }; }""")
                self.assertEqual(r['antes'], 'page')
                self.assertGreater(len(r['altos']), 1)
                self.assertEqual(r['cortadas'], 0)
                ultimo = len(r['altos']) - 1
                for k, h in enumerate(r['altos']):
                    usado = h + (r['cab'] if k == 0 else 0) + (r['pie'] + r['notas'] if k == ultimo else 0)
                    self.assertLessEqual(usado, 1001, f'la parte {k + 1} no cabe en la hoja')
                    if k < ultimo:
                        self.assertGreaterEqual(usado, 1001 - 40 - 200, f'la parte {k + 1} deja la hoja a medias')
                p.evaluate("window.dispatchEvent(new Event('afterprint'))")

    def test_una_figura_que_cabe_se_imprime_entera(self):
        p = self.pagina(DECISION, 680)
        p.emulate_media(media='print')
        p.evaluate("window.dispatchEvent(new Event('beforeprint'))")
        self.assertEqual(p.locator('.d-partes').count(), 0)

    def test_la_etiqueta_de_una_salida_larga_va_cerca_de_su_decision(self):
        p = self.pagina((AQUI / 'diagramas' / 'motor' / 'comprobar-una-orden.diagrama').read_text(encoding='utf-8'))
        d, e = p.locator('[data-nodo="marca"]:visible').first.bounding_box(), p.locator('.d-et[data-de="marca"][data-a="resumen"]:visible').first.bounding_box()
        c = p.locator('[data-nodo="lanzar"]:visible').first.bounding_box()
        self.assertLess(e['y'], c['y'], 'antes de la caja siguiente')
        self.assertGreater(e['y'] + e['height'], d['y'])

    def test_la_marca_de_final_no_pisa_el_nombre_en_el_movil(self):
        p = self.pagina((AQUI / 'diagramas' / 'motor' / 'estilo-afinado.diagrama').read_text(encoding='utf-8'), 375)
        pisa = p.evaluate('''() => [...document.querySelectorAll('[data-nodo]')].filter(g => {
          const c = g.querySelector('.d-fin-a'), t = g.querySelector('.d-nn');
          if (!c || !t || !g.getClientRects().length) return false;
          const a = c.getBoundingClientRect(), b = t.getBoundingClientRect();
          return a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
        }).map(g => g.dataset.nodo)''')
        self.assertEqual(pisa, [])


if __name__ == '__main__':
    unittest.main()
