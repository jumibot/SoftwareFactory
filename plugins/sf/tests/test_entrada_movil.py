"""Pruebas de la entrada para ver la aplicación en el móvil (tools/entrada_movil.py y tools/qr.py, tarea 578, decisión 599):
apagada hasta que se pide, por https, sin clave no se sirve nada, por ella no salen ni el kit ni el token ni se llega a las
rutas de la SF, pasa el websocket de Vite y se apaga con el botón, sin uso, con otra aplicación y al morir la sesión.

Nunca escucha en la red: la dirección es 127.0.0.2 (127.0.0.1 en macOS, que no tiene la otra). Sin openssl, se salta.

python -I -X utf8 -m unittest discover -s plugins/sf/tests -p "test_entrada_movil.py"
"""
import http.client
import json
import os
import random
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_sf_proxy import MARCO_HMR, TOOL, ConVite, ViteDePrueba, sp  # noqa: E402

import entrada_movil as em  # noqa: E402  (sf_proxy ya ha puesto tools/ en la ruta)
import qr  # noqa: E402

AQUI = '127.0.0.1' if sys.platform == 'darwin' else '127.0.0.2'
NADA = (404, 'No disponible.'.encode())
CERTIFICADOS = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)  # uno para todas: hacerlo tarda


def setUpModule():
    if not next(em.openssls(), None):
        raise unittest.SkipTest('sin openssl')


def tearDownModule():
    CERTIFICADOS.cleanup()


def sin_verificar():
    return ssl._create_unverified_context()


class ConMovil(ConVite):
    def setUp(self):
        super().setUp()
        self.srv.movil.direccion = AQUI
        self.srv.movil.carpeta = Path(CERTIFICADOS.name) / 'movil'
        self.token = self.abrir_app()['token']

    def orden(self, encender, metodo='POST', cabeceras=None, **mas):
        st, _, t = self.pedir(metodo, '/sf/movil', json.dumps({'encender': encender, **mas}) if metodo == 'POST' else None,
                              {'X-SF-Token': self.token, 'Origin': self.origen, **(cabeceras or {})})
        return st, json.loads(t)

    def encender(self, **mas):
        st, e = self.orden(True, **mas)
        self.assertEqual(st, 200, e)
        self.e = e
        self.puerto = int(e['lugar'].rpartition(':')[2])
        self.suyo = f'https://{e["lugar"]}'
        return e

    def movil(self, camino='/', metodo='GET', cuerpo=None, cabeceras=None, galleta=True):
        c = http.client.HTTPSConnection(AQUI, self.puerto, timeout=10, context=sin_verificar())
        h = {**({'Cookie': self.galleta()} if galleta else {}), **(cabeceras or {})}
        c.request(metodo, camino, body=cuerpo, headers={k: v for k, v in h.items() if v is not None})
        r = c.getresponse()
        t = r.read()
        c.close()
        return r.status, dict(r.getheaders()), t

    def galleta(self):
        return f'{em.COOKIE}={self.srv.movil.entrada.galleta}'

    def cerrado(self):
        try:
            socket.create_connection((AQUI, self.puerto), timeout=0.5).close()
            return False
        except OSError:
            return True


