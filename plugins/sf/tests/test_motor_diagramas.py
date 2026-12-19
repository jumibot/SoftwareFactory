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
