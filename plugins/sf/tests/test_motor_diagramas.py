"""El motor de los diagramas en la página (skill diagramas, assets/motor.js; tarea 550, decisiones 582 a 584).

Todos los tipos (arquitectura, piezas, estados, proceso, secuencia y fases): Python valida la descripción e incrusta su modelo; el motor JS coloca, traza y
dibuja la figura al cargar la página. Equivalencia: para cada .diagrama de tests/diagramas/motor (los del repositorio al
pasar cada tipo al motor y otros que recorren sus casos: carpetas abiertas y cerradas, zonas de dentro, flechas a una
zona, decisiones, lo de fuera, carriles, chips, notas, cauces, puntos clave, recorrido, opciones y los que no caben), la
figura del motor es, carácter a carácter, la que dibujaba generar_diagrama.py: referencias.json guarda su sha256 (o el
error), fijado cuando las dos coincidían (Python, con su camino de antes, frente al motor). Si un cambio del motor o del
modelo la cambia a propósito, se revisa la figura nueva y se actualiza con --actualizar.

    python -I -X utf8 -m pytest -q plugins/sf/tests/test_motor_diagramas.py
    python -I -X utf8 plugins/sf/tests/test_motor_diagramas.py --actualizar
"""
import contextlib
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SKILL = AQUI.parent / 'skills' / 'diagramas'
sys.path.insert(0, str(SKILL / 'scripts'))
import generar_diagrama as gd  # noqa: E402

CASOS = AQUI / 'diagramas' / 'motor'
REFERENCIAS = CASOS / 'referencias.json'
ARNES = AQUI / 'motor_diagramas.js'
MOTOR = SKILL / 'assets' / 'motor.js'
NODE = shutil.which('node')


def modelo(ruta: Path) -> dict:
    with contextlib.redirect_stderr(io.StringIO()):
        m = gd.modelo(gd.leer(ruta.read_text(encoding='utf-8')))
        m['id'] = re.sub(r'[^a-z0-9]+', '-', ruta.stem.lower()).strip('-') or 'd'
        gd.concepto(m, ruta.parent)
    return m


def motor(casos: list) -> list:
    """La figura (o el error) del motor JS para cada {modelo, tema}, con el arnés de Node."""
    with tempfile.TemporaryDirectory() as d:
        ent, sal = Path(d) / 'entrada.json', Path(d) / 'salida.json'
        ent.write_text(json.dumps(casos, ensure_ascii=False), encoding='utf-8')
        subprocess.run([NODE, str(ARNES), str(ent), str(sal)], check=True, timeout=600)
        return json.loads(sal.read_text(encoding='utf-8'))


def resultado(r: dict) -> dict:
    if 'html' in r:
        return {'sha256': hashlib.sha256(r['html'].encode('utf-8')).hexdigest(), 'largo': len(r['html'])}
    return {'error': r['error']}


@unittest.skipUnless(NODE, 'sin Node')
class Equivalencia(unittest.TestCase):
    def test_la_figura_del_motor_es_la_de_python(self):
        refs = json.loads(REFERENCIAS.read_text(encoding='utf-8'))
        rutas = sorted(CASOS.glob('*.diagrama'))
        self.assertEqual(sorted(refs), [p.name for p in rutas])
        res = motor([{'modelo': gd.modelo_json(modelo(p)), 'tema': ''} for p in rutas])
        for p, r in zip(rutas, res):
            with self.subTest(p.name):
                self.assertEqual(resultado(r), refs[p.name])

    def test_el_tema_y_el_id_los_pone_el_contenedor(self):
        m = modelo(CASOS / 'arquitectura.diagrama')
        html = motor([{'modelo': gd.modelo_json(m), 'tema': 'tinta'}])[0]['html']
        self.assertTrue(html.startswith('<figure class="diagrama d-gen '))
        self.assertIn('id="arquitectura"', html)
        self.assertIn('data-d-tema="tinta"', html)