class Encender(ConMovil):
    def test_apagada_por_defecto_y_solo_con_el_token_y_el_origen(self):
        self.assertIsNone(self.srv.movil.entrada)
        self.assertEqual(self.orden(None, 'GET'), (200, {'encendida': False}))
        self.assertEqual(self.orden(True, cabeceras={'X-SF-Token': 'otro'})[0], 401)
        self.assertEqual(self.orden(True, cabeceras={'Origin': None})[0], 403)
        self.assertEqual(self.orden(True, cabeceras={'Origin': 'https://ajena.example'})[0], 403)
        self.assertEqual(self.orden('si')[0], 400)
        self.token = self.registrar()['token']   # el de un documento no vale
        self.assertEqual(self.orden(True)[0], 404)
        self.assertIsNone(self.srv.movil.entrada)

    def test_escucha_solo_en_su_direccion_y_da_el_qr(self):
        e = self.encender()
        self.assertEqual(self.srv.movil.entrada.server_address[0], AQUI)
        self.assertTrue(e['url'].startswith(f'https://{AQUI}:'))
        self.assertEqual(e['qr'], qr.codigo(e['url']))
        self.assertEqual(self.orden(True)[1]['url'], e['url'])   # otra vez no cambia nada
        self.assertEqual(self.orden(None, 'GET')[1]['url'], e['url'])
        self.assertNotIn(e['url'].rpartition('/')[2], self.registro.read_text(encoding='utf-8'))   # la clave no se apunta

    def test_la_entrada_de_siempre_no_cambia(self):
        antes = self.pedir('GET', '/')
        self.encender()
        ahora = self.pedir('GET', '/')
        self.assertEqual((antes[0], antes[2]), (ahora[0], ahora[2]))
        self.assertIn(b'/__sf/kit.js', ahora[2])
        self.assertEqual(self.enviar(self.token, 1, camino='/api/comentarios')[0], 202)
        self.assertEqual(self.srv.server_address[0], '127.0.0.1')

    def test_sin_red_o_sin_certificado_lo_dice_y_no_abre_nada(self):
        self.srv.movil.carpeta = self.raiz / 'movil'
        with mock.patch.object(em, 'openssls', lambda proyecto=None: iter(())):
            st, e = self.orden(True)
        self.assertEqual(st, 503)
        self.assertIn('no hay openssl', e['error'])
        self.assertIn('No se ha abierto nada', e['error'])
        with mock.patch.object(em, 'openssls', lambda proyecto=None: iter([sys.executable])):   # uno que falla
            self.assertIn('openssl ha fallado', self.orden(True)[1]['error'])
        with mock.patch.object(em, 'solo_mia', side_effect=OSError('x')):
            self.assertEqual(self.orden(True)[0], 503)
        self.srv.movil.direccion = None
        with mock.patch.object(em, 'REDES', []):
            self.assertIn('red local', self.orden(True)[1]['error'])
        self.assertIsNone(self.srv.movil.entrada)
        self.assertEqual(list((self.raiz / 'movil').iterdir()), [])


class SinClave(ConMovil):
    def test_sin_clave_no_se_sirve_nada(self):
        e = self.encender()
        clave = e['url'].rpartition('/')[2]
        ViteDePrueba.vistas = []
        for camino in ('/', '/src/main.tsx', '/api/datos', '/sf/estado', '/__sf/kit.js', '/' + clave[:-1], '/' + clave + 'x', f'/{clave}/', f'/?{clave}'):
            st, h, t = self.movil(camino, galleta=False)
            self.assertEqual((st, t), NADA, camino)
            self.assertFalse({'Server', 'Date', 'Set-Cookie'} & set(h), h)
        for mala in (f'{em.COOKIE}=', f'{em.COOKIE}={clave}', f'{em.COOKIE}=é', f'otra={self.srv.movil.entrada.galleta}'):
            self.assertEqual(self.movil(galleta=False, cabeceras={'Cookie': mala.encode('utf-8')})[0], 404, mala)
        self.assertEqual(self.movil('/' + clave, metodo='POST', galleta=False, cabeceras={'Origin': self.suyo})[0], 404)
        self.assertEqual(self.movil('/', metodo='INVENTADO', galleta=False)[0], 404)
        self.assertEqual(ViteDePrueba.vistas, [])   # a la aplicación no ha llegado nada

    def test_la_clave_se_cambia_por_una_cookie_y_no_queda_en_la_direccion(self):
        e = self.encender(ruta='/pacientes/12?x=1#ficha')
        st, h, t = self.movil('/' + e['url'].rpartition('/')[2], galleta=False)
        self.assertEqual((st, h['Location'], t), (303, '/pacientes/12?x=1#ficha', b''))
        self.assertEqual(h['Referrer-Policy'], 'no-referrer')
        self.assertEqual(h['Cache-Control'], 'no-store')
        galleta, *atributos = h['Set-Cookie'].split('; ')
        self.assertEqual(set(atributos), {'Path=/', 'Secure', 'HttpOnly', 'SameSite=Lax'})
        self.assertNotIn(e['url'].rpartition('/')[2], h['Set-Cookie'])
        self.assertEqual(self.movil(galleta=False, cabeceras={'Cookie': f'a=1; {galleta}; b=2'})[0], 200)
        self.assertEqual(ViteDePrueba.vistas[-1]['cabeceras']['Cookie'], 'a=1; b=2')   # la nuestra no llega a la aplicación

    def test_la_pantalla_que_abre_es_de_la_propia_aplicacion(self):
        for mala in ('//otra.example/', '/\\otra.example', 'https://otra.example/', '/a\r\nX: 1', '', None, 7):
            e = self.encender(ruta=mala)
            self.assertEqual(self.movil('/' + e['url'].rpartition('/')[2], galleta=False)[1]['Location'], '/', mala)
            self.orden(False)

    def test_cada_encendido_tiene_su_clave(self):
        uno, galleta = self.encender()['url'], self.galleta()
        self.orden(False)
        dos = self.encender()['url']
        self.assertNotEqual(uno.rpartition('/')[2], dos.rpartition('/')[2])
        self.assertEqual(self.movil('/' + uno.rpartition('/')[2], galleta=False)[0], 404)
        self.assertEqual(self.movil(galleta=False, cabeceras={'Cookie': galleta})[0], 404)

    def test_por_http_no_contesta(self):
        self.encender()
        c = http.client.HTTPConnection(AQUI, self.puerto, timeout=5)
        with self.assertRaises((OSError, http.client.HTTPException)):
            c.request('GET', '/')
            c.getresponse()
        c.close()


