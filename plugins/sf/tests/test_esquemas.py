"""Pruebas de los esquemas de red, de infraestructura y de sistemas de información (skill diagramas, tarea 550).

- La descripción (scripts/esquemas.py): lo que valida y lo que deja en el JSON, sin coordenadas.
- El motor (assets/esquemas.js), en Node con un documento falso: la colocación (regiones, fronteras, zonas), el
  plegado de cualquier caja a su icono, la fusión de las flechas al plegar (« · ») y que nada quede encima de nada.
- Los detectores de comprobar_diagramas.py, con un navegador: los ejemplos pasan y cada fallo inyectado se detecta.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_esquemas.py"
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'diagramas'
EJEMPLOS = SKILL / 'assets' / 'ejemplos'
sys.path.insert(0, str(SKILL / 'scripts'))
import esquemas  # noqa: E402

ARNES = Path(__file__).resolve().parent / 'esquemas' / 'motor.js'
EJ = ['red', 'red-topologica', 'red-logica', 'red-flujo', 'infraestructura', 'sistemas', 'sistemas-caso']


def spec(texto):
    return esquemas.modelo(esquemas.leer(texto))


BASE = '''tipo: red
titulo: Prueba
regiones:
  a: Fuera | contiene=x
  b: Dentro | 10.0.0.0/24 | contiene=y
nodos:
  x: Internet | icono=nubered
  r: Router | icono=enrutador | frontera=a/b
  y: Servidor | icono=servidor
flechas:
  y > r: :443 | principal
  r > x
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
        _, av = spec('tipo: sistemas\nnodos:\n  a: A | icono=api\n  b: B | icono=bd\nflechas:\n  a > b: 10.0.0.2:3306\n')
        self.assertTrue(any('sin IP ni puertos' in a for a in av))
        _, av = spec('tipo: red\nnodos:\n  a: A | icono=api\n  b: B | icono=bd\nflechas:\n  a > b: UNA ETIQUETA MUY LARGA\n')
        self.assertTrue(any('pasa de 14' in a for a in av))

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

    @staticmethod
    def motor(s):
        p = subprocess.run(['node', str(ARNES)], input=json.dumps(s), capture_output=True, text=True, encoding='utf-8')
        if p.returncode:
            raise AssertionError(p.stderr)
        return json.loads(p.stdout)

    def test_todo_colocado_dentro_del_ancho(self):
        for n, r in self.r.items():
            for c in r['colocadas']:
                with self.subTest(n=n, id=c['id']):
                    self.assertIsNotNone(c['x'])
                    self.assertGreaterEqual(c['x'], 0)
                    self.assertLessEqual(c['x'] + c['w'], 400)

    def test_hermanos_sin_pisarse_y_dentro_de_su_padre(self):
        for n, r in self.r.items():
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
        for n, ids in (('red', ('docker', 'pc')), ('infraestructura', ('compose', 'linux'))):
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
        for n, r in self.r.items():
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
                dibujado = [(f['de'], f['a']) for f in e['geo']['flechas']]
                with self.subTest(n=n, estado=e['nombre']):
                    self.assertTrue(esperado <= set(dibujado), esperado - set(dibujado))
                    sin_fundir = [f for f in s['flechas'] if f['de'] == visible(f['de']) and f['a'] == visible(f['a'])]
                    self.assertLessEqual(len(dibujado), len(sin_fundir) + len(esperado) + 2)

    def test_lo_mismo_en_cada_vuelta(self):
        s, _ = esquemas.leer_archivo(EJEMPLOS / 'infraestructura.diagrama')
        a, b = self.motor(dict(s, id='a')), self.motor(dict(s, id='a'))
        self.assertEqual(a['estados'], b['estados'])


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

    def test_las_paginas_de_ejemplo_pasan_el_comprobador(self):
        for n in ('red', 'infraestructura', 'sistemas'):
            with self.subTest(n):
                salida = Path(self.dir.name) / f'{n}.html'
                subprocess.run([sys.executable, '-I', '-X', 'utf8', str(SKILL / 'scripts' / 'generar_diagrama.py'),
                                str(EJEMPLOS / f'{n}.diagrama'), '-o', str(salida), '--sin-comprobar'], check=True, capture_output=True)
                for m in self.cd.comprobar(salida, [375, 1440], 6.5, ('claro', 'oscuro')):
                    self.assertEqual(m['js'], [])
                    self.assertEqual([e for f in m['figuras'] for e in f['errores']], [], (m['ancho'], m['modo']))

    def test_los_ejemplos_pasan_en_todos_los_estados(self):
        err, n = self.evaluar()
        self.assertEqual(err, [])
        self.assertGreater(n, 40)

    def test_las_flechas_por_fuera_lejos_de_la_punta_y_cada_una_con_su_ancla(self):
        """La figura de la tarea 570, desplegada, plegada, con unas piezas plegadas y otras no, y en 60 estados más."""
        from playwright.sync_api import sync_playwright
        html = Path(self.dir.name) / 'recorridos.html'
        subprocess.run([sys.executable, '-I', '-X', 'utf8', str(SKILL / 'scripts' / 'generar_diagrama.py'),
                        str(RECORRIDOS), '-o', str(html), '--sin-comprobar'], check=True, capture_output=True)
        with sync_playwright() as pw:
            nav = self.cd.navegador(pw)
            pg = nav.new_page(viewport={'width': 1440, 'height': 900})
            pg.goto(html.as_uri())
            fallos, estados = pg.evaluate(RECORRIDO)
            nav.close()
        self.assertGreater(estados, 60)
        self.assertEqual(fallos, [])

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


RECORRIDOS = Path(__file__).resolve().parent / 'esquemas' / 'recorridos.diagrama'
# En cada estado de plegado: una flecha entre contenedores no baja por dentro de uno ajeno ni pegada a su borde; no hay
# escalones de pocos píxeles; cada flecha tiene su punto; y, en los tres primeros, el último tramo mide lo suyo.
RECORRIDO = """() => {
  const F = document.querySelector('figure[data-esquema]')._esq, pl = F.plegables(), fallos = [];
  const estados = [[], pl, ['app', 'kit', 'avisos', 'coment', 'resto', 'cc', 'vite', 'front']];
  let r = 7; const azar = () => (r = (r * 16807) % 2147483647) / 2147483647;
  while (estados.length < 63) estados.push(pl.filter(() => azar() < .5));
  estados.forEach((e, n) => {
    F.estado(e);
    const g = F.geometria(), zonas = g.cajas.filter(c => c.tipo === 'zona' && !c.plegada), puntos = [];
    const di = t => fallos.push(`[${e}] ${t}`);
    const suya = id => { const c = g.cajas.find(k => k.id === id); return zonas.find(z => z !== c && c.r.x >= z.r.x && c.r.x + c.r.w <= z.r.x + z.r.w && c.r.y >= z.r.y && c.r.y + c.r.h <= z.r.y + z.r.h); };
    g.flechas.forEach(f => {
      const P = f.pts, u = P.length - 1, id = f.de + ' > ' + f.a, lg = k => Math.abs(P[k][0] - P[k + 1][0]) + Math.abs(P[k][1] - P[k + 1][1]);
      for (let k = 1; k < u - 1; k++) if (lg(k) < 6) di(`${id}: escalón de ${lg(k)}`);
      if (n < 3 && u > 1 && lg(u - 1) < 31.5) di(`${id}: gira a ${lg(u - 1)} de la punta`);
      puntos.push([f.de, P[0], id], [f.a, P[u], id]);
      const a = suya(f.de), b = suya(f.a);
      if (a && a === b) return;
      for (let k = 0; k < u; k++) {
        const x = P[k][0], y0 = Math.min(P[k][1], P[k + 1][1]), y1 = Math.max(P[k][1], P[k + 1][1]);
        if (x === P[k + 1][0]) zonas.forEach(z => {
          if (Math.min(y1, z.r.y + z.r.h) - Math.max(y0, z.r.y) < 12) return;
          const d = Math.min(Math.abs(x - z.r.x), Math.abs(x - z.r.x - z.r.w));
          if (d < 18) di(`${id}: a ${d} del borde de ${z.id}`);
          else if (z !== a && z !== b && x > z.r.x && x < z.r.x + z.r.w) di(`${id}: por dentro de ${z.id}`);
        });
      }
    });
    puntos.forEach(([c, p, i], k) => puntos.slice(k + 1).forEach(([d, q, j]) => { if (c === d && i !== j && Math.hypot(p[0] - q[0], p[1] - q[1]) < 9.5) di(`${i} y ${j}: comparten punto en ${c}`); }));
  });
  return [fallos, estados.length];
}"""


DOCUMENTO = SKILL.parent / 'crear_documentos' / 'scripts' / 'documento_a_html.py'
# Lo que sobra a cada lado de cada texto y control a la vista, respecto al bloque que lo lleva.
CENTRADO = """() => [...document.querySelectorAll('.vistas')].flatMap(v => {
  const lados = (e, r) => { const q = v.getBoundingClientRect(); return [e, Math.round(r.left - q.left), Math.round(q.right - r.right)]; };
  const texto = e => { const g = document.createRange(); g.selectNodeContents(e); return g.getBoundingClientRect(); };
  const panel = v.querySelector('.vistas-panel:not([hidden])');
  return [lados('pestanas', texto(v.querySelector('.vistas-pestanas'))),
    lados('frase', panel.querySelector('.vistas-lector').getBoundingClientRect()),
    ...[...panel.querySelectorAll('.esq-botones')].map(b => lados('botones', texto(b))),   // una vista sin nada que plegar no los lleva
    lados('dibujo', panel.querySelector('svg.esq-svg').getBoundingClientRect()),
    lados('pie', texto(panel.querySelector('figcaption')))]; })"""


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


if __name__ == '__main__':
    unittest.main()
