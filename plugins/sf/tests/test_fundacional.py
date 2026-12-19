"""Pruebas del generador común de los documentos (skills/crear_documentos/scripts/documento_a_html.py), por los
generadores del fundacional y del informe de las deliberativas: tarjetas con color, icono y plegado, preguntas con
opciones, perfiles por tipo de documento y respaldo.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_*.py"
"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / 'skills'
GENERADOR = SKILLS / 'documento_fundacional' / 'scripts' / 'fundacional_to_html.py'
INFORME = SKILLS / 'informe_deliberativa' / 'scripts' / 'informe_to_html.py'
DECISION = SKILLS / 'crear_documentos' / 'scripts' / 'decision_to_html.py'
RESPALDAR = SKILLS / 'crear_documentos' / 'scripts' / 'respaldar.py'

CABECERA = """---
destino: proyecto
herramientas: ninguna
---
# Prueba

## Uno | Primera {#uno}

Entrada.

"""


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.md = Path(self._tmp.name) / 'doc.md'

    def tearDown(self):
        self._tmp.cleanup()

    def generar(self, cuerpo: str, ok: bool = True, generador: Path = GENERADOR) -> str:
        self.md.write_text(CABECERA + cuerpo, encoding='utf-8')
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(generador), str(self.md), '--identidad', 'ninguna',
                            '--logo', 'ninguno'], capture_output=True, text=True, encoding='utf-8')
        self.stderr = r.stderr
        if not ok:
            self.assertNotEqual(r.returncode, 0)
            return r.stderr
        self.assertEqual(r.returncode, 0, r.stderr)
        return self.md.with_suffix('.html').read_text(encoding='utf-8')


class Tarjetas(Base):
    def test_sin_opciones_igual_que_siempre(self):
        h = self.generar("::: tarjetas 2\n\n### A\n\nTexto a.\n\n### B\n\nTexto b.\n\n:::\n")
        self.assertIn('<div class="tarjetas cols-2">', h)
        self.assertEqual(h.count('<article class="tarjeta">'), 2)
        self.assertNotIn('con-cabecera', h.split('</style>')[-1])

    def test_color_icono_y_plegable(self):
        h = self.generar("::: tarjetas 3 plegables\n\n#### Código {color=turquesa icono=codigo} {: #cod}\n\n"
                         "Tipos\n:   - implementar\n    - corregir\n\n#### Otra\n\nTexto.\n\n:::\n")
        cuerpo = h.split('<main')[1]
        self.assertIn('<details class="tarjeta con-cabecera con-color plegable" id="cod"', cuerpo)
        self.assertIn('--c:#1f7a7a', cuerpo)
        self.assertRegex(cuerpo, r'<summary class="tarjeta-cabecera">\s*<svg class="tarjeta-icono"')
        self.assertIn('<h4 class="tarjeta-titulo">Código</h4>', cuerpo)
        self.assertIn('<li>implementar</li>', cuerpo)  # el Markdown de dentro se convierte
        self.assertIn('<details class="tarjeta con-cabecera plegable"', cuerpo)  # sin color, también plegable
        self.assertNotIn('{color', cuerpo)

    def test_color_sin_plegar(self):
        h = self.generar("::: tarjetas 2\n\n### A {color=#123456}\n\nTexto.\n\n:::\n")
        self.assertIn('<article class="tarjeta con-cabecera con-color" style="--c:#123456', h)
        self.assertRegex(h, r'<div class="tarjeta-cabecera">\s*<h3 class="tarjeta-titulo">A</h3>\s*</div>')

    def test_colores_de_significado_en_el_informe(self):
        # Tarea 409: el informe genera {color=correcto} (y aviso, error, info) sin estilo.json; la 1.9.3 paraba
        # con «Color de tarjeta no válido: correcto». El valor de cada color lo fija el estilo: aquí, solo que lo hay.
        tarjetas = ''.join(f"#### {c} {{color={c}}}\n\nX.\n\n" for c in ('correcto', 'aviso', 'error', 'info'))
        h = self.generar(f"::: tarjetas 2\n\n{tarjetas}:::\n", generador=INFORME)
        self.assertEqual(len(re.findall(r'class="tarjeta con-cabecera con-color" style="--c:#[0-9a-fA-F]{6};', h)), 4)
        self.assertNotIn('{color', h.split('<main')[1])

    def test_errores(self):
        self.assertIn('Color de tarjeta no válido', self.generar("::: tarjetas 2\n\n### A {color=rosa}\n\nX.\n\n:::\n", ok=False))
        self.assertIn('Icono de tarjeta desconocido', self.generar("::: tarjetas 2\n\n### A {icono=gato}\n\nX.\n\n:::\n", ok=False))
        self.assertIn('Opción de tarjeta desconocida', self.generar("::: tarjetas 2\n\n### A {tamano=2}\n\nX.\n\n:::\n", ok=False))


PREGUNTAS = """::: preguntas 2 plegables