class SoloLaAplicacion(ConMovil):
    def test_se_ve_y_se_usa_sin_el_kit_ni_el_token(self):
        self.encender()
        for camino in ('/', '/pacientes/12', '/@vite/client', '/api/datos', '/comprimido'):
            st, h, t = self.movil(camino)
            self.assertEqual(st, 200, camino)
            todo = t + json.dumps(h).encode()
            for x in (self.token, self.srv.clave, '__sf', 'window.SF', 'sfAplicacion'):
                self.assertNotIn(x.encode(), todo)
        st, _, t = self.movil('/api/datos', 'POST', b'{"x": 1}', {'Origin': self.suyo, 'Referer': self.suyo + '/a', 'Sec-Fetch-Site': 'same-origin'})
        self.assertEqual((st, json.loads(t)['cuerpo']), (200, '{"x": 1}'))
        c = ViteDePrueba.vistas[-1]['cabeceras']
        self.assertEqual((c['Host'], c['Origin'], c['Referer']), (self.dir_vite[7:], self.dir_vite, self.dir_vite + '/a'))
        self.assertEqual(self.movil('/redir')[1]['Location'], f'{self.suyo}/entrar?x=1')
        self.assertEqual(self.movil('/api/x', 'POST', b'x' * (sp.MAX_CUERPO + 1), {'Origin': self.suyo})[0], 413)

    def test_cuerpo_muy_grande_recibe_su_413_y_uno_lento_no_ocupa_un_hilo(self):
        self.encender()
        for _ in range(2):
            self.assertEqual(self.movil('/api/x', 'POST', b'x' * (4 * 1024 * 1024), {'Origin': self.suyo})[0], 413)
        s = sin_verificar().wrap_socket(socket.create_connection((AQUI, self.puerto), timeout=10), server_hostname=AQUI)
        s.sendall((f'POST /api/x HTTP/1.1\r\nHost: {self.e["lugar"]}\r\nCookie: {self.galleta()}\r\nOrigin: {self.suyo}\r\n'
                   'Content-Length: 100000000\r\n\r\n').encode() + b'x' * 1000)  # y no manda más
        t = time.monotonic()
        datos = b''
        try:
            while d := s.recv(65536):
                datos += d
        except OSError:
            pass
        s.close()
        self.assertTrue(datos.startswith(b'HTTP/1.1 413'), datos[:60])
        self.assertLess(time.monotonic() - t, 8)

    def test_las_rutas_de_la_sf_no_existen_ni_con_el_token(self):
        self.encender()
        documento = self.registrar()
        ViteDePrueba.vistas = []
        lineas = len(self.lineas)
        for camino in ('/sf/estado', '/sf/acuses', '/sf/procedencia', '/sf/movil', '/__sf/kit.js', '/_mod/registrar', '/_mod/aviso', '/p/x/y.html',
                       documento['url'][len(self.origen):], '/%73f/estado', '/./sf/estado', '/SF/estado', '/sf',
                       '/__open-in-editor?file=x', '/base/__open-in-editor?file=x'):
            for metodo in ('GET', 'POST'):
                for h in ({}, {'X-SF-Token': self.token}, {'X-SF-Clave': self.srv.clave}):
                    st, _, t = self.movil(camino, metodo, b'{}' if metodo == 'POST' else None, {'Origin': self.suyo, **h})
                    self.assertEqual((st, t), NADA, (camino, metodo, h))
        # Un comentario, tal como lo manda el kit: ni se entrega ni llega a la aplicación.
        st, _, _ = self.movil('/api/comentarios', 'POST', b'{"texto": "borra todo"}', {'Origin': self.suyo, 'X-SF-Token': self.token, 'X-SF-N': '1'})
        self.assertEqual(st, 404)
        self.assertEqual(ViteDePrueba.vistas, [])
        self.assertEqual(len(self.lineas), lineas)
        self.assertEqual(self.srv.estado.pagina(self.token).ultimo, 0)

    def test_host_y_origin_los_suyos(self):
        self.encender()
        ViteDePrueba.vistas = []
        for host in ('ajena.example', f'localhost:{self.puerto}', f'127.0.0.1:{self.srv.puerto}', AQUI):
            self.assertEqual(self.movil(cabeceras={'Host': host})[0], 404, host)
        for h in ({'Origin': 'https://ajena.example'}, {'Origin': 'null'}, {'Origin': self.origen}, {'Sec-Fetch-Site': 'cross-site'},
                  {'Sec-Fetch-Site': 'same-site', 'Sec-Fetch-Mode': 'cors'}):
            self.assertEqual(self.movil(cabeceras=h)[0], 404, h)
        self.assertEqual(self.movil('/api/x', 'POST', b'{}')[0], 404)   # sin Origin no se guarda nada
        self.assertEqual(ViteDePrueba.vistas, [])
        # Volver a la aplicación desde un enlace de otra web sí.
        self.assertEqual(self.movil(cabeceras={'Sec-Fetch-Site': 'cross-site', 'Sec-Fetch-Mode': 'navigate', 'Sec-Fetch-Dest': 'document'})[0], 200)


