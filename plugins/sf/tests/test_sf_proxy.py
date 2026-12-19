"""Pruebas de tools/sf_proxy.py, el servidor local de una sesión con la SF (tarea 475, decisiones 416 y 417): solo en
127.0.0.1, páginas registradas con un token nuevo por apertura, peticiones numeradas, Host y Origin propios, sin CORS,
límites de tamaño y ritmo, y los acuses.

python -I -X utf8 -m pytest plugins/sf/tests/test_sf_proxy.py
"""
import http.client
import http.server
import importlib.util
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / 'tools' / 'sf_proxy.py'
_spec = importlib.util.spec_from_file_location('sf_proxy', TOOL)
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)

PAGINA = '<!doctype html><html><head><meta charset="utf-8"><title>Informe</title></head><body>Hola</body></html>'


class Reloj:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name).resolve()
        (self.raiz / 'sf' / 'informes').mkdir(parents=True)
        self.html = self.raiz / 'sf' / 'informes' / 'Un informe.html'
        self.html.write_text(PAGINA, encoding='utf-8')
        (self.raiz / 'sf' / 'informes' / 'logo.png').write_bytes(b'\x89PNG')
        (self.raiz / 'sf' / 'informes' / 'otro.html').write_text('otro', encoding='utf-8')
        (self.raiz / '.sf').mkdir()
        (self.raiz / '.sf' / 'secreto.json').write_text('{}', encoding='utf-8')
        (self.raiz / 'fuera.css').write_text('x', encoding='utf-8')
        self.lineas = []
        self.fotos = []  # las instantáneas de las páginas, aparte de las peticiones
        self.reloj = Reloj()
        self.registro = self.raiz / 'registro.jsonl'
        self.srv = sp.Servidor(0, lambda x: (self.fotos if x['tipo'] == 'paginas' else self.lineas).append(x), sp.Registro(str(self.registro), str(self.raiz)), self.reloj)
        self.hilo = threading.Thread(target=self.srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True)
        self.hilo.start()
        self.origen = f'http://127.0.0.1:{self.srv.puerto}'

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def pedir(self, metodo, camino, cuerpo=None, cabeceras=None, host=None):
        c = http.client.HTTPConnection('127.0.0.1', self.srv.puerto, timeout=5)
        h = {'Host': host or f'127.0.0.1:{self.srv.puerto}', **(cabeceras or {})}
        h = {k: v for k, v in h.items() if v is not None}
        datos = cuerpo.encode('utf-8') if isinstance(cuerpo, str) else cuerpo
        c.request(metodo, camino, body=datos, headers=h)
        r = c.getresponse()
        texto = r.read()
        c.close()
        return r.status, dict(r.getheaders()), texto

    def mod(self, orden, datos, clave=None, cabeceras=None):
        st, h, t = self.pedir('POST', f'/_mod/{orden}', json.dumps(datos),
                              {'X-SF-Clave': self.srv.clave if clave is None else clave, **(cabeceras or {})})
        return st, json.loads(t)

    def registrar(self, **mas):
        st, r = self.mod('registrar', {'archivo': str(self.html), 'raiz': str(self.raiz), 'titulo': 'Un informe',
                                       'nombre': 'sf/informes/Un informe.html', **mas})
        self.assertEqual(st, 200, r)
        return r

    def enviar(self, token, n, cuerpo='{"a": 1}', camino='/api/respuestas', metodo='POST', cabeceras=None):
        h = {'X-SF-Token': token, 'X-SF-N': str(n), 'Origin': self.origen, 'Content-Type': 'application/json',
             **(cabeceras or {})}
        st, _, t = self.pedir(metodo, camino, cuerpo, h)
        return st, json.loads(t)


class Escucha(Base):
    def test_solo_en_127_0_0_1(self):
        self.assertEqual(self.srv.server_address[0], '127.0.0.1')

    def test_puerto_preferido_y_otro_si_esta_ocupado(self):
        libre = socket.socket()
        libre.bind(('127.0.0.1', 0))
        puerto = libre.getsockname()[1]
        libre.close()
        s = sp.Servidor(puerto, lambda d: None, sp.Registro(None, None))
        self.assertEqual(s.puerto, puerto)
        otro = sp.Servidor(puerto, lambda d: None, sp.Registro(None, None))
        self.assertNotEqual(otro.puerto, puerto)
        s.server_close()
        otro.server_close()

    def test_sin_cabeceras_cors(self):
        for metodo, camino in (('OPTIONS', '/api/respuestas'), ('GET', '/sf/acuses'), ('POST', '/api/x')):
            _, h, _ = self.pedir(metodo, camino, cabeceras={'Origin': 'https://ajena.example'})
            self.assertFalse([k for k in h if k.lower().startswith('access-control')], h)

    def test_host_ajeno_se_rechaza(self):
        r = self.registrar()
        camino = r['url'][len(self.origen):]
        for host in ('ajena.example', f'ajena.example:{self.srv.puerto}', f'localhost:{self.srv.puerto}'):
            st, _, _ = self.pedir('GET', camino, host=host)
            self.assertEqual(st, 403, host)


class Paginas(Base):
    def test_registrar_pide_la_clave_y_ningun_origin(self):
        datos = {'archivo': str(self.html)}
        self.assertEqual(self.mod('registrar', datos, clave='otra')[0], 403)
        self.assertEqual(self.mod('registrar', datos, clave='')[0], 403)
        self.assertEqual(self.mod('registrar', datos, clave='clavé')[0], 403)
        self.assertEqual(self.mod('registrar', datos, cabeceras={'Origin': self.origen})[0], 403)
        self.assertEqual(self.mod('registrar', datos)[0], 200)

    def test_solo_html_que_existe_dentro_de_su_raiz(self):
        self.assertEqual(self.mod('registrar', {'archivo': str(self.raiz / 'no.html')})[0], 400)
        self.assertEqual(self.mod('registrar', {'archivo': str(self.raiz / 'fuera.css')})[0], 400)
        self.assertEqual(self.mod('registrar', {'archivo': str(self.html), 'raiz': str(self.raiz / '.sf')})[0], 400)

    def test_sirve_la_pagina_con_su_token_dentro_sin_cambiar_el_archivo(self):
        r = self.registrar()
        self.assertTrue(r['url'].startswith(f'{self.origen}/p/{r["token"]}/sf/informes/Un%20informe.html'))
        st, h, t = self.pedir('GET', r['url'][len(self.origen):])
        self.assertEqual(st, 200)
        html = t.decode('utf-8')
        self.assertIn('<head><script id="sf-conexion">window.SF=Object.freeze(', html)
        sf = json.loads(html.split('Object.freeze(', 1)[1].split(');</script>', 1)[0])
        self.assertEqual(sf, {'token': r['token'], 'pagina': 'Un informe', 'ruta': 'sf/informes/Un informe.html',
                              'api': '/api/', 'acuses': '/sf/acuses', 'estado': '/sf/estado', 'ultimo': 0,
                              'version': sp.version_de(self.html)})
        self.assertEqual(self.html.read_text(encoding='utf-8'), PAGINA)
        self.assertEqual(h['Referrer-Policy'], 'no-referrer')
        self.assertEqual(h['Cache-Control'], 'no-store')
        self.assertIn('text/html', h['Content-Type'])

    def test_el_titulo_no_rompe_el_script(self):
        r = self.registrar(titulo='</script><b>x')
        _, _, t = self.pedir('GET', r['url'][len(self.origen):])
        self.assertNotIn('</script><b>', t.decode('utf-8'))

    def test_sin_token_o_con_otro_no_sirve(self):
        self.registrar()
        for camino in ('/p/', '/p/otro/sf/informes/Un%20informe.html', '/sf/informes/Un%20informe.html'):
            st, _, _ = self.pedir('GET', camino)
            self.assertIn(st, (401, 404), camino)

    def test_abrir_de_nuevo_da_otro_token_y_el_anterior_deja_de_valer(self):
        a = self.registrar()
        b = self.registrar()
        self.assertNotEqual(a['token'], b['token'])
        self.assertEqual(self.pedir('GET', a['url'][len(self.origen):])[0], 401)
        self.assertEqual(self.pedir('GET', b['url'][len(self.origen):])[0], 200)
        st, r = self.enviar(a['token'], 1)
        self.assertEqual(st, 401)
        self.assertIn('ábrela de nuevo desde la SF', r['error'])

    def test_recursos_de_su_raiz_pero_ningun_otro_html_ni_ocultos_ni_de_fuera(self):
        r = self.registrar()
        base = f'/p/{r["token"]}/'
        self.assertEqual(self.pedir('GET', base + 'sf/informes/logo.png')[0], 200)
        self.assertEqual(self.pedir('GET', base + 'fuera.css')[0], 200)
        for camino in ('sf/informes/otro.html', '.sf/secreto.json', 'sf/../.sf/secreto.json', '../fuera.css',
                       'sf/informes/%2e%2e/%2e%2e/.sf/secreto.json', 'sf/informes/no.png'):
            self.assertEqual(self.pedir('GET', base + camino)[0], 404, camino)

    def test_sin_titulo_el_de_la_pagina(self):
        st, r = self.mod('registrar', {'archivo': str(self.html)})
        _, _, t = self.pedir('GET', r['url'][len(self.origen):])
        self.assertIn('"pagina": "Informe"', t.decode('utf-8'))
        self.assertIn('"ruta": "Un informe.html"', t.decode('utf-8'))

    def test_raiz_por_omision_la_carpeta_del_archivo(self):
        st, r = self.mod('registrar', {'archivo': str(self.html)})
        self.assertEqual(st, 200)
        self.assertTrue(r['url'].endswith('/Un%20informe.html'))
        self.assertEqual(self.pedir('GET', f'/p/{r["token"]}/fuera.css')[0], 404)

    def test_desde_otra_web_no_se_abre(self):
        r = self.registrar()
        camino = r['url'][len(self.origen):]
        self.assertEqual(self.pedir('GET', camino, cabeceras={'Sec-Fetch-Site': 'cross-site'})[0], 403)
        self.assertEqual(self.pedir('GET', camino, cabeceras={'Sec-Fetch-Site': 'none'})[0], 200)
        self.assertEqual(self.pedir('GET', camino, cabeceras={'Origin': 'https://ajena.example'})[0], 403)


ANTIGUA = ('<!doctype html><html data-herramientas="buscador notas"><head><title>Visión · Documento fundacional</title>'
           '<style data-kit="tools/kit_documentos/herramientas.css">.x{}</style></head><body><main>Hola</main>'
           '<script data-kit="tools/kit_documentos/herramientas.js">var s = "</body>";</script></body></html>')