class SinCruzarCajas(unittest.TestCase):
    """Una flecha entre una caja de al lado y la de otra fila tiene sitio para girar entre las dos (tarea 576)."""

    @unittest.skipUnless(NODE, 'sin Node')
    def test_la_flecha_de_una_caja_de_al_lado_no_cruza_la_de_en_medio(self):
        html = motor([{'modelo': gd.modelo_json(modelo(CASOS / 'e28.diagrama')), 'tema': ''}])[0]['html']
        svgs = [s for s in html.split('<svg ')[1:] if 'data-de="n6" data-a="n7"' in s]
        self.assertTrue(svgs)
        for s in svgs:
            caja = re.search(r'<g data-nodo="n5".*?<rect class="d-caja[^>]*>', s, re.S).group(0)
            x, y, w, h = (float(re.search(rf' {k}="([\d.]+)"', caja).group(1)) for k in ('x', 'y', 'width', 'height'))
            d = re.search(r'<path class="d-fl[^>]*data-de="n6" data-a="n7"[^>]*>', s).group(0)
            p = [tuple(map(float, q.split(','))) for q in re.findall(r'[\d.]+,[\d.]+', re.search(r'data-da="([^"]+)"', d).group(1))]
            for a, b in zip(p, p[1:]):
                self.assertFalse(min(a[0], b[0]) < x + w - 1.5 and max(a[0], b[0]) > x + 1.5 and min(a[1], b[1]) < y + h - 1.5 and max(a[1], b[1]) > y + 1.5, (a, b, caja))


@unittest.skipUnless(NODE, 'sin Node')
class CajaSuelta(unittest.TestCase):
    """Una caja sin zona va al lado de la caja con la que se une, a su altura y fuera de toda carpeta (tarea 491)."""
    BASE = ('tipo: arquitectura\nnodos:\n  a: Navegador | pide\n  b: Servidor | atiende\n  c: Cola | guarda\n  d: Trabajador | procesa\n{}'
            'zonas:\n  z1: CLIENTE | a\n  z2: SERVICIO | b, c, d\nflechas:\n  a > b: PIDE\n  b > c: ENCOLA\n  c > d: LEE\n{}')
    S, T = '  s: Copia | en disco\n', '  t: Registro | de errores\n'

    def figuras(self, texto):
        """{'v' o 'h': [(cajas, carpetas, etiquetas)…]}, una por variante: redondeada y croqueta, desplegadas y luego plegadas."""
        html = motor([{'modelo': gd.modelo_json(dict(gd.modelo(gd.leer(texto)), id='p')), 'tema': ''}])[0]['html']
        num = lambda t: tuple(float(re.search(rf' {k}="([-\d.]+)"', t).group(1)) for k in ('x', 'y', 'width', 'height'))
        out = {'v': [], 'h': []}
        for s in html.split('<svg ')[1:]:
            if 'class="d-nodo' not in s:
                continue
            cajas = {n: num(r) for n, r in re.findall(r'<g data-nodo="(\w+)".*?(<rect class="d-caja[^>]*>)', s, re.S)}
            out['v' if 'class="vertical' in s.split('>')[0] else 'h'].append(
                (cajas, [num(r) for r in re.findall(r'<rect class="d-zona"[^>]*>', s)],
                 {(a, b): num(r) for a, b, r in re.findall(r'<g class="d-et" data-de="(\w+)" data-a="(\w+)">(<rect[^>]*>)', s)}))
        return out

    def al_lado(self, figura, suelta, ancla, lado=None):
        cajas, zonas, etiquetas = figura
        s, o = cajas[suelta], cajas[ancla]
        self.assertAlmostEqual(s[1] + s[3] / 2, o[1] + o[3] / 2, delta=1)
        self.assertTrue(s[0] >= o[0] + o[2] or s[0] + s[2] <= o[0])
        for x, y, w, h in zonas:
            self.assertFalse(s[0] < x + w and s[0] + s[2] > x and s[1] < y + h and s[1] + s[3] > y, 'dentro de una carpeta')
        for k, e in etiquetas.items():          # la etiqueta, sin pisar ninguna caja
            for c in cajas.values():
                self.assertFalse(e[0] < c[0] + c[2] and e[0] + e[2] > c[0] and e[1] < c[1] + c[3] and e[1] + e[3] > c[1], k)

    def test_junto_a_su_vecina_en_las_dos_orientaciones(self):
        for ancla in 'bcd':
            f = self.figuras(self.BASE.format(self.S, f'  {ancla} > s: GUARDA\n'))
            self.assertEqual((len(f['v']), len(f['h'])), (4, 4))
            for x in f['v'] + f['h']:
                with self.subTest(ancla):
                    self.al_lado(x, 's', ancla)

    def test_el_recorrido_de_una_peticion_con_el_documento_fuera(self):
        f = self.figuras((CASOS / 'suelta-junto.diagrama').read_text(encoding='utf-8'))
        self.assertEqual((len(f['v']), len(f['h'])), (4, 4))          # vuelve a caber en horizontal
        # en croqueta, la vertical de 400 no deja sitio a las etiquetas: ahí se queda al final
        for x in f['v'][::2] + f['h']:
            self.al_lado(x, 'doc', 'proxy')

    def test_dos_sueltas_de_la_misma_caja_y_una_de_dos_cajas(self):
        f = self.figuras(self.BASE.format(self.S + self.T, '  b > s: GUARDA\n  b > t: ANOTA\n'))
        for cajas, _, _ in f['v'] + f['h']:
            alturas = {n: c[1] + c[3] / 2 for n, c in cajas.items()}
            self.assertLess(min(abs(alturas[n] - alturas['b']) for n in 'st'), 1)
            self.assertLess(max(alturas['s'], alturas['t']), alturas['d'] + 1)       # ninguna, al final
        for x in self.figuras(self.BASE.format(self.S, '  b > s: GUARDA\n  d > s: LIMPIA\n'))['v']:
            self.al_lado(x, 's', 'b')

    def test_la_que_no_cabe_o_no_se_une_con_nada_va_al_final(self):
        for nodo, flecha in (('  s: Almacén de copias de seguridad | en el disco del otro ordenador de la casa\n', '  b > s: SINCRONIZA TODO\n'), (self.S, '')):
            for cajas, _, _ in self.figuras(self.BASE.format(nodo, flecha))['v']:
                self.assertGreater(cajas['s'][1], max(cajas[n][1] for n in 'abcd'))


