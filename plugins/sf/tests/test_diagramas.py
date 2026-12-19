"""Pruebas de la skill diagramas: el cálculo de contraste del comprobador y, con un navegador, que el ejemplo pasa
y que una página mala da cada error.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_diagramas.py"
"""
import contextlib
import importlib.util
import io
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'diagramas'
spec = importlib.util.spec_from_file_location('comprobar_diagramas', SKILL / 'scripts' / 'comprobar_diagramas.py')
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)
sys.path[:0] = [str(SKILL / 'scripts'), str(Path(__file__).resolve().parent)]
import generar_diagrama as gd  # noqa: E402
import motor_py as mo  # noqa: E402 — el dibujo, con Node
from por_caso import por_caso  # noqa: E402


def figura_dibujada(m, tema=''):
    """La figura como se ve: la que dibuja assets/motor.js al cargar (aquí, con Node)."""
    from test_motor_diagramas import motor
    r = motor([{'modelo': gd.modelo_json(m), 'tema': tema}])[0]
    if 'error' in r:
        raise gd.Error(r['error'])
    return r['html']


def pagina_dibujada(datos, ruta):
    """El HTML de una página generada con su figura ya dibujada en vez de su contenedor, para poder estropearla a mano y
    ver que el comprobador lo dice."""
    m = dict(gd.modelo(gd.leer(datos.read_text(encoding='utf-8'))), id=datos.stem)
    html = ruta.read_text(encoding='utf-8')
    i = html.index('<figure class="diagrama d-gen d-motor')
    return html[:i] + figura_dibujada(m, 'tinta') + html[html.index('</figure>', i) + len('</figure>'):]


def hay_navegador() -> bool:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            cd.navegador(pw).close()
        return True
    except BaseException:  # noqa: BLE001 — sin Playwright o sin navegador, se saltan
        return False


class Contraste(unittest.TestCase):
    def test_blanco_y_negro(self):
        self.assertAlmostEqual(cd.contraste((0, 0, 0), (255, 255, 255)), 21, places=2)

    def test_gris_del_tema(self):
        # --texto-suave #555 sobre blanco: 7,46:1
        self.assertAlmostEqual(cd.contraste((0x55,) * 3, (255, 255, 255)), 7.46, places=2)

    def test_composicion_y_pila(self):
        self.assertEqual(cd.componer((0, 0, 0, 0.5), (255, 255, 255)), (127.5, 127.5, 127.5))
        fondo = cd.fondo_de([(0xe0, 0xf4, 0xf3, 1)], (255, 255, 255, 1))
        self.assertEqual(fondo, (0xe0, 0xf4, 0xf3))

    def test_texto_grande(self):
        self.assertTrue(cd.texto_grande(24, 400))
        self.assertTrue(cd.texto_grande(19, 700))
        self.assertFalse(cd.texto_grande(19, 600))


TEMAS = SKILL.parent / 'crear_documentos'
FUNDACIONAL = SKILL.parent / 'documento_fundacional' / 'scripts' / 'fundacional_to_html.py'
DOCUMENTO = SKILL.parent / 'crear_documentos' / 'scripts' / 'documento_a_html.py'