class PaginaAntigua(Base):
    """Un documento de la SF generado antes de los comentarios se sirve con lo que le falta del kit (tarea 517)."""

    def servir(self, contenido, md=False):
        self.html.write_text(contenido, encoding='utf-8')
        if md:
            self.html.with_suffix('.md').write_text('# x', encoding='utf-8')
        r = self.registrar(titulo='Visión · Documento fundacional')
        return r, self.pedir('GET', r['url'][len(self.origen):])[2].decode('utf-8')

    def test_se_sirve_con_comentarios_y_datos_minimos_sin_cambiar_el_archivo(self):
        r, html = self.servir(ANTIGUA, md=True)
        self.assertEqual(r['kitAnadido'], ['actualizar.js', 'comentarios.js'])
        for pieza in ('actualizar.css', 'comentarios.css', 'actualizar.js', 'comentarios.js'):
            self.assertEqual(html.count(f'data-kit="tools/kit_documentos/{pieza}"'), 1, pieza)
        self.assertNotIn('data-kit="tools/kit_documentos/respuestas.js"', html)
        cabeza, cuerpo = html.split('</head>', 1)
        self.assertIn('comentarios.css', cabeza)
        # Los scripts, tras herramientas.js (el último </body>, no el del texto del script) y en el orden del generador.
        self.assertLess(cuerpo.index('herramientas.js'), cuerpo.index('id="sf-documento"'))
        self.assertLess(cuerpo.index('id="sf-documento"'), cuerpo.index('data-kit="tools/kit_documentos/actualizar.js"'))
        self.assertLess(cuerpo.index('actualizar.js"'), cuerpo.index('comentarios.js"'))
        self.assertTrue(html.rstrip().endswith('</body></html>'))
        meta = json.loads(html.split('id="sf-documento">', 1)[1].split('</script>', 1)[0])
        self.assertEqual((meta['titulo'], meta['tipo'], meta['fuente'], meta['kitAnadido']),
                         ('Visión', 'Documento fundacional', 'Un informe.md', True))
        self.assertEqual(self.html.read_text(encoding='utf-8'), ANTIGUA)

    def test_con_preguntas_abiertas_tambien_las_respuestas(self):
        r, html = self.servir(ANTIGUA.replace('<main>Hola', '<main><article class="tarjeta pregunta abierta">¿?</article>'))
        self.assertEqual(r['kitAnadido'], ['actualizar.js', 'comentarios.js', 'respuestas.js'])
        self.assertIn('data-kit="tools/kit_documentos/respuestas.css"', html)
        self.assertLess(html.index('comentarios.js"'), html.index('data-kit="tools/kit_documentos/respuestas.js"'))

    def test_con_sus_datos_no_los_repite(self):
        _, html = self.servir(ANTIGUA.replace('<main>', '<script type="application/json" id="sf-documento">{}</script><main>'))
        self.assertEqual(html.count('id="sf-documento"'), 1)
        self.assertIn('comentarios.js"', html)

    def test_al_dia_o_sin_kit_tal_cual(self):
        al_dia = ANTIGUA.replace('</body>', '<script data-kit="tools/kit_documentos/comentarios.js"></script></body>')
        r, html = self.servir(al_dia)
        self.assertEqual(r['kitAnadido'], [])
        self.assertNotIn('actualizar.js', html)
        self.assertEqual(sp.con_kit(PAGINA, 'Informe'), PAGINA)
        self.assertEqual(sp.piezas_que_faltan(PAGINA), [])