class PlegadoDePartida(unittest.TestCase):
    """Con qué empieza una figura (decisión 597): las cajas, plegadas; las carpetas con un solo elemento, también; las demás,
    abiertas; y el autor lo cambia por carpeta o en toda la figura."""
    BASE = ('tipo: proceso\nnodos:\n  a: Uno\n  b: Dos\n  c: Tres\n  d: Cuatro\n  e: Cinco\nzonas:\n  x: EQUIS | a, b | Hace algo{}\n'
            '  y: Y GRIEGA | c | Hace otra cosa{}\n  z: ZETA | d, e | Y otra\nflechas:\n  a > b\n  b > c\n  c > d\n  d > e\n')

    def test_la_regla_y_lo_que_cambia_el_autor(self):
        for extra, x, y, abiertas in (('', '', '', [0, 2]), ('', ' | plegada', '', [2]), ('', '', ' | desplegada', [0, 1, 2]),
                                      ('opciones: abiertos\n', '', '', [0, 1, 2]), ('opciones: cerrados\n', '', '', [])):
            with self.subTest(extra=extra, x=x, y=y):
                m = gd.modelo(gd.leer(extra + self.BASE.format(x, y)))
                self.assertEqual(m['abiertas'], abiertas)
                self.assertEqual(m['opciones']['cajas'], 'plegadas')
                self.assertEqual(m['zona_desc']['EQUIS'], 'Hace algo')       # la marca no es su descripción
                if NODE:
                    html = motor([{'modelo': gd.modelo_json(dict(m, id='p')), 'tema': ''}])[0]['html']
                    ini = 'cerrado' if not abiertas else 'todo' if len(abiertas) == 3 else 'b' + '-'.join(map(str, abiertas))
                    self.assertIn(f'data-vista-inicial="{ini}"', html)
                    self.assertRegex(html, f'class="d-vista" data-vista="{ini}">')

    def test_un_objetivo_vacio_no_se_genera(self):
        for k in ('objetivo', 'concepto', 'puntos-clave'):
            with self.subTest(k), self.assertRaisesRegex(gd.Error, f'«{k}:» sin escribir'):
                gd.modelo(gd.leer(f'{k}:\n' + self.BASE.format('', '')))


