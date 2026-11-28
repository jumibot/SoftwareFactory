"""Servidor mínimo del sondeo de sf_proxy (tarea 475): escucha en 127.0.0.1, en un puerto que elige el sistema,
escribe «puerto N» en su primera línea y, por cada POST, «recibido <cuerpo>» con sus cabeceras Host, Origin y
Sec-Fetch-Site (las que mira sf_proxy), y lo devuelve en JSON."""
import http.server
import json
import sys


class Eco(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        cuerpo = self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode()
        print('recibido', cuerpo, '| Host', self.headers.get('Host'), '| Origin', self.headers.get('Origin'),
              '| Sec-Fetch-Site', self.headers.get('Sec-Fetch-Site'), flush=True)
        salida = json.dumps({'ok': True, 'eco': cuerpo}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(salida)))
        self.end_headers()
        self.wfile.write(salida)

    def log_message(self, *_):
        pass


servidor = http.server.HTTPServer(('127.0.0.1', 0), Eco)
print('puerto', servidor.server_address[1], flush=True)
servidor.serve_forever()
