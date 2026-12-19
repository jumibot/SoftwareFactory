"""Los diagramas que el repositorio guarda como datos pasan la comprobación de diagramas (tarea 570).

    python -I -X utf8 -m pytest -q plugins/sf/tests/test_diagramas_del_repositorio.py

«catalogo» (fijar_estilo), «estilo-hoy» y «flujo-audio-lupdub» (informes) se generan y se miden a 375 y a 1440, en claro y en oscuro, sin errores.
Sus copias en tests/diagramas/motor, las de las huellas del motor, son iguales a su original. «piloto-sin-propuesta» no se
dibuja a propósito: es el caso que pide el motivo de «no sabe dibujar la vertical» (test_diagramas.py, test_dibujo_al_generar.py).
"""
import sys
import tempfile
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
SKILLS = AQUI.parent / 'skills'
sys.path[:0] = [str(SKILLS / 'diagramas' / 'scripts')]
import comprobar_diagramas as cd  # noqa: E402
import generar_diagrama as gd  # noqa: E402

COPIAS = AQUI / 'diagramas' / 'motor'
DIAGRAMAS = {
    'catalogo': SKILLS / 'fijar_estilo' / 'assets' / 'catalogo' / 'catalogo.diagrama',
    'estilo-hoy': RAIZ / 'sf' / 'informes' / 'diagramas' / 'estilo-hoy.diagrama',
    'flujo-audio-lupdub': RAIZ / 'sf' / 'informes' / 'diagramas' / 'flujo-audio-lupdub.diagrama',
}


def hay_navegador() -> bool:
    try:
        with cd.playwright() as pw:
            cd.navegador(pw).close()
        return True
    except BaseException:  # noqa: BLE001 — sin Playwright o sin navegador, se salta
        return False


class DiagramasDelRepositorio(unittest.TestCase):
    def test_las_copias_de_prueba_son_iguales_a_su_original(self):
        for nombre, ruta in DIAGRAMAS.items():
            with self.subTest(nombre):
                self.assertEqual((COPIAS / f'{nombre}.diagrama').read_text(encoding='utf-8'), ruta.read_text(encoding='utf-8'))

    @unittest.skipUnless(hay_navegador(), 'sin navegador')
    def test_pasan_la_comprobacion_a_375_y_a_1440_en_claro_y_en_oscuro(self):
        for nombre, datos in DIAGRAMAS.items():
            with self.subTest(nombre), tempfile.TemporaryDirectory() as d:
                ruta = Path(d) / f'{nombre}.html'
                self.assertEqual(gd.main([str(datos), '-o', str(ruta), '--sin-comprobar']), 0)
                medidas = cd.comprobar(ruta, [375, 1440], 6.5, ('claro', 'oscuro'))
                self.assertEqual(len(medidas), 4)
                for m in medidas:
                    self.assertTrue(m['figuras'])
                    self.assertEqual([(f['nombre'], f['errores']) for f in m['figuras'] if f['errores']], [], (nombre, m['ancho']))
                    self.assertEqual(m['js'], [])


if __name__ == '__main__':
    unittest.main()
