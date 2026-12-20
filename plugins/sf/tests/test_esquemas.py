"""Pruebas de los esquemas de red, de infraestructura y de sistemas de información (skill diagramas, tarea 550).

- La descripción (scripts/esquemas.py): lo que valida y lo que deja en el JSON, sin coordenadas.
- El motor (assets/esquemas.js), en Node con un documento falso: la colocación (regiones, fronteras, zonas), el
  plegado de cualquier caja a su icono, la fusión de las flechas al plegar (« · ») y que nada quede encima de nada.
- Los detectores de comprobar_diagramas.py, con un navegador: los ejemplos pasan y cada fallo inyectado se detecta.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_esquemas.py"
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'diagramas'
EJEMPLOS = SKILL / 'assets' / 'ejemplos'
sys.path.insert(0, str(SKILL / 'scripts'))
sys.path.insert(1, str(Path(__file__).resolve().parent))
import esquemas  # noqa: E402
from por_caso import por_caso  # noqa: E402

ARNES = Path(__file__).resolve().parent / 'esquemas' / 'motor.js'
CASOS = Path(__file__).resolve().parent / 'esquemas'
# Las redes con regiones, segmentos o vista de flujo, con su colocación; los demás, por niveles (tarea 576).
REDES = ['red', 'red-topologica', 'red-flujo']
NIVELES = ['red-logica', 'infraestructura', 'sistemas', 'sistemas-caso']
EJ = REDES + NIVELES
RECORRIDOS, REPARTO = CASOS / 'recorridos.diagrama', CASOS / 'reparto.diagrama'
OBJ = '''objetivo: Que quien instala el servidor sepa por dónde sale a Internet y qué equipo lo une con fuera.
primero: El camino del servidor a Internet.
puntos-clave: Todo sale por el router. | y > r
fondo: Nada.
'''
FLUJOS = 'flujos:\n  f: Petición | De una pieza a otra\n'


def spec(texto):
    return esquemas.modelo(esquemas.leer(texto))


def breve(cuerpo, clave='a > b'):
    """Un esquema mínimo con sus objetivos y un flujo en todas sus flechas."""
    cab, _, fl = cuerpo.partition('flechas:\n')
    return cab + OBJ.replace('y > r', clave) + FLUJOS + 'flechas:\n' + ''.join(f'{x} | flujo=f\n' for x in fl.splitlines())


BASE = '''tipo: red
titulo: Prueba
''' + OBJ + FLUJOS + '''regiones:
  a: Fuera | contiene=x
  b: Dentro | 10.0.0.0/24 | contiene=y
nodos:
  x: Internet | icono=nubered
  r: Router | icono=enrutador | frontera=a/b
  y: Servidor | icono=servidor
flechas:
  y > r: :443 | principal | flujo=f
  r > x | flujo=f
'''


class Descripcion(unittest.TestCase):
    def test_los_27_iconos_en_cuatro_grupos(self):
        ico = esquemas.iconos()
        self.assertEqual(len(ico), 27)
        self.assertEqual({g for g, _ in ico.values()}, {'Equipos y red', 'Software y servicios', 'Datos', 'Personas y exterior'})
        self.assertEqual(ico['puerta'][1], 'NAT')  # decisión 569

    def test_sin_coordenadas(self):
        s, avisos = spec(BASE)
        self.assertEqual(avisos, [])
        for c in s['cajas']:
            self.assertFalse({'x', 'y', 'w', 'h', 'puntos'} & set(c), c)
        for f in s['flechas']:
            self.assertFalse({'puntos'} & set(f))

    def test_norma_de_las_etiquetas(self):
        s, _ = spec(BASE)
        b = next(c for c in s['cajas'] if c['id'] == 'b')
        self.assertEqual(b['rotulo'], 'DENTRO · 10.0.0.0/24')    # desplegada: mayúsculas con su dato
        self.assertEqual(b['plegado'], ['Dentro', '10.0.0.0/24'])  # plegada: el nombre y una línea con el dato

    def test_errores(self):
        casos = {
            'tipo: mapa\nnodos:\n  a: A | icono=red\n': 'tipo',
            'tipo: red\nvista: lateral\nnodos:\n  a: A | icono=red\n': 'vista',
            'tipo: red\nnodos:\n  a: A | icono=dragon\n': 'icono',
            'tipo: red\nnodos:\n  a: A | icono=red\n  a: B | icono=red\n': 'ya está usado',
            BASE.replace('frontera=a/b', 'frontera=b/a'): 'seguidas',
            BASE.replace('  b: Dentro | 10.0.0.0/24 | contiene=y', '  b: Dentro | contiene=y, r'): 'frontera',
            BASE.replace('  r > x', '  r > z'): 'no existe',
            BASE + 'zonas:\n  z: Z | contiene=y\n': 'en un solo sitio',
            'tipo: red\nvista: flujo\nregiones:\n  a: A\nnodos:\n  x: X | icono=red\n': 'no tiene regiones',
            'tipo: red\nnodos:\n  x: X | icono=red | reenvios=1 → 2\n': 'sin ser nat',
            'tipo: red\nzonas:\n  p: P | contiene=x\nnodos:\n  x: X | icono=red\n  e: E | icono=cortafuegos | sobre=x\n': 'zona',
        }
        for texto, trozo in casos.items():
            with self.subTest(trozo=trozo):
                with self.assertRaises(esquemas.Error) as e:
                    spec(texto)
                self.assertIn(trozo, str(e.exception))

    def test_avisos(self):
        _, av = spec(breve('tipo: sistemas\nnodos:\n  a: A | icono=api\n  b: B | icono=bd\nflechas:\n  a > b: 10.0.0.2:3306\n'))
        self.assertTrue(any('sin IP ni puertos' in a for a in av))
        _, av = spec(BASE.replace(':443', 'UNA ETIQUETA MUY LARGA'))
        self.assertTrue(any('pasa de 14' in a for a in av))
        _, av = spec(BASE.replace('Que quien instala el servidor sepa por dónde sale a Internet y qué equipo lo une con fuera.', 'Ver la red.'))
        self.assertTrue(any('objetivo genérico' in a for a in av))

    def test_sin_objetivos_o_con_uno_vacio_no_se_genera(self):
        for k in ('objetivo', 'primero', 'puntos-clave', 'fondo'):
            for cambio in ('', f'{k}:\n'):
                with self.subTest(k, cambio=cambio), self.assertRaises(esquemas.Error) as e:
                    spec(re.sub(rf'(?m)^{k}: .*\n', cambio, BASE))
                self.assertIn(f'«{k}:»', str(e.exception))
        with self.assertRaises(esquemas.Error) as e:
            spec(re.sub(r' \| flujo=f', '', BASE.replace(FLUJOS, '')))
        self.assertIn('«flujos:»', str(e.exception))

    def test_los_objetivos_y_los_flujos_se_comprueban_contra_el_dibujo(self):
        casos = {BASE.replace('| y > r', '| r > y'): 'no aparece', BASE.replace('router. | y > r', 'router.'): 'no dice dónde se ve',
                 BASE.replace('r > x | flujo=f', 'r > x'): 'no dice de qué flujo', BASE.replace('r > x | flujo=f', 'r > x | flujo=z'): 'no está en «flujos:»',
                 BASE.replace('flechas:', 'reparte: x\nflechas:'): 'no salen dos caminos', BASE.replace(FLUJOS, FLUJOS + '  g: Otro | de a a b\n'): 'ninguna flecha'}
        for texto, trozo in casos.items():
            with self.subTest(trozo), self.assertRaises(esquemas.Error) as e:
                spec(texto)
            self.assertIn(trozo, str(e.exception))

    def test_un_color_por_flujo_y_sus_pasos_numerados(self):
        s, av = esquemas.leer_archivo(REPARTO)
        self.assertEqual(av, [])
        self.assertEqual([(x['id'], x.get('color')) for x in s['flujos']], [('men', 'segundo'), ('mod', 'acento'), ('otro', None)])
        self.assertEqual([f.get('paso') for f in s['flechas']], ['1', '2', '3', '4', '5', '6', None, 'A', 'B', 'C', 'D', None, None, None, None])
        self.assertTrue(s['porNiveles'])
        self.assertFalse(esquemas.leer_archivo(EJEMPLOS / 'red.diagrama')[0]['porNiveles'])

    def test_alrededor_de_la_figura_solo_lo_que_pide_el_autor(self):
        s, _ = esquemas.leer_archivo(REPARTO)
        html = esquemas.figura_html(s, 'x')
        for k in ('antetitulo="oculto"', 'titulo="oculto"', 'desc="oculta"', 'pie="oculto"', 'ayuda="oculta"', 'cajas="plegadas"'):
            self.assertIn(f'data-d-{k}', html)
        self.assertNotIn('esq-botones', html)
        self.assertEqual(html.count('class="d-cauce"'), 3)        # la leyenda, uno por flujo
        t = REPARTO.read_text(encoding='utf-8')
        html = esquemas.figura_html(spec(t.replace('reparte: puerta', 'opciones: titulo, botones\npie: UN PIE\nreparte: puerta'))[0], 'x')
        self.assertIn('data-d-titulo="sans"', html)
        self.assertIn('data-d-pie="dos"', html)
        self.assertIn('esq-botones', html)

    def test_los_ejemplos_validan_sin_avisos(self):
        for n in EJ:
            with self.subTest(n):
                s, av = esquemas.leer_archivo(EJEMPLOS / f'{n}.diagrama')
                self.assertEqual(av, [])

    def test_el_generador_incrusta_y_no_dibuja(self):
        with tempfile.TemporaryDirectory() as d:
            salida = Path(d) / 'red.html'
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(SKILL / 'scripts' / 'generar_diagrama.py'),
                                str(EJEMPLOS / 'red.diagrama'), '-o', str(salida), '--sin-comprobar'], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stderr)
            html = salida.read_text(encoding='utf-8')
            self.assertEqual(html.count('class="esq-spec"'), 4)          # las cuatro vistas
            self.assertEqual(html.count('<button type="button" role="tab"'), 4)
            self.assertNotIn('<path', html.split('<main>')[1].split('<script>\n')[0])  # el SVG lo dibuja la página


@unittest.skipUnless(shutil.which('node'), 'sin Node')
class Motor(unittest.TestCase):
    """El motor único, en Node: lo mismo que la página ejecuta al cargar y al plegar."""

    @classmethod
    def setUpClass(cls):
        cls.r = {}
        for n in EJ:
            s, _ = esquemas.leer_archivo(EJEMPLOS / f'{n}.diagrama')
            cls.r[n] = cls.motor(dict(s, id=n))
        cls.redes = {n: cls.r[n] for n in REDES}

    @staticmethod
    def motor(s):
        p = subprocess.run(['node', str(ARNES)], input=json.dumps(s), capture_output=True, text=True, encoding='utf-8')
        if p.returncode:
            raise AssertionError(p.stderr)
        return json.loads(p.stdout)

    def test_todo_colocado_dentro_del_ancho(self):
        for n, r in self.redes.items():
            for c in r['colocadas']:
                with self.subTest(n=n, id=c['id']):
                    self.assertIsNotNone(c['x'])
                    self.assertGreaterEqual(c['x'], 0)
                    self.assertLessEqual(c['x'] + c['w'], 400)

    def test_hermanos_sin_pisarse_y_dentro_de_su_padre(self):
        for n, r in self.redes.items():
            cs = {c['id']: c for c in r['colocadas']}
            cajas = [c for c in r['colocadas'] if c['tipo'] not in ('region', 'segmento')]
            for i, a in enumerate(cajas):
                p = cs.get(a['padre'])
                if p and p['tipo'] == 'zona':
                    with self.subTest(n=n, dentro=a['id']):
                        self.assertTrue(p['x'] <= a['x'] and a['x'] + a['w'] <= p['x'] + p['w'] and p['y'] <= a['y'], (a, p))
                for b in cajas[i + 1:]:
                    if a['padre'] != b['padre'] or a['sobre'] or b['sobre']:  # montado en el borde: lo pisa a propósito
                        continue
                    with self.subTest(n=n, a=a['id'], b=b['id']):
                        solapa = a['x'] < b['x'] + b['w'] and b['x'] < a['x'] + a['w'] and a['y'] < b['y'] + b['h'] and b['y'] < a['y'] + a['h']
                        self.assertFalse(solapa)

    def test_el_equipo_de_la_frontera_va_sobre_ella(self):
        r = self.r['red']
        regiones = {g['id']: g for g in r['regiones']}
        for c in r['colocadas']:
            if c['frontera']:
                y = regiones[c['frontera'][1]]['y']
                with self.subTest(c['id']):
                    self.assertTrue(c['y'] < y < c['y'] + c['h'])
                    self.assertAlmostEqual(regiones[c['frontera'][0]]['y'] + regiones[c['frontera'][0]]['h'], y)

    def test_cualquier_caja_se_pliega_a_su_icono(self):
        r = self.r['red']
        self.assertIn('nginx', r['plegables'])   # un nodo
        self.assertIn('pc', r['plegables'])      # una zona
        self.assertIn('nat', r['plegables'])     # la NAT
        self.assertIn('router', r['plegables'])  # un equipo de la frontera
        self.assertIn('docker', r['plegables'])  # una región con algo dentro
        self.assertNotIn('nat-red', r['plegables'])  # la región vacía no
        e = next(x for x in r['estados'] if x['nombre'] == 'solo docker')
        ids = {c['id'] for c in e['geo']['cajas']}
        self.assertNotIn('nginx', ids)           # lo de dentro se oculta
        docker = next(c for c in e['geo']['cajas'] if c['id'] == 'docker')
        self.assertTrue(docker['plegada'])
        self.assertEqual((docker['r']['w'], docker['r']['h']), (40, 40))  # solo el icono, sin caja

    def test_plegar_una_red_o_una_maquina_encoge_la_figura(self):
        alto = lambda e: float(e['viewBox'].split()[3])
        for n, ids in (('red', ('docker', 'pc')),):
            r = self.r[n]
            for i in ids:
                with self.subTest(n=n, id=i):
                    e = next(x for x in r['estados'] if x['nombre'] == 'solo ' + i)
                    self.assertLess(alto(e), alto(r['estados'][0]))

    def test_al_plegar_las_flechas_de_la_misma_pareja_se_funden(self):
        s, _ = esquemas.leer_archivo(EJEMPLOS / 'red.diagrama')
        s = dict(s, id='f', estados=[['solo vm', ['docker']]])
        r = self.motor(s)
        # vm > nginx y vm > vite van a la red de Docker plegada: una sola flecha.
        fl = [f for f in r['estados'][0]['geo']['flechas'] if f['de'] == 'vm']
        self.assertEqual(len(fl), 1)
        s2 = dict(s, flechas=[f for f in s['flechas'] if f['de'] != 'vm'] +
                  [{'de': 'vm', 'a': 'nginx', 'etq': ':443', 'tipo': 'p'}, {'de': 'vm', 'a': 'vite', 'etq': ':5173', 'tipo': 'nv'}])
        r2 = self.motor(s2)
        self.assertIn(':443 · :5173', [e['t'] for e in r2['estados'][0]['geo']['etiquetas']])

    def test_las_flechas_en_angulo_recto_y_tocando_sus_extremos(self):
        for n, r in self.redes.items():
            for e in r['estados']:
                for f in e['geo']['flechas']:
                    p = f['pts']
                    with self.subTest(n=n, estado=e['nombre'], f=f['de'] + '>' + f['a']):
                        self.assertGreaterEqual(len(p), 2)
                        for a, b in zip(p, p[1:]):
                            self.assertTrue(abs(a[0] - b[0]) < 0.01 or abs(a[1] - b[1]) < 0.01)

    def test_cada_estado_dibuja_cada_pareja_visible_una_vez(self):
        for n, r in self.r.items():
            s, _ = esquemas.leer_archivo(EJEMPLOS / f'{n}.diagrama')
            padre = {c['id']: c.get('padre') for c in s['cajas']}
            for c in s['cajas']:
                for h in c.get('contiene', []):
                    padre[h] = c['id']
            for e in r['estados']:
                pl = set(e['ids'])

                def visible(x):
                    v, p = x, padre.get(x)
                    while p:
                        if p in pl:
                            v = p
                        p = padre.get(p)
                    return v
                esperado = {(visible(f['de']), visible(f['a'])) for f in s['flechas']} - {(x, x) for x in padre}
                for geo in e.get('geos') or [e['geo']]:
                    dibujado = [(f['de'], f['a']) for f in geo['flechas']]
                    with self.subTest(n=n, estado=e['nombre'], forma=geo.get('forma')):
                        self.assertTrue(esperado <= set(dibujado), esperado - set(dibujado))
                        sin_fundir = [f for f in s['flechas'] if f['de'] == visible(f['de']) and f['a'] == visible(f['a'])]
                        # por niveles, una por cada flujo que une la pareja
                        flujos = {(visible(f['de']), visible(f['a']), f.get('flujo')) for f in s['flechas']}
                        self.assertLessEqual(len(dibujado), len(sin_fundir) + (len(flujos) if 'geos' in e else len(esperado)) + 2)

    def test_lo_mismo_en_cada_vuelta(self):
        s, _ = esquemas.leer_archivo(EJEMPLOS / 'infraestructura.diagrama')
        a, b = self.motor(dict(s, id='a')), self.motor(dict(s, id='a'))
        self.assertEqual(a['estados'], b['estados'])

    def test_de_partida_plegado_lo_que_no_contiene_nada_y_la_carpeta_de_uno(self):
        self.assertEqual(set(self.r['sistemas']['inicio']), {'cliente', 'enc', 'web', 'api', 'bd', 'correo', 'copias'})      # «tienda», abierta
        self.assertNotIn('db', self.r['infraestructura']['inicio'])      # el autor la quiere abierta
        red = self.r['red']['inicio']
        self.assertTrue({'inet', 'router', 'nginx', 'nav'} <= set(red), red)      # «inet», una región con un solo elemento
        self.assertFalse({'nat', 'casa', 'pc', 'docker', 'nat-red'} & set(red), red)
        self.assertNotIn('snat', self.r['red-topologica']['inicio'])      # una red dibujada como segmento no es una caja


@unittest.skipUnless(shutil.which('node'), 'sin Node')
class Niveles(unittest.TestCase):
    """Los esquemas con flujos, por niveles (tarea 576): la figura de la decisión 598, solo desde sus datos."""

    @classmethod
    def setUpClass(cls):
        s, _ = esquemas.leer_archivo(REPARTO)
        cls.r = Motor.motor(dict(s, id='r', estados=[['desplegada', []], ['proxy', ['puerta']], ['inicio', [c['id'] for c in s['cajas'] if c['tipo'] != 'zona']]]))
        cls.geos = {e['nombre']: e['geos'] for e in cls.r['estados']}

    def cajas(self, estado, i):
        return {c['id']: c['r'] for c in self.geos[estado][i]['cajas']}

    def test_empieza_como_la_dejo_el_autor(self):
        self.assertEqual(set(self.r['inicio']), {'pagina', 'ventana', 'resto', 'mensajes', 'avisos', 'servidor', 'enlace', 'claude', 'api', 'bd', 'codigo'})

    def test_las_ramas_del_reparto_y_las_hermanas_a_la_misma_altura(self):
        for estado in ('inicio', 'desplegada'):
            for i in (0, 1):
                c = self.cajas(estado, i)
                with self.subTest(estado, forma=i):
                    for fila in (('pagina', 'ventana'), ('resto', 'mensajes', 'avisos')):
                        self.assertEqual(len({c[x]['y'] + c[x]['h'] / 2 for x in fila}), 1)
                    # las dos que siguen a la puerta, una carpeta y otra pieza, empiezan en la misma fila
                    self.assertLess(abs(c['servidor']['y'] - c['prog']['y']), 12)
                    self.assertGreater(c['servidor']['y'], c['puerta']['y'] + c['puerta']['h'])

    def test_la_condicion_junto_a_su_destino(self):
        for i in (0, 1):
            g, c = self.geos['inicio'][i], self.cajas('inicio', i)
            for e in [e for e in g['etiquetas'] if e['si']]:
                with self.subTest(e['t'], forma=i):
                    self.assertLess(c['puerta']['y'], e['m']['y'])
                    self.assertTrue(0 < c[e['a']]['y'] - e['m']['y'] - e['m']['h'] < 24)
            self.assertEqual(len([e for e in g['etiquetas'] if e['si']]), 3)

    def test_con_el_reparto_plegado_la_condicion_sigue_a_lo_que_sale(self):
        t = ' '.join(e['t'] for e in self.geos['proxy'][0]['etiquetas'])
        self.assertIn('si es un mensaje:', t)

    def test_cada_flecha_un_solo_carril(self):
        for estado, geos in self.geos.items():
            for g in geos:
                for f in g['flechas']:
                    xs = {a[0] for a, b in zip(f['pts'], f['pts'][1:]) if a[0] == b[0]}
                    with self.subTest(estado, f=f['de'] + '>' + f['a'], forma=g['forma']):
                        self.assertLessEqual(len(xs), 1)
                        self.assertLessEqual(len(f['pts']), 4)

    def test_plegar_no_mueve_nada_de_lado(self):
        for i in (0, 1):
            a, b = self.cajas('inicio', i), self.cajas('desplegada', i)
            for x in ('resto', 'mensajes', 'enlace', 'codigo'):
                self.assertAlmostEqual(a[x]['x'] + a[x]['w'] / 2, b[x]['x'] + b[x]['w'] / 2, delta=0.6)

    def test_un_color_por_flujo_y_el_numero_de_cada_paso(self):
        html = self.r['html']
        for c in ('d-l-segundo', 'd-l-acento', 'esq-fondo'):
            self.assertIn(c, html)
        self.assertEqual(sorted(re.findall(r'class="esq-n[^>]*>([^<]+)<', html)), sorted('123456ABCD' * 2))


class PiezaSuelta(unittest.TestCase):
    """Una pieza sin zona, al lado de la que se une con ella, a su altura y fuera de su carpeta (tarea 491)."""
    BASE = ('''tipo: sistemas
titulo: T
objetivo: O
primero: P
puntos-clave:
  K | a > b
fondo: F
flujos:
  f: Flujo | De a a s
zonas:
  z1: Cliente | | icono=equipo | contiene=a, a2
  z2: Servicio | | icono=servidor | contiene=b, c, d
nodos:
  a: Navegador | icono=navegador
  a2: Terminal | icono=terminal
  b: Servidor | icono=servicio
  c: Cola | icono=almacen
  d: Trabajador | icono=servicio
  s: Copia | icono=bd
  t: Registro | icono=bd
flechas:
  a > b: PIDE | flujo=f
  b > c: ENCOLA | flujo=f
  c > d: LEE | flujo=f
''')

    def estados(self, flechas):
        s, _ = spec(self.BASE + ''.join(f'  {f} | flujo=f\n' for f in flechas))
        hojas = [c['id'] for c in s['cajas'] if c['tipo'] != 'zona']
        r = Motor.motor(dict(s, id='s', estados=[['inicio', hojas], ['desplegada', []], ['plegada', hojas + ['z1', 'z2']], ['z2', ['z2']]]))
        return {e['nombre']: [({c['id']: c['r'] for c in g['cajas']}, g) for g in e['geos']] for e in r['estados']}

    def junto(self, c, g, suelta, ancla, carpeta):
        s = c[suelta]
        f = next(f for f in g['flechas'] if {f['de'], f['a']} == {suelta, ancla})
        self.assertEqual(len(f['pts']), 2)                        # recta: a la misma altura
        self.assertEqual(f['pts'][0][1], f['pts'][1][1])
        if carpeta in c and carpeta != ancla:
            z = c[carpeta]
            self.assertTrue(s['x'] >= z['x'] + z['w'] or s['x'] + s['w'] <= z['x'])
            m = next(e['m'] for e in g['etiquetas'] if {e['de'], e['a']} == {suelta, ancla})
            self.assertTrue(m['x'] >= z['x'] + z['w'] or m['x'] + m['w'] <= z['x'])      # la etiqueta, entre las dos

    def test_junto_a_la_suya_en_cada_forma_y_con_la_carpeta_plegada(self):
        for ancla in 'bc':
            e = self.estados([f'{ancla} > s: GUARDA', 'd > t: ANOTA'])
            for estado, o in (('inicio', ancla), ('desplegada', ancla), ('plegada', 'z2'), ('z2', 'z2')):
                for i, (c, g) in enumerate(e[estado]):
                    with self.subTest(estado, ancla=ancla, forma=i):
                        self.junto(c, g, 's', o, 'z2')

    def test_la_que_ya_tiene_enfrente_se_queda_en_su_nivel(self):
        for c, _ in self.estados(['b > s: GUARDA', 'd > s: LIMPIA'])['inicio']:
            self.assertGreater(c['s']['y'], c['z2']['y'] + c['z2']['h'])

    def test_dos_de_la_misma_una_a_cada_lado_si_caben(self):
        ancha, estrecha = self.estados(['b > s: GUARDA', 'b > t: ANOTA'])['inicio']
        for x in 'st':
            self.junto(*ancha, x, 'b', 'z2')
        self.assertLess((ancha[0]['s']['x'] - ancha[0]['b']['x']) * (ancha[0]['t']['x'] - ancha[0]['b']['x']), 0)
        self.junto(*estrecha, 's', 'b', 'z2')
        self.assertGreater(estrecha[0]['t']['y'], estrecha[0]['z2']['y'] + estrecha[0]['z2']['h'])


def hay_navegador():
    try:
        sys.path.insert(0, str(SKILL / 'scripts'))
        import comprobar_diagramas as cd
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            cd.navegador(pw).close()
        return True
    except BaseException:  # noqa: BLE001
        return False


@unittest.skipUnless(hay_navegador(), 'sin navegador')
class Detectores(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import comprobar_diagramas as cd
        cls.cd = cd
        cls.dir = tempfile.TemporaryDirectory()
        cls.html = Path(cls.dir.name) / 'red.html'
        subprocess.run([sys.executable, '-I', '-X', 'utf8', str(SKILL / 'scripts' / 'generar_diagrama.py'),
                        str(EJEMPLOS / 'red.diagrama'), '-o', str(cls.html), '--sin-comprobar'], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def evaluar(self, trampa=''):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            nav = self.cd.navegador(pw)
            pg = nav.new_page(viewport={'width': 1440, 'height': 900})
            pg.goto(self.html.as_uri())
            if trampa:
                pg.evaluate(trampa)
            r = pg.evaluate(self.cd.ESQUEMAS)
            nav.close()
        return [e for x in r for e in x['errores']], sum(x['estados'] for x in r)

    def test_los_ejemplos_pasan_en_todos_los_estados(self):
        err, n = self.evaluar()
        self.assertEqual(err, [])
        self.assertGreater(n, 40)

    def test_por_niveles_nada_pisa_nada_en_ningun_estado(self):
        """Las dos figuras de comunicaciones, en ancho y en estrecho: de partida, en 60 estados más, con croqueta y con los
        laterales por fuera de las carpetas (la decisión provisional, invertida)."""
        from playwright.sync_api import sync_playwright
        html = Path(self.dir.name) / 'niveles.html'
        fallos = []
        with sync_playwright() as pw:
            nav = self.cd.navegador(pw)
            for datos in (RECORRIDOS, REPARTO):
                subprocess.run([sys.executable, '-I', '-X', 'utf8', str(SKILL / 'scripts' / 'generar_diagrama.py'),
                                str(datos), '-o', str(html), '--sin-comprobar'], check=True, capture_output=True)
                t = html.read_text(encoding='utf-8')
                self.assertIn('var LATERAL_POR_DENTRO = true;', t)
                for como in ('', 'croqueta', 'fuera'):
                    html.write_text(t.replace('var LATERAL_POR_DENTRO = true;', f'var LATERAL_POR_DENTRO = {"false" if como == "fuera" else "true"};'), encoding='utf-8')
                    pg = nav.new_page(viewport={'width': 1440, 'height': 900})
                    pg.goto(html.as_uri())
                    if como == 'croqueta':
                        pg.evaluate("document.querySelector('figure[data-esquema]').dataset.dForma = 'croqueta'")
                    r = pg.evaluate(self.cd.ESQUEMAS.replace('const estados = [', f'let r = 7; const azar = () => (r = (r * 16807) % 2147483647) / 2147483647, estados = {"Array.from({length: 60}, (_, i) => [`azar ${i}`, pleg.filter(() => azar() < .5)]).concat" if not como else "[].concat"}([["inicio", antes]], [', 1)
                                    .replace('.concat(pleg.map(id => [\'solo \' + id, [id]]));', '.concat(pleg.map(id => [\'solo \' + id, [id]])));', 1))
                    self.assertGreater(r[0]['estados'], 70 if not como else 10)
                    # invertida y en estrecho, el rótulo de una carpeta puede quedar pisado: por resolver si se decide así
                    fallos += [f'{datos.stem} {como}: {e}' for e in r[0]['errores'] if not (como == 'fuera' and 'rótulo' in e)]
                    pg.close()
            nav.close()
        self.assertEqual(fallos, [])

    def test_una_caja_plegada_abre_su_ficha_y_su_mas_la_despliega(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            nav = self.cd.navegador(pw)
            for datos, nodo in ((REPARTO, 'mensajes'), (EJEMPLOS / 'red.diagrama', 'nginx')):
                html = Path(self.dir.name) / 'ficha.html'
                subprocess.run([sys.executable, '-I', '-X', 'utf8', str(SKILL / 'scripts' / 'generar_diagrama.py'),
                                str(datos), '-o', str(html), '--sin-comprobar'], check=True, capture_output=True)
                for ancho in (375, 1440):
                    with self.subTest(datos.stem, ancho=ancho):
                        pg = nav.new_page(viewport={'width': ancho, 'height': 900})
                        pg.goto(html.as_uri())
                        estado = "() => Object.keys(document.querySelector('figure[data-esquema]')._esq.plegadas)"
                        self.assertIn(nodo, pg.evaluate(estado))
                        pg.locator(f'[data-nodo="{nodo}"]:visible use').first.click()
                        hud = pg.locator('figure:visible .d-hud').first
                        self.assertTrue(hud.is_visible())
                        self.assertIn(nodo, pg.evaluate(estado))
                        pg.keyboard.press('Escape')
                        self.assertFalse(hud.is_visible())
                        pg.locator(f'[data-esq-id="{nodo}"]:visible').first.click()
                        self.assertNotIn(nodo, pg.evaluate(estado))
                        pg.locator(f'[data-esq-id="{nodo}"]:visible').first.press('Enter')
                        self.assertIn(nodo, pg.evaluate(estado))
                        pg.close()
            nav.close()

    def test_cada_fallo_por_niveles_se_detecta(self):
        from playwright.sync_api import sync_playwright
        html = Path(self.dir.name) / 'fallos.html'
        subprocess.run([sys.executable, '-I', '-X', 'utf8', str(SKILL / 'scripts' / 'generar_diagrama.py'),
                        str(REPARTO), '-o', str(html), '--sin-comprobar'], check=True, capture_output=True)
        casos = {
            'pasa por encima de': "const c = g.cajas.find(k => k.plegada && k.id !== g.flechas[0].de && k.id !== g.flechas[0].a).r; g.flechas[0].pts = [[c.x - 30, c.y + 20], [c.x + 80, c.y + 20]]",
            'pisa la etiqueta': "const m = g.etiquetas[0].m; g.flechas[0].pts = [[m.x - 5, m.y + 5], [m.x + m.w + 5, m.y + 5]]",
            'se pisan': "g.etiquetas.push(g.etiquetas[0])",
            'rótulo': "g.rotulos.nav.pisado = true",
            'rodeo': "g.flechas[0].pts = [[0, 0], [0, 900], [20, 900], [20, 0]]",
        }
        with sync_playwright() as pw:
            nav = self.cd.navegador(pw)
            pg = nav.new_page(viewport={'width': 1440, 'height': 900})
            for clave, cuerpo in casos.items():
                with self.subTest(clave):
                    pg.goto(html.as_uri())
                    pg.evaluate("() => { const F = document.querySelector('figure[data-esquema]')._esq, g0 = F.geometrias.bind(F); F.geometrias = () => { const gs = JSON.parse(JSON.stringify(g0())), g = gs[0]; try { %s } catch (e) {} return gs; }; }" % cuerpo)
                    err = [e for x in pg.evaluate(self.cd.ESQUEMAS) for e in x['errores']]
                    self.assertTrue(any(clave in e for e in err), err[:3])
            nav.close()

    def test_cada_fallo_se_detecta(self):
        geo = "const F = document.querySelector('figure[data-esquema]')._esq; const g0 = F.geometria.bind(F); F.geometria = () => { const g = g0(); %s; return g; };"
        casos = {
            'rodeo': "g.flechas.push({de: 'a', a: 'b', pts: [[10, 10], [10, 200], [60, 200], [60, 10]]})",
            'paralelas': "g.flechas.push({de: 'a', a: 'b', pts: [[200, 0], [200, 100]]}, {de: 'c', a: 'd', pts: [[204, 0], [204, 100]]})",
            'lejos': "g.etiquetas.push({t: 'X', m: {x: 300, y: 300, w: 20, h: 14}, pts: [[10, 10], [10, 50]]})",
            'ancla compartida': "const f = g.flechas[0], u = f.pts[f.pts.length - 1]; f.punta = true; g.flechas.push({de: f.a, a: 'z', punta: true, pts: [u, [u[0], u[1] + 40]]})",
            'toca el «+»': "const c = Object.assign({}, g.cajas[0], {id: 'q', plegada: true, r: {x: 900, y: 900, w: 28, h: 28}}); g.cajas.push(c); g.flechas.push({de: 'a', a: 'b', pts: [[936, 800], [936, 1000]]})",
            'frontera': "g.fronteras.push([0, 400, g.cajas[0].r.y + g.cajas[0].r.h / 2])",
        }
        for clave, cuerpo in casos.items():
            with self.subTest(clave):
                err, _ = self.evaluar(geo % cuerpo)
                self.assertTrue(any(clave in e for e in err), err[:3])
        err, _ = self.evaluar("const s = document.createElement('style'); s.textContent = '.esq-figura .esq-chip:focus > rect, .esq-figura .esq-rotulo:focus > rect { stroke: red !important; stroke-width: 2 !important; }'; document.head.appendChild(s);")
        self.assertTrue(any('marco de foco' in e for e in err))


DOCUMENTO = SKILL.parent / 'crear_documentos' / 'scripts' / 'documento_a_html.py'
# Lo que sobra a cada lado de cada texto y control a la vista, respecto al bloque que lo lleva.
CENTRADO = """() => [...document.querySelectorAll('.vistas')].flatMap(v => {
  const lados = (e, r) => { const q = v.getBoundingClientRect(); return [e, Math.round(r.left - q.left), Math.round(q.right - r.right)]; };
  const texto = e => { const g = document.createRange(); g.selectNodeContents(e); return g.getBoundingClientRect(); };
  const panel = v.querySelector('.vistas-panel:not([hidden])');
  return [lados('pestanas', texto(v.querySelector('.vistas-pestanas'))),
    lados('frase', panel.querySelector('.vistas-lector').getBoundingClientRect()),
    ...[...panel.querySelectorAll('.esq-botones')].map(b => lados('botones', texto(b))),   // una vista sin nada que plegar no los lleva
    lados('dibujo', [...panel.querySelectorAll('svg.esq-svg')].find(s => s.getBoundingClientRect().width).getBoundingClientRect()),
    ...[...panel.querySelectorAll('figcaption')].map(p => lados('pie', texto(p)))]; })"""


@unittest.skipUnless(hay_navegador(), 'sin navegador')
class EnDocumento(unittest.TestCase):
    """Dentro de un documento, sus reglas («.seccion p») no descolocan los textos ni los controles de las vistas."""

    def test_los_textos_y_los_controles_de_cada_vista_salen_centrados(self):
        import comprobar_diagramas as cd
        from playwright.sync_api import sync_playwright
        with tempfile.TemporaryDirectory() as t:
            md = Path(t) / 'doc.md'
            shutil.copytree(EJEMPLOS, Path(t) / 'diagramas')
            md.write_text('---\ndestino: proyecto\nherramientas: ninguna\nversion: Versión 1.0\n---\n# Un documento\n\n'
                          '## Red | La red | Red {#red}\n\n![](diagramas/red.diagrama)\n\n'
                          '## Sistemas | Los sistemas | Sistemas {#sistemas}\n\n![](diagramas/sistemas.diagrama)\n', encoding='utf-8')
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(DOCUMENTO), str(md)], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with sync_playwright() as pw:
                nav = cd.navegador(pw)
                for ancho in (375, 1280):
                    pg = nav.new_page(viewport={'width': ancho, 'height': 900})
                    pg.goto(md.with_suffix('.html').as_uri())
                    pg.evaluate("document.querySelectorAll('details').forEach(d => { d.open = true; })")
                    self.assertEqual(pg.locator('.vistas').count(), 2)
                    for i in range(4):    # la red tiene cuatro vistas; los sistemas, dos
                        pg.evaluate("i => document.querySelectorAll('.vistas').forEach(v => { const b = v.querySelectorAll('[role=tab]')[i]; if (b) b.click(); })", i)
                        for que, izq, der in pg.evaluate(CENTRADO):
                            with self.subTest(que, ancho=ancho, vista=i):
                                self.assertLessEqual(abs(izq - der), 2, (izq, der))
                                self.assertGreaterEqual(min(izq, der), 0)
                    with self.subTest('margen de la frase', ancho=ancho):
                        self.assertEqual(pg.evaluate("[...new Set([...document.querySelectorAll('.vistas-lector')].map(e => getComputedStyle(e).marginBottom))]"), ['10px'])
                nav.close()


class Herramienta(unittest.TestCase):
    """La herramienta «Diagramas» con esquemas: «Por defecto», lo de cada autor, y el foco, solo si alguna figura lo tiene."""
    ESTADO = """() => [...document.querySelectorAll('figure.diagrama')].map(f => [[...f.classList].filter(c => c.startsWith('d-no-')).sort().join(' '),
      ...[...f.attributes].filter(a => a.name.startsWith('data-d-')).map(a => a.name + '=' + a.value).sort()])"""

    def documento(self, t, con_foco):
        md = Path(t) / 'doc.md'
        (Path(t) / 'diagramas').mkdir()
        datos = (CASOS / 'reparto.diagrama').read_text(encoding='utf-8')
        (Path(t) / 'diagramas' / 'uno.diagrama').write_text('opciones: forma=croqueta, titulo\n' + datos, encoding='utf-8')
        shutil.copy(CASOS / 'reparto.diagrama', Path(t) / 'diagramas' / 'dos.diagrama')
        shutil.copy(EJEMPLOS / 'estados.diagrama', Path(t) / 'diagramas' / 'tres.diagrama')
        md.write_text('---\ndestino: proyecto\nherramientas: todas\nversion: Versión 1.0\n---\n# Un documento\n\n## Uno | Uno | Uno {#uno}\n\n'
                      '![](diagramas/uno.diagrama)\n\n![](diagramas/dos.diagrama)\n'
                      + ('\n![](diagramas/tres.diagrama)\n' if con_foco else ''), encoding='utf-8')
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(DOCUMENTO), str(md)], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return md.with_suffix('.html').as_uri()

    def test_por_defecto_es_lo_del_autor_y_el_foco_solo_si_lo_hay(self):
        import comprobar_diagramas as cd
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            nav = cd.navegador(pw)
            for con_foco in (False, True):
                with self.subTest(con_foco=con_foco), tempfile.TemporaryDirectory() as t:
                    pg = nav.new_page(viewport={'width': 1440, 'height': 900})
                    pg.goto(self.documento(t, con_foco))
                    pg.evaluate("document.querySelectorAll('details').forEach(d => { d.open = true; })")
                    pg.wait_for_timeout(300)
                    antes = pg.evaluate(self.ESTADO)
                    self.assertIn('data-d-forma=croqueta', antes[0])
                    self.assertIn('data-d-forma=redondeada', antes[1])
                    foco = pg.locator('#herr-diagramas input[data-dg="foco"]')
                    self.assertEqual(foco.is_disabled(), not con_foco)
                    pg.select_option('#herr-diagramas select[data-dg="forma"]', 'redondeada')
                    pg.select_option('#herr-diagramas select[data-dg="titulo"]', 'mono')
                    pg.uncheck('#herr-diagramas input[data-dg="color"]')
                    self.assertNotEqual(pg.evaluate(self.ESTADO), antes)
                    pg.click('#herr-diagramas [data-dg-poner="def"]')
                    self.assertEqual(pg.evaluate(self.ESTADO), antes)
                    pg.reload()                                   # y no queda nada recordado del lector
                    pg.wait_for_timeout(300)
                    self.assertEqual(pg.evaluate(self.ESTADO), antes)
                    pg.click('#herr-diagramas [data-dg-poner="orig"]', force=True)
                    self.assertTrue(all('data-d-tema=tinta' in f for f in pg.evaluate(self.ESTADO)))
                    pg.close()
            nav.close()


class ComoLosDemas(unittest.TestCase):
    """Con sus fichas, un esquema pasa el comprobador de todos los diagramas: se pulsa, abre su ficha y sus flechas tocan.
    Las páginas, con la orden del generador, como las hace quien lo usa."""

    @por_caso([EJEMPLOS / f'{n}.diagrama' for n in EJ] + [CASOS / 'reparto.diagrama', CASOS / 'recorridos.diagrama'], lambda p: p.stem)
    def test_cada_esquema_pasa_el_comprobador_general(self, ruta):
        import comprobar_diagramas as cd
        with tempfile.TemporaryDirectory() as t:
            salida = Path(t) / (ruta.stem + '.html')
            subprocess.run([sys.executable, '-I', '-X', 'utf8', str(SKILL / 'scripts' / 'generar_diagrama.py'),
                            str(ruta), '-o', str(salida), '--sin-comprobar'], check=True, capture_output=True)
            for m in cd.comprobar(salida, [375, 1440], 6.5, ('claro', 'oscuro')):
                self.assertEqual(m['interaccion'], [], (m['ancho'], m['modo']))
                self.assertEqual(m['js'], [])
                self.assertEqual([e for f in m['figuras'] for e in f['errores']], [], (m['ancho'], m['modo']))


class Leyenda(unittest.TestCase):
    """La leyenda de los flujos: con uno solo no distingue nada y no sale; «leyenda: no» la quita siempre; los flujos siguen en
    los datos y, sin leyenda, en un texto solo para el lector de pantalla (tarea 596)."""

    def test_con_dos_flujos_sale(self):
        s, _ = esquemas.leer_archivo(REPARTO)
        html = esquemas.figura_html(s, 'x')
        self.assertTrue(s['verCauces'])
        self.assertEqual(html.count('class="d-cauce"'), 3)
        self.assertIn('<p class="d-cauces" role="note">', html)
        self.assertNotIn('d-solo-lector', html)

    def test_con_un_flujo_no_sale_pero_el_nombre_queda_para_el_lector(self):
        s, _ = esquemas.leer_archivo(CASOS.parent.parent / 'skills' / 'diagramas' / 'assets' / 'ejemplos' / 'red-flujo.diagrama')
        self.assertEqual(len(s['flujos']), 1)
        self.assertEqual(s['leyenda'], [])
        html = esquemas.figura_html(s, 'x')
        self.assertNotIn('<p class="d-cauces" role="note">', html)
        self.assertIn('d-solo-lector', html)
        self.assertIn('Tu petición', html)

    def test_con_un_flujo_por_niveles(self):
        t = REPARTO.read_text(encoding='utf-8')
        s = spec(re.sub(r'(?m)^  (mod|otro): .*\n', '', t).replace('flujo=mod', 'flujo=men').replace('flujo=otro', 'flujo=men'))[0]
        self.assertTrue(s['porNiveles'])
        self.assertEqual(len(s['flujos']), 1)
        html = esquemas.figura_html(s, 'x')
        self.assertFalse(s['verCauces'])
        self.assertNotIn('<p class="d-cauces" role="note">', html)
        self.assertIn('<p class="d-cauces d-solo-lector" role="note">', html)

    def test_leyenda_no_la_quita_con_varios_flujos_y_conserva_los_datos(self):
        t = REPARTO.read_text(encoding='utf-8')
        s = spec(t.replace('reparte: puerta', 'leyenda: no\nreparte: puerta'))[0]
        self.assertEqual(len(s['flujos']), 3)
        self.assertEqual(s['leyenda'], [])
        html = esquemas.figura_html(s, 'x')
        self.assertNotIn('<p class="d-cauces" role="note">', html)
        self.assertIn('d-solo-lector', html)
        self.assertIn('Flujos (sin leyenda en el dibujo):', esquemas.lectura(s))

    def test_valor_desconocido(self):
        t = REPARTO.read_text(encoding='utf-8')
        with self.assertRaises(esquemas.Error):
            spec(t.replace('reparte: puerta', 'leyenda: tal\nreparte: puerta'))

    def test_un_flujo_con_router_funcional_conserva_la_leyenda(self):
        t = (EJEMPLOS / 'red-logica.diagrama').read_text(encoding='utf-8')
        s = spec(t)[0]
        if any(x.get('estilo') == 'func' for x in s['cajas']):
            self.assertTrue(s['leyenda'])


class ToquesDePlegar(unittest.TestCase):
    """La zona que se toca de los botones de plegar no baja de 24 × 24 px a ningún ancho de figura desde 300 (tarea 596)."""

    def test_no_baja_de_24(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('sin Playwright')
        with tempfile.TemporaryDirectory() as t:
            salida = Path(t) / 'p.html'
            subprocess.run([sys.executable, '-I', '-X', 'utf8', str(SKILL / 'scripts' / 'generar_diagrama.py'),
                            str(EJEMPLOS / 'sistemas.diagrama'), '-o', str(salida), '--sin-comprobar'], check=True, capture_output=True)
            with sync_playwright() as p:
                try:
                    b = p.chromium.launch()
                except Exception:
                    b = p.chromium.launch(channel='msedge')
                for ancho in (300, 330, 360, 390, 400, 1280):
                    pg = b.new_page(viewport={'width': ancho, 'height': 900})
                    pg.goto(salida.as_uri())
                    pg.wait_for_timeout(300)
                    medidas = pg.evaluate("""() => [...document.querySelectorAll('figure[data-esquema] .esq-toque')]
                        .map(e => e.getBoundingClientRect()).filter(r => r.width).map(r => [r.width, r.height])""")
                    self.assertTrue(medidas, ancho)
                    for w, h in medidas:
                        self.assertGreaterEqual(round(h, 1), 24, (ancho, w, h))
                        self.assertGreaterEqual(round(w, 1), 24, (ancho, w, h))
                    pg.close()
                b.close()


class NodosEnUnInforme(unittest.TestCase):
    """Un informe con tres esquemas en columnas, con título fijo de sección: cada nodo se pulsa en su centro y los botones de
    plegar no bajan de 24 × 24 px. El título fijo se recoloca en el fotograma siguiente al desplazamiento: el comprobador
    espera a que asiente (antes daba «no se pulsa en su centro» en un nodo que nada tapaba) (tarea 596)."""

    def test_el_informe_pasa_el_comprobador(self):
        import comprobar_diagramas as cd
        repo = Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            shutil.copytree(CASOS / 'informe', t / 'doc')
            ident = t / 'doc' / 'docs' / 'identidad'
            ident.mkdir(parents=True)
            for f in (repo / 'docs' / 'identidad').iterdir():
                if f.is_file():
                    shutil.copy(f, ident / f.name)
            subprocess.run([sys.executable, '-I', '-X', 'utf8', str(SKILL.parent / 'crear_documentos' / 'scripts' / 'documento_a_html.py'),
                            str(t / 'doc' / 'informe.md')], check=True, capture_output=True, cwd=t / 'doc')
            for m in cd.comprobar(t / 'doc' / 'informe.html', [375, 1440], 6.5, ('claro',)):
                self.assertTrue(m['figuras'])
                self.assertEqual(m['interaccion'], [], (m['ancho'], m['modo']))
                self.assertEqual([e for f in m['figuras'] for e in f['errores']], [], (m['ancho'], m['modo']))


class Lectura(unittest.TestCase):
    """La lectura en frío: lo que se ve escrito, con su flujo, su paso y su condición, y nada de los objetivos."""

    def test_lectura_de_un_esquema(self):
        spec, _ = esquemas.leer_archivo(Path(__file__).parent / 'esquemas' / 'reparto.diagrama')
        t = esquemas.lectura(spec)
        self.assertIn('- [Mensajes 1] Ventana de mensajes → Mensajes: Envía tu mensaje con su clave (si es un mensaje)', t)
        self.assertIn('- Modificaciones: Del asistente al código, y del código a la pantalla', t)
        for x in ('entienda por dónde va', 'cada uno con su condición', 'La puerta reparte según'):
            self.assertNotIn(x, t)


if __name__ == '__main__':
    unittest.main()