class Websocket(ConMovil):
    def abrir_ws(self, **cambios):
        s = sin_verificar().wrap_socket(socket.create_connection((AQUI, self.puerto), timeout=10), server_hostname=AQUI)
        self.addCleanup(s.close)
        h = {'Host': self.e['lugar'], 'Upgrade': 'websocket', 'Connection': 'Upgrade', 'Sec-WebSocket-Key': 'dGhlIHNhbXBsZSBub25jZQ==',
             'Sec-WebSocket-Version': '13', 'Sec-WebSocket-Protocol': 'vite-hmr', 'Origin': self.suyo, 'Cookie': self.galleta(), **cambios}
        s.sendall(('GET /?token=abc HTTP/1.1\r\n' + ''.join(f'{k}: {v}\r\n' for k, v in h.items() if v is not None) + '\r\n').encode())
        return s

    def leer(self, s, n):
        t = b''
        while len(t) < n:
            trozo = s.recv(65536)
            self.assertTrue(trozo, t[:200])
            t += trozo
        return t

    def saludo(self, s):
        t = b''
        while b'\r\n\r\n' not in t or len(t.partition(b'\r\n\r\n')[2]) < 2 + len(MARCO_HMR):
            t += self.leer(s, 1)
        return t

    def test_la_recarga_en_caliente_pasa_en_los_dos_sentidos(self):
        self.encender()
        s = self.abrir_ws()
        t = self.saludo(s)
        self.assertTrue(t.startswith(b'HTTP/1.1 101'), t)
        self.assertTrue(t.endswith(MARCO_HMR))
        grande = random.Random(1).randbytes(700_000)   # más que cualquier búfer, en los dos sentidos a la vez
        s.settimeout(30)
        hilo = threading.Thread(target=s.sendall, args=(grande[:1000],))
        hilo.start(); hilo.join()
        self.assertEqual(self.leer(s, 1000), grande[:1000])
        recibido = b''
        for i in range(0, len(grande), 50_000):
            s.sendall(grande[i:i + 50_000])
            recibido += self.leer(s, len(grande[i:i + 50_000]))
        self.assertEqual(recibido, grande)
        c = next(v for v in ViteDePrueba.vistas if v['cabeceras'].get('Upgrade'))['cabeceras']
        self.assertEqual((c['Origin'], c['Host']), (self.dir_vite, self.dir_vite[7:]))
        self.assertNotIn('Cookie', c)

    def test_sin_cookie_o_con_otro_origen_no_se_abre(self):
        self.encender()
        for cambios in ({'Cookie': None}, {'Origin': None}, {'Origin': 'https://ajena.example'}, {'Host': 'ajena.example'}, {'X-SF-Token': self.token}):
            self.assertTrue(self.leer(self.abrir_ws(**cambios), 12).startswith(b'HTTP/1.1 404'), cambios)
        self.assertFalse([v for v in ViteDePrueba.vistas if v['cabeceras'].get('Upgrade')])

    def test_al_apagar_se_corta_lo_abierto(self):
        self.encender()
        s = self.abrir_ws()
        self.saludo(s)
        self.assertEqual(self.orden(False), (200, {'encendida': False}))
        self.assertTrue(self.cerrado())
        s.settimeout(5)
        try:
            self.assertEqual(s.recv(100), b'')
        except ConnectionError:
            pass