class TemaTinta(unittest.TestCase):
    """El tema tinta, la paleta de diagram-design, en claro y en oscuro (tema de referencia de los diagramas)."""

    def setUp(self):
        import sys
        sys.path.insert(0, str(TEMAS / 'scripts'))
        import tema_identidad
        self.ti = tema_identidad
        self.tema = tema_identidad.cargar_tema('tinta')

    def test_carga_con_sus_dos_versiones(self):
        c, o = self.tema['colores'], self.tema['colores-oscuro']
        self.assertEqual((c['primario'], c['texto'], c['pagina']), ('#b8431c', '#25283a', '#fbfbfa'))
        self.assertEqual((o['primario'], o['texto'], o['pagina']), ('#f08a59', '#f2f2f0', '#1b1d2c'))
        self.assertEqual(set(c), {r for r, _, _ in self.ti.ROLES} | set(self.ti.ROLES_PROPIOS))
        self.assertEqual(set(o), set(c))  # la oscura, completa: lo que el tema no da, derivado (decisión 348)
        self.assertEqual(o['tinta-oscura'], '#f2f2f0')  # la tinta fuerte, clara en oscuro (349)
        self.assertGreaterEqual(cd.contraste((255, 255, 255), tuple(int(o['oscuro'][i:i + 2], 16) for i in (1, 3, 5))), 4.5)
        css = self.ti.variables_css(self.tema)
        self.assertIn('--primario: #b8431c;', css)
        self.assertIn(':root[data-theme="dark"] { --primario: #f08a59;', css)

    def test_contraste_de_los_textos(self):
        h = lambda x: tuple(int(x[i:i + 2], 16) for i in (1, 3, 5))
        for colores in (self.tema['colores'], self.tema['colores-oscuro']):
            for fondo in ('pagina', 'fondo-suave'):
                for texto in ('texto', 'texto-suave', 'texto-tenue', 'primario', 'acento', 'tinta-oscura'):
                    k = cd.contraste(h(colores[texto]), h(colores[fondo]))
                    self.assertGreaterEqual(k, 4.5, f'{texto} sobre {fondo}: {k:.2f}')

    def test_un_rol_oscuro_raro_se_rechaza(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / 'raro.json'
            ruta.write_text(json.dumps({'colores': {'primario': '#b8431c'}, 'colores-oscuro': {'inventado': '#000000'}}), encoding='utf-8')
            with self.assertRaises(SystemExit):
                self.ti.cargar_tema(str(ruta))

    def test_el_generador_lo_acepta(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as d:
            md = Path(d) / 'doc.md'
            md.write_text('---\ndestino: proyecto\nherramientas: ninguna\n---\n# Prueba\n\n## Uno | Primera {#uno}\n\nTexto.\n',
                          encoding='utf-8')
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(FUNDACIONAL), str(md), '--tema', 'tinta',
                                '--identidad', 'ninguna', '--logo', 'ninguno'], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            html = md.with_suffix('.html').read_text(encoding='utf-8')
        self.assertIn('--primario: #b8431c;', html)
        self.assertIn('Instrument+Serif', html)


# Los esquemas (red, infraestructura y sistemas) tienen su motor y sus pruebas: test_esquemas.py.
ESQUEMAS = re.compile(r'^tipo:\s*(red|infraestructura|sistemas)\s*$', re.M)
EJEMPLOS = [p for p in sorted((SKILL / 'assets' / 'ejemplos').glob('*.diagrama')) if not ESQUEMAS.search(p.read_text(encoding='utf-8'))]


# «Cómo se testea hoy» (tarea 474), con lo fijado antes de dibujar: objetivo, concepto y puntos clave (decisiones 385 y 387)
HOY = chr(10).join([
    'tipo: proceso', 'titulo: Cómo se testea hoy',
    'objetivo: Que el propietario vea por qué hoy se gastan tantos tokens al probar.',
    'concepto: Al acabar una vuelta, el subagente lanza a mano una orden por comprobación y, según el resultado, la repite, espera o lee su salida entera.',
    'puntos-clave:',
    '  Cada comprobación es una orden a mano. | vuelta > pruebas',
    '  Un fallo o un cambio vuelve a lanzar lo ya pasado. | pruebas > repetir > pruebas',
    '  Las lentas obligan a esperar. | pruebas > espera',
    'modulos-clave: vuelta, pruebas, repetir, espera, leer',
    'interconexiones-clave:', '  pruebas > repetir > pruebas',
    'nodos:', '  vuelta: Acabar la vuelta', '  pruebas: Lanzar a mano', '  repetir: ¿Falló o cambió? | dec',
    '  espera: Esperar a las lentas', '  leer: Leer la salida',
    'flechas:', '  inicio > vuelta', '  vuelta > pruebas: 6 DE MEDIA', '  pruebas > repetir: RESULTADO',
    '  repetir > pruebas: REPITE | rojo, vuelta', '  pruebas > espera: LENTA', '  pruebas > leer: SALIDA ENTERA'])


class Concepto(unittest.TestCase):
    """Lo fijado antes de dibujar, por escrito en los datos, y lo que el generador comprueba con ello (decisiones 385 y 387)."""

    def errores(self, texto, exigir=True, base=Path('.')):
        return gd.concepto(gd.modelo(gd.leer(texto)), base, exigir)

    def test_sin_objetivo_concepto_ni_puntos_clave_no_genera_si_se_exige(self):
        sin = chr(10).join(x for x in HOY.split(chr(10)) if not x.startswith(('objetivo', 'concepto', 'puntos-clave', '  Cada', '  Un fallo', '  Las lentas')))
        errores, avisos = self.errores(sin)
        self.assertEqual(len(errores), 1)
        self.assertIn('«objetivo:», «concepto:», «puntos-clave:»', errores[0])
        self.assertEqual(self.errores(sin, exigir=False)[0], [])            # sin exigir, un aviso
        self.assertEqual(self.errores(HOY)[0], [])
        with tempfile.TemporaryDirectory() as d:
            datos = Path(d) / 't.diagrama'
            datos.write_text(sin, encoding='utf-8')
            self.assertEqual(gd.main([str(datos), '--exigir', '--sin-comprobar']), 2)
            self.assertFalse((Path(d) / 't.html').exists())

    def test_el_dibujo_que_contradice_lo_fijado_es_un_error(self):
        # carpetas inventadas, el bucle perdido y un punto clave sin dónde: lo que pasó al rehacer «Cómo se testea hoy»
        mal = (HOY.replace('  repetir > pruebas: REPITE | rojo, vuelta' + chr(10), '')
                  .replace('  Las lentas obligan a esperar. | pruebas > espera', '  Las lentas obligan a esperar.')
                  .replace('nodos:', 'zonas:' + chr(10) + '  elegir: ELEGIR A MANO | vuelta, pruebas, repetir' + chr(10) + 'nodos:'))
        errores = ' / '.join(self.errores(mal)[0])
        self.assertIn('la carpeta «elegir» no es un módulo clave', errores)
        self.assertIn('el bucle «pruebas → repetir → pruebas» no aparece: falta «repetir > pruebas»', errores)
        self.assertIn('el punto clave «Un fallo o un cambio vuelve a lanzar lo ya pasado.» no aparece', errores)
        self.assertIn('el punto clave «Las lentas obligan a esperar.» no dice dónde se ve', errores)

    def test_rehacerlo_conserva_el_concepto_del_de_antes(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'antes.diagrama').write_text(HOY, encoding='utf-8')
            igual = HOY + chr(10) + 'opciones: cajas=plegadas'
            self.assertEqual(self.errores(igual.replace('tipo: proceso', 'tipo: proceso' + chr(10) + 'antes: antes.diagrama'), base=Path(d))[0], [])
            # por ids: un rótulo mejor no cambia el concepto; una decisión que pasa a acción, una caja menos o una
            # etiqueta cambiada, sí (el piloto de la 474)
            con_antes = lambda t: t.replace('tipo: proceso', 'tipo: proceso' + chr(10) + 'antes: antes.diagrama')
            self.assertEqual(self.errores(con_antes(HOY.replace('Esperar a las lentas', 'Vigilar los tests lentos')), base=Path(d))[0], [])
            otro = con_antes(HOY.replace('¿Falló o cambió? | dec', 'Relanzar lo que ya pasó').replace('vuelta > pruebas: 6 DE MEDIA', 'vuelta > pruebas: A MANO')
                             .replace('  leer: Leer la salida' + chr(10), '').replace('  pruebas > leer: SALIDA ENTERA', '').replace(', leer', ''))
            errores = ' / '.join(self.errores(otro, base=Path(d))[0])
            self.assertIn('faltan pasos del concepto: «Leer la salida»', errores)
            self.assertIn('faltan decisiones del concepto: «Relanzar lo que ya pasó»', errores)
            self.assertIn('decía «6 DE MEDIA» y ahora «A MANO»', errores)
            self.assertEqual(gd.comparar_grafos(gd.modelo(gd.leer(HOY)), gd.modelo(gd.leer(HOY.replace('  repetir > pruebas: REPITE | rojo, vuelta' + chr(10), '')))),
                             ['faltan flechas del concepto: «¿Falló o cambió? → Lanzar a mano»',
                              'faltan bucles del concepto: «Lanzar a mano → ¿Falló o cambió?»'])


class Rotulos(unittest.TestCase):
    """Quién hace qué con las palabras del glosario (decisiones 422 y 423), con los esquemas de la prueba piloto (474)."""

    def avisos(self, nombre):
        ruta = Path(__file__).parent / 'diagramas' / f'{nombre}.diagrama'
        m = gd.modelo(gd.leer(ruta.read_text(encoding='utf-8')))
        return gd.concepto(m, ruta.parent)[1]

    def test_un_modo_en_vez_de_verbo_y_objeto(self):
        avisos = ' / '.join(gd.rotulos(gd.modelo(gd.leer(HOY.replace('Lanzar a mano', 'Elegir a ojo')))))
        self.assertIn('«Elegir a ojo» dice cómo («a ojo»)', avisos)
        self.assertNotIn('«Acabar la vuelta»', avisos)

    def test_lo_que_dudaron_las_lecturas_en_frio(self):
        hoy = ' / '.join(self.avisos('piloto-hoy'))
        self.assertIn('no dice cuándo acaba', hoy)                                  # el bucle sin salida
        self.assertIn('«Vigilar en segundo plano» no vuelve al camino', hoy)        # la rama sin final
        # el glosario inspira, no obliga (decisión 426): ni palabras de fuera ni términos sin usar
        self.assertNotIn('no están en el glosario', hoy)
        m = gd.modelo(gd.leer((Path(__file__).parent / 'diagramas' / 'piloto-propuesta.diagrama').read_text(encoding='utf-8')))
        uno = gd.modelo(gd.leer(chr(10).join(['tipo: proceso', 'glosario:', '  orden | lo que se lanza', 'nodos:', '  a: Lanzar la orden',
                                              '  b: Leer la salida', 'flechas:', '  inicio > a', '  a > b'])))
        uno['id'] = 'uno'
        self.assertNotIn('data-glosario', figura_dibujada(uno))
        self.assertIn('Glosario:', gd.lectura(m))                                 # la lectura en frío lo tiene delante
        sin = ' / '.join(self.avisos('piloto-sin-propuesta'))
        self.assertIn('la etiqueta «CADA TEST DICE QUÉ CUBRE» explica', sin)
        self.assertIn('no habla de «detectar», su id', sin)
        self.assertIn('la discontinua tiene dos sentidos', sin)

    def test_el_actor_donde_cambia_y_el_glosario_compartido(self):
        texto = (Path(__file__).parent / 'diagramas' / 'piloto-propuesta.diagrama').read_text(encoding='utf-8')
        m = gd.modelo(gd.leer(texto))
        self.assertEqual(m['actores'], ['subagente', 'comprobar.py'])
        self.assertFalse(any('¿quién?' in a or 'en el título de casi todos' in a for a in gd.rotulos(m)))
        todos = gd.modelo(gd.leer(texto.replace('Ronda 1: seleccionar tests', 'comprobar.py selecciona tests')
                                  .replace('Saltar lo que ya pasó', 'comprobar.py salta lo que ya pasó')
                                  .replace('Ronda 2: ejecutar a la vez', 'comprobar.py ejecuta')
                                  .replace('Devolver el resumen', 'comprobar.py devuelve el resumen')))
        self.assertTrue(any('en el título de casi todos' in a for a in gd.rotulos(todos)))
        with tempfile.TemporaryDirectory() as d:
            for x in ('piloto-hoy', 'piloto-propuesta'):
                t = (Path(__file__).parent / 'diagramas' / f'{x}.diagrama').read_text(encoding='utf-8')
                (Path(d) / f'{x}.diagrama').write_text(t.replace('  captura | Imagen', '  imagen | Imagen') if x == 'piloto-hoy' else t, encoding='utf-8')
            avisos = gd.concepto(gd.modelo(gd.leer((Path(d) / 'piloto-hoy.diagrama').read_text(encoding='utf-8'))), Path(d))[1]
            self.assertTrue(any('el glosario no es el mismo que el de piloto-propuesta.diagrama' in a for a in avisos), avisos)

    def test_la_idea_no_todo_el_detalle(self):
        # el piloto de un esquema de la tarea 475: diez cajas con los códigos de la respuesta; el del informe, cinco
        avisos = ' / '.join(self.avisos('piloto-475'))
        self.assertIn('10 cajas: ¿la versión más simple que transmite el objetivo?', avisos)
        self.assertIn('«401 CADUCADO» lleva un código o una cifra («401»)', avisos)
        self.assertIn('«REINTENTA 10 S» lleva un código o una cifra', avisos)
        self.assertNotIn('cajas: ¿la versión más simple', ' / '.join(self.avisos('piloto-hoy')))

    def test_sin_punto_de_inicio(self):
        # en el piloto, una propuesta dibujada desde cero perdió «inicio > detectar» sin que nada lo dijera
        texto = (Path(__file__).parent / 'diagramas' / 'piloto-propuesta.diagrama').read_text(encoding='utf-8')
        self.assertFalse(any('sin punto de inicio' in a for a in gd.rotulos(gd.modelo(gd.leer(texto)))))
        sin = gd.modelo(gd.leer(texto.replace('  inicio > detectar' + chr(10), '')))
        self.assertTrue(any('sin punto de inicio' in a for a in gd.rotulos(sin)))

    def test_la_estructura_sale_del_concepto(self):
        # el piloto desde cero: «¿Falló o cambió?» pasó a acción y el bucle salía de ella; «Vigilar lo lento», al final
        sin = ' / '.join(self.avisos('piloto-sin-hoy'))
        self.assertIn('vuelve desde una acción', sin)
        hoy = ' / '.join(self.avisos('piloto-hoy'))
        self.assertIn('«Relanzar lo que ya pasó» es una condición', hoy)
        texto = (Path(__file__).parent / 'diagramas' / 'piloto-hoy.diagrama').read_text(encoding='utf-8')
        m = gd.modelo(gd.leer(texto.replace('compara-con:', 'decisiones: repetir' + chr(10) + 'compara-con:')))
        self.assertIn('«Relanzar lo que ya pasó» es una decisión del concepto', ' / '.join(gd.concepto(m, Path(__file__).parent / 'diagramas')[0]))
        m['id'] = 'p'
        mo.dibujar(m, 'v')                   # decisión 429: no pide cambiar los rótulos; dibuja lo que cabe
        self.assertFalse(any('vuelve desde una acción' in a or 'es una condición' in a for a in self.avisos('hoy')))

    def test_lo_que_sale_del_camino_va_al_lado(self):
        # el piloto de la 475: «Copiar y pegar en el chat» (la rama del token caducado) y «Abrir desde el disco» no
        # cabían al lado y los dos dibujantes los bajaron al eje con «una-columna»
        texto = (Path(__file__).parent / 'diagramas' / 'piloto-475.diagrama').read_text(encoding='utf-8')
        # (decisión 428: lo deducen las flechas, y «una-columna» es una marca obsoleta que se ignora con aviso)
        m = gd.modelo(gd.leer(texto))
        self.assertEqual(set(mo.fuera_del_camino(m)), {'copiar', 'disco'})
        self.assertIn('«opciones: una-columna»', m['obsoletas'])
        self.assertTrue(any('una-columna' in a and 'obsoleta' in a for a in gd.rotulos(m)))
        m['id'], m['exigir'] = 'p', True
        mo.dibujar(m, 'v')                   # sin errores que pidan acortar los rótulos (decisión 429)
        # el final del camino al que también se llega de una decisión no es una rama: «Devolver el resumen»
        m = gd.modelo(gd.leer((Path(__file__).parent / 'diagramas' / 'piloto-propuesta.diagrama').read_text(encoding='utf-8')))
        self.assertNotIn('resumen', mo.ramas_finales(m))

    def test_un_bucle_clave_por_un_camino_del_dibujo(self):
        # en el piloto, «num > enviar > num» no se podía declarar: de enviar a num hay un camino, no una flecha
        texto = (Path(__file__).parent / 'diagramas' / 'piloto-475.diagrama').read_text(encoding='utf-8')
        m = gd.modelo(gd.leer(texto.replace('  num > enviar' + chr(10) + '  tok > copiar', '  num > enviar > num' + chr(10) + '  tok > copiar', 1)))
        self.assertEqual(gd.concepto(m, Path('.'))[0], [])
        m = gd.modelo(gd.leer(texto.replace('  num > enviar' + chr(10) + '  tok > copiar', '  num > chat > num' + chr(10) + '  tok > copiar', 1)))
        self.assertTrue(any('el bucle «num → chat → num» no aparece: falta «chat > num»' in e for e in gd.concepto(m, Path('.'))[0]))

    def test_la_lectura_en_frio_solo_lo_que_se_ve(self):
        texto = gd.lectura(gd.modelo(gd.leer((Path(__file__).parent / 'diagramas' / 'piloto-hoy.diagrama').read_text(encoding='utf-8'))))
        self.assertTrue(texto.startswith('Glosario:'))
        self.assertIn('- Decidir qué tests lanzar (el subagente, sin mirar lo cambiado ni caché)', texto)
        self.assertIn('- Leer la salida entera → Relanzar lo que ya pasó: FALLA O CAMBIA', texto)
        self.assertNotIn('Que se vea', texto)                           # ni el objetivo
        self.assertNotIn('137.000 tokens en la SF', texto.split('Cajas:')[1])   # ni las fichas

    def test_el_encargo_de_la_lectura_en_frio_va_entero_en_su_archivo(self):
        datos = Path(__file__).parent / 'diagramas' / 'piloto-hoy.diagrama'
        with tempfile.TemporaryDirectory() as t:
            salida = Path(t) / '1.txt'
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(gd.main([str(datos), '--lectura', '-o', str(salida)]), 0)
            texto = salida.read_text(encoding='utf-8')
            self.assertIn('En dos frases, qué pasa', texto)
            self.assertIn('- Decidir qué tests lanzar', texto)
            self.assertNotIn('qué has visto primero', texto)                    # solo con la captura
            self.assertNotIn('Que se vea', texto)                               # ni el objetivo
            self.assertNotIn('piloto-hoy', texto)                               # ni de dónde sale
            con = gd.encargo_lectura('x', Path(t) / '1.png')
            self.assertIn('qué has visto primero', con)
            self.assertIn('1.png', con)

    def test_la_lectura_de_una_secuencia_dice_el_orden(self):
        texto = gd.lectura(gd.modelo(gd.leer(chr(10).join(['tipo: secuencia', 'nodos:', '  a: Uno', '  b: Dos', 'flechas:',
                                                           '  a > b: PIDE', '  b > a: DA']))))
        self.assertIn('Flechas, en orden:' + chr(10) + '1. Uno → Dos: PIDE' + chr(10) + '2. Dos → Uno: DA', texto)

    def test_un_estado_con_espacios_sale_entero_y_la_lectura_lo_dice(self):
        datos = chr(10).join(['tipo: secuencia', 'nodos:', '  a: Uno', '  b: Dos', 'flechas:',
                              '  a > b: PONER EN CURSO | estado=En curso', '  b > a: CERRAR | verde | estado=Cerradas por el dueño | discontinua'])
        m = gd.modelo(gd.leer(datos))
        self.assertEqual([f['estado'] for f in m['flechas']], ['En curso', 'Cerradas por el dueño'])
        self.assertIn('verde', m['flechas'][1]['clases'])
        self.assertIn('discontinua', m['flechas'][1]['clases'])
        texto = gd.lectura(m)
        self.assertIn('Uno → Dos: PONER EN CURSO (pasa a «En curso»)', texto)
        self.assertIn('Dos → Uno: CERRAR (pasa a «Cerradas por el dueño»)', texto)

    def test_un_estado_largo_se_dibuja_entero_y_dentro_del_dibujo(self):
        datos = chr(10).join(['tipo: secuencia', 'nodos:', '  a: Uno', '  b: Dos', '  c: Tres', '  d: Cuatro', 'flechas:',
                              '  a > b: PIDE | estado=En curso', '  a > d: CERRAR | estado=Cerradas por el propietario del proyecto'])
        html = figura_dibujada(dict(gd.modelo(gd.leer(datos)), id='p'))
        self.assertIn('→ En curso</text>', html)
        self.assertIn('→ Cerradas por el propietario del proyecto</text>', html)
        # en la horizontal, el que no cabe a la derecha de la última columna se pone a su izquierda
        largo = re.search(r'<text[^>]*d-estado[^>]*text-anchor="(\w+)"[^>]*>→ Cerradas', html)
        self.assertEqual(largo.group(1), 'end')
        corto = re.search(r'<text[^>]*d-estado[^>]*text-anchor="(\w+)"[^>]*>→ En curso', html)
        self.assertEqual(corto.group(1), 'start')

    def test_la_lectura_en_frio_trae_lo_de_fuera(self):
        texto = gd.lectura(gd.modelo(gd.leer((Path(__file__).parent / 'diagramas' / 'peticiones' / 'commits.diagrama').read_text(encoding='utf-8'))))
        de_fuera = texto.split('De fuera:')[1]
        self.assertIn('- Propietario → Juntar la tarea en un commit: CERRAR', de_fuera)
        self.assertIn('- Subagente → Hacer los commits de trabajo: MIENTRAS TRABAJA', de_fuera)


class Generador(unittest.TestCase):
    """El generador: datos breves → figura con su vertical y su horizontal, mismos ids, fichas y tema."""

    def figura(self, texto):
        m = gd.modelo(gd.leer(texto))
        m['id'] = 'p'
        return figura_dibujada(m)

    def test_hay_un_ejemplo_por_tipo(self):
        self.assertEqual({p.stem for p in EJEMPLOS}, set(gd.TIPOS))

    def test_las_dos_formas_con_los_mismos_ids(self):
        import re
        for ruta in EJEMPLOS:
            with self.subTest(ruta.stem):
                html = self.figura(ruta.read_text(encoding='utf-8'))
                self.assertNotIn('data-sin-h', html)                   # con horizontal, en todas las variantes
                svgs = re.findall(r'<svg .*?</svg>', html)
                ids = [sorted(set(re.findall(r'data-nodo="([\w-]+)"', x))) for x in svgs]
                self.assertEqual(ids[0], ids[1])
                self.assertIn('data-diagrama', html)
                self.assertIn('data-ficha=', html)
                self.assertIn('<div class="d-fichas" hidden>', html)   # las fichas, solo para el HUD: sin lista debajo
                self.assertNotIn('<details', html)
                for c in ('desplegadas', 'plegadas'):
                    for f in gd.SELECTORES['forma']:
                        self.assertIn(f'data-cajas="{c}" data-forma="{f}" class="vertical', html)

    def test_cajas_plegadas_y_croqueta(self):
        import re
        m = gd.modelo(gd.leer((SKILL / 'assets' / 'ejemplos' / 'estados.diagrama').read_text(encoding='utf-8')))
        m['id'] = 'p'
        for o in ('v', 'h'):
            with self.subTest(o):
                normal, plegada = mo.dibujar(m, o), mo.dibujar(m, o, 'plegadas')
                self.assertLess(plegada.H, normal.H)                       # más compacta, no solo sin texto
                self.assertLess(plegada.cajas['curso'].h, normal.cajas['curso'].h)
                self.assertNotIn('class="d-sb"', ''.join(plegada.nodos_svg))
                croqueta = mo.dibujar(m, o, 'desplegadas', 'croqueta')
                c, r = croqueta.cajas['curso'], croqueta.radio['curso']
                self.assertEqual(r, c.h / 2)
                # cada flecha que llega a una caja toca su borde redondeado: el extremo, dentro de la caja y a 2 o menos
                for d in re.findall(r'data-a="(\w+)" d="[^"]*L([\d.]+),([\d.]+)"', ''.join(croqueta.flechas)):
                    b, x, y = croqueta.cajas[d[0]], float(d[1]), float(d[2])
                    rr = croqueta.radio.get(d[0], 0)
                    if rr and b.x <= x <= b.r and (y <= b.cy):
                        # llega por arriba (al borde de arriba) o por la izquierda (al lado redondo)
                        dx = max(b.x + rr - x, x - (b.r - rr), 0)
                        arriba = b.y + rr - (rr * rr - min(dx, rr) ** 2) ** .5
                        dy = max(b.y + rr - y, y - (b.b - rr), 0)
                        izquierda = b.x + rr - (rr * rr - min(dy, rr) ** 2) ** .5
                        self.assertTrue(abs(y - (arriba - 2)) <= .6 or abs(x - (izquierda - 2)) <= .6, msg=d)

    def test_estados_como_la_sintesis(self):
        html = self.figura((SKILL / 'assets' / 'ejemplos' / 'estados.diagrama').read_text(encoding='utf-8'))
        self.assertIn('data-de="curso" data-a="cerr"', html)               # ENTREGAR desde En preparación
        self.assertIn('d-etiqueta d-b-verde', html)                         # botón sin color: verde
        self.assertIn('Desde en reparto o entregados', html)   # la mono la pone en mayúsculas
        self.assertIn('class="d-nota-c"', html)
        self.assertNotIn('d-b-verde">sin existencias', html)                # lo que hace sola no es un botón
        # ajustes por defecto nuevos, y cada caja con detalle, plegable sola
        for k, v in (('cajas', 'plegadas'), ('forma', 'redondeada'), ('borde', 'fino'), ('fondo', 'papel'),
                     ('recorrido', 'segundo'), ('lienzo', 'papel')):
            self.assertIn(f'data-d-{k}="{v}"', html)
        self.assertNotIn('d-no-tarjeta', html)
        self.assertIn('data-plegar="curso"', html)
        self.assertIn('class="d-sb d-plegado"', html)                       # el detalle de las plegadas, oculto
        self.assertIn('data-d-cajas="acordeon"', self.figura('opciones: cajas=acordeon\n' + (SKILL / 'assets' / 'ejemplos' / 'estados.diagrama').read_text(encoding='utf-8')))

    def test_recorrido_paso_a_paso(self):
        """El replay: cada paso, un nodo o una flecha con su porqué, en .d-pasos; la figura, en el modo recorrer."""
        html = self.figura((SKILL / 'assets' / 'ejemplos' / 'proceso.diagrama').read_text(encoding='utf-8'))
        self.assertIn('data-modo="recorrer"', html)
        self.assertIn('<div class="d-pasos" hidden><div data-paso-nodo="eleg">', html)
        self.assertIn('<div data-paso-de="dec" data-paso-a="no">Si algo falta', html)
        self.assertIn('«Recorrer» lo cuenta paso a paso', html)
        base = 'tipo: proceso\nnodos:\n  a: A\n  b: B\nflechas:\n  a > b\n'
        self.assertNotIn('data-modo', self.figura(base))
        for texto, trozo in ((base + 'recorrido:\n  b > a: no\n', 'la flecha «b > a»'),
                             (base + 'recorrido:\n  c: no\n', '«c: no»')):
            with self.subTest(trozo), self.assertRaises(gd.Error) as e:
                self.figura(texto)
            self.assertIn(trozo, str(e.exception))

    def test_avisos_de_lectura_al_generar(self):
        """El bucle de afinado: lo que se lee mal y se arregla en los datos sale al generar, con los nombres de sus cajas."""
        texto = '\n'.join(['tipo: proceso', 'nodos:', '  a: Pedir', '  b: Leer', '  c: Guardar', '  d: Enviar', 'flechas:',
                           '  inicio > a', '  a > b: | flujo', '  b > c: | flujo', '  c > d: | flujo', '  d > a: OTRA VEZ'])
        avisos = mo.avisos(dict(gd.modelo(gd.leer(texto)), id='p'))
        self.assertEqual([a for a in avisos if 'vuelta' in a], ['sube «Enviar → Pedir»: lo que sea una vuelta, con «vuelta» en sus datos'])
        self.assertFalse([a for a in avisos if 'cruce' in a or 'pantallas' in a or 'salen flechas' in a], avisos)
        avisos = mo.avisos(dict(gd.modelo(gd.leer(texto + ' | vuelta')), id='p'))
        self.assertFalse([a for a in avisos if 'sube' in a], avisos)          # una vuelta puede subir
        raiz = Path(__file__).resolve().parents[3]
        m = gd.modelo(gd.leer((raiz / 'sf' / 'informes' / 'diagramas' / 'flujo-audio-lupdub.diagrama').read_text(encoding='utf-8')))
        avisos = mo.avisos(dict(m, id='p'))
        self.assertTrue(any('cruces de flechas' in a for a in avisos), avisos)
        self.assertTrue(any('pantallas a 375: se pierde su origen de vista' in a for a in avisos), avisos)
        self.assertTrue(any(a.startswith('entre «MOTOR · VOCES» y «MOTOR · MEZCLA Y CADENA» salen flechas de 3 cajas') for a in avisos), avisos)

    def test_eje_con_entradas_frente_a_su_destino(self):
        """Decisión 326: el camino en una columna y cada nodo «lado» a la altura de su ancla; la flecha entre los dos,
        recta; un origen con tres o más al lado, en bus (sin zonas: con ellas, por niveles)."""
        texto = '\n'.join(['tipo: proceso', 'nodos:', '  ctl: Control | lado', '  a: Mezcla A', '  b: Filtro', '  c: Mezcla C',
                           '  va: Voz A | lado', '  vb: Voz B | lado', '  vc: Voz C | lado', '  acc: Acción | izquierda',
                           'flechas:', '  a > b: | flujo', '  b > c: | flujo', '  va > a', '  vb > b', '  vc > c',
                           '  ctl > va', '  ctl > vb', '  ctl > vc', '  acc > b'])
        m = gd.modelo(gd.leer(texto))
        m['id'] = 'p'
        for v in ('desplegadas', 'plegadas'):
            L = mo.dibujar(m, 'v', v)
            c = L.cajas
            self.assertEqual(len({c[n].x for n in 'abc'}), 1)                     # el eje, en una columna
            for lat, dest in (('va', 'a'), ('vb', 'b'), ('vc', 'c'), ('acc', 'b')):
                self.assertEqual(c[lat].cy, c[dest].cy, lat)                     # a la altura de su destino
            self.assertLess(c['acc'].r, c['b'].x)
            self.assertGreater(c['va'].x, c['a'].r)
            r = L.medidas
            self.assertEqual((r['cruces'], r['compartido'], r['por_caja']), (0, 0, []))
            caminos = {(f['de'], f['a']): p for f, p in L.caminos}
            self.assertEqual([len(p) for (f, p) in L.caminos if 'flujo' in f['clases']], [2, 2])   # el flujo, sin codos
            for e in (('va', 'a'), ('vb', 'b'), ('vc', 'c'), ('acc', 'b')):
                self.assertEqual(len(caminos[e]), 2, e)                           # rectas
            self.assertEqual(len({caminos[('ctl', n)][1][0] for n in ('vb', 'vc')}), 1)   # un solo tronco (va, justo debajo: recta)

    def test_sin_horizontal_lo_dice(self):
        """Si la horizontal no cabe ni con scroll (decisión 431), la figura lo apunta (data-sin-h) y trae el aviso para
        cuando se elija; si solo pasa de 960, se ofrece con scroll lateral."""
        pasos = lambda n: chr(10).join(['tipo: proceso', 'nodos:'] + [f'  n{i}: Paso número {i}' for i in range(n)]
                                       + ['flechas:'] + [f'  n{i} > n{i + 1}' for i in range(n - 1)])
        html = self.figura(pasos(9))
        self.assertNotIn('data-sin-h', html)
        self.assertIn('class="d-desliza d-h-scroll"', html)
        html = self.figura(pasos(30))                               # más de 4000 de ancho: no se ofrece
        self.assertRegex(html, r'data-sin-horizontal="no cabe en horizontal \(\d{4} &gt; 960\)"')
        self.assertIn('data-sin-h="desplegadas-redondeada desplegadas-croqueta plegadas-redondeada plegadas-croqueta"', html)
        self.assertIn('No cabe en horizontal a este ancho', html)
        self.assertNotIn('solo-estrecho', html)                     # la vertical se ve siempre
        html = self.figura((SKILL / 'assets' / 'ejemplos' / 'estados.diagrama').read_text(encoding='utf-8'))
        self.assertNotIn('data-sin-h', html)

    def test_presupuesto_recomendado_y_completo(self):
        import contextlib
        import io
        base = ['tipo: proceso', 'nodos:'] + [f'  n{i}: N{i}' for i in range(11)]
        for ops, trozo in (([], '¿Dos diagramas'), (['opciones: completo'], 'completo, como piden los datos')):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                m = gd.modelo(gd.leer(chr(10).join(ops + base)))
            self.assertIn(trozo, err.getvalue())
            self.assertEqual(m['completo'], bool(ops))

    def test_orden_de_la_zona_serpentina_y_plegadas_compactas(self):
        nl = chr(10)
        m = gd.modelo(gd.leer(nl.join(['tipo: arquitectura', 'nodos:', '  a: Uno', '  b: Dos', '  c: Tres', 'zonas:', '  z: Z | c, b, a'])))
        m['id'] = 'p'
        L = mo.dibujar(m, 'v')
        orden = sorted('abc', key=lambda n: (L.cajas[n].y, L.cajas[n].x))
        self.assertEqual(orden, ['c', 'b', 'a'])                       # manda el orden de la zona, no el de los nodos
        cadena = ['tipo: arquitectura', 'nodos:'] + [f'  n{i}: Paso {i}' for i in range(6)] + ['zonas:', '  z: Z | ' + ', '.join(f'n{i}' for i in range(6)),
                                                                                             'flechas:'] + [f'  n{i} > n{i + 1}' for i in range(5)]
        m = gd.modelo(gd.leer(nl.join(cadena)))
        m['id'] = 'p'
        L = mo.dibujar(m, 'v')
        c = L.cajas
        filas = sorted({c[n].y for n in c})
        self.assertGreater(len(filas), 1)
        fila = lambda y: sorted((n for n in c if c[n].y == y), key=lambda n: c[n].x)
        uno, dos = fila(filas[0]), fila(filas[1])
        self.assertEqual(uno, sorted(uno))                              # la primera fila, de izquierda a derecha
        self.assertEqual(dos, sorted(dos, reverse=True))                # la segunda, de vuelta: serpentina
        self.assertEqual(c[uno[-1]].x, c[dos[-1]].x)                     # el paso de fila, recto hacia abajo
        Lp = mo.dibujar(m, 'v', 'plegadas')
        self.assertLessEqual(Lp.cajas['n0'].h, 48)                       # plegada: 40 de alto (47 en la vertical)

    def test_etiquetas_junto_a_su_tramo_y_un_carril_por_flecha(self):
        """En los ejemplos, cada etiqueta junto a su flecha y ningún tramo compartido entre flechas de orígenes y destinos
        distintos, ni cruces."""
        for t in ('estados', 'proceso', 'arquitectura', 'piezas'):
            m = gd.modelo(gd.leer((SKILL / 'assets' / 'ejemplos' / f'{t}.diagrama').read_text(encoding='utf-8')))
            m['id'] = 'p'
            for o in ('v', 'h'):
                L = mo.dibujar(m, o)
                r = L.medidas
                self.assertEqual((r['lejos'], r['compartido'], r['cruces']), ([], 0, 0), (t, o))

    ORDEN = ['tipo: proceso', 'nodos:', '  diff: Qué cambió | git diff contra develop', '  elegir: Elegir | reglas del proyecto',
                 '  huella: Huella | ¿ya pasó así? | dec', '  lanzar: Lanzar a la vez | pruebas en trozos',
                 '  resumen: Resumen | pocas líneas · solo lo que falla', '  registro: Registro | la salida entera | externo',
                 'flechas:', '  inicio > diff', '  diff > elegir: ARCHIVOS', '  elegir > huella: COMPROBACIONES', '  huella > lanzar: CAMBIÓ',
                 '  huella > resumen: IGUAL | verde', '  lanzar > resumen: RESULTADOS', '  lanzar > registro: SALIDAS ENTERAS | discontinua']

    def test_una_rama_lateral_va_al_lado_de_su_paso(self):
        """Una caja que cuelga de un paso del medio no va al fondo: el generador prueba una columna más y se queda con
        la que mejor se lee (el diagrama «Una sola orden por vuelta»)."""
        m = gd.modelo(gd.leer(chr(10).join(self.ORDEN)))
        m['id'] = 'p'
        self.assertEqual(mo.ramas_laterales(m), ['registro'])
        for v in ('desplegadas', 'plegadas'):
            L = mo.dibujar(m, 'v', v)
            c = L.cajas
            self.assertEqual(c['registro'].cy, c['lanzar'].cy)
            self.assertGreater(c['registro'].x, c['lanzar'].r)
            r = L.medidas
            self.assertEqual((r['aisladas'], r['cruces']), ([], 0))
        L = mo.dibujar(m, 'h')
        self.assertGreater(L.cajas['registro'].y, L.cajas['lanzar'].b)      # en la horizontal, debajo de su paso
        m1 = gd.modelo(gd.leer(chr(10).join(['opciones: una-columna'] + self.ORDEN)))
        m1['id'] = 'p'
        L = mo.dibujar(m1, 'v')
        self.assertEqual(L.cajas['registro'].cy, L.cajas['lanzar'].cy)     # «una-columna», obsoleta: se ignora

    def test_zonas_dentro_de_zonas_flecha_a_una_zona_acciones_y_previsto(self):
        texto = chr(10).join(['tipo: proceso', 'nodos:', '  ctl: Control | lado', '  a: Mezcla A', '  b: Filtro', '  c: Mezcla C', '  d: Salida',
                              '  va: Voz A | lado', '  vb: Voz B | lado | previsto', '  acc: Reiniciar | accion', '  acg: Guardar | accion',
                              'zonas:', '  motor: MOTOR | cad, d', '  cad: CADENA | a, b, c', '  voces: VOCES | va, vb',
                              'flechas:', '  a > b: | flujo', '  b > c: | flujo', '  c > d: | flujo', '  va > a', '  vb > b: | previsto',
                              '  ctl > va', '  acc > cad', '  acg > d'])
        m = gd.modelo(gd.leer(texto))
        m['id'] = 'p'
        self.assertEqual(m['zonas'], [('MOTOR', ['a', 'b', 'c', 'd']), ('VOCES', ['va', 'vb'])])
        self.assertEqual(m['subzonas'], [('CADENA', ['a', 'b', 'c'])])
        self.assertEqual([mo.preparar(m)[k] for k in ('zonas', 'subzonas')], [[['MOTOR', ['a', 'b', 'c', 'd']], ['VOCES', ['va', 'vb']]], [['CADENA', ['a', 'b', 'c']]]])
        figura_dibujada(m)                                                      # cada vista, verificada (428)
        L = mo.dibujar(m, 'v')                                                  # todo abierto: las de dentro, también
        c = L.cajas
        self.assertEqual(set(c), set(m['nodos']))
        svg = L.svg
        self.assertEqual(sorted(re.findall(r'class="d-zona-g"[^>]*data-nombre="([^"]+)"', svg)), ['CADENA', 'MOTOR', 'VOCES'])
        cad = L.marcos[L.zid('CADENA')]
        self.assertTrue(all(cad.x < c[n].x and c[n].r < cad.r and cad.y < c[n].y and c[n].b < cad.b for n in 'abc'))
        fin = [p[-1] for f, p in L.caminos if f['a'] not in m['nodos']]         # la flecha a una zona, a su carpeta
        self.assertTrue(any(abs(x - cad.x) <= 2 or abs(x - cad.r) <= 2 or abs(y - cad.y) <= 2 for x, y in fin), fin)
        self.assertIn('accion', re.search(r'<g data-nodo="acc" class="([^"]*)"', svg).group(1))
        self.assertIn('previsto', re.search(r'<g data-nodo="vb" class="([^"]*)"', svg).group(1))
        with self.assertRaisesRegex(gd.Error, 'usa una zona'):            # sin corchetes (decisión 420)
            gd.modelo(gd.leer(texto.replace('zonas:', 'corchetes:' + chr(10) + '  mez: Mezcladores | a, b, c' + chr(10) + 'zonas:')))
        with self.assertRaisesRegex(gd.Error, 'dentro de dos zonas'):
            gd.modelo(gd.leer(texto.replace('  voces: VOCES | va, vb', '  voces: VOCES | va, vb, cad')))

    ANILLO = ['tipo: proceso', 'nodos:', '  acc: Cambiar | accion', '  f: Ficha | lado', '  p: Programador | lado', '  c: Cola | lado',
              '  v: Voz', '  m: Mezcla', '  s: Salida', '  g: Ganancia', '  r: Reloj | lado',
              'zonas:', '  ctl: CONTROL | f, p, c', '  mot: MOTOR | v, m, s', '  esc: ESCUCHA | g, r',
              'flechas:', '  acc > f', '  f > p', '  p > c', '  c > v', '  v > m: | flujo', '  m > s: | flujo', '  s > g: 1 × 128 | flujo',
              '  g > r', '  r > p: PIDE | vuelta']

    def test_las_marcas_de_forma_son_obsoletas_y_el_anillo_va_por_niveles(self):
        """«anillo:», «columnas:» y «una-columna», obsoletas (decisión 428): se ignoran con un aviso. Con carpetas, la
        figura va por niveles (483): una vista por cada combinación de abiertas; empieza con las de más de un elemento (597)."""
        for extra in ('anillo: mot, esc, ctl', 'columnas: ctl | otra', 'opciones: una-columna'):
            fijo = gd.modelo(gd.leer(chr(10).join([extra] + self.ANILLO)))
            self.assertEqual(len(fijo['obsoletas']), 1 + 4, extra)     # la marca y los cuatro «lado» de los nodos
        m = gd.modelo(gd.leer(chr(10).join(self.ANILLO)))
        m['id'] = 'p'
        html = figura_dibujada(m)
        self.assertRegex(html, r'class="d-vista" data-vista="todo">')
        for v in ('cerrado', 'b0', 'b1', 'b2', 'b0-1', 'b1-2'):
            self.assertRegex(html, f'class="d-vista" data-vista="{v}" hidden>')
        self.assertIn('data-nodo="_b1"', html)
        self.assertIn('data-ficha="_b0"', html)
        self.assertNotIn('data-bloques', html)

    CADENA = ['tipo: proceso', 'nodos:', '  a1: Pedir', '  a2: Enviar', '  b1: Validar', '  b2: Encolar', '  c1: Procesar', '  c2: Responder',
              'zonas:', '  za: CLIENTE | a1, a2', '  zb: SERVIDOR | b1, b2', '  zc: TRABAJADOR | c1, c2',
              'flechas:', '  inicio > a1', '  a1 > a2', '  a2 > b1: PETICIÓN | flujo', '  b1 > b2', '  b2 > c1: TAREA | flujo', '  c1 > c2']
    PARCIAL = CADENA[:8] + ['  d1: Archivar'] + CADENA[8:11] + ['  zd: ARCHIVO | d1'] + CADENA[11:] + ['  c2 > a1: AVISO | vuelta', '  c2 > d1: COPIA']
    P475 = Path(__file__).parent / 'diagramas' / 'piloto-475-zonas.diagrama'

    def test_ida_y_vuelta_y_ciclos_sin_cajas_atravesadas(self):
        """Pares con ida y vuelta, ciclos de todas las carpetas o de algunas: por niveles, con todo abierto, ninguna
        flecha cruza una caja."""
        casos = {'un par doble': self.CADENA + ['  c2 > b1: HECHO | vuelta'],
                 'todos dobles': self.CADENA + ['  c2 > b1: HECHO | vuelta', '  b1 > a1: RESPUESTA | vuelta'],
                 'ciclo de algunos con una rama': self.PARCIAL, 'anillo completo': self.ANILLO,
                 'piloto 475': self.P475.read_text(encoding='utf-8').splitlines()}
        for nombre, lineas in casos.items():
            for o in 'vh':
                with self.subTest(nombre, o=o):
                    m = gd.modelo(gd.leer(chr(10).join(lineas)))
                    m['id'] = 'p'
                    L = mo.dibujar(m, o)
                    self.assertEqual(L.medidas['por_caja'], [])

    def test_cada_zona_una_sola_carpeta(self):
        # el piloto de la 475 (en vertical y abiertos): la vuelta partía sf_proxy y la página en dos carpetas cada una
        m = gd.modelo(gd.leer(self.P475.read_text(encoding='utf-8')))
        m['id'] = 'p'
        L = mo.dibujar(m, 'v')
        c = L.cajas
        marco = lambda *ns: [r for r in L.zonas_rc if all(r.x <= c[n].x and c[n].r <= r.r and r.y <= c[n].y and c[n].b <= r.b for n in ns)]
        self.assertTrue(marco('ctl', 'rech', 'lin', 'guard'))
        self.assertTrue(marco('env', 'est'))
        self.assertTrue(marco('chat', 'reg'))
        html = figura_dibujada(m)
        for svg in html.split('<svg')[1:]:
            nombres = re.findall(r'class="[^"]*d-zona-n"[^>]*>([^<]+)<', svg)
            self.assertEqual(len(nombres), len(set(nombres)), nombres)

    def test_requiebros_de_un_flujo_lineal_con_sitio(self):
        R = mo.R
        cajas = {'a': R(20, 20, 100, 40), 'b': R(20, 90, 100, 40), 'c': R(150, 90, 100, 40)}
        zona = [R(8, 8, 400, 140)]
        self.assertEqual(mo.requiebros(cajas, zona, [('a', 'b'), ('b', 'c')]), ['a → b → c'])
        recta = dict(cajas, c=R(20, 160, 100, 40))
        self.assertEqual(mo.requiebros(recta, [R(8, 8, 400, 220)], [('a', 'b'), ('b', 'c')]), [])
        self.assertEqual(mo.requiebros(cajas, [R(8, 8, 250, 140)], [('a', 'b'), ('b', 'c')]), [])   # no cabe recta

    def test_recorrido_por_defecto_lo_nuevo_y_zonas_que_se_pliegan(self):
        texto = chr(10).join(['tipo: proceso', 'nodos:', '  a: Uno', '  b: Dos | nuevo', '  c: Tres', 'zonas:', '  z: ZONA | a, b, c',
                              'flechas:', '  a > b: | flujo', '  b > c: | flujo'])
        m = gd.modelo(gd.leer(texto))
        m['id'] = 'p'
        self.assertEqual([p['nodo'] for p in mo.preparar(m)['recorrido']], ['a', 'b', 'c'])      # el del concepto que fluye
        html = figura_dibujada(m)
        self.assertIn('data-modo="recorrer"', html)
        self.assertIn('class="d-nodo nuevo"', html)
        self.assertIn('d-nuevo', html)
        self.assertIn('class="d-zona-g" data-zona="0"', html)
        self.assertIn('class="d-tapa" data-zona="0"', html)

    def test_lo_concretado_se_comprueba_antes_de_dibujar(self):
        """Decisión 428: antes de dibujar, solo errores de lo concretado (una caja en dos carpetas, una carpeta vacía,
        «inicio» a una zona); una decisión con menos de dos salidas, aviso."""
        base = ['tipo: proceso', 'nodos:', '  a: Leer la orden', '  b: Lanzar las pruebas', '  d: ¿Pasan? | dec', 'flechas:',
                '  inicio > a', '  a > b', '  b > d', '  d > a: NO | vuelta']
        m = gd.modelo(gd.leer(chr(10).join(base)))
        self.assertTrue(any('«¿Pasan?» es una decisión con una sola salida' in x for x in gd.rotulos(m)))
        sin_d = [x for x in base if not x.startswith('  d > a')]
        self.assertTrue(any('«¿Pasan?» es una decisión con ninguna salida' in x for x in gd.rotulos(gd.modelo(gd.leer(chr(10).join(sin_d))))))
        a_zona = [x.replace('inicio > a', 'inicio > x') for x in base]
        for datos, error in ((base + ['zonas:', '  x: X | a, b', '  y: Y | b, d'], '«b» va en dos carpetas'),
                             (base + ['zonas:', '  x: X | a, b, d', '  y: Y |'], 'la zona «y» está vacía'),
                             (a_zona + ['zonas:', '  x: X | a, b, d'], '«inicio» va a un nodo')):
            with self.assertRaisesRegex(gd.Error, error):
                gd.modelo(gd.leer(chr(10).join(datos)))
        # una caja en una zona y en la de dentro, sí
        gd.modelo(gd.leer(chr(10).join(base + ['zonas:', '  x: X | a, y', '  y: Y | b, d'])))

    def test_si_una_vista_no_cabe_en_la_vertical_es_un_fallo_de_la_skill(self):
        """Por niveles (483): cada vista de la figura tiene que caber en la vertical; si una no cabe, es un fallo de la
        skill, que dice cuál."""
        # sin sitio para el nombre de una de sus cajas, que es una sola palabra
        texto = chr(10).join(['tipo: proceso', 'nodos:', '  a: Pedir', '  b: ' + 'Internacionalizaciónautomáticamente' * 2, 'zonas:', '  x: CLIENTE | a',
                              '  y: SERVIDOR | b', 'flechas:', '  inicio > a', '  a > b'])
        with self.assertRaisesRegex(gd.Error, '^fallo de la skill: con «SERVIDOR» abiertas, no cabe en la vertical'):
            figura_dibujada(dict(gd.modelo(gd.leer(texto)), id='t'))

    def test_las_flechas_corren_con_aire_junto_a_los_bordes(self):
        """Encargo del propietario (483): un tramo que corre junto al borde de una caja o de una carpeta queda a 6 o más
        de él; pegado, se confunde con el borde (la flecha SÍ · LÍNEA junto a SF_PROXY)."""
        m = gd.modelo(gd.leer((Path(__file__).parent / 'diagramas' / 'piloto-475-actores-4.diagrama').read_text(encoding='utf-8')))
        m['id'] = 't'
        L = mo.dibujar(m, 'v')
        bordes = [(r.x, r.y, r.b) for r in L.zonas_rc + list(L.cajas.values())] + [(r.r, r.y, r.b) for r in L.zonas_rc + list(L.cajas.values())]
        for f, pts in L.caminos:
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                if x1 != x2 or abs(y2 - y1) < 12:
                    continue
                for x, ya, yb in bordes:
                    solapa = min(max(y1, y2), yb) - max(min(y1, y2), ya)
                    self.assertFalse(solapa >= 12 and .75 < abs(x1 - x) < 6, (f['de'], f['a'], x1, x))

    def test_la_horizontal_que_no_cabe_va_con_scroll_y_con_sus_carpetas(self):
        """Decisión 431: las carpetas son concepto, también en horizontal; si la horizontal no cabe en 960, se dibuja más
        ancha, con scroll lateral dentro de la figura, y por defecto se ve la vertical."""
        m = gd.modelo(gd.leer((Path(__file__).parent / 'diagramas' / 'piloto-475-actores-4.diagrama').read_text(encoding='utf-8')))
        m['id'] = 't'
        L = mo.dibujar(dict(m), 'h')
        self.assertTrue(L.scroll)
        self.assertGreater(L.W, 960)
        self.assertEqual(len(L.capa_zonas), len(m['zonas']))                  # cada carpeta, una vez
        html = figura_dibujada(dict(m))
        self.assertIn('class="d-desliza d-h-scroll"', html)
        self.assertIn('vertical d-v-scroll', html)
        self.assertNotIn('solo-ancho', html)

    def test_la_fila_horizontal_dibuja_sus_carpetas(self):
        """Decisión 431: en la fila horizontal, cada zona es su carpeta, una vez, alrededor de sus cajas y de ninguna otra."""
        L = mo.dibujar(dict(gd.modelo(gd.leer(chr(10).join(['tipo: proceso', 'nodos:', '  a: Recibir el pedido', '  b: Comprobar el stock',
                                                       '  c: Reservar', '  d: Enviar', 'zonas:', '  z: ALMACÉN | b, c', 'flechas:',
                                                       '  a > b', '  b > c', '  c > d']))), id='f'), 'h')
        self.assertEqual(list(L.capa_zonas), ['z'])
        z, c = L.zonas_rc[0], L.cajas
        self.assertTrue(all(z.x < c[n].x and c[n].r < z.r and z.y < c[n].y and c[n].b < z.b for n in 'bc'))
        self.assertFalse(any(z.corta(c[n]) for n in 'ad'))

    def test_despues_de_dibujar_se_verifica_lo_concretado(self):
        """Decisión 428 (paso 6): lo dibujado frente a lo concretado; lo que falte o se salga de su carpeta, fallo de la skill."""
        texto = chr(10).join(['tipo: proceso', 'nodos:', '  a: Recibir el pedido', '  b: Comprobar el stock', '  c: Reservar',
                              '  d: Enviar', 'zonas:', '  z: ALMACÉN | b, c', 'flechas:', '  inicio > a', '  a > b', '  b > c', '  c > d'])
        m = dict(gd.modelo(gd.leer(texto)), id='f')
        for o in 'vh':
            mo.verificar(mo.dibujar(m, o))                                  # bien dibujado, nada que decir
        L = mo.dibujar(m, 'v')
        with self.assertRaisesRegex(gd.Error, 'fallo de la skill: «Enviar» no se dibuja'):
            mo.verificar(L, quita='d')
        L = mo.dibujar(m, 'v')
        with self.assertRaisesRegex(gd.Error, 'fallo de la skill: la flecha «.*» no se dibuja'):
            mo.verificar(L, quita='flecha')
        L = mo.dibujar(m, 'v')
        z = L.marcos['z']
        with self.assertRaisesRegex(gd.Error, 'fallo de la skill: «Reservar» queda fuera de su carpeta «ALMACÉN»'):
            mo.verificar(L, cajas={'c': mo.R(z.r + 20, z.y, 100, 40)})
        L = mo.dibujar(m, 'v')
        with self.assertRaisesRegex(gd.Error, 'fallo de la skill: «Recibir el pedido» queda en la carpeta «ALMACÉN», que no es la suya'):
            mo.verificar(L, cajas={'a': mo.R(L.marcos['z'].x + 4, L.marcos['z'].y + 4, 40, 20)})

    def test_ningun_mensaje_pide_cambiar_los_datos_para_que_quepa(self):
        """Decisión 428 (paso 7): la colocación es de la skill; lo que no sabe dibujar es un fallo suyo, no un cambio en los
        datos (solo un rótulo que no cabe en su caja se acorta)."""
        for ruta in (SKILL / 'assets' / 'motor.js', SKILL / 'scripts' / 'generar_diagrama.py', SKILL / 'scripts' / 'comprobar_diagramas.py'):
            texto = ruta.read_text(encoding='utf-8')
            for pide in ('menos vueltas', 'una columna menos', 'nombres más cortos', 'revisa el orden', 'revisa qué nodos',
                         'acorta sus nombres', 'acorta los rótulos', 'en otra columna?', 'en los datos?'):
                self.assertNotIn(pide, texto, (ruta.name, pide))
        m = gd.modelo(gd.leer((Path(__file__).parent / 'diagramas' / 'piloto-sin-propuesta.diagrama').read_text(encoding='utf-8')))
        m['id'] = 's'
        with self.assertRaisesRegex(gd.Error, r'^fallo de la skill: no sabe dibujar la vertical \((?!fallo)'):
            figura_dibujada(m)

    def test_primero_las_carpetas_su_grafo_sus_capas_y_sus_carriles(self):
        """Decisión 435, paso 1 (con la 437): cada carpeta, un nodo; los flujos entre carpetas, un carril por par y sentido
        con su etiqueta; las carpetas, por capas en el orden de los flujos; el esqueleto, sin cruces ni errores."""
        raiz = Path(__file__).resolve().parents[3]
        m = gd.modelo(gd.leer((raiz / 'sf' / 'informes' / 'diagramas' / 'flujo-audio-lupdub.diagrama').read_text(encoding='utf-8')))
        m['id'] = 'l'
        g = mo.carpetas(m)
        self.assertEqual([g.nodos[n]['nombre'] for n in g.orden], ['ACCIONES', 'CONTROL', 'MOTOR · VOCES', 'MOTOR · MEZCLA Y CADENA', 'ESCUCHA · WEB'])
        self.assertEqual(sorted(len(v) for v in g.carriles.values()), [1, 1, 1, 2, 4, 4])
        self.assertEqual([g.capas[n] for n in g.orden], [0, 1, 2, 3, 4])
        for o in 'vh':
            L = mo.esqueleto(m, o)
            self.assertEqual(len(L.caminos), 6)                                 # un carril por par y sentido
            self.assertIn('EVENTOS A LAS VOCES', [f['etiqueta'].split(' · ')[0] for f, _ in L.caminos])   # su descripción (439)
            r = L.medidas
            self.assertEqual((r['cruces'], r['por_caja']), (0, []), o)
        self.assertTrue(mo.esqueleto(m, 'h').scroll)
        # sin descripción, la etiqueta sale de las de sus flujos, sin inventar; con varios, cuántos si cabe
        sin = dict(m, carriles={})
        etq = sorted(f['etiqueta'] for f, _ in mo.esqueleto(sin, 'h').caminos)
        self.assertEqual(etq, ['', '1 × 128', '2 flujos', '4 flujos', '4 flujos', 'PIDE 128'])
        base = ['tipo: proceso', 'nodos:', '  a: Uno', '  b: Dos', 'zonas:', '  x: X | a', '  y: Y | b', 'flechas:', '  a > b']
        m2 = gd.modelo(gd.leer(chr(10).join(base + ['carriles:', '  x > y: LO QUE PASA'])))
        self.assertEqual(m2['carriles'], {('x', 'y'): 'LO QUE PASA'})
        self.assertEqual([f['etiqueta'] for f, _ in mo.esqueleto(dict(m2, id='l'), 'v').caminos], ['LO QUE PASA'])
        for mal, error in (('  y > x: AL REVÉS', 'de «y» a «x» no va ningún flujo'), ('  x > z: NADA', '«z» no es una carpeta'),
                           ('  x y: SIN FLECHA', 'carpeta > carpeta: descripción')):
            with self.assertRaisesRegex(gd.Error, error):
                gd.modelo(gd.leer(chr(10).join(base + ['carriles:', mal])))

    def test_la_carpeta_cerrada_dice_que_hace_y_las_etiquetas_caben_sin_estirar(self):
        """Decisión 440: la carpeta cerrada enseña su descripción («id: NOMBRE | cajas | descripción»), en las líneas
        que pida, y cuántas cajas en su fila aparte; sin ella, aviso de datos, sin inventarla. Cada etiqueta de carril, junto a su carril, en varias
        líneas antes que crecer: la vertical de LupDub no se estira (674 sin descripciones de carpeta)."""
        raiz = Path(__file__).resolve().parents[3]
        m = gd.modelo(gd.leer((raiz / 'sf' / 'informes' / 'diagramas' / 'flujo-audio-lupdub.diagrama').read_text(encoding='utf-8')))
        m['id'] = 'l'
        L = mo.esqueleto(m, 'v')
        subs = [n['sub'] for n in L.nodos.values()]
        self.assertEqual(subs[0], 'Lo que el usuario pide\n3 pasos ▸')
        self.assertTrue(all(not s[0].isdigit() and ' · ' not in s for s in subs), subs)
        filas = re.findall(r'class="d-bloque-s"[^>]*>([^<]*)<', L.nodos_de['_b4'])
        self.assertEqual(filas[-1], '6 pasos ▸')                                # en su fila, no pegado a la descripción
        self.assertGreater(len(filas), 2)
        for f, c in L.rotulos:                                                  # junto a su carril, a 16 como mucho
            pts = next(p for g, p in L.caminos if g is f)
            muestra = [(x0 + (x1 - x0) * t / 20, y0 + (y1 - y0) * t / 20) for (x0, y0), (x1, y1) in zip(pts, pts[1:]) for t in range(21)]
            d = min(max(c.x - x, 0, x - c.r) + max(c.y - y, 0, y - c.b) for x, y in muestra)
            self.assertLessEqual(d, 16, f['etiqueta'])
        sin = dict(m, zona_desc={})
        self.assertEqual(round(mo.esqueleto(sin, 'v').H), 674)                  # sin crecer por las etiquetas
        self.assertTrue(any(len(x) > 1 for x in mo.esqueleto(sin, 'h').etiquetas if x.count('<text') > 1))
        base = ['tipo: proceso', 'nodos:', '  a: Uno', '  b: Dos', 'flechas:', '  a > b']
        m2 = gd.modelo(gd.leer(chr(10).join(base[:4] + ['zonas:', '  x: X | a | Lo primero', '  y: Y | b'] + base[4:])))
        self.assertEqual(m2['zona_desc'], {'X': 'Lo primero'})
        self.assertEqual([a for a in gd.rotulos(m2) if 'no dice qué hace' in a],
                         ['la carpeta «Y» no dice qué hace: «y: Y | … | descripción» en «zonas:»'])

    def test_la_carpeta_abierta_en_su_sitio_con_sus_cajas_y_sus_flujos_internos(self):
        """Decisión 441: una carpeta del esqueleto se abre en su sitio, con sus cajas y sus flujos de dentro; los carriles entre carpetas, como en el esqueleto, desde su borde. Cada elemento, una vez; sin
        cruces; lo de alrededor se recoloca; los huecos sin etiqueta, los justos."""
        raiz = Path(__file__).resolve().parents[3]
        for ruta in (raiz / 'sf' / 'informes' / 'diagramas' / 'flujo-audio-lupdub.diagrama',
                     raiz / 'plugins' / 'sf' / 'tests' / 'diagramas' / 'piloto-475-actores-4.diagrama'):
            m = gd.modelo(gd.leer(ruta.read_text(encoding='utf-8')))
            m['id'] = 'c'
            nz = len(m['zonas'])
            for o in 'vh':
                cerrado = mo.esqueleto(m, o)
                carriles = sorted((f['de'], f['a']) for f, _ in cerrado.caminos)
                for ab in [(z,) for z in range(nz)] + [tuple(range(nz))]:
                    L = mo.esqueleto(m, o, abiertas=ab)
                    dentro = {n for z in ab for n in m['zonas'][z][1]}
                    self.assertEqual(set(L.cajas) & set(m['nodos']), dentro, (o, ab))          # sus cajas, y solo ellas
                    internos = sorted((f['de'], f['a']) for f in m['flechas'] if f['de'] in dentro and f['a'] in dentro
                                      and any(f['de'] in m['zonas'][z][1] and f['a'] in m['zonas'][z][1] for z in ab))
                    dibujados = [(f['de'], f['a']) for f, _ in L.caminos]
                    entre = [c for c in carriles if not {f'_b{z}' for z in ab} >= set(c)]         # los carriles que quedan
                    for f in internos + entre:
                        self.assertEqual(dibujados.count(f), 1, (o, ab, f))                     # cada uno, una vez
                    abiertas = {m['zonas'][z][0] for z in ab}                                       # su marco, el de su zona
                    self.assertEqual(set(L.marcos), {z for z, n in m['zona_nombre'].items() if n in abiertas}, (o, ab))
                    r = L.medidas
                    self.assertEqual(r['por_caja'], [], (o, ab))
                    if o == 'v':
                        self.assertGreater(L.H, cerrado.H)                                        # lo de alrededor, recolocado
        # los huecos sin etiqueta, los justos: «MOTOR · VOCES» abierta, sus cuatro cajas sin flujos entre ellas, a 20
        m = gd.modelo(gd.leer((raiz / 'sf' / 'informes' / 'diagramas' / 'flujo-audio-lupdub.diagrama').read_text(encoding='utf-8')))
        m['id'] = 'c'
        L = mo.esqueleto(m, 'v', abiertas=(2,))
        ys = sorted((L.cajas[n].y, L.cajas[n].b) for n in m['zonas'][2][1])
        self.assertEqual({round(b2[0] - b1[1]) for b1, b2 in zip(ys, ys[1:])}, {20})

    def test_las_uniones_con_una_carpeta_abierta_el_dibujo_completo(self):
        """Decisiones 443 y 444: con una carpeta abierta sola (cualquiera), cada flujo de sus carriles sale de su caja (o
        llega a ella) y sigue por el carril hasta el borde de la otra carpeta; los carriles, como en el esqueleto; las
        cajas de la carpeta, todas del mismo ancho. Sin cajas atravesadas."""
        raiz = Path(__file__).resolve().parents[3]
        for ruta in (raiz / 'sf' / 'informes' / 'diagramas' / 'flujo-audio-lupdub.diagrama',
                     raiz / 'plugins' / 'sf' / 'tests' / 'diagramas' / 'piloto-475-actores-3.diagrama'):
            m = gd.modelo(gd.leer(ruta.read_text(encoding='utf-8')))
            m['id'] = 'u'
            for o in 'vh':
                carriles = sorted((f['de'], f['a']) for f, _ in mo.esqueleto(m, o).caminos if f['de'] != 'inicio')
                for z, (_, ids) in enumerate(m['zonas']):
                    L = mo.esqueleto(m, o, abiertas=(z,))
                    un, dentro = f'_b{z}', set(ids)
                    cruzan = [f for f in m['flechas'] if f['de'] != 'inicio' and (f['de'] in dentro) != (f['a'] in dentro)]
                    uniones = sorted((f['de'], f['a']) for f, _ in L.caminos if un in (f['de'], f['a']) and not
                                     (f['de'].startswith('_b') and f['a'].startswith('_b')))
                    esperadas = sorted((f['de'], un) if f['de'] in dentro else (un, f['a']) for f in cruzan)
                    # cada flujo, desde su caja; varios de una caja por el mismo carril, una sola unión (sin trazos
                    # iguales uno encima de otro)
                    self.assertEqual(sorted(set(uniones)), sorted(set(esperadas)), (ruta.name, o, z))
                    for f, pts in L.caminos:                                                    # que sale de su borde
                        caja = f['de'] if f['a'] == un else f['a'] if f['de'] == un else None
                        if caja in dentro:
                            c, q = L.cajas[caja], pts[0] if f['a'] == un else pts[-1]
                            self.assertTrue(min(abs(q[0] - c.x), abs(q[0] - c.r), abs(q[1] - c.y), abs(q[1] - c.b)) <= 3, (caja, q))
                    self.assertEqual(sorted((f['de'], f['a']) for f, _ in L.caminos if f['de'].startswith('_b') and f['a'].startswith('_b')),
                                     carriles)                                                  # los carriles, como estaban
                    self.assertEqual(len({round(L.cajas[n].w) for n in ids if n in L.cajas}), 1)   # el mismo ancho (443)
                    self.assertEqual(L.medidas['por_caja'], [], (ruta.name, o, z))
        m = gd.modelo(gd.leer((raiz / 'sf' / 'informes' / 'diagramas' / 'flujo-audio-lupdub.diagrama').read_text(encoding='utf-8')))
        m['id'] = 'u'
        for o in 'vh':                # la primera carpeta, la que revisa el propietario: sin cruces
            L = mo.esqueleto(m, o, abiertas=(0,))
            self.assertEqual(L.medidas['cruces'], 0, o)

    def test_varias_carpetas_abiertas_par_a_par_caja_a_caja(self):
        """Decisión 445: entre dos abiertas, el carril se desdobla en sus flujos: cada uno, de su caja a la suya, con
        su etiqueta y el trazo de un flujo; entre abierta y cerrada, las uniones (444); entre dos cerradas, el carril.
        Con dos vecinas, con tres y con todas abiertas."""
        raiz = Path(__file__).resolve().parents[3]
        ruta = raiz / 'sf' / 'informes' / 'diagramas' / 'flujo-audio-lupdub.diagrama'
        m = gd.modelo(gd.leer(ruta.read_text(encoding='utf-8')))
        m['id'] = 'c'
        nz = len(m['zonas'])
        zona = {n: z for z, (_, ids) in enumerate(m['zonas']) for n in ids}
        for ab in ((0, 1), (0, 1, 2), tuple(range(nz))):
            for o in 'vh':
                L = mo.esqueleto(m, o, abiertas=ab)
                hay = sorted((f['de'], f['a']) for f, _ in L.caminos)
                for f in m['flechas']:
                    if f['de'] == 'inicio' or zona[f['de']] == zona[f['a']]:
                        continue
                    za, zb = zona[f['de']], zona[f['a']]
                    if za in ab and zb in ab:                                     # caja a caja (445)
                        de, a = f['de'], f['a']
                    elif za in ab:                                                # hasta el borde de la suya (444)
                        de, a = f['de'], f'_b{za}'
                    elif zb in ab:
                        de, a = f'_b{zb}', f['a']
                    else:                                                         # el carril
                        de, a = f'_b{za}', f'_b{zb}'
                    self.assertIn((de, a), hay, (ab, o, f['de'], f['a']))
                abiertas_b = {f'_b{z}' for z in ab}
                self.assertFalse([k for k in hay if k[0] in abiertas_b and k[1] in abiertas_b], (ab, o))   # sin carril entre abiertas
                self.assertEqual(L.medidas['por_caja'], [], (ab, o))
                if o == 'v' and len(ab) < nz:          # sin cruces aún con todas: voces y mezcla se cruzan (paso aparte)
                    self.assertEqual(L.medidas['cruces'], 0, ab)
                abiertas_n = {n for n, z in zona.items() if z in ab}
                quedan = [fl['etiqueta'] for fl, _ in mo.esqueleto(m, o).rotulos             # las de los carriles que quedan
                          if not (fl['de'] in abiertas_b and fl['a'] in abiertas_b)]
                suyas = [f['etiqueta'] for f in m['flechas'] if f['de'] in abiertas_n and f['a'] in abiertas_n
                         and zona[f['de']] != zona[f['a']] and f['etiqueta']]                 # y las de los flujos desdoblados
                self.assertEqual(sorted(fl['etiqueta'] for fl, _ in L.rotulos), sorted(quedan + suyas), (ab, o))
                for fl, _ in L.caminos:                                                       # con el trazo de un flujo
                    if fl['de'] in abiertas_n and fl['a'] in abiertas_n and zona[fl['de']] != zona[fl['a']]:
                        self.assertNotIn('flujos', fl)

    def test_la_etiqueta_de_cada_flujo_cerca_de_su_salida(self):
        """Decisión 446: la etiqueta de cada flujo (y de cada carril), junto al primer tramo tras su origen; solo si ahí
        no cabe o pisa algo, más adelante. En vertical, en los primeros 129 de su camino (o su primer 30 %)."""
        raiz = Path(__file__).resolve().parents[3]
        for ruta in (raiz / 'sf' / 'informes' / 'diagramas' / 'flujo-audio-lupdub.diagrama',
                     raiz / 'plugins' / 'sf' / 'tests' / 'diagramas' / 'piloto-475-actores-4.diagrama'):
            m = gd.modelo(gd.leer(ruta.read_text(encoding='utf-8')))
            m['id'] = 'e'
            for ab in ((), tuple(range(len(m['zonas'])))):
                L = mo.esqueleto(m, 'v', abiertas=ab)
                caminos = {(f['de'], f['a']): p for f, p in L.caminos}
                for f, c in L.rotulos:
                    p = caminos[(f['de'], f['a'])]
                    largo = sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(p, p[1:]))
                    # (129: los 100 y el aire de 29 que deja la línea con el borde de su carpeta, 591). Lo que corre
                    # por fuera, junto a su carpeta abierta, hasta dejarla atrás (449), no cuenta: ahí no cabe
                    z = next((L.marcos.get(L.zid(nombre)) for nombre, ids in m['zonas'] if f['de'] in ids), None)
                    junto = 0
                    if z is not None:
                        for a_, b_ in zip(p, p[1:]):
                            if b_[1] > z.b or b_[1] < z.y:          # la deja: hasta su borde
                                junto += max(0, min(abs(b_[1] - a_[1]), (z.b - a_[1]) if b_[1] > a_[1] else (a_[1] - z.y)))
                                break
                            junto += abs(b_[0] - a_[0]) + abs(b_[1] - a_[1])
                    self.assertLessEqual(mo.a_lo_largo(p, c), max(129 + junto, .3 * largo), (ruta.name, ab, f['etiqueta']))

    def test_lo_exterior_se_lee_y_fuera_del_proceso_avisa_de_que_aun_no_se_dibuja(self):
        """Decisiones 447 y 448: «exterior:», entradas («fuera > caja») y salidas («caja > fuera») con su etiqueta, quién
        y si es persona o sistema. Se lee y se comprueba; en los tipos que no son proceso ni estados, el generador aún no
        lo dibuja: avisa, sin fallar."""
        t = ('tipo: arquitectura\ntitulo: T\nnodos:\n  a: Uno\n  b: Dos\nflechas:\n  a > b: X\nexterior:\n'
             '  pide > a: PIDE ALGO | quien=El_usuario | persona | linea=morado\n  b > sale: LO QUE SALE | quien=Otro\n')
        m = gd.modelo(gd.leer(t))
        self.assertEqual([(x['id'], x['caja'], x['sentido'], x['etiqueta'], x['quien'], x['es']) for x in m['exterior']],
                         [('pide', 'a', 'entrada', 'PIDE ALGO', 'El usuario', 'persona'),
                          ('sale', 'b', 'salida', 'LO QUE SALE', 'Otro', 'sistema')])
        self.assertTrue(any('aún no las dibuja' in a for a in gd.rotulos(m)))
        self.assertNotIn('pide', m['nodos'])
        with self.assertRaisesRegex(gd.Error, 'une una caja con un punto de fuera'):
            gd.modelo(gd.leer(t.replace('b > sale', 'a > b')))
        with self.assertRaisesRegex(gd.Error, 'ya es otro punto de fuera'):
            gd.modelo(gd.leer(t.replace('b > sale', 'b > pide')))

    def test_lo_exterior_en_un_proceso_se_dibuja_por_niveles(self):
        """Decisiones 447, 450 y 451: cada entrada o salida, una bolita sin caja (una persona, su icono en lugar de la
        bolita), junto a lo suyo, sin fila ni columna propia: su flecha, corta y directa, de la bolita a su caja o, con su
        carpeta cerrada, a la carpeta (o al revés). Quien está detrás, junto a ella. En cada vista."""
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        for nombre in ('camino-de-un-cambio', 'publicar-una-version', 'de-local-a-github'):
            m = dict(gd.modelo(gd.leer((carpeta / f'{nombre}.diagrama').read_text(encoding='utf-8'))), id='e')
            self.assertTrue(m['exterior'] and mo.por_niveles(m))
            self.assertFalse([a for a in gd.rotulos(m) if 'aún no las dibuja' in a])
            zona = {n: z for z, (_, ids) in enumerate(m['zonas']) for n in ids}
            for vista, ab in mo.vistas(m):
                for o in 'vh':
                    with self.subTest(nombre, vista=vista, o=o):
                        L = mo.esqueleto(m, o, abiertas=ab)
                        mo.verificar(L)
                        svg = L.svg
                        cajas = [r for n, r in L.cajas.items() if n not in {e['id'] for e in m['exterior']}]
                        for e in m['exterior']:
                            b = L.cajas[e['id']]
                            self.assertLessEqual(b.w, 16)                            # una bolita, sin caja
                            p = next(p for f, p in L.caminos if e['id'] in (f['de'], f['a']))
                            # corta y directa (451); con varias a la misma caja, en fila: un paso más por cada otra
                            cerrada = e['caja'] in zona and zona[e['caja']] not in ab
                            # (las de una misma carpeta cerrada, también)
                            mismas = sum(1 for x in m['exterior'] if x['caja'] == e['caja'] or
                                         (cerrada and zona.get(x['caja']) == zona[e['caja']]))
                            # (con la decisión centrada entre sus dos salidas, 464, un poco más abajo)
                            self.assertLessEqual(mo.largo(p), 100 * mismas + 40, e['id'])
                            self.assertLessEqual(len(p), 4, e['id'])
                            punta = p[0] if e['sentido'] == 'entrada' else p[-1]
                            self.assertLessEqual(max(abs(punta[0] - b.cx), abs(punta[1] - b.cy)), b.w / 2 + 2)   # de la bolita
                            destino = L.cajas[f'_b{zona[e["caja"]]}'] if cerrada else L.cajas[e['caja']]
                            # a su caja o a su carpeta (abierta: el carril hasta su borde y la unión hasta la caja)
                            fin = [q for f, q in L.caminos if e['id'] in (f['de'], f['a']) or
                                   (e['sentido'] == 'entrada' and f['a'] == e['caja']) or (e['sentido'] == 'salida' and f['de'] == e['caja'])]
                            self.assertTrue(any(destino.x - 3 <= q[i][0] <= destino.r + 3 and destino.y - 3 <= q[i][1] <= destino.b + 3
                                                for q in fin for i in (0, -1)), (e['id'], destino))
                            if e['quien']:                                          # en una o dos líneas
                                self.assertIn(f'>{e["quien"].split()[0]}', svg)
                        self.assertEqual('d-icono-persona' in svg, any(e['es'] == 'persona' for e in m['exterior']))
                        for e in m['exterior']:                                    # el icono sustituye a la bolita (450)
                            g = re.search(rf'<g data-fuera="{e["id"]}".*?</g></g>|<g data-fuera="{e["id"]}".*?</g>', svg).group(0)
                            self.assertEqual('d-bola' in g, e['es'] != 'persona', e['id'])
        m = dict(gd.modelo(gd.leer((carpeta / 'publicar-una-version.diagrama').read_text(encoding='utf-8'))), id='e')
        L = mo.esqueleto(m, 'v')
        with self.assertRaisesRegex(gd.Error, 'el punto de fuera «pulsa» no se dibuja'):
            mo.verificar(L, quita='pulsa')

    def test_lo_exterior_en_una_secuencia_es_una_flecha_mas_en_su_momento(self):
        """Decisión 455: en una secuencia, lo exterior es una flecha más, en su momento (una salida, tras el último
        mensaje de su actor; una entrada, antes del primero), de la columna del actor a una bolita fuera de las columnas."""
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        m = dict(gd.modelo(gd.leer((carpeta / 'quien-mueve-cada-cambio.diagrama').read_text(encoding='utf-8'))), id='e')
        self.assertFalse([a for a in gd.rotulos(m) if 'aún no las dibuja' in a])
        pasos = mo.pasos_secuencia(m)
        i = next(i for i, (_, e) in enumerate(pasos) if e)
        self.assertEqual((pasos[i - 1][0]['etiqueta'], i), ('RELEASE', len(pasos) - 1))   # tras el último del panel
        for o in 'vh':
            L = mo.dibujar(m, o)
            svg = L.svg
            self.assertIn('data-fuera="github"', svg)
            if o == 'h':
                p = next(p for f, p in L.caminos if f['a'] == 'github')
                self.assertGreater(p[-1][0], max(r.r for n, r in L.cajas.items() if n != 'github'))   # fuera de las columnas

    def test_lo_que_sale_de_una_carpeta_la_deja_cuanto_antes(self):
        """Decisión 449: con su carpeta abierta, lo que sale hacia fuera deja la carpeta nada más salir de su caja, por
        el borde más cercano. Si un camino la recorre por dentro, fallo de la skill."""
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        m = dict(gd.modelo(gd.leer((carpeta / 'de-local-a-github.diagrama').read_text(encoding='utf-8'))), id='e')
        zona = {n: z for z, (_, ids) in enumerate(m['zonas']) for n in ids}
        for vista, ab in mo.vistas(m):
            with self.subTest(vista=vista):
                L = mo.esqueleto(m, 'v', abiertas=ab)
                mo.verificar(L)                                      # sin fallo
        L = mo.esqueleto(m, 'v', abiertas=tuple(range(len(m['zonas']))))
        f, p = next((f, p) for f, p in L.caminos if zona.get(f['de']) == 0 and zona.get(f['a']) == 1)
        r = L.marcos[L.zid(m['zonas'][0][0])]
        x = r.x + 10                                                 # por dentro del borde izquierdo, hasta abajo
        with self.assertRaisesRegex(gd.Error, 'recorre por dentro su carpeta'):
            mo.verificar(L, caminos={L.caminos.index((f, p)): [p[0], (x, p[0][1]), (x, r.b - 4), (x, r.b + 30), p[-1]]})

    def test_una_entrada_de_fuera_en_la_primera_caja_es_el_inicio(self):
        """Si una entrada de fuera llega a la caja donde empieza el proceso, esa entrada es el inicio: no se dibuja
        además el punto de inicio."""
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        m = dict(gd.modelo(gd.leer((carpeta / 'publicar-una-version.diagrama').read_text(encoding='utf-8'))), id='e')
        primera = next(f['a'] for f in m['flechas'] if f['de'] == 'inicio')
        self.assertTrue(any(e['sentido'] == 'entrada' and e['caja'] == primera for e in m['exterior']))
        for o in 'vh':
            L = mo.esqueleto(m, o)
            mo.verificar(L)
            self.assertNotIn('class="d-ini"', L.svg)

    def test_la_salida_lateral_de_una_decision_va_a_su_lado(self):
        """Decisión 452: una caja a la que solo llega una decisión, sin más salida, va en la columna de al lado, a la
        altura de su decisión, si cabe; si no, debajo."""
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        m = dict(gd.modelo(gd.leer((carpeta / 'publicar-una-version.diagrama').read_text(encoding='utf-8'))), id='e')
        L = mo.esqueleto(m, 'h')
        par = L.cajas['parar']
        self.assertTrue(any(abs(r.cx - par.cx) < 2 and r.b <= par.y for n, r in L.cajas.items() if n != 'parar'))

    def test_en_la_vertical_ancha_las_dos_salidas_van_al_mismo_nivel(self):
        """Decisiones 463 a 465: la vertical ancha mide 760 y lleva las ramas a la izquierda. Las dos salidas de una
        decisión van en la fila de debajo, una junto a otra, y la decisión, centrada entre ellas. Una caja a la que
        llegan varias decisiones va bajo todas ellas. Lo de fuera de una caja de la rama, a su izquierda."""
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        m = dict(gd.modelo(gd.leer((carpeta / 'entrar-en-develop.diagrama').read_text(encoding='utf-8'))), id='e',
                 _ancho_v=mo.ANCHO_VA)
        L = mo.esqueleto(m, 'v')
        self.assertEqual(L.W, 760)
        mo.verificar(L)
        c = L.cajas
        self.assertEqual(L.medidas['por_caja'], [])
        for dec, rama, sigue in (('choca', 'parar', 'commit'), ('observar', 'revertir', 'cerrada')):
            self.assertLess(c[rama].r, c[sigue].x)                             # la rama, a la izquierda (465)
            self.assertLess(abs(c[rama].y - c[sigue].y), 1)                    # al mismo nivel (464)
            self.assertGreater(c[rama].y, c[dec].b)                            # en la fila de debajo
            self.assertLess(abs(c[dec].cx - (c[rama].cx + c[sigue].cx) / 2), 1)   # la decisión, centrada entre ellas
        self.assertGreater(c['cerrada'].y, c['observar'].b)                    # bajo todas sus condiciones
        self.assertGreater(c['cerrada'].y, c['obs'].b)
        self.assertLess(c['claude'].r, c['parar'].x)                           # lo de fuera de la rama, a su izquierda (463)
        # en la estrecha, una columna, como siempre
        Ln = mo.esqueleto(dict(m, _ancho_v=None), 'v')
        self.assertEqual(len({round(r.cx) for n, r in Ln.cajas.items() if n in m['nodos']}), 1)

    def test_de_local_main_y_tag_no_da_vueltas(self):
        """«MAIN Y TAG» sale de la caja de abajo de su carpeta por debajo, sin lazos y dentro del dibujo; en la ancha,
        sin tramos con otra flecha."""
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        m = dict(gd.modelo(gd.leer((carpeta / 'de-local-a-github.diagrama').read_text(encoding='utf-8'))), id='e')
        todas = tuple(range(len(m['zonas'])))
        for ancho in (None, mo.ANCHO_VA):
            L = mo.esqueleto(dict(m, _ancho_v=ancho), 'v', abiertas=todas)
            mo.verificar(L)
            p = next(p for f, p in L.caminos if f['de'] == 'mainl' and f['a'] == 'mainr')
            ys = [y for x, y in p]
            self.assertTrue(all(b >= a - 1 for a, b in zip(ys, ys[1:])), p)    # siempre hacia abajo: sin lazos
            self.assertTrue(all(x >= 0 for x, y in p), p)                       # dentro del dibujo
            vert = lambda q: [(round(a[0]), *sorted((a[1], b[1]))) for a, b in zip(q, q[1:]) if abs(a[0] - b[0]) < 1]
            mias = vert(p)
            if ancho is None:
                continue
            for f, q in L.caminos:
                if (f['de'], f['a']) == ('mainl', 'mainr'):
                    continue
                for x, y1, y2 in vert(q):
                    self.assertFalse(any(x == x_ and min(y2, y2_) - max(y1, y1_) > 2 for x_, y1_, y2_ in mias), f)

    def test_dos_flechas_nunca_comparten_tramo(self):
        """Dos flechas distintas nunca van por el mismo tramo: ni una de fuera con un flujo o un carril (en «Qué dispara
        cada commit», «CERRAR» y el carril «UN SOLO COMMIT AL CERRAR»), ni dos flujos (en de-local, «MAIN Y TAG» y
        «NO: SIEMPRE»). Salvo las uniones que se juntan en el puerto de su carril, en el borde de su carpeta abierta
        (decisión 444), pendiente de decidir."""
        def tramos(p):
            for a, b in zip(p, p[1:]):
                if abs(a[0] - b[0]) < 1:
                    yield 'v', a[0], min(a[1], b[1]), max(a[1], b[1])
                elif abs(a[1] - b[1]) < 1:
                    yield 'h', a[1], min(a[0], b[0]), max(a[0], b[0])
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        for ruta in sorted(carpeta.glob('*.diagrama')):
            m = dict(gd.modelo(gd.leer(ruta.read_text(encoding='utf-8'))), id='e')
            if not m.get('exterior'):
                continue
            for vista, ab in mo.vistas(m):
                for o, ancho in (('v', None), ('v', mo.ANCHO_VA), ('h', None)):
                    try:
                        L = mo.esqueleto(dict(m, _ancho_v=ancho), o, abiertas=ab)
                    except gd.Error:
                        continue
                    # (ni dos trazos iguales, uno encima de otro: dos flujos a la misma caja, una sola unión)
                    trazos = [tuple((round(x), round(y)) for x, y in p) for f, p in L.caminos]
                    self.assertEqual(len(trazos), len(set(trazos)), (ruta.stem, vista, o, ancho))
                    for f, p in L.caminos:
                        for g, q in L.caminos:
                            if g is f:
                                continue
                            al_puerto = (f['a'] == g['a'] and f['a'].startswith('_b') and p[-1] == q[-1]) or \
                                (f['de'] == g['de'] and f['de'].startswith('_b') and p[0] == q[0])
                            if al_puerto:
                                continue
                            for s_ in tramos(p):
                                for t_ in tramos(q):
                                    self.assertFalse(s_[0] == t_[0] and abs(s_[1] - t_[1]) < 2 and
                                                     min(s_[3], t_[3]) - max(s_[2], t_[2]) > 2,
                                                     (ruta.stem, vista, o, ancho, f['de'], f['a'], g['de'], g['a']))

    def test_la_entrada_que_arranca_va_encima_y_entra_por_arriba(self):
        """Decisión 469: la entrada de fuera que arranca la figura va encima de la primera caja y entra por su techo,
        recta y corta; en horizontal, a su izquierda, por su lado."""
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        m = dict(gd.modelo(gd.leer((carpeta / 'entrar-en-develop.diagrama').read_text(encoding='utf-8'))), id='e')
        for o, ancho in (('v', None), ('v', mo.ANCHO_VA), ('h', None)):
            L = mo.esqueleto(dict(m, _ancho_v=ancho), o)
            mo.verificar(L)
            P, C = L.cajas['ok'], L.cajas['choca']
            p = next(p for f, p in L.caminos if 'ok' in (f['de'], f['a']))
            self.assertEqual(len(p), 2)
            if o == 'v':
                self.assertLess(P.b, C.y)
                self.assertLess(abs(P.cx - C.cx), 1)
                self.assertLess(abs(p[-1][1] - C.y), 1)
                self.assertLessEqual(mo.largo(p), 40)
            else:                     # (del largo de su etiqueta, que va encima)
                self.assertLess(P.r, C.x)
                self.assertLess(abs(P.cy - C.cy), 1)
                self.assertLessEqual(mo.largo(p), 120)

    def test_cajas_del_mismo_tipo_iguales_y_huecos_iguales(self):
        """Decisión 470: en la vertical ancha, las acciones, del mismo ancho; las decisiones, del suyo; las de una
        fila, del mismo alto; y el hueco entre filas, el mismo, salvo donde lo pide una etiqueta."""
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        m = dict(gd.modelo(gd.leer((carpeta / 'entrar-en-develop.diagrama').read_text(encoding='utf-8'))), id='e',
                 _ancho_v=mo.ANCHO_VA)
        L = mo.esqueleto(m, 'v')
        c = {n: r for n, r in L.cajas.items() if n in m['nodos'] and not m['nodos'][n].get('fuera')
             and n not in {e['id'] for e in m.get('exterior', [])}}
        dec = [n for n in c if 'dec' in m['nodos'][n]['clases']]
        acc = [n for n in c if n not in dec]
        self.assertEqual(len({round(c[n].w) for n in dec}), 1)
        self.assertEqual(len({round(c[n].w) for n in acc}), 1)
        for a, b in (('parar', 'commit'), ('revertir', 'cerrada')):
            self.assertLess(abs(c[a].h - c[b].h), 1)
        filas = sorted({round(r.y) for r in c.values()})
        fondo = {y: max(r.b for r in c.values() if round(r.y) == y) for y in filas}
        huecos = [y2 - fondo[y1] for y1, y2 in zip(filas, filas[1:])]
        self.assertGreaterEqual(sum(abs(h - min(huecos)) < 1 for h in huecos), len(huecos) - 1)   # solo crece el de «SÍ»

    def test_avisa_si_el_si_es_la_rama_y_el_no_el_recto(self):
        """Decisión 466: el sí, el camino recto; el no, la rama. Al revés, un aviso, no un error."""
        base = """tipo: proceso
titulo: t
nodos:
  a: Empezar el trabajo
  d: ¿Va bien? | dec
  b: Seguir con lo siguiente
  r: Revertir el cambio
flechas:
  a > d
  d > b: {sb} | flujo
  d > r: {sr}
"""
        m = gd.modelo(gd.leer(base.format(sb='SÍ', sr='NO')))
        si_recto = lambda m: [a for a in mo.avisos(dict(m, id='r')) if 'el camino recto es el del no' in a]
        self.assertEqual(si_recto(m), [])
        m = gd.modelo(gd.leer(base.format(sb='NO', sr='SÍ')))
        avisos = si_recto(m)
        self.assertEqual(len(avisos), 1)
        self.assertIn('¿Va bien?', avisos[0])

    RECORRIDO = """tipo: arquitectura
titulo: El recorrido de lo que escribes
nodos:
  pagina: Página abierta | responde y comenta
  proxy: sf_proxy | token y número en cada petición
  mod: Mod de la SF | lo pone en el chat
  doc: Documento | regenerado en disco
  chat: Chat | mensaje del propietario
  claude: Claude | registra o cambia el documento
zonas:
  nav: NAVEGADOR | pagina
  equipo: ESTE ORDENADOR | proxy, mod, doc
  sesion: SESIÓN DE CLAUDE | chat, claude
flechas:
  pagina > proxy: ENVÍA
  proxy > mod: PASA
  mod > chat: ESCRIBE
  chat > claude
  claude > doc: REGENERA
  doc > proxy: VERSIÓN | discontinua
  proxy > pagina: ACTUALIZA | discontinua
  claude > mod: HERRAMIENTA
"""

    def test_en_la_horizontal_de_arquitectura_ninguna_flecha_pasa_por_debajo_de_una_caja(self):
        """Decisión 474: una flecha con una caja en medio (la de abajo a la de arriba de su columna, o a otra columna
        con una caja delante) rodea por un hueco libre; la horizontal sale."""
        m = dict(gd.modelo(gd.leer(self.RECORRIDO)), id='r')
        L = mo.dibujar(m, 'h')
        self.assertEqual(L.medidas['por_caja'], [])
        for f, p in L.caminos:
            otras = [c for n, c in L.cajas.items() if n not in (f['de'], f['a'])]
            for a, b in zip(p, p[1:]):
                self.assertFalse(any(mo.seg_rect(a, b).corta(c) for c in otras), (f['de'], f['a']))

    def test_la_horizontal_de_arquitectura_crece_sin_scroll_hasta_su_tope(self):
        """Decisión 474: si no cabe en 960, crece hasta 1104, entera y sin scroll; más, no sale."""
        datos = self.RECORRIDO.replace('Página abierta', 'Página abierta del informe')
        datos = datos.replace('Mod de la SF', 'Mod de la Software Factory')
        m = dict(gd.modelo(gd.leer(datos)), id='r')
        L = mo.dibujar(m, 'h')
        self.assertGreater(L.W, 960)
        self.assertLessEqual(L.W, 1104)
        self.assertFalse(L.scroll)
        largo = datos.replace('Mod de la Software Factory', 'Mod de la Software Factory dentro de Claude Code')
        with self.assertRaises(gd.Error):
            mo.dibujar(dict(gd.modelo(gd.leer(largo)), id='r'), 'h')

    def test_avisa_si_los_datos_fuerzan_la_vertical(self):
        """Decisión 474: la forma la elige el ancho; unos datos que fuerzan la vertical se avisan y no mandan."""
        m = dict(gd.modelo(gd.leer(self.RECORRIDO + 'opciones: orientacion=vertical\n')), id='r')
        self.assertEqual(m['opciones']['orientacion'], 'auto')
        self.assertTrue(any('orientacion=vertical' in a for a in gd.rotulos(m)))

    def test_no_avisa_si_la_decision_va_centrada_entre_sus_dos_salidas(self):
        """Decisión 473: con la decisión centrada entre sus dos salidas al mismo nivel (464), no hay camino recto y no
        se avisa aunque el no siga el flujo; sin centrar, sí."""
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        m = dict(gd.modelo(gd.leer((carpeta / 'entrar-en-develop.diagrama').read_text(encoding='utf-8'))), id='c')
        si_recto = lambda m: [a for a in mo.avisos(m) if 'el camino recto es el del no' in a]
        self.assertEqual(si_recto(m), [])
        L = mo.esqueleto(dict(m, _ancho_v=mo.ANCHO_VA), 'v', abiertas=set(mo.vistas(m)[-1][1]))
        self.assertTrue(L.centradas)
        sin_centrar = dict(m, zonas_datos=[], exterior=[])
        self.assertFalse(mo.por_niveles(sin_centrar))
        self.assertEqual(len(si_recto(sin_centrar)), 1)

    def test_varias_entradas_de_fuera_a_lo_mismo_cada_una_con_su_punta(self):
        """Varias entradas de fuera a la misma carpeta cerrada: cada una llega a su sitio del borde, sin tramos comunes,
        y su etiqueta va a la derecha de su punto, a su altura, todas igual."""
        carpeta = Path(__file__).parent / 'diagramas' / 'peticiones'
        m = dict(gd.modelo(gd.leer((carpeta / 'commits.diagrama').read_text(encoding='utf-8'))), id='e')
        for ancho in (None, mo.ANCHO_VA):
            L = mo.esqueleto(dict(m, _ancho_v=ancho), 'v')
            mo.verificar(L)
            de_fuera = [(f, p) for f, p in L.caminos if f.get('de_fuera')]
            dev = max({f['a'] for f, p in de_fuera}, key=lambda a: sum(f['a'] == a for f, p in de_fuera))   # develop, cerrada
            fuera = {f['de'] for f, p in de_fuera if f['a'] == dev}
            self.assertEqual(len(fuera), 4)
            puntas = [p[-1] for f, p in de_fuera if f['a'] == dev]
            self.assertEqual(len({round(y) for x, y in puntas}), len(puntas))          # cada una, la suya
            verticales = [(round(a[0]), *sorted((a[1], b[1]))) for f, p in de_fuera if f['a'] == dev
                          for a, b in zip(p, p[1:]) if abs(a[0] - b[0]) < 1]
            for i, (x, y1, y2) in enumerate(verticales):                                # sin tramos comunes
                self.assertFalse(any(x == x_ and min(y2, y2_) > max(y1, y1_) for x_, y1_, y2_ in verticales[i + 1:]))
            for f, c in L.rotulos:
                if f.get('de_fuera') and f['de'] in fuera:
                    P = L.cajas[f['de']]
                    self.assertTrue(P.r < c.x <= P.r + 8 and abs(c.y - P.y - 4) < 1, f['etiqueta'])

    def test_marcas_sin_dos_puntos_y_separadas_por_espacios_chip_y_codigo(self):
        texto = chr(10).join(['tipo: proceso', 'nodos:', '  a: Uno | chip=MOTOR', '  b: Dos | detalle | externo lado', 'flechas:',
                              '  a > b | flujo discontinua', 'fichas:', '  a: Lo primero.', '    - codigo: tools/cola.py ver'])
        m = gd.modelo(gd.leer(texto))
        m['id'] = 'p'
        self.assertEqual(m['nodos']['b']['clases'], {'externo'})           # «lado», obsoleta (decisión 428)
        self.assertEqual(m['obsoletas'], ['«lado» en «b»'])
        self.assertEqual(m['nodos']['b']['sub'], 'detalle')
        f = m['flechas'][0]
        self.assertEqual((f['etiqueta'], f['clases'] >= {'flujo', 'discontinua'}), ('', True))
        html = figura_dibujada(m)
        self.assertIn('data-tipo="MOTOR"', html)
        self.assertIn('<li class="d-li-codigo"><code>tools/cola.py ver</code></li>', html)

    def test_chips_apagados_plegada_de_40_y_encendidos_su_otro_dibujo_de_64(self):
        texto = chr(10).join(['tipo: proceso', 'opciones: cajas=plegadas', 'nodos:', '  a: Mezcla | chip=MEZCLA', '  b: Filtro | chip=FILTRO',
                              'flechas:', '  a > b | flujo'])
        m = gd.modelo(gd.leer(texto))
        m['id'] = 'p'
        html = figura_dibujada(m)
        self.assertIn('d-no-chips', html)                                       # apagados, como manda el ajuste
        alto = lambda chips: {float(h) for h in re.findall(r'<svg data-chips="' + chips + r'" data-cajas="plegadas"[^>]*class="ancho[^>]*>.*?'
                                                           r'<rect class="d-caja"[^>]*? height="([\d.]+)"', html)}
        self.assertEqual(alto('no'), {40.0})
        self.assertEqual(alto('si'), {64.0})
        m['opciones']['chips'] = True                                           # encendidos: el dibujo principal, el de 64
        self.assertIn('<svg data-chips="si" data-cajas="plegadas"', figura_dibujada(m))

    def test_cauces_con_su_color_y_su_leyenda(self):
        texto = chr(10).join(['tipo: proceso', 'nodos:', '  ctl: Control | lado', '  a: Uno', '  b: Dos', 'flechas:',
                              '  a > b | flujo cauce=audio', '  ctl > a | discontinua cauce=control'])
        m = gd.modelo(gd.leer(texto))
        m['id'] = 'p'
        del_motor = mo.preparar(m)
        self.assertEqual(del_motor['cauces'], [['audio', 'acento'], ['control', 'segundo']])
        self.assertEqual([f['linea'] for f in del_motor['flechas']], ['acento', 'segundo'])
        html = figura_dibujada(m)
        self.assertIn('<p class="d-cauces" role="note">', html)
        self.assertIn('d-c-segundo', html)

    def test_croqueta_que_no_cabe_usa_la_redondeada(self):
        m = dict(gd.modelo(gd.leer((Path(__file__).parent / 'diagramas' / 'piloto-sin-hoy.diagrama').read_text(encoding='utf-8'))), id='p')
        with self.assertRaises(gd.Error):
            mo.dibujar(m, 'v', 'desplegadas', 'croqueta')
        self.assertTrue(any('la croqueta no cabe en la vertical' in a for a in mo.avisos(m)))
        html = figura_dibujada(m)
        self.assertIn('data-forma-dibujo="redondeada"', html)
        ids = re.findall(r' id="([^"]+)"', html)
        self.assertEqual(len(ids), len(set(ids)))                              # sin ids repetidos

    @staticmethod
    def textos(L, id):
        """Los textos de un hito ya dibujado, (x, y, texto), y dónde está su punto."""
        g = re.search(rf'<g data-nodo="{id}".*?</g>', L.svg).group(0)
        t = [(float(x), float(y), t) for x, y, t in re.findall(r'<text class="[^"]*" x="([\d.]+)" y="([\d.]+)"[^>]*>([^<]*)<', g)]
        return t, float(re.search(r'class="d-punto" cx="([\d.]+)"', g).group(1))

    def test_en_las_fases_en_vertical_el_detalle_sale_entero(self):
        """Un detalle de dos líneas, las dos, dentro de su hito, y la fase siguiente más abajo; las de una, a su paso."""
        largo = 'lo que pide cada persona del equipo y lo que se deja para después'
        datos = lambda d: chr(10).join(['tipo: fases', 'nodos:', '  a: Pedir | corto', f'  b: Preparar | {d}', '  c: Enviar | corto', '  d: Cerrar'])
        L, corta = (mo.dibujar(dict(gd.modelo(gd.leer(datos(d))), id='f'), 'v') for d in (largo, 'corto'))
        t, _ = self.textos(L, 'b')
        self.assertEqual(len(t), 3)
        self.assertEqual(' '.join(x for *_, x in t[1:]), largo)
        self.assertTrue(all(L.cajas['b'].y < y < L.cajas['b'].b - 4 for _, y, _ in t))
        crece = L.cajas['b'].h - corta.cajas['b'].h
        self.assertEqual(crece, t[2][1] - t[1][1])                        # lo que ocupa su segunda línea
        self.assertEqual([L.cajas[n].y - corta.cajas[n].y for n in 'abcd'], [0, 0, crece, crece])
        self.assertEqual(L.H - corta.H, crece)

    def test_en_las_fases_en_horizontal_cada_texto_centrado_en_su_punto(self):
        """También los del primer hito y los del último: la línea empieza y acaba donde caben enteros."""
        for n, nombre in ((2, 'Una fase con un nombre bastante largo'), (3, 'Comprobar el resultado'), (7, 'Comprobar el resultado'), (5, 'Ver')):
            datos = chr(10).join(['tipo: fases', 'nodos:'] + [f'  n{i}: {nombre} | con su detalle' for i in range(n)])
            L = mo.dibujar(dict(gd.modelo(gd.leer(datos)), id='f'), 'h')
            puntos = []
            for i in range(n):
                t, punto = self.textos(L, f'n{i}')
                self.assertEqual({x for x, _, _ in t}, {punto}, (n, nombre, i))
                for x, _, texto in t:                                      # dentro del dibujo
                    ancho = len(texto) * (9 * .52 if texto == 'con su detalle' else 12 * .58)
                    self.assertTrue(8 <= x - ancho / 2 and x + ancho / 2 <= L.W - 8, (n, texto))
                puntos.append(punto)
            pasos = [b - a for a, b in zip(puntos, puntos[1:])]
            self.assertLess(max(pasos) - min(pasos), .1)                   # a la misma distancia
            self.assertAlmostEqual(puntos[0] + puntos[-1], L.W, delta=.1)    # y la línea, centrada

    def test_por_que_unas_fases_no_van_en_horizontal(self):
        una = self.figura('tipo: fases\nnodos:\n  a: Pedir | corto\n')
        self.assertIn('data-sin-horizontal="una sola fase no hace una línea en horizontal"', una)
        muchas = self.figura(chr(10).join(['tipo: fases', 'nodos:'] + [f'  n{i}: Comprobación' for i in range(30)]))
        self.assertRegex(muchas, r'data-sin-horizontal="no cabe en horizontal: 30 fases dejan \d+ de ancho a cada una y «Comprobación» pide más"')

    def test_errores_que_se_explican(self):
        for texto, trozo in (('tipo: tarta', 'tipo «tarta»'),
                             ('tipo: estados\nnodos:\n  a: A\nflechas:\n  a > b: X', '«b» no es ningún nodo'),
                             ('tipo: estados\nnodos:\n  a: A | x | rara', 'no es una clase de nodo'),
                             ('tipo: estados\nnodos:\n  a: ' + 'Nombre larguísimo ' * 4, 'no cabe')):
            with self.subTest(trozo), self.assertRaises(gd.Error) as e:
                self.figura(texto)
            self.assertIn(trozo, str(e.exception))

    def test_opciones_de_la_decision_302(self):
        base = (SKILL / 'assets' / 'ejemplos' / 'estados.diagrama').read_text(encoding='utf-8')
        html = self.figura(base)
        self.assertIn('d-b-rojo', html)
        self.assertIn('d-cl', html)                 # «claude»: atajo de cursiva y vuelta
        self.assertIn('d-discontinua', html)
        self.assertNotIn('d-carril', html)
        html = self.figura('opciones: carriles, sin color, orientacion=vertical\n' + base)
        self.assertIn('d-carril', html)
        self.assertIn('d-no-color', html)            # el color sigue en el marcado: la herramienta lo puede volver a poner
        self.assertIn('data-d-orientacion="auto"', html)            # «orientacion=», obsoleta en los datos (decisión 429)
        self.assertIn('solo-ancho', html)            # las dos formas, para poder cambiar de orientación
        with self.assertRaises(gd.Error):
            self.figura('opciones: titulo=gigante\n' + base)

    def test_fragmento_en_un_documento(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as d:
            frag = Path(d) / 'f.html'
            self.assertEqual(gd.main([str(EJEMPLOS[0]), '--fragmento', '-o', str(frag)]), 0)
            figura = frag.read_text(encoding='utf-8')
            self.assertIn('data-d-tema="tinta"', figura)
            for herr, con_kit in (('recomendadas', True), ('todas -diagramas', False)):
                md = Path(d) / 'doc.md'
                md.write_text(f'---\ndestino: proyecto\nherramientas: {herr}\n---\n# Prueba\n\n## Uno | Primera {{#uno}}\n\nTexto.\n\n{figura}\n',
                              encoding='utf-8')
                r = subprocess.run([sys.executable, '-X', 'utf8', str(DOCUMENTO), str(md), '--identidad', 'ninguna', '--logo', 'ninguno'],
                                   capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
                html = md.with_suffix('.html').read_text(encoding='utf-8')
                self.assertIn('data-kit="skills/diagramas/assets/diagramas.css"', html)
                self.assertIn('data-kit="skills/diagramas/assets/diagramas.js"', html)
                self.assertIn('.diagrama[data-d-tema="tinta"]', html)
                self.assertIn('id="diagramas-temas"', html)
                self.assertEqual('data-kit="tools/kit_documentos/diagramas.js"' in html, con_kit, herr)
                if 'd-motor' in figura:     # el contenedor entero y el motor que la dibuja
                    self.assertIn('class="diagrama d-gen d-motor', html)
                    self.assertIn('class="d-modelo"', html)
                    self.assertLess(html.index('data-kit="skills/diagramas/assets/motor.js"'),
                                    html.index('data-kit="skills/diagramas/assets/diagramas.js"'))
                else:
                    self.assertIn('class="ancho solo-ancho"', html)   # el fragmento pasa entero
            md.write_text('---\ndestino: proyecto\nherramientas: recomendadas\n---\n# Prueba\n\n## Uno | Primera\n\nTexto.\n', encoding='utf-8')
            subprocess.run([sys.executable, '-X', 'utf8', str(DOCUMENTO), str(md), '--identidad', 'ninguna', '--logo', 'ninguno'],
                           capture_output=True, check=True)
            self.assertNotIn('skills/diagramas/assets/diagramas.css', md.with_suffix('.html').read_text(encoding='utf-8'))

    def test_vertical_de_arquitectura_con_varias_cajas_por_fila(self):
        for nombre in ('arquitectura', 'piezas'):
            with self.subTest(nombre):
                m = gd.modelo(gd.leer((SKILL / 'assets' / 'ejemplos' / f'{nombre}.diagrama').read_text(encoding='utf-8')))
                m['id'] = 'p'
                L = mo.dibujar(m, 'v')
                filas = {}
                for c in L.cajas.values():
                    filas.setdefault(c.y, []).append(c)
                self.assertTrue(any(len(f) > 1 for f in filas.values()))           # dos cajas en alguna fila
                self.assertLess(len(filas), len(L.cajas))
                for f in filas.values():                                          # sin pisarse ni salirse
                    f.sort(key=lambda c: c.x)
                    self.assertTrue(all(a.r + 24 <= b.x for a, b in zip(f, f[1:])))
                    self.assertLessEqual(f[-1].r, 400 - 16)
        # un nombre largo, en dos líneas antes que una caja por fila
        texto = 'tipo: arquitectura\nnodos:\n  a: fundacional · informe | uno\n  b: Corto | dos\nzonas:\n  z: ZONA | a, b\n'
        m = gd.modelo(gd.leer(texto))
        m['id'] = 'p'
        L = mo.dibujar(m, 'v')
        self.assertEqual(L.cajas['a'].y, L.cajas['b'].y)
        self.assertEqual(''.join(L.nodos_svg).count('class="d-nn"'), 3)

    def test_el_hueco_entre_filas_de_arquitectura_crece_con_la_etiqueta_de_una_flecha_vertical(self):
        """Decisión 470 (tarea 526): entre filas, el hueco crece lo justo donde lo pide una etiqueta."""
        base = 'tipo: arquitectura\nnodos:\n  a: Origen | uno\n  b: Servicio | dos\n  c: Almacén | tres\nzonas:\n  z1: A | a\n  z2: B | b\n  z3: C | c\nflechas:\n'
        def huecos(flechas):
            m = gd.modelo(gd.leer(base + flechas))
            m['id'] = 'p'
            L = mo.dibujar(m, 'v')
            f = sorted(L.cajas.values(), key=lambda c: c.y)
            return [b.y - a.b for a, b in zip(f, f[1:])]
        sin = huecos('  a > b\n  b > c\n')
        con = huecos('  a > b: PUBLICAR LA VERSIÓN COMPLETA\n  b > c: ESCRIBE LOS PEDIDOS NUEVOS\n')
        self.assertEqual(len(sin), 2)
        self.assertTrue(all(c > s for c, s in zip(con, sin)), (sin, con))

    def test_sin_tema_toma_el_del_documento(self):
        with tempfile.TemporaryDirectory() as d:
            frag = Path(d) / 'f.html'
            self.assertEqual(gd.main([str(EJEMPLOS[0]), '--fragmento', '--tema', '', '-o', str(frag)]), 0)
            self.assertNotIn('data-d-tema', frag.read_text(encoding='utf-8'))

    def test_pagina_con_el_tema(self):
        m = gd.modelo(gd.leer(EJEMPLOS[0].read_text(encoding='utf-8')))
        m['id'] = 'p'
        html = gd.pagina(m, 'tinta')
        self.assertIn('--primario:#b8431c;', html)
        self.assertIn(':root[data-theme="dark"]', html)
        self.assertIn('window.sfDiagramas', html)


MALO = """<!doctype html><html><head><meta name="viewport" content="width=device-width"></head>
<body style="margin:0;padding:0 16px"><figure style="margin:0">
<svg viewBox="0 0 400 300" width="100%" role="img" aria-label="malo">
<line x1="0" y1="40" x2="400" y2="40" stroke="#555"/>
<text x="20" y="45" font-size="17">cruzado</text>
<rect x="20" y="80" width="80" height="40" fill="none" stroke="#555"/>
<text x="30" y="105" font-size="17">se sale de la caja</text>
<rect x="60" y="100" width="80" height="40" fill="none" stroke="#555"/>
<text x="200" y="200" font-size="6">menuda</text>
<text x="200" y="240" font-size="17" fill="#bbb">clarito</text>
<text x="205" y="246" font-size="17">pisa</text>
<text x="380" y="280" font-size="17">fuera</text>
<g tabindex="0"><circle cx="300" cy="100" r="5" fill="#555"/></g>
</svg></figure></body></html>"""


@unittest.skipUnless(hay_navegador(), 'sin Playwright o sin navegador')
def sitios_carpetas(m, L):
    """De cada carpeta de primer nivel: su rectángulo y de qué lado va su pestaña (abierta o cerrada)."""
    out = {}
    for z, (nombre, _) in enumerate(m['zonas']):
        if f'_b{z}' in L.cajas:
            r = L.cajas[f'_b{z}']
            x0 = L.pestanas[f'_b{z}'][0]
        else:
            r = L.marcos[L.zid(nombre)]
            svg = L.svg
            x0 = float(re.search(r'data-bloque="%d"[^>]*><rect class="d-zona-t" x="([\d.]+)"' % z, svg).group(1))
        out[z] = (r, 'izquierda' if x0 < r.cx else 'derecha')
    return out


def lados_de_flujos(m, L, o):
    """De cada flujo entre dos carpetas (o su carril, si las dos están cerradas): por dónde va (i/d en vertical, a/b en
    horizontal; c, entre ellas) y, si cruza el hueco entre las dos, a qué x (o y) lo cruza."""
    zd = {n: z for z, (_, ids) in enumerate(m['zonas']) for n in ids}
    rc = {z: r for z, (r, _) in sitios_carpetas(m, L).items()}
    car = lambda n: int(n[2:]) if n.startswith('_b') else zd.get(n)
    v = o == 'v'
    lo, hi = (min(r.x for r in rc.values()), max(r.r for r in rc.values())) if v else (min(r.y for r in rc.values()), max(r.b for r in rc.values()))
    out = {}
    for f, pts in L.caminos:
        a, b = car(f['de']), car(f['a'])
        if a is None or b is None or a == b:
            continue
        cs = [p[0] if v else p[1] for p in pts]
        lado = ('i' if v else 'a') if min(cs) < lo - 2 else ('d' if v else 'b') if max(cs) > hi + 2 else 'c'
        A, B = rc[a], rc[b]
        g0, g1 = (min(A.b, B.b), max(A.y, B.y)) if v else (min(A.r, B.r), max(A.x, B.x))
        k, j = (0, 1) if v else (1, 0)
        cruza = [p[k] for p, q in zip(pts, pts[1:]) if p[k] == q[k] and min(p[j], q[j]) < g1 - 1 and max(p[j], q[j]) > g0 + 1]
        out.setdefault((a, b), []).append((lado, sum(cruza) / len(cruza) if cruza else None))
    return out, hi - lo


class PorNiveles(unittest.TestCase):
    """Tarea 483: la figura real de un proceso o unos estados con carpetas, por niveles."""

    def comprobar_vistas(self, m):
        """Cada vista (cada carpeta sola, cada par y todas): las carpetas, en su sitio y en su orden, con la pestaña a la
        izquierda; cada flujo, por el lado de su carril y, si es el único, por donde iba."""
        carriles = mo.carpetas(m).carriles
        for o in 'vh':
            L0 = mo.esqueleto(m, o, abiertas=())
            base = sitios_carpetas(m, L0)
            lados0, _ = lados_de_flujos(m, L0, o)
            fija = dict(_x_h=L0.X0, _extra_h=L0.extra) if o == 'h' else {}
            for nombre, ab in mo.vistas(m)[1:]:
                with self.subTest(o=o, vista=nombre):
                    L = mo.esqueleto(dict(m, **fija), o, abiertas=ab)
                    if o == 'h' and L.medidas['por_caja']:
                        continue          # (esa horizontal no se dibuja: la figura dice «sin horizontal»)
                    s = sitios_carpetas(m, L)
                    k = 'x' if o == 'v' else 'y'
                    self.assertEqual({z: getattr(r, k) for z, (r, _) in s.items()}, {z: getattr(r, k) for z, (r, _) in base.items()})
                    orden = lambda d: sorted(d, key=lambda z: (d[z][0].y, d[z][0].x))
                    self.assertEqual(orden(s), orden(base))
                    if o == 'h':          # lo de antes de la primera abierta, en su sitio
                        primera = min(base[z][0].x for z in ab)
                        self.assertEqual({z: s[z][0].x for z in s if base[z][0].x < primera}, {z: base[z][0].x for z in s if base[z][0].x < primera})
                    self.assertEqual({lado for _, lado in s.values()}, {'izquierda'})
                    lados, ancho = lados_de_flujos(m, L, o)
                    for par, fs in lados.items():
                        lado0, x0 = lados0[par][0]
                        for lado, x in fs:
                            # con una de las dos abierta, lo que sale de una caja que no da al borde de enfrente deja la
                            # carpeta por su lado, el más cercano (decisión 449): puede ir por fuera
                            if lado0 == 'c' and lado != 'c' and set(par) & set(ab):
                                continue
                            self.assertEqual(lado, lado0, par)
                            if lado0 == 'c' and len(carriles[(f'_b{par[0]}', f'_b{par[1]}')]) == 1 and x is not None and x0 is not None:
                                self.assertLessEqual(abs(x - x0), ancho / 4, par)

    def test_abrir_una_carpeta_o_dos_no_mueve_nada_ni_cambia_el_lado_de_sus_flujos(self):
        for ruta in ((Path(__file__).parent / 'diagramas') / 'piloto-475-actores-3.diagrama', (Path(__file__).parent / 'diagramas') / 'piloto-475-actores-4.diagrama'):
            m = dict(gd.modelo(gd.leer(ruta.read_text(encoding='utf-8'))), id='n')
            self.comprobar_vistas(m)

    def test_la_figura_trae_cada_combinacion_y_empieza_con_las_de_mas_de_un_elemento(self):
        m = dict(gd.modelo(gd.leer(((Path(__file__).parent / 'diagramas') / 'piloto-475-actores-4.diagrama').read_text(encoding='utf-8'))), id='n')
        nz = len(m['zonas'])
        html = figura_dibujada(m)
        vistas = re.findall(r'<div [^>]*class="d-vista" data-vista="([^"]+)"( hidden)?>', html)
        nombres = [v for v, _ in vistas]
        self.assertEqual(len(set(nombres)), 2 ** nz)                     # cerradas, cada combinación y todas
        ab = [z for z, (_, ids) in enumerate(m['zonas']) if len(ids) > 1]
        self.assertTrue(0 < len(ab) < nz)
        ini = 'b' + '-'.join(map(str, ab))
        self.assertEqual([v for v, h in vistas if not h], [ini] * nombres.count(ini))
        self.assertIn(f'data-carpetas="{nz}"', html)
        self.assertIn('b0-1', nombres)
        self.assertIn('todo', nombres)
        self.assertNotIn('data-bloques', html)
        abiertos = dict(gd.modelo(gd.leer('opciones: abiertos' + chr(10) + ((Path(__file__).parent / 'diagramas') / 'piloto-475-actores-4.diagrama').read_text(encoding='utf-8'))), id='q')
        html = figura_dibujada(abiertos)
        self.assertIn('data-vista-inicial="todo"', html)
        self.assertRegex(html, r'class="d-vista" data-vista="todo">')

    def test_una_flecha_a_una_zona_llega_a_su_carpeta_abierta_o_cerrada(self):
        texto = chr(10).join(['tipo: proceso', 'nodos:', '  a: Recibir el pedido', '  b: Preparar el paquete', '  c: Revisar el paquete',
                              '  d: Entregar el paquete', '  acc: Avisar al almacén | accion', 'flechas:', '  inicio > a', '  a > b | flujo',
                              '  b > c | flujo', '  c > d | flujo', '  acc > prep', 'zonas:', '  ofi: OFICINA | a | Recibe',
                              '  prep: PREPARACIÓN | b, c | Prepara', '  rep: REPARTO | d | Entrega'])
        m = dict(gd.modelo(gd.leer(texto)), id='z')
        for o in 'vh':
            for _, ab in mo.vistas(m):
                L = mo.esqueleto(m, o, abiertas=ab)
                fin = [p[-1] for f, p in L.caminos if f['de'] == 'acc']
                self.assertEqual(len(fin), 1, (o, ab))
                r = L.cajas.get('_b1') or L.marcos[L.zid('PREPARACIÓN')]
                self.assertTrue(r.x - 1 <= fin[0][0] <= r.r + 1 and r.y - 1 <= fin[0][1] <= r.b + 1, (o, ab))
        self.comprobar_vistas(m)


class Peticiones(unittest.TestCase):
    """Tarea 483: casos fijos, cada uno con la petición de la que sale su .diagrama (los del piloto del documento «Cómo
    maneja el repositorio la Software Factory»): se generan sin errores y, con carpetas, por niveles."""
    CASOS = [p.with_name(p.name.replace('.peticion.md', '.diagrama'))
             for p in sorted((Path(__file__).parent / 'diagramas' / 'peticiones').glob('*.peticion.md'))]

    @por_caso(CASOS, lambda p: p.stem)
    def test_cada_peticion_con_su_diagrama_y_su_figura(self, datos):
        m = dict(gd.modelo(gd.leer(datos.read_text(encoding='utf-8'))), id=datos.stem)
        self.assertIn('<svg', figura_dibujada(m))                 # cada vista, verificada (428)
        if mo.por_niveles(m) and m['zonas']:      # sin carpetas (solo lo exterior, 447): una sola vista
            PorNiveles.comprobar_vistas(self, m)

    @por_caso(CASOS, lambda p: p.stem)
    def test_las_figuras_de_las_peticiones_sin_errores_en_el_navegador(self, datos):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(gd.main([str(datos), '-o', str(Path(d) / (datos.stem + '.html'))]), 0)


class EnNavegador(unittest.TestCase):
    def test_el_ejemplo_pasa(self):
        salida = cd.comprobar(SKILL / 'assets' / 'ejemplo-estados.html', [375, 1440], 6.5, ('claro', 'oscuro'))
        for m in salida:
            self.assertIsNone(m['pagina'])
            self.assertEqual(m['interaccion'], [], m['ancho'])
            self.assertEqual(m['js'], [])
            self.assertEqual([e for f in m['figuras'] for e in f['errores']], [], m['ancho'])

    @por_caso(EJEMPLOS, lambda p: p.stem)
    def test_cada_tipo_generado_pasa(self, ruta):
        with tempfile.TemporaryDirectory() as d:
            salida = Path(d) / (ruta.stem + '.html')
            self.assertEqual(gd.main([str(ruta), '-o', str(salida), '--sin-comprobar']), 0)
            for m in cd.comprobar(salida, [375, 1440], 6.5, ('claro', 'oscuro')):
                self.assertEqual(m['interaccion'], [], (m['ancho'], m['modo']))
                self.assertEqual(m['js'], [])
                self.assertEqual([e for f in m['figuras'] for e in f['errores']], [], (m['ancho'], m['modo']))

    def test_con_el_tema_del_documento(self):
        """Una figura sin tema: «Por defecto» vuelve al del documento, el fondo «Claro» es su papel y los rótulos de
        zona llegan a 4,5:1 aunque el texto tenue del tema no llegue (pool: 2,54:1)."""
        import subprocess
        import sys
        from playwright.sync_api import sync_playwright
        with tempfile.TemporaryDirectory() as d:
            frag = Path(d) / 'f.html'
            self.assertEqual(gd.main([str(SKILL / 'assets' / 'ejemplos' / 'arquitectura.diagrama'), '--fragmento', '--tema', '', '-o', str(frag)]), 0)
            md = Path(d) / 'doc.md'
            md.write_text('---\ndestino: proyecto\nherramientas: todas\n---\n# Prueba\n\n## Uno | Primera {#uno}\n\nTexto.\n\n'
                          + frag.read_text(encoding='utf-8') + '\n', encoding='utf-8')
            r = subprocess.run([sys.executable, '-X', 'utf8', str(DOCUMENTO), str(md), '--identidad', 'ninguna', '--logo', 'ninguno', '--tema', 'pool'],
                               capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            html = md.with_suffix('.html')
            for m in cd.comprobar(html, [375, 1440], 6.5, ('claro',)):
                self.assertEqual([e for f in m['figuras'] for e in f['errores']], [], m['ancho'])
            with sync_playwright() as pw:
                b = cd.navegador(pw)
                p = b.new_page(viewport={'width': 1440, 'height': 900})
                p.goto(html.resolve().as_uri())
                p.wait_for_timeout(500)
                fondo = "() => [getComputedStyle(document.body).backgroundColor, getComputedStyle(document.querySelector('figure.diagrama')).backgroundColor]"
                pagina, lienzo = p.evaluate(fondo)
                self.assertEqual(lienzo, pagina)
                p.evaluate("document.querySelectorAll('#herr-diagramas .dg-grupo').forEach(d => d.open = true)")
                p.select_option('#herr-diagramas select[data-dg="tema"]', 'tinta')
                self.assertEqual(p.evaluate("document.querySelector('figure.diagrama').dataset.dTema"), 'tinta')
                p.click('#herr-diagramas [data-dg-poner="def"]')
                self.assertIsNone(p.evaluate("document.querySelector('figure.diagrama').dataset.dTema || null"))
                self.assertEqual(p.input_value('#herr-diagramas select[data-dg="tema"]'), 'documento')
                p.click('#herr-diagramas [data-dg-poner="orig"]')
                self.assertEqual(p.evaluate("document.querySelector('figure.diagrama').dataset.dTema"), 'tinta')
                b.close()

    @por_caso(sorted(p.stem for p in (TEMAS / 'assets' / 'temas').glob('*.json')))
    def test_los_diagramas_pasan_con_cada_tema_del_catalogo(self, tema):
        """Los seis diagramas del documento de ejemplo, con cada tema, en claro y en oscuro: contraste incluido
        (con el morado, la cabecera de las notas daba 3,66:1)."""
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(SKILL / 'assets' / 'ejemplos', Path(d) / 'ejemplos')
            md = Path(d) / f'doc-{tema}.md'
            shutil.copy(SKILL / 'assets' / 'ejemplo-documento.md', md)
            r = subprocess.run([sys.executable, '-X', 'utf8', str(DOCUMENTO), str(md), '--identidad', 'ninguna', '--logo', 'ninguno', '--tema', tema],
                               capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            for m in cd.comprobar(md.with_suffix('.html'), [1440], 6.5, ('claro', 'oscuro')):
                self.assertEqual([e for f in m['figuras'] for e in f['errores']], [], (tema, m['modo']))

    def test_el_morado_esta_entre_los_temas(self):
        self.assertTrue(hasattr(self, 'test_los_diagramas_pasan_con_cada_tema_del_catalogo__morado'))

    def test_el_documento_de_ejemplo_pasa_y_su_herramienta_cambia_todas(self):
        ruta = SKILL / 'assets' / 'ejemplo-documento.html'
        for m in cd.comprobar(ruta, [375, 1440], 6.5, ('claro', 'oscuro')):   # también el oscuro de «Lectura»
            self.assertEqual(m['interaccion'], [], (m['ancho'], m['modo']))
            self.assertEqual(m['js'], [])
            self.assertEqual(len([f for f in m['figuras'] if f['nombre'] != 'Notas' and not (f['nombre'] or '').startswith('con los chips')]), 6)
            self.assertEqual([e for f in m['figuras'] for e in f['errores']], [], (m['ancho'], m['modo']))
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b = cd.navegador(pw)
            p = b.new_page(viewport={'width': 1440, 'height': 900})
            p.goto(ruta.resolve().as_uri())
            p.wait_for_timeout(500)
            self.assertEqual(p.locator('#herr-diagramas').get_attribute('data-modo'), 'columna')
            grupos = p.evaluate("() => [...document.querySelectorAll('#herr-diagramas .dg-grupo > summary')].map(s => s.textContent)")
            self.assertEqual(grupos, ['Aspecto general', 'Cabecera', 'Cajas', 'Flechas y etiquetas', 'Notas', 'Interacción', 'Pie'])
            # empiezan plegados; abiertos, todos los desplegables con el mismo ancho y en la misma columna
            self.assertEqual(p.evaluate("document.querySelectorAll('#herr-diagramas .dg-grupo[open]').length"), 0)
            p.evaluate("document.querySelectorAll('#herr-diagramas .dg-grupo').forEach(d => d.open = true)")
            # solo ajustes genéricos: el color y el estilo de cada flecha, de sus datos
            visibles = "() => [...document.querySelectorAll('#herr-diagramas .dg-grupo[data-grupo=flechas] label')].map(l => l.textContent.trim())"
            self.assertIn('Colores de los datos', p.evaluate(visibles))
            self.assertFalse(any('Claude' in x or 'botón' in x for x in p.evaluate(visibles)))
            cajas = p.evaluate("() => [...document.querySelectorAll('#herr-diagramas .dg-grupo select')].map(s => { const r = s.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.width)]; })")
            self.assertEqual(len(set(map(tuple, cajas))), 1, cajas)
            # Flechas y etiquetas y Notas cambian todas las figuras
            p.select_option('#herr-diagramas select[data-dg="esquinas"]', 'rectas')
            self.assertNotIn('Q', p.evaluate("document.querySelector('#estados path[data-da]').getAttribute('d')"))
            p.select_option('#herr-diagramas select[data-dg="esquinas"]', 'redondeadas')
            p.select_option('#herr-diagramas select[data-dg="lugar-nota"]', 'debajo')
            self.assertTrue(p.evaluate("[...document.querySelectorAll('#estados svg.d-notas-svg')].some(s => s.getBoundingClientRect().width)"))
            p.select_option('#herr-diagramas select[data-dg="lugar-nota"]', 'hueco')
            p.select_option('#herr-diagramas select[data-dg="orientacion"]', 'vertical')
            p.uncheck('#herr-diagramas input[data-dg="color"]')
            estado = p.evaluate("() => [...document.querySelectorAll('figure.diagrama')].map(f => [f.dataset.dOrientacion, f.classList.contains('d-no-color')])")
            self.assertEqual(estado, [['vertical', True]] * 6)
            p.click('#herr-diagramas [data-dg-poner="def"]')
            estado = p.evaluate("() => [...document.querySelectorAll('figure.diagrama')].map(f => [f.dataset.dOrientacion, f.classList.contains('d-no-color'), f.dataset.dTema])")
            self.assertEqual(estado, [['auto', False, None]] * 6)   # sin tema propio: el del documento (307)
            # «Letra más grande» cambia la letra de las seis figuras, también en la horizontal
            escala = "() => [...document.querySelectorAll('figure.diagrama')].map(f => getComputedStyle([...f.querySelectorAll('svg')].find(s => s.getBoundingClientRect().width).querySelector('.d-nn')).transform)"
            self.assertEqual(set(p.evaluate(escala)), {'none'})
            p.check('#herr-diagramas input[data-dg="letra"]')
            self.assertNotIn('none', p.evaluate(escala))
            p.uncheck('#herr-diagramas input[data-dg="letra"]')
            # el circulito despliega su caja sola (de partida, plegada), sin abrir la ficha, y su flecha sigue tocándola
            caja = "() => { const s = [...document.querySelectorAll('#estados svg')].find(s => s.getBoundingClientRect().width); const r = s.querySelector('[data-nodo=\"obs\"] .d-caja'); const f = s.querySelector('path[data-a=\"obs\"][data-de=\"curso\"]').getAttribute('d').match(/(-?[\\d.]+),(-?[\\d.]+)$/); return [+r.getAttribute('y'), +r.getAttribute('height'), +f[2]]; }"
            y, h, fy = p.evaluate(caja)
            p.locator('#estados svg:visible [data-plegar="obs"]').click()
            y2, h2, fy2 = p.evaluate(caja)
            self.assertGreater(h2, h)
            self.assertTrue(y2 - 3 <= fy2 <= y2 + h2, (fy2, y2, h2))   # la flecha (ahora recta, por el lado) sigue en la caja
            self.assertTrue(p.evaluate("document.querySelector('#estados .d-hud').hidden"))
            self.assertEqual(p.locator('#estados svg:visible [data-plegar="obs"]').get_attribute('aria-expanded'), 'true')
            # recorrido en el segundo color del tema (el del documento)
            p.locator('#estados svg:visible [data-nodo="pend"]').hover()
            p.wait_for_timeout(400)   # la transición del resaltado
            segundo = p.evaluate("() => { const e = document.createElement('i'); e.style.color = 'var(--segundo, #2f5597)'; document.querySelector('#estados').append(e); const c = getComputedStyle(e).color; e.remove(); return c; }")
            self.assertEqual(p.evaluate("getComputedStyle([...document.querySelectorAll('#estados path.d-on')].find(e => e.getBoundingClientRect().width)).stroke"), segundo)
            b.close()

    def test_cada_elemento_una_vez_en_el_comprobador(self):
        """Decisión 428 (paso 6): una caja o una carpeta dibujada dos veces en un mismo dibujo es un error."""
        pagina = ('<!doctype html><html><head><meta name="viewport" content="width=device-width"></head><body style="margin:0">'
                  '<figure style="margin:0"><svg viewBox="0 0 400 200" width="100%" role="group" aria-label="x">'
                  '<g data-nodo="a"><rect class="d-caja" x="20" y="20" width="100" height="40" fill="none" stroke="#555"/></g>'
                  '<g data-nodo="a"><rect class="d-caja" x="252" y="20" width="100" height="40" fill="none" stroke="#555"/></g>'
                  '<g class="d-zona-g" data-nombre="Z"><text x="20" y="120" font-size="12">Z</text></g>'
                  '<g class="d-zona-g" data-nombre="Z"><text x="252" y="120" font-size="12">Z</text></g>'
                  '</svg></figure></body></html>')
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / 'dos.html'
            ruta.write_text(pagina, encoding='utf-8')
            errores = cd.comprobar(ruta, [1440], 6.5)[0]['figuras'][0]['errores']
        self.assertIn('«a» se dibuja 2 veces: cada elemento, una vez', errores)
        self.assertIn('la carpeta «Z» se dibuja 2 veces: cada elemento, una vez', errores)

    @por_caso((3, 4))
    def test_los_casos_475_por_actor_sin_errores_a_375_y_a_1440(self, n):
        """Paso 10: los casos de tres y cuatro actores (475) se generan y se comprueban sin errores en los dos anchos,
        también la horizontal con scroll y la vista con chips."""
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / f'actores-{n}.html'
            datos = Path(__file__).parent / 'diagramas' / f'piloto-475-actores-{n}.diagrama'
            self.assertEqual(gd.main([str(datos), '-o', str(ruta), '--sin-comprobar']), 0)
            medidas = cd.comprobar(ruta, [375, 1440], 6.5)
            self.assertEqual([m['ancho'] for m in medidas], [375, 1440])
            for m in medidas:
                self.assertIsNone(m['pagina'])
                self.assertTrue(m['figuras'])
                self.assertEqual([(f['nombre'], f['errores']) for f in m['figuras'] if f['errores']], [], m['ancho'])
                self.assertEqual(m['js'], [])

    def test_una_flecha_que_no_toca_su_caja(self):
        pagina = ('<!doctype html><html><head><meta name="viewport" content="width=device-width"></head><body style="margin:0">'
                  '<figure style="margin:0"><svg viewBox="0 0 400 200" width="100%" role="img" aria-label="x">'
                  '<path data-de="a" data-a="b" d="M120,40 L250,40" fill="none" stroke="#555" marker-end="url(#m)"/>'
                  '<path data-de="b" data-a="a" d="M300,130 L300,110 L60,110 L60,62" fill="none" stroke="#555"/>'
                  '<g data-nodo="a"><rect class="d-caja" x="20" y="20" width="100" height="40" fill="none" stroke="#555"/></g>'
                  '<g data-nodo="b"><rect class="d-caja" x="252" y="60" width="100" height="40" fill="none" stroke="#555"/></g>'
                  '</svg></figure></body></html>')
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / 'flechas.html'
            ruta.write_text(pagina, encoding='utf-8')
            errores = cd.comprobar(ruta, [1440], 6.5)[0]['figuras'][0]['errores']
        self.assertIn('la flecha a → b no toca su destino', errores)
        self.assertIn('la flecha b → a no toca su origen', errores)

    def test_horizontal_que_no_cabe_se_ve_en_vertical_con_aviso(self):
        from playwright.sync_api import sync_playwright
        with tempfile.TemporaryDirectory() as d:
            datos = Path(d) / 'largo.diagrama'
            datos.write_text('\n'.join(['tipo: proceso', 'nodos:'] + [f'  n{i}: Paso número {i}' for i in range(30)] + ['flechas:'] + [f'  n{i} > n{i + 1}' for i in range(29)]), encoding='utf-8')
            ruta = Path(d) / 'largo.html'
            self.assertEqual(gd.main([str(datos), '-o', str(ruta), '--sin-comprobar']), 0)      # no cabe ni con scroll (decisión 431)
            with sync_playwright() as pw:
                b = cd.navegador(pw)
                p = b.new_page(viewport={'width': 1440, 'height': 900})
                p.goto(ruta.resolve().as_uri())
                # la orientación es del lector (decisión 429): la elige en la herramienta
                p.evaluate("document.querySelector('figure').dataset.dOrientacion = 'horizontal'")
                self.assertTrue(p.locator('.d-aviso-h').is_visible())
                self.assertEqual(p.evaluate("[...document.querySelectorAll('figure svg')].filter(s => s.getBoundingClientRect().width).length"), 1)
                p.evaluate("document.querySelector('figure').dataset.dOrientacion = 'auto'")
                self.assertFalse(p.locator('.d-aviso-h').is_visible())
                b.close()

    def test_avisa_de_una_caja_lejos_de_su_unica_union(self):
        # una sola columna, como la dibujaría a mano quien no sigue la skill: «Registro», al fondo
        cajas = {'lanzar': ('Lanzar a la vez', 20), 'resumen': ('Resumen', 120), 'registro': ('Registro', 220)}
        svg = ('<svg viewBox="0 0 400 300" role="img" aria-label="x">'
               + ''.join(f'<g data-nodo="{n}" class="d-nodo"><rect class="d-caja" x="100" y="{y}" width="160" height="40" fill="#fff" stroke="#555"/>'
                         f'<text class="d-nn" x="110" y="{y + 25}" font-size="14">{nombre}</text></g>' for n, (nombre, y) in cajas.items())
               + '<path class="d-fl" data-de="lanzar" data-a="resumen" d="M180,60 L180,118" fill="none" stroke="#555"/>'
               + '<path class="d-fl" data-de="lanzar" data-a="registro" d="M260,40 L320,40 L320,240 L262,240" fill="none" stroke="#555"/></svg>')
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / 'orden.html'
            ruta.write_text('<!doctype html><html><head><meta name="viewport" content="width=device-width"></head><body>'
                            f'<figure class="diagrama">{svg}</figure></body></html>', encoding='utf-8')
            avisos = [a for f in cd.comprobar(ruta, [375], 6.5)[0]['figuras'] for a in f['avisos']]
        self.assertTrue(any('«Registro» queda lejos de «Lanzar a la vez»' in a and '«Resumen»' in a for a in avisos), avisos)

    def test_una_flecha_cortada_y_una_etiqueta_lejos_de_su_flecha(self):
        # el piloto de la 475: carriles fuera del dibujo, trocitos de flecha sueltos, y «401 CADUCADO» lejos de la suya
        with tempfile.TemporaryDirectory() as d:
            datos = Path(d) / 't.diagrama'
            datos.write_text(chr(10).join(['tipo: proceso', 'nodos:', '  a: Lanzar la orden', '  b: Leer la salida', '  c: Guardar el registro',
                                           'flechas:', '  inicio > a', '  a > b: SALIDA', '  b > c']), encoding='utf-8')
            ruta = Path(d) / 't.html'
            self.assertEqual(gd.main([str(datos), '-o', str(ruta)]), 0)          # bien dibujado, sin errores
            html = pagina_dibujada(datos, ruta)
            html = re.sub(r'(data-de="b" data-a="c" d="M)([\d.]+),([\d.]+) L[\d.]+,[\d.]+"', r'\g<1>\2,\3 L5000,\3"', html)
            html = html.replace('<g class="d-et" data-de="a" data-a="b">', '<g class="d-et" data-de="a" data-a="b" transform="translate(0,60)">')
            ruta.write_text(html, encoding='utf-8')
            errores = [e for m in cd.comprobar(ruta, [1440], 6.5) for f in m['figuras'] for e in f['errores']]
        self.assertTrue(any('la flecha b → c se sale del dibujo' in e for e in errores), errores)
        self.assertTrue(any('la etiqueta «SALIDA» queda a' in e and 'de su flecha (a → b)' in e for e in errores), errores)

    def test_bloques_cerrados_se_abren_en_su_sitio_y_se_imprimen_abiertos(self):
        from playwright.sync_api import sync_playwright
        with tempfile.TemporaryDirectory() as d:
            datos = Path(d) / 'a.diagrama'
            datos.write_text(chr(10).join(['opciones: cerrados'] + Generador.ANILLO), encoding='utf-8')
            ruta = Path(d) / 'a.html'
            self.assertEqual(gd.main([str(datos), '-o', str(ruta)]), 0)          # el comprobador prueba abrir y cerrar
            with sync_playwright() as pw:
                b = cd.navegador(pw)
                for ancho in (375, 1440):
                    p = b.new_page(viewport={'width': ancho, 'height': 900})
                    p.goto(ruta.resolve().as_uri())
                    vis = lambda: p.evaluate("[...document.querySelectorAll('.d-vista')].filter(d => !d.hidden).map(d => d.dataset.vista).join()")
                    self.assertEqual(vis(), 'cerrado')
                    next(x for x in p.locator('[data-nodo="_b1"]').all() if x.is_visible()).click()
                    self.assertEqual(vis(), 'b1')
                    next(x for x in p.locator('.d-vista[data-vista="b1"] .d-zona-g').all() if x.is_visible()).click()
                    self.assertEqual(vis(), 'cerrado')
                    p.emulate_media(media='print')
                    p.locator('.d-vista[data-vista="todo"]').wait_for(state='visible')       # se dibuja al pasar a impresión
                    self.assertFalse(p.locator('.d-vista[data-vista="cerrado"]').is_visible())
                    p.close()
                b.close()

    def test_una_zona_en_dos_carpetas_y_los_puntos_clave_con_bloques_cerrados(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / 'r.html'
            svg = ('<svg viewBox="0 0 400 300" role="img" aria-label="x">'
                   + ''.join(f'<rect class="d-zona" x="8" y="{y}" width="380" height="120" fill="none" stroke="#555"/>'
                             f'<text class="d-zona-n" x="16" y="{y + 20}" font-size="14">PROXY</text>' for y in (8, 160)) + '</svg>')
            ruta.write_text('<!doctype html><html><head><meta name="viewport" content="width=device-width"></head><body>'
                            f'<figure class="diagrama">{svg}</figure></body></html>', encoding='utf-8')
            errores = [e for f in cd.comprobar(ruta, [1440], 6.5)[0]['figuras'] for e in f['errores']]
            self.assertIn('la zona «PROXY» se pinta en 2 carpetas: una sola', errores)
            # el piloto de la 475 sin opciones: bloques cerrados al empezar, y sus puntos clave cuentan por su bloque
            datos = Path(d) / 'p.diagrama'
            datos.write_text(chr(10).join(x for x in Generador.P475.read_text(encoding='utf-8').splitlines()
                                          if not x.startswith('opciones:')), encoding='utf-8')
            salida = Path(d) / 'p.html'
            self.assertEqual(gd.main([str(datos), '-o', str(salida), '--sin-comprobar']), 0)
            for m in cd.comprobar(salida, [375, 1440], 6.5):
                self.assertEqual([e for f in m['figuras'] for e in f['errores']], [], m['ancho'])
                self.assertFalse([a for f in m['figuras'] for a in f['avisos'] if 'solo se ve al abrir' in a], m['ancho'])

    def test_avisa_de_requiebros(self):
        svg = ('<svg viewBox="0 0 400 300" role="img" aria-label="x">'
               '<rect class="d-zona" x="8" y="8" width="380" height="200" fill="none" stroke="#555"/>'
               + ''.join(f'<g data-nodo="{n}" class="d-nodo"><rect class="d-caja" x="{x}" y="{y}" width="100" height="40" fill="#fff" stroke="#555"/>'
                         f'<text class="d-nn" x="{x + 10}" y="{y + 25}" font-size="14">{n.upper()}</text></g>'
                         for n, x, y in (('a', 30, 40), ('b', 30, 120), ('c', 200, 120)))
               + '<path class="d-fl" data-de="a" data-a="b" d="M80,80 L80,118" fill="none" stroke="#555"/>'
               + '<path class="d-fl" data-de="b" data-a="c" d="M130,140 L198,140" fill="none" stroke="#555"/></svg>')
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / 'r.html'
            ruta.write_text('<!doctype html><html><head><meta name="viewport" content="width=device-width"></head><body>'
                            f'<figure class="diagrama">{svg}</figure></body></html>', encoding='utf-8')
            avisos = [a for f in cd.comprobar(ruta, [1440], 6.5)[0]['figuras'] for a in f['avisos']]
        self.assertTrue(any('«A → B → C» hace requiebros' in a for a in avisos), avisos)

    def test_avisa_de_bloques_cerrados_que_cargan_a_un_lado(self):
        def caja(n, x, y):
            return (f'<g data-nodo="{n}" class="d-nodo"><rect class="d-caja" x="{x}" y="{y}" width="100" height="40" fill="#fff" stroke="#555"/>'
                    f'<text class="d-nn" x="{x + 10}" y="{y + 25}" font-size="14">{n.upper()}</text></g>')

        def avisos(d, xb):
            svg = ('<svg viewBox="0 0 600 200" role="img" aria-label="x">'
                   '<path class="d-carpeta d-carpeta-zona" d="M8,8 H592 V80 H8 Z" fill="none" stroke="#555"/>'
                   + caja('a', 20, 24) + caja('b', 250, 24) + caja('c', 480, 24) + caja('_b0', xb[0], 120) + caja('_b1', xb[1], 120)
                   + '</svg>')
            ruta = Path(d) / 'q.html'
            ruta.write_text('<!doctype html><html><head><meta name="viewport" content="width=device-width"></head><body>'
                            f'<figure class="diagrama">{svg}</figure></body></html>', encoding='utf-8')
            return [a for f in cd.comprobar(ruta, [1440], 6.5)[0]['figuras'] for a in f['avisos'] if 'desequilibrio' in a]
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(avisos(d, (20, 140)))                   # apiñados a la izquierda, con sitio a la derecha
            self.assertFalse(avisos(d, (20, 480)))                  # repartidos bajo la fila

    def test_una_vista_descentrada_o_con_hueco_arriba_es_un_error(self):
        def errores(d, x, y):
            svg = (f'<svg viewBox="0 0 600 200" role="img" aria-label="x"><g data-nodo="a" class="d-nodo">'
                   f'<rect class="d-caja" x="{x}" y="{y}" width="200" height="60" fill="#fff" stroke="#555"/>'
                   f'<text class="d-nn" x="{x + 10}" y="{y + 35}" font-size="14">A</text></g></svg>')
            ruta = Path(d) / 'c.html'
            ruta.write_text('<!doctype html><html><head><meta name="viewport" content="width=device-width"></head><body>'
                            f'<figure class="diagrama"><div class="d-vista" data-vista="cerrado">{svg}</div></figure></body></html>', encoding='utf-8')
            return [e for f in cd.comprobar(ruta, [1440], 6.5)[0]['figuras'] for e in f['errores'] if 'descentrado' in e or 'hueco de' in e]
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(len(errores(d, 350, 80)), 2)           # a la derecha y con 80 vacíos arriba
            self.assertEqual(errores(d, 200, 12), [])               # centrada y arriba

    def test_el_comprobador_mira_que_cada_punto_clave_se_vea(self):
        with tempfile.TemporaryDirectory() as d:
            datos = Path(d) / 't.diagrama'
            datos.write_text(HOY, encoding='utf-8')
            self.assertEqual(gd.main([str(datos), '--exigir']), 0)
            html = pagina_dibujada(datos, Path(d) / 't.html')
            self.assertIn('data-puntos-clave=', html)
            # sin la flecha de la espera en el dibujo, su punto clave no se ve
            (Path(d) / 'u.html').write_text(re.sub(r'<path class="d-fl[^"]*" data-de="pruebas" data-a="espera"[^>]*>', '', html), encoding='utf-8')
            errores = [e for m in cd.comprobar(Path(d) / 'u.html', [375], 6.5) for f in m['figuras'] for e in f['errores']]
            self.assertIn('el punto clave «Las lentas obligan a esperar.» no se ve: «pruebas > espera» no está en el dibujo', errores)

    def test_una_zona_dentro_de_otra_es_una_carpeta_en_todos_los_tipos(self):
        # opción B del propietario: en arquitectura, piezas y el proceso en columna, la de dentro con su carpeta, y la
        # flecha a ella llega a su borde
        base = chr(10).join(['titulo: La SF en el equipo', 'nodos:', '  main: main | lo publicado', '  act: Instalar | /plugin install | accion',
                             '  sk1: diagramas | skill', '  sk2: documentos | skill', '  mod: Mod | el panel',
                             'zonas:', '  repo: REPOSITORIO | main, act', '  equipo: EQUIPO | skills, mod', '  skills: SKILLS | sk1, sk2',
                             'flechas:', '  main > act: VERSIÓN', '  act > skills: CAMBIA | discontinua linea=morado', '  sk2 > mod: USA'])
        columna = chr(10).join(['tipo: proceso', 'titulo: Publicar', 'nodos:', '  prep: Preparar', '  pr: Pruebas', '  val: Validar', '  pub: Publicar',
                                'zonas:', '  todo: RELEASE | prep, comprobar, pub', '  comprobar: COMPROBAR | pr, val',
                                'flechas:', '  inicio > prep', '  prep > pr | flujo', '  pr > val | flujo', '  val > pub | flujo'])
        with tempfile.TemporaryDirectory() as d:
            for nombre, texto in (('arquitectura', 'tipo: arquitectura' + chr(10) + base), ('piezas', 'tipo: piezas' + chr(10) + base),
                                  ('columna', columna)):
                datos = Path(d) / f'{nombre}.diagrama'
                datos.write_text(texto, encoding='utf-8')
                self.assertEqual(gd.main([str(datos)]), 0, nombre)       # el comprobador, sin errores (375 y 1440, claro y oscuro)
                html = figura_dibujada(dict(gd.modelo(gd.leer(texto)), id=nombre))      # la que dibuja el motor al cargar
                # el proceso va por niveles: la de dentro, al abrir la de fuera (todo abierto)
                if nombre == 'columna':
                    html = html[html.index('class="d-vista" data-vista="todo"'):].split('d-notas-svg')[0]
                svgs = re.findall(r'<svg .*?</svg>', html, re.S)
                self.assertTrue(svgs and all('d-carpeta-dentro' in x for x in svgs), nombre)
                if nombre != 'columna':
                    self.assertTrue(all('data-de="act" data-a="skills"' in x for x in svgs), nombre)

    def test_hoy_y_su_propuesta_en_la_misma_orientacion_y_lo_de_al_lado_donde_no_cruce(self):
        # los esquemas de «Cómo se testea hoy» y su propuesta (tarea 474), con compara-con entre ellos: los dos en
        # vertical sin leer el otro (en el piloto se dibujan por separado y hoy salía en horizontal); «Vigilar lo
        # lento», «lado», cruzaba una línea a la derecha a 375 y el generador lo pone a la izquierda
        with tempfile.TemporaryDirectory() as d:
            m = gd.modelo(gd.leer((Path(__file__).parent / 'diagramas' / 'hoy.diagrama').read_text(encoding='utf-8')))
            errores, avisos = gd.concepto(m, Path(d), True)        # sin propuesta.diagrama al lado
            self.assertEqual(m['opciones']['orientacion'], 'vertical')
            for x in ('hoy', 'propuesta'):
                shutil.copy(Path(__file__).parent / 'diagramas' / f'{x}.diagrama', Path(d) / f'{x}.diagrama')
            m = gd.modelo(gd.leer((Path(d) / 'hoy.diagrama').read_text(encoding='utf-8')))
            errores, avisos = gd.concepto(m, Path(d), True)
            self.assertEqual((errores, m['opciones']['orientacion']), ([], 'vertical'))
            self.assertFalse(any('con el que se compara, en' in a for a in avisos), avisos)
            for x in ('hoy', 'propuesta'):
                self.assertEqual(gd.main([str(Path(d) / f'{x}.diagrama'), '--exigir']), 0, x)

    def test_una_flecha_de_un_paso_a_un_bloque_cerrado_llega_a_su_pestana(self):
        # el caso de «Cómo se testea hoy»: de «Lanzar a mano» (en una carpeta) a «Esperar» (en otra, cerrada), por arriba
        texto = chr(10).join(['tipo: proceso', 'nodos:', '  vuelta: Acabar la vuelta', '  pruebas: Lanzar a mano', '  repetir: ¿Falló o cambió? | dec',
                              '  espera: Esperar', '  leer: Leer todo', '  captura: Mirar capturas | externo',
                              'zonas:', '  elegir: ELEGIR A MANO | vuelta, pruebas, repetir', '  lanzar: LANZAR Y LEER | espera, leer, captura',
                              'flechas:', '  inicio > vuelta', '  vuelta > pruebas: A MANO | flujo', '  pruebas > repetir: RESULTADO | flujo',
                              '  repetir > pruebas: REPITE | rojo vuelta', '  pruebas > espera: LENTA', '  espera > leer | flujo',
                              '  leer > captura: SI HAY DUDA | discontinua'])
        with tempfile.TemporaryDirectory() as d:
            datos = Path(d) / 't.diagrama'
            datos.write_text(texto, encoding='utf-8')
            self.assertEqual(gd.main([str(datos), '-o', str(Path(d) / 't.html')]), 0)     # el comprobador, sin errores

    def test_solo_lo_nuevo_y_cerrar_una_carpeta_por_su_nombre(self):
        from playwright.sync_api import sync_playwright
        texto = chr(10).join(['tipo: proceso', 'nodos:', '  a: Uno', '  b: Dos | nuevo', '  c: Tres', 'zonas:', '  z: ZONA | a, b, c',
                              'flechas:', '  a > b', '  b > c'])
        with tempfile.TemporaryDirectory() as d:
            datos = Path(d) / 'n.diagrama'
            datos.write_text(texto, encoding='utf-8')
            ruta = Path(d) / 'n.html'
            self.assertEqual(gd.main([str(datos), '-o', str(ruta)]), 0)          # el comprobador, sin errores
            with sync_playwright() as pw:
                b = cd.navegador(pw)
                p = b.new_page(viewport={'width': 375, 'height': 900})
                p.goto(ruta.resolve().as_uri())
                p.locator('.d-nuevo-b').click()
                self.assertTrue(p.evaluate("document.querySelector('figure').classList.contains('d-solo-nuevo')"))
                vis = lambda: p.evaluate("[...new Set([...document.querySelectorAll('.d-vista')].filter(d => !d.hidden).map(d => d.dataset.vista))].join()")
                self.assertEqual(vis(), 'todo')                       # con más de un elemento, empieza abierta
                next(x for x in p.locator('.d-zona-g').all() if x.is_visible()).click()
                self.assertEqual(vis(), 'cerrado')
                next(x for x in p.locator('[data-nodo="_b0"]').all() if x.is_visible()).click()
                self.assertEqual(vis(), 'todo')                       # una sola carpeta: abrirla es abrirlo todo
                g = next(x for x in p.locator('.d-zona-g').all() if x.is_visible())
                self.assertGreaterEqual(g.bounding_box()['height'], 24)
                g.click()                                             # su nombre la cierra
                self.assertEqual(vis(), 'cerrado')
                b.close()

    def test_una_pagina_mala_da_cada_error(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / 'malo.html'
            ruta.write_text(MALO, encoding='utf-8')
            m = cd.comprobar(ruta, [375], 6.5)[0]
        errores = ' | '.join(m['figuras'][0]['errores'])
        for trozo in ('role="img" con elementos que se pulsan', 'se pulsa en', 'letra de', '«menuda»',
                      'se sale de su caja', '«fuera» se sale del dibujo', 'se pisan', 'dos cajas se pisan',
                      'una línea cruza «cruzado»', 'contraste'):
            self.assertIn(trozo, errores)


if __name__ == '__main__':
    unittest.main()