### 1 · Abierta {recomendada=A} {: #p1}

Contexto.

Opción A
:   Uno.

Opción B
:   Dos.

Recomendación
:   **A.** Porque sí.

### 2 · Decidida por aplicar {estado=por-aplicar recomendada=A elegida=B}

Opción A
:   Uno.

Opción B
:   Dos.

Decisión
:   B.

### 3 · Separada por aplicar {estado=por-aplicar destino=tarea_303 recomendada=A}

Opción A
:   Uno.

Opción B
:   Dos.

:::
"""


class Preguntas(Base):
    def test_estado_y_opciones(self):
        h = self.generar(PREGUNTAS, generador=INFORME).split('<main')[1]
        self.assertIn('<div class="tarjetas preguntas cols-2">', h)
        self.assertRegex(h, r'<details class="tarjeta con-cabecera pregunta abierta plegable"[^>]*id="p1"')
        self.assertIn('<span class="estado-pregunta abierta">Abierta</span>', h)
        self.assertIn('<span class="estado-pregunta decidida por-aplicar">Decidida · B · por aplicar</span>', h)
        self.assertIn('<span class="estado-pregunta separada por-aplicar">Separada · tarea 303 · por aplicar</span>', h)
        self.assertRegex(h, r'<details class="tarjeta con-cabecera pregunta decidida por-aplicar plegable"')
        self.assertIn('<dt class="opcion recomendada">Opción A<span class="marca-opcion recomendada">Recomendada</span></dt>', h)
        self.assertIn('<dt class="opcion elegida">Opción B<span class="marca-opcion elegida">Elegida</span></dt>', h)
        self.assertIn('<dd class="opcion recomendada descartada">', h)
        self.assertIn('<dt class="recomendacion">Recomendación</dt>', h)
        self.assertIn('<dt class="decision">Decisión</dt>', h)
        self.assertNotIn('{estado', h)

    def test_errores(self):
        e = self.generar("::: preguntas\n\n### P {recomendada=C}\n\nOpción A\n:   x\n\n:::\n", ok=False, generador=INFORME)
        self.assertIn('no tiene «Opción C»', e)
        e = self.generar("::: preguntas\n\n### P {elegida=A}\n\nOpción A\n:   x\n\n:::\n", ok=False, generador=INFORME)
        self.assertIn('solo vale con estado=decidida', e)
        e = self.generar("::: preguntas\n\n### P {estado=por-aplicar}\n\nOpción A\n:   x\n\n:::\n", ok=False, generador=INFORME)
        self.assertIn('Una pregunta por aplicar lleva', e)
        e = self.generar("::: preguntas\n\n### P {estado=pendiente}\n\nOpción A\n:   x\n\n:::\n", ok=False, generador=INFORME)
        self.assertIn('Estado de pregunta no válido', e)
        e = self.generar("::: preguntas\n\n### P {color=verde}\n\nOpción A\n:   x\n\n:::\n", ok=False, generador=INFORME)
        self.assertIn('Opción de pregunta desconocida', e)

    def test_las_decididas_y_separadas_ya_aplicadas_no_salen(self):
        # Decisión 511: solo se ven las abiertas y las por aplicar; las demás dejan su ancla y nada más.
        md = ("Un ejemplo\n{: data-pregunta=\"p4\" data-opcion=\"A\"}\n\n::: preguntas 2\n\n"
              "### 1 · Abierta {recomendada=A} {: #p1}\n\nOpción A\n:   Uno.\n\nOpción B\n:   Dos.\n\n"
              "### 4 · Ya decidida {estado=decidida elegida=A recomendada=A} {: #p4}\n\nOpción A\n:   Uno.\n\n"
              "### 5 · Ya separada {estado=separada destino=tarea_9} {: #p5}\n\nOpción A\n:   Uno.\n\n"
              "### Sin ancla {estado=decidida elegida=A}\n\nOpción A\n:   Uno.\n\n:::\n")
        h = self.generar(md, generador=INFORME).split('<main')[1]
        self.assertIn('id="p1"', h)
        for texto in ('Ya decidida', 'Ya separada', 'Sin ancla', 'estado-pregunta decidida', 'estado-pregunta separada'):
            self.assertNotIn(texto, h)
        self.assertIn('<div class="pregunta-aplicada" id="p4"></div>', h)  # los enlaces a la pregunta siguen llevando
        self.assertIn('<div class="pregunta-aplicada" id="p5"></div>', h)
        self.assertNotIn('data-pregunta="p4"', h)  # su opción en su sitio deja de serlo
        self.assertEqual(h.count('<div class="tarjetas preguntas cols-2">'), 1)
        # Sin ninguna pregunta que se vea, no queda la rejilla vacía ni el kit de respuestas.
        h = self.generar(md.replace("### 1 · Abierta {recomendada=A} {: #p1}", "### 1 · Abierta {estado=decidida elegida=A} {: #p1}"),
                         generador=INFORME)
        self.assertNotIn('tarjetas preguntas', h.split('<main')[1])
        self.assertNotIn('data-kit="tools/kit_documentos/respuestas.js"', h)

    def test_aviso_sin_recomendacion(self):
        self.generar("::: preguntas\n\n### P\n\nOpción A\n:   x\n\n:::\n", generador=INFORME)
        self.assertIn('no tiene opción recomendada', self.stderr)


class Perfiles(Base):
    def test_el_fundacional_usa_preguntas(self):
        self.assertIn('<div class="tarjetas preguntas cols-2">', self.generar(PREGUNTAS))

    def test_un_recurso_fuera_del_perfil_se_detiene(self):
        e = self.generar("::: fuentes\n\n- X {: #src-X}\n\n:::\n", ok=False, generador=DECISION)
        self.assertIn('no usa el recurso «::: fuentes»', e)

    def test_tipo_por_defecto(self):
        self.assertIn('<title>Prueba · Documento fundacional</title>', self.generar("Texto.\n"))
        self.assertIn('<title>Prueba · Informe</title>', self.generar("Texto.\n", generador=INFORME))

    def test_rutas_del_kit_comunes(self):
        h = self.generar("Texto.\n")
        self.assertIn('data-kit="skills/crear_documentos/assets/estilo_documento.css"', h)
        self.assertIn('data-kit="skills/crear_documentos/assets/plegado.js"', h)
        self.assertNotIn('documento_fundacional/assets', h)


class Respaldo(unittest.TestCase):
    def test_respalda_md_y_html_y_no_pisa(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            md = Path(d) / 'Informe.md'
            md.write_text('uno', encoding='utf-8')
            md.with_suffix('.html').write_text('<p>uno</p>', encoding='utf-8')
            orden = [sys.executable, '-I', '-X', 'utf8', str(RESPALDAR), str(md), 'Sin mapa']
            r = subprocess.run(orden, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((Path(d) / '_respaldo' / 'Informe_antes-sin-mapa.md').read_text(encoding='utf-8'), 'uno')
            self.assertTrue((Path(d) / '_respaldo' / 'Informe_antes-sin-mapa.html').is_file())
            r = subprocess.run(orden, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stderr)  # con el nombre cogido, -2 (decisión 393)
            self.assertTrue((Path(d) / '_respaldo' / 'Informe_antes-sin-mapa-2.md').is_file())
            self.assertTrue((Path(d) / '_respaldo' / 'Informe_antes-sin-mapa-2.html').is_file())

    def test_no_duplica_antes(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            md = Path(d) / 'Informe.md'
            md.write_text('uno', encoding='utf-8')
            for motivo, nombre in (('antes-rediseno', 'rediseno'), ('Antes de mapa', 'de-mapa'), ('antes-antes-x', 'x')):
                r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(RESPALDAR), str(md), motivo],
                                   capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertTrue((Path(d) / '_respaldo' / f'Informe_antes-{nombre}.md').is_file(), motivo)
            self.assertFalse(list((Path(d) / '_respaldo').glob('*antes-antes*')))
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(RESPALDAR), str(md), 'antes'],
                               capture_output=True, text=True, encoding='utf-8')
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('no puede quedar vacío', r.stderr)


class Avisos(Base):
    def test_etiquetas_sueltas_fuera_del_codigo(self):
        self.generar('Va a <documento> y a `<otro>`, con <strong>negrita</strong> y <https://ejemplo.org>.\n\n'
                     '```text\n<ruta>\n```\n')
        self.assertIn('«<documento>»', self.stderr)
        self.assertNotIn('<otro>', self.stderr)
        self.assertNotIn("<ruta>", self.stderr)
        self.assertNotIn('strong', self.stderr)
        self.assertNotIn('ejemplo.org', self.stderr)


class IconosPropios(unittest.TestCase):
    def test_iconos_de_la_identidad(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            ident = Path(d) / 'docs' / 'identidad'
            ident.mkdir(parents=True)
            (ident / 'casa.svg').write_text('<svg viewBox="0 0 24 24"><path d="M3 11l9-8 9 8"/></svg>', encoding='utf-8')
            (ident / 'identidad.json').write_text('{"iconos": {"cohete": "<path d=\\"M12 2l4 8\\"/>", "casa": "casa.svg"}}',
                                                  encoding='utf-8')
            md = Path(d) / 'docs' / 'doc.md'
            md.write_text(CABECERA + '::: tarjetas 2\n\n### A {icono=cohete}\n\nX.\n\n### B {icono=casa}\n\nY.\n\n:::\n',
                          encoding='utf-8')
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(GENERADOR), str(md), '--logo', 'ninguno'],
                               capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stderr)
            h = md.with_suffix('.html').read_text(encoding='utf-8')
            self.assertIn('<path d="M12 2l4 8"/></svg>', h)
            self.assertIn('<path d="M3 11l9-8 9 8"/></svg>', h)


if __name__ == '__main__':
    unittest.main()


class TareaEnLaCabecera(unittest.TestCase):
    """«Tarea N» sobre el título de la portada del informe: del campo «tarea» o del «estado»; sin ninguno, nada."""

    def generar(self, cabecera: str) -> str:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            md = Path(d) / 'doc.md'
            md.write_text('---\ndestino: proyecto\nherramientas: ninguna\n' + cabecera + '---\n# Prueba\n\n## Uno | Primera {#uno}\n\nTexto.\n',
                          encoding='utf-8')
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(INFORME), str(md), '--identidad', 'ninguna',
                                '--logo', 'ninguno'], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stderr)
            return md.with_suffix('.html').read_text(encoding='utf-8')

    def test_del_estado(self):
        html = self.generar('estado: Decidido · Tarea 303\n')
        self.assertEqual(html.count('portada-tarea">Tarea 303<'), 1)
        self.assertLess(html.index('portada-tarea'), html.index('class="titular"'))

    def test_del_campo_tarea_manda(self):
        html = self.generar('estado: Decidido · Tarea 303\ntarea: 477\n')
        self.assertIn('portada-tarea">Tarea 477<', html)
        self.assertNotIn('Tarea 303<', html.split('</header>')[0])

    def test_sin_tarea_no_pinta_nada(self):
        self.assertNotIn('portada-tarea">', self.generar('estado: Decidido\n'))