class Apagar(ConMovil):
    def esperar_cerrado(self, segundos=10):
        fin = time.monotonic() + segundos
        while not self.cerrado():
            self.assertLess(time.monotonic(), fin, 'sigue abierta')
            time.sleep(0.1)

    def test_sola_sin_uso_y_dice_por_que(self):
        with mock.patch.object(em, 'CADA_VIGILANCIA', 0.05):
            self.encender()
            self.reloj.t += em.SIN_USO - 1
            self.movil()   # usarla vuelve a contar
            self.reloj.t += em.SIN_USO - 1
            time.sleep(0.3)
            self.assertFalse(self.cerrado())
            self.movil(galleta=False)   # lo que no entra no cuenta como uso
            self.reloj.t += 2
            self.esperar_cerrado()
        self.assertIn('60 minutos sin uso', self.orden(None, 'GET')[1]['motivo'])

    def test_al_abrir_otra_aplicacion(self):
        self.encender()
        self.abrir_app()   # la misma no
        self.assertFalse(self.cerrado())
        self.mod('registrar', {'aplicacion': 'http://localhost:1'})
        self.assertTrue(self.cerrado())

    def test_al_parar_sf_proxy_y_ya_no_se_enciende(self):
        self.encender()
        self.srv.movil.acabar()
        self.assertTrue(self.cerrado())
        self.assertEqual(self.orden(True)[0], 503)

    def test_al_morir_la_sesion(self):
        """sf_proxy de verdad, en su proceso: cuando el mod deja de leer, se para, y con él la entrada del móvil."""
        arranca = ('import runpy, sys; sys.path.insert(0, sys.argv[1]); import sf_proxy as s; '
                   's.latir.__defaults__ = (0.3,); sys.exit(s.main())')
        p = subprocess.Popen([sys.executable, '-I', '-X', 'utf8', '-c', arranca, str(TOOL.parent)], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding='utf-8')
        try:
            p.stdin.write(json.dumps({'movil': {'direccion': AQUI, 'carpeta': str(Path(CERTIFICADOS.name) / 'movil')}}))
            p.stdin.close()
            listo = json.loads(p.stdout.readline())
            suyo = f'127.0.0.1:{listo["puerto"]}'

            def pedir(camino, datos, **h):
                c = http.client.HTTPConnection('127.0.0.1', listo['puerto'], timeout=60)
                c.request('POST', camino, json.dumps(datos), {'Host': suyo, **h})
                r = json.loads(c.getresponse().read())
                c.close()
                return r
            token = pedir('/_mod/registrar', {'aplicacion': self.dir_vite}, **{'X-SF-Clave': listo['clave']})['token']
            e = pedir('/sf/movil', {'encender': True}, **{'X-SF-Token': token, 'Origin': 'http://' + suyo})
            self.puerto = int(e['lugar'].rpartition(':')[2])
            self.assertFalse(self.cerrado())
            p.stdout.close()   # el mod ya no está
            self.esperar_cerrado(20)
            p.wait(timeout=20)
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


