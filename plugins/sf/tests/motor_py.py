"""El motor de los diagramas (assets/motor.js) para las pruebas: pide un dibujo a Node (motor_lienzo.js) y lo devuelve en
objetos de Python (cajas, caminos, etiquetas, carpetas, medidas…). No dibuja nada: todo lo calcula el motor.

Cada función recibe el modelo de generar_diagrama.modelo(), con su id; las claves que empiezan por «_» («_ancho_v», «_x_h»…)
son los ajustes que el motor pone en cada vista."""
import atexit
import json
import shutil
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace

import generar_diagrama as gd

NODE = shutil.which('node')
ANCHO_VA = 760            # la vertical ancha
_proceso = None


class R:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.r, self.b, self.cx, self.cy = x + w, y + h, x + w / 2, y + h / 2

    def corta(self, o):
        return self.x < o.r and o.x < self.r and self.y < o.b and o.y < self.b

    def lista(self):
        return [self.x, self.y, self.w, self.h]

    def __repr__(self):
        return f'R({self.x:g}, {self.y:g}, {self.w:g}, {self.h:g})'


def seg_rect(a, b):
    """El rectángulo, sin grosor, de un tramo recto."""
    return R(min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]), abs(a[1] - b[1]))


def largo(p):
    return sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(p, p[1:]))


def pide(orden, **datos):
    global _proceso
    if not NODE:
        raise unittest.SkipTest('sin Node')
    if _proceso is None or _proceso.poll() is not None:
        _proceso = subprocess.Popen([NODE, str(Path(__file__).with_name('motor_lienzo.js'))], stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, text=True, encoding='utf-8')
        atexit.register(_proceso.kill)
    _proceso.stdin.write(json.dumps(dict(datos, orden=orden), ensure_ascii=False) + '\n')
    _proceso.stdin.flush()
    r = json.loads(_proceso.stdout.readline())
    if 'ok' in r:
        return r['ok']
    raise (AssertionError if r['ajeno'] else gd.Error)(r['error'])


def _m(m):
    return {'modelo': gd.modelo_json(m), 'extra': {k: v for k, v in m.items() if k.startswith('_')}}


def _clases(x):
    return dict(x, clases=set(x['clases']))


class Lienzo:
    def __init__(self, d):
        self.id, self.H, self.W, self.scroll, self.extra, self.X0 = (d[k] for k in ('id', 'H', 'W', 'scroll', 'extra', 'X0'))
        self.cajas = {n: R(*r) for n, r in d['cajas'].items()}
        self.marcos = {n: R(*r) for n, r in d['marcos'].items()}
        self.zonas_rc = [R(*r) for r in d['zonas_rc']]
        self.radio, self.pestanas, self.centradas, self.capa_zonas = d['radio'], d['pestanas'], set(d['centradas']), d['capa_zonas']
        self.flechas, self.etiquetas, self.nodos_de, self.nodos_svg = d['flechas_svg'], d['etiquetas'], d['nodos_de'], d['nodos_svg']
        fl = [_clases(f) for f in d['flechas']]
        self.caminos = [(fl[i], [tuple(q) for q in p]) for i, p in d['caminos']]
        self.rotulos = [(fl[i], R(*r)) for i, r in d['rotulos']]
        self.nodos = {n['id']: _clases(n) for n in d['nodos']}
        self.medidas, self.svg = d['medidas'], d['svg']
        self._zid = d['zid_de']

    def zid(self, nombre):
        return self._zid.get(nombre, nombre)


def preparar(m):
    """El modelo con lo que deduce el motor: el orden, las carpetas, las flechas a una zona, los cauces, el recorrido."""
    d = pide('preparar', **_m(m))
    d['nodos'] = {n['id']: _clases(n) for n in d['nodos']}
    d['flechas'] = [_clases(f) for f in d['flechas']]
    return d


def dibujar(m, o, cajas='desplegadas', forma='redondeada'):
    return Lienzo(pide('dibujar', o=o, cajas=cajas, forma=forma, **_m(m)))


def esqueleto(m, o, cajas='plegadas', forma='redondeada', abiertas=()):
    return Lienzo(pide('esqueleto', o=o, cajas=cajas, forma=forma, abiertas=list(abiertas), **_m(m)))


def verificar(L, quita=None, cajas=None, caminos=None):
    """Lo que mira el motor después de dibujar. Con quita (un nodo o «flecha», la primera), cajas o caminos ({posición en
    L.caminos: puntos}), sobre el dibujo estropeado así."""
    pide('verificar', id=L.id, quita=quita, cajas={n: r.lista() for n, r in (cajas or {}).items()}, caminos=list((caminos or {}).items()))


def vistas(m):
    return [(nombre, tuple(ab)) for nombre, ab in pide('vistas', **_m(m))]


def por_niveles(m):
    return pide('porNiveles', **_m(m))


def carpetas(m):
    """El grafo de las carpetas: sus nodos, su orden, sus carriles ({(de, a): flechas}) y la capa de cada una."""
    d = pide('carpetas', **_m(m))
    return SimpleNamespace(nodos=d['nodos'], orden=d['orden'], carriles={tuple(k): fs for k, fs in d['carriles']}, capas=d['capas'])


def avisos(m):
    return pide('avisos', **_m(m))


def ramas_laterales(m):
    return pide('ramasLaterales', **_m(m))


def ramas_finales(m):
    return pide('ramasFinales', **_m(m))


def fuera_del_camino(m):
    return pide('fueraDelCamino', **_m(m))


def pasos_secuencia(m):
    return [tuple(x) for x in pide('pasosSecuencia', **_m(m))]


def requiebros(cajas, zonas, flechas):
    return pide('requiebros', cajas={n: r.lista() for n, r in cajas.items()}, zonas=[z.lista() for z in zonas], flechas=flechas)


def a_lo_largo(camino, caja):
    return pide('aLoLargo', camino=camino, caja=caja.lista())