class Contenedor(unittest.TestCase):
    """Python no dibuja: incrusta el modelo validado en el contenedor de su figura."""

    def test_el_contenedor_lleva_el_modelo_validado(self):
        m = modelo(CASOS / 'arquitectura.diagrama')
        html = gd.contenedor(m, 'tinta')
        no = ''.join(f' d-no-{k}' for k, v in gd.CASILLAS.items() if not v)       # las apagadas por defecto
        self.assertTrue(html.startswith(f'<figure class="diagrama d-gen d-motor{no}" id="arquitectura" data-d-tema="tinta">'))
        self.assertNotIn('<svg', html)
        datos = re.search(r'<script type="application/json" class="d-modelo">(.*?)</script>', html).group(1)
        self.assertEqual(json.loads(datos), gd.modelo_json(m))
        self.assertNotIn('</', datos)
        # las casillas apagadas, en las clases: el documento puede cambiarlas antes de dibujar (aplicar_diagramas)
        m['opciones']['tarjeta'] = False
        self.assertIn('class="diagrama d-gen d-motor d-no-tarjeta d-no-', gd.contenedor(m))

    def test_una_secuencia_no_tiene_inicio(self):
        with self.assertRaisesRegex(gd.Error, 'línea 5: una secuencia no tiene «inicio»'):
            gd.modelo(gd.leer('tipo: secuencia\nactores:\n  a: Panel\nmensajes:\n  inicio > a: PIDE\n'))

    def test_la_pagina_carga_el_motor_antes_que_diagramas_js(self):
        m = modelo(CASOS / 'piezas.diagrama')
        html = gd.pagina(m, 'tinta')
        self.assertLess(html.index('window.sfMotor') if 'window.sfMotor' in html else html.index('raiz.sfMotor'),
                        html.index("window.sfDiagramas = window.sfDiagramas"))
        self.assertNotIn('</script', MOTOR.read_text(encoding='utf-8'))      # se incrusta en línea

    def test_un_error_de_la_descripcion_sale_al_generar(self):
        with tempfile.TemporaryDirectory() as d:
            datos = Path(d) / 'mal.diagrama'
            datos.write_text('tipo: arquitectura\nnodos:\n  a: Uno\nflechas:\n  a > b: X\n', encoding='utf-8')
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(gd.main([str(datos), '--sin-comprobar']), 2)
            self.assertIn('«b» no es ningún nodo ni ninguna zona', err.getvalue())
            self.assertFalse(datos.with_suffix('.html').exists())


class SinErroresEnElNavegador(unittest.TestCase):
    """Al lector, nada: ni mensajes en la consola ni avisos en la figura. Lo que pase lo dice comprobar_diagramas.py."""

    def test_el_motor_no_escribe_en_la_consola(self):
        js = MOTOR.read_text(encoding='utf-8')
        self.assertNotIn('console', js)
        self.assertNotIn('d-aviso-motor', js)

    def medir(self, datos: str):
        try:
            from playwright.sync_api import sync_playwright  # noqa: F401
        except ImportError:
            self.skipTest('sin Playwright')
        import comprobar_diagramas as cd
        m = gd.modelo(gd.leer(datos))
        m['id'] = 'caso'
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / 'caso.html'
            ruta.write_text(gd.pagina(m, 'tinta'), encoding='utf-8')
            with sync_playwright() as pw:
                nav = cd.navegador(pw)
                pagina = nav.new_page()
                consola = []
                pagina.on('console', lambda c: consola.append(c.text))
                pagina.on('pageerror', lambda e: consola.append(str(e)))
                pagina.goto(ruta.as_uri())
                visible = pagina.evaluate("document.querySelector('figure').getBoundingClientRect().height > 0")
                nav.close()
            medidas = cd.comprobar(ruta, [375, 1440], 6.5)
            with contextlib.redirect_stdout(io.StringIO()) as sal:
                codigo = cd.informe(medidas)
        self.assertEqual(consola, [])
        return visible, codigo, sal.getvalue()

    def test_la_figura_sin_dibujar_es_un_error_con_su_motivo(self):
        refs = json.loads(REFERENCIAS.read_text(encoding='utf-8'))
        caso, ref = next((k, v) for k, v in refs.items() if 'error' in v)
        visible, codigo, sal = self.medir((CASOS / caso).read_text(encoding='utf-8'))
        self.assertFalse(visible)                # el lector no ve ni el error ni un marco vacío
        self.assertEqual(codigo, 1)
        self.assertIn(f"✕ el motor no ha dibujado la figura «caso»: {ref['error']}", sal)

    def test_lo_que_no_cabe_en_horizontal_es_un_aviso(self):
        visible, codigo, sal = self.medir((CASOS / 's16.diagrama').read_text(encoding='utf-8'))
        self.assertTrue(visible)
        self.assertEqual(codigo, 0)
        # una línea por variante que no cabe, una vez (no por ancho ni por modo)
        self.assertEqual(sal.count('· figura «caso»: sin horizontal: no cabe en horizontal'), 1)
        self.assertEqual(sal.count('sin horizontal: '), 4)



def actualizar() -> None:
    rutas = sorted(CASOS.glob('*.diagrama'))
    res = motor([{'modelo': gd.modelo_json(modelo(p)), 'tema': ''} for p in rutas])
    REFERENCIAS.write_text(json.dumps({p.name: resultado(r) for p, r in zip(rutas, res)}, ensure_ascii=False, indent=1) + '\n',
                           encoding='utf-8')
    print(f'{len(rutas)} referencias en {REFERENCIAS}')


if __name__ == '__main__':
    if '--actualizar' in sys.argv:
        actualizar()
    else:
        unittest.main()