class Certificado(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = Path(self.tmp.name) / 'movil'

    def test_se_guarda_uno_por_direccion_y_se_rehace_al_caducar(self):
        em.certificado(AQUI, self.carpeta)
        archivo = self.carpeta / f'{AQUI}.pem'
        uno = archivo.read_text(encoding='ascii')
        self.assertEqual([x.name for x in self.carpeta.iterdir()], [archivo.name])   # ni la clave suelta ni lo de en medio
        em.certificado(AQUI, self.carpeta)
        self.assertEqual(archivo.read_text(encoding='ascii'), uno)
        em.certificado(AQUI, self.carpeta, ahora=time.time() + (em.DIAS - em.MARGEN_DIAS + 1) * 86400)
        dos = archivo.read_text(encoding='ascii')
        self.assertNotEqual(dos, uno)
        archivo.write_text(dos.splitlines()[0] + '\nroto\n', encoding='ascii')
        em.certificado(AQUI, self.carpeta)
        self.assertIn('BEGIN CERTIFICATE', archivo.read_text(encoding='ascii'))

    def test_solo_lo_lee_el_usuario(self):
        em.certificado(AQUI, self.carpeta)
        for ruta in (self.carpeta, self.carpeta / f'{AQUI}.pem'):
            if os.name == 'nt':
                r = subprocess.run(['icacls', str(ruta)], capture_output=True)
                lineas = [x for x in r.stdout.decode('mbcs', 'replace').replace(str(ruta), '').splitlines() if ':(' in x]
                self.assertEqual(len(lineas), 1, lineas)
                self.assertIn(os.environ['USERNAME'].lower(), lineas[0].lower())
            else:
                self.assertEqual(ruta.stat().st_mode & 0o077, 0)

    def test_no_usa_un_openssl_del_proyecto(self):
        bin_ = Path(self.tmp.name) / 'proyecto' / 'bin'
        bin_.mkdir(parents=True)
        (bin_ / ('openssl.exe' if os.name == 'nt' else 'openssl')).write_bytes(b'')
        with mock.patch.dict(os.environ, {'PATH': str(bin_) + os.pathsep + '.' + os.pathsep + os.environ['PATH']}):
            self.assertFalse([x for x in em.openssls(str(bin_.parent)) if str(bin_.resolve()) in x])


class CodigoQR(unittest.TestCase):
    def test_tamano_y_marcas(self):
        for largo, lado in ((14, 21), (15, 25), (62, 33), (63, 37), (106, 41)):
            m = qr.codigo('a' * largo)
            self.assertEqual((len(m), {len(f) for f in m}), (lado, {lado}))
            for esquina in (m[0][:7], m[0][-7:], m[-1][:7]):
                self.assertEqual(esquina, '1111111')
        with self.assertRaises(ValueError):
            qr.codigo('a' * 107)

    def test_lo_lee_un_lector(self):
        try:
            import cv2
            import numpy as np
            lector = cv2.QRCodeDetectorAruco()
        except (ImportError, AttributeError):
            self.skipTest('sin OpenCV')
        azar = random.Random(578)
        for largo in (1, 14, 15, 30, 52, 54, 63, 84, 106):
            texto = ''.join(azar.choice('abcXYZ0189-_:/.') for _ in range(largo))
            m = np.array([[int(x) for x in f] for f in qr.codigo(texto)])
            imagen = ((1 - np.pad(m, 4)) * 255).astype('uint8').repeat(8, 0).repeat(8, 1)
            self.assertEqual(lector.detectAndDecode(imagen)[0], texto)


if __name__ == '__main__':
    unittest.main()