class Peticiones(Base):
    def test_una_peticion_llega_al_mod_y_se_acusa_enviada(self):
        r = self.registrar()
        st, a = self.enviar(r['token'], 1, '{"elegidas": {"p7": "A"}}')
        self.assertEqual(st, 202)
        self.assertEqual(a, {'id': 1, 'n': 1, 'estado': 'enviada'})
        self.assertEqual(self.lineas, [{'tipo': 'peticion', 'id': 1, 'pagina': 'Un informe',
                                        'ruta': 'sf/informes/Un informe.html', 'metodo': 'POST',
                                        'camino': '/api/respuestas', 'n': 1, 'tipoContenido': 'application/json',
                                        'cuerpo': '{"elegidas": {"p7": "A"}}'}])

    def test_cualquier_metodo_y_camino(self):
        r = self.registrar()
        self.assertEqual(self.enviar(r['token'], 1, '', '/api/otra/cosa', 'PUT')[0], 202)
        self.assertEqual(self.enviar(r['token'], 2, None, '/api', 'GET', {'Origin': None})[0], 202)
        self.assertEqual([x['metodo'] for x in self.lineas], ['PUT', 'GET'])

    def test_numero_repetido_o_anterior_se_rechaza(self):
        r = self.registrar()
        self.assertEqual(self.enviar(r['token'], 3)[0], 202)
        st, a = self.enviar(r['token'], 3)
        self.assertEqual(st, 409)
        self.assertEqual(a['ultimo'], 3)
        self.assertEqual(self.enviar(r['token'], 2)[0], 409)
        self.assertEqual(self.enviar(r['token'], 4)[0], 202)
        self.assertEqual(len(self.lineas), 2)

    def test_sin_numero_no_atiende(self):
        r = self.registrar()
        for n in ('', 'x'):
            self.assertEqual(self.enviar(r['token'], n)[0], 400)

    def test_al_recargar_la_pagina_sabe_el_ultimo_numero(self):
        r = self.registrar()
        self.enviar(r['token'], 5)
        _, _, t = self.pedir('GET', r['url'][len(self.origen):])
        self.assertIn('"ultimo": 5', t.decode('utf-8'))

    def test_con_token_nuevo_la_numeracion_empieza_de_nuevo(self):
        a = self.registrar()
        self.enviar(a['token'], 5)
        b = self.registrar()
        self.assertEqual(self.enviar(b['token'], 1)[0], 202)

    def test_sin_token_no_atiende(self):
        self.registrar()
        st, _ = self.enviar('', 1)
        self.assertEqual(st, 401)
        self.assertEqual(self.lineas, [])

    def test_origen_ajeno_o_sin_origen_se_rechaza(self):
        r = self.registrar()
        self.assertEqual(self.enviar(r['token'], 1, cabeceras={'Origin': 'https://ajena.example'})[0], 403)
        self.assertEqual(self.enviar(r['token'], 2, cabeceras={'Origin': 'null'})[0], 403)
        self.assertEqual(self.enviar(r['token'], 3, cabeceras={'Origin': None})[0], 403)
        self.assertEqual(self.enviar(r['token'], 4, cabeceras={'Sec-Fetch-Site': 'cross-site'})[0], 403)
        self.assertEqual(self.lineas, [])

    def test_tamano_maximo(self):
        r = self.registrar()
        self.assertEqual(self.enviar(r['token'], 1, 'x' * sp.MAX_CUERPO)[0], 202)
        self.assertEqual(self.enviar(r['token'], 2, 'x' * (sp.MAX_CUERPO + 1))[0], 413)
        self.assertEqual(len(self.lineas), 1)

    def test_cuerpo_muy_grande_recibe_su_413(self):
        # Antes, el servidor contestaba y cerraba sin leer lo recibido: Windows cortaba la conexión (WinError 10053).
        r = self.registrar()
        for n in range(3):
            self.assertEqual(self.enviar(r['token'], n + 1, 'x' * (4 * 1024 * 1024))[0], 413)
        self.assertEqual(self.lineas, [])

    def test_cuerpo_que_se_escribe_despacio_no_ocupa_un_hilo(self):
        r = self.registrar()
        s = socket.create_connection(('127.0.0.1', self.srv.puerto), timeout=10)
        s.sendall((f'POST /api/respuestas HTTP/1.1\r\nHost: 127.0.0.1:{self.srv.puerto}\r\nOrigin: {self.origen}\r\n'
                   f'X-SF-Token: {r["token"]}\r\nX-SF-N: 1\r\nContent-Length: 100000000\r\n\r\n').encode())
        s.sendall(b'x' * 1000)  # y no manda más
        t = time.monotonic()
        datos = b''
        while True:
            try:
                d = s.recv(65536)
            except OSError:
                break
            if not d:
                break
            datos += d
        s.close()
        self.assertTrue(datos.startswith(b'HTTP/1.1 413'), datos[:60])
        self.assertLess(time.monotonic() - t, 8)

    def test_cuerpo_que_no_es_utf8(self):
        r = self.registrar()
        self.assertEqual(self.enviar(r['token'], 1, b'\xff\xfe')[0], 400)

    def test_ritmo_por_pagina_y_el_numero_rechazado_no_se_gasta(self):
        r = self.registrar()
        for n in range(1, sp.RITMO_PAGINA + 1):
            self.assertEqual(self.enviar(r['token'], n)[0], 202)
        n = sp.RITMO_PAGINA + 1
        self.assertEqual(self.enviar(r['token'], n)[0], 429)
        self.reloj.t += sp.VENTANA
        self.assertEqual(self.enviar(r['token'], n)[0], 202)

    def test_ritmo_total(self):
        paginas = []
        for i in range(4):
            p = self.raiz / f'p{i}.html'
            p.write_text(PAGINA, encoding='utf-8')
            paginas.append(self.mod('registrar', {'archivo': str(p)})[1]['token'])
        aceptadas = 0
        for i in range(sp.RITMO_TOTAL + 4):
            st, _ = self.enviar(paginas[i % 4], i // 4 + 1)
            aceptadas += st == 202
        self.assertEqual(aceptadas, sp.RITMO_TOTAL)

    def test_registro_de_lo_recibido(self):
        r = self.registrar()
        self.enviar(r['token'], 1, 'hola')
        self.enviar(r['token'], 1, 'otra vez')
        tipos = [json.loads(x)['tipo'] for x in self.registro.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(tipos, ['registrada', 'peticion', 'rechazada'])


class Acuses(Base):
    def test_el_mod_acusa_y_la_pagina_lo_ve(self):
        r = self.registrar()
        self.enviar(r['token'], 1)
        self.enviar(r['token'], 2)
        self.assertEqual(self.mod('acuse', {'id': 1, 'estado': 'en-el-chat'}), (200, {'id': 1, 'estado': 'en-el-chat'}))
        self.assertEqual(self.mod('acuse', {'id': 2, 'estado': 'en-el-prompt'})[0], 200)
        st, _, t = self.pedir('GET', '/sf/acuses', cabeceras={'X-SF-Token': r['token']})
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(t), {'acuses': {'1': 'en-el-chat', '2': 'en-el-prompt'}})

    def test_acuse_no_valido(self):
        r = self.registrar()
        self.enviar(r['token'], 1)
        self.assertEqual(self.mod('acuse', {'id': 1, 'estado': 'leida'})[0], 400)
        self.assertEqual(self.mod('acuse', {'id': 9, 'estado': 'en-el-chat'})[0], 404)
        self.assertEqual(self.mod('acuse', {'id': 1, 'estado': 'en-el-chat'}, clave='x')[0], 403)

    def test_acuses_solo_de_su_pagina_y_con_token(self):
        r = self.registrar()
        self.enviar(r['token'], 1)
        otra = self.raiz / 'otra.html'
        otra.write_text(PAGINA, encoding='utf-8')
        t2 = self.mod('registrar', {'archivo': str(otra)})[1]['token']
        _, _, t = self.pedir('GET', '/sf/acuses', cabeceras={'X-SF-Token': t2})
        self.assertEqual(json.loads(t), {'acuses': {}})
        self.assertEqual(self.pedir('GET', '/sf/acuses')[0], 401)


class EstadoDeLaPagina(Base):
    """Lo que la página consulta para ponerse al día en su sitio (decisión 419): acuses, avisos y versión."""

    def estado(self, token):
        st, _, t = self.pedir('GET', '/sf/estado', cabeceras={'X-SF-Token': token})
        self.assertEqual(st, 200, t)
        return json.loads(t)

    def test_un_aviso_a_un_comentario_lleva_su_estado(self):
        r = self.registrar()
        self.assertEqual(self.mod('aviso', {'archivo': str(self.html), 'texto': 'Lo cambio.', 'para': 'comentario', 'ref': 'c1',
                                            'estado': 'en-curso'}), (200, {'paginas': 1}))
        self.assertEqual(self.estado(r['token'])['avisos'],
                         [{'id': 1, 'texto': 'Lo cambio.', 'para': 'comentario', 'ref': 'c1', 'estado': 'en-curso'}])
        self.assertEqual(self.mod('aviso', {'archivo': str(self.html), 'texto': 'x', 'estado': 'hecho'})[0], 400)

    def test_acuses_avisos_y_version(self):
        r = self.registrar()
        self.enviar(r['token'], 1)
        self.mod('acuse', {'id': 1, 'estado': 'en-el-chat'})
        self.assertEqual(self.mod('aviso', {'id': 1, 'texto': ' Claude está con lo que enviaste. '}), (200, {'paginas': 1}))
        e = self.estado(r['token'])
        self.assertEqual(e['acuses'], {'1': 'en-el-chat'})
        self.assertEqual(e['avisos'], [{'id': 1, 'texto': 'Claude está con lo que enviaste.'}])
        self.assertEqual(e['version'], sp.version_de(self.html))

    def test_la_version_cambia_al_regenerar_la_pagina(self):
        r = self.registrar()
        antes = self.estado(r['token'])['version']
        self.html.write_text(PAGINA + '<!-- regenerada -->', encoding='utf-8')
        self.assertNotEqual(antes, self.estado(r['token'])['version'])

    def test_un_aviso_va_a_la_pagina_de_su_peticion_o_a_todas(self):
        r = self.registrar()
        otra = self.raiz / 'otra.html'
        otra.write_text(PAGINA, encoding='utf-8')
        t2 = self.mod('registrar', {'archivo': str(otra)})[1]['token']
        self.enviar(r['token'], 1)
        self.mod('aviso', {'id': 1, 'texto': 'solo a la primera'})
        self.assertEqual(self.mod('aviso', {'texto': 'a todas'}), (200, {'paginas': 2}))
        self.assertEqual([a['texto'] for a in self.estado(r['token'])['avisos']], ['solo a la primera', 'a todas'])
        self.assertEqual([a['texto'] for a in self.estado(t2)['avisos']], ['a todas'])
        self.assertEqual(self.mod('aviso', {'id': 99, 'texto': 'a nadie'}), (200, {'paginas': 0}))

    def test_un_aviso_va_a_la_pagina_de_su_archivo(self):
        # La herramienta del mod avisa a una página abierta por su archivo, con la ruta como la manda el mod (barras /).
        r = self.registrar()
        otra = self.raiz / 'otra.html'
        otra.write_text(PAGINA, encoding='utf-8')
        t2 = self.mod('registrar', {'archivo': str(otra)})[1]['token']
        self.assertEqual(self.mod('aviso', {'archivo': self.html.as_posix(), 'texto': 'solo a esta'}), (200, {'paginas': 1}))
        self.assertEqual([a['texto'] for a in self.estado(r['token'])['avisos']], ['solo a esta'])
        self.assertEqual(self.estado(t2)['avisos'], [])
        self.assertEqual(self.mod('aviso', {'archivo': str(self.raiz / 'nunca.html'), 'texto': 'a nadie'}), (200, {'paginas': 0}))
        self.assertEqual(self.mod('aviso', {'archivo': '', 'texto': 'x'})[0], 400)
        self.assertEqual(self.mod('aviso', {'archivo': 3, 'texto': 'x'})[0], 400)

    def test_aviso_no_valido_y_sin_token(self):
        self.registrar()
        self.assertEqual(self.mod('aviso', {'texto': ''})[0], 400)
        self.assertEqual(self.mod('aviso', {'texto': 'x', 'id': 'uno'})[0], 400)
        self.assertEqual(self.mod('aviso', {'texto': 'x'}, clave='mala')[0], 403)
        self.assertEqual(self.pedir('GET', '/sf/estado')[0], 401)
        self.assertEqual(self.pedir('GET', '/sf/estado', cabeceras={'X-SF-Token': 'otro'})[0], 401)

    def test_guarda_solo_los_ultimos_avisos(self):
        r = self.registrar()
        for i in range(sp.MAX_AVISOS + 5):
            self.mod('aviso', {'texto': f'aviso {i}'})
        avisos = self.estado(r['token'])['avisos']
        self.assertEqual(len(avisos), sp.MAX_AVISOS)
        self.assertEqual(avisos[-1]['texto'], f'aviso {sp.MAX_AVISOS + 4}')


class EstadoDeCadaComentario(Base):
    """Tarea 530: sf_proxy guarda si cada comentario está anotado, en curso o resuelto, y lo da al abrir y al consultar."""

    def comentar(self, token, n, ref):
        return self.enviar(token, n, json.dumps({'texto': 'Cambia esto.', 'ref': ref}), '/api/comentarios')[1]['id']

    def avisar(self, texto, **mas):
        self.assertEqual(self.mod('aviso', {'archivo': str(self.html), 'texto': texto, 'para': 'comentario', **mas})[0], 200)

    def consultar(self, token, version=None):
        st, _, t = self.pedir('GET', '/sf/estado', cabeceras={'X-SF-Token': token, 'X-SF-Version': version})
        self.assertEqual(st, 200)
        return json.loads(t).get('comentarios', {})

    def al_abrir(self, r):
        _, _, t = self.pedir('GET', r['url'][len(self.origen):])
        return json.loads(t.decode('utf-8').split('Object.freeze(', 1)[1].split(');</script>', 1)[0]).get('comentarios', {})

    def estados(self, comentarios):
        return {r: c['estado'] for r, c in comentarios.items()}

    def regenerar(self):
        time.sleep(0.05)
        self.html.write_text(PAGINA + f'<!-- {time.time_ns()} -->', encoding='utf-8')
        return sp.version_de(self.html)

    def test_de_anotado_a_en_curso_y_a_resuelto_al_ensenar_la_version_nueva(self):
        r = self.registrar()
        vieja = sp.version_de(self.html)
        id_ = self.comentar(r['token'], 1, 'c1')
        c = self.consultar(r['token'])['c1']
        self.assertEqual((c['estado'], c['id'], 'respuesta' in c), ('anotado', id_, False))
        self.avisar('Lo cambio, unos 2 minutos.', ref='c1', estado='en-curso')
        self.avisar('Hecho: más corto.', ref='c1')   # sin estado: no resuelve lo que está en curso
        despues = self.consultar(r['token'], vieja)['c1']
        self.assertEqual((despues['estado'], despues['respuesta'], despues['enviado']), ('en-curso', 'Hecho: más corto.', c['enviado']))
        self.assertGreater(despues['t'], c['t'])
        nueva = self.regenerar()
        self.assertEqual(self.consultar(r['token'], vieja)['c1'], despues)   # ya existe, pero la pestaña no la enseña
        self.assertEqual(self.consultar(r['token'], 'no es una versión')['c1'], despues)
        self.fotos.clear()
        self.assertEqual(self.estados(self.consultar(r['token'], nueva)), {'c1': 'resuelto'})
        self.assertEqual(self.fotos[-1]['comentarios']['sf/informes/Un informe.html']['c1']['estado'], 'resuelto')

    def test_una_version_solo_resuelve_los_que_cita_y_la_cita_puede_llegar_despues(self):
        r = self.registrar()
        for n, ref in enumerate(('c1', 'c2', 'c3'), 1):
            self.comentar(r['token'], n, ref)
            self.avisar('Lo cambio.', ref=ref, estado='en-curso')
        ajena = self.regenerar()
        c = self.consultar(r['token'], ajena)   # la pestaña la enseña antes de que llegue ninguna cita
        self.assertEqual(self.estados(c), dict.fromkeys(('c1', 'c2', 'c3'), 'en-curso'))
        self.assertTrue(all(x['otra'] for x in c.values()))
        self.assertEqual(self.consultar(r['token'], ajena), c)   # no vuelve a cambiar en cada consulta
        st, d = self.mod('aviso', {'archivo': str(self.html), 'texto': 'Hecho.', 'para': 'comentario', 'ref': 'c1'})
        self.assertEqual((st, d), (200, {'paginas': 1, 'sinCitar': ['c2', 'c3']}))
        self.mod('aviso', {'archivo': str(self.html), 'texto': 'Hecho.', 'ref': 'c2'})   # con «ref», «para» sobra
        c = self.consultar(r['token'], ajena)
        self.assertEqual(self.estados(c), {'c1': 'resuelto', 'c2': 'resuelto', 'c3': 'en-curso'})
        self.assertFalse({'cita', 'otra'} & set(c['c1']))
        self.assertTrue(c['c3']['otra'])

    def test_la_cita_espera_a_que_se_ensene_su_version_y_no_vale_una_anterior(self):
        r = self.registrar()
        self.comentar(r['token'], 1, 'c1')
        self.avisar('Lo cambio.', ref='c1', estado='en-curso')
        ajena, suya = self.regenerar(), self.regenerar()
        self.avisar('Hecho.', ref='c1')
        c = self.consultar(r['token'], ajena)['c1']
        self.assertEqual((c['estado'], c['cita'], 'otra' in c), ('en-curso', suya, False))
        # La cita pasa a otro sf_proxy, y por JSON, sin perder precisión; y vale con la página cerrada y abierta otra vez.
        nuevo = sp.Estado()
        nuevo.restaurar(json.loads(json.dumps(self.srv.estado.instantanea())))
        pagina = nuevo.pagina(r['token'])
        self.assertTrue(nuevo.ensena(pagina, suya))
        self.assertEqual(nuevo.comentarios_de(pagina)['comentarios']['c1']['estado'], 'resuelto')
        self.reloj.t += 1000
        self.assertEqual(self.estados(self.consultar(self.registrar()['token'], suya)), {'c1': 'resuelto'})

    def test_vale_la_version_escrita_antes_del_aviso_de_en_curso_y_otro_en_curso_retira_la_cita(self):
        r = self.registrar()
        self.comentar(r['token'], 1, 'c1')
        nueva = self.regenerar()   # un subagente rápido, antes de que el principal avise
        self.avisar('Lo cambio.', ref='c1', estado='en-curso')
        self.avisar('Hecho.', ref='c1')
        self.avisar('Falta un arreglo.', ref='c1', estado='en-curso')
        self.assertEqual(self.estados(self.consultar(r['token'], nueva)), {'c1': 'en-curso'})
        self.avisar('Hecho.', ref='c1')
        self.assertEqual(self.estados(self.consultar(r['token'], nueva)), {'c1': 'resuelto'})

    def test_sin_referencia_y_con_varios_abiertos_pide_cual(self):
        r = self.registrar()
        self.comentar(r['token'], 1, 'c1')
        self.avisar('Lo cambio.', estado='en-curso')   # uno solo: no hay duda
        self.comentar(r['token'], 2, 'c2')
        st, d = self.mod('aviso', {'archivo': str(self.html), 'texto': 'Hecho.', 'para': 'comentario'})
        self.assertEqual(st, 409)
        self.assertIn('(c1, c2)', d['error'])
        self.assertEqual(self.estados(self.consultar(r['token'])), {'c1': 'en-curso', 'c2': 'anotado'})

    def test_un_comentario_posterior_a_la_version_no_se_resuelve_con_ella(self):
        r = self.registrar()
        nueva = self.regenerar()
        time.sleep(0.05)
        self.comentar(r['token'], 1, 'c1')
        self.avisar('Lo cambio.', ref='c1', estado='en-curso')
        self.avisar('Hecho.', ref='c1')   # la cita, antes de regenerar: vale la versión siguiente
        self.assertEqual(self.estados(self.consultar(r['token'], nueva)), {'c1': 'en-curso'})
        self.assertEqual(self.estados(self.consultar(r['token'], self.regenerar())), {'c1': 'resuelto'})

    def test_una_copia_temporal_no_resuelve_porque_se_escribe_al_abrirla(self):
        r = self.registrar()
        self.comentar(r['token'], 1, 'c1')
        self.avisar('Lo cambio.', ref='c1', estado='en-curso')
        pagina = self.srv.estado.pagina(r['token'])
        pagina.copia = pagina.raiz
        self.avisar('Hecho.', ref='c1')
        self.assertEqual(self.estados(self.consultar(r['token'], self.regenerar())), {'c1': 'en-curso'})
        pagina.copia = None   # pasa a servir el regenerado
        self.assertEqual(self.estados(self.consultar(r['token'], self.regenerar())), {'c1': 'resuelto'})

    def test_lo_da_al_abrirla_y_sigue_con_un_token_nuevo(self):
        r = self.registrar()
        self.assertEqual(self.al_abrir(r), {})
        self.comentar(r['token'], 1, 'c1')
        self.comentar(r['token'], 2, 'c2')
        self.avisar('Entendido.', ref='c1')
        self.assertEqual(self.estados(self.al_abrir(r)), {'c1': 'resuelto', 'c2': 'anotado'})
        self.reloj.t += 1000   # la pestaña se cerró hace rato
        self.assertEqual(self.estados(self.al_abrir(self.registrar())), {'c1': 'resuelto', 'c2': 'anotado'})
        otra = self.raiz / 'otra.html'
        otra.write_text(PAGINA, encoding='utf-8')
        self.assertEqual(self.al_abrir(self.mod('registrar', {'archivo': str(otra), 'raiz': str(self.raiz)})[1]), {})

    def test_sin_referencia_va_al_ultimo_sin_contestar_y_el_aviso_dice_a_cual(self):
        r = self.registrar()
        self.comentar(r['token'], 1, 'c1')
        self.comentar(r['token'], 2, 'c2')
        self.avisar('Sí.')
        self.assertEqual(self.estados(self.consultar(r['token'])), {'c1': 'anotado', 'c2': 'resuelto'})
        self.assertEqual(self.srv.estado.pagina(r['token']).avisos[-1]['ref'], 'c2')
        self.mod('aviso', {'archivo': str(self.html), 'texto': 'Registradas.', 'para': 'respuestas'})
        self.mod('aviso', {'id': 1, 'texto': 'Claude está con lo que enviaste.'})   # los del mod no cambian ninguno
        self.assertEqual(self.estados(self.consultar(r['token'])), {'c1': 'anotado', 'c2': 'resuelto'})

    def test_la_estimacion_se_guarda_mientras_esta_en_curso(self):
        """Tarea 528: [desde, hasta] en minutos y cuándo se dio; otro en-curso sin ella la conserva; al resolverse, se quita."""
        r = self.registrar()
        id_ = self.comentar(r['token'], 1, 'c1')
        self.assertEqual(self.consultar(r['token'])['c1']['acuse'], 'enviada')
        self.mod('acuse', {'id': id_, 'estado': 'en-el-chat'})
        self.assertEqual(self.consultar(r['token'])['c1']['acuse'], 'en-el-chat')
        self.avisar('Lo cambio.', ref='c1', estado='en-curso', estimacion=' 5 – 10 min')
        c = self.consultar(r['token'])['c1']
        self.assertEqual((c['estimacion'], 'acuse' in c), ([5, 10], False))
        self.assertGreaterEqual(c['desde'], c['enviado'])
        self.srv.estado.comentarios['sf/informes/Un informe.html']['c1']['desde'] = 1000
        self.avisar('Sigo.', ref='c1', estado='en-curso')
        c = self.consultar(r['token'])['c1']
        self.assertEqual((c['estimacion'], c['desde']), ([5, 10], 1000))
        nuevo = sp.Estado()   # tras un /reload-plugins
        nuevo.restaurar(json.loads(json.dumps(self.srv.estado.instantanea())))
        self.assertEqual(nuevo.comentarios_de(nuevo.pagina(r['token']))['comentarios']['c1'], c)
        self.avisar('Es más de lo que creía.', ref='c1', estado='en-curso', estimacion='20')
        c = self.consultar(r['token'])['c1']
        self.assertEqual(c['estimacion'], [20, 20])
        self.assertGreater(c['desde'], 1000)
        self.avisar('Hecho.', ref='c1')
        c = self.consultar(r['token'], self.regenerar())['c1']
        self.assertEqual((c['estado'], {'desde', 'estimacion'} & set(c)), ('resuelto', set()))
        self.avisar('Otro arreglo.', ref='c1', estado='en-curso')   # reabierto, sin estimación: no vuelve la de antes
        c = self.consultar(r['token'])['c1']
        self.assertEqual(('desde' in c, 'estimacion' in c), (True, False))

    def test_el_paso_del_subagente_va_con_el_comentario_en_curso(self):
        """Tarea 535: solo una clave conocida, solo en curso; lo quitan null, la cita y resolverlo, y no pasa a otro sf_proxy."""
        r = self.registrar()
        nombre = 'sf/informes/Un informe.html'
        poner = lambda paso, ref='c1', pagina=nombre: self.mod('paso', {'pagina': pagina, 'ref': ref, 'paso': paso})
        self.comentar(r['token'], 1, 'c1')
        self.assertEqual(poner('leyendo')[1], {'puesto': False})   # anotado: nadie lo ha tomado
        self.avisar('Lo cambio.', ref='c1', estado='en-curso', estimacion='5')
        antes = self.consultar(r['token'])['c1']
        self.assertEqual(poner('cambiando')[1], {'puesto': True})
        c = self.consultar(r['token'])['c1']
        self.assertEqual((c['paso'], c['desde'], c['respuesta']), ('cambiando', antes['desde'], 'Lo cambio.'))
        self.assertGreater(c['t'], antes['t'])
        self.assertNotIn('paso', self.srv.estado.instantanea()['comentarios'][nombre]['c1'])
        for mala in ('editando C:/x.md', '', 3, ['leyendo']):
            self.assertEqual(poner(mala)[0], 400, mala)
        self.assertEqual(poner('leyendo', ref='c9')[1], {'puesto': False})
        self.assertEqual(poner('leyendo', pagina='otra.html')[1], {'puesto': False})
        poner(None)
        self.assertNotIn('paso', self.consultar(r['token'])['c1'])
        poner('comprobando')
        self.avisar('Hecho.', ref='c1')   # la cita
        self.assertNotIn('paso', self.consultar(r['token'])['c1'])
        self.assertEqual(poner('comprobando')[1], {'puesto': False})
        self.avisar('Otro arreglo.', ref='c1', estado='en-curso')
        poner('leyendo')
        self.avisar('Hecho.', ref='c1', estado='resuelto')
        self.assertNotIn('paso', self.consultar(r['token'])['c1'])

    def test_una_estimacion_que_no_se_entiende_o_sin_en_curso_se_rechaza(self):
        r = self.registrar()
        self.comentar(r['token'], 1, 'c1')
        base = {'archivo': str(self.html), 'texto': 'x', 'para': 'comentario', 'ref': 'c1'}
        for mala in ('', 'pronto', '0', '10-5', '601', '5-', '-5', 5, [5, 10], True):
            self.assertEqual(self.mod('aviso', {**base, 'estado': 'en-curso', 'estimacion': mala})[0], 400, mala)
        self.assertEqual(self.mod('aviso', {**base, 'estimacion': '5'})[0], 400)
        self.assertEqual(self.mod('aviso', {**base, 'estado': 'resuelto', 'estimacion': '5'})[0], 400)
        self.assertEqual(self.mod('aviso', {'archivo': str(self.html), 'texto': 'x', 'estado': 'en-curso', 'estimacion': '5'})[0], 400)
        self.assertEqual(self.estados(self.consultar(r['token'])), {'c1': 'anotado'})

    def test_pasa_a_un_sf_proxy_relanzado_y_lo_mal_formado_se_salta(self):
        r = self.registrar()
        self.comentar(r['token'], 1, 'c1')
        self.fotos.clear()
        self.avisar('Lo cambio.', ref='c1', estado='en-curso')
        foto = json.loads(json.dumps(self.fotos[-1]))   # la que guarda el mod tras el aviso
        antes = self.consultar(r['token'])
        foto['comentarios']['sf/informes/Un informe.html'].update(c8={'estado': 'raro', 't': 1}, c9='x')
        foto['comentarios']['otra.html'] = 3
        nuevo = sp.Estado()
        self.assertEqual(nuevo.restaurar(foto), 1)
        pagina = nuevo.pagina(r['token'])
        self.assertEqual(nuevo.comentarios_de(pagina)['comentarios'], antes)
        nuevo.avisar('Hecho.', para='comentario', ref='c1', estado='resuelto')
        despues = nuevo.comentarios_de(pagina)['comentarios']['c1']
        self.assertEqual(despues['estado'], 'resuelto')
        self.assertGreater(despues['t'], antes['c1']['t'])
        self.assertEqual(sp.Estado().restaurar({**foto, 'comentarios': 'x'}), 1)

    def test_un_envio_sin_referencia_o_que_no_es_un_comentario_no_apunta_nada_y_hay_un_maximo(self):
        r = self.registrar()
        self.enviar(r['token'], 1, '{"texto": "x"}', '/api/comentarios')
        self.enviar(r['token'], 2, 'no es json', '/api/comentarios')
        self.enviar(r['token'], 3, json.dumps({'ref': 'x' * (sp.MAX_REF + 1)}), '/api/comentarios')
        self.enviar(r['token'], 4, '{"ref": "c1"}', '/api/respuestas')
        self.assertEqual(self.consultar(r['token']), {})
        pagina = self.srv.estado.pagina(r['token'])
        for i in range(sp.MAX_COMENTARIOS + 5):
            self.srv.estado.anotar(pagina, f'c{i}', i)
        quedan = self.consultar(r['token'])
        self.assertEqual((len(quedan), 'c4' in quedan, 'c5' in quedan), (sp.MAX_COMENTARIOS, False, True))


class Proceso(unittest.TestCase):
    def test_arranca_dice_su_puerto_y_su_clave_y_se_para(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.Popen([sys.executable, '-I', '-X', 'utf8', str(TOOL)], stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, text=True, encoding='utf-8')
            try:
                p.stdin.write(json.dumps({'puerto': 0, 'registro': str(Path(tmp) / 'r.jsonl')}))
                p.stdin.close()
                listo = json.loads(p.stdout.readline())
                self.assertEqual(listo['tipo'], 'listo')
                self.assertTrue(listo['clave'])
                c = http.client.HTTPConnection('127.0.0.1', listo['puerto'], timeout=5)
                c.request('POST', '/_mod/parar', body='{}',
                          headers={'Host': f'127.0.0.1:{listo["puerto"]}', 'X-SF-Clave': listo['clave']})
                self.assertEqual(c.getresponse().status, 200)
                c.close()
                self.assertEqual(json.loads(p.stdout.readline()), {'tipo': 'parado'})
                self.assertEqual(p.wait(timeout=10), 0)
            finally:
                if p.poll() is None:
                    p.kill()
                p.stdout.close()


class Reconexion(Base):
    """Tras un /reload-plugins el sf_proxy nuevo recibe la instantánea del anterior y reconoce las páginas abiertas."""

    def test_la_instantanea_se_emite_y_el_nuevo_reconoce_el_token_y_el_numero(self):
        token = self.registrar()['token']
        self.assertEqual(self.enviar(token, 1)[0], 202)
        self.assertTrue(self.fotos)
        foto = json.loads(json.dumps(self.srv.estado.instantanea()))
        nuevo = sp.Servidor(0, lambda _: None, sp.Registro(None, None), self.reloj)
        try:
            self.assertEqual(nuevo.estado.restaurar(foto), 1)
            pagina = nuevo.estado.pagina(token)
            self.assertIsNotNone(pagina)
            self.assertEqual(pagina.ultimo, 1)
            self.assertEqual(nuevo.estado.aceptar(pagina, 1)[0], 409)  # un número ya aceptado no vale otra vez
            self.assertEqual(nuevo.estado.aceptar(pagina, 2), 2)       # y los ids de los acuses siguen donde iban
            self.assertEqual(nuevo.estado.acuses_de(pagina)['1'], 'enviada')
        finally:
            nuevo.server_close()

    def test_lo_mal_formado_o_que_ya_no_existe_se_salta(self):
        token = self.registrar()['token']
        foto = self.srv.estado.instantanea()
        foto['paginas'] += [{'archivo': str(self.raiz / 'no.html'), 'raiz': str(self.raiz), 'token': 'x' * 30}, {'archivo': 3}, 'raro']
        foto['paginas'].append({**foto['paginas'][0], 'token': 'corto'})
        nuevo = sp.Servidor(0, lambda _: None, sp.Registro(None, None), self.reloj)
        try:
            self.assertEqual(nuevo.estado.restaurar(foto), 1)
            self.assertIsNotNone(nuevo.estado.pagina(token))
            self.assertEqual(nuevo.estado.restaurar('nada'), 0)
        finally:
            nuevo.server_close()

    def test_espera_al_puerto_de_antes_y_si_no_se_libera_toma_otro(self):
        ocupado = socket.socket()
        ocupado.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1) if hasattr(socket, 'SO_EXCLUSIVEADDRUSE') else None
        ocupado.bind(('127.0.0.1', 0))
        ocupado.listen(1)
        puerto = ocupado.getsockname()[1]
        nuevo = None
        try:
            nuevo = sp.Servidor(puerto, lambda _: None, sp.Registro(None, None), self.reloj, esperar=0.5)
            self.assertNotEqual(nuevo.puerto, puerto)
        finally:
            if nuevo:
                nuevo.server_close()
            ocupado.close()
        libre = None
        try:
            libre = sp.Servidor(puerto, lambda _: None, sp.Registro(None, None), self.reloj, esperar=0.5)
            self.assertEqual(libre.puerto, puerto)
        finally:
            if libre:
                libre.server_close()


class AbrirDeNuevo(Base):
    """Decisión 462: abrir otra vez una página con su pestaña viva no abre otra; la viva se recarga con el token nuevo."""

    def estado(self, token):
        st, h, t = self.pedir('GET', '/sf/estado', cabeceras={'X-SF-Token': token})
        return st, json.loads(t)

    def test_con_la_pestana_viva_se_recarga_con_el_token_nuevo(self):
        viejo = self.registrar()['token']
        self.assertEqual(self.estado(viejo)[0], 200)           # la pestaña consulta: está viva
        self.reloj.t += 3
        nuevo = self.registrar()
        self.assertTrue(nuevo['reutilizada'])
        self.assertNotEqual(nuevo['token'], viejo)
        st, e = self.estado(viejo)                              # el viejo vale hasta que navega, y le dice adónde
        self.assertEqual(st, 200)
        self.assertEqual(e['recargar'], nuevo['url'])
        st, e = self.estado(nuevo['token'])                     # con el nuevo, ya no hay nada que recargar
        self.assertEqual(st, 200)
        self.assertNotIn('recargar', e)

    def test_el_viejo_deja_de_valer_cuando_la_pestana_usa_el_nuevo(self):
        viejo = self.registrar()['token']
        self.estado(viejo)
        nuevo = self.registrar()
        self.reloj.t += 3600                                    # sigue valiendo mientras no recargue (horas, no segundos)
        self.assertEqual(self.estado(viejo)[1]['recargar'], nuevo['url'])
        self.estado(nuevo['token'])                             # la pestaña navegó
        self.assertEqual(self.estado(viejo)[0], 401)

    def test_el_viejo_acaba_valiendo_solo_un_margen(self):
        viejo = self.registrar()['token']
        self.estado(viejo)
        self.registrar()
        self.reloj.t += sp.MARGEN + 1
        self.assertEqual(self.estado(viejo)[0], 401)

    def test_sin_pestana_viva_se_abre_una_nueva_y_el_viejo_deja_de_valer(self):
        viejo = self.registrar()['token']
        self.estado(viejo)
        self.reloj.t += sp.VIVA + 1                              # nadie la consulta desde hace rato
        nuevo = self.registrar()
        self.assertFalse(nuevo['reutilizada'])
        self.assertEqual(self.estado(viejo)[0], 401)
        self.assertEqual(self.registrar()['reutilizada'], False)  # y sin consulta, tampoco la nueva está viva

    def test_una_pagina_que_nadie_consulto_no_es_reutilizada(self):
        self.registrar()
        self.assertFalse(self.registrar()['reutilizada'])

    def test_el_viejo_tambien_envia_durante_el_margen(self):
        viejo = self.registrar()['token']
        self.estado(viejo)
        self.registrar()
        self.assertEqual(self.enviar(viejo, 1)[0], 202)


class AvisosParaUnaHerramienta(Base):
    """«para» y «ref» del aviso: a qué herramienta de la página va y, para un comentario, cuál."""

    def test_el_aviso_lleva_para_y_ref_y_se_validan(self):
        token = self.registrar()['token']
        st, r = self.mod('aviso', {'texto': 'Hecho.', 'archivo': str(self.html), 'para': 'comentario', 'ref': 'c3'})
        self.assertEqual((st, r['paginas']), (200, 1))
        st, h, t = self.pedir('GET', '/sf/estado', cabeceras={'X-SF-Token': token})
        self.assertEqual(json.loads(t)['avisos'][-1], {'id': 1, 'texto': 'Hecho.', 'para': 'comentario', 'ref': 'c3'})
        self.mod('aviso', {'texto': 'Sin más.', 'archivo': str(self.html)})
        st, h, t = self.pedir('GET', '/sf/estado', cabeceras={'X-SF-Token': token})
        self.assertEqual(json.loads(t)['avisos'][-1], {'id': 2, 'texto': 'Sin más.'})
        self.assertEqual(self.mod('aviso', {'texto': 'x', 'para': 'otra'})[0], 400)
        self.assertEqual(self.mod('aviso', {'texto': 'x', 'ref': 'y' * 41})[0], 400)


def git(carpeta, *args):
    r = subprocess.run(['git', '-c', 'user.name=p', '-c', 'user.email=p@example.com', '-c', 'commit.gpgsign=false',
                        '-c', 'core.hooksPath=.sin-hooks', '-C', str(carpeta), *args], capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


class OtraCarpetaDeTrabajo(Base):
    """Tarea 531, decisión 507: la página pasa al archivo que se regenera en otra carpeta de trabajo del repositorio, en la
    misma dirección y con el mismo token; nunca por lo que escribe git, ni a otro repositorio, ni desde _respaldo/."""
    DOC = 'sf/informes/Un informe.html'

    def setUp(self):
        super().setUp()
        self.repo = self.nuevo_repo('repo')
        self.wt = self.raiz / 'wt'
        git(self.repo, 'worktree', 'add', '-q', '-b', 'sub', str(self.wt))
        self.doc, self.otro = self.repo / self.DOC, self.wt / self.DOC

    def nuevo_repo(self, nombre):
        repo = self.raiz / nombre
        (repo / 'sf' / 'informes').mkdir(parents=True)
        git(repo, 'init', '-q', '-b', 'develop')
        (repo / self.DOC).write_text(self.con('v1'), encoding='utf-8')
        (repo / 'sf' / 'informes' / 'estilo.css').write_text('a', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-q', '-m', 'uno')
        return repo

    @staticmethod
    def con(texto):
        return PAGINA.replace('Hola', texto)

    def abrir(self, archivo=None, **mas):
        st, r = self.mod('registrar', {'archivo': str(archivo or self.doc), 'nombre': self.DOC, **mas})
        self.assertEqual(st, 200, r)
        return r

    def estado(self, token):
        self.reloj.t += 2  # una mirada por segundo, como mucho
        st, _, t = self.pedir('GET', '/sf/estado', cabeceras={'X-SF-Token': token})
        self.assertEqual(st, 200, t)
        return json.loads(t)

    def ve(self, r):
        st, _, t = self.pedir('GET', r['url'][len(self.origen):])
        self.assertEqual(st, 200)
        return t.decode('utf-8').split('<body>')[1].split('</body>')[0]

    def tras(self, r):
        self.estado(r['token'])
        return self.ve(r)

    def test_pasa_al_regenerado_con_el_mismo_token_y_vuelve_si_se_regenera_en_la_de_antes(self):
        r = self.abrir()
        antes = self.estado(r['token'])['version']
        self.otro.write_text(self.con('v2'), encoding='utf-8')
        self.assertNotEqual(self.estado(r['token'])['version'], antes)
        self.assertEqual(self.ve(r), 'v2')
        self.assertEqual(self.enviar(r['token'], 1)[0], 202)  # sigue conectada
        self.assertEqual(self.tras(r), 'v2')                   # y no va y viene
        self.doc.write_text(self.con('v3'), encoding='utf-8')
        self.assertEqual(self.tras(r), 'v3')

    def test_desde_el_worktree_a_la_principal(self):
        r = self.abrir(self.otro)
        self.doc.write_text(self.con('v2'), encoding='utf-8')
        self.assertEqual(self.tras(r), 'v2')

    def test_lo_que_ya_estaba_cambiado_al_abrir_no_cuenta(self):
        self.otro.write_text(self.con('de antes'), encoding='utf-8')
        time.sleep(0.05)
        self.assertEqual(self.tras(self.abrir()), 'v1')

    def test_lo_que_escribe_git_no_cuenta(self):
        git(self.wt, 'checkout', '-q', '-b', 'otra')
        self.otro.write_text(self.con('v2'), encoding='utf-8')
        git(self.wt, 'commit', '-qam', 'dos')
        git(self.wt, 'checkout', '-q', 'sub')
        r = self.abrir()
        for orden in (['checkout', '-q', 'otra'], ['checkout', '-q', 'sub'], ['merge', '-q', '--ff-only', 'otra']):
            git(self.wt, *orden)
            self.assertEqual(self.tras(r), 'v1', orden)
        # Un worktree nuevo, ya con la versión de otra rama, tampoco.
        git(self.repo, 'worktree', 'add', '-q', str(self.raiz / 'wt2'), '-b', 'mas', 'otra')
        self.assertEqual(self.tras(r), 'v1')

    def test_un_squash_en_la_principal_tampoco_cuenta(self):
        git(self.repo, 'worktree', 'add', '-q', str(self.raiz / 'wt2'), '-b', 'mas')
        r = self.abrir(self.raiz / 'wt2' / self.DOC)
        git(self.wt, 'checkout', '-q', '--detach')
        self.otro.write_text(self.con('v2'), encoding='utf-8')
        git(self.wt, 'commit', '-qam', 'dos')
        sha = git(self.wt, 'rev-parse', 'HEAD')
        self.srv.estado.paginas[str(self.raiz / 'wt2' / self.DOC)].fotos[sp._clave_ruta(self.otro)] = sp.version_de(self.otro)
        git(self.repo, 'merge', '-q', '--squash', sha)
        self.assertEqual(self.tras(r), 'v1')
        git(self.repo, 'commit', '-qm', 'cierre')
        self.assertEqual(self.tras(r), 'v1')

    def test_regenerado_y_registrado_en_la_misma_orden_si_cuenta(self):
        r = self.abrir()
        self.otro.write_text(self.con('v2'), encoding='utf-8')
        git(self.wt, 'commit', '-qam', 'dos')
        self.assertEqual(self.tras(r), 'v2')

    def test_mientras_git_escribe_espera(self):
        r = self.abrir()
        bloqueo = self.repo / '.git' / 'worktrees' / 'wt' / 'index.lock'
        bloqueo.write_text('', encoding='utf-8')
        self.otro.write_text(self.con('v2'), encoding='utf-8')
        self.assertEqual(self.tras(r), 'v1')
        bloqueo.unlink()
        self.assertEqual(self.tras(r), 'v2')

    def test_una_fecha_vieja_no_cuenta(self):
        r = self.abrir()
        self.otro.write_text(self.con('viejo'), encoding='utf-8')
        os.utime(self.otro, (1_000_000_000, 1_000_000_000))
        self.assertEqual(self.tras(r), 'v1')

    def test_ni_otro_repositorio_ni_un_respaldo(self):
        ajeno = self.nuevo_repo('ajeno')
        # Otro repositorio cuyo .git se registra como worktree de este, sin apuntarle de vuelta.
        falso = self.repo / '.git' / 'worktrees' / 'falso'
        falso.mkdir()
        (falso / 'gitdir').write_text(str(ajeno / '.git'), encoding='utf-8')
        r = self.abrir()
        (ajeno / self.DOC).write_text(self.con('ajeno'), encoding='utf-8')
        respaldo = self.wt / 'sf' / 'informes' / '_respaldo' / 'Un informe.html'
        respaldo.parent.mkdir()
        respaldo.write_text(self.con('respaldo'), encoding='utf-8')
        self.assertEqual(self.tras(r), 'v1')
        # Y una página abierta desde _respaldo/ no sigue a nadie.
        aqui = self.repo / 'sf' / 'informes' / '_respaldo' / 'Un informe.html'
        aqui.parent.mkdir()
        aqui.write_text(self.con('guardada'), encoding='utf-8')
        r = self.abrir(aqui)
        respaldo.write_text(self.con('respaldo 2'), encoding='utf-8')
        self.assertEqual(self.tras(r), 'guardada')

    def test_el_aviso_llega_por_cualquiera_de_sus_rutas_y_solo_al_mismo_documento(self):
        r = self.abrir()
        self.otro.write_text(self.con('v2'), encoding='utf-8')
        self.estado(r['token'])
        for ruta, paginas in ((self.doc, 1), (self.otro, 1), (self.repo / 'sf' / 'informes' / 'Otro.html', 0)):
            self.assertEqual(self.mod('aviso', {'texto': ruta.name, 'archivo': str(ruta), 'para': 'comentario', 'ref': 'c1'})[1], {'paginas': paginas})
        self.assertEqual(len(self.estado(r['token'])['avisos']), 2)

    def test_con_dos_pestanas_el_aviso_va_a_la_que_envio(self):
        a, b = self.abrir(), self.abrir(self.otro)
        self.estado(a['token']), self.estado(b['token'])
        self.assertEqual(self.enviar(b['token'], 1)[0], 202)
        self.mod('aviso', {'texto': 'Hecho.', 'archivo': str(self.doc)})
        self.assertEqual((len(self.estado(a['token'])['avisos']), len(self.estado(b['token'])['avisos'])), (0, 1))

    def test_abrirla_otra_vez_por_cualquiera_de_sus_rutas_recarga_la_viva_con_lo_regenerado(self):
        r = self.abrir()
        self.otro.write_text(self.con('v2'), encoding='utf-8')
        self.estado(r['token'])
        for ruta in (self.doc, self.otro):
            n = self.abrir(ruta)
            self.assertTrue(n['reutilizada'])
            self.assertEqual(self.ve(n), 'v2')
            self.assertEqual('ensena' in n, ruta == self.doc)
            self.assertEqual(self.estado(r['token'])['recargar'], n['url'])
            r = n
            self.estado(r['token'])
        self.assertEqual(len(self.srv.estado.paginas), 1)

    def test_al_quitar_la_carpeta_de_trabajo_pasa_a_la_principal_sin_desconectarse(self):
        r = self.abrir()
        self.otro.write_text(self.con('v2'), encoding='utf-8')
        self.assertEqual(self.tras(r), 'v2')
        git(self.wt, 'commit', '-qam', 'dos')
        git(self.repo, 'merge', '-q', '--squash', 'sub')
        git(self.repo, 'commit', '-qm', 'cierre')
        foto = json.loads(json.dumps(self.srv.estado.instantanea()))
        git(self.repo, 'worktree', 'remove', '--force', str(self.wt))
        self.assertEqual(self.tras(r), 'v2')
        self.assertEqual(self.srv.estado.pagina(r['token']).archivo, self.doc)
        self.assertEqual(self.enviar(r['token'], 1)[0], 202)
        # También si se quitó mientras no había sf_proxy.
        nuevo = sp.Estado(self.reloj)
        self.assertEqual(nuevo.restaurar(foto), 1)
        self.assertEqual(nuevo.pagina(r['token']).archivo, self.doc)

    def test_tras_recargar_los_plugins_sigue_en_el_regenerado_y_ve_lo_de_entre_medias(self):
        r = self.abrir()
        self.otro.write_text(self.con('v2'), encoding='utf-8')
        self.estado(r['token'])
        foto = json.loads(json.dumps(self.fotos[-1]))
        nuevo = sp.Estado(self.reloj)
        self.assertEqual(nuevo.restaurar(foto), 1)
        pagina = nuevo.pagina(r['token'])
        self.assertEqual((pagina.archivo, pagina.abierta), (self.otro, self.doc))
        self.assertFalse(nuevo.seguir(pagina))
        self.assertEqual(nuevo.avisar('Hecho.', archivo=self.doc), 1)
        self.doc.write_text(self.con('v3'), encoding='utf-8')
        otro = sp.Estado(self.reloj)
        otro.restaurar(foto)
        self.assertTrue(otro.seguir(otro.pagina(r['token'])))
        self.assertEqual(otro.pagina(r['token']).archivo, self.doc)

    def copia(self):
        copia = self.raiz / 'copia'
        (copia / 'sf' / 'informes').mkdir(parents=True)
        (copia / self.DOC).write_text(self.con('v1 con tema'), encoding='utf-8')
        (copia / 'sf' / 'informes' / 'estilo.css').write_text('a', encoding='utf-8')
        return copia

    def test_una_copia_del_panel_sigue_al_documento_sin_abrir_la_carpeta_del_proyecto(self):
        copia = self.copia()
        for carpeta in (self.repo, self.wt):
            (carpeta / 'sf' / 'informes' / 'privado.json').write_text('{}', encoding='utf-8')
            (carpeta / 'sf' / 'informes' / 'nuevo.png').write_bytes(b'x')
        r = self.abrir(copia / self.DOC, raiz=str(copia), documento=str(self.doc))
        self.assertEqual(self.mod('aviso', {'texto': 'Hola.', 'archivo': str(self.doc)})[1], {'paginas': 1})
        self.otro.write_text(self.con('v2 <img src="nuevo.png">'), encoding='utf-8')
        self.assertIn('v2', self.tras(r))
        base = r['url'][len(self.origen):].rpartition('/')[0]
        codigos = {x: self.pedir('GET', f'{base}/{x}')[0] for x in ('estilo.css', 'nuevo.png', 'privado.json')}
        self.assertEqual(codigos, {'estilo.css': 200, 'nuevo.png': 200, 'privado.json': 404})

    def test_una_copia_suelta_se_reconoce_por_su_nombre_y_su_titulo(self):
        suelta = self.raiz / 'suelta'
        suelta.mkdir()
        (suelta / 'Un informe.html').write_text(self.con('copia'), encoding='utf-8')
        self.srv.registro.proyecto = str(self.repo)
        r = self.abrir(suelta / 'Un informe.html')
        self.otro.write_text(self.con('v2'), encoding='utf-8')
        self.assertEqual(self.tras(r), 'v2')
        # Con otro título no es el mismo documento.
        (suelta / 'Un informe.html').write_text(self.con('x').replace('<title>Informe', '<title>Otro'), encoding='utf-8')
        self.assertIsNone(sp.buscar_en_proyecto(suelta / 'Un informe.html', str(self.repo)))


class PuertoDeAntes(Base):
    """Al recuperar las páginas se vuelve al mismo puerto: se espera a que se libere y, si nadie escucha en él, se toma."""

    def parar_y_reponer(self):
        """Un servidor atiende peticiones, se para, y otro pide su puerto."""
        a = sp.Servidor(0, lambda x: None, sp.Registro(None, None))
        puerto = a.puerto
        threading.Thread(target=a.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
        for _ in range(3):
            c = http.client.HTTPConnection('127.0.0.1', puerto, timeout=3)
            c.request('GET', '/nada', headers={'Host': f'127.0.0.1:{puerto}'})
            c.getresponse().read()
            c.close()
        a.shutdown()
        a.server_close()
        return puerto

    def test_vuelve_al_mismo_puerto_tras_parar_el_anterior(self):
        puerto = self.parar_y_reponer()
        b = sp.Servidor(puerto, lambda x: None, sp.Registro(None, None), esperar=1.0)
        try:
            self.assertEqual(b.puerto, puerto)
            self.assertIsNone(b.puerto_pedido)
        finally:
            b.server_close()

    def test_si_alguien_escucha_en_el_puerto_no_se_lo_quita_y_dice_cual_pidio(self):
        ocupado = sp.Servidor(0, lambda x: None, sp.Registro(None, None))
        threading.Thread(target=ocupado.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
        try:
            otro = sp.Servidor(ocupado.puerto, lambda x: None, sp.Registro(None, None), esperar=0.4)
            try:
                self.assertNotEqual(otro.puerto, ocupado.puerto)
                self.assertEqual(otro.puerto_pedido, ocupado.puerto)
            finally:
                otro.server_close()
            self.assertTrue(sp.escuchan(ocupado.puerto))
        finally:
            ocupado.shutdown()
            ocupado.server_close()


if __name__ == '__main__':
    unittest.main()


# ── Una aplicación en marcha (tarea 557): sf_proxy la reenvía y le mete el kit, contra un Vite de prueba ──

INDICE = ('<!doctype html><html lang="es"><head><meta charset="utf-8"><script type="module" src="/@vite/client"></script>'
          '<title>App</title></head><body><div id="root"></div><script type="module" src="/src/main.tsx"></script></body></html>')
MARCO_HMR = b'{"type":"update"}'


class ViteDePrueba(http.server.BaseHTTPRequestHandler):
    """Hace de Vite: el index.html en cualquier ruta (SPA), sus módulos, /api que repite lo que recibe, una redirección
    y el websocket de la recarga en caliente, que manda un mensaje al conectar y repite lo que le llega."""
    protocol_version = 'HTTP/1.1'
    vistas: list = []

    def log_message(self, *_):
        pass

    def contestar(self, codigo, cuerpo, tipo, mas=()):
        self.send_response(codigo)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(cuerpo)))
        for k, v in mas:
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(cuerpo)

    def atender(self):
        largo = int(self.headers.get('Content-Length') or 0)
        cuerpo = self.rfile.read(largo) if largo else b''
        self.vistas.append({'metodo': self.command, 'camino': self.path, 'cabeceras': dict(self.headers.items()), 'cuerpo': cuerpo})
        if self.headers.get('Upgrade', '').lower() == 'websocket':
            return self.websocket()
        if self.path == '/@vite/client':
            return self.contestar(200, b'console.log("vite")', 'text/javascript', [('Vary', 'Origin'), ('Cache-Control', 'no-cache')])
        if self.path == '/varia':
            return self.contestar(200, b'x', 'text/plain', [('Vary', 'Accept, Origin')])
        if self.path == '/redir':
            return self.contestar(302, b'', 'text/plain', [('Location', f'http://localhost:{self.server.server_address[1]}/entrar?x=1')])
        if self.path == '/fuera':
            return self.contestar(302, b'', 'text/plain', [('Location', 'https://otra.example/')])
        if self.path == '/comprimido':
            return self.contestar(200, b'\x1f\x8b', 'text/html', [('Content-Encoding', 'gzip')])
        if self.path.startswith('/api/'):
            datos = json.dumps({'host': self.headers.get('Host'), 'cuerpo': cuerpo.decode('utf-8')}).encode('utf-8')
            return self.contestar(200, datos, 'application/json', [('Set-Cookie', 'a=1; Path=/'), ('Set-Cookie', 'b=2; Path=/')])
        self.contestar(200, INDICE.encode('utf-8'), 'text/html; charset=utf-8')

    do_GET = do_HEAD = do_POST = atender

    def websocket(self):
        import base64
        import hashlib
        clave = base64.b64encode(hashlib.sha1((self.headers['Sec-WebSocket-Key'] + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
        self.wfile.write((f'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                          f'Sec-WebSocket-Accept: {clave}\r\nSec-WebSocket-Protocol: vite-hmr\r\n\r\n').encode())
        self.wfile.write(b'\x81' + bytes([len(MARCO_HMR)]) + MARCO_HMR)
        self.wfile.flush()
        self.close_connection = True
        while True:  # repite tal cual lo que llega, hasta que el otro cierra
            trozo = self.connection.recv(65536)
            if not trozo:
                break
            self.connection.sendall(trozo)


class ConVite(Base):
    def setUp(self):
        super().setUp()
        ViteDePrueba.vistas = []
        self.vite = http.server.ThreadingHTTPServer(('127.0.0.1', 0), ViteDePrueba)
        self.vite.daemon_threads = True
        threading.Thread(target=self.vite.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
        self.dir_vite = f'http://127.0.0.1:{self.vite.server_address[1]}'

    def tearDown(self):
        self.vite.shutdown()
        self.vite.server_close()
        super().tearDown()

    def abrir_app(self, **mas):
        st, r = self.mod('registrar', {'aplicacion': self.dir_vite, 'nombre': 'ReHuse web', **mas})
        self.assertEqual(st, 200, r)
        return r


class Aplicacion(ConVite):
    def test_registrar_por_su_direccion_solo_de_esta_maquina(self):
        r = self.abrir_app()
        self.assertEqual(r['url'], f'{self.origen}/')
        self.assertEqual(r['aplicacion'], self.dir_vite)
        self.assertFalse(r['reutilizada'])
        st, r2 = self.mod('registrar', {'aplicacion': f'{self.dir_vite}/pacientes/12?x=1'})
        self.assertEqual(r2['url'], f'{self.origen}/pacientes/12?x=1')
        for mala in ('http://otra.example:5173', 'http://192.168.56.10:5173', 'ftp://localhost:21', 'localhost:5173',
                     'http://usuario:clave@localhost:5173', f'http://127.0.0.1:{self.srv.puerto}', ''):
            self.assertEqual(self.mod('registrar', {'aplicacion': mala})[0], 400, mala)
        for buena in ('https://localhost', 'http://[::1]:5173', 'HTTP://LocalHost:5173/'):
            self.assertEqual(self.mod('registrar', {'aplicacion': buena})[0], 200, buena)
        self.assertEqual(sp.destino_de('HTTP://LocalHost:5173/x'), 'http://localhost:5173')
        self.assertEqual(sp.destino_de('http://[::1]:5173'), 'http://[::1]:5173')

    def test_solo_vale_una_la_ultima_y_la_misma_conserva_su_token(self):
        r = self.abrir_app()
        self.assertEqual(self.abrir_app()['token'], r['token'])
        st, otra = self.mod('registrar', {'aplicacion': 'http://localhost:5999'})
        self.assertNotEqual(otra['token'], r['token'])
        self.assertIsNone(self.srv.estado.pagina(r['token']))
        self.assertEqual([p.destino for p in self.srv.estado.paginas.values()], ['http://localhost:5999'])

    def test_con_la_pestana_viva_la_misma_es_reutilizada(self):
        r = self.abrir_app()
        self.pedir('GET', '/sf/estado', cabeceras={'X-SF-Token': r['token']})
        self.assertTrue(self.abrir_app()['reutilizada'])
        self.reloj.t += sp.VIVA + 1
        self.assertFalse(self.abrir_app()['reutilizada'])

    def test_reenvia_con_su_host_y_mete_el_kit_en_el_html(self):
        self.abrir_app()
        for camino in ('/', '/pacientes/12'):
            st, h, t = self.pedir('GET', camino, cabeceras={'Accept-Encoding': 'gzip, br', 'Sec-Fetch-Site': 'none',
                                                             'X-SF-Clave': 'nada'})
            self.assertEqual(st, 200)
            texto = t.decode('utf-8')
            self.assertTrue(texto.startswith('<!doctype html><html lang="es"><head><script src="/__sf/kit.js"></script><meta'), texto)
            self.assertEqual(texto.count('/__sf/kit.js'), 1)
            self.assertEqual(int(h['Content-Length']), len(t))
            self.assertNotIn('X-Frame-Options', h)  # las cabeceras son las de la aplicación
        vista = ViteDePrueba.vistas[-1]
        self.assertEqual(vista['cabeceras']['Host'], f'127.0.0.1:{self.vite.server_address[1]}')
        self.assertEqual(vista['cabeceras']['Accept-Encoding'], 'identity')
        self.assertNotIn('X-SF-Clave', vista['cabeceras'])
        st, h, t = self.pedir('GET', '/@vite/client')
        self.assertEqual((st, t), (200, b'console.log("vite")'))

    def test_lo_comprimido_y_lo_que_no_es_html_va_tal_cual(self):
        self.abrir_app()
        st, h, t = self.pedir('GET', '/comprimido')
        self.assertEqual((st, t, h.get('Content-Encoding')), (200, b'\x1f\x8b', 'gzip'))

    def test_vary_va_sin_origin_para_que_el_kit_lea_de_la_cache_el_modulo_ejecutado(self):
        self.abrir_app()
        st, h, _ = self.pedir('GET', '/@vite/client')
        self.assertNotIn('Vary', h)
        self.assertEqual(h['Cache-Control'], 'no-cache')   # lo demás de la caché, como lo dice la aplicación
        self.assertEqual(self.pedir('GET', '/varia')[1]['Vary'], 'Accept')

    def test_location_vuelve_a_sf_proxy(self):
        self.abrir_app()
        st, h, _ = self.pedir('GET', '/redir')
        self.assertEqual((st, h['Location']), (302, f'{self.origen}/entrar?x=1'))
        st, h, _ = self.pedir('GET', '/fuera')
        self.assertEqual(h['Location'], 'https://otra.example/')

    def test_api_de_la_aplicacion_pasa_y_la_del_kit_no(self):
        r = self.abrir_app()
        st, h, t = self.pedir('POST', '/api/datos', '{"x": 1}', {'Origin': self.origen, 'Content-Type': 'application/json'})
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(t), {'host': f'127.0.0.1:{self.vite.server_address[1]}', 'cuerpo': '{"x": 1}'})
        c = http.client.HTTPConnection('127.0.0.1', self.srv.puerto, timeout=5)
        c.request('POST', '/api/datos', body=b'{}', headers={'Host': f'127.0.0.1:{self.srv.puerto}', 'Origin': self.origen})
        cookies = [v for k, v in c.getresponse().getheaders() if k.lower() == 'set-cookie']
        c.close()
        self.assertEqual(cookies, ['a=1; Path=/', 'b=2; Path=/'])
        antes = len(ViteDePrueba.vistas)
        st, datos = self.enviar(r['token'], 1, camino='/api/comentarios')
        self.assertEqual(st, 202)
        self.assertEqual(self.lineas[-1]['pagina'], 'ReHuse web')
        self.assertEqual(self.lineas[-1]['ruta'], self.dir_vite)
        self.assertEqual(self.lineas[-1]['aplicacion'], self.dir_vite)  # para nombrarla por proyecto y dirección (580)
        self.assertEqual(len(ViteDePrueba.vistas), antes)
        self.assertEqual(self.enviar('otro' * 8, 2, camino='/api/comentarios')[0], 401)
        self.assertEqual(self.srv.estado.acuses_de(self.srv.estado.pagina(r['token'])), {'1': 'enviada'})

    def test_el_kit_lleva_window_sf_y_solo_para_la_propia_pagina(self):
        self.assertEqual(self.pedir('GET', '/__sf/kit.js')[0], 404)
        r = self.abrir_app()
        st, h, t = self.pedir('GET', '/__sf/kit.js', cabeceras={'Sec-Fetch-Site': 'same-origin'})
        self.assertEqual(st, 200)
        self.assertTrue(h['Content-Type'].startswith('text/javascript'))
        self.assertEqual(h['Cache-Control'], 'no-store')
        primera, _, resto = t.decode('utf-8').partition('\n')
        sf = json.loads(primera[len('window.SF=Object.freeze('):-2])
        self.assertEqual(sf, {'token': r['token'], 'pagina': 'ReHuse web', 'ruta': self.dir_vite, 'aplicacion': self.dir_vite,
                              'api': '/api/', 'acuses': '/sf/acuses', 'estado': '/sf/estado', 'procedencia': '/sf/procedencia',
                              'movil': '/sf/movil', 'ultimo': 0})
        # Detrás: el núcleo de comentarios de los documentos (tarea 558) y el kit de aplicación.
        self.assertEqual(resto, (sp.KIT / 'comentarios.js').read_text(encoding='utf-8') + '\n' + sp.KIT_APLICACION.read_text(encoding='utf-8'))
        self.assertEqual(self.pedir('GET', '/__sf/kit.js', cabeceras={'Sec-Fetch-Site': 'cross-site'})[0], 403)
        self.assertEqual(self.pedir('GET', '/__sf/otra')[0], 404)
        self.assertFalse([v for v in ViteDePrueba.vistas if v['camino'].startswith('/__sf/')])

    def test_estado_y_avisos_por_su_direccion_sin_version(self):
        r = self.abrir_app()
        self.fotos.clear()
        self.assertEqual(self.mod('aviso', {'aplicacion': self.dir_vite + '/', 'texto': 'Lo cambio.', 'para': 'comentario',
                                            'ref': 'c1', 'estado': 'en-curso'}), (200, {'paginas': 1}))
        self.assertEqual(self.fotos[-1]['paginas'][0]['avisos'][0]['texto'], 'Lo cambio.')
        st, _, t = self.pedir('GET', '/sf/estado', cabeceras={'X-SF-Token': r['token']})
        e = json.loads(t)
        self.assertEqual({k: v for k, v in e.pop('comentarios')['c1'].items() if k not in ('t', 'desde')}, {'estado': 'en-curso', 'respuesta': 'Lo cambio.'})
        self.assertEqual(e, {'acuses': {}, 'avisos': [{'id': 1, 'texto': 'Lo cambio.', 'para': 'comentario',
                                                                     'ref': 'c1', 'estado': 'en-curso'}]})
        self.assertEqual(self.mod('aviso', {'aplicacion': 'http://localhost:1', 'texto': 'x'}), (200, {'paginas': 0}))
        self.assertEqual(self.mod('aviso', {'aplicacion': 'http://otra.example', 'texto': 'x'})[0], 400)
        self.assertEqual(self.mod('aviso', {'aplicacion': self.dir_vite, 'archivo': str(self.html), 'texto': 'x'})[0], 400)

    def test_los_documentos_siguen_con_la_aplicacion(self):
        self.abrir_app()
        d = self.registrar()
        st, _, t = self.pedir('GET', d['url'][len(self.origen):])
        self.assertEqual(st, 200)
        self.assertIn(b'Hola', t)
        self.assertNotIn(b'/__sf/kit.js', t)

    def test_sin_aplicacion_no_se_reenvia(self):
        self.assertEqual(self.pedir('GET', '/')[0], 404)
        self.assertEqual(ViteDePrueba.vistas, [])

    def test_si_la_aplicacion_no_responde_lo_dice(self):
        libre = socket.socket()
        libre.bind(('127.0.0.1', 0))
        puerto = libre.getsockname()[1]
        libre.close()
        self.mod('registrar', {'aplicacion': f'http://127.0.0.1:{puerto}'})
        st, _, t = self.pedir('GET', '/')
        self.assertEqual(st, 502)
        self.assertIn('servidor de desarrollo', t.decode('utf-8'))

    def test_el_websocket_de_la_recarga_pasa_por_el_tunel(self):
        self.abrir_app()
        s = socket.create_connection(('127.0.0.1', self.srv.puerto), timeout=5)
        try:
            s.sendall((f'GET /?token=abc HTTP/1.1\r\nHost: 127.0.0.1:{self.srv.puerto}\r\nUpgrade: websocket\r\n'
                       f'Connection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n'
                       f'Sec-WebSocket-Protocol: vite-hmr\r\nOrigin: {self.origen}\r\n\r\n').encode())
            recibido = b''
            while b'\r\n\r\n' not in recibido or len(recibido.partition(b'\r\n\r\n')[2]) < 2 + len(MARCO_HMR):
                trozo = s.recv(4096)
                self.assertTrue(trozo)
                recibido += trozo
            cabeza, _, resto = recibido.partition(b'\r\n\r\n')
            self.assertTrue(cabeza.startswith(b'HTTP/1.1 101'), cabeza)
            self.assertIn(b'Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=', cabeza)
            self.assertEqual(resto, b'\x81' + bytes([len(MARCO_HMR)]) + MARCO_HMR)  # la actualización de Vite llega
            s.sendall(b'\x81\x84abcd' + bytes(x ^ y for x, y in zip(b'hola', b'abcd')))
            eco = b''
            while len(eco) < 10:
                eco += s.recv(4096)
            self.assertEqual(eco, b'\x81\x84abcd' + bytes(x ^ y for x, y in zip(b'hola', b'abcd')))
        finally:
            s.close()
        vista = next(v for v in ViteDePrueba.vistas if v['cabeceras'].get('Upgrade') == 'websocket')
        self.assertEqual(vista['camino'], '/?token=abc')
        self.assertEqual(vista['cabeceras']['Host'], f'127.0.0.1:{self.vite.server_address[1]}')
        self.assertEqual(vista['cabeceras']['Sec-WebSocket-Protocol'], 'vite-hmr')

    def test_la_instantanea_lleva_la_aplicacion_y_el_nuevo_la_recupera(self):
        r = self.abrir_app()
        self.enviar(r['token'], 1, camino='/api/comentarios')
        self.mod('aviso', {'aplicacion': self.dir_vite, 'texto': 'En ello.'})
        foto = json.loads(json.dumps(self.srv.estado.instantanea()))
        nuevo = sp.Servidor(0, lambda _: None, sp.Registro(None, None), self.reloj)
        try:
            self.assertEqual(nuevo.estado.restaurar(foto), 1)
            pagina = nuevo.estado.pagina(r['token'])
            self.assertEqual((pagina.destino, pagina.titulo, pagina.ultimo), (self.dir_vite, 'ReHuse web', 1))
            self.assertEqual(nuevo.estado.estado_de(pagina), {'acuses': {'1': 'enviada'}, 'avisos': [{'id': 1, 'texto': 'En ello.'}]})
            self.assertIs(nuevo.estado.aplicacion(), pagina)
        finally:
            nuevo.server_close()
