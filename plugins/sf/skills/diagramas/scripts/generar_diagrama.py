"""Genera un diagrama de la SF a partir de datos breves (skill diagramas): Claude escribe los datos y el programa dibuja.

    python -I -X utf8 generar_diagrama.py <datos.diagrama> [-o salida.html] [--tema tinta] [--fragmento] [--sin-comprobar]
                                          [--medidas] [--capturas carpeta]

Escribe una página con la figura: su vertical (400) y, si cabe, su horizontal (960), con los mismos ids, cada una con
cajas desplegadas y plegadas, redondeadas y en croqueta (los ajustes «Plegadas» y «Forma» del grupo Cajas eligen cuál se ve); las
fichas en el HUD al pulsar, el resaltado y Escape (assets/diagramas.css y .js, en línea); el tema (tinta por defecto, en
claro y en oscuro) y los ajustes por defecto de la decisión 302. Con --fragmento, solo la <figure>, para pegarla en un documento.
Al acabar pasa comprobar_diagramas.py (a 375 y a 1440, en claro y en oscuro) si hay Playwright.

Tipos: estados, proceso, arquitectura, piezas, secuencia y fases. Formato de los datos: references/datos.md.
Solo la biblioteca estándar de Python 3.9.
"""
import argparse
import json
import re
import subprocess
import sys
from html import escape
from difflib import SequenceMatcher
from itertools import combinations, permutations, product
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SKILL = AQUI.parent
TEMAS = SKILL.parent / 'crear_documentos' / 'assets' / 'temas'
TIPOS = ('estados', 'proceso', 'arquitectura', 'piezas', 'secuencia', 'fases')
# Ajustes por defecto (decisión 302): encendidos y apagados. Se cambian con «opciones:» en los datos.
# Casillas (la figura lleva d-no-<clave> si está apagada) y selectores (data-d-<clave>); los mismos que la herramienta
# «diagramas» de los documentos (tools/kit_documentos/diagramas.js), que los cambia en todas las figuras a la vez.
# Carriles y chips cambian el dibujo: solo existen si los datos los piden; luego se pueden ocultar.
CASILLAS = {'tarjeta': True, 'color': True, 'notas': True, 'foco': True,
            'resaltado': True, 'fichas': True, 'carriles': False, 'chips': False, 'recuento': False, 'regla': True,
            'letra': False, 'estilos': True}
# «color»: los colores que dan los datos (si no, gris); «estilos»: su cursiva y su discontinua.
# Cajas y forma cambian el dibujo: se dibujan las cuatro variantes y la figura enseña la de sus ajustes.
VARIANTES = {'cajas': ('desplegadas', 'plegadas'), 'forma': ('redondeada', 'croqueta')}
# «acordeon»: el dibujo de las plegadas, con una sola caja desplegada a la vez (diagramas.js).
PLEGADO = ('desplegadas', 'plegadas', 'acordeon')
# Borde y fondo de las cajas: solo CSS, sobre el mismo dibujo.
SELECTORES = {'cajas': PLEGADO, 'forma': VARIANTES['forma'], 'borde': ('fino', 'ninguno', 'grueso'), 'fondo': ('papel', 'ninguno', 'tintado'),
              'orientacion': ('auto', 'vertical', 'horizontal'), 'antetitulo': ('oculto', 'encima', 'lado'),
              'titulo': ('sans', 'serifa', 'serifa-p', 'mono', 'oculto'), 'desc': ('linea', 'completa', 'corta', 'oculta'),
              'pie': ('dos', 'izquierda', 'derecha', 'centrado', 'oculto'), 'ayuda': ('encima', 'debajo', 'discreta', 'oculta'),
              'recorrido': ('segundo', 'acento', 'grueso'), 'lienzo': ('papel', 'ninguno', 'tintado'),
              # Flechas y etiquetas: grosor del trazo (fino, el de diagram-design), punta y esquinas de los codos.
              'grosor': ('fino', 'normal', 'grueso'), 'punta': ('llena', 'abierta', 'ninguna'), 'esquinas': ('redondeadas', 'rectas'),
              # Notas: recuadro, fondo, tamaño, ubicación (en el hueco libre de la horizontal, debajo o en una columna al
              # lado; en la vertical, siempre debajo) y cabecera.
              'recuadro': ('sin', 'fino', 'barra'), 'fondo-nota': ('tintado', 'papel', 'ninguno'),
              'tamano-nota': ('normal', 'compacto', 'amplio'), 'lugar-nota': ('hueco', 'debajo', 'lado'),
              'cabecera-nota': ('mono', 'negrita'), 'detalle': ('sans', 'mono')}
# Tamaños de las notas: antetítulo (cabecera), texto y relleno; se dibujan los tres y se ve el del ajuste.
TAM_NOTA = {'compacto': (7, 9, 8), 'normal': (8, 10, 10), 'amplio': (9, 11.5, 12)}
ANCHO_LADO = 200                                   # la columna de las notas al lado de la horizontal
POR_DEFECTO = {**CASILLAS, **{k: v[0] for k, v in SELECTORES.items()}}
CLASES_NODO = {'foco', 'salida', 'final', 'externo', 'fin', 'dec', 'lado', 'izquierda', 'accion', 'previsto', 'nuevo'}
LATERALES = {'lado', 'izquierda'}                  # al lado del eje, a la altura de su destino (decisión 326)
COLOCACION = {'lado', 'izquierda', 'salida'}         # marcas de colocación de los datos: obsoletas (decisión 428)
BOTONES = {'verde': ('#15803d', '#4ade80'), 'rojo': ('#c81e1e', '#f87171'), 'morado': ('#9333ea', '#c084fc')}
# Colores que los datos pueden dar a una etiqueta (color=X o X sola) o a una línea (linea=X): los del tema y estos tres.
COLORES = ('acento', 'segundo', 'gris') + tuple(BOTONES)

# ── medidas (unidades del SVG) ──
ANCHO = {'v': 400, 'h': 960}
ANCHO_H_SIN_SCROLL = 1104   # la horizontal de arquitectura y piezas crece hasta aquí sin scroll (decisión 474)
ANCHO_VA = 760          # la vertical ancha, para el ordenador (decisiones 454 y 465)
# La letra de diagram-design (output-spec, «Type ramp», standard): nombre 12 (Geist 600), detalle 9, etiqueta de flecha y
# antetítulo 8 (Geist Mono); el texto de las notas, 10 (anotación densa, 7 a 11). Lo que hace Claude, 12 en cursiva de
# serifa. La horizontal se dibuja así. La vertical se ve al 86 % (400 en 375 px): va un 7/6 mayor, para que en el móvil
# se lea al tamaño de la original. Las medidas que dependen de la letra (pasos de línea, altos) la siguen.
LETRA = {'h': 1, 'v': 7 / 6}
K_SANS, K_NEGRITA, K_MONO, K_CURSIVA = .52, .58, .6, .46   # medidos con Geist e Instrument Serif, con margen para la letra de reserva


def ancho_texto(t, fs, k=K_SANS):
    return len(t) * fs * k


def envolver(t, w, fs, k=K_SANS):
    """Parte un texto en las líneas que hagan falta para que quepa en w (las notas)."""
    lineas = []
    for pal in t.split():
        if lineas and ancho_texto(lineas[-1] + ' ' + pal, fs, k) <= w:
            lineas[-1] += ' ' + pal
        elif ancho_texto(pal, fs, k) <= w:
            lineas.append(pal)
        else:
            raise Error(f'«{pal}» no cabe en {w:.0f} de ancho: acórtalo')
    return lineas or ['']


def cabecera_nota(t):
    """La cabecera, en minúsculas con la primera mayúscula si viene toda en mayúsculas: la mono la pone en mayúsculas
    con CSS, y la negrita la deja así."""
    return t[:1] + t[1:].lower() if t.upper() == t else t


def notas_svg(m, o, w, x=8, y=8, pref=''):
    """Las notas en un ancho w, en sus tres tamaños (data-tam): (marcado de cada tamaño, alto de cada uno)."""
    e = LETRA[o]
    grupos, altos = {}, {}
    for tam, (fe, fx, pad) in TAM_NOTA.items():
        fe, fx, pad = round(fe * e * 2) / 2, round(fx * e * 2) / 2, round(pad * e)
        yy, o_ = y, []
        for cab, txt in m['notas']:
            cabs = envolver(cab, w - 24, fe, K_MONO)
            lineas = envolver(txt, w - 24, fx)
            pc, pt = round(fe * 1.5), round(fx * 1.45)
            y1 = pad + fe
            yt = y1 + pc * (len(cabs) - 1) + fx + pad * .8
            h = yt + pt * (len(lineas) - 1) + pad
            g = [f'<g class="d-nota"><rect class="d-nota-c" x="{x:g}" y="{yy:g}" width="{w:g}" height="{h:g}" rx="4"/>'
                 f'<rect class="d-nota-b" x="{x:g}" y="{yy:g}" width="3" height="{h:g}"/>']
            g += [f'<text class="d-nota-t d-etiqueta" x="{x + 12:g}" y="{yy + y1 + pc * i:g}" font-size="{fe}">{escape(cabecera_nota(t))}</text>' for i, t in enumerate(cabs)]
            g += [f'<text class="d-nota-x" x="{x + 12:g}" y="{yy + yt + pt * i:g}" font-size="{fx}">{escape(t)}</text>' for i, t in enumerate(lineas)]
            o_.append(''.join(g) + '</g>')
            yy += h + 8
        grupos[tam], altos[tam] = ''.join(o_), yy - 8 - y
    return grupos, altos


class Error(Exception):
    pass


def color_boton(m, fl, t):
    """El color de la etiqueta: el que le den sus datos (ninguno por defecto)."""
    return fl.get('color', '')


# ───────────────────────── datos ─────────────────────────

def leer(texto):
    """Formato breve: «clave: valor» arriba; secciones («nodos:», «flechas:»…) con una entrada por línea sangrada; en
    «fichas:», las líneas de cada ficha van debajo con «- ». Las # empiezan un comentario."""
    d, seccion, ultima = {}, None, None
    for n, linea in enumerate(texto.splitlines(), 1):
        if not linea.strip() or linea.lstrip().startswith('#'):
            continue
        sangria = len(linea) - len(linea.lstrip())
        s = linea.strip()
        if sangria == 0:
            m = re.match(r'([\w-]+):\s*(.*)$', s)
            if not m:
                raise Error(f'línea {n}: se esperaba «clave: valor» ({s})')
            clave, valor = m.groups()
            if valor:
                d[clave] = valor
                seccion = None
            else:
                seccion = clave
                d[clave] = []
            continue
        if seccion is None:
            raise Error(f'línea {n}: entrada sangrada fuera de una sección')
        if s.startswith('- '):
            if not ultima:
                raise Error(f'línea {n}: «- » sin entrada encima')
            ultima['lineas'].append(s[2:].strip())
            continue
        ultima = {'texto': s, 'lineas': [], 'n': n}
        d[seccion].append(ultima)
    return d


def campos(t):
    return [x.strip() for x in t.split('|')]


def modelo(d):
    tipo = d.get('tipo', '')
    if tipo not in TIPOS:
        raise Error(f'tipo «{tipo}» desconocido; tipos: {", ".join(TIPOS)}')
    m = {'tipo': tipo, 'titulo': d.get('titulo', ''), 'descripcion': d.get('descripcion', ''),
         'antetitulo': d.get('antetitulo', tipo.upper()), 'pie': campos(d.get('pie', '')) if d.get('pie') else [],
         'foco': d.get('foco', ''), 'nodos': {}, 'orden': [], 'flechas': [], 'notas': [], 'zonas': [], 'fichas': {},
         'opciones': dict(POR_DEFECTO)}
    # Lo que los pasos 0 y 1 de la skill fijan antes de dibujar (decisiones 385 y 387), por escrito en los datos: el
    # objetivo, el concepto, los puntos clave con sus módulos e interconexiones clave; y con qué diagrama se compara y
    # cuál era el de antes, si se rehace (concepto() lo comprueba).
    texto = lambda k: d.get(k, '') if isinstance(d.get(k, ''), str) else ' '.join(e['texto'] for e in d[k])
    m['semantica'] = {k: texto(k) for k in ('objetivo', 'concepto', 'compara-con', 'antes', 'fijo')}
    # cada punto clave, su frase y dónde se ve: nodos o zonas («a»), flechas («a > b») o bucles («a > b > a»)
    m['puntos_clave'] = []
    for e in d.get('puntos-clave', []) if isinstance(d.get('puntos-clave'), list) else []:
        frase, _, donde = e['texto'].partition('|')
        m['puntos_clave'].append({'texto': frase.strip(), 'donde': [[y.strip() for y in x.split('>')] for x in donde.split(',') if x.strip()]})
    m['modulos_clave'] = [x.strip() for x in texto('modulos-clave').split(',') if x.strip()]
    # quién actúa (decisión 422): con más de uno, cada paso dice cuál; y de dónde salen las palabras del lector
    # «actores: a, b» o una sección con «a: quién es» por línea
    m['decisiones'] = [x.strip() for x in texto('decisiones').split(',') if x.strip()]
    m['actores'] = ([e['texto'].partition(':')[0].strip() for e in d['actores']] if isinstance(d.get('actores'), list)
                    else [x.strip() for x in texto('actores').split(',') if x.strip()])
    # el glosario (decisión 423): los términos importantes del gráfico, con qué es cada uno en una línea
    m['glosario'] = [tuple(x.strip() for x in e['texto'].partition('|')[::2]) for e in d['glosario']] if isinstance(d.get('glosario'), list) else []
    m['interconexiones_clave'] = ([[x.strip() for x in e['texto'].split('>')] for e in d['interconexiones-clave']]
                                  if isinstance(d.get('interconexiones-clave'), list) else [])
    ops = [x.strip() for x in d.get('opciones', '').split(',') if x.strip()]
    m['completo'] = 'completo' in ops        # el presupuesto, solo informativo: el diagrama tiene que ser completo
    # las marcas de colocación son obsoletas (decisiones 428 y 429): la colocación es del generador; se ignoran con aviso
    m['obsoletas'] = []
    m['una_columna'] = False
    if 'una-columna' in ops:
        m['obsoletas'].append('«opciones: una-columna»')
    m['abiertos'] = 'abiertos' in ops        # los bloques empiezan abiertos (por defecto, cerrados: decisión 415)
    for o in [x for x in ops if x not in ('completo', 'una-columna', 'abiertos')]:
        if '=' in o:
            k, v = [y.strip() for y in o.split('=', 1)]
            if k == 'orientacion':
                if v not in SELECTORES['orientacion']:
                    raise Error(f'«{k}={v}» no vale; valores: {", ".join(SELECTORES[k])}')
                if v != 'auto':
                    m['obsoletas'].append(f'«orientacion={v}»')
                continue
            m['opciones'][k] = v
        else:
            no = o.startswith('sin ')
            k = o[4:] if no else o
            if k in SELECTORES:  # «antetitulo» o «sin ayuda»: el primer valor que se ve, o el oculto
                m['opciones'][k] = SELECTORES[k][-1] if no else next(x for x in SELECTORES[k] if x not in ('oculto', 'oculta', 'auto'))
            else:
                m['opciones'][k] = not no
    for k, v in m['opciones'].items():
        if k not in POR_DEFECTO:
            raise Error(f'opción «{k}» desconocida; opciones: {", ".join(POR_DEFECTO)}')
        if k in SELECTORES and v not in SELECTORES[k]:
            raise Error(f'«{k}={v}» no vale; valores: {", ".join(SELECTORES[k])}')
    for e in d.get('nodos', d.get('actores', [])):
        mm = re.match(r'([\w-]+):\s*(.*)$', e['texto'])
        if not mm:
            raise Error(f'línea {e["n"]}: nodo sin id («id: Nombre | detalle | clases»)')
        nid, resto = mm.groups()
        f = campos(resto)
        nodo = {'id': nid, 'nombre': f[0], 'sub': '', 'clases': set(), 'chip': ''}
        # las clases, separadas por «|» o por espacios («externo lado»); un campo con algo que no es clase, el detalle
        sep = []
        for x in f[1:]:
            ps = x.split()
            sep += ps if len(ps) > 1 and all(p in CLASES_NODO or p.startswith('chip=') for p in ps) else [x]
        for x in sep:
            if x.startswith('chip='):
                nodo['chip'] = x[5:]
            elif x in CLASES_NODO:
                nodo['clases'].add(x)
            elif x and not nodo['sub']:
                nodo['sub'] = x
            elif x:
                raise Error(f'línea {e["n"]}: «{x}» no es una clase de nodo ({", ".join(sorted(CLASES_NODO))})')
        if nid == m['foco']:
            nodo['clases'].add('foco')
        m['nodos'][nid] = nodo
        m['orden'].append(nid)
    for nid, nodo in m['nodos'].items():
        for x in sorted(nodo['clases'] & COLOCACION):
            m['obsoletas'].append(f'«{x}» en «{nid}»')
        nodo['clases'] -= COLOCACION
    # Sin corchetes (decisión 420): lo que actúa sobre varias cajas a la vez apunta a la zona que las lleva.
    if d.get('corchetes'):
        raise Error('«corchetes:» ya no existe: usa una zona (las cajas sobre las que actúa, en una carpeta) y apunta la '
                    'flecha a la zona («acc > id_de_la_zona»)')
    m['corchetes'] = {}
    sin_nodo = []
    for e in d.get('flechas', d.get('mensajes', [])):
        # «de > a: ETIQUETA | marcas», o sin etiqueta, «de > a | marcas»; las marcas, separadas por «|» o por espacios
        mm = re.match(r'([\w-]+)\s*>\s*([\w-]+)\s*(?::\s*(.*)|(\|.*))?$', e['texto'])
        if not mm:
            raise Error(f'línea {e["n"]}: flecha mal escrita («de > a: ETIQUETA | color | claude» o «de > a | marcas»)')
        de, a, resto, marcas = mm.groups()
        f = campos(resto or marcas or '')
        f = f[:1] + [p for x in f[1:] for p in x.split()]
        fl = {'de': de, 'a': a, 'etiqueta': f[0] if f else '', 'clases': set(x for x in f[1:] if x and '=' not in x),
              'estado': next((x[7:] for x in f[1:] if x.startswith('estado=')), ''),
              'cauce': next((x[6:].replace('_', ' ') for x in f[1:] if x.startswith('cauce=')), '')}
        # Marcas genéricas: color de la etiqueta (color=X o X), de la línea (linea=X), cursiva, discontinua y vuelta
        # (discontinua y, entre vecinas hacia atrás, por encima). «claude» es un atajo de estilo: cursiva y vuelta. «principal»: línea en acento.
        for x in f[1:]:
            k, _, v = x.partition('=')
            if k in ('color', 'linea'):
                if v not in COLORES:
                    raise Error(f'línea {e["n"]}: color «{v}» desconocido; colores: {", ".join(COLORES)}')
                fl[k] = v
        fl['color'] = fl.get('color') or next((x for x in fl['clases'] if x in COLORES), '')
        if fl['clases'] & {'principal', 'flujo'}:
            fl.setdefault('linea', 'acento')
        if 'claude' in fl['clases']:
            fl['clases'] |= {'cursiva', 'vuelta'}
        for x in (de, a):
            if x != 'inicio' and x not in m['nodos']:
                sin_nodo.append((x, x == de, e['n']))         # ¿una zona? se mira con las zonas
        m['flechas'].append(fl)
    # Lo de fuera (decisión 447): «exterior:», las entradas («fuera > caja: ETIQUETA | marcas») y las salidas
    # («caja > fuera: ETIQUETA | marcas») del sistema, con un id propio para su punto de fuera (la bolita) y, opcional,
    # quién la origina o la recibe (quien=Nombre_con_guiones_bajos, persona o sistema). Es dato: no se deduce. En un
    # proceso o unos estados se dibuja: una bolita (la interfaz) con su flecha directa a su caja (o desde ella).
    m['exterior'] = []
    for e in d.get('exterior', []):
        mm = re.match(r'([\w-]+)\s*>\s*([\w-]+)\s*(?::\s*(.*)|(\|.*))?$', e['texto'])
        if not mm:
            raise Error(f'línea {e["n"]}: lo de fuera va como «fuera > caja: ETIQUETA | marcas» (una entrada) o '
                        f'«caja > fuera: ETIQUETA | marcas» (una salida)')
        de, a, resto, marcas = mm.groups()
        if (de in m['nodos']) == (a in m['nodos']):
            raise Error(f'línea {e["n"]}: una entrada o una salida une una caja con un punto de fuera (un id nuevo, que no '
                        f'sea caja): «{de} > {a}»')
        f = campos(resto or marcas or '')
        f = f[:1] + [p for x in f[1:] for p in x.split()]
        quien = next((x[6:].replace('_', ' ') for x in f[1:] if x.startswith('quien=')), '')
        es = 'persona' if 'persona' in f[1:] else 'sistema'
        sentido, fuera, caja = ('entrada', de, a) if a in m['nodos'] else ('salida', a, de)
        if fuera == 'inicio' or any(x['id'] == fuera for x in m['exterior']):
            raise Error(f'línea {e["n"]}: «{fuera}» ya es otro punto de fuera: cada entrada o salida, el suyo')
        marcas = [x for x in f[1:] if not x.startswith('quien=')]
        fl = {'de': de, 'a': a, 'etiqueta': f[0] if f else '', 'clases': {x for x in marcas if '=' not in x} - {'persona', 'sistema'},
              'estado': '', 'cauce': '', 'fuera': fuera}
        for x in marcas:
            k, _, v = x.partition('=')
            if k in ('color', 'linea'):
                if v not in COLORES:
                    raise Error(f'línea {e["n"]}: color «{v}» desconocido; colores: {", ".join(COLORES)}')
                fl[k] = v
        fl['color'] = fl.get('color') or next((x for x in fl['clases'] if x in COLORES), '')
        m['exterior'].append({'id': fuera, 'caja': caja, 'sentido': sentido, 'etiqueta': fl['etiqueta'],
                              'quien': quien, 'es': es, 'marcas': marcas, 'flecha': fl})
    if m['exterior'] and m['tipo'] not in ('estados', 'proceso', 'secuencia'):
        m.setdefault('avisos_concretado', []).append(
            f'«exterior:» (decisión 447): {len(m["exterior"])} entradas o salidas de fuera; en este tipo el generador aún no las dibuja')
    # Cauces (cauce=X en las flechas): lo que viaja por cada una (audio, control…). El del flujo, en el color del camino
    # (acento); los demás, en segundo, morado, verde y gris, por orden; la línea que dan los datos manda.
    cauces = list(dict.fromkeys(f['cauce'] for f in m['flechas'] if f['cauce']))
    del_flujo = next((f['cauce'] for f in m['flechas'] if f['cauce'] and 'flujo' in f['clases']), None)
    resto = iter(('segundo', 'morado', 'verde', 'gris'))
    m['cauces'] = [(c, 'acento' if c == del_flujo else next(resto, 'gris')) for c in ([del_flujo] if del_flujo else []) + [c for c in cauces if c != del_flujo]]
    color_cauce = dict(m['cauces'])
    for f in m['flechas']:
        if f['cauce'] and 'linea' not in f:
            f['linea'] = color_cauce[f['cauce']]
    for e in d.get('notas', []):
        cab, _, txt = e['texto'].partition(':')
        m['notas'].append((cab.strip(), txt.strip()))
    # Zonas: una zona puede nombrar otra (por su id): va dentro, como una cabecera sin marco (m['subzonas']); en
    # m['zonas'], las de primer nivel con todos sus nodos, en orden.
    zdat = []
    for e in d.get('zonas', []):
        mm = re.match(r'([\w-]+):\s*(.*)$', e['texto'])
        partes = (mm.group(2) if mm else e['texto']).split('|')
        nombre, ids = partes[0], partes[1] if len(partes) > 1 else ''
        if len(partes) > 2:           # qué hace la carpeta (decisión 440): la enseña cerrada
            m.setdefault('zona_desc', {})[nombre.strip()] = '|'.join(partes[2:]).strip()
        zdat.append((mm.group(1) if mm else None, nombre.strip(), [x.strip() for x in ids.split(',') if x.strip()], e['n']))
    zids = {z[0]: z for z in zdat if z[0] and z[0] not in m['nodos']}
    madre = {}
    for zid, _, ids, n in zdat:
        for x in ids:
            if x in zids:
                if x in madre:
                    raise Error(f'línea {n}: la zona «{x}» va dentro de dos zonas')
                madre[x] = zid

    def nodos_de(z, camino=()):
        zid, _, ids, n = z
        if zid in camino:
            raise Error(f'línea {n}: la zona «{zid}» se contiene a sí misma')
        out = []
        for x in ids:
            if x in zids:
                out += nodos_de(zids[x], camino + (zid,))
            elif x in m['nodos']:
                out.append(x)
            else:
                raise Error(f'línea {n}: la zona nombra «{x}», que no es ningún nodo ni ninguna zona')
        return out
    m['subzonas'], m['zona_ids'] = [], []
    for z in zdat:
        (m['subzonas'] if z[0] in madre else m['zonas']).append((z[1], nodos_de(z)))
        if z[0] not in madre:
            m['zona_ids'].append(z[0])
    # El orden (decisión 428): por las flechas, de las carpetas de primer nivel hacia dentro; cada zona, seguida (una
    # sola carpeta); el orden de los datos solo desempata. m['vuelven']: lo que une una carpeta con otra de antes.
    concretado(m, zdat, zids)
    if m['tipo'] in ('estados', 'proceso'):
        m['orden'], m['vuelven'] = orden_topologico(m, zdat, zids)
    else:                                   # los demás tipos: el orden de los datos, cada zona seguida
        for _, ids in m['subzonas'] + m['zonas']:
            grupo, nuevo = set(ids), []
            for n in m['orden']:
                if n not in grupo:
                    nuevo.append(n)
                elif n not in nuevo:
                    nuevo += [x for x in m['orden'] if x in grupo]
            m['orden'] = nuevo
        m['vuelven'] = []
    m['nodos'] = {n: m['nodos'][n] for n in m['orden']}
    # Una flecha a una zona (decisión 420): actúa sobre todas sus cajas y llega a su carpeta. Por dentro, el destino
    # son los pasos de la zona (sin lo de al lado ni las acciones), seguidos en una columna.
    for x, sale, n in sin_nodo:
        if x not in zids:
            raise Error(f'línea {n}: «{x}» no es ningún nodo ni ninguna zona')
        if sale:
            raise Error(f'línea {n}: una flecha sale de un nodo, no de la zona «{x}»')
        pasos = [i for i in nodos_de(zids[x]) if not m['nodos'][i]['clases'] & (LATERALES | {'accion'})]
        if not pasos:
            raise Error(f'línea {n}: la zona «{x}» no tiene pasos a los que llegar')
        m['corchetes'][x] = (zids[x][1], pasos)
    m['zona_dentro'] = set(madre)
    m['zona_madre'] = dict(madre)
    m['zona_ids_todas'] = [z[0] for z in zdat if z[0]]
    m['zona_nombre'] = {z[0]: z[1] for z in zdat if z[0]}
    # «carriles:», la descripción de lo que pasa entre dos carpetas (decisión 439): «carpeta > carpeta: descripción»,
    # con los ids de dos carpetas de primer nivel (o de un nodo fuera de ellas) entre las que va algún flujo
    lado_de = {zid: f'_b{k}' for k, zid in enumerate(m['zona_ids']) if zid}
    suelto = {n for n in m['nodos'] if not any(n in ids for _, ids in m['zonas'])}
    de_nodo = {n: f'_b{k}' for k, (_, ids) in enumerate(m['zonas']) for n in ids}
    m['carriles'] = {}
    for e in d.get('carriles', []):
        mc = re.match(r'([\w-]+)\s*>\s*([\w-]+)\s*:\s*(.+)$', e['texto'])
        if not mc:
            raise Error(f'línea {e["n"]}: un carril va como «carpeta > carpeta: descripción»')
        a, b, t = mc.groups()
        for x in (a, b):
            if x not in lado_de and x not in suelto:
                raise Error(f'línea {e["n"]}: «{x}» no es una carpeta de primer nivel (ni un nodo fuera de ellas)')
        ka, kb = lado_de.get(a, a), lado_de.get(b, b)
        if not any(de_nodo.get(f['de'], f['de']) == ka and de_nodo.get(f['a'], f['a']) == kb for f in m['flechas']):
            raise Error(f'línea {e["n"]}: de «{a}» a «{b}» no va ningún flujo')
        m['carriles'][(ka, kb)] = t.strip()
    # «anillo: a, b, c» o «columnas: a | b | c» (ids de zonas de primer nivel) fijan la forma de los bloques (decisión 415)
    for clave in ('anillo', 'columnas'):
        if d.get(clave):
            m['obsoletas'].append(f'«{clave}:»')
    for e in d.get('fichas', []):
        fid, _, resumen = e['texto'].partition(':')
        m['fichas'][fid.strip()] = (resumen.strip(), e['lineas'])
    # Recorrido (replay): cada paso, un nodo («id: porqué») o una flecha («de > a: porqué»), en el orden de la historia.
    m['recorrido'] = []
    if not d.get('recorrido'):
        # sin recorrido en los datos, el del concepto que fluye: los nodos de sus flechas «flujo», en orden, con su ficha
        fl = [f for f in m['flechas'] if 'flujo' in f['clases'] and f['de'] != 'inicio']
        if fl:
            orden = [fl[0]['de']]
            for f in fl:
                for x in (f['de'], f['a']):
                    if x not in orden and x in m['nodos']:
                        orden.append(x)
            m['recorrido'] = [{'nodo': n, 'texto': ''} for n in orden]
    for e in d.get('recorrido', []):
        mm = re.match(r'([\w-]+)\s*>\s*([\w-]+)\s*(?::\s*(.*))?$', e['texto'])
        if mm:
            de, a, txt = mm.groups()
            if not any(f['de'] == de and f['a'] == a for f in m['flechas']):
                raise Error(f'línea {e["n"]}: el recorrido nombra la flecha «{de} > {a}», que no está en «flechas:»')
            m['recorrido'].append({'de': de, 'a': a, 'texto': (txt or '').strip()})
            continue
        mm = re.match(r'([\w-]+)\s*(?::\s*(.*))?$', e['texto'])
        if not mm or mm.group(1) not in m['nodos']:
            raise Error(f'línea {e["n"]}: el recorrido nombra «{e["texto"]}», que no es ningún nodo ni «de > a»')
        m['recorrido'].append({'nodo': mm.group(1), 'texto': (mm.group(2) or '').strip()})
    # El presupuesto es una recomendación (9 nodos y 12 flechas): por encima, se avisa; con «completo», solo se informa.
    n, f = len(m['nodos']), len(m['flechas'])
    if n > 9 or f > 12:
        if m['completo']:
            print(f'· {n} nodos y {f} flechas (se recomiendan 9 y 12): completo, como piden los datos', file=sys.stderr)
        else:
            print(f'Aviso: {n} nodos y {f} flechas; se recomiendan 9 y 12 como mucho. ¿Dos diagramas (vista general y '
                  'detalle) o el detalle a las fichas? Si tiene que ser completo, «opciones: completo».', file=sys.stderr)
    return m


# ───────────────────────── geometría ─────────────────────────

class R:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

    @property
    def r(self):
        return self.x + self.w

    @property
    def b(self):
        return self.y + self.h

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def mas(self, m):
        return R(self.x - m, self.y - m, self.w + 2 * m, self.h + 2 * m)

    def corta(self, o):
        return min(self.r, o.r) > max(self.x, o.x) and min(self.b, o.b) > max(self.y, o.y)


def seg_rect(a, b, m=0):
    (x1, y1), (x2, y2) = a, b
    return R(min(x1, x2) - m, min(y1, y2) - m, abs(x2 - x1) + 2 * m, abs(y2 - y1) + 2 * m)


def sitios_etiqueta(puntos, w, h):
    """Los sitios donde puede ir la etiqueta (w × h) de una flecha, de los mejores a los peores: junto a su tramo, del
    origen al destino (la etiqueta cerca de donde sale la flecha: una vuelta larga no la deja en medio del dibujo), cerca
    de la mitad del tramo; al lado en los tramos verticales y encima o debajo en los horizontales."""
    for a, b in zip(puntos, puntos[1:]):
        vertical = a[0] == b[0]
        largo = abs(b[1] - a[1]) if vertical else abs(b[0] - a[0])
        for t_ in (.5, .3, .7, .2, .8, .4, .6, .1, .9, .15, .85, .25, .75, .35, .65, .45, .55):
            px, py = a[0] + (b[0] - a[0]) * t_, a[1] + (b[1] - a[1]) * t_
            if vertical:
                if largo < h + 16:
                    continue
                yield from (R(px + 8, py - h / 2, w, h), R(px - 8 - w, py - h / 2, w, h))
            else:
                x1, x2 = min(a[0], b[0]), max(a[0], b[0])
                if largo >= w + 16:
                    yield from (R(px - w / 2, py - 8 - h, w, h), R(px - w / 2, py + 8, w, h))
                yield from (R(x1 + 8, py + 8, w, h), R(x1 + 8, py - 8 - h, w, h), R(x2 - 8 - w, py + 8, w, h), R(x2 - 8 - w, py - 8 - h, w, h))


def linea_de_zona(m, ids):
    """El color de una zona: el de la línea (el cauce) que más llevan sus flechas de dentro; sin ninguna, ''."""
    ids = set(ids)
    cuenta = {}
    for f in m['flechas']:
        if f['de'] in ids and f['a'] in ids and f.get('linea'):
            cuenta[f['linea']] = cuenta.get(f['linea'], 0) + 1
    return max(cuenta, key=lambda k: (cuenta[k], k == 'acento')) if cuenta else ''


def carpeta_sub(cajas, ids, hc):
    """El marco de la carpeta de una zona de dentro (decisión 420, opción B del propietario): alrededor de sus cajas,
    con el alto de su cabecera arriba para la pestaña; None si dentro cae una caja de fuera (entonces, cabecera)."""
    cs = [cajas[n] for n in ids if n in cajas]
    if not cs:
        return None
    x1, x2, y1, y2 = min(c.x for c in cs), max(c.r for c in cs), min(c.y for c in cs), max(c.b for c in cs)
    r = R(x1 - 6, y1 - hc, x2 - x1 + 12, y2 + 6 - y1 + hc)
    if any(c.corta(r) for n, c in cajas.items() if n not in ids):
        return None
    return r


def carpeta_d(x, y, w, h, tx, wt, T, r=8, derecha=False):
    """La silueta de una carpeta: x, y, w, h la abarcan entera, con la pestaña (de tx a tx + wt, T de alto) arriba y el
    cuerpo debajo. La pestaña acaba en diagonal, como la de una carpeta. Con derecha, una pestaña más ancha que el
    cuerpo empieza en su borde izquierdo y sobresale por la derecha."""
    b, d = y + h, x + w
    if derecha and wt > w - r:
        return (f'M{x:g},{b - r:g} V{y + 4:g} Q{x:g},{y:g} {x + 4:g},{y:g} H{x + wt - 8:g} L{x + wt:g},{y + T:g} H{d:g} '
                f'V{b - r:g} Q{d:g},{b:g} {d - r:g},{b:g} H{x + r:g} Q{x:g},{b:g} {x:g},{b - r:g} Z')
    tx = min(max(tx, x), x + w - r - wt)
    fin = (f'H{d - r:g} Q{d:g},{y + T:g} {d:g},{y + T + r:g} V{b - r:g} Q{d:g},{b:g} {d - r:g},{b:g} '
           f'H{x + r:g} Q{x:g},{b:g} {x:g},{b - r:g} Z')
    pest = f'V{y + 4:g} Q{tx:g},{y:g} {tx + 4:g},{y:g} H{tx + wt - 8:g} L{tx + wt:g},{y + T:g} '
    if tx <= x + 1:
        return f'M{x:g},{b - r:g} ' + pest + fin
    return f'M{x:g},{b - r:g} V{y + T + r:g} Q{x:g},{y + T:g} {x + r:g},{y + T:g} H{tx:g} ' + pest + fin


def codo(puntos, r=8):
    """Camino ortogonal con codos redondeados de radio r."""
    p = puntos
    d = [f'M{p[0][0]:g},{p[0][1]:g}']
    for i in range(1, len(p) - 1):
        (xa, ya), (xb, yb), (xc, yc) = p[i - 1], p[i], p[i + 1]
        s1 = ((xb > xa) - (xb < xa), (yb > ya) - (yb < ya))
        s2 = ((xc > xb) - (xc < xb), (yc > yb) - (yc < yb))
        q = min(r, abs(xb - xa) / 2 + abs(yb - ya) / 2, abs(xc - xb) / 2 + abs(yc - yb) / 2)
        d.append(f'L{xb - s1[0] * q:g},{yb - s1[1] * q:g} Q{xb:g},{yb:g} {xb + s2[0] * q:g},{yb + s2[1] * q:g}')
    d.append(f'L{p[-1][0]:g},{p[-1][1]:g}')
    return ' '.join(d)


# ───────────────────────── lienzo ─────────────────────────

class Lienzo:
    def __init__(self, m, o, cajas='desplegadas', forma='redondeada'):
        self.m, self.o = m, o                      # o: 'v' u 'h'
        self.W = (m.get('_ancho_h') or ANCHO[o]) if o == 'h' else (m.get('_ancho_v') or ANCHO[o])
        # una horizontal más ancha que la figura: con scroll lateral (431); la de arquitectura y piezas, sin scroll hasta
        # ANCHO_H_SIN_SCROLL, que se ve entera en cuanto hay ancho (474)
        self.scroll = o == 'h' and self.W > (ANCHO_H_SIN_SCROLL if m['tipo'] in ('arquitectura', 'piezas') else ANCHO[o])
        e = self.escala = LETRA[o]
        medio = lambda v: round(v * e * 2) / 2
        self.fn, self.fs, self.fe, self.fc, self.fx = medio(12), medio(9), medio(8), medio(12), medio(10)
        self.fz, self.fsz = medio(13), medio(10)
        self.ft = medio(10)                               # el nombre en la pestaña de un bloque cerrado
        self.tope = 0                                     # lo más alto que se dibuja (la pestaña de un bloque cerrado)
        self.pestanas = {}
        self.dentro_pend = []                                # de cada bloque cerrado, su pestaña: x0, x1 y alto
        self.dentro_alt = {}
        self.color_zona = {nombre: linea_de_zona(m, ids) for nombre, ids in m.get('zonas', []) + m.get('subzonas', [])}         # el nombre de una zona (el título de su bloque) y la cabecera de una zona de dentro
        self.pn, self.ps = round(15 * e), round(13 * e)   # de la línea del nombre a la del detalle, y entre detalles
        self.pnn = round(self.fn * 1.35 * 2) / 2     # entre las dos líneas de un nombre partido (sin que se pisen)
        self.partir_nombres = False                # solo la vertical de arquitectura y piezas, que les deja el alto
        self.variante = (cajas, forma)
        self.plegadas, self.croqueta = cajas == 'plegadas', forma == 'croqueta'
        # Cajas de diagram-design: 48 de alto mínimo (plegada, solo el nombre), 56 con una línea de detalle; con chips de
        # tipo, 16 más arriba para el chip, como sus cajas de 72.
        self.chips = any(n['chip'] for n in m['nodos'].values())
        extra = 16 if self.chips else 0
        # Plegada, compacta: 40 de alto, solo el nombre (el ritmo del original, 42); con chips, 48 más su sitio, para que
        # el circulito de plegar, junto al chip, no tape el centro de la caja. Desplegada, 56 con su detalle.
        self.alto0, self.alto1 = round(((48 if extra else 40) + extra) * e), round((56 + extra) * e)
        self.alto = self.alto0 if self.plegadas else self.alto1
        self.pad = 44 if self.croqueta else 32     # la croqueta, con los extremos redondos, pide más ancho
        sufijo = ('-p' if self.plegadas else '') + ('-c' if self.croqueta else '')
        self.pref = f'{m["id"]}-{o}{sufijo}'
        self.fondo, self.flechas, self.etiquetas, self.nodos = [], [], [], []
        # El plano (decisión 428): cada zona, nodo y flecha de lo concretado, una vez; las maquetaciones lo rellenan y
        # svg() lo emite en el orden de lo concretado (las zonas de fuera adentro, los nodos, las flechas)
        self.plano = {}
        self.zid_de = {v: k for k, v in m.get('zona_nombre', {}).items()}
        self.capa_zonas, self.nodos_de = {}, {}
        self.marcos = {}                           # el marco de cada carpeta dibujada, por su id (para verificar)
        self.plegar = []                           # el circulito de cada caja que se pliega sola
        self.tapas = []                            # la tapa de cada zona, para plegarla en su sitio
        self.nombres_zona = []                     # el nombre de cada zona, que se pone al final (acabar)
        self.zonas_rc = []                         # el marco de cada zona (para medir los requiebros)
        self.nuevos = {k for k, n in m['nodos'].items() if 'nuevo' in n['clases']}
        self.cajas = {}                            # id → R
        self.radio = {}                            # id → radio de sus esquinas (para que las flechas toquen el borde)
        self.obst, self.segs = [], []              # obstáculos para las etiquetas
        self.caminos, self.rotulos = [], []        # cada flecha con sus puntos y cada etiqueta con su sitio (medidas)
        self.H = 0
        self.hueco = True                          # las notas pueden ir en el hueco libre de la horizontal
        self.notas_dentro = False

    def poner(self, clase, clave, valor, nombre=None):
        """Rellena el plano: cada elemento, una vez; dos veces, o lo que no es de lo concretado, es un fallo de la skill."""
        if (clase, clave) in self.plano:
            raise Error(f'fallo de la skill: {clase} «{nombre or clave}» se dibuja dos veces (cada elemento, una vez: decisión 428)')
        if clase == 'nodo' and clave not in self.m['nodos']:
            raise Error(f'fallo de la skill: se dibuja «{clave}», que no es ningún nodo de los datos')
        self.plano[(clase, clave)] = valor

    def zid(self, nombre):
        return self.zid_de.get(nombre, nombre)

    # nodos
    def nodo(self, nid, rc):
        n = self.m['nodos'][nid]
        self.poner('nodo', nid, rc)
        self.cajas[nid] = rc
        self.obst.append(rc)
        if 'fuera' in n['clases']:    # lo de fuera (447): una bolita sólida, la interfaz, y quién está detrás; si es
            # una persona, su icono en lugar de la bolita (450)
            self.radio[nid] = rc.w / 2
            cx, cy, r = rc.cx, rc.cy, rc.w / 2 - 1
            o = [f'<g data-fuera="{nid}" class="d-fuera{" d-persona" if "persona" in n["clases"] else ""}">']
            if 'persona' in n['clases']:  # cabeza y hombros, en el sitio de la bolita
                o.append(f'<g class="d-icono-persona"><circle cx="{cx:g}" cy="{rc.y + 4:g}" r="4"/>'
                         f'<path d="M{rc.x:g},{rc.b + 1:g} q0,-7.5 {rc.w / 2:g},-7.5 q{rc.w / 2:g},0 {rc.w / 2:g},7.5 z"/></g>')
            else:
                o.append(f'<circle class="d-bola" cx="{cx:g}" cy="{cy:g}" r="{r:g}"/>')
            if n['nombre']:
                fz, persona = self.fe + 1, False
                lin, wt = self.nombre_fuera(n)
                paso, ht = round(fz * 1.3), round(fz * 1.3) * (len(lin) - 1) + fz
                if n.get('lado_nombre') == 'a':   # encima, desde su borde izquierdo (451, en vertical)
                    x, y = rc.x, rc.y - 4 - ht
                elif n.get('lado_nombre') == 'ai':  # encima, hasta su borde derecho (463: a la izquierda de su caja)
                    x, y = rc.r - wt, rc.y - 4 - ht
                elif self.o == 'v' and n.get('lado_nombre') != 'd':   # a su izquierda (su flecha sale por la derecha)
                    x, y = rc.x - 8 - wt, cy - ht / 2 - 2
                else:                     # a su derecha (451: en vertical, las salidas; en horizontal, todas)
                    x, y = rc.r + 8, cy - ht / 2 - 2
                if persona:               # el icono de persona: cabeza y hombros
                    o.append(f'<g class="d-icono-persona"><circle cx="{x + 5:g}" cy="{y + 3.5:g}" r="3"/>'
                             f'<path d="M{x:g},{y + fz + 2:g} q0,-6.5 5,-6.5 q5,0 5,6.5 z"/></g>')
                for i, t in enumerate(lin):
                    o.append(f'<text class="d-fuera-n" x="{x + (14 if persona else 0):g}" y="{y + fz * .86 + paso * i:.1f}" '
                             f'font-size="{fz}">{escape(t)}</text>')
                self.obst.append(R(x - 2, y - 2, wt + 4, ht + 6))
            self.nodos_de[nid] = ''.join(o) + '</g>'
            return
        if 'final' in n['clases']:
            cx, cy = rc.cx, rc.y + 10
            o = [f'<g data-nodo="{nid}" class="d-nodo d-final"><rect class="d-caja d-toque" x="{rc.x:g}" y="{rc.y:g}" width="{rc.w:g}" height="{rc.h:g}"/>'
                 f'<circle class="d-fin-a" cx="{cx:g}" cy="{cy:g}" r="8"/><circle class="d-fin" cx="{cx:g}" cy="{cy:g}" r="4"/>']
            for i, t in enumerate(self.partir(n['nombre'], rc.w, self.fc, K_CURSIVA)):
                o.append(f'<text class="d-cl" x="{cx:g}" y="{cy + 12 + self.fc + round(self.fc * 1.4) * i:g}" font-size="{self.fc}" text-anchor="middle">{escape(t)}</text>')
            self.nodos_de[nid] = ''.join(o) + '</g>'
            return
        if 'bloque' in n['clases']:
            self.bloque(nid, n, rc)
            return
        clases = ' '.join(sorted(n['clases'] & {'foco', 'salida', 'externo', 'fin', 'dec', 'accion', 'previsto', 'nuevo'}))
        if 'dec' in n['clases']:
            forma = (f'<polygon class="d-caja" points="{rc.x:g},{rc.cy:g} {rc.x + 18:g},{rc.y:g} {rc.r - 18:g},{rc.y:g} '
                     f'{rc.r:g},{rc.cy:g} {rc.r - 18:g},{rc.b:g} {rc.x + 18:g},{rc.b:g}"/>')
        else:
            rx = min(rc.h, rc.w) / 2 if self.croqueta or 'accion' in n['clases'] else 6   # la acción, en píldora
            self.radio[nid] = rx
            forma = f'<rect class="d-caja" x="{rc.x:g}" y="{rc.y:g}" width="{rc.w:g}" height="{rc.h:g}" rx="{rx:g}"/>'
        margen = 16 + (12 if self.croqueta else 0)
        # el chip de tipo, dentro de la caja arriba a la izquierda (7 en mono, como diagram-design): x, y, ancho, alto
        fch = round(7 * self.escala * 2) / 2
        chip = (rc.x + 8 + (self.radio.get(nid, 6) - 6) * .45, rc.y + 8, ancho_texto(n['chip'], fch, K_MONO + .1) + 12, fch + 8) if n['chip'] else None
        # el nombre, en una línea; si no cabe (solo en la vertical de arquitectura y piezas, que lo prevé), en dos
        nombres = [n['nombre']] if ancho_texto(n['nombre'], self.fn, K_NEGRITA) <= rc.w - margen else None
        if nombres is None:
            try:
                if not self.partir_nombres:
                    raise Error('')
                nombres = self.partir(n['nombre'], rc.w - margen, self.fn, K_NEGRITA)
            except Error:
                raise Error(f'el nombre «{n["nombre"]}» no cabe en su caja: acórtalo')
        extra = self.pnn * (len(nombres) - 1)
        # El detalle va siempre en el marcado: en las plegadas, oculto, para que una caja se despliegue sola en su sitio.
        subs = self.partir(n['sub'], rc.w - margen - 8, self.fs, K_MONO) if n['sub'] else []
        alto = self.fn + extra + (self.pn + self.ps * (len(subs) - 1) if subs and not self.plegadas else 0)
        y = rc.cy - alto / 2 + self.fn * .8
        if subs and 'dec' not in n['clases']:
            hd = rc.h if not self.plegadas else self.alto1 + extra + self.ps * (len(subs) - 1)
            hp = self.alto0 + extra if not self.plegadas else rc.h
            pnn = f' data-pnn="{self.pnn:g}"' if extra else ''
            forma = forma.replace('<rect class="d-caja" ', f'<rect class="d-caja" data-hd="{hd:g}" data-hp="{hp:g}" data-pn="{self.pn}" data-ps="{self.ps}"{pnn} ', 1)
            k = 11 + (self.radio.get(nid, 6) - 6) * .2          # en la croqueta, un poco más adentro de la curva
            px, py = rc.x + k, rc.y + k
            # con el chip a la vista, a su derecha (CSS lo mueve con translate; sin chip, en la esquina)
            mov = f' style="--dx:{chip[0] + chip[2] + 10 - px:.1f}px; --dy:{chip[1] + chip[3] / 2 - py:.1f}px"' if n['chip'] else ''
            self.plegar.append(f'<g class="d-plegar" data-plegar="{nid}"{mov}><circle class="d-plegar-t" cx="{px:g}" cy="{py:g}" r="15"/>'
                               f'<circle class="d-plegar-p" cx="{px:g}" cy="{py:g}" r="3.5"/></g>')
        sub = next((k for k, (_, ids) in enumerate(self.m.get('subzonas', [])) if nid in ids), None)
        sub = f' data-sub="{sub}"' if sub is not None else ''          # la zona de dentro (cuenta para los requiebros)
        o = [f'<g data-nodo="{nid}"{sub} class="d-nodo {clases}{" d-con-chip" if n["chip"] else ""}">{forma}']
        if n['chip']:
            o.append(f'<g class="d-chip-g"><rect class="d-chip-c" x="{chip[0]:g}" y="{chip[1]:g}" width="{chip[2]:.1f}" height="{chip[3]:g}" rx="2"/>'
                     f'<text class="d-chip" x="{chip[0] + 6:g}" y="{chip[1] + chip[3] / 2 + fch * .36:.1f}" font-size="{fch}">{escape(n["chip"])}</text></g>')
        for i, t in enumerate(nombres):
            o.append(f'<text class="d-nn" x="{rc.cx:g}" y="{y + self.pnn * i:.1f}" font-size="{self.fn}" text-anchor="middle">{escape(t)}</text>')
        for i, s in enumerate(subs):
            oculto = ' d-plegado' if self.plegadas else ''
            o.append(f'<text class="d-sb{oculto}" x="{rc.cx:g}" y="{y + extra + self.pn + self.ps * i:.1f}" font-size="{self.fs}" text-anchor="middle">{escape(s)}</text>')
        if 'fin' in n['clases']:
            o.append(f'<circle class="d-fin-a" cx="{rc.r - 14:g}" cy="{rc.y + 14:g}" r="6"/><circle class="d-fin" cx="{rc.r - 14:g}" cy="{rc.y + 14:g}" r="3"/>')
        self.nodos_de[nid] = ''.join(o) + '</g>'

    def tab_bloque(self, nombre):
        """Ancho y alto de la pestaña de un bloque cerrado."""
        return ancho_texto(nombre, self.ft, K_MONO) + len(nombre) * self.ft * .06 + 20, self.ft + 9

    def bloque(self, nid, n, rc):
        """Un bloque cerrado (decisión 415): una carpeta, la misma que su zona abierta, con su nombre en la pestaña (la
        letra del título de la zona) y, en el cuerpo, cuántos pasos tiene y ▸; con el fondo suave del color de su cauce.
        rc la abarca entera, pestaña incluida (las maquetaciones le dan el alto de la pestaña de más); si no lo trae, la
        pestaña va encima. Las flechas tocan el cuerpo, o la pestaña si llegan por encima de ella (contacto)."""
        self.radio[nid] = 6
        wt, T = self.tab_bloque(n['nombre'])
        if rc.h < self.alto + T - 1:          # sin el alto de la pestaña: encima de la caja
            self.cajas[nid] = rc = R(rc.x, rc.y - T, rc.w, rc.h + T)
            self.tope = min(self.tope, rc.y - 4)
        # una pestaña más ancha que su carpeta que saldría del dibujo por la izquierda: sobresale por la derecha
        d = carpeta_d(rc.x, rc.y, rc.w, rc.h, rc.x, wt, T, 6, derecha=rc.r - 6 - wt < 4 and rc.x + wt <= self.W - 4)
        self.pestanas[nid] = (rc.x, rc.x + wt, T)
        tinte = f' d-tinte-{n["linea"]}' if n.get('linea') else ''
        cy = rc.y + T + (rc.h - T) / 2
        lineas = lineas_bloque(n['sub'], rc.w - 24, self.fn)        # su descripción, en varias líneas si no cabe en una
        paso = round(self.fn * 1.35)
        o = [f'<g data-nodo="{nid}" class="d-nodo bloque">',
             f'<path class="d-carpeta-base" d="{d}"/><path class="d-carpeta{tinte}" d="{d}"/><path class="d-caja d-toque" d="{d}"/>',
             f'<text class="d-bloque-n" x="{rc.x + 10:g}" y="{rc.y + T / 2 + self.ft * .36:.1f}" font-size="{self.ft}">{escape(n["nombre"])}</text>']
        for i, t in enumerate(lineas):
            o.append(f'<text class="d-bloque-s" x="{rc.cx:g}" y="{cy + self.fn * .36 + paso * (i - (len(lineas) - 1) / 2):.1f}" '
                     f'font-size="{self.fn}" text-anchor="middle">{escape(t)}</text>')
        self.nodos_de[nid] = ''.join(o) + '</g>'

    def nombre_fuera(self, n):
        """Quién está detrás de un punto de fuera (447): sus líneas (dos como mucho) y su ancho, con el icono."""
        fz, ic = self.fe + 1, 0
        lin = self.partir(n['nombre'], 96, fz, K_MONO) or [n['nombre']]
        return lin, max(ancho_texto(t, fz, K_MONO) for t in lin) + ic

    def partir(self, t, w, fs, k=K_SANS):
        """Parte un texto en líneas que quepan en w; dos como mucho."""
        if ancho_texto(t, fs, k) <= w:
            return [t]
        pal = t.split()
        if len(pal) == 1 and '/' in t:     # una ruta sin espacios: se parte tras una barra
            pal = re.findall(r'[^/]*/|[^/]+$', t)
            cortes = [(''.join(pal[:i]), ''.join(pal[i:])) for i in range(1, len(pal))]
        else:
            cortes = [(' '.join(pal[:i]), ' '.join(pal[i:])) for i in range(1, len(pal))]
        cortes = [c for c in cortes if all(ancho_texto(x, fs, k) <= w for x in c)]
        # el corte más equilibrado, sin empezar la segunda línea por un separador («·», «/», «→»)
        lineas = list(min(cortes, key=lambda c: (c[1][:1] in '·/→|-', abs(len(c[0]) - len(c[1]))))) if cortes else []
        if not lineas:
            raise Error(f'«{t}» no cabe en {w:.0f} de ancho: acórtalo')
        return lineas

    def medida_nodo(self, nid, minimo=0, sub=True):
        n = self.m['nodos'][nid]
        if 'bloque' in n['clases']:
            return max(minimo, 2 * self.tab_bloque(n['nombre'])[0] + 8, ancho_texto(n['sub'], self.fn, K_SANS) + self.pad)
        fin = 24 if 'fin' in n['clases'] else 0      # sitio para la marca de fin, arriba a la derecha
        return max(minimo, ancho_texto(n['nombre'], self.fn, K_NEGRITA) + self.pad + fin,
                   ancho_texto(n['sub'], self.fs, K_MONO) + self.pad if n['sub'] and sub else 0)

    def lineas_sub(self, nid, w):
        n = self.m['nodos'][nid]
        return len(self.partir(n['sub'], w - self.pad + 8, self.fs, K_MONO)) if n['sub'] else 1

    def contacto(self, nid, p, q, hueco):
        """El extremo p de una flecha (en el borde de la caja nid, o a «hueco» de él), corrido hasta el borde de verdad
        si cae en una esquina redondeada: así toca también la croqueta. q es el punto vecino del camino."""
        c, r = self.cajas.get(nid), self.radio.get(nid, 0)
        x, y = p
        if nid in self.pestanas and q[0] == x and q[1] < y and abs(y - (c.y - hueco)) <= 1:
            x0, x1, T = self.pestanas[nid]
            if not x0 <= x <= x1:          # por arriba de un bloque cerrado, fuera de su pestaña: hasta su cuerpo
                return (x, c.y + T - hueco)
            if x > x1 - 8:                 # por la diagonal de la pestaña: hasta ella
                return (x, c.y + T * (x - (x1 - 8)) / 8 - hueco)
        if nid in self.pestanas and q[0] == x and q[1] < y:
            x0, x1, T = self.pestanas[nid]
            if x0 <= x <= x1 and abs(y - (c.y + T - hueco)) <= 1:
                # llega al cuerpo por donde está la pestaña: se queda en la pestaña (o en su diagonal)
                return (x, c.y + (T * (x - (x1 - 8)) / 8 if x > x1 - 8 else 0) - hueco)
        if c and 'dec' in self.m['nodos'].get(nid, {}).get('clases', ()) and q[1] == y and q[0] != x:
            # el hexágono de la decisión: por un lado, hasta su lado inclinado
            k = 18 * min(1, abs(y - c.cy) / (c.h / 2))
            if q[0] < x and abs(x - (c.x - hueco)) <= 1:
                return (c.x + k - hueco, y)
            if q[0] > x and abs(x - (c.r + hueco)) <= 1:
                return (c.r - k + hueco, y)
            return p
        if not c or r <= 0:
            return p

        def dentro(v, a, b):            # cuánto se mete el borde redondeado en la posición v de un lado de a a b
            d = (a + r - v) if v < a + r else (v - (b - r)) if v > b - r else 0
            d = min(max(d, 0), r)
            return r - (r * r - d * d) ** .5

        if q[0] == x and q[1] != y:     # tramo vertical: entra por arriba o por abajo
            if q[1] < y and abs(y - (c.y - hueco)) <= 1:
                return (x, c.y + dentro(x, c.x, c.r) - hueco)
            if q[1] > y and abs(y - (c.b + hueco)) <= 1:
                return (x, c.b - dentro(x, c.x, c.r) + hueco)
        elif q[1] == y:                 # tramo horizontal: por la izquierda o por la derecha
            if q[0] < x and abs(x - (c.x - hueco)) <= 1:
                return (c.x + dentro(y, c.y, c.b) - hueco, y)
            if q[0] > x and abs(x - (c.r + hueco)) <= 1:
                return (c.r - dentro(y, c.y, c.b) + hueco, y)
        return p

    # flechas
    def apartar(self, fl, pts):
        """Dos flechas nunca comparten tramo: el de esta que va por la misma recta que uno de otra ya dibujada, un poco
        a un lado (sin salirse del lado de su caja, sin pisar otra caja ni otro tramo). Si no se puede, como estaba."""
        def tramos(q):
            return [(i, a, b) for i, (a, b) in enumerate(zip(q, q[1:])) if abs(a[0] - b[0]) < 1 or abs(a[1] - b[1]) < 1]

        def comun(a, b, otros, tol=2):
            v = abs(a[0] - b[0]) < 1
            k, j = (0, 1) if v else (1, 0)
            lo, hi = sorted((a[j], b[j]))
            for c, d in otros:
                if (abs(c[0] - d[0]) < 1) != v or abs(c[k] - a[k]) >= tol:
                    continue
                if min(hi, max(c[j], d[j])) - max(lo, min(c[j], d[j])) > 2:
                    return True
            return False

        def en_borde(n, q, v):            # ¿el extremo q, movido a lo largo, sigue en el lado de su caja n?
            r = self.cajas.get(n)
            if r is None:
                return n == 'inicio'
            if r.w <= 16 and r.h <= 16:   # (una bolita de fuera: no se mueve)
                return False
            return r.x + 6 <= q[0] <= r.r - 6 if v else r.y + 6 <= q[1] <= r.b - 6

        otros = [(a, b) for _, q in self.caminos for a, b in zip(q, q[1:])]
        if not otros or len(pts) < 2:
            return pts
        for _ in range(len(pts) + 2):
            mal = next(((i, a, b) for i, a, b in tramos(pts) if comun(a, b, otros)), None)
            if mal is None:
                return pts
            i, a, b = mal
            v = abs(a[0] - b[0]) < 1
            hecho = None
            for d in (8, -8, 14, -14, 20, -20):
                q = list(pts)
                mueve = lambda t: (t[0] + d, t[1]) if v else (t[0], t[1] + d)
                q[i], q[i + 1] = mueve(q[i]), mueve(q[i + 1])
                if i == 0 and not en_borde(fl['de'], q[0], v):
                    continue
                if i + 1 == len(q) - 1 and not en_borde(fl['a'], q[-1], v):
                    continue
                if min(min(x for x, _ in q), min(y for _, y in q)) < 0:
                    continue
                nuevos = [(q[j], q[j + 1]) for j in (i - 1, i, i + 1) if 0 <= j < len(q) - 1]
                if any(comun(c, e, otros, 4) for c, e in nuevos):
                    continue
                if any(seg_rect(c, e, 1).corta(R(r.x + 2, r.y + 2, r.w - 4, r.h - 4)) for c, e in nuevos
                       for n, r in self.cajas.items() if n not in (fl['de'], fl['a']) and r.w > 16 and not n.startswith('_b')):
                    continue
                hecho = q
                break
            if hecho is None:
                return pts
            pts = hecho
        return pts

    def flecha(self, fl, puntos, etiqueta=True):
        self.poner('flecha', id(fl), fl, f'{fl["de"]} > {fl["a"]}')
        clases = ['d-fl']
        if fl.get('linea'):
            clases.append(f'd-l-{fl["linea"]}')
        if fl['clases'] & {'discontinua', 'previsto', 'vuelta'}:
            clases.append('d-discontinua')
        if fl['clases'] & {'vuelta', 'claude'}:
            clases.append('d-vuelta')
        if 'principal' in fl['clases']:
            clases.append('d-principal')
        if 'flujo' in fl['clases']:      # lleva el concepto que fluye: la principal, con su trazo
            clases.append('d-principal d-flujo')
        if 'nuevo' in fl['clases'] or fl['de'] in self.nuevos or fl['a'] in self.nuevos:
            clases.append('d-nuevo')
        puntos = self.apartar(fl, list(puntos))
        if fl.get('zona_rc'):             # a la carpeta de una zona (a_carpeta): hasta su borde
            puntos = recortar(puntos, fl['zona_rc'])
            fl = dict(fl, a=fl['zona'])
        if fl['de'] != 'inicio':
            puntos[0] = self.contacto(fl['de'], puntos[0], puntos[1], 0)
        puntos[-1] = self.contacto(fl['a'], puntos[-1], puntos[-2], 2)
        punta = '' if 'sin-punta' in fl['clases'] else f' marker-end="url(#{self.pref}-m)"'
        cabeza = ''
        (x1, y1), (x2, y2) = puntos[-2], puntos[-1]
        lg = max(abs(x2 - x1), abs(y2 - y1))
        if fl['de'].startswith('_b') and fl['a'].startswith('_b') and lg >= 18:
            # entre dos bloques cerrados: ancha y rellena; el trazo acaba donde empieza la punta (sin punta, en el borde
            # de la carpeta abierta, donde siguen sus flujos: decisión 444)
            clases = [c for c in clases if c not in ('d-discontinua',)] + ['d-fl-bloque']
            for a, b in zip(puntos, puntos[1:]):
                self.obst.append(seg_rect(a, b, 3))          # con el margen de libre(), la etiqueta, fuera de su cuerpo
            if 'sin-punta' not in fl['clases']:
                ux, uy = (x2 - x1) / lg, (y2 - y1) / lg
                L_ = min(14, lg - 2)
                bx, by = x2 - ux * L_, y2 - uy * L_
                cabeza = (f'<polygon class="d-cabeza d-l-{fl.get("linea") or "gris"}" points="{x2:g},{y2:g} {bx - uy * 11:g},{by + ux * 11:g} '
                          f'{bx + uy * 11:g},{by - ux * 11:g}"/>')
                puntos = puntos[:-1] + [(bx, by)]
            punta = ''
        de = f' data-de="{fl["de"]}" data-a="{fl["a"]}"' if fl['de'] != 'inicio' else ''
        recto = 'M' + ' L'.join(f'{x:g},{y:g}' for x, y in puntos)
        da = f' data-da="{recto}"' if len(puntos) > 2 else ''
        self.flechas.append(f'<path class="{" ".join(clases)}"{de} d="{codo(puntos)}"{da} fill="none"{punta}/>' + cabeza)
        for a, b in zip(puntos, puntos[1:]):
            self.segs.append((a, b))
        self.caminos.append((fl, puntos))
        if etiqueta and fl['etiqueta']:
            self.pendientes.append((fl, puntos))

    def etiqueta(self, fl, puntos):
        t = fl['etiqueta']
        claude = 'cursiva' in fl['clases']
        w, h = self.ancho_etq(fl), self.fe + 8
        for c in sitios_etiqueta(puntos, w, h):
            if self.libre(c):
                self.pon_etiqueta(fl, t, c, claude)
                return
        # sin sitio junto a un tramo: el hueco libre más cercano a la flecha, a 76 como mucho (las medidas lo dan como
        # etiqueta lejos); solo si no hay ninguno, el aviso de que no cabe
        cerca = []
        for a, b in zip(puntos, puntos[1:]):
            n = max(1, int((abs(b[0] - a[0]) + abs(b[1] - a[1])) // 8))
            for i in range(n + 1):
                px, py = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                for d in range(12, 80, 4):
                    cerca += [(d, R(px + d, py - h / 2, w, h)), (d, R(px - d - w, py - h / 2, w, h)),
                              (d, R(px - w / 2, py + d, w, h)), (d, R(px - w / 2, py - d - h, w, h))]
        c = next((c for _, c in sorted(cerca, key=lambda x: x[0]) if self.libre(c)), None)
        if c:
            self.pon_etiqueta(fl, t, c, claude)
            return
        raise Error(f'fallo de la skill: no hay sitio para la etiqueta «{t}» ({fl["de"]} > {fl["a"]}) en la '
                    f'{"vertical" if self.o == "v" else "horizontal"}')

    def ancho_etq(self, fl):
        """Ancho de la máscara de una etiqueta: mono de 8, o la de Claude (la cursiva es más estrecha: con la medida de la
        recta cabe también sin ella)."""
        if not fl['etiqueta']:
            return 0
        claude = 'cursiva' in fl['clases']
        return ancho_texto(fl['etiqueta'], self.fc if claude else self.fe, K_SANS if claude else K_MONO) + 8

    def libre(self, c):
        if c.x < 4 or c.r > self.W - 4 or c.y < 4 or c.b > self.H - 4:
            return False
        if any(c.corta(o.mas(4)) for o in self.obst):
            return False
        return not any(c.corta(seg_rect(a, b, 5.5)) for a, b in self.segs)

    def pon_etiqueta(self, fl, t, c, claude):
        self.obst.append(c.mas(6))    # dos etiquetas, bien separadas: que no se lean como una
        self.rotulos.append((fl, c))
        color = color_boton(self.m, fl, t)
        cl = ('d-cl' if claude else 'd-etiqueta') + (f' d-b-{color}' if color else '')
        de = f' data-de="{fl["de"]}" data-a="{fl["a"]}"' if fl['de'] != 'inicio' else ''
        self.etiquetas.append(f'<g class="d-et"{de}><rect class="d-mascara" x="{c.x:g}" y="{c.y:g}" width="{c.w:g}" height="{c.h:g}" rx="2"/>'
                              f'<text class="{cl}" x="{c.x + 4:g}" y="{c.cy + (self.fc if claude else self.fe) * .36:.1f}" font-size="{self.fc if claude else self.fe}">{escape(t)}</text></g>')

    def notas(self, y, x=None, w=None):
        """Las notas «desde varios estados». Debajo del dibujo van en su propio svg (notas_svg, en figura): aquí solo se
        deja el margen. Con x y w, en el hueco libre del dibujo, en sus tres tamaños. Devuelve dónde acaban (el amplio)."""
        if x is None or not self.m['notas']:
            return y - 16
        grupos, altos = notas_svg(self.m, self.o, w, x, y)
        self.fondo += [f'<g class="d-notas-g" data-tam="{t}">{g}</g>' for t, g in grupos.items()]
        self.obst.append(R(x, y, w, altos['amplio']))
        self.notas_dentro = True
        return y + altos['amplio'] + 8

    def carril(self, x, y, w, nombre):
        if self.m['opciones']['carriles']:
            self.fondo.append(f'<g class="d-carril-g"><text class="d-carril d-etiqueta" x="{x:g}" y="{y:g}" font-size="{self.fe}">{escape(nombre)}</text>'
                              f'<line class="d-regla" x1="{x:g}" y1="{y + 6:g}" x2="{x + w:g}" y2="{y + 6:g}"/></g>')
            self.obst.append(R(x, y - self.fe, w, self.fe + 8))

    def zona(self, rc, nombre, derecha=False, x=None):
        # el nombre de la zona, el título de su bloque: más grande y en negrita que las etiquetas, que se vea a 375
        fz = self.fz
        w = ancho_texto(nombre, fz, K_MONO) + 8
        if x is None:
            x = rc.r - 8 - w if derecha else rc.x + 8
        # el nombre se pulsa (30 de alto como poco: 24 px a 375) y pliega la zona en su sitio: una tapa con su nombre
        k = len(self.tapas)
        zid = self.zid(nombre)
        self.poner('zona', zid, rc, nombre)
        self.marcos[zid] = rc
        self.zonas_rc.append(rc)
        self.capa_zonas[zid] = f'<rect class="d-zona" x="{rc.x:g}" y="{rc.y:g}" width="{rc.w:g}" height="{rc.h:g}" rx="8"/>'
        self.fondo.append('')                     # la carpeta y su nombre, en acabar(): la pestaña donde no la cruce una flecha
        self.nombres_zona.append((len(self.fondo) - 1, rc, nombre, x, w, k, zid))
        self.tapas.append(f'<g class="d-tapa" data-zona="{k}"><rect x="{rc.x:g}" y="{rc.y:g}" width="{rc.w:g}" height="{rc.h:g}" rx="8"/>'
                          f'<text class="d-tapa-n" x="{rc.cx:g}" y="{rc.cy + self.fn * .36:.1f}" font-size="{self.fn}" text-anchor="middle">{escape(nombre)}</text></g>')
        for a, b in (((rc.x, rc.y), (rc.r, rc.y)), ((rc.r, rc.y), (rc.r, rc.b)), ((rc.x, rc.b), (rc.r, rc.b)), ((rc.x, rc.y), (rc.x, rc.b))):
            self.segs.append((a, b))

    def carpeta_dentro(self, r, nombre, T, alt=None):
        """La carpeta de una zona de dentro a la que llega una flecha (decisión 420): su nombre en la pestaña, del tamaño
        de su cabecera, y el fondo suave de su cauce. La pestaña, al poner los nombres (donde no la cruce una flecha)."""
        self.poner('zona', self.zid(nombre), r, nombre)
        self.marcos[self.zid(nombre)] = r
        self.fondo.append('')
        self.dentro_pend.append((len(self.fondo) - 1, r, nombre, T))
        self.dentro_alt[len(self.fondo) - 1] = (alt, len(self.segs))   # sin sitio para la pestaña: la cabecera sobre alt
        self.zonas_rc.append(r)
        wt = ancho_texto(nombre, self.fsz, K_MONO) + len(nombre) * self.fsz * .06 + 22
        self.tab_fin = r.x + wt + 10          # una flecha que baja a su primer paso, más allá de la pestaña
        for a, b in (((r.x, r.y + T), (r.r, r.y + T)), ((r.r, r.y + T), (r.r, r.b)), ((r.x, r.b), (r.r, r.b)), ((r.x, r.y), (r.x, r.b))):
            self.segs.append((a, b))

    def svg(self, clase, aria):
        if self.nombres_zona or self.dentro_pend:     # una maquetación que no pasa por acabar()
            self.nombres()
        p = self.pref
        defs = (f'<defs><marker id="{p}-m" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8.4" markerHeight="8.4" markerUnits="userSpaceOnUse" orient="auto-start-reverse">'
                f'<path d="M0,1 L10,5 L0,9 z" class="d-punta d-pl"/><path d="M0,0.5 L10,5 L0,9.5 L0,7.6 L6.2,5 L0,2.4 z" class="d-punta d-pa"/></marker>'
                f'<marker id="{p}-m-on" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8.4" markerHeight="8.4" markerUnits="userSpaceOnUse" orient="auto-start-reverse">'
                f'<path d="M0,1 L10,5 L0,9 z" class="d-punta-on d-pl"/><path d="M0,0.5 L10,5 L0,9.5 L0,7.6 L6.2,5 L0,2.4 z" class="d-punta-on d-pa"/></marker></defs>')
        cuerpo = ''.join(self.emitir_zonas() + self.fondo + self.flechas + self.etiquetas + self.emitir_nodos() + self.nodos
                         + self.plegar + self.tapas)
        alto = self.H
        if self.tope < 0:         # la pestaña de una carpeta cerrada, arriba del todo: todo baja lo que asoma
            cuerpo = f'<g transform="translate(0 {-self.tope:g})">{cuerpo}</g>'
            alto -= self.tope
        ancho = f';width:{self.W}px' if getattr(self, 'scroll', False) else ''
        return (f'<svg class="{clase}" viewBox="0 0 {self.W} {alto:g}" style="--d-fe:{self.fe}px{ancho}" role="img" aria-labelledby="{p}-t {p}-d">'
                f'<title id="{p}-t">{escape(self.m["titulo"] or self.m["tipo"])}</title><desc id="{p}-d">{escape(aria)}</desc>{defs}{cuerpo}</svg>')

    def emitir_zonas(self):
        """Los marcos de las zonas, en el orden de lo concretado: de fuera adentro y, a igualdad, en el de los datos."""
        madre, orden = self.m.get('zona_madre', {}), self.m.get('zona_ids_todas', [])

        def hondo(z):
            k = 0
            while z in madre:
                z, k = madre[z], k + 1
            return k
        zs = sorted(self.capa_zonas, key=lambda z: (hondo(z), orden.index(z) if z in orden else len(orden)))
        return [self.capa_zonas[z] for z in zs]

    def emitir_nodos(self):
        """Las cajas, en el orden de lo concretado."""
        return [self.nodos_de[n] for n in list(self.m['nodos']) + [n for n in self.nodos_de if n not in self.m['nodos']] if n in self.nodos_de]

    def cabecera(self, c, nombre, puesta=False):
        """El nombre de una zona de dentro, sobre su primer nodo, sin pisar el centro (por donde le llega su flecha): a
        la izquierda; si no cabe, acabando antes del centro o empezando después, dentro de su zona y sin pisar cajas."""
        w = ancho_texto(nombre, self.fsz, K_MONO) + 4
        y0 = c.y - 8 - self.fsz
        if not puesta:              # una zona de dentro, como cabecera: también en el plano (con puesta, ya estaba)
            self.poner('zona', self.zid(nombre), R(c.x, y0, w, self.fsz + 4), nombre)
        zona = min((z for z in self.zonas_rc if z.x <= c.cx <= z.r and z.y <= c.cy <= z.b), key=lambda z: z.w * z.h, default=None)

        def vale(x0):
            r = R(x0, y0, w, self.fsz + 4)
            if zona is not None and (x0 < zona.x + 4 or x0 + w > zona.r - 4):
                return False
            return not any(r.corta(o) for o in list(self.cajas.values()) + self.obst)
        x, ancla = c.x + 2, ''
        if w > c.w / 2 - 8:
            if vale(c.cx - 6 - w):
                x, ancla = c.cx - 6, ' text-anchor="end"'
            elif vale(c.cx + 6):
                x = c.cx + 6
        self.fondo.append(f'<text class="d-carril d-etiqueta d-subzona" x="{x:g}" y="{c.y - 8:g}" font-size="{self.fsz}"{ancla}>{escape(nombre)}</text>')
        self.obst.append(R(x - w if ancla else x - 2, y0, w, self.fsz + 4))

    def nombres(self):
        """Los nombres de las zonas, arriba, en el primer sitio de su borde de arriba que no cruce ninguna flecha (a la
        izquierda, si se puede; si no, corrido a la derecha)."""
        tramos = [seg_rect(a, b, 3) for _, p in self.caminos for a, b in zip(p, p[1:])]
        for i, r, nombre, T_ in self.dentro_pend:      # las carpetas de dentro: su pestaña, donde no la cruce una flecha
            puesto = None
            for fz in (self.fsz, self.fe):
                wt = ancho_texto(nombre, fz, K_MONO) + len(nombre) * fz * .06 + 22
                for x_ in range(int(r.x), int(r.r - wt - 8) + 1, 4):
                    if not any(R(x_, r.y, wt, T_ + 2).corta(t) for t in tramos):
                        puesto = (fz, wt, x_)
                        break
                if puesto:
                    break
            alt, k = self.dentro_alt.get(i, (None, 0))
            if puesto is None and alt is not None:     # una zona de dentro sin flechas que le lleguen: su cabecera
                del self.segs[k:k + 4]
                self.zonas_rc.remove(r)
                self.cabecera(alt, nombre, puesta=True)
                continue
            if puesto is None:
                raise Error(f'no hay sitio para la pestaña de «{nombre}» sin que la cruce una flecha: un nombre más corto')
            fz, wt, x = puesto
            linea = self.color_zona.get(nombre, '')
            tinte = f' d-tinte-{linea}' if linea else ''
            self.fondo[i] = (f'<path class="d-carpeta d-carpeta-zona d-carpeta-dentro{tinte}" d="{carpeta_d(r.x, r.y, r.w, r.h, x, wt, T_)}"/>'
                             f'<text class="d-carril d-etiqueta d-zona-n" x="{x + 9:g}" y="{r.y + T_ / 2 + fz * .36:.1f}" font-size="{fz}">{escape(nombre)}</text>')
            self.obst.append(R(x - 4, r.y - 2, wt + 8, T_ + 4))
        self.dentro_pend = []
        self.dentro_alt = {}
        T = 22
        bloque_de = lambda zid: (f' data-bloque="{self.bloque_zona[zid]}"' if zid in getattr(self, 'bloque_zona', {}) else '')
        for i, rc, nombre, x0, _, k, zid in self.nombres_zona:
            puesto = None
            # su tamaño de título; si no hay sitio libre (una zona estrecha que cruzan sus flechas), uno menor
            for fz in (self.fz, round(self.fz * .85 * 2) / 2, self.fe):
                wt = ancho_texto(nombre, fz, K_MONO) + len(nombre) * fz * .06 + 26     # con su espaciado y la diagonal
                if wt > rc.w - 16:
                    continue
                pref = min(max(x0 - 10, rc.x), rc.r - 8 - wt)
                if zid in getattr(self, 'fijas', ()):           # una carpeta abierta del esqueleto: como cerrada (483)
                    puesto = (fz, wt, pref)
                    break
                for x_ in [pref] + list(range(int(rc.x), int(rc.r - wt - 8) + 1, 4)):
                    if not any(R(x_, rc.y, wt, T + 2).corta(t) for t in tramos):
                        puesto = (fz, wt, x_)
                        break
                if puesto:
                    break
            w_fe = ancho_texto(nombre, self.fe, K_MONO)
            if puesto is None and any(R(rc.x + 8, rc.y + 3, w_fe + 4, T - 6).corta(t) for t in tramos):
                # una zona estrecha cuyo nombre cruza una flecha: la carpeta se ensancha hacia un lado libre, para que la
                # pestaña quepa junto a la flecha sin que la cruce
                otras = [c for c in self.cajas.values() if not (rc.x <= c.cx <= rc.r and rc.y <= c.cy <= rc.b)] +                         [z for z in self.zonas_rc if z is not rc]
                cruzan = [t for t in tramos if t.corta(R(rc.x, rc.y, rc.w, T + 2))]
                for fz in (self.fz, round(self.fz * .85 * 2) / 2, self.fe):
                    wt = ancho_texto(nombre, fz, K_MONO) + len(nombre) * fz * .06 + 26
                    for x_, nr in ([(max(t.r for t in cruzan) + 2, None)] if cruzan else []) +                                   ([(min(t.x for t in cruzan) - wt - 2, 'izq')] if cruzan else []):
                        x1, x2 = min(rc.x, x_), max(rc.r, x_ + wt + 8)
                        ext = R(x1, rc.y, x2 - x1, rc.h)
                        if x1 < 4 or x2 > self.W - 4 or any(ext.corta(o) and not R(rc.x, rc.y, rc.w, rc.h).corta(o) for o in otras)                                 or any(R(x_, rc.y, wt, T + 2).corta(t) for t in tramos):
                            continue
                        viejos = [((rc.x, rc.y), (rc.r, rc.y)), ((rc.r, rc.y), (rc.r, rc.b)), ((rc.x, rc.b), (rc.r, rc.b)), ((rc.x, rc.y), (rc.x, rc.b))]
                        rc.x, rc.w = x1, x2 - x1
                        nuevos = [((rc.x, rc.y), (rc.r, rc.y)), ((rc.r, rc.y), (rc.r, rc.b)), ((rc.x, rc.b), (rc.r, rc.b)), ((rc.x, rc.y), (rc.x, rc.b))]
                        self.segs = [nuevos[viejos.index(sg)] if sg in viejos else sg for sg in self.segs]
                        self.capa_zonas[zid] = f'<rect class="d-zona" x="{rc.x:g}" y="{rc.y:g}" width="{rc.w:g}" height="{rc.h:g}" rx="8"/>'
                        self.tapas[k] = (f'<g class="d-tapa" data-zona="{k}"><rect x="{rc.x:g}" y="{rc.y:g}" width="{rc.w:g}" height="{rc.h:g}" rx="8"/>'
                                         f'<text class="d-tapa-n" x="{rc.cx:g}" y="{rc.cy + self.fn * .36:.1f}" font-size="{self.fn}" text-anchor="middle">{escape(nombre)}</text></g>')
                        puesto = (fz, wt, x_)
                        break
                    if puesto:
                        break
            fz, wt, x = puesto or (self.fe, ancho_texto(nombre, self.fe, K_MONO) + 26, rc.x)
            self.obst.append(R(x - 6, rc.y - 4, wt + 12, T + 8))           # aire: ninguna etiqueta se le pega
            linea = self.color_zona.get(nombre, '')
            tinte = f' d-tinte-{linea}' if linea else ''
            dentro = ' d-carpeta-dentro' if nombre in getattr(self, 'subzonas', ()) else ''     # por niveles, una de dentro
            self.fondo[i] = (f'<path class="d-carpeta d-carpeta-zona{dentro}{tinte}" d="{carpeta_d(rc.x, rc.y, rc.w, rc.h, x, wt, T)}"/>'
                             f'<g class="d-zona-g" data-zona="{k}"{bloque_de(zid)} data-nombre="{escape(nombre)}" tabindex="0" role="button" aria-expanded="true" '
                             f'aria-label="Plegar la zona {escape(nombre)}"><rect class="d-zona-t" x="{x:g}" y="{rc.y:g}" width="{wt:g}" height="30" rx="4"/>'
                             f'<text class="d-carril d-etiqueta d-zona-n" x="{x + 10:g}" y="{rc.y + T / 2 + fz * .36:.1f}" font-size="{fz}">{escape(nombre)}</text></g>')
        self.nombres_zona = []

    def acabar(self):
        self.nombres()
        # primero las flechas cortas, que tienen menos sitio donde poner su etiqueta; las largas, después
        largo = lambda pts: sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(pts, pts[1:]))
        for fl, puntos in sorted(self.pendientes, key=lambda x: largo(x[1])):
            self.etiqueta(fl, puntos)


# ───────────────────────── maquetaciones ─────────────────────────

def concretado(m, zdat, zids):
    """Lo concretado, antes de dibujar (decisión 428): cada nodo, en una carpeta como mucho (o en varias, una dentro de
    otra); ninguna carpeta vacía; «inicio», a un nodo; una decisión con menos de dos salidas, aviso. Los errores hablan solo de
    lo concretado, nunca de cómo dibujarlo; las zonas que se contienen y los nombres que no existen ya se miran al leer."""
    madre = {x: z[0] for z in zdat if z[0] for x in z[2] if x in zids}

    def arriba(z):              # la cadena de zonas que llevan a z (z incluida)
        out = [z]
        while out[-1] in madre:
            out.append(madre[out[-1]])
        return out
    donde = {}
    for k, z in enumerate(zdat):
        for x in z[2]:
            if x in m['nodos']:
                donde.setdefault(x, []).append((z[0] or f'_z{k}', z[3]))
    for n, zs in donde.items():
        for (a, la), (b, lb) in zip(zs, zs[1:]):
            if a not in arriba(b) and b not in arriba(a):
                raise Error(f'línea {lb}: «{n}» va en dos carpetas que no están una dentro de otra; cada caja, en una')
    for zid, nombre, ids, n in zdat:
        if not ids:
            raise Error(f'línea {n}: la zona «{zid or nombre}» está vacía: una carpeta lleva sus cajas')
        if not m.get('zona_desc', {}).get(nombre):      # sin ella, no se inventa (decisión 440)
            m.setdefault('avisos_concretado', []).append(
                f'la carpeta «{nombre}» no dice qué hace: «{zid or nombre}: {nombre} | … | descripción» en «zonas:»')
    for f in m['flechas']:
        if f['de'] == 'inicio' and f['a'] not in m['nodos']:
            raise Error(f'«inicio > {f["a"]}»: «inicio» va a un nodo, no a una zona')
    for nid, nd in m['nodos'].items():
        if 'dec' in nd['clases']:
            sale = [f for f in m['flechas'] if f['de'] == nid and f['a'] != nid]
            if len(sale) < 2:         # sin la otra (el final implícito) o sin ninguna: se avisa
                m.setdefault('avisos_concretado', []).append(
                    f'«{nd["nombre"]}» es una decisión con {"una sola salida" if sale else "ninguna salida"}: '
                    'cada salida, con su flecha y su etiqueta')


def _kahn(unidades, arcos, prioridad):
    """Orden topológico de las unidades por los arcos; a igualdad, por prioridad; un ciclo se rompe por la de menor
    prioridad que quede."""
    pre = {u: {a for a, b in arcos if b == u and a != u} for u in unidades}
    out, quedan = [], list(unidades)
    while quedan:
        libres = [u for u in quedan if not pre[u] - set(out)] or quedan
        u = min(libres, key=prioridad)
        out.append(u)
        quedan.remove(u)
    return out


def orden_topologico(m, zdat, zids):
    """El orden de los nodos (decisión 428): las carpetas de primer nivel y los nodos sueltos, por las flechas de ida
    (sin las vueltas; de un par con flechas en los dos sentidos, la que lleva más ida o, a igualdad, la que sale de lo
    que va antes en los datos); el primero, lo de «inicio». Dentro de cada carpeta, lo mismo con sus nodos y sus zonas
    de dentro (cada una, seguida). El orden de los datos solo desempata. Devuelve (orden, lo que vuelve: los nodos de
    las flechas que van de una carpeta a otra de antes)."""
    datos = {n: i for i, n in enumerate(m['orden'])}
    hijos = {}
    for k, z in enumerate(zdat):
        hijos[z[0] if z[0] in zids else f'_z{k}'] = z[2]
    madre = {x for z in zdat for x in z[2] if x in zids}
    raiz = [z[0] if z[0] in zids else f'_z{k}' for k, z in enumerate(zdat) if z[0] not in madre]

    def nodos(u):
        if u in m['nodos']:
            return [u]
        return [n for x in hijos[u] for n in nodos(x)]
    dentro = {}
    for u in raiz:
        for n in nodos(u):
            dentro.setdefault(n, u)
    raiz = raiz + [n for n in m['orden'] if n not in dentro]
    ini = next((f['a'] for f in m['flechas'] if f['de'] == 'inicio'), None)
    ida = [(f['de'], f['a']) for f in m['flechas'] if f['de'] in m['nodos'] and f['a'] in m['nodos']
           and not f['clases'] & {'vuelta', 'claude'} and f['de'] != f['a']]

    def ordena(unidades):
        unidades = [u for u in unidades if nodos(u)]
        de = {n: u for u in unidades for n in nodos(u)}
        cuenta = {}
        for a, b in ida:
            if a in de and b in de and de[a] != de[b]:
                cuenta[(de[a], de[b])] = cuenta.get((de[a], de[b]), 0) + 1
        primero = {u: min(datos[n] for n in nodos(u)) for u in unidades}
        arcos = set()
        for (a, b), c in cuenta.items():
            r = cuenta.get((b, a), 0)
            if not r or (c, -primero[a]) > (r, -primero[b]):
                arcos.add((a, b))
        out = []
        for u in _kahn(unidades, arcos, lambda u: (ini not in nodos(u), primero[u])):
            out += [u] if u in m['nodos'] else ordena(hijos[u])
        return out
    orden = list(dict.fromkeys(ordena(raiz)))
    orden += [n for n in m['orden'] if n not in orden]
    pos = {n: i for i, n in enumerate(orden)}
    arriba = {n: dentro.get(n, n) for n in orden}
    primero = {}
    for n in orden:
        primero.setdefault(arriba[n], pos[n])
    vuelven = list(dict.fromkeys(x for f in m['flechas'] if f['de'] in dentro and f['a'] in dentro
                                 and arriba[f['de']] != arriba[f['a']] and primero[arriba[f['de']]] > primero[arriba[f['a']]]
                                 for x in (f['de'], f['a'])))
    return orden, vuelven


def avisos_si_recto(m):
    """Decisiones 466 y 473: valen dos formas, el sí recto y el no a un lado, o la decisión centrada entre sus dos
    salidas al mismo nivel (464). Aviso solo si el camino recto es el del no: el recto, la salida con «flujo» o, sin
    ella, la que va a lo siguiente del orden. Si la vertical ancha la centra entre sus dos salidas, no se avisa."""
    out = []
    centradas = []

    def centrada(d):
        if not centradas:             # solo si hace falta: las centradas de la vertical ancha, en todas sus vistas
            centradas.append(set())
            if por_niveles(m):
                for nombre, ab in vistas_niveles(m):
                    try:
                        L = esqueleto(dict(m, id='c-' + nombre, _ancho_v=ANCHO_VA), 'v', abiertas=ab, uniones=True)
                        centradas[0] |= getattr(L, 'centradas', set())
                    except Exception:
                        pass
        return d in centradas[0]
    orden = m['orden']
    for d, n in m['nodos'].items():
        if 'dec' not in n['clases']:
            continue
        sal = [f for f in m['flechas'] if f['de'] == d and f['a'] != d and f['a'] in m['nodos']]
        si = [f for f in sal if re.match(r'\s*S[ÍI](?!w)', f.get('etiqueta') or '', re.I)]
        no = [f for f in sal if re.match(r'\s*NO(?!w)', f.get('etiqueta') or '', re.I)]
        if len(si) != 1 or len(no) != 1:
            continue
        con_flujo = [f for f in (si[0], no[0]) if 'flujo' in f['clases']]
        if len(con_flujo) == 1:
            recto = con_flujo[0]
        else:
            sig = orden[orden.index(d) + 1] if d in orden and orden.index(d) + 1 < len(orden) else None
            recto = next((f for f in (si[0], no[0]) if f['a'] == sig), None)
        if recto is no[0] and not centrada(d):
            out.append(f'«{n["nombre"]}»: el camino recto es el del no («{no[0]["etiqueta"]}») y el sí '
                       f'(«{si[0]["etiqueta"]}») es la rama: mejor al revés, con la condición formulada para que el sí '
                       'siga el flujo, o centrada entre sus dos salidas (decisiones 466 y 473)')
    return out


def principales(m):
    return [n for n in m['orden'] if not m['nodos'][n]['clases'] & ({'salida', 'final', 'accion'} | LATERALES)]


def columna(m, L):
    """Vertical para estados, proceso, arquitectura y piezas: el camino en una columna; las vueltas largas, por carriles
    a la derecha; las salidas, en una segunda columna, un poco por debajo de su origen."""
    L.pendientes = []
    prin = principales(m)
    lados = [n for n in m['orden'] if n not in prin]
    pos = {n: i for i, n in enumerate(prin)}
    pares = {(f['de'], f['a']) for f in m['flechas']}
    vecinas = [f for f in m['flechas'] if f['de'] in pos and f['a'] in pos and abs(pos[f['a']] - pos[f['de']]) == 1]
    largas = [f for f in m['flechas'] if f['de'] in pos and f['a'] in pos and abs(pos[f['a']] - pos[f['de']]) > 1]
    a_lado = [f for f in m['flechas'] if f['de'] != 'inicio' and (f['de'] in lados or f['a'] in lados)]
    zona_de = {n: z for z, (_, ids) in enumerate(m['zonas']) for n in ids}
    x0 = 24 if m['zonas'] else 16
    wcol = max(160, max(L.medida_nodo(n) for n in prin))
    if not lados and not largas:
        wcol = max(wcol, 240)
    dobles = set()
    for f in vecinas:   # ida y vuelta entre vecinos: cada etiqueta, dentro de la columna, una más arriba que la otra
        if (f['a'], f['de']) in pares and f['etiqueta']:
            wcol = max(wcol, L.ancho_etq(f) + 64)
            dobles.add(min(pos[f['de']], pos[f['a']]))
    # los carriles de las vueltas largas, dentro del dibujo: la columna deja su sitio
    wcol = min(wcol, L.W - 2 * x0 - (16 * len(largas) + 8 if largas else 0))
    pide_col = max([ancho_texto(m['nodos'][n]['nombre'], L.fn, K_NEGRITA) + (32 if L.croqueta else 20) for n in prin] + [100])
    if wcol < pide_col:
        raise Error(f'fallo de la skill: {len(largas)} vueltas largas no caben a la derecha de la columna ({wcol:.0f} < {pide_col:.0f})')
    carriles_x = [x0 + wcol + 16 + 16 * k for k in range(len(largas))]
    xl = (carriles_x[-1] + 24) if carriles_x else x0 + wcol + 32
    wl = L.W - 16 - xl
    pide = max([ancho_texto(m['nodos'][n]['nombre'], L.fn, K_NEGRITA) + (32 if L.croqueta else 20) for n in lados if 'final' not in m['nodos'][n]['clases']] + [100])
    if lados and wl < pide:
        raise Error(f'fallo de la skill: las salidas no caben al lado del camino en la vertical ({wl:.0f} < {pide:.0f})')
    y = 16
    if m['opciones']['carriles']:
        L.carril(x0, 28, wcol, 'CAMINO')
        if lados:
            L.carril(xl, 28, wl, 'SALIDAS')
        y = 44
    if any(f['de'] == 'inicio' for f in m['flechas']):
        y += 44
    alto = L.alto
    # una zona de dentro cuyos nodos van seguidos en el camino: su carpeta (opción B del propietario)
    sub_ini, sub_fin = {}, {}
    for sub, ids in m.get('subzonas', []):
        if all(n in pos for n in ids) and sorted(pos[n] for n in ids) == list(range(pos[ids[0]], pos[ids[0]] + len(ids))) \
                and len({zona_de.get(n) for n in ids}) == 1:
            sub_ini.setdefault(ids[0], []).append(sub)
            sub_fin[sub] = ids[-1]
    subs_c = []
    zona_act, y_zona, zonas_rc = None, None, []
    for i, n in enumerate(prin):
        z = zona_de.get(n)
        y += (T_SUB + 6) * len(sub_ini.get(n, []))
        if z != zona_act:
            if zona_act is not None:
                zonas_rc.append((zona_act, y_zona, y - 8))
                y += 24
            if z is not None:
                y_zona = y - 8
                y += 32
            zona_act = z
        ha = alto + (L.tab_bloque(m['nodos'][n]['nombre'])[1] if 'bloque' in m['nodos'][n]['clases'] else 0)
        L.nodo(n, R(x0, y, wcol, ha))
        y += ha + (104 if i in dobles else 60) + 8 * sum(1 for s_, u in sub_fin.items() if u == n)
    y_fin = y - 60
    if zona_act is not None:
        zonas_rc.append((zona_act, y_zona, y_fin + 16))
    for z, ya, yb in zonas_rc:
        L.zona(R(8, ya, L.W - 16, yb - ya), m['zonas'][z][0], derecha=True)
    for sub, ids in m.get('subzonas', []):
        if sub in sub_fin:
            a, b = L.cajas[ids[0]], L.cajas[sub_fin[sub]]
            L.carpeta_dentro(R(a.x - 8, a.y - T_SUB - 6, a.w + 16, b.b + 8 - (a.y - T_SUB - 6)), sub, T_SUB, alt=a)
    # salidas: en la segunda columna, 52 por debajo de su origen (o de la siguiente que quede libre)
    libre_desde = 0

    def origen_de(n):
        return next((f['de'] for f in m['flechas'] if f['a'] == n and f['de'] in pos), None) or \
            next((f['a'] for f in m['flechas'] if f['de'] == n and f['a'] in pos), prin[0])

    for n in sorted(lados, key=lambda n: pos[origen_de(n)]):
        nd = m['nodos'][n]
        origen = origen_de(n)
        h = 72 if 'final' in nd['clases'] else alto + (0 if L.plegadas else L.ps * (L.lineas_sub(n, wl) - 1))
        yy = max(L.cajas[origen].y + 52, libre_desde)
        L.nodo(n, R(xl, yy, wl, h))
        libre_desde = yy + h + 32
        y_fin = max(y_fin, yy + h)
    L.H = L.notas(y_fin + 32) + 8
    # flechas
    puertos = {}
    for f in largas:
        puertos.setdefault(f['de'], []).append(id(f))
        puertos.setdefault(f['a'], []).append(id(f))

    def y_puerto(n, f):
        lista, c = puertos[n], L.cajas[n]
        return c.y + c.h * (lista.index(id(f)) + 1) / (len(lista) + 1)

    for f in m['flechas']:
        a, b = f['de'], f['a']
        if a == 'inicio':
            c = L.cajas[b]
            cx = c.x + 24 if min(pos.get(b, 0), 0) in dobles else c.cx
            L.fondo.append(f'<circle class="d-ini" cx="{cx:g}" cy="{c.y - 38:g}" r="6"/>')
            L.flecha(f, [(cx, c.y - 32), (cx, c.y - 2)])
        elif f in vecinas:
            ca, cb = L.cajas[a], L.cajas[b]
            baja = pos[b] > pos[a]
            w = L.ancho_etq(f) + 8 if f['etiqueta'] else 0
            x = (ca.x + 24 if baja else ca.r - 24) if (b, a) in pares else (ca.cx if w <= ca.w / 2 - 4 else ca.x + 24)
            L.flecha(f, [(x, ca.b), (x, cb.y - 2)] if baja else [(x, ca.y), (x, cb.b + 2)])
        elif f in largas:
            xc = carriles_x[largas.index(f)]
            ya, yb = y_puerto(a, f), y_puerto(b, f)
            L.flecha(f, [(L.cajas[a].r, ya), (xc, ya), (xc, yb), (L.cajas[b].r + 2, yb)])
        elif a in pos:      # a una salida: sale por arriba a la derecha y baja a la salida
            ca, cb = L.cajas[a], L.cajas[b]
            xb = cb.cx if 'final' in m['nodos'][b]['clases'] else cb.r - 24
            ya = ca.y + 14
            L.flecha(f, [(ca.r, ya), (xb, ya), (xb, cb.y - 2)])
        else:               # de una salida al camino: sale por la izquierda y entra por abajo a la derecha
            ca, cb = L.cajas[a], L.cajas[b]
            yb = cb.b - 14
            if ca.b + 20 < yb:
                L.flecha(f, [(ca.cx, ca.b), (ca.cx, ca.b + 20), (cb.r + 24, ca.b + 20), (cb.r + 24, yb), (cb.r + 2, yb)])
            elif cb.y + 8 <= ca.cy <= cb.b - 8:
                L.flecha(f, [(ca.x, ca.cy), (cb.r + 2, ca.cy)])
            else:           # más abajo que su destino: sube por el hueco entre las columnas y entra por su lado
                xm = (ca.x + cb.r) / 2
                L.flecha(f, [(ca.x, ca.cy), (xm, ca.cy), (xm, cb.cy), (cb.r + 2, cb.cy)])
    L.acabar()


def eje(m, L):
    """Vertical para proceso y estados con nodos al lado (clases «lado» e «izquierda», decisión 326): el camino en una
    columna, y cada nodo de al lado en la suya, a la altura del nodo al que se une (su ancla: primero uno del eje; si no,
    uno de la otra columna). Los de al lado sin ancla se apilan en su columna, en el orden de los datos. Cada zona, un
    marco alrededor de sus nodos, en cualquier columna. Flechas: rectas entre vecinas de una columna y entre un nodo y
    su ancla; las demás, por los huecos o por un carril a la derecha (las vueltas, siempre por fuera)."""
    L.pendientes = []
    L.partir_nombres = True
    nod, op = m['nodos'], m['opciones']
    prin = principales(m)
    # a la izquierda, «izquierda» y las acciones que no van «lado»; a la derecha, «lado», las salidas y los finales
    izq = [n for n in m['orden'] if 'izquierda' in nod[n]['clases'] or ('accion' in nod[n]['clases'] and 'lado' not in nod[n]['clases'])]
    der = [n for n in m['orden'] if n not in prin and n not in izq]
    # cada columna de al lado, en el orden de lo que tiene a su lado en el eje (sin cruzarse); cada zona, seguida; el
    # orden de los datos desempata (decisión 428)
    zona0 = {n: z for z, (_, ids) in enumerate(m['zonas']) for n in ids}
    flechas0 = [f for f in m['flechas'] if f['de'] != 'inicio' and f['de'] != f['a']]

    def por_ancla(c):
        clave, ant = {}, -1
        for n in c:
            ks = [prin.index(x) for f in flechas0 if n in (f['de'], f['a']) for x in (f['de'], f['a']) if x in prin]
            ant = min(ks) if ks else ant
            g = zona0.get(n, n)
            clave[g] = min(clave.get(g, ant), ant) if ks or g not in clave else clave[g]
        return sorted(c, key=lambda n: (clave[zona0.get(n, n)], c.index(next(x for x in c if zona0.get(x, x) == zona0.get(n, n))), c.index(n)))
    izq, der = por_ancla(izq), por_ancla(der)
    columnas = [izq, prin, der]
    col_de = {n: k for k, c in enumerate(columnas) for n in c}
    # corchetes: abarcan nodos seguidos de una columna; cuentan como de esa columna para las anclas
    corch = m.get('corchetes', {})
    for cid, (_, ids) in corch.items():
        ks = {col_de[n] for n in ids}
        pos = sorted(columnas[col_de[ids[0]]].index(n) for n in ids)
        if len(ks) > 1 or pos != list(range(pos[0], pos[0] + len(ids))):
            raise Error(f'la zona «{cid}», a la que llega una flecha, tiene pasos que no van seguidos en una columna')
        col_de[cid] = col_de[ids[0]]
    indice = lambda n: columnas[col_de[n]].index(corch[n][1][0] if n in corch else n)
    flechas = [f for f in m['flechas'] if f['de'] != 'inicio']
    vecinos = lambda n: [f['a'] if f['de'] == n else f['de'] for f in flechas if n in (f['de'], f['a']) and f['de'] != f['a']]
    # anclas: la primera unión con el eje; si no, con la otra columna. Sin cruzarse: en cada columna, en orden.
    zona_de0 = {n: z for z, (_, ids) in enumerate(m['zonas']) for n in ids}
    ancla = {}
    for c in (izq, der):
        ultimo = {}
        for n in c:
            vs = vecinos(n)
            # de su misma zona, primero: lo que vuelve a una zona va junto a los suyos, en su carpeta
            suya = [x for x in prin if zona_de0.get(x) is not None and zona_de0.get(x) == zona_de0.get(n)]
            a = next((x for x in vs if x in suya), None) or (
                next((x for x in reversed(suya) if m['orden'].index(x) < m['orden'].index(n)), None) if suya else None) or \
                next((x for x in vs if col_de[x] == 1), None) or next((x for x in vs if col_de[x] not in (1, col_de[n])), None)
            if a is None:
                continue
            k = indice(a)
            if k < ultimo.get(col_de[a], -1):
                print(f'Aviso: «{n}» no puede ir a la altura de «{a}» sin cruzarse con las de encima: va apilado', file=sys.stderr)
                continue
            ultimo[col_de[a]] = k
            ancla[n] = a
    # reparto en bus: un origen con tres flechas o más a nodos de una misma columna de al lado que no son sus anclas
    bus = {}
    for f in flechas:
        cd = col_de[f['a']]
        if cd != 1 and ancla.get(f['a']) != f['de'] and ancla.get(f['de']) != f['a']:
            bus.setdefault((f['de'], cd), []).append(f)
    bus = {k: v for k, v in bus.items() if len(v) >= 3 and not any(f['a'] in corch for f in v)}
    for f in flechas:
        x = f['a'] if f['a'] in corch else f['de'] if f['de'] in corch else None
        if x and ancla.get(f['de'] if x == f['a'] else f['a']) != x:
            raise Error(f'la zona «{x}» solo recibe flechas de un nodo de al lado, a su altura: «{f["de"]} > {f["a"]}» no puede')
    vuelta = lambda f: bool(f['clases'] & {'vuelta', 'claude'})
    zonas = m['zonas']
    zona_de = {n: z for z, (_, ids) in enumerate(zonas) for n in ids}
    PZ = 10                                          # margen de las zonas a cada lado de sus nodos
    lado_bus = {cd for _, cd in bus}
    # anchos: el cómodo (nombre en una línea) y el mínimo (nombre y detalle en dos líneas como mucho)
    margen_txt = 16 + (12 if L.croqueta else 0)

    def cabe(n, w):
        nd = nod[n]
        if 'final' in nd['clases']:
            return w >= 100
        try:
            L.partir(nd['nombre'], w - margen_txt, L.fn, K_NEGRITA)
            if nd['sub']:
                L.partir(nd['sub'], w - L.pad + 8, L.fs, K_MONO)
            return True
        except Error:
            return False

    def anchos(c):
        if not c:
            return 0, 0
        comodo = max([L.medida_nodo(n) for n in c if 'final' not in nod[n]['clases']] + [120])
        minimo = next((w for w in range(72, 400, 4) if all(cabe(n, w) for n in c)), None)
        if minimo is None:
            raise Error(f'«{max(c, key=lambda n: len(nod[n]["nombre"]))}» no cabe en una columna de la vertical: acórtalo')
        return max(minimo, min(comodo, 200 if c is prin else 160)), minimo
    w_com, w_min = zip(*(anchos(c) for c in columnas))
    usadas = [k for k in range(3) if columnas[k]]
    en_zona = [any(n in zona_de for n in c) for c in columnas]
    marcos_entre = lambda k1, k2: sum(1 for z, (_, ids) in enumerate(zonas)
                                      if any(col_de.get(n) == k1 for n in ids) != any(col_de.get(n) == k2 for n in ids))

    def hueco_col(k1, k2):
        """Entre dos columnas: 12, más el margen de cada marco que pasa entre ellas, y el sitio de la etiqueta de la
        flecha que las une; 24 como poco, para la punta."""
        etq = max([L.ancho_etq(f) + 24 for f in flechas if f['etiqueta'] and {col_de[f['de']], col_de[f['a']]} == {k1, k2}] + [0])
        return max(24, 12 + PZ * marcos_entre(k1, k2), etq)
    huecos = [hueco_col(a, b) for a, b in zip(usadas, usadas[1:])]
    en_bus = {id(f) for fs in bus.values() for f in fs}
    carriles = min(3, sum(1 for f in flechas if id(f) not in en_bus and f['a'] not in (ancla.get(f['de']),) and f['de'] not in (ancla.get(f['a']),)
                         and (vuelta(f) or (col_de[f['de']] == col_de[f['a']] and abs(indice(f['de']) - indice(f['a'])) > 1))))
    # un salto hacia abajo en el eje, con nodos a la derecha y ninguno a la izquierda: sitio para ir por la izquierda
    salto = any(not vuelta(f) and col_de[f['de']] == 1 == col_de[f['a']] and prin.index(f['a']) > prin.index(f['de']) + 1 for f in flechas)
    m_izq = 8 + (PZ if en_zona[usadas[0]] else 0) + (12 if 0 in lado_bus else 0) + (16 if salto and der and not izq else 0)
    # el carril de las vueltas, a 16 de lo de dentro (cajas, zonas y bus) y a 14 del borde del dibujo
    m_der = (14 + 16 + 12 * (carriles - 1) if carriles else 8) + (PZ if en_zona[usadas[-1]] else 0) + (12 if 2 in lado_bus else 0)
    # la etiqueta de una vuelta, junto a su carril, por fuera: si cabe, se le deja sitio (si no, va al hueco más cercano)
    etq_vuelta = max([L.ancho_etq(f) + 4 for f in flechas if f['etiqueta'] and vuelta(f)] + [0]) if carriles else 0
    if etq_vuelta and sum(w_min) <= L.W - m_izq - m_der - etq_vuelta - sum(huecos):
        m_der += etq_vuelta
    libre = L.W - m_izq - m_der - sum(huecos)
    if sum(w_min) > libre:
        raise Error(f'fallo de la skill: las columnas no caben en la vertical ({sum(w_min) + L.W - libre:.0f} > {L.W})')
    ws = list(w_min)
    for k in (1, 2, 0):                                    # lo que sobra, primero al eje y luego a los lados
        ws[k] = min(w_com[k], ws[k] + max(0, libre - sum(ws))) if columnas[k] else 0
    x, xs = m_izq + max(0, libre - sum(ws)) / 2, [0, 0, 0]
    for k, hc in zip(usadas, huecos + [0]):
        xs[k] = x
        x += ws[k] + hc

    def alto_de(n):
        nd = nod[n]
        if 'final' in nd['clases']:
            return 72
        if 'bloque' in nd['clases']:
            return L.alto + L.tab_bloque(nd['nombre'])[1]
        w = ws[col_de[n]]
        lineas = len(L.partir(nd['nombre'], w - margen_txt, L.fn, K_NEGRITA))
        subs = len(L.partir(nd['sub'], w - L.pad + 8, L.fs, K_MONO)) if nd['sub'] else 1
        return L.alto + L.pnn * (lineas - 1) + (0 if L.plegadas else L.ps * (subs - 1))
    h = {n: alto_de(n) for n in col_de if n not in corch}

    # zonas dentro de zonas: una cabecera (su nombre, sin marco) sobre su primer nodo en cada columna
    cabeceras = {}
    for nombre, ids in m.get('subzonas', []):
        for c in columnas:
            primero = next((n for n in c if n in ids), None)
            if primero:
                cabeceras.setdefault(primero, nombre)
    sub_de = {n: z for z, (_, ids) in enumerate(m.get('subzonas', [])) for n in ids}
    cab = lambda n: L.fsz + 14 if n in cabeceras else 0

    def hueco(a, b):
        """Entre dos nodos seguidos de una columna: 16 sin flecha, 28 con flecha y 60 con etiqueta; entre zonas, sus
        márgenes, el sitio del nombre de la de abajo y el de la etiqueta que cruza; y el de la cabecera de una zona de
        dentro."""
        fs = [f for f in flechas if {f['de'], f['a']} == {a, b}]
        etq = any(f['etiqueta'] for f in fs)
        za, zb = zona_de.get(a), zona_de.get(b)
        if za == zb:
            base = 60 if etq else 28 if fs else 16
            return max(base, cab(b) + 16) if b in cabeceras and sub_de.get(a) != sub_de.get(b) else base
        return (12 if za is not None else 0) + (30 if zb is not None else 0) + (L.fe + 32 if etq else 16) + cab(b)

    y0 = 16 + (44 if any(f['de'] == 'inicio' for f in m['flechas']) else 0)
    y = {}
    for c in columnas:
        for i, n in enumerate(c):
            y[n] = y0 + (30 if zona_de.get(n) is not None else 0) + cab(n) if i == 0 else 0

    def resolver():
        for _ in range(400):
            cambia = False
            for c in columnas:
                for a, b in zip(c, c[1:]):
                    v = y[a] + h[a] + hueco(a, b)
                    if y[b] < v - .01:
                        y[b], cambia = v, True
            for n, a in ancla.items():
                if a in corch:          # un corchete: su centro, del primer nodo al último
                    ids = corch[a][1]
                    ca_, mueve = (y[ids[0]] + y[ids[-1]] + h[ids[-1]]) / 2, ids[0]
                else:
                    ca_, mueve = y[a] + h[a] / 2, a
                d = ca_ - (y[n] + h[n] / 2)
                if d > .01:
                    y[n] += d
                    cambia = True
                elif d < -.01:
                    y[mueve] -= d
                    cambia = True
            if not cambia:
                return
        raise Error('fallo de la skill: no sabe poner los nodos de al lado a la altura de su ancla')

    def marcos():
        out = []
        for z, (nombre, ids) in enumerate(zonas):
            cs = [n for n in ids if n in col_de]
            if not cs:
                continue
            x1 = min(xs[col_de[n]] for n in cs) - PZ - (12 if 0 in lado_bus and any(col_de[n] == 0 for n in cs) else 0)
            x2 = max(xs[col_de[n]] + ws[col_de[n]] for n in cs) + PZ + (12 if 2 in lado_bus and any(col_de[n] == 2 for n in cs) else 0)
            y1 = min(y[n] - cab(n) for n in cs) - 30
            y2 = max(y[n] + h[n] for n in cs) + 12
            out.append((z, R(x1, y1, x2 - x1, y2 - y1)))
        return out

    resolver()
    for _ in range(12):                    # dos zonas que se pisan: la de abajo baja entera
        rc = marcos()
        par = next(((a, b) for i, a in enumerate(rc) for b in rc[i + 1:] if a[1].mas(4).corta(b[1])), None)
        if not par:
            break
        a, b = sorted(par, key=lambda t: t[1].y)
        delta = a[1].b + 16 - b[1].y
        for n in zonas[b[0]][1]:
            if n in y:
                y[n] += delta
        resolver()
    else:
        raise Error('fallo de la skill: las zonas no caben sin pisarse en la vertical')
    for n in m['orden']:
        L.nodo(n, R(xs[col_de[n]], y[n], ws[col_de[n]], h[n]))
    rc = marcos()
    for z, r in rc:
        L.zona(r, zonas[z][0])
    # las zonas a las que llega una flecha (decisión 420): la flecha, a su borde, del lado de lo que les llega; la de
    # dentro, con su carpeta (en el sitio de su cabecera)
    caja_corch, con_carpeta, entra_x = {}, set(), {}
    for cid, (nombre, ids) in corch.items():
        cs_ = [L.cajas[n] for n in ids]
        otros = [ancla_n for ancla_n, a in ancla.items() if a == cid]
        izquierda = any(col_de[o] < col_de[cid] for o in otros) or not otros
        if cid in m.get('zona_dentro', ()):
            r = R(min(c.x for c in cs_) - 6, cs_[0].y - cab(ids[0]), max(c.r for c in cs_) - min(c.x for c in cs_) + 12,
                  cs_[-1].b + 6 - cs_[0].y + cab(ids[0]))
            L.carpeta_dentro(r, nombre, max(cab(ids[0]) - 6, 16))
            con_carpeta.add(ids[0])
            entra_x[ids[0]] = L.tab_fin
        else:
            r = next(r for z, r in rc if zonas[z][0] == nombre)
        caja_corch[cid] = R((r.x if izquierda else r.r) - 1, cs_[0].y, 2, cs_[-1].b - cs_[0].y)
    # las demás zonas de dentro, también carpetas si en su marco no cae nada de fuera; si no, su cabecera
    hechas_c = {nombre for cid, (nombre, _) in corch.items() if cid in m.get('zona_dentro', ())}
    for nombre, ids in m.get('subzonas', []):
        primeros = [n for n in cabeceras if n in ids and cabeceras[n] == nombre]
        if nombre in hechas_c or len(primeros) != 1:
            continue
        r = carpeta_sub(L.cajas, ids, cab(primeros[0]))
        if r:
            L.carpeta_dentro(r, nombre, max(cab(primeros[0]) - 6, 16), alt=L.cajas[primeros[0]])
            con_carpeta.add(primeros[0])
            entra_x[primeros[0]] = L.tab_fin
    for n, nombre in cabeceras.items():     # la cabecera de la zona de dentro: su nombre, sobre su primer nodo
        if n not in con_carpeta:
            L.cabecera(L.cajas[n], nombre)
    bordes = [r for _, r in rc]
    y_fin = max([c.b for c in L.cajas.values()] + [r.b for r in bordes])
    L.H = L.notas(y_fin + 32) + 8
    # flechas
    hechas = set()
    usados = []

    def pon(f, pts):
        L.flecha(f, pts)
        usados.extend(zip(pts, pts[1:]))
        hechas.add(id(f))

    pares = {(f['de'], f['a']) for f in flechas}
    for f in m['flechas']:
        if f['de'] == 'inicio':
            c = L.cajas[f['a']]
            L.fondo.append(f'<circle class="d-ini" cx="{c.cx:g}" cy="{c.y - 38:g}" r="6"/>')
            L.flecha(f, [(c.cx, c.y - 32), (c.cx, c.y - 2)])
            hechas.add(id(f))
    for f in flechas:                       # vecinas de una misma columna: rectas
        a, b = f['de'], f['a']
        c = columnas[col_de[a]]
        if a not in corch and b not in corch and col_de[a] == col_de[b] and abs(c.index(a) - c.index(b)) == 1:
            ca, cb = L.cajas[a], L.cajas[b]
            baja = c.index(b) > c.index(a)
            w = L.ancho_etq(f) + 8 if f['etiqueta'] else 0
            dx = (-12 if baja else 12) if (b, a) in pares else 0
            # por el centro si la etiqueta cabe a su derecha, hasta la caja de al lado que haya a esa altura
            y1_, y2_ = sorted((ca.b, cb.y) if baja else (cb.b, ca.y))
            tope = min([L.cajas[n].x for n in col_de if n in L.cajas and L.cajas[n].x > ca.cx
                        and L.cajas[n].y < y2_ and L.cajas[n].b > y1_] + [L.W - 8])
            x_ = ca.cx + dx if w <= tope - ca.cx - 12 or dx else ca.x + 24
            if b in entra_x and baja:            # a la carpeta de dentro: junto a su pestaña, sin cruzarla
                x_ = min(max(x_, entra_x[b]), cb.r - 10)
            pon(f, [(x_, ca.b), (x_, cb.y - 2)] if baja else [(x_, ca.y), (x_, cb.b + 2)])
    for f in flechas:                       # un nodo y su ancla: recta, a su altura
        a, b = f['de'], f['a']
        if id(f) in hechas or not (ancla.get(a) == b or ancla.get(b) == a):
            continue
        ca, cb = caja_corch.get(a) or L.cajas[a], caja_corch.get(b) or L.cajas[b]
        dy = (-8 if a < b else 8) if (b, a) in pares else 0
        yy = (ca.cy if a not in corch else cb.cy) + dy
        pon(f, [(ca.r, yy), (cb.x - 2, yy)] if cb.x > ca.r else [(ca.x, yy), (cb.r + 2, yy)])
    for (o, cd), fs in bus.items():         # reparto en bus: un tronco por fuera de la columna y ramas cortas
        fs = [f for f in fs if id(f) not in hechas]
        if not fs:
            continue
        co = L.cajas[o]
        cajas_d = [L.cajas[f['a']] for f in fs]
        derecha = cd == 2 or (cd == 1 and co.cx < cajas_d[0].cx)
        xt = max(c.r for c in cajas_d) + 12 if derecha else min(c.x for c in cajas_d) - 12
        ys = co.cy if (co.r < xt if derecha else co.x > xt) else None
        for f in fs:
            cb = L.cajas[f['a']]
            if ys is None:                      # el origen está en la misma columna: sale por su lado de fuera
                inicio = [(co.r if derecha else co.x, co.cy)]
            else:
                inicio = [(co.r if derecha else co.x, ys)]
            pon(f, inicio + [(xt, inicio[0][1]), (xt, cb.cy), (cb.r + 2 if derecha else cb.x - 2, cb.cy)])
    for f in flechas:                       # un salto en el eje, hacia abajo: por el lado sin nodos al lado a esa altura
        a, b = f['de'], f['a']
        if id(f) in hechas or vuelta(f) or col_de[a] != 1 or col_de[b] != 1 or prin.index(b) <= prin.index(a) + 1:
            continue
        ca, cb = L.cajas[a], L.cajas[b]
        entre = [L.cajas[n] for n in prin[prin.index(a):prin.index(b) + 1]]
        for derecha in (True, False):
            xr = max(c.r for c in entre) + 14 if derecha else min(c.x for c in entre) - 14
            # con aire respecto a la carpeta que lleva las cajas: por fuera de su borde, a 10 de él, no pegado a él
            bordes_z = [z.r if derecha else z.x for z in L.zonas_rc if z.y < cb.cy and z.b > ca.cy and
                        (max(c.r for c in entre) <= z.r < xr + 10 if derecha else xr - 10 < z.x <= min(c.x for c in entre))]
            if bordes_z:
                xr = max(bordes_z) + 10 if derecha else min(bordes_z) - 10
            ocupado = any((c.x < xr + 8 and c.r > xr - 8) for n, c in L.cajas.items() if col_de[n] != 1 and c.y < cb.cy and c.b > ca.cy)
            ocupado = ocupado or any(seg_rect((xr, ca.cy), (xr, cb.cy), 6).corta(seg_rect(p, q, .5)) for p, q in usados)
            if not ocupado and 8 <= xr <= L.W - 8:
                lado_a, lado_b = (ca.r, cb.r + 2) if derecha else (ca.x, cb.x - 2)
                pon(f, [(lado_a, ca.cy), (xr, ca.cy), (xr, cb.cy), (lado_b, cb.cy)])
                break
    resto = [f for f in flechas if id(f) not in hechas]
    if resto:
        etq = lambda f: (L.ancho_etq(f), L.fe + 8)
        for f, pts in zip(resto, enrutar_v(resto, L.cajas, L.W, etq, usados, bordes, vuelta)[0]):
            L.flecha(f, pts)
    L.acabar()


def grupos_zonas(m):
    """Los nodos por zona, en el orden en que la zona los nombra; los que no van en ninguna, en un grupo sin marco,
    delante si el primero de ellos va antes que todos los de las zonas, y si no, detrás."""
    zona_de = {n: z for z, (_, ids) in enumerate(m['zonas']) for n in ids}
    grupos = [(nombre, [n for n in ids if zona_de.get(n) == z]) for z, (nombre, ids) in enumerate(m['zonas'])]
    sueltos = [n for n in m['orden'] if n not in zona_de]
    if sueltos:
        delante = m['orden'].index(sueltos[0]) < min((m['orden'].index(n) for n in zona_de), default=0)
        grupos = [('', sueltos)] + grupos if delante else grupos + [('', sueltos)]
    return [g for g in grupos if g[1]]


def rutas_v(ca, cb, W, calles, margen):
    """Caminos ortogonales posibles de la caja ca a la cb en la vertical, de los más cortos a los más largos: recto si
    se miran, en Z por el hueco de una de las dos filas, en L, por una calle entre columnas y por un carril a la derecha
    de las cajas (margen: su borde derecho)."""
    cands = []
    sx = max(ca.x, cb.x), min(ca.r, cb.r)
    sy = max(ca.y, cb.y), min(ca.b, cb.b)
    if sx[1] - sx[0] >= 24:
        for x in ((sx[0] + sx[1]) / 2, sx[0] + 16, sx[1] - 16):
            cands.append([(x, ca.b), (x, cb.y - 2)] if cb.y > ca.b else [(x, ca.y), (x, cb.b + 2)])
    if sy[1] - sy[0] >= 24:
        for yy in ((sy[0] + sy[1]) / 2, sy[0] + 14, sy[1] - 14):
            cands.append([(ca.r, yy), (cb.x - 2, yy)] if cb.x > ca.r else [(ca.x, yy), (cb.r + 2, yy)])
    baja = cb.cy > ca.cy
    sale, entra = (ca.b, cb.y - 2) if baja else (ca.y, cb.b + 2)
    xs_a = (ca.cx, ca.x + 24, ca.r - 24)
    xs_b = (cb.cx, cb.x + 24, cb.r - 24)
    if abs(cb.cy - ca.cy) > 8:
        for d in (20, 12, 28):
            for ym in ((ca.b + d, cb.y - d) if baja else (ca.y - d, cb.b + d)):
                for xa in xs_a:
                    for xb in xs_b:
                        if abs(xa - xb) > 2:
                            cands.append([(xa, sale), (xa, ym), (xb, ym), (xb, entra)])
        derecha = cb.cx > ca.cx
        lado_a = ca.r if derecha else ca.x
        for xb in xs_b:
            if (xb > lado_a) == derecha:
                cands.append([(lado_a, ca.cy), (xb, ca.cy), (xb, entra)])
        lado_b = cb.x - 2 if derecha else cb.r + 2
        for xa in xs_a:
            if (xa < lado_b) == derecha:
                cands.append([(xa, sale), (xa, cb.cy), (lado_b, cb.cy)])
        y1, y2 = (ca.b + 20, cb.y - 20) if baja else (ca.y - 20, cb.b + 20)
        # por una calle, cada flecha su carril: el centro y, si está ocupado, a 10 a un lado o al otro (a 6 en una calle
        # estrecha), siempre a 6 o más de las cajas (pegado a una, se confunde con su borde)
        for dx in (0, -10, 10, -6, 6):
            for xs in calles:
                medio = getattr(calles, 'medio', {}).get(xs, 99)
                if abs(dx) > medio - 6 or (abs(dx) == 6 and medio - 10 >= 6):
                    continue
                for xa in xs_a:
                    for xb in xs_b:
                        cands.append([(xa, sale), (xa, y1), (xs + dx, y1), (xs + dx, y2), (xb, y2), (xb, entra)])
    # por un carril a la derecha de las cajas, cada flecha el suyo, a 12 de la anterior
    for j in range(8):
        xm = margen + 16 + 12 * j
        if xm > W - 14:
            break
        for ya in (ca.cy, ca.cy - 12, ca.cy + 12):
            for yb in (cb.cy, cb.cy - 12, cb.cy + 12):
                if xm > max(ca.r, cb.r) + 8:
                    cands.append([(ca.r, ya), (xm, ya), (xm, yb), (cb.r + 2, yb)])

    def largo(p):
        return sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(p, p[1:])) + 48 * (len(p) - 2)
    return sorted(cands, key=largo), largo


def ruta_libre(p, propias, cajas, usados, cruzar=False):
    """Que el camino p no pase por otra caja ni toque otra flecha; con cruzar, puede cruzar otra en ángulo recto."""
    otros = [c for n, c in cajas.items() if n not in propias]
    tramos = list(zip(p, p[1:]))
    if any(seg_rect(a, b, 4).corta(o) for a, b in tramos for o in otros):
        return False
    vertical = lambda a, b: a[0] == b[0]
    return not any(seg_rect(a, b, 6).corta(seg_rect(c, d, .5)) for a, b in tramos for c, d in usados
                   if not (cruzar and vertical(a, b) != vertical(c, d)
                           and not seg_rect(a, b, 6).corta(seg_rect(c, c, .5)) and not seg_rect(a, b, 6).corta(seg_rect(d, d, .5))))


class Calles(list):
    """Los centros de las calles, con medio[x]: la mitad del hueco más estrecho de esa calle."""


def calles_de(cajas):
    """Las calles verticales: el centro del hueco entre dos cajas vecinas de una misma fila."""
    v = list(cajas.values())
    huecos = [((c.r + d.x) / 2, (d.x - c.r) / 2) for c in v for d in v if c.y == d.y and d.x > c.r
              and not any(e.y == c.y and c.r < e.x < d.x for e in v)]
    out = Calles(sorted({x for x, _ in huecos}))
    out.medio = {x: min(h for y, h in huecos if y == x) for x in out}
    return out


def enrutar_v(flechas, cajas, W, etq, usados0=(), bordes=(), fuera=lambda f: False):
    """Un camino para cada flecha, en orden; devuelve los caminos y su coste (lo que mide la colocación). Con etiqueta,
    mejor un camino que le deje sitio junto a un tramo (etq(f): su ancho y su alto). usados0: tramos ya puestos;
    bordes: zonas, cuyos carriles van por fuera; fuera(f): la flecha va por un carril a la derecha (una vuelta)."""
    usados, caminos, coste = list(usados0), [], 0
    calles = calles_de(cajas)

    def sitio(f, p, segs):
        w, h = etq(f)
        return any(c.x >= 4 and c.r <= W - 4 and not any(c.corta(o.mas(4)) for o in cajas.values())
                   and not any(c.corta(seg_rect(a, b, 5.5)) for a, b in segs) for c in sitios_etiqueta(p, w, h))

    def cabe(f, p):
        """Que su etiqueta tenga sitio, y que no se lo quite a las de las flechas ya puestas."""
        segs = usados + list(zip(p, p[1:]))
        return all(sitio(g, q, segs) for g, q in zip(flechas, caminos + [p]) if g['etiqueta'])

    for f in flechas:
        ca, cb = cajas[f['de']], cajas[f['a']]
        # los carriles, a la derecha de las cajas que hay entre las dos filas
        y0, y1 = min(ca.y, cb.y), max(ca.b, cb.b)
        derecha = max([c.r for c in cajas.values() if c.b >= y0 and c.y <= y1] + [z.r for z in bordes if z.b >= y0 and z.y <= y1])
        cands, largo = rutas_v(ca, cb, W, calles, derecha)
        if fuera(f):
            cands = [p for p in cands if len(p) == 4 and p[1][0] >= derecha]
        libres = [p for p in cands if ruta_libre(p, (f['de'], f['a']), cajas, usados)]
        pts = next((p for p in libres if cabe(f, p)), None) if etq else (libres[0] if libres else None)
        k = largo(pts) if pts else 0
        if pts is None and libres:
            pts, k = libres[0], largo(libres[0]) + 150
        if pts is None:     # si no hay otro, uno que cruce otra flecha en ángulo recto (lejos de sus extremos)
            pts = next((p for p in cands if ruta_libre(p, (f['de'], f['a']), cajas, usados, True)), None)
            k = largo(pts) + 300 if pts else 0
        if pts is None:
            pts, k = (cands[-1] if cands else [(ca.cx, ca.b), (cb.cx, cb.y - 2)]), 2000
        usados.extend(zip(pts, pts[1:]))
        caminos.append(pts)
        coste += k
    return caminos, coste


def trozos(m, ids):
    """Los nodos de una zona, partidos en trozos: los de cada zona de dentro (seguidos, con su nombre) y los demás."""
    subz = sorted(m.get('subzonas', []), key=lambda z: -len(z[1]))
    out, i = [], 0
    while i < len(ids):
        sz = next(((nom, s) for nom, s in subz if s and ids[i:i + len(s)] == s and len(s) < len(ids)), None)
        if sz:
            out.append(sz)
            i += len(sz[1])
            continue
        if out and not out[-1][0]:
            out[-1][1].append(ids[i])
        else:
            out.append(('', [ids[i]]))
        i += 1
    return out


T_SUB = 20      # el alto de la pestaña de una zona de dentro, fuera del eje


def a_carpeta(m, L, flechas, marcos=()):
    """Fuera del eje, una flecha a una zona (decisión 420) se enruta a su paso de en medio y se corta donde entra en
    la carpeta de la zona (la de dentro, de L.dentro_pend; la de primer nivel, de marcos: [(nombre, rect)]); sin
    carpeta dibujada, se queda en ese paso."""
    rcs = {nombre: R(r.x, r.y + T, r.w, r.h - T) for _, r, nombre, T in L.dentro_pend}
    rcs.update({nombre: r for nombre, r in marcos if nombre not in rcs})
    out = []
    for f in flechas:
        if f['a'] in m.get('corchetes', {}):
            nombre, ids = m['corchetes'][f['a']]
            medio = ids[len(ids) // 2]
            out.append(dict(f, a=medio, zona=f['a'], zona_rc=rcs.get(nombre)) if nombre in rcs else dict(f, a=medio))
        else:
            out.append(f)
    return out


def recortar(pts, r):
    """El camino hasta donde entra en el rectángulo r, a 2 de su borde; si no entra desde fuera, entero."""
    fuera = lambda p: not (r.x < p[0] < r.r and r.y < p[1] < r.b)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        if not fuera(a):
            continue
        if a[0] == b[0] and r.x < a[0] < r.r:
            for yb in (r.y, r.b):
                if min(a[1], b[1]) <= yb <= max(a[1], b[1]) and a[1] != yb:
                    return pts[:i + 1] + [(a[0], yb - 2 if b[1] > a[1] else yb + 2)]
        if a[1] == b[1] and r.y < a[1] < r.b:
            for xb in (r.x, r.r):
                if min(a[0], b[0]) <= xb <= max(a[0], b[0]) and a[0] != xb:
                    return pts[:i + 1] + [(xb - 2 if b[0] > a[0] else xb + 2, a[1])]
    return pts


def rejilla_v(m, L):
    """Vertical para arquitectura y piezas: cada zona, una banda; dentro, sus nodos en filas de hasta tres cajas, tantas
    como quepan con su nombre entero (el detalle puede ir en dos líneas). Si dos cajas de una zona se unen con una
    flecha con etiqueta, el hueco entre columnas deja sitio a la etiqueta. Dentro de cada zona, las cajas se colocan
    donde sus flechas salgan más cortas (a igualdad, en el orden de los datos): rectas si se miran, en L o en Z por los
    huecos si no, por una calle entre columnas y, si no hay otro camino, por el margen derecho."""
    L.pendientes = []
    L.partir_nombres = True
    flechas = [f for f in m['flechas'] if f['de'] != 'inicio']
    etq = lambda f: (L.ancho_etq(f), L.fe + 8)
    zonas = bool(m['zonas'])
    xi = 24 if zonas else 16
    dentro = L.W - 2 * xi

    def reparto(ids, k, partir):
        """Hueco entre columnas, ancho, líneas del nombre y del detalle con k cajas por fila; None si algo no cabe.
        Con partir, un nombre que no cabe va en dos líneas."""
        gx = 24
        if k > 1:
            gx = max([gx] + [L.ancho_etq(f) + 24 for f in flechas if f['etiqueta'] and f['de'] in ids and f['a'] in ids])
        w = (dentro - gx * (k - 1)) / k
        if k == 1:
            w = min(dentro, max([L.medida_nodo(n) for n in ids] + [160]))
        try:
            margen = 16 + (12 if L.croqueta else 0)      # el de Lienzo.nodo, que parte el nombre
            nombres = max(1 if L.medida_nodo(n, sub=False) <= w else
                          len(L.partir(L.m['nodos'][n]['nombre'], w - margen, L.fn, K_NEGRITA)) if partir else 9 for n in ids)
            lineas = max(L.lineas_sub(n, w) for n in ids)
        except Error:
            return None
        return (gx, w, nombres, lineas) if lineas <= 2 and nombres <= 2 else None

    grupos_z = grupos_zonas(m)
    y = 16
    hueco_fila, bandas, huecos, cadenas, grupos, subs = 40, [], [], [], [], []
    for gi, (nombre, ids_z) in enumerate(grupos_z):
        y0 = y
        # arriba, el sitio del nombre de la zona; sin zona, el de la etiqueta de la flecha que llega de la de encima
        y += 32 if nombre else 24 if gi else 0
        # una zona de dentro, su trozo con su carpeta (opción B del propietario)
        partes = trozos(m, ids_z) if nombre else [('', ids_z)]
        for pi, (sub, ids) in enumerate(partes):
            if pi:
                y += hueco_fila
            if sub:
                y += T_SUB + 6
            # tres por fila, dos, dos con algún nombre en dos líneas, o una
            # plegadas, tres por fila aunque algún nombre vaya en dos líneas: compactas
            intentos = [(k, p) for k, p in ((3, False), (3, L.plegadas), (2, False), (2, True), (1, False)) if k <= len(ids)]
            k, r = next(((k, x) for k, p in intentos for x in [reparto(ids, k, p)] if x), (0, None))
            if r is None:
                raise Error(f'fallo de la skill: los nodos de «{sub or nombre or "fuera de las zonas"}» no caben en la vertical')
            gx, w, nombres, lineas = r
            h = L.alto + L.pnn * (nombres - 1) + (0 if L.plegadas else L.ps * (lineas - 1))
            # una cadena (cada nodo de la zona, con flecha al siguiente): en serpentina, en el orden de la zona
            cadena = k > 1 and all(any(f['de'] == a and f['a'] == b for f in flechas) for a, b in zip(ids, ids[1:]))
            col = lambda i: (k - 1 - i % k) if cadena and (i // k) % 2 else i % k
            huecos.append([R(xi + col(i) * (w + gx), y + (i // k) * (h + hueco_fila), w, h) for i in range(len(ids))])
            cadenas.append(cadena)
            grupos.append((sub or nombre, ids))
            y1 = y
            y += ((len(ids) + k - 1) // k) * (h + hueco_fila) - hueco_fila
            if sub:
                subs.append((sub, R(xi - 8, y1 - T_SUB - 6, dentro + 16, y + 8 - (y1 - T_SUB - 6))))
                y += 8
        if nombre:
            bandas.append((nombre, R(8, y0, L.W - 16, y + 16 - y0)))
        y += (16 if nombre else 8) + (24 if gi < len(grupos_z) - 1 else 0)
    y_fin = y - 8
    # Colocación: la de las cajas de cada zona con las flechas más cortas y con sitio para sus etiquetas (a igualdad,
    # en el orden de los datos). Todas las zonas a la vez si las combinaciones son pocas; si no, zona a zona.
    def coste(puestas, perms, rapido=False):
        fs = [f for f in flechas if f['de'] in puestas and f['a'] in puestas]
        return enrutar_v(fs, puestas, L.W, None if rapido else etq)[1] + 4 * sum(abs(p[i] - i) for p in perms for i in range(len(p)))

    def mejor(cands, perms):
        """La de menor coste: primero sin mirar las etiquetas (rápido) y, entre las doce mejores, mirándolas."""
        cands = sorted(cands, key=lambda c: coste(c, perms(c), True))[:12]
        return min(cands, key=lambda c: coste(c, perms(c)))

    def colocar(base, gs, perms):
        out = dict(base)
        for ((_, ids), sitios), perm in zip(gs, perms):
            out.update({n: sitios[perm[i]] for i, n in enumerate(ids)})
        return out

    gs = list(zip(grupos, huecos))
    opciones = [[tuple(range(len(ids)))] if cad or len(ids) > 7 else list(permutations(range(len(ids))))
                for ids, cad in zip((g[1] for g in grupos), cadenas)]
    total = 1
    for o in opciones:
        total *= len(o)
    if total <= 150 and len(grupos) > 1:
        orden = lambda pu: [tuple(sorted(range(len(ids)), key=lambda i: pu[ids[i]].y * 1000 + pu[ids[i]].x)) for _, ids in grupos]
        puestas = mejor([colocar({}, gs, perms) for perms in product(*opciones)], orden)
    else:
        puestas = {}
        for g, ops in zip(gs, opciones):
            ids = g[0][1]
            puestas = mejor([colocar(puestas, [g], [perm]) for perm in ops],
                            lambda pu: [tuple(sorted(range(len(ids)), key=lambda i: pu[ids[i]].y * 1000 + pu[ids[i]].x))])
    for n in m['orden']:
        L.nodo(n, puestas[n])
    L.H = L.notas(y_fin + 32) + 8
    primero = {sub: ids for sub, ids in grupos}
    for sub, rc in subs:
        L.carpeta_dentro(rc, sub, T_SUB, alt=min((L.cajas[n] for n in primero[sub]), key=lambda c: (c.y, c.x)))
    flechas = a_carpeta(m, L, flechas, bandas)
    for f, pts in zip(flechas, enrutar_v(flechas, L.cajas, L.W, etq)[0]):
        L.flecha(f, pts)
    # el nombre de cada zona, arriba a la derecha; si una flecha lo cruza, donde no (Lienzo.nombres)
    for nombre, rc in bandas:
        L.zona(rc, nombre, derecha=True)
    L.acabar()


def marcos_fila(m, L):
    """Las carpetas en la fila horizontal (decisión 431: las carpetas son concepto, también en horizontal): cada zona,
    un marco alrededor de sus cajas, las de dentro antes y dentro de la suya. Si un marco abarcaría una caja de otra
    zona, la fila no sabe dibujarlo: error (la horizontal va entonces por bloques)."""
    hechos, T = {}, 30

    def marco(nombre, ids, dentro):
        cs = [L.cajas[n] for n in ids if n in L.cajas] + [hechos[z] for z in hechos if set(sub_ids[z]) <= set(ids) and z != nombre]
        if not cs:
            return None
        pad, arriba = (6, 24) if dentro else (10, T)
        x0, y0 = min(c.x for c in cs) - pad, min(c.y for c in cs) - arriba
        r = R(x0, y0, max(c.r for c in cs) + pad - x0, max(c.b for c in cs) + pad - y0)
        if any(r.corta(c) for n, c in L.cajas.items() if n not in ids):
            raise Error(f'la fila no sabe dibujar la carpeta «{nombre}» sin abarcar cajas de otra')
        if r.x < 4 or r.y < 4:
            raise Error(f'la fila no sabe dibujar la carpeta «{nombre}» dentro del dibujo')
        if r.r > L.W - 4:
            raise Error(f'no cabe en horizontal ({r.r + 4:.0f} > {L.W})')
        hechos[nombre] = r
        return r
    sub_ids = {nombre: ids for nombre, ids in m.get('subzonas', []) + m['zonas']}
    for nombre, ids in m.get('subzonas', []):
        r = marco(nombre, ids, True)
        if r:
            L.carpeta_dentro(r, nombre, 20)
    for nombre, ids in m['zonas']:
        r = marco(nombre, ids, False)
        if r:
            L.zona(r, nombre)
    L.H = max([L.H] + [r.b + 16 for r in hechos.values()])


def fila(m, L):
    """Horizontal para estados y proceso: el camino en una fila de cajas del mismo ancho, con flechas rectas entre
    vecinas si sus etiquetas caben; si no, esa ida va por encima y su vuelta por debajo. Las vueltas que hace Claude, por
    arriba; las vueltas largas, por carriles debajo; las salidas, en una segunda fila, y las notas a su derecha."""
    L.pendientes = []
    prin = principales(m)
    lados = [n for n in m['orden'] if n not in prin]
    pos = {n: i for i, n in enumerate(prin)}
    if any(f['de'] in lados and f['a'] in lados for f in m['flechas']):
        # la segunda fila solo cuelga del camino: entre dos de sus cajas no hay por dónde (se ve la vertical)
        raise Error('no cabe en horizontal: una flecha une dos cajas de la segunda fila')
    vecinas = [f for f in m['flechas'] if f['de'] in pos and f['a'] in pos and abs(pos[f['a']] - pos[f['de']]) == 1]
    largas = [f for f in m['flechas'] if f['de'] in pos and f['a'] in pos and abs(pos[f['a']] - pos[f['de']]) > 1]
    bucles = [f for f in vecinas if 'vuelta' in f['clases'] and pos[f['a']] < pos[f['de']]]
    rectas = [f for f in vecinas if f not in bucles]
    pares = {(f['de'], f['a']) for f in rectas}
    n = len(prin)

    etq = L.ancho_etq

    del_hueco = [[f for f in rectas if min(pos[f['de']], pos[f['a']]) == i] for i in range(n - 1)]
    recto = [max([36] + [etq(f) + 24 for f in fs]) for fs in del_hueco]
    arco = [40 if any(f['etiqueta'] for f in fs) else 36 for fs in del_hueco]
    hay_ini = any(f['de'] == 'inicio' for f in m['flechas'])

    def total(ws, modos, x0):
        return x0 + sum(ws) + sum(recto[i] if modos[i] == 'r' else arco[i] for i in range(n - 1)) + 16

    # Anchos: con el detalle en una línea, uno igual para toda la fila o cada caja el suyo; solo si no cabe, el detalle
    # en dos. Gana la opción con más flechas rectas (las que no caben, en arco); a igualdad, la primera.
    entero = [L.medida_nodo(x) for x in prin]
    partido = [max(L.medida_nodo(x, sub=False), min(L.medida_nodo(x), ancho_texto(m['nodos'][x]['sub'], L.fs, K_MONO) / 2 + 48)) for x in prin]
    mejor = None
    for grupo in (([max([150] + entero)] * n, [max([104] + entero)] * n, [max(104, w) for w in entero]),
                  ([max([150] + partido)] * n, [max([104] + partido)] * n, [max(104, w) for w in partido])):
        for ws in grupo:
            modos = ['r'] * (n - 1)
            while total(ws, modos, 16) > L.W and any(modos[i] == 'r' and recto[i] > arco[i] for i in range(n - 1)):
                i = max((i for i in range(n - 1) if modos[i] == 'r'), key=lambda i: recto[i] - arco[i])
                modos[i] = 'a'
            if total(ws, modos, 16) <= L.W and (mejor is None or modos.count('r') > mejor[1].count('r')):
                mejor = (ws, modos)
        if mejor:
            break
    if mejor is None:
        raise Error(f'no cabe en horizontal ({total(ws, modos, 16):.0f} > {L.W})')
    ws, modos = mejor
    x0 = 48 if hay_ini and total(ws, modos, 48) <= L.W else 16     # el punto de inicio, a la izquierda si cabe
    huecos = [recto[i] if modos[i] == 'r' else arco[i] for i in range(n - 1)]
    extra = (L.W - total(ws, modos, x0)) / max(1, len(huecos))      # el sobrante, repartido entre los huecos
    huecos = [h + min(extra, 48) for h in huecos]
    lineas = max(L.lineas_sub(x, w) for x, w in zip(prin, ws))
    alto = L.alto + (0 if L.plegadas else L.ps * (lineas - 1))
    arriba = any(modos[min(pos[f['de']], pos[f['a']])] == 'a' and pos[f['a']] > pos[f['de']] for f in rectas if f['etiqueta'])
    abajo_arcos = any(modos[min(pos[f['de']], pos[f['a']])] == 'a' and pos[f['a']] < pos[f['de']] for f in rectas if f['etiqueta'])
    y = 24 + (40 if m['opciones']['carriles'] else 0) + (32 if m['zonas'] else 0)    # sitio para las pestañas
    if m['opciones']['carriles']:
        L.carril(16, 36, L.W - 32, 'CAMINO')
    # la vuelta de Claude, por encima de los arcos de su hueco si los hay
    alto_bucle = 70 if any(modos[min(pos[f['de']], pos[f['a']])] == 'a' for f in bucles) else 44
    yn = y + (alto_bucle + 36 if bucles else 40 if arriba else 0)
    x = x0 + max(0, (L.W - 16 - x0 - sum(ws) - sum(huecos)) / 2)
    for i, (nid, w) in enumerate(zip(prin, ws)):
        L.nodo(nid, R(x, yn, w, alto))
        x += w + (huecos[i] if i < len(huecos) else 0)
    yb = yn + alto
    y0c = yb + (64 if abajo_arcos else 28)
    carriles_y = [y0c + 18 * k for k in range(len(largas))]
    ys = (carriles_y[-1] + 40) if carriles_y else y0c + 44
    usados = []                     # lo ya puesto en la segunda fila: (x, ancho); ninguna caja pisa a otra
    for nid in lados:
        origen = next((f['de'] for f in m['flechas'] if f['a'] == nid and f['de'] in L.cajas), None) or             next((f['a'] for f in m['flechas'] if f['de'] == nid and f['a'] in L.cajas), prin[0])
        nd = m['nodos'][nid]
        ws = L.medida_nodo(nid, 120) if 'final' not in nd['clases'] else 160
        libre = lambda x_: 16 <= x_ <= L.W - 16 - ws and all(x_ + ws + 24 <= u or u + wu + 24 <= x_ for u, wu in usados)
        quiere = max(16, min(L.cajas[origen].cx - ws / 2, L.W - 16 - ws))
        sitios = [x_ for x_ in sorted({quiere} | {u + wu + 24 for u, wu in usados} | {u - ws - 24 for u, wu in usados}) if libre(x_)]
        if not sitios:
            raise Error(f'no cabe en horizontal: «{nd["nombre"]}» no tiene sitio en la segunda fila')
        xx = min(sitios, key=lambda x_: abs(x_ - quiere))
        usados.append((xx, ws))
        L.nodo(nid, R(xx, ys, ws, L.alto if 'final' not in nd['clases'] else 72))
    marcos_fila(m, L)
    abajo = {}
    for f in largas + [f for f in m['flechas'] if f['a'] in lados or f['de'] in lados]:
        if f['de'] == 'inicio':
            continue
        k = f['de'] if f['de'] in pos else f['a']
        abajo.setdefault(k, []).append(id(f))
        if f in largas:
            abajo.setdefault(f['a'], []).append(id(f))

    def x_puerto(k, f):
        lista, c = abajo[k], L.cajas[k]
        return c.x + c.w * (lista.index(id(f)) + 1) / (len(lista) + 1)

    for f in m['flechas']:
        a, b = f['de'], f['a']
        if a == 'inicio':
            c = L.cajas[b]
            if x0 == 48:
                L.fondo.append(f'<circle class="d-ini" cx="20" cy="{c.cy:g}" r="6"/>')
                L.flecha(f, [(26, c.cy), (c.x - 2, c.cy)])
            else:
                L.fondo.append(f'<circle class="d-ini" cx="{c.x + 24:g}" cy="{c.y - 30:g}" r="6"/>')
                L.flecha(f, [(c.x + 24, c.y - 24), (c.x + 24, c.y - 2)])
        elif f in bucles:   # la vuelta de Claude: sube, cruza por arriba y baja a su vecina
            ca, cb = L.cajas[a], L.cajas[b]
            yl = yn - alto_bucle
            L.flecha(f, [(ca.cx, ca.y), (ca.cx, yl), (cb.cx, yl), (cb.cx, cb.y - 2)])
        elif f in vecinas:
            ca, cb = L.cajas[a], L.cajas[b]
            ida = pos[b] > pos[a]
            if modos[min(pos[a], pos[b])] == 'a' and f['etiqueta']:
                if ida:
                    ya = ca.y - 26
                    L.flecha(f, [(ca.r - 20, ca.y), (ca.r - 20, ya), (cb.x + 20, ya), (cb.x + 20, cb.y - 2)])
                else:
                    ya = ca.b + 26
                    L.flecha(f, [(ca.x + 20, ca.b), (ca.x + 20, ya), (cb.r - 20, ya), (cb.r - 20, cb.b + 2)])
            else:
                dy = (-14 if ida else 14) if (b, a) in pares else 0
                L.flecha(f, [(ca.r, ca.cy + dy), (cb.x - 2, cb.cy + dy)] if ida else [(ca.x, ca.cy + dy), (cb.r + 2, cb.cy + dy)])
        elif f in largas:
            yc = carriles_y[largas.index(f)]
            xa, xb = x_puerto(a, f), x_puerto(b, f)
            L.flecha(f, [(xa, L.cajas[a].b), (xa, yc), (xb, yc), (xb, L.cajas[b].b + 2)])
        elif a in pos:
            ca, cb = L.cajas[a], L.cajas[b]
            xa = x_puerto(a, f)
            if cb.x + 12 <= xa <= cb.r - 12:
                L.flecha(f, [(xa, ca.b), (xa, cb.y - 2)])
            else:
                ym = cb.y - 24
                L.flecha(f, [(xa, ca.b), (xa, ym), (cb.cx, ym), (cb.cx, cb.y - 2)])
        else:
            ca, cb = L.cajas[a], L.cajas[b]
            xb = x_puerto(b, f)
            L.flecha(f, [(ca.cx, ca.y), (ca.cx, ca.y - 20), (xb, ca.y - 20), (xb, cb.b + 2)] if not (ca.x + 12 <= xb <= ca.r - 12)
                     else [(xb, ca.y), (xb, cb.b + 2)])
    y_fin = max(c.b for c in L.cajas.values())
    # las notas, a la derecha de las salidas, en el hueco bajo el flujo, si caben sin tocar ninguna flecha; si no, debajo
    xn = max([L.cajas[x].r for x in lados] + [0]) + 32 if lados else 16
    wn = L.W - 16 - xn
    fx = TAM_NOTA['amplio'][1]       # cabe con el tamaño amplio: así caben los tres
    pide = max([ancho_texto(t, fx) + 24 for c, t in m['notas']] + [0])   # la cabecera puede ir en dos líneas
    al_lado = False
    if m['notas'] and L.hueco and wn >= pide:
        try:
            caja = R(xn, ys, wn, notas_svg(m, L.o, wn, xn, ys)[1]['amplio'])
            al_lado = not any(caja.mas(4).corta(seg_rect(p, q)) for p, q in L.segs)
        except Error:
            pass
    if al_lado:
        L.H = max(y_fin, L.notas(ys, xn, wn) - 8) + 16
    else:
        L.H = L.notas(y_fin + 28) + 8
    L.acabar()


def rejilla(m, L):
    """Horizontal para arquitectura y piezas: cada zona, una columna; sus nodos, apilados."""
    L.pendientes = []
    grupos = [(nombre, ids) for nombre, ids in m['zonas']]
    sueltos = [n for n in m['orden'] if not any(n in ids for _, ids in grupos)]
    if sueltos:
        grupos.append(('', sueltos))
    if len(m['zonas']) <= 1 and len(grupos[0][1]) > 3:  # una zona grande: en filas de tres, y lo de fuera, debajo
        ids = grupos[0][1]
        return rejilla_filas(m, L, [(grupos[0][0] if i == 0 else '', ids[i:i + 3]) for i in range(0, len(ids), 3)])
    etq = max([L.ancho_etq(f) for f in m['flechas']] + [40])
    hueco = max(80, etq + 32)
    anchos = [max(L.medida_nodo(n, 160) for n in ids) for _, ids in grupos]
    total = 16 + sum(w + 48 for w in anchos) + hueco * (len(grupos) - 1) + 16
    if total > L.W:
        raise Error(f'no cabe en horizontal ({total:.0f} > {L.W})')
    x, alto = 16, L.alto
    paso = alto + 60
    # cada columna, sus trozos; una zona de dentro, con su carpeta (y, si empieza la columna, más abajo: su pestaña)
    cols = []
    for (nombre, ids), w in zip(grupos, anchos):
        ys, subs, yy = {}, [], 56
        for sub, tr in (trozos(m, ids) if nombre else [('', ids)]):
            if sub and yy == 56:
                yy += T_SUB + 4
            for n in tr:
                ys[n] = yy
                yy += paso
            if sub:
                subs.append((sub, tr))
                yy += 8
        cols.append((ys, subs, yy - paso + alto))
    fondo = max(c[2] for c in cols)
    marcos = []
    for (nombre, ids), w, (ys, subs, _) in zip(grupos, anchos, cols):
        if nombre:
            marcos.append((nombre, R(x, 16, w + 48, fondo + 24 - 16)))
            L.zona(marcos[-1][1], nombre)
        for n in ids:
            L.nodo(n, R(x + 24, ys[n], w, alto))
        for sub, tr in subs:
            y1 = ys[tr[0]] - T_SUB - 6
            L.carpeta_dentro(R(x + 16, y1, w + 16, ys[tr[-1]] + alto + 8 - y1), sub, T_SUB, alt=L.cajas[tr[0]])
        x += w + 48 + hueco
    y_fin = fondo + 32
    L.H = L.notas(y_fin + 16) + 8
    enrutar(dict(m, flechas=a_carpeta(m, L, m['flechas'], marcos)), L)
    L.acabar()


def rejilla_filas(m, L, grupos):
    anchos = max(L.medida_nodo(n, 200) for _, ids in grupos for n in ids)
    etq = max([L.ancho_etq(f) for f in m['flechas']] + [40])
    hueco = max(80, etq + 32)
    w = min(anchos, (L.W - 64 - 2 * hueco) / 3)
    alto = L.alto
    paso = alto + 60
    # una zona de dentro cuyos nodos van seguidos en una fila: su carpeta (en la primera fila, más abajo: su pestaña)
    subs = [(sub, tr) for sub, tr in trozos(m, [n for _, ids in grupos for n in ids]) if sub]
    fila_de = {n: k for k, (_, ids) in enumerate(grupos) for n in ids}
    subs = [(sub, tr) for sub, tr in subs if len({fila_de[n] for n in tr}) == 1]
    y = 64 + (T_SUB + 4 if any(fila_de[tr[0]] == 0 for _, tr in subs) else 0)
    for nombre, ids in grupos:
        for i, n in enumerate(ids):
            L.nodo(n, R(40 + i * (w + hueco), y, w, alto))
        y += paso
    for sub, tr in subs:
        a, b = L.cajas[tr[0]], L.cajas[tr[-1]]
        L.carpeta_dentro(R(a.x - 8, a.y - T_SUB - 6, b.r - a.x + 16, alto + T_SUB + 14), sub, T_SUB, alt=a)
    marcos = []
    if m['zonas']:
        marcos.append((m['zonas'][0][0], R(16, 16, L.W - 32, y - paso + alto + 24)))
        L.zona(marcos[0][1], m['zonas'][0][0])
    y_fin = y - paso + alto + 40
    fuera = [n for n in m['orden'] if n not in L.cajas]
    for i, n in enumerate(fuera):
        wf = L.medida_nodo(n, 200)
        L.nodo(n, R(L.W / 2 - wf / 2, y_fin + 32, wf, alto))
        y_fin += 32 + alto
    L.H = L.notas(y_fin + 24) + 8
    enrutar(dict(m, flechas=a_carpeta(m, L, m['flechas'], marcos)), L)
    L.acabar()


def enrutar(m, L):
    """Une cada par de nodos: recto si comparten columna o fila; si no, en L por el lado que no tropiece."""
    for f in m['flechas']:
        if f['de'] == 'inicio':
            continue
        ca, cb = L.cajas[f['de']], L.cajas[f['a']]
        otros = [c for n, c in L.cajas.items() if n not in (f['de'], f['a'])]
        limpia = lambda p: not any(seg_rect(a, b, 4).corta(o) for a, b in zip(p, p[1:]) for o in otros)
        sx = max(ca.x, cb.x), min(ca.r, cb.r)
        sy = max(ca.y, cb.y), min(ca.b, cb.b)
        if sx[1] - sx[0] >= 24:
            x = (sx[0] + sx[1]) / 2
            pts = [(x, ca.b), (x, cb.y - 2)] if cb.y > ca.b else [(x, ca.y), (x, cb.b + 2)]
        elif sy[1] - sy[0] >= 24:
            y = (sy[0] + sy[1]) / 2
            pts = [(ca.r, y), (cb.x - 2, y)] if cb.x > ca.r else [(ca.x, y), (cb.r + 2, y)]
        else:
            ida = [(ca.r if cb.cx > ca.cx else ca.x, ca.cy), (cb.cx, ca.cy), (cb.cx, cb.y - 2 if cb.y > ca.cy else cb.b + 2)]
            vuelta = [(ca.cx, ca.b if cb.cy > ca.cy else ca.y), (ca.cx, cb.cy), (cb.x - 2 if cb.x > ca.cx else cb.r + 2, cb.cy)]
            pts = ida if limpia(ida) else vuelta if limpia(vuelta) else None
        if pts is None or not limpia(pts):    # (474) ninguna flecha por debajo de una caja: rodea por un hueco libre
            pts = next((p for p in rodeos(ca, cb, list(L.cajas.values()), L.W) if limpia(p)), pts or ida)
        L.flecha(f, pts)


def huecos(cs, a, b, eje):
    """Los centros de los huecos libres entre a y b en un eje ('x' o 'y'): donde no hay ninguna caja de cs."""
    lo, hi = min(a, b), max(a, b)
    tramos = sorted((c.x, c.r) if eje == 'x' else (c.y, c.b) for c in cs)
    out, ini = [], lo
    for t0, t1 in tramos:
        if t1 <= ini:
            continue
        if t0 > ini and t0 - ini >= 16:
            out.append((ini + min(t0, hi)) / 2)
        ini = max(ini, t1)
        if ini >= hi:
            break
    if ini < hi and hi - ini >= 16:
        out.append((ini + hi) / 2)
    return [v for v in out if lo < v < hi]


def rodeos(ca, cb, cs, W=None):
    """Caminos de ca a cb por un hueco libre: en Z, por una columna vacía entre las dos o por una fila vacía; en la
    misma columna, en U por el hueco de al lado (a la derecha o a la izquierda). Los más cortos primero."""
    out = []
    if max(ca.x, cb.x) < min(ca.r, cb.r):     # la misma columna: por el hueco de la derecha o el de la izquierda
        r_, x_ = max(ca.r, cb.r), min(ca.x, cb.x)
        y0, y1 = min(ca.y, cb.y), max(ca.b, cb.b)
        fila = [c for c in cs if c.b > y0 and c.y < y1]
        der = min([c.x for c in fila if c.x >= r_], default=(W or r_ + 48) - 8)
        izq = max([c.r for c in fila if c.r <= x_], default=8)
        yb = cb.cy
        if der - r_ >= 16:
            xm = (r_ + der) / 2 if der - r_ < 32 else r_ + 10      # dentro de su carpeta: más cerca de la caja que del borde
            out.append([(ca.r, ca.cy), (xm, ca.cy), (xm, yb), (cb.r + 2, yb)])
        if x_ - izq >= 16:
            xm = (x_ + izq) / 2 if x_ - izq < 32 else x_ - 10
            out.append([(ca.x, ca.cy), (xm, ca.cy), (xm, yb), (cb.x - 2, yb)])
    der = cb.cx > ca.cx
    xa, xb = (ca.r, cb.x - 2) if der else (ca.x, cb.r + 2)
    for xm in huecos(cs, ca.r if der else cb.r, cb.x if der else ca.x, 'x'):
        out.append([(xa, ca.cy), (xm, ca.cy), (xm, cb.cy), (xb, cb.cy)])
    baja = cb.cy > ca.cy
    ya, yb = (ca.b, cb.y - 2) if baja else (ca.y, cb.b + 2)
    for ym in huecos(cs, ca.b if baja else cb.b, cb.y if baja else ca.y, 'y'):
        out.append([(ca.cx, ya), (ca.cx, ym), (cb.cx, ym), (cb.cx, yb)])
    return sorted(out, key=_largo)


def pasos_secuencia(m):
    """Los mensajes de una secuencia con lo exterior en su momento (decisión 455): una salida de un actor, tras el
    último mensaje en que está él; una entrada, antes del primero. [(mensaje, None) o (None, exterior)]."""
    pasos = [(f, None) for f in m['flechas']]
    for e in m.get('exterior', []):
        toca = [i for i, (f, _) in enumerate(pasos) if f is not None and e['caja'] in (f['de'], f['a'])]
        i = (toca[-1] + 1 if toca else len(pasos)) if e['sentido'] == 'salida' else (toca[0] if toca else 0)
        pasos.insert(i, (None, e))
    return pasos


def secuencia(m, L):
    actores = m['orden']
    L.pendientes = []
    pasos = pasos_secuencia(m)
    fuera = [e for _, e in pasos if e]
    if fuera:                         # cada punto de fuera, un nodo: su bolita (o su icono) y quién está detrás
        L.m = dict(L.m, nodos=dict(L.m['nodos'], **{e['id']: {'id': e['id'], 'nombre': e['quien'], 'sub': '', 'chip': '',
                                                             'clases': {'fuera', e['es']}, 'lado_nombre': 'a'} for e in fuera}))
    if L.o == 'h':
        n = len(actores)
        # a la derecha de las columnas, el sitio de lo de fuera: su bolita y, encima, su nombre (455)
        RX = max([max(L.nombre_fuera(L.m['nodos'][e['id']])[1], 14) + 24 for e in fuera], default=0)
        paso_x = (L.W - 32 - RX) / n
        xs = [16 + paso_x * (i + .5) for i in range(n)]
        pos = dict(zip(actores, xs))
        y0, paso = 24 + L.alto + 32, 60
        H = y0 + paso * len(pasos) + 16
        for a in actores:
            w = min(paso_x - 16, L.medida_nodo(a, 120))
            L.fondo.append(f'<line class="d-vida" x1="{pos[a]:g}" y1="{24 + L.alto - 4:g}" x2="{pos[a]:g}" y2="{H - 8:g}" data-de="{a}" data-a="{a}"/>')
            L.nodo(a, R(pos[a] - w / 2, 24, w, L.alto - 4))
        xf = L.W - 16 - RX + 8           # la bolita, en el sitio de lo de fuera
        for i, (f, e) in enumerate(pasos):
            y = y0 + paso * i
            if e:                         # lo de fuera: de la columna de su actor a su bolita (o de ella a la columna)
                L.nodo(e['id'], R(xf, y - 7, 14, 14))
                x1 = pos[e['caja']]
                fl = dict(e['flecha'], de=e['caja'] if e['sentido'] == 'salida' else e['id'],
                          a=e['id'] if e['sentido'] == 'salida' else e['caja'])
                pts = [(x1 + 4, y), (xf, y)] if e['sentido'] == 'salida' else [(xf, y), (x1 + 6, y)]
                L.flecha(fl, pts, etiqueta=False)
                L.H = H
                w = L.ancho_etq(fl)
                L.pon_etiqueta(fl, fl['etiqueta'], R(x1 + 14, y - 8 - L.fe - 8, w, L.fe + 8), False)
                continue
            x1, x2 = pos[f['de']], pos[f['a']]
            s = 1 if x2 > x1 else -1
            L.flecha(f, [(x1 + 4 * s, y), (x2 - 6 * s, y)], etiqueta=False)
            t = f['etiqueta']
            claude = 'cursiva' in f['clases']
            w = L.ancho_etq(f)
            L.H = H
            xe = x1 + 14 if s == 1 else x1 - 14 - w
            L.pon_etiqueta(f, t, R(xe, y - 8 - L.fe - 8, w, L.fe + 8), claude)
            if f['estado']:
                xs_ = x2 + 12 if s == 1 else x2 - 12
                ancla = 'start' if s == 1 else 'end'
                L.nodos.append(f'<text class="d-sb d-estado" data-de="{f["de"]}" data-a="{f["a"]}" x="{xs_:g}" y="{y + 6 + L.fs:g}" font-size="{L.fs}" text-anchor="{ancla}">→ {escape(f["estado"])}</text>')
        L.H = L.notas(H + 8) + 8
        return
    # vertical: los actores arriba, en dos filas si hace falta, y cada mensaje una fila «de → a» con su verbo
    cols = 2
    w = (L.W - 32 - 16) / cols
    y = 16
    for i, a in enumerate(actores):
        L.nodo(a, R(16 + (i % cols) * (w + 16), y + (i // cols) * (L.alto + 8), w, L.alto - 4))
    y += ((len(actores) + cols - 1) // cols) * (L.alto + 8) + 16
    for i, (f, e) in enumerate(pasos):
        if e:                         # lo de fuera, en su momento: «actor → quien», con el color de lo exterior (455)
            f = dict(e['flecha'], de=e['caja'] if e['sentido'] == 'salida' else e['id'],
                     a=e['id'] if e['sentido'] == 'salida' else e['caja'])
        de, a = L.m['nodos'][f['de']]['nombre'], L.m['nodos'][f['a']]['nombre']
        claude = 'cursiva' in f['clases']
        color = f['color']
        cl = ('d-cl' if claude else 'd-etiqueta') + (f' d-b-{color}' if color else '')
        linea = f'{de} → {a}'
        if ancho_texto(linea, L.fs) > L.W - 72:
            raise Error(f'«{linea}» no cabe en la vertical')
        y1, y2 = y + round(16 * L.escala), y + round(34 * L.escala)
        o = [f'<g class="d-paso" data-de="{f["de"]}" data-a="{f["a"]}">',
             f'<text class="d-num d-etiqueta" x="16" y="{y1:g}" font-size="{L.fe}">{i + 1:02d}</text>',
             f'<text class="d-sb" x="56" y="{y1:g}" font-size="{L.fs}">{escape(linea)}</text>',
             f'<text class="{cl}" x="56" y="{y2:g}" font-size="{L.fc if claude else L.fe}">{escape(f["etiqueta"])}</text>']
        if f['estado']:
            o.append(f'<text class="d-sb" x="{L.W - 16:g}" y="{y2:g}" font-size="{L.fs}" text-anchor="end">→ {escape(f["estado"])}</text>')
        L.etiquetas.append(''.join(o) + '</g>')
        if e:                         # y su bolita (o su icono), al final de la fila: su nombre ya va en ella
            nd = L.m['nodos'][e['id']]
            nd['nombre'] = ''
            L.nodo(e['id'], R(L.W - 16 - 14, y1 - 11, 14, 14))
            nd['nombre'] = e['quien']
        y += round(46 * L.escala)
    L.H = L.notas(y + 8) + 8


def fases(m, L):
    L.pendientes = []
    ids = m['orden']
    if L.o == 'v':
        alto_h = L.alto0 + 4 if L.plegadas else L.alto1 + 4
        paso, y = alto_h + 16, 40
        for i, n in enumerate(ids):
            nd = m['nodos'][n]
            if i:
                L.flechas.append(f'<line class="d-regla d-fase" x1="28" y1="{y - paso + 9:g}" x2="28" y2="{y - 9:g}" data-de="{ids[i - 1]}" data-a="{n}"/>')
            foco = 'foco' in nd['clases']
            L.poner('nodo', n, R(8, y - 26, L.W - 16, alto_h))
            L.cajas[n] = R(8, y - 26, L.W - 16, alto_h)
            subs = L.partir(nd['sub'], L.W - 72, L.fs) if nd['sub'] and not L.plegadas else []
            o = [f'<g data-nodo="{n}" class="d-nodo d-hito{" foco" if foco else ""}"><rect class="d-caja d-toque" x="8" y="{y - 26:g}" width="{L.W - 16}" height="{alto_h}" rx="6"/>',
                 f'<circle class="d-punto" cx="28" cy="{y - 6:g}" r="{7 if foco else 5}"/>',
                 f'<text class="d-nn" x="52" y="{y:g}" font-size="{L.fn}">{escape(nd["nombre"])}</text>']
            for j, s in enumerate(subs[:1]):
                o.append(f'<text class="d-sb" x="52" y="{y + L.pn:g}" font-size="{L.fs}">{escape(s)}</text>')
            L.nodos.append(''.join(o) + '</g>')
            y += paso
        L.H = L.notas(y - 20) + 8
        return
    n = len(ids)
    paso = (L.W - 64) / (n - 1) if n > 1 else 0
    xs = [32 + paso * i for i in range(n)]
    w_hito = min(2 * paso - 24, L.W - 16)
    alto_arriba = max(len(L.partir(m['nodos'][nid]['nombre'], w_hito, L.fn, K_NEGRITA)) + (len(L.partir(m['nodos'][nid]['sub'], w_hito, L.fs)) if m['nodos'][nid]['sub'] and not L.plegadas else 0)
                      for nid in ids[::2])
    yl = 16 + 20 + L.pn * (alto_arriba - 1) + 24 + 14
    for i, nid in enumerate(ids):
        nd = m['nodos'][nid]
        w = min(2 * paso - 24, L.W - 16)
        nombre = L.partir(nd['nombre'], w, L.fn, K_NEGRITA)
        subs = L.partir(nd['sub'], w, L.fs) if nd['sub'] and not L.plegadas else []
        arriba = i % 2 == 0
        lineas = len(nombre) + len(subs)
        x = min(max(xs[i], 16 + w / 2), L.W - 16 - w / 2)
        if i:
            L.flechas.append(f'<line class="d-regla d-fase" x1="{xs[i - 1] + 9:g}" y1="{yl}" x2="{xs[i] - 9:g}" y2="{yl}" data-de="{ids[i - 1]}" data-a="{nid}"/>')
        foco = 'foco' in nd['clases']
        y_txt = (yl - 24 - L.pn * (lineas - 1)) if arriba else yl + 40
        top = (y_txt - 20) if arriba else yl - 14
        bot = (yl + 14) if arriba else y_txt + L.pn * (lineas - 1) + 8
        L.poner('nodo', nid, R(x - w / 2, top, w, bot - top))
        L.cajas[nid] = R(x - w / 2, top, w, bot - top)
        o = [f'<g data-nodo="{nid}" class="d-nodo d-hito{" foco" if foco else ""}"><rect class="d-caja d-toque" x="{x - w / 2:g}" y="{top:g}" width="{w:g}" height="{bot - top:g}" rx="6"/>',
             f'<circle class="d-punto" cx="{xs[i]:g}" cy="{yl}" r="{7 if foco else 5}"/>']
        k = 0
        for t in nombre:
            o.append(f'<text class="d-nn" x="{x:g}" y="{y_txt + L.pn * k:g}" font-size="{L.fn}" text-anchor="middle">{escape(t)}</text>')
            k += 1
        for t in subs:
            o.append(f'<text class="d-sb" x="{x:g}" y="{y_txt + L.pn * k:g}" font-size="{L.fs}" text-anchor="middle">{escape(t)}</text>')
            k += 1
        L.nodos.append(''.join(o) + '</g>')
    L.H = L.notas(max(c.b for c in L.cajas.values()) + 24) + 8


# ───────────────────────── el camino y lo que sale de él ─────────────────────────

def camino(m):
    """El camino (decisión 428: lo dicen las flechas): las flechas «flujo», si las hay; si no, el recorrido más largo
    hacia delante (en el orden, sin las vueltas) desde «inicio» o el primer nodo. Lo demás sale del camino."""
    nod = m['nodos']
    fl = [f for f in m['flechas'] if f['de'] in nod and f['a'] in nod and f['de'] != f['a']]
    if any('flujo' in f['clases'] for f in fl):
        en = {x for f in fl if 'flujo' in f['clases'] for x in (f['de'], f['a'])}
        return [n for n in m['orden'] if n in en]
    pos = {n: i for i, n in enumerate(m['orden'])}
    ini = next((f['a'] for f in m['flechas'] if f['de'] == 'inicio' and f['a'] in nod), None)
    ini = ini or next((n for n in m['orden'] if 'accion' not in nod[n]['clases']), None)
    if ini is None:
        return []
    sig = {n: [f['a'] for f in fl if f['de'] == n and pos[f['a']] > pos[n] and not f['clases'] & {'vuelta', 'claude'}
               and 'accion' not in nod[f['a']]['clases']] for n in nod}
    largo, siguiente = {}, {}
    for n in reversed(m['orden']):
        mejor = max(sig[n], key=lambda x: (largo[x], -pos[x]), default=None)
        largo[n] = 1 + (largo[mejor] if mejor else 0)
        siguiente[n] = mejor
    out, n = [], ini
    while n:
        out.append(n)
        n = siguiente[n]
    return out


def fuera_del_camino(m):
    """Lo que sale del camino (sin las acciones, que tienen su sitio): con el camino en el eje, va al lado."""
    c = set(camino(m))
    return [n for n in m['orden'] if c and n not in c and not m['nodos'][n]['clases'] & {'accion', 'bloque'}]


def ramas_laterales(m):
    """Las ramas laterales del camino: nodos con una sola conexión, con un paso que no es el de antes (una salida que
    cuelga de un paso del medio). En una sola columna irían al fondo, tras el final, y parecerían el final del flujo."""
    prin = principales(m)
    fl = [f for f in m['flechas'] if f['de'] != 'inicio' and f['de'] != f['a']]
    out = []
    for i, n in enumerate(prin):
        vs = {f['a'] if f['de'] == n else f['de'] for f in fl if n in (f['de'], f['a'])}
        if i > 0 and len(vs) == 1 and next(iter(vs)) in prin and next(iter(vs)) != prin[i - 1]:
            out.append(n)
    return out


def ramas_finales(m):
    """Lo que sale del camino y acaba fuera de él: un paso sin salida al que se llega desde uno que no es el de antes
    (la rama de una decisión que no vuelve), con lo que solo se une a él (otra entrada que solo lleva a ella).
    En una columna, el lector lo toma por la continuación del camino: va al lado (decisión 326)."""
    prin = principales(m)
    fl = [f for f in m['flechas'] if f['de'] != 'inicio' and f['de'] != f['a']]
    fuera = []
    for i, n in enumerate(prin):
        if i == 0 or m['nodos'][n]['clases'] & {'fin', 'final'} or any(f['de'] == n for f in fl):
            continue
        # al final del camino también se llega desde una decisión (lo que se salta): si viene del de antes, es el camino
        if any(f['a'] == n and f['de'] in prin and f['de'] != prin[i - 1] for f in fl) and \
                not any(f['a'] == n and f['de'] == prin[i - 1] for f in fl):
            fuera.append(n)
    for n in prin:      # lo que solo se une a una rama, con ella
        vs = {f['a'] if f['de'] == n else f['de'] for f in fl if n in (f['de'], f['a'])}
        if n not in fuera and vs and vs <= set(fuera) and not any(f['a'] == n for f in m['flechas'] if f['de'] == 'inicio'):
            fuera.append(n)
    return fuera


def con_clase(m, ids, clase):
    """Una copia del modelo con la clase añadida a esos nodos (para probar otra disposición)."""
    m2 = dict(m)
    m2['nodos'] = {k: dict(v, clases=v['clases'] | ({clase} if k in ids else set())) for k, v in m['nodos'].items()}
    return m2


def puntuar(L, m):
    """Lo que pesa al elegir entre dos disposiciones: una caja lejos de la única con que se une (otra en medio) pesa más
    que todo; luego cruces, tramos por una caja ajena, etiquetas lejos, codos y largo."""
    r = medidas(L, m)
    return (1000 * len(r['aisladas']) + 200 * (r['cruces'] + len(r['por_caja'])) + 100 * len(r['lejos']) + 50 * len(r['requiebros'])
            + 20 * r['codos'] + r['largo'] / 20)


# ── Primero las carpetas (decisión 435): el grafo de carpetas, sus capas y sus carriles ──

def grafo_carpetas(m):
    """Decisión 435, paso 1: cada carpeta de primer nivel es un nodo (y lo que no va en ninguna, el suyo); los flujos
    entre cajas de carpetas distintas se agregan en carriles, uno por par de carpetas y sentido (decisión 437).
    Devuelve (nodos, orden, carriles): los nodos cerrados («_b<k>»), su orden por los flujos y {(a, b): [flujos]}."""
    zd = {n: z for z, (_, ids) in enumerate(m['zonas']) for n in ids}
    pre = m.get('_pre', '_b')         # dentro de una carpeta abierta, las suyas: «_c<k>_<j>»
    corch = m.get('corchetes', {})   # una flecha a una zona (decisión 420), a la carpeta que la lleva
    de = lambda n: f'{pre}{zd[n]}' if n in zd else de(corch[n][1][0]) if n in corch else n
    proceso = m['tipo'] in ('estados', 'proceso')
    nodos = {}
    for n in m['orden']:
        k = de(n)
        if k in nodos:
            continue
        if n in zd:
            nombre, ids = m['zonas'][zd[n]]
            que = ('paso', 'pasos') if proceso else ('caja', 'cajas')
            cuantas = f'{len(ids)} {que[len(ids) != 1]}'
            nodos[k] = {'id': k, 'nombre': nombre.upper(), 'sub': cuantas + ' ▸', 'clases': {'bloque'}, 'chip': '',
                        'bloque': zd[n], 'linea': linea_de_zona(m, ids), 'detalle': '',
                        'desc': m.get('zona_desc', {}).get(nombre, ''), 'cuantas': cuantas}
        else:
            nodos[k] = m['nodos'][n]
    carriles = {}
    for f in m['flechas']:
        if f['de'] == 'inicio':
            continue
        a, b = de(f['de']), de(f['a'])
        if a != b:
            carriles.setdefault((a, b), []).append(f)
    # lo de fuera (decisión 447), solo en el primer nivel: cada punto, un nodo (su bolita), con su carril a la carpeta de
    # su caja (o a la caja suelta); las entradas, en su fila o columna al principio; las salidas, al final
    fuera = [e for e in m.get('exterior', []) if proceso and '_pre' not in m]
    for e in fuera:
        nodos[e['id']] = {'id': e['id'], 'nombre': e['quien'], 'sub': '', 'clases': {'fuera', e['es']}, 'chip': '',
                          'sentido': e['sentido']}
        k = (e['id'], de(e['caja'])) if e['sentido'] == 'entrada' else (de(e['caja']), e['id'])
        carriles.setdefault(k, []).append(e['flecha'])
    ids_f = {e['id'] for e in fuera}
    orden = orden_carpetas([n for n in nodos if n not in ids_f], {k: v for k, v in carriles.items() if not set(k) & ids_f})
    # anidadas, sin cruzarse: la entrada a lo de más arriba, la más cercana; la salida de lo de más abajo, la primera
    lejos = lambda e: -orden.index(de(e['caja']))
    return nodos, ([e['id'] for e in sorted(fuera, key=lejos) if e['sentido'] == 'entrada'] + orden
                   + [e['id'] for e in sorted(fuera, key=lejos) if e['sentido'] == 'salida']), carriles


def orden_carpetas(ids, carriles):
    """El orden de las carpetas por los flujos (decisión 428): primero la que no recibe de otra que falte (y, de esas,
    la que sigue el flujo principal desde las ya puestas: la columna vertebral, seguida; 483); en un ciclo, la que más
    flujos recibe de las ya puestas; el orden de los datos solo desempata. Las vueltas no ordenan."""
    ida = {k: v for k, v in carriles.items() if not all(f['clases'] & {'vuelta', 'claude'} for f in v)}
    resto, orden = list(ids), []
    sigue = lambda n: any(b == n and a in orden and any('flujo' in f['clases'] for f in v) for (a, b), v in ida.items())
    while resto:
        libres = [n for n in resto if not any(b == n and a in resto and a != n for a, b in ida)]
        libres = [n for n in libres if sigue(n)] or libres
        n = libres[0] if libres else max(resto, key=lambda n: (sum(len(v) for (a, b), v in ida.items() if b == n and a in orden),
                                                                -resto.index(n)))
        orden.append(n)
        resto.remove(n)
    return orden


def capas_carpetas(orden, carriles):
    """La capa de cada carpeta: 0 si no le llega nada de una de antes; si no, una más que la más alta de las de antes que
    le llegan."""
    pos, capa = {n: i for i, n in enumerate(orden)}, {}
    for n in orden:
        capa[n] = max([capa[a] + 1 for a, b in carriles if b == n and pos[a] < pos[n]] + [0])
    return capa


class Desdoblado(tuple):
    """Un flujo de un carril desdoblado entre dos carpetas abiertas (decisión 445): se usa como un carril, el par de
    carpetas, pero cada flujo es el suyo."""
    def __new__(cls, a, b, f):
        t = super().__new__(cls, (a, b))
        t.f = f
        return t

    def __eq__(self, o):
        return isinstance(o, Desdoblado) and tuple.__eq__(self, o) and self.f is o.f

    def __ne__(self, o):
        return not self.__eq__(o)

    def __hash__(self):
        return hash((tuple(self), id(self.f)))


def carril_de(m, a, b, fs, W, fe):
    """El carril que agrega los flujos de a a b (decisiones 437 y 439): su etiqueta describe lo que pasa, con la
    descripción de los datos («carriles:») o, sin ella, con las etiquetas de sus flujos (sin inventar nada); con varios
    flujos, también cuántos si cabe, o solo cuántos si no hay descripción ni etiquetas. El detalle, dentro de las
    carpetas. Discontinuo o vuelta si lo son todos; principal si lo es alguno; su color, el de todos si es el mismo."""
    ets = list(dict.fromkeys(f['etiqueta'] for f in fs if f['etiqueta']))
    desc = m.get('carriles', {}).get((a, b)) or ' · '.join(ets)
    t = desc
    if len(fs) > 1:
        cuantos = f'{len(fs)} flujos'
        t = f'{desc} · {cuantos}' if desc and ancho_texto(f'{desc} · {cuantos}', fe, K_MONO) <= W * .4 else (desc or cuantos)
    todas = lambda c: all(f['clases'] & c for f in fs)
    clases = set()
    if todas({'discontinua', 'previsto', 'vuelta'}):
        clases.add('discontinua')
    if todas({'vuelta', 'claude'}):
        clases.add('vuelta')
    if any(f['clases'] & {'principal', 'flujo'} for f in fs):
        clases.add('principal')
    lineas = {f.get('linea') or '' for f in fs}
    return {'de': a, 'a': b, 'etiqueta': t, 'clases': clases, 'estado': '', 'cauce': '', 'color': '',
            'linea': lineas.pop() if len(lineas) == 1 else '', 'flujos': fs, 'sin_cuantos': desc if t != desc else ''}


def lineas_bloque(t, w, fs):
    """El texto de un bloque cerrado en las menos líneas en que quepa en w, las que pida (decisión 440); cada «\n»
    empieza una fila aparte (la de cuántas cajas)."""
    out = []
    for parte in t.split('\n'):
        for n in range(1, len(parte.split()) + 1):
            lin = en_lineas(parte, n, fs, K_SANS)
            if lin and all(ancho_texto(x, fs, K_SANS) <= w for x in lin):
                out += lin
                break
        else:
            raise Error(f'«{parte}» no cabe en {w:.0f} de ancho: una palabra más corta')
    return out


def en_lineas(t, n, fs, k=K_MONO):
    """t en n líneas por sus espacios, con el corte más equilibrado (la línea más ancha, la más estrecha posible);
    None si no tiene palabras para tantas."""
    pal = t.split()
    if n == 1 or len(pal) < n:
        return [t] if n == 1 else None
    mejor = None
    for cortes in combinations(range(1, len(pal)), n - 1):
        # un corte en «·» se lo come: «O FONENDO / 2 flujos»
        lin = [re.sub(r'\s*·$', '', ' '.join(pal[a:b])) for a, b in zip((0,) + cortes, cortes + (len(pal),))]
        if lin[-1][:1] in '·/→|-' or any(x[:1] in '·/→|-' for x in lin[1:]):
            continue
        # a igual ancho (o casi), mejor el corte tras una coma: «EL ESTADO, / AL PREGUNTAR»
        ancho = max(ancho_texto(x, fs, k) for x in lin) - 2 * fs * sum(x.endswith(',') for x in lin[:-1])
        if mejor is None or ancho < mejor[0]:
            mejor = (ancho, lin)
    return mejor[1] if mejor else None


def niveles(tramos):
    """El nivel de cada carril de un pasillo: el más corto, el más cerca de las carpetas; dos que no se solapan (o solo
    se tocan en una carpeta) comparten nivel. tramos: {clave: (desde, hasta)}."""
    nivel, ocupado = {}, []
    for k, (a, b) in sorted(tramos.items(), key=lambda x: (abs(x[1][1] - x[1][0]), min(x[1]))):
        lo, hi = min(a, b), max(a, b)
        n = next((i for i, ts in enumerate(ocupado) if all(hi <= t0 or t1 <= lo for t0, t1 in ts)), len(ocupado))
        if n == len(ocupado):
            ocupado.append([])
        ocupado[n].append((lo, hi))
        nivel[k] = n
    return nivel


def puertos(lados):
    """Dónde sale o entra cada carril en el lado de una carpeta, sin cruzarse: los que van hacia el principio del lado,
    en su primera mitad (el de más lejos, el último); los que van hacia el final, en la segunda (el de más lejos, el
    primero). lados: {(carpeta, lado): [(clave, hacia, lejos)]}, hacia -1 o 1. Devuelve {(carpeta, lado, clave): 0..1}."""
    out = {}
    for (n, sd), ks in lados.items():
        orden = (sorted([k for k in ks if k[1] < 0], key=lambda k: k[2]) + sorted([k for k in ks if k[1] > 0], key=lambda k: -k[2]))
        for i, (k, _, _) in enumerate(orden):
            out[(n, sd, k)] = (i + 1) / (len(orden) + 1)
    return out


# ───────────────────────── de arriba abajo, por niveles (decisión 442) ─────────────────────────
# 1, el esqueleto: las carpetas cerradas y sus carriles (esqueleto, _colocar sin abiertas); 2, el contenido: cada
# carpeta abierta en su sitio con sus cajas y sus flujos internos (contenido, _colocar con abiertas); 3, las uniones:
# los flujos de cada carril, hasta sus cajas (uniones). Cada nivel parte del anterior y no lo deshace.

def esqueleto(m, o, cajas='plegadas', forma='redondeada', abiertas=(), uniones=False):
    """El esqueleto (ver _esqueleto), con las carpetas de «abiertas» (sus índices en m['zonas']) desplegadas en su sitio
    (decisión 441). Si una etiqueta no cabe junto a su carril, los huecos crecen lo justo para ella, y solo entonces
    (decisión 440). Con uniones, cada carpeta abierta une sus cajas con lo de fuera, par a par: con una cerrada, hasta el
    carril (decisión 444); con otra abierta, el carril se desdobla en sus flujos, caja a caja (decisión 445). Los carriles rectos de una abierta prueban su
    canal a uno y otro lado, y se queda lo que menos se cruza y menos crece."""
    mejor, error = None, None
    variante, n_var = 0, 1
    while variante < n_var:
        extra = m.get('_extra_h', 0) if o == 'h' else 0     # en horizontal, los huecos de la cerrada (483)
        while True:
            try:
                L = _esqueleto(m, o, cajas, forma, extra, abiertas, uniones, variante)
            except Error as e:
                if 'no hay sitio para la etiqueta' not in str(e) or extra > 120:
                    error, L = e, None
                    break
                extra += 12
                continue
            break
        if L is not None:
            L.extra = extra
            if variante == 0 and uniones and o == 'v':
                n_var = getattr(L, 'n_variantes', 1)
            # sin pisar una pestaña, lo que menos se cruza y lo mejor repartido (449)
            md_ = medidas(L, L.m) if uniones else {'cruces': 0, 'compartido': 0}
            zona_ = {x: z for z, (_, ids) in enumerate(m['zonas']) for x in ids}
            L.abiertas = tuple(abiertas)
            nota = (pisa_pestanas(L) + (recorren_dentro(L, m, zona_) if uniones else 0), md_['cruces'] + (toques(L) if uniones else 0), md_['compartido'] > 40, getattr(L, 'desreparto', 0), md_['compartido'], extra, L.H, L.W)
            if mejor is None or nota < mejor[0]:
                mejor = (nota, L)
        variante += 1
    if mejor is None:
        raise error
    L = mejor[1]
    L.m0, L.abiertas = m, tuple(abiertas)     # lo concretado y lo que se ve de ello (para verificar)
    return L


def toques(L):
    """Cuántas veces un codo de una flecha cae sobre otra de otro origen y otro destino: se leen como una sola (449)."""
    cam = [(f, p) for f, p in L.caminos if f['de'] != 'inicio']
    n = 0
    for f, p in cam:
        for g, q in cam:
            if g is f or f['de'] == g['de'] or f['a'] == g['a']:
                continue
            n += sum(1 for x, y in p[1:-1] for a, b in zip(q, q[1:])
                     if min(a[0], b[0]) - 2 <= x <= max(a[0], b[0]) + 2 and min(a[1], b[1]) - 2 <= y <= max(a[1], b[1]) + 2)
    return n


def entra_de_fuera(m, caja):
    """¿Llega a la caja una entrada de fuera? Si es donde empieza el proceso, esa entrada es el inicio: el punto de
    inicio no se dibuja además (483)."""
    return any(e['sentido'] == 'entrada' and e['caja'] == caja for e in m.get('exterior', []))


def pisa_pestanas(L):
    """Cuántos tramos de flecha pisan la pestaña de una carpeta abierta (que no se mueve: 483)."""
    tramos = [seg_rect(a, b, 3) for _, p in L.caminos for a, b in zip(p, p[1:])]
    n = 0
    for zid in getattr(L, 'fijas', ()):
        rc, nombre = L.marcos[zid], L.m.get('zona_nombre', {}).get(zid, zid)
        wt = ancho_texto(nombre, L.fz, K_MONO) + len(nombre) * L.fz * .06 + 26
        pest = R(rc.x - 2, rc.y, wt, 24)
        n += sum(t.corta(pest) for t in tramos)
    return n


def contenido(m, z):
    """Lo de dentro de la carpeta z (decisión 441): sus cajas y solo sus flujos internos; ninguno que entre o salga.
    Sus carpetas de dentro, como las de primer nivel de un diagrama (recursivo, decisión 438)."""
    nombre, ids = m['zonas'][z]
    s = set(ids)
    hijas = [(n, xs) for n, xs in m.get('subzonas', []) if set(xs) <= s]
    primeras = [h for h in hijas if not any(set(h[1]) < set(o_[1]) for o_ in hijas)]
    # una flecha a una zona de dentro, también (a la suya, la que llega a la carpeta, no es de dentro)
    a_zona = {c for c, (nz, xs) in m.get('corchetes', {}).items() if nz != nombre and set(xs) <= s}
    return dict(m, nodos={n: m['nodos'][n] for n in ids}, orden=[n for n in m['orden'] if n in s],
                flechas=[f for f in m['flechas'] if f['de'] in s and (f['a'] in s or f['a'] in a_zona)], zonas=primeras,
                subzonas=[h for h in hijas if h not in primeras], carriles={}, _pre=f'_c{z}_')


def _esqueleto(m, o, cajas='plegadas', forma='redondeada', extra=0, abiertas=(), uniones=False, variante=0):
    """Decisión 435, paso 1 (lo que el propietario ve antes del detalle): las carpetas cerradas, cada una con lo que hace
    y cuántas cajas lleva, colocadas por capas en el orden de los flujos, y entre ellas los carriles con su etiqueta
    (decisiones 437, 439 y 440). Paso 2 (decisión 441): una carpeta abierta, en su sitio, con sus cajas y sus flujos
    internos, colocados con el mismo método (_colocar); los carriles siguen saliendo de su borde."""
    nodos, orden, _ = grafo_carpetas(m)
    mm = dict(m, nodos={n: nodos[n] for n in orden}, orden=orden, zonas=[], subzonas=[], flechas=[], notas=[], recorrido=[],
              corchetes={}, vuelven=[])
    L = Lienzo(mm, o, cajas, forma)
    # las cajas de dentro, con su chip y lo nuevo, como en el diagrama entero; las carpetas cerradas, sin chip
    Lc = Lienzo(dict(mm, nodos=m['nodos']), o, cajas, forma)
    L.alto_b = L.alto
    L.chips, L.alto0, L.alto1, L.alto, L.nuevos = Lc.chips, Lc.alto0, Lc.alto1, Lc.alto, Lc.nuevos
    L.pendientes, L.partir_nombres = [], True
    L.subzonas = {nombre for nombre, _ in m.get('subzonas', [])}
    L.color_zona = {nombre: linea_de_zona(m, ids) for nombre, ids in m['zonas'] + m.get('subzonas', [])}
    L.fz = L.ft                       # la pestaña de una carpeta abierta, como la de la cerrada: solo se abre
    sitios = []
    # el punto de inicio (lo concretado, todo: 428), junto a lo primero: en vertical, encima, con su franja arriba;
    # en horizontal, a la izquierda, con la suya (483)
    zd = {n: z for z, (_, ids) in enumerate(m['zonas']) for n in ids}
    ini = next((f for f in m['flechas'] if f['de'] == 'inicio' and f['a'] in m['nodos'] and not entra_de_fuera(m, f['a'])), None)
    n_ini = None if ini is None else f'_b{zd[ini["a"]]}' if ini['a'] in zd else ini['a']
    # lo de fuera va junto a su caja (451): el inicio, junto a lo primero que no es de fuera
    orden_c = [n for n in orden if n not in {e['id'] for e in m.get('exterior', [])}]
    al_lado = False
    if n_ini is not None and (not orden_c or n_ini != orden_c[0]):
        n_ini = None
    Y = 24 + (40 if n_ini and (o == 'v' and not al_lado or o == 'h' and al_lado) else 0)
    X = 16 + (36 if n_ini and o == 'h' and not al_lado else 0)
    if o == 'h':                      # la horizontal más estrecha que la figura: centrada en ella con las carpetas
        # cerradas, y abrir una no mueve las de antes: lo que crece, a la derecha (483)
        X = m.get('_x_h') or max(X, (L.W - _colocar(L, m, o, 0, Y, None, extra, set(), [], False, uniones, variante)[0]) / 2)
        L.X0 = X
    w, h, _ = _colocar(L, m, o, X, Y, L.W - 32 if o == 'v' else None, extra, set(abiertas), sitios, True, uniones, variante)
    if o == 'h':
        L.W = max(L.W, X + w + 16)
        L.scroll = L.W > ANCHO['h']
    L.H = Y + h + (24 if o == 'v' else 16)
    if n_ini is not None:
        # con entradas delante: encima, apartado de la de en medio (vertical) o encima de su columna (horizontal)
        _poner_inicio(L, m, 'v' if al_lado else o, ini, n_ini, 36 if al_lado and o == 'v' else 0)
    for f, pts, cands in sitios:      # cada etiqueta, junto a su carril, en una línea o en las que pida (440), lo más
        # cerca de su salida: junto al primer tramo tras su origen y, si ahí no cabe o pisa algo, más adelante (446)
        todos = []
        for i, (med, cs_) in enumerate(cands):
            for j, c in enumerate(list(cs_) + list(sitios_etiqueta(pts, med[1], med[2]))):
                # (la de lo de fuera, antes en los sitios que se le guardan, junto a su bolita: 451)
                todos.append((-1 if f.get('de_fuera') and j < len(cs_) else int(_a_lo_largo(pts, c) // 40), i, j, med, c))
        todos.sort(key=lambda t: t[:3])
        sitio = next(((med, c) for *_, med, c in todos if L.libre(c)), None)
        if sitio is None:             # el esqueleto crece lo justo para ella (esqueleto)
            raise Error(f'fallo de la skill: no hay sitio para la etiqueta «{f["etiqueta"]}» junto a su carril')
        _poner_etiqueta(L, f, sitio[0][0], sitio[1])
    L.acabar()
    return L


def _poner_inicio(L, m, o, ini, n, dx=0):
    """El punto de inicio y su flecha hasta su caja: si su carpeta está cerrada, hasta ella, pasada su pestaña; si está
    abierta, hasta la caja, entrando por su borde. En vertical, desde arriba; en horizontal, desde la izquierda."""
    t = ini['a']
    if t in L.cajas:                  # la caja, a la vista (suelta o en su carpeta abierta)
        c = L.cajas[t]
        zid = next((L.zid(nombre) for nombre, ids in m['zonas'] if t in ids), None)
        rc = L.marcos.get(zid) if zid else None
        if rc is not None:
            nombre = m.get('zona_nombre', {}).get(zid, zid)
            fin_pest = rc.x - 2 + ancho_texto(nombre, L.fz, K_MONO) + len(nombre) * L.fz * .06 + 26
            borde = rc
        else:
            fin_pest, borde = c.x, c
        x = min(max(c.cx + dx, fin_pest + 12), c.r - 12)
        y_fin = c.y
    else:                             # su carpeta, cerrada
        c = borde = L.cajas[n]
        x0, x1, T = L.pestanas[n]
        x = min(max(c.cx + dx, x1 + 12), c.r - 12)
        y_fin = c.y + T
    if o == 'v':
        y0 = borde.y - 28
        L.fondo.append(f'<circle class="d-ini" cx="{x:g}" cy="{y0:g}" r="6"/>')
        L.flecha(ini, [(x, y0 + 6), (x, y_fin - 2)])
    else:
        y, x0 = c.cy, borde.x - 28
        L.fondo.append(f'<circle class="d-ini" cx="{x0:g}" cy="{y:g}" r="6"/>')
        L.flecha(ini, [(x0 + 6, y), (c.x - 2, y)])


def _a_lo_largo(pts, c):
    """Por dónde de la flecha (pts) queda el sitio c: lo que se ha andado desde su origen hasta el punto de la flecha
    más cercano a c (decisión 446: la etiqueta, cerca de la salida)."""
    mejor, andado = None, 0
    for a, b in zip(pts, pts[1:]):
        lg = abs(b[0] - a[0]) + abs(b[1] - a[1])
        t_ = 0 if not lg else max(0, min(1, ((c.cx - a[0]) * (b[0] - a[0]) + (c.cy - a[1]) * (b[1] - a[1])) / lg ** 2))
        px, py = a[0] + (b[0] - a[0]) * t_, a[1] + (b[1] - a[1]) * t_
        d = max(c.x - px, 0, px - c.r) + max(c.y - py, 0, py - c.b)
        if mejor is None or d < mejor[0] - .5:
            mejor = (d, andado + lg * t_)
        andado += lg
    return mejor[1] if mejor else 0


def _medida_etiqueta(L, t, n):
    """Una etiqueta en n líneas: sus líneas, su ancho y su alto (None si no tiene palabras para tantas)."""
    lin = en_lineas(t, n, L.fe)
    if not lin:
        return None
    return lin, max(ancho_texto(x, L.fe, K_MONO) for x in lin) + 8, n * (L.fe + 3) + 5


def _poner_etiqueta(L, f, lin, c):
    """Una etiqueta en varias líneas: su máscara y una línea debajo de otra."""
    L.obst.append(c.mas(6))
    L.rotulos.append((f, c))
    color = color_boton(L.m, f, f['etiqueta'])
    cl = 'd-etiqueta' + (f' d-b-{color}' if color else '')
    txt = ''.join(f'<text class="{cl}" x="{c.x + 4:g}" y="{c.y + 4 + L.fe * .86 + i * (L.fe + 3):.1f}" font-size="{L.fe}">{escape(t)}</text>'
                  for i, t in enumerate(lin))
    L.etiquetas.append(f'<g class="d-et" data-de="{f["de"]}" data-a="{f["a"]}"><rect class="d-mascara" x="{c.x:g}" '
                       f'y="{c.y:g}" width="{c.w:g}" height="{c.h:g}" rx="2"/>{txt}</g>')


def _colocar(L, m, o, X, Y, W, extra, abiertas, sitios, dibuja=True, uniones=False, variante=0):
    """Coloca en L, desde (X, Y), las carpetas de m (y lo que no va en ninguna) y sus carriles; en vertical, en el ancho
    W. En vertical, una por fila; en horizontal, una columna por capa. Lo que va a la siguiente, recto (o con un escalón
    entre columnas); lo que se salta filas o columnas, por un pasillo: en vertical, a la izquierda; en horizontal, por
    encima; las vueltas, a la derecha o por debajo. En cada pasillo, el carril más corto, el de dentro; los puertos,
    ordenados para que no se crucen. Las cajas, a la medida de lo que dicen (decisión 436); los huecos, los justos: con
    etiqueta, su sitio; sin ella, el de la flecha. Una carpeta abierta (en «abiertas»), con lo de dentro colocado igual
    (decisión 441). Con uniones, par a par: entre una abierta y una cerrada (decisión 444), cada flujo del carril, desde
    su caja (o hasta ella) por un canal junto a su borde, hasta el puerto del carril; entre dos abiertas (decisión 445),
    el carril se desdobla en sus flujos: cada uno, su línea de caja a caja, con su canal en cada una, su camino y su
    etiqueta; entre dos cerradas, el carril. El dibujo, completo con las carpetas que se abran. Sin dibuja, solo mide. Devuelve el ancho y el alto que ocupa, y dónde quedó cada cosa."""
    nodos, orden, carriles = grafo_carpetas(m)
    L.m['nodos'].update(nodos)
    capa, pos = capas_carpetas(orden, carriles), {n: i for i, n in enumerate(orden)}
    es_fuera = lambda n: 'fuera' in nodos[n]['clases']
    BOLA = 14                         # lo de fuera (447): su bolita (o su icono, 450), junto a la caja o la carpeta con
    # que se une, por su lado libre, con una flecha corta y directa (451): en vertical, las entradas a la izquierda y las
    # salidas a la derecha; en horizontal, las entradas encima y las salidas debajo. No ocupan fila ni columna
    G = 24 if o == 'v' else 40        # lo que mide su flecha (en horizontal, con su etiqueta al lado)
    fuera_ids = [n for n in orden if es_fuera(n)]
    k_f = {n: next(k for k in carriles if n in k) for n in fuera_ids}
    u_f = {n: (k[1] if k[0] == n else k[0]) for n, k in k_f.items()}      # la caja o la carpeta con que se une
    carr_f = set(k_f.values())
    capa = capas_carpetas([n for n in orden if n not in k_f], {k: v for k, v in carriles.items() if k not in carr_f})
    capa.update({n: capa[u] for n, u in u_f.items()})
    ent_f = [n for n in fuera_ids if nodos[n]['sentido'] == 'entrada']
    sal_f = [n for n in fuera_ids if nodos[n]['sentido'] == 'salida']
    for n in fuera_ids:
        nodos[n]['lado_nombre'] = 'a' if o == 'v' else 'd'
    ancho_f = lambda n: L.nombre_fuera(nodos[n])[1] + 8 if nodos[n]['nombre'] else 0

    def etq_f(n):                     # la etiqueta de su flecha, en dos líneas si puede: (ancho, alto)
        t = carriles[k_f[n]][0]['etiqueta'] or ''
        med = (_medida_etiqueta(L, t, 2) or _medida_etiqueta(L, t, 1)) if t else None
        return (med[1], med[2]) if med else (0, 0)
    alto_f = lambda n: (len(L.nombre_fuera(nodos[n])[0]) * round((L.fe + 1) * 1.3)) if nodos[n]['nombre'] else 0
    fls = {k: carril_de(m, k[0], k[1], v, ANCHO[o], L.fe) for k, v in carriles.items()}
    blq = lambda n: 'bloque' in nodos[n]['clases']
    dentro = {n: contenido(m, nodos[n]['bloque']) for n in orden if blq(n) and nodos[n]['bloque'] in abiertas}
    # una carpeta abierta, con las suyas de dentro abiertas: todo lo concretado se ve al abrirla (428, 483)
    sub = lambda n: set(range(len(dentro[n]['zonas'])))
    es_dec = lambda n: 'dec' in nodos[n]['clases']
    # los canales de fuera que podría pedir cada carpeta al abrirse (449): su sitio, ya con todas cerradas, para que
    # abrir una no mueva nada
    pot = lambda n, pred=lambda k: True: (sum(len(v) for k, v in carriles.items() if n in k and pred(k) and k not in carr_f)
                                          if uniones and blq(n) and nodos[n].get('bloque') is not None else 0)

    def objetivo_caja(n):             # la caja con la que se une el punto de fuera n
        f = carriles[k_f[n]][0]
        return f['a'] if k_f[n][0] == n else f['de']

    # (469) la entrada de fuera que arranca la figura (a la primera caja, sin nada antes): lo primero, encima de ella
    # (en horizontal, a su izquierda), y entra por arriba (por su izquierda), recta y corta
    primeras = [n for n in orden if not es_fuera(n)][:1]
    arranque = [n for n in ent_f if primeras and u_f[n] == primeras[0] and objetivo_caja(n) == u_f[n]
                and not blq(u_f[n]) and not any(k[1] == u_f[n] and not es_fuera(k[0]) for k in carriles)][:1]
    for n in arranque:
        nodos[n]['lado_nombre'] = 'a'
    # (en horizontal, su flecha, del largo de su etiqueta, que va encima)
    g_ini = (G if o == 'v' else max(G, etq_f(arranque[0])[0] + 16)) if arranque else G
    ini_d = (alto_f(arranque[0]) + BOLA + G if o == 'v' else
             max(BOLA, ancho_f(arranque[0])) + g_ini + 8) if arranque else 0

    def laterales():
        """Las salidas laterales de las decisiones (un final, una espera, un error: 452): la caja a la que solo llegan
        decisiones, fuera del camino principal, y de la que no sale nada. {caja: la primera decisión que llega a ella}."""
        out = {}
        for n in orden:
            if blq(n) or es_fuera(n) or es_dec(n):
                continue
            ent = [k for k in carriles if k[1] == n]
            if not ent or any(k[0] == n and not es_fuera(k[1]) for k in carriles):
                continue
            if all(not blq(k[0]) and not es_fuera(k[0]) and es_dec(k[0]) and not any('flujo' in f['clases'] for f in carriles[k])
                   for k in ent):
                out[n] = min((k[0] for k in ent), key=orden.index)
        return out

    def ramas_laterales():
        """En la vertical ancha (454): con flujo, lo que no está en él y cuelga de una de sus decisiones (una rama, con
        sus cajas seguidas) va a su lado, cada caja en el orden de la rama. {caja: la decisión del flujo de la que cuelga}."""
        con_flujo = [k for k in carriles if any('flujo' in f['clases'] for f in carriles[k])]
        if not con_flujo:
            return laterales()
        principal = {n for k in con_flujo for n in k}
        out = {}
        for n in orden:
            if n in principal or blq(n) or es_fuera(n):
                continue
            vistos, pila, ancla = {n}, [n], None
            while pila and ancla is None:      # hacia atrás, por la rama, hasta el flujo
                x = pila.pop(0)
                for k in carriles:
                    if k[1] == x and not es_fuera(k[0]) and not blq(k[0]) and k[0] not in vistos:
                        if k[0] in principal:
                            ancla = k[0] if es_dec(k[0]) else None
                            break
                        vistos.add(k[0])
                        pila.append(k[0])
            if ancla is not None:
                out[n] = ancla
        return out
    wdec = [0]                        # (470) en la vertical ancha, el ancho de todas las decisiones
    centro_ = set()                   # en la vertical ancha, las decisiones centradas entre sus dos consecuencias (464)
    TAB, PAD, PAS = 22, 16, 22        # la carpeta abierta: su pestaña y su margen; entre dos carriles de un pasillo
    T = lambda n: TAB if n in dentro else (L.tab_bloque(nodos[n]['nombre'])[1] if blq(n) else 0)
    paso_b = round(L.fn * 1.35)
    medido = {}
    U = set(dentro) if uniones else set()   # las abiertas, con sus uniones (decisiones 444 y 445)
    CH = 10                           # entre dos canales de las uniones
    MBC = 16                          # de un borde de carpeta a la línea que corre a su lado, por fuera (483)
    canales, nlado, puerto, ruta, sitio_de = {}, {}, {}, {}, {}
    nfuera, por_fuera = {}, set()     # los canales de fuera de cada abierta, por lado, y sus carriles (decisión 449)
    nf = lambda n, sd: nfuera.get(n, {}).get(sd, 0)
    frente = {}                       # (n, k): la caja de dentro de frente a su carril recto, que entra recto (483)
    ambas = lambda k: isinstance(k, Desdoblado)   # entre dos abiertas: sin carril; cada flujo, de caja a caja (445)

    def fin_pestana(n):               # dónde acaba la pestaña de la abierta n, desde su borde izquierdo
        nom = m['zonas'][nodos[n]['bloque']][0]
        return 10 + ancho_texto(nom, L.fz, K_MONO) + len(nom) * L.fz * .06 + 40

    def de_frente(n, b, lado, w=None, medio=False):
        """¿La caja b de la abierta n ve de frente, sin otra caja delante, el borde de «lado» (a: arriba, b: abajo,
        i: izquierda, d: derecha)? Por arriba y por abajo, en el medio de lo de dentro (medio) o en el de la caja; por
        arriba, pasada la pestaña. Su flujo entra o sale recto, sin canal: va por donde iba su carril (483)."""
        rel = {c: r for c, r in _colocar(L, dentro[n], o, 0, 0, w, extra, sub(n), [], False, uniones)[2].items() if c != '_ext'}
        B = rel.get(b)
        if B is None:
            return False
        otras = [r for c, r in rel.items() if c != b]
        if lado in 'id':
            return not any(r.y < B.cy < r.b and (r.r <= B.x + 1 if lado == 'i' else r.x >= B.r - 1) for r in otras)
        c = (min(r.x for r in rel.values()) + max(r.r for r in rel.values())) / 2 if medio else B.cx
        if lado == 'a':
            c = max(c, fin_pestana(n) - PAD)
        return B.x + 12 <= c <= B.r - 12 and not any(
            r.x < c < r.r and (r.b <= B.y + 1 if lado == 'a' else r.y >= B.b - 1) for r in otras)

    def poner_canales(n, lados_n, prio):   # cada carril de la abierta n, su canal: el 0, junto al borde
        lados_n = {k: v for k, v in lados_n.items() if not a_ella(n, k)}
        nlado[n], nfuera[n] = {}, {}
        for sd in 'id':
            # por fuera: lo que sale deja la carpeta nada más dejar su caja y sigue junto a su borde, por fuera
            # (decisión 449); lo que entra, igual: llega por fuera y entra junto a su caja, sin cruzar la pestaña
            for fuera_ in (True,):
                ks = sorted((k for k, v in lados_n.items() if v == sd), key=prio)
                for j, k in enumerate(ks):
                    canales[(n, k)] = (sd, j)
                    if fuera_:
                        por_fuera.add((n, k))
                (nfuera if fuera_ else nlado)[n][sd] = len(ks)
        for k in lados_n:
            if k[1] == n:             # el carril acaba en su borde; la punta, en la caja de dentro
                fls[k] = dict(fls[k], clases=fls[k]['clases'] | {'sin-punta'})
    nl = lambda n, sd: nlado.get(n, {}).get(sd, 0)
    canal_i = lambda n: CH * nl(n, 'i') + (8 if nl(n, 'i') else 0)
    canal_w = lambda n: canal_i(n) + CH * nl(n, 'd') + (8 if nl(n, 'd') else 0)
    org = {}                          # dónde empieza lo de dentro de cada abierta

    corch = m.get('corchetes', {})

    def de_dentro(n, b):              # la caja de dentro de n (sus carpetas de dentro van abiertas); una flecha a la
        # zona de n, n: llega a su carpeta; a una zona de dentro, a la suya (decisión 420)
        if b in corch:
            if corch[b][0] == m['zonas'][nodos[n]['bloque']][0]:
                return n
            return next(f'{dentro[n]["_pre"]}{z2}' for z2, (nz, _) in enumerate(dentro[n]['zonas']) if nz == corch[b][0])
        return b

    def suya(n, b):                   # en lo de dentro de n, medido sin abrir: b o la carpeta de dentro que la lleva
        return next((f'{dentro[n]["_pre"]}{z2}' for z2, (_, ids) in enumerate(dentro[n]['zonas']) if b in ids), b)

    def caja_de(n, b):                # su rectángulo: una caja o, si es una carpeta de dentro, su marco
        if b in L.cajas:
            return L.cajas[b]
        return L.marcos[L.zid(dentro[n]['zonas'][int(b[len(dentro[n]['_pre']):])][0])]

    if len(U) > 1:                    # entre dos abiertas, el carril se desdobla en sus flujos: cada uno, de caja a caja,
        # con su canal en cada una, su camino y su etiqueta, con el trazo de un flujo (decisión 445)
        nuevos = {}
        for k, v in carriles.items():
            if k[0] in U and k[1] in U:
                del fls[k]
                for f in v:
                    kf = Desdoblado(k[0], k[1], f)
                    nuevos[kf] = [f]
                    fls[kf] = dict(f, de=de_dentro(k[0], f['de']), a=de_dentro(k[1], f['a']), etiqueta=f['etiqueta'] or '', sin_cuantos='')
            else:
                nuevos[k] = v
        carriles = nuevos

    def flujos_de(n):                 # (carril, flujo, caja de dentro, lado de su canal: «f», de frente, sin canal); sin
        # los que llegan a la carpeta (una flecha a su zona)
        return ([(k, f, b, sd) for (n2, k), (sd, _) in canales.items() if n2 == n for f in carriles[k]
                 for b in [de_dentro(n, f['de'] if k[0] == n else f['a'])] if b != n]
                + [(k, carriles[k][0], b, 'f') for (n2, k), b in frente.items() if n2 == n])
    a_ella = lambda n, k: all(k[1] == n and de_dentro(n, f['a']) == n for f in carriles[k])   # todos, a la carpeta
    lado_de = lambda n, k: 'f' if (n, k) in frente else canales[(n, k)][0]

    def corridas(n, w, fuera=False):  # las cajas que no ven su canal de lado: por encima, cada una a su altura; en
        # horizontal, lo que sale (fuera) deja la carpeta por arriba o por abajo, lo que quede más cerca, y sigue por
        # fuera (449): {(caja, lado): (arriba o abajo, nivel)}
        if n not in U:
            return {}
        rel = medir(n, w)[2]
        tapadas = []
        for k, f, b, sd in flujos_de(n):
            if sd == 'f' or (o == 'h' and k[0] == n) != fuera:
                continue
            b = b if b in rel else suya(n, b)
            B = rel[b]
            otras = [r for c, r in rel.items() if c not in (b, '_ext') and r.y < B.b and r.b > B.y]
            if any((r.x >= B.r) if sd == 'd' else (r.r <= B.x) for r in otras):
                tapadas.append((b, sd, abs((max(r.r for c, r in rel.items() if c != '_ext') if sd == 'd' else 0) - B.cx)))
        orden_t = sorted(set(tapadas), key=lambda t: t[2])
        if fuera:
            cajas_ = [r for c, r in rel.items() if c != '_ext']
            medio_y = (min(r.y for r in cajas_) + max(r.b for r in cajas_)) / 2
            pest = fin_pestana(n) - PAD - canal_i(n)    # bajo la pestaña no se sube: se cruzaría su nombre
            lado = {b: 'b' if rel[b].cy > medio_y + 1 or rel[b].r - 12 < pest else 'a' for b, _, _ in orden_t}
            out = {}
            for ld in 'ab':
                for i, (b, sd, _) in enumerate(t for t in orden_t if lado[t[0]] == ld):
                    out[(b, sd)] = (ld, i)
            return out
        del rel
        return {(b, sd): i for i, (b, sd, _) in enumerate(orden_t)}

    def medir(n, w=None):             # lo de dentro de una carpeta abierta: su ancho, su alto y dónde va cada cosa
        if n not in medido:
            medido[n] = _colocar(L, dentro[n], o, 0, 0, None if w is None else w - canal_w(n), extra, sub(n), [], False, uniones)
        return medido[n]

    def a_medida1(n):                 # una caja, a la medida de lo que dice: su nombre en una línea, su detalle en dos
        if es_fuera(n):
            return BOLA
        d = nodos[n]
        w = ancho_texto(d['nombre'], L.fn, K_NEGRITA) + L.pad + (24 if 'fin' in d['clases'] else 0)
        if d['sub']:
            lin = en_lineas(d['sub'], 2, L.fs) or [d['sub']]
            w = max(w, max(ancho_texto(x, L.fs, K_MONO) for x in lin) + L.pad)
        return w + (36 if 'dec' in d['clases'] else 0)
    ancho_cajas = max([a_medida1(n) for n in orden if not blq(n)], default=0)

    def estrecha(n):                  # lo más estrecha que puede ir una caja: su nombre y su detalle, en dos líneas (452)
        d, dec_ = nodos[n], 36 if 'dec' in nodos[n]['clases'] else 0
        for w in range(int(a_medida1(n)), 60, -4):
            try:
                L.partir(d['nombre'], w - 28 - dec_, L.fn, K_NEGRITA)
                if d['sub']:
                    L.partir(d['sub'], w - 36 - dec_, L.fs, K_MONO)
            except Error:
                return w + 4
        return 64
    a_medida = lambda n: ancho_cajas   # todas las de la carpeta, del ancho de la más ancha (decisión 443)

    def alto(n, w):
        if n in dentro:
            wi = w - 2 * PAD if o == 'v' else None
            cor = corridas(n, wi)
            return TAB + PAD + (CH * len(cor) + 4 if cor else 0) + medir(n, wi)[1] + PAD
        if es_fuera(n):
            return BOLA
        if not blq(n):                # con el nombre y el detalle en dos líneas, lo que pidan (452)
            d, mg = nodos[n], 16 + (12 if getattr(L, 'croqueta', False) else 0)
            try:
                nn = 1 if ancho_texto(d['nombre'], L.fn, K_NEGRITA) <= w - mg else len(L.partir(d['nombre'], w - mg, L.fn, K_NEGRITA))
                ns = len(L.partir(d['sub'], w - mg - 8, L.fs, K_MONO)) if d['sub'] else 0
            except Error:
                return L.alto
            return max(L.alto, round(L.fn + L.pnn * (nn - 1) + (L.pn + L.ps * (ns - 1) if ns else 0) + 22))
        d = nodos[n]                  # lo que dice la carpeta cerrada: qué hace, en las líneas que pida, y cuántas cajas
        d['sub'] = (d['desc'] + '\n' if d['desc'] else '') + d['cuantas'] + ' ▸'
        return getattr(L, 'alto_b', L.alto) + (len(lineas_bloque(d['sub'], w - 24, L.fn)) - 1) * paso_b + T(n)
    cs = {}

    def poner_n(n, rc):
        cs[n] = rc
        if not dibuja:
            return
        if n in dentro:
            L.zona(rc, m['zonas'][nodos[n]['bloque']][0])
            if not hasattr(L, 'bloque_zona'):
                L.bloque_zona, L.fijas = {}, set()
            L.fijas.add(L.nombres_zona[-1][6])                       # su pestaña, a la izquierda, como cerrada (483)
            if '_pre' not in m:       # una de primer nivel: su nombre la cierra sola (decisión 445)
                L.bloque_zona[L.nombres_zona[-1][6]] = nodos[n]['bloque']
            L.segs.append(((rc.x, rc.y + TAB), (rc.r, rc.y + TAB)))   # el techo de su cuerpo: ninguna etiqueta encima
            wi = rc.w - 2 * PAD if o == 'v' else None
            wd = medir(n, wi)[0]
            cor = corridas(n, wi)
            xi = rc.x + PAD + canal_i(n)
            org[n] = (xi if o == 'v' else xi + (rc.w - 2 * PAD - canal_w(n) - wd) / 2, rc.y + TAB + PAD + (CH * len(cor) + 4 if cor else 0))
            _colocar(L, dentro[n], o, *org[n], None if wi is None else wi - canal_w(n), extra, sub(n), sitios, True, uniones)
        else:
            L.nodo(n, rc)

    def techo(n, x):                  # lo alto de una carpeta en x: su pestaña o, fuera de ella, su cuerpo
        if n in dentro:
            return cs[n].y + TAB
        p_ = L.pestanas.get(n)
        return cs[n].y + (0 if p_ is None or p_[0] <= x <= p_[1] else p_[2])

    def chx(n, k):                    # la x del canal de un carril en la abierta n: junto a lo de dentro; el 0, el de fuera
        sd, j = canales[(n, k)]
        if (n, k) in por_fuera:       # fuera, junto a su borde; el 0, el de más fuera (como dentro, el de junto al borde)
            encima = [u for u in U if u != n and pos.get(u, 0) < pos.get(n, 0)
                      and abs((cs[u].x if sd == 'i' else cs[u].r) - (cs[n].x if sd == 'i' else cs[n].r)) < 1]
            for u in encima:          # (el mismo carril, que baja por el canal de la de encima: sigue por su misma recta)
                if (u, k) in por_fuera and canales.get((u, k), ('',))[0] == sd:
                    return chx(u, k)
            return cs[n].r + MBC + CH * (nf(n, 'd') - 1 - j) if sd == 'd' else cs[n].x - MBC - CH * (nf(n, 'i') - 1 - j)
        e_i, e_d = medido[n][2]['_ext']
        return org[n][0] + (e_d + 8 + CH * (nl(n, 'd') - 1 - j) if sd == 'd' else e_i - 8 - CH * (nl(n, 'i') - 1 - j))

    def limpio(pts):                  # sin puntos repetidos ni de paso en una recta
        pts = [q for i, q in enumerate(pts) if i == 0 or q != pts[i - 1]]
        return [q for i, q in enumerate(pts) if i in (0, len(pts) - 1) or not
                ((pts[i - 1][0] == q[0] == pts[i + 1][0]) or (pts[i - 1][1] == q[1] == pts[i + 1][1]))]

    def unir():
        """Las uniones: cada flujo de un carril de una abierta, de su caja al canal (de lado o, si otra caja se lo tapa,
        por encima) y por el canal hasta el puerto del carril, en el borde (decisión 444); entre dos abiertas, cada
        flujo desdoblado, de su caja por su canal, su camino y el canal de la otra, hasta su caja (decisión 445)."""
        cor = {n: corridas(n, cs[n].w - 2 * PAD if o == 'v' else None) for n in U}
        corf = {n: corridas(n, None, True) if o == 'h' else {} for n in U}
        y_d = {n: min(caja_de(n, b).y for _, _, b, sd in flujos_de(n) if sd != 'f') if cor[n] else 0 for n in U}

        def tramo(n, k, b, sd):       # de la caja b de n al puerto del carril k
            (qx, qy), B = puerto[(n, k)], caja_de(n, b)
            if sd == 'f':             # de frente: recto, de su borde al del carril
                if qx < B.x or qx > B.r:
                    return [(B.x if qx < B.x else B.r, qy), (qx, qy)]
                return [(qx, B.y if qy < B.y else B.b), (qx, qy)]
            x = chx(n, k)
            if (b, sd) in corf[n]:    # por fuera, arriba o abajo, nada más dejar su caja (449)
                ld, i = corf[n][(b, sd)]
                yl = cs[n].y + TAB - MBC - CH * i if ld == 'a' else cs[n].b + MBC + CH * i   # arriba, junto a la pestaña
                xb = max(B.cx, cs[n].x + fin_pestana(n) + 6) if ld == 'a' and B.cx < cs[n].x + fin_pestana(n) + 6 else B.cx
                pts = [(xb, B.y if ld == 'a' else B.b), (xb, yl), (x, yl)]
            elif (b, sd) in cor[n]:   # (por encima, hacia su lado: lejos de lo que le entra por el medio)
                yr = y_d[n] - 6 - CH * cor[n][(b, sd)]
                xb = min(B.cx, B.x + 30) if sd == 'i' else max(B.cx, B.r - 30)
                pts = [(xb, B.y), (xb, yr), (x, yr)]
                if o == 'v' and (n, k) in por_fuera and B.b >= max(caja_de(n, c).b for c in medir(n, cs[n].w - 2 * PAD)[2]
                                                                   if c != '_ext') - 1:
                    # (la de abajo del todo: sale por debajo, deja la carpeta y sigue por fuera, junto a su borde: 449)
                    yl = cs[n].b + MBC + CH * cor[n][(b, sd)]
                    pts = [(xb, B.b), (xb, yl), (x, yl)]
            else:
                pts = [(B.r if sd == 'd' else B.x, B.cy), (x, B.cy)]
            if (n, k) in por_fuera:   # ya fuera: junto a su borde hasta la altura del carril, que pasa por ahí (449)
                return pts + [(x, qy)]
            return pts + ([(x, qy)] if abs(qx - x) < 1 else [(x, qy), (qx, qy)])
        def separar_de_otros(pts, B):   # su llegada de frente, en la misma recta que otra flecha (que sale de la caja de
            # encima, por ejemplo): se leerían como una sola. Entra un poco a un lado, sin tocarla
            if B is None or len(pts) < 3 or abs(pts[-1][0] - pts[-2][0]) > 1 or abs(pts[-2][1] - pts[-3][1]) > 1:
                return pts
            x = pts[-1][0]
            def roza(x_):
                return any(abs(a[0] - x_) < 8 and abs(a[0] - b_[0]) < 1 and min(a[1], b_[1]) < max(pts[-1][1], pts[-2][1]) + 24
                           and max(a[1], b_[1]) > min(pts[-1][1], pts[-2][1]) - 24
                           for _, q in L.caminos for a, b_ in zip(q, q[1:]))
            if not roza(x):
                return pts
            for dx in (-24, 24, -40, 40):
                if B.x + 16 <= x + dx <= B.r - 16 and not roza(x + dx):
                    return pts[:-2] + [(x + dx, pts[-2][1]), (x + dx, pts[-1][1])]
            return pts
        for n in sorted(U):
            vistos_ = set()
            # (varios flujos de un carril a la misma caja: una sola unión, la del flujo principal; si no, dos trazos
            # iguales, uno encima de otro)
            for k, f, b, sd in sorted(flujos_de(n), key=lambda t: 'flujo' not in t[1]['clases']):
                if not ambas(k):
                    if (k, b) in vistos_:
                        continue
                    vistos_.add((k, b))
                pts = tramo(n, k, b, sd)
                if ambas(k):
                    if k[0] == n:     # lo dibuja su salida, hasta la caja de llegada
                        b2 = de_dentro(k[1], f['a'])
                        llega = [puerto[(k[1], k)]] if b2 == k[1] else tramo(k[1], k, b2, lado_de(k[1], k))
                        camino_ = separar_de_otros(limpio(pts + ruta[k][1:-1] + llega[::-1]), caja_de(k[1], b2) if b2 != k[1] else None)
                        L.flecha(dict(f, de=b, a=b2), camino_, etiqueta=False)
                        if k in sitio_de:     # su etiqueta, a lo largo de todo el flujo, desde su caja (446)
                            i_ = sitio_de[k]
                            sitios[i_] = (sitios[i_][0], L.caminos[-1][1], sitios[i_][2])
                elif k[0] == n:
                    L.flecha(dict(f, de=b, a=n, clases=f['clases'] | {'sin-punta'}), limpio(pts), etiqueta=False)
                else:
                    L.flecha(dict(f, de=n, a=b), limpio(pts)[::-1], etiqueta=False)

    def carril(k, pts, cands):
        # el carril que sale de lado de una abierta con su canal por fuera empieza en el canal, no en el borde: así no
        # lo cruza el canal de otro carril, más pegado a la carpeta (449)
        pts = list(pts)
        for n, i_, j_ in ((k[0], 0, 1), (k[1], -1, -2)):
            if n in U and k not in carr_f and (n, k) in por_fuera and len(pts) > 1 and abs(pts[i_][1] - pts[j_][1]) < 1:
                x_ = chx(n, k)
                if min(pts[i_][0], pts[j_][0]) < x_ < max(pts[i_][0], pts[j_][0]):
                    pts[i_] = (x_, pts[i_][1])
        if ambas(k):                  # un flujo entre dos abiertas: su camino (lo dibuja unir) y su etiqueta
            camino, f = pts, fls[k]
        else:
            L.flecha(fls[k], pts, etiqueta=False)
            camino, f = L.caminos[-1][1], fls[k]
        ruta[k] = camino
        for n in k:                   # su puerto en cada abierta
            if n in U:
                puerto[(n, k)] = camino[0] if k[0] == n else camino[-1]
        if f['etiqueta']:             # sus sitios, ya: en una, dos o tres líneas; con cuántos flujos, solo si cabe
            if ambas(k):
                sitio_de[k] = len(sitios)
            sitios.append((f, camino, [(med, cands(med[1], med[2])) for med in
                                                 (_medida_etiqueta(L, t, n) for n in (1, 2, 3)
                                                  for t in (f['etiqueta'], f['sin_cuantos']) if t) if med]))

    def objetivo(n):                  # a qué se une el punto de fuera n: (su rectángulo, la caja o carpeta, dibujada dentro)
        u = u_f[n]
        f = carriles[k_f[n]][0]
        caja = f['a'] if k_f[n][0] == n else f['de']
        if u in U and dibuja:
            b = de_dentro(u, caja)
            if b != u:
                return caja_de(u, b), b, True
        return cs[u], u, False

    paso_f = lambda n: BOLA + max(ancho_f(n), etq_f(n)[0] + 6) + 16    # en horizontal, de un punto al siguiente

    def lado_fuera(n):                # en horizontal: la entrada, encima; la salida, debajo; si otra caja de su carpeta
        # le tapa ese lado, el otro (el libre más cercano)
        r_, b, abierta = objetivo(n)
        u = u_f[n]
        # por orden: la entrada, encima, a la izquierda (si es lo primero) o debajo; la salida, debajo, a la derecha (si
        # es lo último) o encima
        prue = ['a', 'i', 'b'] if n in ent_f else ['b', 'd', 'a']
        if capa[u] != 0:
            prue.remove('i') if 'i' in prue else None
        if capa[u] != max(capa[x] for x in orden if not es_fuera(x)):
            prue.remove('d') if 'd' in prue else None
        if not abierta:
            return prue[0]
        U_ = cs[u]
        otras = [q for c, q in L.cajas.items() if c != b and q is not r_ and U_.x <= q.x and q.r <= U_.r and U_.y <= q.y and q.b <= U_.b]
        tapa = {'a': any(q.x < r_.r and q.r > r_.x and q.b <= r_.y for q in otras),
                'b': any(q.x < r_.r and q.r > r_.x and q.y >= r_.b for q in otras),
                'd': any(q.y < r_.b and q.b > r_.y and q.x >= r_.r for q in otras),
                'i': any(q.y < r_.b and q.b > r_.y and q.r <= r_.x for q in otras)}
        return next((x for x in prue if not tapa[x]), prue[0])

    def poner_fuera(lado, cerca, centrar=False, solo=lambda n: True):     # cada punto, frente a lo suyo y, si choca con el de antes, lo justo más allá (451)
        ns = sorted((n for n in fuera_ids if (lado == '*' or lado_fuera(n) == lado) and solo(n)), key=lambda n: (cerca(n)[0], n not in ent_f))
        hasta = None
        for i, n in enumerate(ns):
            c, paso, rc_ = cerca(n)
            # los que van a lo mismo, repartidos a uno y otro lado de su centro, sin que ninguna entrada suba ni ninguna
            # salida baje de más: las entradas, de su centro hacia arriba; las salidas, hacia abajo
            mismos = [x for x in ns[i:] if cerca(x)[0] == c]
            if centrar and (i == 0 or cerca(ns[i - 1])[0] != c) and len(mismos) > 1:
                ents = [x for x in mismos if x in ent_f]
                c -= sum(cerca(x)[1] for x in ents[:-1]) if len(ents) > 1 else 0
                c = max(c, Y + alto_f(n) + BOLA)    # sin salirse del dibujo por arriba
            # (en vertical, el siguiente, con su nombre encima, bajo la etiqueta del de antes, que va a su lado)
            sig = None if hasta is None else hasta + (10 + alto_f(n) + BOLA / 2 if o == 'v' else 0)
            if centrar and i and cerca(ns[i - 1])[0] == c:
                c = sig                   # el siguiente del grupo, justo tras el de antes
            c = c if sig is None else max(c, sig)
            poner_n(n, rc_(c))
            hasta = c - BOLA / 2 + max(BOLA, 4 + etq_f(n)[1]) if o == 'v' else c + paso

    def tapan_lado(u, r_):            # las cajas que tiene a su derecha, a su altura (la rama de la izquierda: 454)
        return [r for c, r in cs.items() if c != u and c != '_ext' and not es_fuera(c) and r.x >= r_.r - 1
                and r.y < r_.b - 6 and r.b > r_.y + 6]

    def sin_comun(h, c, a1, a2, tol=6):   # ¿ningún tramo de otra flecha en esa recta (o a menos de tol), entre a1 y a2?
        a1, a2 = min(a1, a2), max(a1, a2)
        for f_, q in L.caminos:
            for u, v in zip(q, q[1:]):
                i_ = 1 if h else 0    # (h: horizontal, a la altura c; si no, vertical, en la x c)
                if abs(u[i_] - v[i_]) < 1 and abs(u[i_] - c) < tol and \
                        min(a2, max(u[1 - i_], v[1 - i_])) - max(a1, min(u[1 - i_], v[1 - i_])) > 2:
                    return False
        return True

    def dibujar_fuera(k):             # la flecha corta y directa de un punto de fuera a lo suyo, o de lo suyo a él (451)
        n = k[0] if es_fuera(k[0]) else k[1]
        r_, b, _ = objetivo(n)
        P, ent = cs[n], n in ent_f
        if n in arranque:             # (469) recta, a su techo (en horizontal, a su lado izquierdo)
            if o == 'v':
                pts = [(P.cx, P.b), (P.cx, r_.y)]
                cands = lambda w, eh: [R(P.r + 6, P.cy - eh / 2, w, eh), R(P.r + 6, P.y + 4, w, eh),
                                       R(P.cx + 8, (P.b + r_.y - eh) / 2, w, eh), R(P.x - 6 - w, P.cy - eh / 2, w, eh)]
            else:
                pts = [(P.r, P.cy), (r_.x, P.cy)]
                cands = lambda w, eh: [R((P.r + r_.x - w) / 2, P.cy - 6 - eh, w, eh), R((P.r + r_.x - w) / 2, P.cy + 6, w, eh)]
        elif o == 'v':
            arriba_c = r_.y + 6 + (T(b) if b in nodos and blq(b) else 0)
            yt = P.cy if arriba_c <= P.cy <= r_.b - 6 else r_.cy
            xm = P.x - G / 2          # todo a la derecha de lo suyo
            grupo = sorted((x for x in fuera_ids if x in cs and objetivo(x)[1] == b
                            and (r_ is cs.get(b) or objetivo_caja(x) == objetivo_caja(n))), key=lambda x: cs[x].cy)
            if len(grupo) > 1:        # varias a lo mismo: cada una con su punta, repartidas por su lado, en el orden de
                # sus puntos, y sin tramos comunes: la más cercana a su altura, por fuera (no se cruzan)
                i_, n_ = grupo.index(n), len(grupo)
                abajo_c = r_.cy - 8 if objetivo_caja(n) in getattr(L, 'centradas', ()) else r_.b - 6
                paso_ = min(14, (abajo_c - arriba_c) / max(1, n_ - 1))
                yt = (arriba_c + abajo_c) / 2 + (i_ - (n_ - 1) / 2) * paso_
                ys_ = {x: (arriba_c + abajo_c) / 2 + (j - (n_ - 1) / 2) * paso_ for j, x in enumerate(grupo)}
                mismo_lado = [x for x in grupo if (cs[x].cy < ys_[x]) == (P.cy < yt) and abs(cs[x].cy - ys_[x]) >= 1]
                cerca_ = sorted(mismo_lado, key=lambda x: abs(cs[x].cy - ys_[x]))
                xm = P.x - G / 2 - 7 * (cerca_.index(n) if n in cerca_ else 0)
            # (nunca por el mismo tramo que un flujo o un carril: su punta, a otra altura de su lado)
            x_lejos = P.x if P.cx > r_.cx else P.r
            # (ni pegada a otra: que se lean separadas)
            if not sin_comun(True, yt, r_.cx, x_lejos, 14) or not sin_comun(True, P.cy, xm, x_lejos):
                for d_ in (12, -12, 18, -18, 24, -24, 36, -36, 48, -48):
                    y_ = yt + d_
                    if arriba_c <= y_ <= r_.b - 6 and sin_comun(True, y_, r_.cx, xm, 16) and sin_comun(True, P.cy, xm, x_lejos) \
                            and sin_comun(False, xm, y_, P.cy):
                        yt = y_
                        break
            # (a una decisión, fuera de su punta, hasta su lado inclinado)
            dec_ = 'dec' in L.m['nodos'].get(objetivo_caja(n), {}).get('clases', ()) and not (b in nodos and blq(b) and r_ is cs.get(b))   # (no su carpeta cerrada)
            xb = r_.r - (18 * min(1, abs(yt - r_.cy) / (r_.h / 2)) if dec_ else 0)
            ida = [(xb, yt), (xm, yt), (xm, P.cy), (P.x, P.cy)] if abs(yt - P.cy) >= 1 else [(xb, P.cy), (P.x, P.cy)]
            izq_ = P.cx < r_.x                       # a su izquierda (463): igual, al otro lado
            if izq_:
                xm = 2 * P.cx - xm
                xb = r_.x + (xb - r_.r) * -1 if dec_ else r_.x
                ida = [(xb, yt), (xm, yt), (xm, P.cy), (P.r, P.cy)] if abs(yt - P.cy) >= 1 else [(xb, P.cy), (P.r, P.cy)]
            pts = ida[::-1] if ent else ida
            # encima de su bolita y su nombre, hacia fuera (en el sitio que se guarda para ella)
            hn = max(BOLA, alto_f(n))
            # a la derecha de su punto, a su altura (todas igual); si no cabe, bajo su nombre
            cands = lambda w, eh: [R(P.r + 6, P.y + 4, w, eh), R(P.r + 6, P.cy - 1, w, eh), R(P.r + 6, P.cy + 4, w, eh)]
            if izq_:                  # (a la izquierda de su punto)
                cands = lambda w, eh: [R(P.x - 6 - w, P.y + 4, w, eh), R(P.x - 6 - w, P.cy + 4, w, eh)]
        elif lado_fuera(n) in 'id':   # a su lado, recto
            yt = P.cy if r_.y + 6 <= P.cy <= r_.b - 6 else r_.cy
            der = lado_fuera(n) == 'd'
            xs, xe = (r_.r, P.x) if der else (r_.x, P.r)
            xm = (xs + xe) / 2
            ida = [(P.x if der else P.r, P.cy), (xs, P.cy)] if abs(yt - P.cy) < 1 else [(P.x if der else P.r, P.cy), (xm, P.cy), (xm, yt), (xs, yt)]
            pts = ida if ent else ida[::-1]
            cands = lambda w, eh: [R((xs + xe - w) / 2, P.cy - 5 - eh, w, eh), R((xs + xe - w) / 2, P.cy + 5, w, eh)]
        else:
            xt = P.cx if r_.x + 12 <= P.cx <= r_.r - 12 else r_.cx
            arriba_ = lado_fuera(n) == 'a'
            borde = (techo(b, xt) if b in cs else r_.y) if arriba_ else r_.b
            yp = P.b if arriba_ else P.y
            ym = (yp + borde) / 2
            if not sin_comun(False, xt, yp, borde):     # (nunca por el mismo tramo que otra flecha)
                hecho_ = False
                for d_ in (16, -16, 32, -32, 48, -48):
                    x_ = xt + d_
                    b_ = (techo(b, x_) if b in cs else r_.y) if arriba_ else r_.b
                    for ym_ in ((yp + b_) / 2, yp + (12 if arriba_ else -12), (yp + b_) / 2 + (8 if arriba_ else -8)):
                        if r_.x + 12 <= x_ <= r_.r - 12 and sin_comun(False, x_, ym_, b_) and sin_comun(True, ym_, P.cx, x_) \
                                and sin_comun(False, P.cx, yp, ym_):
                            xt, borde, ym, hecho_ = x_, b_, ym_, True
                            break
                    if hecho_:
                        break
            ida = [(P.cx, yp), (P.cx, borde)] if abs(xt - P.cx) < 1 else [(P.cx, yp), (P.cx, ym), (xt, ym), (xt, borde)]
            pts = ida if ent else ida[::-1]
            y1, y2 = sorted((yp, min(borde, cs[u_f[n]].y) if arriba_ else max(borde, cs[u_f[n]].b)))   # fuera de su carpeta
            cands = lambda w, eh: [R(P.cx + 6, (y1 + y2 - eh) / 2, w, eh), R(P.cx - 6 - w, (y1 + y2 - eh) / 2, w, eh)]
        fls[k] = dict(fls[k], de=n if ent else b, a=b if ent else n, clases=fls[k]['clases'] - {'sin-punta'}, de_fuera=True)
        carril(k, pts, cands)

    def ancho_min(f):                 # lo más estrecha que puede ir una etiqueta (en tres líneas como mucho)
        return min(md[1] for n in (1, 2, 3) for t in (f['etiqueta'], f['sin_cuantos']) if t
                   for md in [_medida_etiqueta(L, t, n)] if md)
    if o == 'v':
        # las salidas laterales, en una segunda columna, cada una a la altura de su decisión (452); si no caben las dos
        # columnas, ni con las cajas estrechadas a su texto, una sola, como siempre
        ancha = L.W > ANCHO['v']
        lat, dos = (ramas_laterales() if ancha else laterales()), None
        # en la ancha, si una decisión de las que tienen rama lleva lo de fuera a su lado (que es suyo, 451), las ramas,
        # a la izquierda
        con_fuera = {objetivo_caja(n) for n in fuera_ids} | {e['caja'] for e in L.m.get('exterior', [])}   # (también dentro)
        lado_l = 'i' if ancha else 'd'   # en la ancha, las ramas a la izquierda (465)
        carr_l = {k for k in carriles if k[0] in lat or k[1] in lat}
        if lat and W and ancha and not any(blq(n) for n in orden):
            # (el hueco, para las etiquetas que lo cruzan de lado: las de vuelta de la rama, bajo ella, no cuentan)
            cruzan = [k for k in carr_l if (k[0] in lat) != (k[1] in lat) and not es_fuera(k[0]) and not es_fuera(k[1])]
            gl = max([ancho_min(fls[k]) + 20 for k in cruzan if fls[k]['etiqueta']] + [44 if not ancha else 36])
            # cada columna, de su ancho: la del flujo, lo que pide la más ancha de las suyas; la de las ramas, igual; lo
            # que sobre, a las dos, hasta su ancho de siempre (sin contar lo de fuera, que va a la derecha: 451)
            izq_c = [n for n in fuera_ids if u_f[n] in lat] if lado_l == 'i' else []   # (463)
            ancho_lf = lambda n: max(ancho_f(n), etq_f(n)[0] + BOLA + 8) + G
            mr_ = max([ancho_lf(n) for n in fuera_ids if n not in izq_c], default=0)
            ml_ = max([ancho_lf(n) for n in izq_c], default=0)
            libre = W - 40 - gl - mr_ - ml_
            # (470) las cajas de un tipo, del mismo ancho: las acciones, las dos columnas; las decisiones, el suyo
            cajas_ = [n for n in orden if not blq(n) and not es_fuera(n)]
            acc_ = [n for n in cajas_ if not es_dec(n)]
            dec_ = [n for n in cajas_ if es_dec(n)]
            c_min = max([estrecha(n) for n in acc_], default=0)
            if acc_ and 2 * c_min <= libre:
                c_ = min(max(a_medida1(n) for n in acc_), libre / 2)
                wf = ws = c_
                d_min = max([estrecha(n) for n in dec_], default=0)
                wdec[0] = max(d_min, min(max([a_medida1(n) for n in dec_], default=0), c_ + gl - 24))
                dos = (wf, ws, gl)
        bajo = {}
        if not dos:                   # si no caben, justo debajo de la primera decisión que llega a ella, no al final (453)
            bajo = {a_: [l for l, x in lat.items() if x == a_] for a_ in set(lat.values())}
            lat, carr_l = {}, set()
        capas = None
        if dos:                       # (464) por capas: cada caja, en el nivel más bajo de los que le tocan, bajo todas sus
            # condiciones; la decisión con una consecuencia en cada columna, centrada entre ellas, sola en su fila
            nv = [n for n in orden if not es_fuera(n)]
            antes_ = lambda a, b: nv.index(a) < nv.index(b)
            ida = [k for k in carriles if k[0] in nv and k[1] in nv and antes_(*k)]
            col = lambda n: 'r' if n in lat else 'f'
            for n in nv:
                hijos_ = {col(k[1]) for k in ida if k[0] == n}
                if es_dec(n) and hijos_ == {'r', 'f'}:
                    centro_.add(n)
            minimo, capa_ = {}, {}
            for _ in range(60):
                capa_ = {}
                for n in nv:
                    capa_[n] = max([capa_[k[0]] + 1 for k in ida if k[1] == n] + [minimo.get(n, 0)])
                choque = None
                for c_ in sorted(set(capa_.values())):
                    en = [n for n in nv if capa_[n] == c_]
                    if len(en) > 1 and (any(n in centro_ for n in en) or len({col(n) for n in en}) < len(en)):
                        choque = next(n for n in en[1:] if n in centro_ or en[0] in centro_ or col(n) in {col(x) for x in en[:en.index(n)]})
                        break
                if choque is None:
                    break
                minimo[choque] = capa_[choque] + 1
            capas = [[n for n in nv if capa_[n] == c_] for c_ in range(max(capa_.values()) + 1)]
            capas = [c_ for c_ in capas if c_]
            filas = [c_[0] for c_ in capas]
            pos = {n: i for i, c_ in enumerate(capas) for n in c_}
            carr_l = {k for k in carriles if k[0] in nv and k[1] in nv and pos[k[1]] >= pos[k[0]]}
        else:
            filas = [n for n in orden if n not in lat and not es_fuera(n) and not any(n in v for v in bajo.values())]
            for a_, ls in bajo.items():
                i_ = filas.index(a_) + 1
                filas[i_:i_] = ls
            pos = {n: i for i, n in enumerate(filas)}
            pos.update({n: pos[a] for n, a in lat.items()})
        pos.update({n: pos[u] for n, u in u_f.items()})
        carr_l |= carr_f              # lo de fuera, aparte: junto a su caja (451)
        pares = {tuple(k) for k in carriles}
        recta = lambda a, b: pos[b] == pos[a] + 1 or (pos[b] == pos[a] - 1 and (b, a) not in pares)
        izq = {k: (pos[k[0]], pos[k[1]]) for k in carriles if pos[k[0]] < pos[k[1]] and not recta(*k) and k not in carr_l}
        der = {k: (pos[k[0]], pos[k[1]]) for k in carriles if pos[k[0]] > pos[k[1]] and not recta(*k) and k not in carr_l}
        ni, nd = niveles(izq), niveles(der)
        # en cada abierta, los de los pasillos, a su lado; los rectos con la de arriba entran por su techo: a la derecha,
        # lejos de su pestaña, que no se mueve (483); con la de abajo, a la izquierda. La variante cambia de lado alguno, y
        # esqueleto se queda con la que menos se cruza y no pisa una pestaña
        rectos = sorted((n, k) for n in U for k in carriles if n in k and k not in izq and k not in der and k not in carr_f)
        gira = {nk: bool(variante >> i & 1) for i, nk in enumerate(rectos)}      # la variante cambia de lado alguno
        if dibuja and '_pre' not in m:
            L.n_variantes = 2 ** min(len(rectos), 6)
        # a cada lado, el sitio de lo de fuera: su nombre, su bolita y su flecha corta (451)
        # (en vertical, todo a la derecha: a la izquierda no queda sitio en un móvil)
        MR = max([max(ancho_f(n), etq_f(n)[0] + BOLA + 8) for n in fuera_ids], default=0) + G if fuera_ids else 0
        wni = PAS * (max(ni.values()) + 1) + 8 if ni else 0
        wnd = PAS * (max(nd.values()) + 1) + 8 if nd else 0
        ML = 0
        x0 = X + ML + wni
        wc = W - (x0 - X) - wnd - MR

        rels = {n: _colocar(L, dentro[n], o, 0, 0, wc - 2 * PAD - 2 * CH - 16, extra, sub(n), [], False, uniones)[2] for n in U}
        for n in U:
            arriba_de = lambda k, n=n: pos[k[1] if k[0] == n else k[0]] < pos[n]
            lados_n = {k: 'i' if k in izq else 'd' if k in der else 'di'[(not arriba_de(k)) != gira.get((n, k), False)]
                       for k in carriles if n in k and k not in carr_f}
            # el carril recto de un solo flujo cuya caja le queda de frente: entra o sale recto, sin canal; así cada
            # flujo va por donde iba su carril, por su mismo lado (483)
            for k in [k for k in lados_n if k not in izq and k not in der and len(carriles[k]) == 1]:
                b = de_dentro(n, carriles[k][0]['de'] if k[0] == n else carriles[k][0]['a'])
                if de_frente(n, b, 'a' if arriba_de(k) else 'b', wc - 2 * PAD - 2 * CH - 16, True):
                    frente[(n, k)] = b
                    del lados_n[k]
                    if k[1] == n:
                        fls[k] = dict(fls[k], clases=fls[k]['clases'] | {'sin-punta'})
            # los de un mismo par, sin cruzarse: junto al borde, el que llega más lejos (por arriba, el de la caja de más
            # abajo; por abajo, el de la de más arriba); con la misma caja, el que más lejos va en la otra
            def y_en(n2, k):
                if n2 not in rels:
                    return 0
                return min((rels[n2][b].cy for f in carriles[k] for b in [de_dentro(n2, f['de'] if k[0] == n2 else f['a'])]
                            if b in rels[n2]), default=0)
            clave = lambda k, n=n: (k not in der and k not in izq, pos[k[0]] + pos[k[1]],
                                    -y_en(n, k) if arriba_de(k) else y_en(n, k),
                                    -y_en(k[1] if k[0] == n else k[0], k))
            # los que salen, repartidos entre los dos lados (449): cada uno, hacia donde quede su destino; si queda
            # enfrente, al lado que lleve menos (los de los pasillos cuentan); de arriba abajo, sin cruzarse
            cuenta = {sd: sum(1 for k, v in lados_n.items() if k[0] == n and v == sd and (k in izq or k in der)) for sd in 'id'}
            medio = lambda r: (min(q.x for c, q in r.items() if c != '_ext') + max(q.r for c, q in r.items() if c != '_ext')) / 2

            def x_en(n2, k):          # la x de la caja de k en la abierta n2 (en la cerrada, su medio)
                if n2 not in rels:
                    return medio(rels[n])
                return next((rels[n2][b].cx for f in carriles[k] for b in [de_dentro(n2, f['de'] if k[0] == n2 else f['a'])]
                             if b in rels[n2]), medio(rels[n2]))
            for k in sorted((k for k in lados_n if k[0] == n and k not in izq and k not in der), key=lambda k: y_en(n, k)):
                dx = x_en(k[1], k) - x_en(n, k)
                sd = ('d' if dx > 0 else 'i') if abs(dx) > 20 else min('id', key=lambda s_: cuenta[s_])
                if abs(dx) <= 20 and gira.get((n, k)):    # enfrente: la variante prueba el otro lado
                    sd = 'di'[sd == 'd']
                lados_n[k] = sd
                cuenta[sd] += 1
            poner_canales(n, lados_n, clave)
        # sitio fuera de cada lado para los canales de fuera (449): la columna se estrecha lo justo
        # (repartidos entre los dos lados: la mitad de los flujos de la que más tiene; el primero cabe en el margen)
        md = max([CH * (-(-pot(n) // 2) - 1) + MBC - 8 for n in orden if pot(n)], default=0)
        mi = max(md - (MBC - 8), 0)   # a la izquierda, el aire de su borde cabe en el margen del dibujo
        x0, wc = x0 + mi, wc - mi - md
        if dibuja:                    # lo que no se reparte: los que salen de más por un lado (449; esqueleto elige)
            L.desreparto = getattr(L, 'desreparto', 0) + sum(max(abs(nf(n, 'i') - nf(n, 'd')) - 1, 0) for n in U)

        def hueco(i):                 # entre las filas i e i + 1: con etiqueta, 72; sin ella, el de la flecha; sin nada, 20
            cruzan = [k for k in carriles if min(pos[k[0]], pos[k[1]]) <= i < max(pos[k[0]], pos[k[1]]) and (k not in carr_l or capas and k not in carr_f)]
            return 72 + extra if any(fls[k]['etiqueta'] for k in cruzan) else 32 if cruzan else 20     # crece solo el que lleva etiqueta o flecha

        def hueco_capa(i):            # (470) entre dos filas, el mismo en toda la figura; crece solo donde lo pide una
            # etiqueta que va en él, al lado de una flecha que baja recta (las de las puntas, no), y lo justo para ella
            base = 40 + extra
            col_ = lambda n: 'c' if n in centro_ else 'r' if n in lat else 'f'
            pide = [base]
            for k in carriles:
                a_, b_ = k
                if k in carr_f or pos[a_] != i or pos[b_] != i + 1 or not fls[k]['etiqueta']:
                    continue
                if col_(a_) == col_(b_) or (col_(a_) == 'c') is False and not es_dec(a_):
                    med = _medida_etiqueta(L, fls[k]['etiqueta'], 1) or _medida_etiqueta(L, fls[k]['etiqueta'], 2)
                    if med:
                        pide.append(med[2] + 28 + extra)
            return max(pide)
        y = Y + ini_d                 # (469: encima, la entrada que la arranca)
        if dos:                       # las dos columnas, juntas y centradas: la del flujo y la de las ramas
            wf, ws, gl = dos
            if wf + ws + gl > wc:     # (sin pasar de lo que hay)
                q = (wc - gl) / (wf + ws)
                wf, ws = wf * q, ws * q
            xm = x0 + (wc - wf - ws - gl) / 2
            if lado_l == 'i':         # (con sitio, a su izquierda, para lo de fuera de la rama: 463)
                xm = max(xm, x0 + ml_)
            x_flujo, x_rama = (xm, xm + wf + gl) if lado_l == 'd' else (xm + ws + gl, xm)
        pend = []                     # la rama de la decisión de antes: en la fila siguiente, junto a lo que sigue (464)

        def poner_rama(ls, y_):       # sus cajas, una bajo otra, en su orden, desde y_; devuelve dónde acaban
            fin, antes = y_, None
            for l in ls:
                # (entre dos de la rama, sitio para la etiqueta de su flecha)
                con_et = antes and any(fls[k]['etiqueta'] for k in carriles if set(k) == {antes, l})
                yl = y_ if antes is None else fin + (40 + extra if con_et else 24)
                poner_n(l, R(x_rama, yl, ws, alto(l, ws)))
                fin, antes = cs[l].b, l
            return fin
        if capas:                     # (464) cada capa, una fila: la rama a un lado, el flujo al otro, la decisión centrada
            # (centrada en el hueco entre las dos columnas: lo que sale recto por debajo pasa por en medio)
            xc_ = (x_flujo + wf / 2 + x_rama + ws / 2) / 2
            L.centradas = getattr(L, 'centradas', set()) | centro_
            for i, c_ in enumerate(capas):
                # (470) las de una misma fila, del mismo alto; todas, del mismo ancho (también las decisiones)
                anch = lambda n: wdec[0] if es_dec(n) and wdec[0] else ws if n in lat else wf
                h_ = max(alto(n, anch(n)) for n in c_)
                for n in c_:
                    w_ = anch(n)
                    cx_ = xc_ if n in centro_ else x_rama + ws / 2 if n in lat else x_flujo + wf / 2
                    poner_n(n, R(cx_ - w_ / 2, y, w_, h_))
                y = max(cs[n].b for n in c_) + (hueco_capa(i) if i < len(capas) - 1 else 0)
        for i, n in enumerate(filas):
            if capas:
                break
            w = wc if blq(n) else BOLA if es_fuera(n) else min(wc, a_medida(n))
            poner_n(n, R(x0 + (wc - w) / 2, y, w, alto(n, w)))
            y += cs[n].h + (hueco(i) if i < len(filas) - 1 else 0)
        # lo de fuera, a la altura de lo suyo: las entradas, a la izquierda; las salidas, a la derecha (451)
        x_d = x0 + wc + md + (PAS * (max(nd.values()) + 1) + 8 if nd else 0)
        x_lado = md + (PAS * (max(nd.values()) + 1) + 8 if nd else 0)

        def cerca_v(n):
            r_, _, _ = objetivo(n)
            u = u_f[n]
            yc = r_.cy if not blq(u) or u in U and r_ is not cs[u] else cs[u].y + T(u) + (cs[u].h - T(u)) / 2
            # junto a lo suyo (en la vertical ancha, las cajas no llegan al borde: 454), si a su lado no hay otra caja;
            # si no, en la columna de lo de fuera
            px = min(x_d, cs[u].r + x_lado) + G
            if u in U and any(b2 == objetivo_caja(n) and sd != 'f' for _, _, b2, sd in flujos_de(u)):
                # (a una caja de una abierta a la que llega por su lado un carril, a su altura: lo de fuera, más abajo,
                # que no se lea como parte de él)
                yc = r_.cy + r_.h / 4
            if objetivo_caja(n) in getattr(L, 'centradas', ()):   # (sus puntas, para sus consecuencias: lo de fuera, por encima)
                yc = r_.cy - r_.h / 4
                px = x_d + G
            elif dos and u in lat and u not in centro_ and lado_l == 'i':   # una de la rama de la izquierda: a su izquierda (463)
                nodos[n]['lado_nombre'] = 'ai'
                px = cs[u].x - G - BOLA
            elif any(c != u and not es_fuera(c) and c != '_ext' and r.x >= cs[u].r - 1 and r.y < yc + 40 and r.b > yc - 40
                   for c, r in cs.items()):
                px = x_d + G
            return yc, alto_f(n) + BOLA / 2 + etq_f(n)[1] + 18, lambda c, px=px: R(px, c - BOLA / 2, BOLA, BOLA)
        a_izq = lambda n: dos and u_f[n] in lat and u_f[n] not in centro_ and lado_l == 'i'
        poner_fuera('*', cerca_v, True, lambda n: not a_izq(n) and n not in arranque)   # (en horizontal, no: la pestaña manda dónde empiezan)
        poner_fuera('*', cerca_v, True, lambda n: a_izq(n) and n not in arranque)
        for n in arranque:            # (469) encima de su caja, en su centro
            poner_n(n, R(cs[u_f[n]].cx - BOLA / 2, cs[u_f[n]].y - G - BOLA, BOLA, BOLA))
        if fuera_ids:
            y = max([y] + [cs[n].b + alto_f(n) / 2 for n in fuera_ids])
        cajas_d = [r for c, r in cs.items() if c not in fuera_ids]   # lo que ocupa a lo ancho, con sus pasillos
        cs['_ext'] = (x0 - mi - 8 - PAS * (max(ni.values()) + 1) - X if ni else min(r.x for r in cajas_d) - mi - X,
                      x0 + wc + md + 8 + PAS * (max(nd.values()) + 1) - X if nd else max(r.r for r in cajas_d) + md - X)
        if not dibuja:
            return W, y - Y, cs
        huecos_v = [(cs[filas[i]].b, cs[filas[i + 1]].y) for i in range(len(filas) - 1)]
        franjas = lambda g, de_abajo, eh: ([g[1] - 6 - eh, (g[0] + g[1] - eh) / 2, g[0] + 6] if de_abajo
                                           else [g[0] + 6, (g[0] + g[1] - eh) / 2, g[1] - 6 - eh])
        lados, escalones = {}, {}
        for sd, grupo in (('i', izq), ('d', der)):
            for k in grupo:
                a, b = k
                lados.setdefault((a, sd), []).append((k, 1 if pos[b] > pos[a] else -1, abs(pos[b] - pos[a])))
                lados.setdefault((b, sd), []).append((k, 1 if pos[a] > pos[b] else -1, abs(pos[b] - pos[a])))
        pt = puertos(lados)
        py0 = lambda n, sd, k: cs[n].y + T(n) + (cs[n].h - T(n)) * pt[(n, sd, k)]

        def py(n, sd, k):             # en una abierta, el de un solo flujo, a la altura de su caja: sale o entra recto (449)
            if n in U and len(carriles[k]) == 1 and (n, k) in canales and not a_ella(n, k):
                b = de_dentro(n, carriles[k][0]['de'] if k[0] == n else carriles[k][0]['a'])
                if b != n and (b, canales[(n, k)][0]) not in corridas(n, cs[n].w - 2 * PAD):
                    return caja_de(n, b).cy
            return py0(n, sd, k)
        llegadas = {}
        for k in fls:
            a, b = k
            entre = range(min(pos[a], pos[b]), max(pos[a], pos[b]))       # los huecos entre filas que cruza
            if k in carr_f:           # (lo de fuera, al final: sin tramos con lo demás)
                continue
            if k in carr_l and capas:  # (464) por capas: de su punta, de lado hasta su columna y abajo; o recta; o con codo
                A, B = cs[a], cs[b]

                def x_llega(x, A=A, B=B, b=b, paso=None):   # (dos que llegan a la misma caja desde arriba, cada una por su sitio)
                    usadas = llegadas.setdefault(b, [])
                    if paso:                  # (de la punta: la de la decisión más baja, por dentro; las de más arriba,
                        # más allá, sin cruzar lo que sale de aquella)
                        x += paso * sum(1 for d in nodos if (d, b) in carriles and d != a and es_dec(d)
                                        and pos.get(d, -1) > pos[a] and (cs[d].cx < cs[b].cx) == (A.cx < B.cx))
                    paso = paso or (-24 if A.cx < B.cx else 24)
                    while any(abs(x - u_) < 12 for u_ in usadas) and B.x + 16 <= x + paso <= B.r - 16:
                        x += paso
                    usadas.append(x)
                    return x
                if pos[a] == pos[b]:                         # en la misma fila: de lado
                    der_ = B.cx > A.cx
                    pts = [(A.r if der_ else A.x, A.cy), (B.x if der_ else B.r, A.cy)]
                    xa = pts[0][0]
                    carril(k, pts, lambda w, eh, xa=xa, A=A, der_=der_: [R(xa + 8 if der_ else xa - 8 - w, A.cy - 6 - eh, w, eh),
                                                                         R(xa + 8 if der_ else xa - 8 - w, A.cy + 6, w, eh)])
                    continue
                if abs(A.cx - B.cx) < 1:
                    pts = [(A.cx, A.b), (A.cx, B.y)]
                    xs_, ys_ = A.cx, A.b
                elif es_dec(a) and (A.x < B.cx < A.x + 24 or A.r - 24 < B.cx < A.r):
                    # (bajo su lado inclinado: sale de él, recta hacia abajo)
                    xl = x_llega(B.cx)
                    d_ = min(xl - A.x, A.r - xl)
                    y0_ = A.cy + (A.h / 2) * min(1, d_ / 18)
                    pts = [(xl, y0_), (xl, B.y)]
                    xs_, ys_ = xl, y0_
                elif es_dec(a) and not (A.x + 24 <= B.cx <= A.r - 24):
                    der_ = B.cx > A.cx
                    xa = A.r if der_ else A.x
                    xl = x_llega(B.cx, paso=24 if der_ else -24)     # (lejos de la decisión)
                    pts = [(xa, A.cy), (xl, A.cy), (xl, B.y)]
                    carril(k, pts, lambda w, eh, xa=xa, A=A, xl=xl, der_=der_: [
                        R(xa + 8 if der_ else xa - 8 - w, A.cy - 6 - eh, w, eh),
                        R(xl + 8 if der_ else xl - 8 - w, A.cy + 6, w, eh), R(xl - 8 - w if der_ else xl + 8, A.cy + 6, w, eh)])
                    continue
                elif A.x + 16 <= B.cx <= A.r - 16:
                    pts = [(B.cx, A.b), (B.cx, B.y)]
                    xs_, ys_ = B.cx, A.b
                elif B.x + 24 <= A.cx <= B.r - 24:
                    pts = [(A.cx, A.b), (A.cx, B.y)]
                    xs_, ys_ = A.cx, A.b
                else:
                    ym = (A.b + B.y) / 2 if pos[b] == pos[a] + 1 else B.y - 20
                    pts = [(A.cx, A.b), (A.cx, ym), (B.cx, ym), (B.cx, B.y)]
                    xs_, ys_ = A.cx, A.b
                carril(k, pts, lambda w, eh, xs_=xs_, ys_=ys_: [R(xs_ + 8, ys_ + 6, w, eh), R(xs_ - 8 - w, ys_ + 6, w, eh),
                                                                R(xs_ + 8, ys_ + 24, w, eh)])
                continue
            if k in carr_l:           # a su rama (452): de lado y, si está más arriba o más abajo, el codo
                A, B = cs[a], cs[b]
                if abs(A.cx - B.cx) < 1:                     # dos de la rama, una bajo otra: recta
                    pts = [(A.cx, A.b), (A.cx, B.y)] if B.y >= A.b else [(A.cx, A.y), (A.cx, B.b)]
                    y1_, y2_ = sorted((pts[0][1], pts[1][1]))
                    carril(k, pts, lambda w, eh, A=A, y1_=y1_, y2_=y2_: [R(A.cx + 8, (y1_ + y2_ - eh) / 2, w, eh),
                                                                         R(A.cx - 8 - w, (y1_ + y2_ - eh) / 2, w, eh)])
                    continue
                der_ = B.cx > A.cx                           # hacia la derecha o hacia la izquierda
                xa = A.r if der_ else A.x
                if B.y + 6 <= A.cy <= B.b - 6:               # a su altura: recta, de lado
                    pts = [(xa, A.cy), (B.x if der_ else B.r, A.cy)]
                elif a in lat and b not in lat:              # de la rama al flujo: baja (o sube) y entra de lado
                    pts = [(A.cx, A.b if B.cy > A.b else A.y), (A.cx, B.cy), (B.x if der_ else B.r, B.cy)]
                    otra = [cs[l] for l in lat if l != a and abs(cs[l].cx - A.cx) < 1 and min(A.b, B.cy) < cs[l].cy < max(A.y, B.cy)]
                    if otra:                                 # (otra de la rama en medio: sale hacia el hueco y baja por él)
                        sig = min(otra, key=lambda r: abs(r.y - A.b)) if B.cy > A.b else max(otra, key=lambda r: r.b)
                        yh = (A.b + sig.y) / 2 if B.cy > A.b else (sig.b + A.y) / 2
                        xg = (A.r + B.x) / 2 if der_ else (A.x + B.r) / 2
                        xs_ = A.cx + (A.w / 4 if der_ else -A.w / 4)
                        pts = [(xs_, A.b if B.cy > A.b else A.y), (xs_, yh), (xg, yh), (xg, B.cy), (B.x if der_ else B.r, B.cy)]
                        carril(k, pts, lambda w, eh, xg=xg, B=B, yh=yh, der_=der_: [
                            R(xg + 8 if der_ else xg - 8 - w, (yh + B.cy - eh) / 2, w, eh),
                            R(xg + 8 if der_ else xg - 8 - w, B.cy - 8 - eh, w, eh)])
                        continue
                else:                                        # del flujo a la rama: de lado y el codo
                    pts = [(xa, A.cy), (B.cx, A.cy), (B.cx, B.b if A.cy > B.b else B.y)]
                carril(k, pts, lambda w, eh, A=A, B=B, xa=xa, der_=der_: [
                    R(xa + 8 if der_ else xa - 8 - w, A.cy - 6 - eh, w, eh), R(xa + 8 if der_ else xa - 8 - w, A.cy + 6, w, eh),
                    R(B.cx + 8, (A.cy + B.cy - eh) / 2, w, eh), R(A.cx + 8, (A.b + B.cy - eh) / 2, w, eh)])
                continue
            if dos and k not in carr_l and abs(cs[a].cx - cs[b].cx) >= 1 and not blq(a) and not blq(b) and not es_fuera(a) \
                    and not es_fuera(b) and pos[b] == pos[a] + 1:
                A, B = cs[a], cs[b]
                if es_dec(a) and (B.cx > A.r - 18 or B.cx < A.x + 18):   # de la decisión centrada a lo que sigue (464)
                    der_ = B.cx > A.cx
                    xa = A.r if der_ else A.x
                    pts = [(xa, A.cy), (B.cx, A.cy), (B.cx, B.y)]
                    carril(k, pts, lambda w, eh, A=A, B=B, xa=xa, der_=der_: [
                        R(xa + 8 if der_ else xa - 8 - w, A.cy - 6 - eh, w, eh), R(B.cx + 8, A.cy + 6, w, eh),
                        R(B.cx - 8 - w, A.cy + 6, w, eh)])
                    continue
                ym = (A.b + B.y) / 2                         # a la decisión centrada: baja, se acerca y entra por arriba
                pts = [(A.cx, A.b), (A.cx, ym), (B.cx, ym), (B.cx, B.y)]
                carril(k, pts, lambda w, eh, A=A, B=B, ym=ym: [R(A.cx + 8, (A.b + ym - eh) / 2, w, eh), R(B.cx + 8, (ym + B.y - eh) / 2, w, eh)])
                continue
            if k in izq:
                x = x0 - mi - 8 - PAS * ni[k] - PAS / 2
                carril(k, [(cs[a].x, py(a, 'i', k)), (x, py(a, 'i', k)), (x, py(b, 'i', k)), (cs[b].x, py(b, 'i', k))],
                       lambda w, eh, x=x, entre=entre: [R(x + 10, yy, w, eh) for i in entre for yy in franjas(huecos_v[i], True, eh)])
            elif k in der:
                x = x0 + wc + md + 8 + PAS * nd[k] + PAS / 2
                carril(k, [(cs[a].r, py(a, 'd', k)), (x, py(a, 'd', k)), (x, py(b, 'd', k)), (cs[b].r, py(b, 'd', k))],
                       lambda w, eh, x=x, entre=entre: [R(x - 10 - w, yy, w, eh) for i in entre for yy in franjas(huecos_v[i], True, eh)])
            else:
                xr = cs[a].cx if dos and not blq(a) and not blq(b) and not es_fuera(a) and not es_fuera(b) else x0 + wc / 2
                arr = b if pos[a] < pos[b] else a          # la de abajo: si está abierta, se entra junto a su pestaña
                g = huecos_v[min(pos[a], pos[b])]
                if a in U or b in U:      # por el canal de cada abierta; la cerrada, al del otro extremo (o, si da en su
                    # pestaña, al medio); si no casan, con un escalón
                    def x_de(n):  # por su canal; de frente, por el medio, pasada su pestaña si entra por arriba
                        if a_ella(n, k):
                            return xr if n != arr else max(xr, cs[n].x + fin_pestana(n))
                        if (n, k) not in frente:
                            return chx(n, k)
                        B = caja_de(n, frente[(n, k)])
                        x_ = max(xr, cs[n].x + fin_pestana(n)) if n == arr else xr
                        return x_ if B.x + 12 <= x_ <= B.r - 12 else B.cx
                    xe = {n: x_de(n) for n in k if n in U}
                    if len(xe) == 2 and all((n, k) in frente for n in k):     # las dos de frente: a la vez, si cabe
                        x_ = max(xe.values())
                        if all(caja_de(n, frente[(n, k)]).x + 12 <= x_ <= caja_de(n, frente[(n, k)]).r - 12 for n in k):
                            xe = {n: x_ for n in k}
                    for n, otra in ((a, b), (b, a)):
                        if n not in xe:   # la cerrada: su pestaña solo estorba si se entra por arriba
                            p_ = L.pestanas.get(n)
                            xe[n] = xe[otra] if p_ is None or n != arr or not p_[0] - 6 <= xe[otra] <= p_[1] + 6 else xr
                            if not cs[n].x + 12 <= xe[n] <= cs[n].r - 12:     # una caja suelta, más estrecha: su medio
                                xe[n] = cs[n].cx
                    if abs(xe[a] - xe[b]) < 1:
                        xr = xe[a]
                    else:
                        # su escalón, a media altura del hueco o, si otro ya va por ahí, junto a él (449)
                        x1_, x2_ = sorted((xe[a], xe[b]))
                        ym = next(y_ for d_ in (0, -CH, CH, -2 * CH, 2 * CH) for y_ in [(g[0] + g[1]) / 2 + d_]
                                  if not any(abs(y_ - y2) < 6 and x1_ < q2 and q1 < x2_ for y2, q1, q2 in escalones.get(g, ())))
                        escalones.setdefault(g, []).append((ym, x1_, x2_))
                        xs_ = (xe[a], xe[b])
                        pts = ([(xs_[0], cs[a].b), (xs_[0], ym), (xs_[1], ym), (xs_[1], techo(b, xs_[1]))] if pos[a] < pos[b] else
                               [(xs_[0], techo(a, xs_[0])), (xs_[0], ym), (xs_[1], ym), (xs_[1], cs[b].b)])
                        # junto al tramo de su altura: arriba, el del canal (o el de la otra); abajo, el otro
                        x_arr, x_abj = pts[0][0], pts[-1][0]
                        carril(k, pts, lambda w, eh, g=g, ym=ym, x_arr=x_arr, x_abj=x_abj: [
                            R(xx, yy, w, eh) for yy in franjas(g, False, eh)
                            for xv in [x_arr if yy + eh / 2 < ym else x_abj] for xx in (xv + 10, xv - 10 - w)
                            if yy + eh <= ym - 2 or yy >= ym + 2] + [R((x_arr + x_abj - w) / 2, yy, w, eh) for yy in (ym - 8 - eh, ym + 8)])
                        continue
                elif arr in dentro:
                    nom = m['zonas'][nodos[arr]['bloque']][0]
                    xr = max(xr, cs[arr].x + 10 + ancho_texto(nom, L.fz, K_MONO) + len(nom) * L.fz * .06 + 26 + 14)
                pts = [(xr, cs[a].b), (xr, techo(b, xr))] if pos[a] < pos[b] else [(xr, techo(a, xr)), (xr, cs[b].b)]
                g = huecos_v[min(pos[a], pos[b])]
                carril(k, pts, lambda w, eh, g=g: [R(xx, yy, w, eh) for yy in franjas(g, False, eh) for xx in (xr + 10, xr - 10 - w)])
        if U:
            unir()
        for k in fls:
            if k in carr_f:
                dibujar_fuera(k)
        return W, y - Y, cs
    # en horizontal, la salida lateral de una decisión, debajo de ella, en su columna (452)
    lat_h = laterales()
    # (una sola por decisión y en una columna sin más: si no, su flecha cruzaría la de en medio)
    lat_h = {n_: a_ for n_, a_ in lat_h.items() if list(lat_h.values()).count(a_) == 1
             and not any(capa[x] == capa[a_] and x not in (a_, n_) and not es_fuera(x) for x in orden)}
    # (464) la de una decisión con otra salida a la columna siguiente: en esa columna, bajo aquella, y la decisión,
    # centrada en vertical entre las dos
    cen_h = {}
    for n_, a_ in lat_h.items():
        sig = [b for a, b in carriles if a == a_ and b != n_ and capa[b] == capa[a_] + 1 and not es_fuera(b)]
        if es_dec(a_) and len(sig) == 1 and not blq(a_) and not blq(sig[0]) and not blq(n_):
            cen_h[a_] = (sig[0], n_)
        capa[n_] = capa[a_] + 1 if a_ in cen_h else capa[a_]
    ncap = max(capa.values()) + 1
    # en su columna, arriba lo que llega por el pasillo de encima: su carril no cruza las de encima (483)
    por_encima = lambda n: any(b == n and capa[b] > capa[a] + 1 for a, b in carriles)
    col = [sorted((n for n in orden if capa[n] == c and not es_fuera(n)), key=lambda n: (not por_encima(n), n in lat_h))
           for c in range(ncap)]
    junto = lambda a, b: capa[b] == capa[a] + 1 and (a, b) not in carr_f   # a la columna siguiente: recto o escalón
    fila = {n: c.index(n) for c in col for n in c}
    fila.update({n: -1 for n in fuera_ids})
    abajo1 = lambda a, b: capa[b] == capa[a] and fila[b] == fila[a] + 1      # a la de debajo, en su columna
    arriba = {k: (capa[k[0]], capa[k[1]]) for k in carriles if capa[k[1]] > capa[k[0]] and not junto(*k) and k not in carr_f}
    abajo = {k: (capa[k[0]], capa[k[1]]) for k in carriles if capa[k[1]] <= capa[k[0]] and not abajo1(*k) and k not in carr_f}
    for n in U:                       # a la derecha, los que van hacia la derecha (o a su columna); a la izquierda, los demás
        otro = lambda k, n=n: k[1] if k[0] == n else k[0]
        # (lo que va por arriba entra por su techo: a la derecha, lejos de su pestaña, que no se mueve: 483)
        lados_n = {k: 'd' if capa[otro(k)] >= capa[n] or k in arriba else 'i' for k in carriles if n in k and k not in carr_f}
        # el flujo solo de su carril cuya caja ve de frente el lado por donde va: recto, sin canal (483)
        for k in [k for k in lados_n if len(carriles[k]) == 1 and not abajo1(*k)]:
            b = de_dentro(n, carriles[k][0]['de'] if k[0] == n else carriles[k][0]['a'])
            lado = 'a' if k in arriba else 'b' if k in abajo else 'd' if k[0] == n else 'i'
            if de_frente(n, b, lado):
                frente[(n, k)] = b
                del lados_n[k]
                if k[1] == n:
                    fls[k] = dict(fls[k], clases=fls[k]['clases'] | {'sin-punta'})
        poner_canales(n, lados_n, lambda k, otro=otro: (not junto(*k) and not junto(k[1], k[0]), capa[otro(k)]))

    def ancho_h(n):
        if es_fuera(n):
            return BOLA
        if n in dentro:
            return max(170, 2 * PAD + canal_w(n) + medir(n)[0])
        if blq(n):                    # cerrada, con sitio encima (y debajo) para sus puntos de fuera, pasada su pestaña (451)
            sus = [x for x in fuera_ids if u_f[x] == n]
            puntos = max([sum(paso_f(x) for x in sus if (x in ent_f) == arr) for arr in (True, False)], default=0)
            return max(ancho_texto(nodos[n]['nombre'], L.ft, K_MONO) + 40, 170,
                       (L.tab_bloque(nodos[n]['nombre'])[0] + 16 + puntos) if sus else 0)
        return a_medida(n)
    wcol = [max(ancho_h(n) for n in c) for c in col]
    na, nb = niveles(arriba), niveles(abajo)
    # entre dos columnas: con etiqueta, 80 o lo justo para ella en tres líneas; sin ella, el de la flecha; sin nada, 24
    hueco_c = []
    for c in range(ncap - 1):
        ks = [k for k in carriles if junto(*k) and capa[k[0]] == c]
        con = [ancho_min(fls[k]) + 10 for k in ks if fls[k]['etiqueta']]
        # y lo que ocupan fuera los canales de las abiertas de una y otra columna (449)
        lado_h = lambda n, k: 'd' if capa[k[1] if k[0] == n else k[0]] >= capa[n] or k in arriba else 'i'
        fuera_c = max([CH * pot(n, lambda k, n=n: lado_h(n, k) == 'd') + MBC - 2 for n in col[c] if pot(n)], default=0) + max(
            [CH * pot(n, lambda k, n=n: lado_h(n, k) == 'i') + MBC - 2 for n in col[c + 1] if pot(n)], default=0)
        # (470) el mismo en toda la figura; crece solo donde lo pide una etiqueta, y lo justo
        hueco_c.append((max([40] + con) + extra if con else 40) + fuera_c)

    def hueco_f(c, i):                # en una columna, entre las filas i e i + 1
        a, b = col[c][i], col[c][i + 1]
        ks = [k for k in carriles if set(k) == {a, b}]
        # y lo que baja por este hueco con su etiqueta: de una de arriba a una de más abajo en la columna (452)
        cruzan = [k for k in carriles if k not in carr_f and capa[k[0]] == capa[k[1]] == c
                  and min(fila[k[0]], fila[k[1]]) <= i < max(fila[k[0]], fila[k[1]])]
        return 72 + extra if any(fls[k]['etiqueta'] for k in ks + cruzan) else 32 if ks or cruzan else 20
    # por encima y por debajo, lo que sale por fuera (449)
    n_ab = {'b': max([pot(n, lambda k, n=n: k[0] == n) for n in orden], default=0)}
    # encima, las entradas de fuera; debajo, las salidas (451)
    MT = BOLA + G + max([alto_f(n) - BOLA for n in ent_f if n not in arranque] + [0]) / 2 if set(ent_f) - set(arranque) else 0
    MB = BOLA + G + 4 if sal_f else 0
    y0 = Y + (PAS * (max(na.values()) + 1) + 16 if na else 0) + MT
    cerradas0 = [alto(n, wcol[capa[n]]) for n in orden if fila[n] == 0 and blq(n) and n not in dentro]
    h0 = max(cerradas0, default=0)    # las carpetas cerradas de la primera fila, del mismo alto
    x = X + ini_d                     # (469: a la izquierda, la entrada que la arranca)
    x_cen = {}
    for c, ns in enumerate(col):
        y = y0
        for i, n in enumerate(ns):
            w = wcol[c] if blq(n) else ancho_h(n)
            h = h0 if fila[n] == 0 and blq(n) and n not in dentro else alto(n, w)
            if n in cen_h:            # (464: luego, cuando estén sus consecuencias)
                x_cen[n] = (x + (wcol[c] - w) / 2, w, h)
                continue
            poner_n(n, R(x + (wcol[c] - w) / 2, y, w, h))
            y += h + (hueco_f(c, i) if i < len(ns) - 1 else 0)
        x += wcol[c] + (hueco_c[c] if c < ncap - 1 else 0)
    for a_, (s_, r_) in cen_h.items():    # (464) la decisión, centrada en vertical entre sus dos consecuencias
        xa_, wa_, ha_ = x_cen[a_]
        poner_n(a_, R(xa_, (cs[s_].cy + cs[r_].cy) / 2 - ha_ / 2, wa_, ha_))
    fondo = max(r.b for r in cs.values())
    alto_total = fondo + (16 + PAS * (max(nb.values()) + 1) if nb else 0) + (CH * n_ab['b'] + MBC - 2 if n_ab['b'] else 0) - Y

    def cerca_h(n):                   # encima o debajo de lo suyo (o a su lado); su nombre, a su derecha
        r_, b, _ = objetivo(n)
        u = u_f[n]
        if lado_fuera(n) in 'id':
            px = cs[u].r + G if lado_fuera(n) == 'd' else cs[u].x - G - BOLA
            return r_.cy, max(BOLA, alto_f(n)) + 14, lambda c, px=px: R(px, c - BOLA / 2, BOLA, BOLA)
        xc = r_.cx
        if lado_fuera(n) == 'a' and blq(u):     # por arriba, sin cruzar la pestaña de su carpeta
            pest = (cs[u].x, cs[u].x + fin_pestana(u)) if u in dentro else L.pestanas.get(u, (0, 0))[:2]
            if pest[0] - 8 <= xc <= pest[1] + 8 and pest[1] + 16 <= r_.r - 12:
                xc = pest[1] + 16
        py = cs[u].y - G - BOLA if lado_fuera(n) == 'a' else max(cs[u].b, r_.b) + G
        return xc, paso_f(n), lambda c, py=py: R(c - BOLA / 2, py, BOLA, BOLA)
    for lado_ in 'abid':
        poner_fuera(lado_, cerca_h, solo=lambda n: n not in arranque)
    for n in arranque:                # (469) a la izquierda de su caja, a su altura
        poner_n(n, R(cs[u_f[n]].x - g_ini - BOLA, cs[u_f[n]].cy - BOLA / 2, BOLA, BOLA))
    if fuera_ids:
        alto_total = max(alto_total, max(cs[n].b for n in fuera_ids) + 4 - Y)
        x = max([x] + [cs[n].r + ancho_f(n) + 6 for n in fuera_ids])
    cs['_ext'] = (min(r.x for r in cs.values()) - X, max(r.r for r in cs.values()) - X)
    if not dibuja:
        return x - X, alto_total, cs
    lados = {}
    for sd, grupo in (('a', arriba), ('b', abajo)):
        for k in grupo:
            a, b = k
            lados.setdefault((a, sd), []).append((k, 1 if cs[b].cx > cs[a].cx else -1, abs(cs[b].cx - cs[a].cx)))
            lados.setdefault((b, sd), []).append((k, 1 if cs[a].cx > cs[b].cx else -1, abs(cs[b].cx - cs[a].cx)))
    pt = puertos(lados)
    px = lambda n, sd, k: cs[n].x + cs[n].w * pt[(n, sd, k)]
    cuerpo = lambda n: (cs[n].y + T(n), cs[n].b)
    # los que van a la columna siguiente: sus puertos, repartidos por el lado de cada caja, en el orden de su otro extremo
    sale, llega = {}, {}
    for k in carriles:
        if junto(*k):
            sale.setdefault(k[0], []).append(k)
            llega.setdefault(k[1], []).append(k)
    yp = {}
    for d, extremo, otro in ((sale, 0, 1), (llega, 1, 0)):
        for n, ks in d.items():
            ks.sort(key=lambda k: cs[k[otro]].cy)
            y_a, y_b = cuerpo(n)
            for j, k in enumerate(ks):
                yp[(k, extremo)] = y_a + (y_b - y_a) * (j + 1) / (len(ks) + 1)
    por_hueco = {}
    for k in carriles:
        if junto(*k):
            por_hueco.setdefault(capa[k[0]], []).append(k)
    corf_ = {n: corridas(n, None, True) for n in U}

    def altura(k):                    # a qué altura sale y llega un carril a la columna siguiente
        a, b = k
        ya, yb = yp[(k, 0)], yp[(k, 1)]
        fa, fb = (a, k) in frente, (b, k) in frente     # de frente: a la altura de su caja (483)
        ya, yb = (caja_de(a, frente[(a, k)]).cy if fa else ya), (caja_de(b, frente[(b, k)]).cy if fb else yb)
        if a in U and (a, k) in canales and len(carriles[k]) == 1:   # lo que sale por arriba o por abajo, a la altura
            # de su paso por fuera, hasta el escalón (449)
            c_ = corf_[a].get((de_dentro(a, carriles[k][0]['de']), canales[(a, k)][0]))
            if c_:
                return (cs[a].y + TAB - MBC - CH * c_[1] if c_[0] == 'a' else cs[a].b + MBC + CH * c_[1]), yb
        (ba, bb), (ca, cb) = cuerpo(a), cuerpo(b)
        if not fb and ca + 6 <= ya <= cb - 6 and (len(llega[b]) == 1 or fa):     # recto, a la altura de quien sale
            yb = ya
        elif not fa and ba + 6 <= yb <= bb - 6 and (len(sale[a]) == 1 or fb):   # o a la de quien llega
            ya = yb
        return ya, yb
    alturas = {k: altura(k) for k in carriles if junto(*k) and not abajo1(*k)}
    for k in fls:
        a, b = k
        if k in carr_f:               # (lo de fuera, al final: sin tramos con lo demás)
            continue
        if k in arriba or k in abajo:
            yl = (y0 - 16 - PAS * na[k] - PAS / 2) if k in arriba else fondo + 16 + PAS * nb[k] + PAS / 2
            sd = 'a' if k in arriba else 'b'
            xa, xb = px(a, sd, k), px(b, sd, k)
            def x_de(n, x_):          # por el canal de cada abierta; de frente, por el medio de su caja
                if n not in U or a_ella(n, k):
                    return x_
                if (n, k) not in frente:
                    return chx(n, k)
                B = caja_de(n, frente[(n, k)])
                x_ = max(B.cx, cs[n].x + fin_pestana(n)) if sd == 'a' else B.cx
                return x_ if x_ <= B.r - 12 else B.cx
            xa, xb = x_de(a, xa), x_de(b, xb)
            ys, ye = (techo(a, xa), techo(b, xb)) if k in arriba else (cs[a].b, cs[b].b)
            # a lo largo de su tramo, del medio hacia fuera, encima o debajo de él
            x1, x2 = min(xa, xb), max(xa, xb)
            carril(k, [(xa, ys), (xa, yl), (xb, yl), (xb, ye)],
                   lambda w, eh, x1=x1, x2=x2, yl=yl: [R(xx - w / 2, yy, w, eh) for xx in sorted(
                       range(int(x1 + w / 2 + 6), int(x2 - w / 2 - 6) + 1, 12), key=lambda v: abs(v - (x1 + x2) / 2)) or [(x1 + x2) / 2]
                       for yy in (yl + 10, yl - 10 - eh)])
        elif a in cen_h and b in cen_h[a]:    # (464) de su lado de arriba o de abajo, junto a la punta, a cada una
            A, B = cs[a], cs[b]
            xs_ = A.r - 18 - 12
            arr_ = B.cy < A.cy
            yb = B.cy if len(llega.get(b, [])) <= 1 else yp[(k, 1)]
            carril(k, [(xs_, A.y if arr_ else A.b), (xs_, yb), (B.x, yb)],
                   lambda w, eh, xs_=xs_, yb=yb, arr_=arr_, A=A: [
                       R(xs_ + 8, (A.y + yb - eh) / 2 if arr_ else (A.b + yb - eh) / 2, w, eh),
                       R(xs_ + 8, yb - 8 - eh if arr_ else yb + 8, w, eh), R(xs_ - 8 - w, (A.y + yb - eh) / 2 if arr_ else (A.b + yb - eh) / 2, w, eh)])
        elif abajo1(a, b):
            carril(k, [(cs[a].cx, cs[a].b), (cs[b].cx, techo(b, cs[b].cx))],
                   lambda w, eh: [R(cs[a].cx + 10, (cs[a].b + cs[b].y - eh) / 2, w, eh), R(cs[a].cx - 10 - w, (cs[a].b + cs[b].y - eh) / 2, w, eh)])
        else:
            ya, yb = alturas[k]
            xa, xb = cs[a].r, cs[b].x
            if abs(ya - yb) < 1:
                xm = (xa + xb) / 2
                carril(k, [(xa, ya), (xb, ya)], lambda w, eh, xm=xm, ya=ya: [R(xm - w / 2, ya - 8 - eh, w, eh), R(xm - w / 2, ya + 8, w, eh)])
            else:                     # un escalón en el hueco: los de un mismo hueco, cada uno por su sitio, sin cruzarse:
                # los que bajan, antes el que sale más abajo; los que suben, antes el que sale más arriba
                hs = sorted(por_hueco[capa[a]], key=lambda q: (alturas[q][0] < alturas[q][1],
                                                               -alturas[q][0] if alturas[q][0] < alturas[q][1] else alturas[q][0]))
                xm = xa + (xb - xa) * (hs.index(k) + 1) / (len(hs) + 1)
                carril(k, [(xa, ya), (xm, ya), (xm, yb), (xb, yb)],
                       lambda w, eh, xm=xm, ya=ya, yb=yb, xa=xa, xb=xb: [R(xm + 8, (ya + yb - eh) / 2, w, eh), R(xm - 8 - w, (ya + yb - eh) / 2, w, eh),
                                                                         R((xa + xm - w) / 2, ya - 8 - eh, w, eh), R((xm + xb - w) / 2, yb - 8 - eh, w, eh)])
    if U:
        unir()
    for k in fls:
        if k in carr_f:
            dibujar_fuera(k)
    return x - X, alto_total, cs


def sin_fallo(e):
    """El motivo de un error, sin «fallo de la skill: » delante (para citarlo dentro de otro)."""
    return str(e).removeprefix('fallo de la skill: ')


def verificar(L):
    """Después de dibujar (decisión 428), lo dibujado frente a lo concretado: cada nodo y cada flecha, dibujados (una
    vez, ya lo asegura el plano); cada caja, dentro de la carpeta de su zona y de ninguna otra. Si no, fallo de la skill."""
    m = getattr(L, 'm0', L.m)
    nodos = {k for c, k in L.plano if c == 'nodo'}
    if not nodos:                   # un tipo que no dibuja cajas (la secuencia, sus actores; el cuadrante...): nada que ver
        return
    # por niveles (483): lo de una carpeta cerrada no se ve; lo demás, todo (una flecha entre dos cerradas, su carril)
    zona = {n: z for z, (_, ids) in enumerate(m['zonas']) for n in ids} if hasattr(L, 'm0') else {}
    se_ve = lambda n: n not in zona or zona[n] in L.abiertas
    falta = [n for n in m['nodos'] if n not in nodos and se_ve(n)]
    if falta:
        raise Error(f'fallo de la skill: «{m["nodos"][falta[0]]["nombre"]}» no se dibuja (lo concretado, todo y una vez: decisión 428)')
    if m['tipo'] in ('estados', 'proceso'):
        flechas = {k for c, k in L.plano if c == 'flecha'}
        # por niveles, sus copias; la de una caja suelta a una carpeta abierta, el carril hasta su borde y su unión
        pares = {(v['de'], v['a']) for (c, _), v in L.plano.items() if c == 'flecha'}
        # (la de una zona, a su carpeta: la cerrada o la de dentro, «_…»)
        es = lambda x, a: x == a or a in m.get('corchetes', {}) and x.startswith('_')
        hecha = lambda f: any(d == f['de'] and es(a, f['a']) for d, a in pares) or any(
            (f['de'], k) in pares and any(d == k and es(a, f['a']) for d, a in pares) for _, k in pares)
        sin = [f for f in m['flechas'] if id(f) not in flechas and not hecha(f) and se_ve(f['de']) and se_ve(f['a'])
               and not (f['de'] == 'inicio' and entra_de_fuera(m, f['a']))]
        if sin:
            raise Error(f'fallo de la skill: la flecha «{sin[0]["de"]} > {sin[0]["a"]}» no se dibuja (lo concretado, todo y una vez: decisión 428)')
        # lo de fuera (447): cada bolita y su flecha, hasta su caja o, con su carpeta cerrada, hasta ella
        for e in m.get('exterior', []) if hasattr(L, 'm0') else []:
            f = e['flecha']
            if ('nodo', e['id']) not in L.plano:
                raise Error(f'fallo de la skill: el punto de fuera «{e["id"]}» no se dibuja (decisión 447)')
            if not (id(f) in flechas or hecha(f) if se_ve(e['caja']) else any(e['id'] in p for p in pares)):
                raise Error(f'fallo de la skill: la flecha «{f["de"]} > {f["a"]}» de fuera no se dibuja (decisión 447)')
    sale_cuanto_antes(L, m, zona)
    ids = {L.zid(nombre): set(xs) for nombre, xs in m['zonas'] + m.get('subzonas', [])}
    for z, r in L.marcos.items():
        if z not in ids:
            continue
        nombre = m.get('zona_nombre', {}).get(z, z)
        for n, c in L.cajas.items():
            dentro = r.x - 1 <= c.x and c.r <= r.r + 1 and r.y - 1 <= c.y and c.b <= r.b + 1
            if n in ids[z] and not dentro:
                raise Error(f'fallo de la skill: «{m["nodos"][n]["nombre"]}» queda fuera de su carpeta «{nombre}» (decisión 428)')
            if n not in ids[z] and n in m['nodos'] and r.corta(c):
                raise Error(f'fallo de la skill: «{m["nodos"][n]["nombre"]}» queda en la carpeta «{nombre}», que no es la suya (decisión 428)')


def tramo_dentro(p, r):
    """De un camino que empieza dentro de r: los tramos que recorre dentro hasta salir (el último, hasta el borde)."""
    dentro_ = lambda q: r.x + 1 < q[0] < r.r - 1 and r.y + 1 < q[1] < r.b - 1
    out = []
    for a, b in zip(p, p[1:]):
        out.append((a, b))
        if not dentro_(b):
            return out
    return out


def recorren_dentro(L, m, zona):
    """Cuántas flechas recorren por dentro su carpeta más de lo justo para salir (449): para elegir la variante."""
    n = 0
    for f, p in getattr(L, 'caminos', []):
        z = zona.get(f['de'])
        if z is None or z not in getattr(L, 'abiertas', ()) or f['a'] in m['zonas'][z][1] or f['a'].startswith('_c'):
            continue
        r = L.marcos.get(L.zid(m['zonas'][z][0]))
        if r is not None and len(p) > 1 and len(tramo_dentro(p, R(r.x, r.y + 22, r.w, r.h - 22))) > 1:
            n += 1
    return n


def sale_cuanto_antes(L, m, zona):
    """Decisión 449: con su carpeta abierta, lo que sale de una caja hacia fuera de la carpeta la deja nada más salir
    de su caja: dentro, un solo tramo recto, hasta el borde. Si no, fallo de la skill."""
    if not hasattr(L, 'm0'):
        return
    for f, p in L.caminos:
        z = zona.get(f['de'])
        if z is None or z not in L.abiertas or f['a'] in m['zonas'][z][1] or f['a'].startswith('_c'):
            continue
        r = L.marcos.get(L.zid(m['zonas'][z][0]))
        if r is None or len(p) < 2:
            continue
        td = tramo_dentro(p, R(r.x, r.y + 22, r.w, r.h - 22))     # su cuerpo, bajo la pestaña
        # (con su lado tapado, sube o baja lo justo al hueco de encima o de debajo y sale recto por él)
        if len(td) == 2 and abs(td[0][0][0] - td[0][1][0]) < 1 and abs(td[0][0][1] - td[0][1][1]) <= 24 + 1 and not any(
                seg_rect(*td[1], 1).corta(R(c.x + 2, c.y + 2, c.w - 4, c.h - 4)) for c in L.cajas.values()):
            continue
        if len(td) > 1:
            t = f.get('etiqueta') or f'{f["de"]} > {f["a"]}'
            raise Error(f'fallo de la skill: la flecha «{t}» recorre por dentro su carpeta «{m["zonas"][z][0]}» más de lo '
                        'justo para salir (decisión 449)')


ANCHO_MAX_H = 4000      # la horizontal con scroll, hasta este ancho; más, no se ofrece (decisión 431)


def por_niveles(m):
    """Un proceso o unos estados con carpetas se dibujan por niveles (decisiones 435 a 446, tarea 483): el esqueleto
    con las carpetas cerradas, cada una que se abre en su sitio sin mover las demás y sus uniones, par a par."""
    return m['tipo'] in ('estados', 'proceso') and bool(m['zonas'] or m.get('exterior'))


MAX_TODAS = 5           # hasta 5 carpetas, una vista por cada combinación de abiertas; con más, cada una sola y todas


def vistas_niveles(m):
    """Las vistas de una figura por niveles, [(nombre, abiertas)]: «cerrado»; cada combinación de carpetas abiertas,
    «b0-2» (con más de MAX_TODAS carpetas, cada una sola), y «todo», todas abiertas."""
    nz = len(m['zonas'])
    if not nz:                        # sin carpetas (solo lo de fuera): una vista
        return [('todo', ())]
    cs = [c for r in range(1, nz) for c in combinations(range(nz), r)] if nz <= MAX_TODAS else [(z,) for z in range(nz)]
    return [('cerrado', ())] + [('b' + '-'.join(map(str, c)), c) for c in cs] + [('todo', tuple(range(nz)))]


def dibujar(m, o, cajas='desplegadas', forma='redondeada', hueco=True):
    if por_niveles(m):      # con carpetas, por niveles: todas abiertas, en su sitio (483)
        return esqueleto(m, o, 'desplegadas' if cajas == 'desplegadas' else 'plegadas', forma,
                         abiertas=tuple(range(len(m['zonas']))), uniones=True)
    if o == 'h' and m['tipo'] in ('estados', 'proceso'):
        # decisión 431: si la horizontal no cabe en 960, se dibuja al ancho que pide (con scroll lateral en la figura)
        for _ in range(6):
            try:
                L = _dibujar_mejor(m, o, cajas, forma, hueco)
                break
            except Error as e:
                pide = re.search(r'\((\d+) > \d+\)', str(e))
                if not pide or int(pide.group(1)) > ANCHO_MAX_H or int(pide.group(1)) <= (m.get('_ancho_h') or ANCHO['h']):
                    raise
                m = dict(m, _ancho_h=-(-int(pide.group(1)) // 8) * 8 + 8)
        else:
            raise Error('no cabe en horizontal')
    elif o == 'h' and m['tipo'] in ('arquitectura', 'piezas'):
        # decisión 474: si no cabe en 960, crece hasta ANCHO_H_SIN_SCROLL, entera y sin scroll
        try:
            L = _dibujar_mejor(m, o, cajas, forma, hueco)
        except Error as e:
            pide = re.search(r'\((\d+) > \d+\)', str(e))
            if not pide or int(pide.group(1)) > ANCHO_H_SIN_SCROLL:
                raise
            L = _dibujar_mejor(dict(m, _ancho_h=min(ANCHO_H_SIN_SCROLL, -(-int(pide.group(1)) // 8) * 8)), o, cajas, forma, hueco)
    else:
        L = _dibujar_mejor(m, o, cajas, forma, hueco)
    if o == 'h' and m['tipo'] in ('estados', 'proceso', 'arquitectura', 'piezas'):
        # la horizontal es opcional: si una línea cruza una caja ajena, a ese ancho se ve la vertical (decisión 429)
        por_caja = medidas(L, L.m)['por_caja']
        if por_caja:
            raise Error(f'no cabe en horizontal sin cruzar una caja ({por_caja[0]})')
    verificar(L)
    return L


def _dibujar_mejor(m, o, cajas='desplegadas', forma='redondeada', hueco=True):
    return _dibujar_ramas(m, o, cajas, forma, hueco)


def repartir(m, ids):
    """Lo de al lado, a los dos lados del eje: cada grupo (su zona o el nodo suelto) a la derecha, salvo que su ancla
    (el nodo del eje al que se une) ya tenga algo a la derecha; entonces, a la izquierda. None si todo cae en un lado."""
    sel = set(ids)
    eje = [n for n in m['orden'] if n not in sel]
    zona = {n: z for z, (_, xs) in enumerate(m['zonas']) for n in xs}
    grupos = list(dict.fromkeys(zona.get(n, n) for n in ids))
    ocupado, izq = {'d': set(), 'i': set()}, set()
    for g in grupos:
        xs = [n for n in ids if zona.get(n, n) == g]
        anc = {e for n in xs for f in m['flechas'] for e in eje if {f['de'], f['a']} == {n, e}}
        lado = 'i' if anc & ocupado['d'] and not anc & ocupado['i'] else 'd'
        ocupado[lado] |= anc
        if lado == 'i':
            izq |= set(xs)
    if not izq or izq == sel:
        return None
    nodos = {k: (dict(v, clases=v['clases'] | {'izquierda' if k in izq else 'lado'}) if k in sel else v) for k, v in m['nodos'].items()}
    return dict(m, nodos=nodos)


def otro_lado(m):
    """Los nodos «lado» (sin «izquierda»), a la izquierda; None si no hay ninguno."""
    nodos = {k: (dict(v, clases=(v['clases'] - {'lado'}) | {'izquierda'}) if 'lado' in v['clases'] and 'izquierda' not in v['clases'] else v)
             for k, v in m['nodos'].items()}
    return dict(m, nodos=nodos) if any(nodos[k] is not m['nodos'][k] for k in nodos) else None


def _dibujar_ramas(m, o, cajas='desplegadas', forma='redondeada', hueco=True):
    t = m['tipo']
    finales = ramas_finales(m) if t in ('estados', 'proceso') and o == 'v' else []
    ramas = list(dict.fromkeys(ramas_laterales(m) + finales)) if t in ('estados', 'proceso') and not m.get('una_columna') else []
    cands = [m] + ([con_clase(m, ramas, 'lado' if o == 'v' else 'salida')] if ramas else [])
    # lo que sale del camino (decisión 428: lo deducen las flechas), al lado: en la vertical, en su columna; en la
    # horizontal, en la segunda fila
    fuera = fuera_del_camino(m) if t in ('estados', 'proceso') and not any(n['clases'] & COLOCACION for n in m['nodos'].values()) else []
    if fuera and set(fuera) != set(ramas):
        cands.append(con_clase(m, fuera, 'lado' if o == 'v' else 'salida'))
    if fuera and o == 'v':
        cands += [repartir(m, fuera), con_clase(m, fuera, 'salida')]
    cands = [x for x in cands if x]
    vuelven = [n for n in m.get('vuelven', []) if n in principales(m)] if t in ('estados', 'proceso') and o == 'v' else []
    if vuelven:
        cands.append(con_clase(m, vuelven, 'lado'))
    if o == 'v' and t in ('estados', 'proceso'):
        # lo que va al lado, también a la izquierda: si por la derecha cruza algo, el generador prueba el otro lado
        cands += [x for x in map(otro_lado, cands) if x]
    if len(cands) > 1:
        # ¿Una columna, o una más para las ramas laterales? Se dibujan las dos y se queda la que mejor se lee (decisión
        # 326: cada rama, al lado del paso del que cuelga; en la horizontal, en la segunda fila).
        mejor, no_cabe = None, None
        for mm in cands:
            try:
                L = _dibujar(mm, o, cajas, forma, hueco)
            except Error as e:
                if mm is not m and 'no caben' in str(e):
                    no_cabe = e
                continue
            k = puntuar(L, mm)
            if mejor is None or k < mejor[0]:
                mejor = (k, L, mm)
        if mejor:
            return mejor[1]
    return _dibujar(m, o, cajas, forma, hueco)


def _dibujar(m, o, cajas='desplegadas', forma='redondeada', hueco=True):
    t = m['tipo']
    lados = any(n['clases'] & (LATERALES | {'accion'}) for n in m['nodos'].values())
    if m.get('corchetes') and t not in ('arquitectura', 'piezas') and not (t in ('estados', 'proceso') and o == 'v' and lados):
        # sin eje (la fila, la columna, la rejilla): la flecha a una zona llega a su paso de en medio
        medio = {cid: ids[len(ids) // 2] for cid, (_, ids) in m['corchetes'].items()}
        m = dict(m, corchetes={}, flechas=[dict(f, a=medio.get(f['a'], f['a'])) for f in m['flechas']])
    zonas_pk = {x for p in m.get('puntos_clave', []) for e in p['donde'] for x in e} & set(m.get('zona_ids_todas', []))
    L = Lienzo(m, o, cajas, forma)
    L.hueco = hueco
    if t in ('estados', 'proceso'):
        (eje if lados else columna)(m, L) if o == 'v' else fila(m, L)
    elif t in ('arquitectura', 'piezas'):
        (rejilla_v if o == 'v' else rejilla)(m, L)
    elif t == 'secuencia':
        secuencia(m, L)
    else:
        fases(m, L)
    return L


# ───────────────────────── medidas de lectura ─────────────────────────
# Lo que el bucle de afinado mide en cada ronda (SKILL.md, «Bucle de afinado»): el generador mide y Claude mira la
# captura, contesta las preguntas de lectura y decide el cambio en los datos.

PANTALLA = {375: (375 - 32, 844), 1440: (400, 900)}   # ancho del dibujo vertical y alto de la pantalla, en px


def _largo(p):
    return sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(p, p[1:]))


def zona_de(m):
    """La zona de primer nivel de cada nodo (para contar los puentes entre áreas)."""
    return {n: nombre for nombre, ids in m['zonas'] for n in ids}


def requiebros(cajas, zonas, flechas, subzonas=()):
    """Un flujo lineal va recto si cabe: las cadenas de tres pasos o más dentro de una zona (cada uno, una sola entrada
    y una sola salida dentro de ella) que no van en una fila ni en una columna, cuando la zona tiene sitio para ponerlas
    rectas (a lo ancho o a lo alto, con 24 entre cajas). Devuelve los nombres de sus pasos, uno por cadena."""
    def zona(n):
        c = cajas[n]
        dentro = [z for z in zonas if z.x <= c.cx <= z.r and z.y <= c.cy <= z.b]
        return min(dentro, key=lambda z: z.w * z.h) if dentro else None
    sub = {n: k for k, (_, ids) in enumerate(subzonas) for n in ids}
    zn = {n: zona(n) for n in cajas}
    ar = [(a, b) for a, b in flechas if a in cajas and b in cajas and a != b and zn[a] is not None and zn[a] is zn[b]
          and sub.get(a) == sub.get(b)]
    sal = {n: [b for a, b in ar if a == n] for n in cajas}
    ent = {n: [a for a, b in ar if b == n] for n in cajas}
    lineal = lambda n: len(sal[n]) <= 1 and len(ent[n]) <= 1
    out = []
    for n in cajas:
        if not lineal(n) or (ent[n] and lineal(ent[n][0]) and len(sal[ent[n][0]]) == 1):
            continue           # no empieza aquí una cadena
        cad = [n]
        while len(sal[cad[-1]]) == 1 and sal[cad[-1]][0] not in cad and lineal(sal[cad[-1]][0]):
            cad.append(sal[cad[-1]][0])
        if len(cad) < 3:
            continue
        cs = [cajas[x] for x in cad]
        fila = all(abs(c.cy - cs[0].cy) < 2 for c in cs)
        col = all(abs(c.cx - cs[0].cx) < 2 for c in cs)
        if fila or col:
            continue
        z = zn[n]
        cabe = (sum(c.w for c in cs) + 24 * (len(cs) - 1) <= z.w - 16) or (sum(c.h for c in cs) + 24 * (len(cs) - 1) <= z.h - 40)
        if cabe:
            out.append(' → '.join(cad))
    return out


def medidas(L, m):
    """Las medidas de lectura de un dibujo: largo, codos, tramo compartido (dos flechas a menos de 6 en paralelo; las de
    un mismo origen, el reparto en bus, no cuentan), cruces, tramos por una caja ajena, flechas que suben sin ser vuelta,
    etiquetas a más de 16 de su flecha, la flecha más larga en pantallas a 375 y a 1440, puentes entre áreas (más de dos
    entre las mismas, sin contar el bus ni las rectas) y, si hay flujo, sus codos y sus subidas."""
    cam = [(f, p) for f, p in L.caminos if f['de'] != 'inicio']
    vuelta = lambda f: bool(f['clases'] & {'vuelta', 'claude'})
    r = {'flechas': len(cam), 'largo': round(sum(_largo(p) for _, p in cam)), 'codos': sum(len(p) - 2 for _, p in cam)}
    comp = cruces = 0
    for i, (f, p) in enumerate(cam):
        for g, q in cam[i + 1:]:
            mismo = f['de'] == g['de'] or f['a'] == g['a']   # bus o llegada común: comparten a propósito
            for a, b in zip(p, p[1:]):
                for c, d in zip(q, q[1:]):
                    va, vc = a[0] == b[0], c[0] == d[0]
                    if va == vc:
                        k = 0 if va else 1
                        if abs(a[k] - c[k]) < 6 and not mismo:
                            j = 1 - k
                            comp += max(0, min(max(a[j], b[j]), max(c[j], d[j])) - max(min(a[j], b[j]), min(c[j], d[j])))
                    elif not mismo:
                        h, v = ((a, b), (c, d)) if not va else ((c, d), (a, b))
                        x, y = v[0][0], h[0][1]
                        if min(h[0][0], h[1][0]) + 2 < x < max(h[0][0], h[1][0]) - 2 and min(v[0][1], v[1][1]) + 2 < y < max(v[0][1], v[1][1]) - 2:
                            cruces += 1
    r['compartido'], r['cruces'] = round(comp), cruces
    r['por_caja'] = [f'{f["de"]} > {f["a"]}' for f, p in cam
                     if any(seg_rect(a, b, 1).corta(R(c.x + 2, c.y + 2, c.w - 4, c.h - 4)) for a, b in zip(p, p[1:])
                            for n, c in L.cajas.items() if n not in (f['de'], f['a']))]
    r['suben'] = [f'{f["de"]} > {f["a"]}' for f, p in cam if L.o == 'v' and not vuelta(f) and p[-1][1] < p[0][1] - 8]
    def hueco(c, a, b):   # de la etiqueta a un tramo: lo que separa sus dos rectángulos
        s_ = seg_rect(a, b)
        return (max(0, c.x - s_.r, s_.x - c.r) ** 2 + max(0, c.y - s_.b, s_.y - c.b) ** 2) ** .5
    r['lejos'] = [f['etiqueta'] for f, c in L.rotulos
                  if min((hueco(c, a, b) for g, p in cam if g is f for a, b in zip(p, p[1:])), default=0) > 16]
    if L.o == 'v':
        larga = max(((_largo(p), f) for f, p in cam if not vuelta(f)), key=lambda x: x[0], default=(0, None))
        r['pantallas'] = {a: round(larga[0] * w / L.W / h, 2) for a, (w, h) in PANTALLA.items()}
        r['mas_larga'] = f'{larga[1]["de"]} > {larga[1]["a"]}' if larga[1] else ''
    # cajas lejos de la única con que se unen: la línea entre sus centros pasa por otra caja
    vec = {}
    for f, _ in cam:
        if f['de'] != f['a'] and f['de'] in L.cajas and f['a'] in L.cajas:
            vec.setdefault(f['de'], set()).add(f['a'])
            vec.setdefault(f['a'], set()).add(f['de'])
    r['aisladas'] = []
    for n, vs in vec.items():
        if len(vs) == 1:
            v = next(iter(vs))
            a, b = L.cajas[n], L.cajas[v]
            pts = [(a.cx + (b.cx - a.cx) * i / 40, a.cy + (b.cy - a.cy) * i / 40) for i in range(41)]
            medio = [k for k, c in L.cajas.items() if k not in (n, v)
                     and any(c.x + 2 < x < c.r - 2 and c.y + 2 < y < c.b - 2 for x, y in pts)]
            if medio:
                r['aisladas'].append(f'{n} ({v}; en medio, {", ".join(medio)})')
    r['requiebros'] = requiebros(L.cajas, L.zonas_rc, [(f['de'], f['a']) for f, _ in cam if not vuelta(f)], m.get('subzonas', []))
    zd, pares = zona_de(m), {}
    for f, p in cam:
        if len(p) == 2:          # recta: una entrada frente a su destino ya está en la frontera
            continue
        za, zb = zd.get(f['de']), zd.get(f['a'])
        if za and zb and za != zb:
            pares.setdefault(tuple(sorted((za, zb))), set()).add(f['de'])   # un origen con varias, un bus: cuenta uno
    r['puentes'] = {f'{a} – {b}': len(v) for (a, b), v in pares.items() if len(v) > 2}
    flujo = [(f, p) for f, p in cam if 'flujo' in f['clases']]
    if flujo:
        r['flujo'] = {'flechas': len(flujo), 'codos': sum(len(p) - 2 for _, p in flujo),
                      'suben': sum(1 for _, p in flujo if p[-1][1] < p[0][1] - 8) if L.o == 'v' else 0}
    return r


def texto_medidas(r, nombre):
    coma = lambda x: f'{x:g}'.replace('.', ',')
    t = [f'{r["flechas"]} flechas', f'largo {r["largo"]}', f'codos {r["codos"]}', f'compartido {r["compartido"]}',
         f'cruces {r["cruces"]}']
    t.append(f'por caja ajena {len(r["por_caja"])}' + (f' ({", ".join(r["por_caja"])})' if r['por_caja'] else ''))
    if 'pantallas' in r:
        t.append(f'suben {len(r["suben"])}' + (f' ({", ".join(r["suben"])})' if r['suben'] else ''))
        t.append(f'más larga {coma(r["pantallas"][375])} pantallas a 375 y {coma(r["pantallas"][1440])} a 1440'
                 + (f' ({r["mas_larga"]})' if r['mas_larga'] else ''))
    t.append(f'cajas lejos de su única unión {len(r["aisladas"])}' + (f' ({"; ".join(r["aisladas"])})' if r['aisladas'] else ''))
    t.append(f'requiebros con sitio para ir recta {len(r["requiebros"])}' + (f' ({"; ".join(r["requiebros"])})' if r['requiebros'] else ''))
    t.append(f'etiquetas lejos {len(r["lejos"])}' + (f' ({", ".join(r["lejos"])})' if r['lejos'] else ''))
    t.append('puentes de más ' + (', '.join(f'{k} {v}' for k, v in r['puentes'].items()) if r['puentes'] else '0'))
    if 'flujo' in r:
        t.append(f'flujo: {r["flujo"]["flechas"]} flechas, {r["flujo"]["codos"]} codos, {r["flujo"]["suben"]} suben')
    return f'Medidas ({nombre}): ' + ' · '.join(t)


# ───────────────────────── figura y página ─────────────────────────

def linea_ficha(t, m):
    mm = re.match(r'([A-ZÁÉÍÓÚÑÜ0-9 ·\-]{2,})(?:\s*\((\w+)\))?\s*:\s*(.*)$', t)
    if t.startswith('claude:'):
        return f'<li class="d-li-claude">{escape(t[7:].strip())}</li>'
    if t.startswith('codigo:'):     # una orden, una ruta o un nombre del código: en mono
        return f'<li class="d-li-codigo"><code>{escape(t[7:].strip())}</code></li>'
    if mm:
        bt, color, resto = mm.groups()
        c = f' d-b-{color}' if color in COLORES else ''
        return f'<li><b class="d-bt{c}">{escape(bt.strip())}</b> {escape(resto)}</li>'
    return f'<li>{escape(t)}</li>'


def figura(m, tema=''):
    """La <figure>: las dos formas, si caben, con todos los ajustes puestos como clases y atributos, para que la
    herramienta «diagramas» los cambie sin volver a generar. Con tema, data-d-tema (el documento trae sus colores)."""
    def niveles(m):
        """Con carpetas, por niveles (483): una vista por cada combinación de carpetas abiertas («cerrado», «b0-2»,
        «todo»), todas del mismo esqueleto: abrir una la despliega en su sitio, sin mover las demás ni su pestaña, y
        cada flujo va por el lado de su carril. Cada vista, en la variante elegida (cajas y forma valen para todas);
        la horizontal, solo si cabe en todas. Al imprimir, todas abiertas."""
        elegida = ('plegadas' if m['opciones']['cajas'] != 'desplegadas' else 'desplegadas', m['opciones']['forma'])
        aria = m['descripcion'] or m['titulo']
        hechas, errores, x_h, extra_h = [], [], None, 0
        for nombre, ab in vistas_niveles(m):
            # la horizontal, desde donde empieza la cerrada y con sus huecos: abrir una no mueve las de antes
            mm = dict(m, id=f'{m["id"]}-{nombre}', _x_h=x_h, _extra_h=extra_h)
            try:
                Lv = esqueleto(mm, 'v', *elegida, abiertas=ab, uniones=True)
            except Error as e:
                que = 'las carpetas cerradas' if not ab else 'con ' + ', '.join(f'«{m["zonas"][z][0]}»' for z in ab) + ' abiertas,'
                raise Error(f'fallo de la skill: {que} no cabe en la vertical ({sin_fallo(e)})')
            verificar(Lv)                                       # lo dibujado, frente a lo concretado (decisión 428)
            try:
                Lh = esqueleto(mm, 'h', *elegida, abiertas=ab, uniones=True)
                x_h, extra_h = x_h or Lh.X0, extra_h or Lh.extra
                por_caja = medidas(Lh, Lh.m)['por_caja']
                if por_caja:          # la horizontal es opcional: sin cruzar una caja ajena (decisión 429)
                    raise Error(f'no cabe en horizontal sin cruzar una caja ({por_caja[0]})')
            except Error as e:
                Lh = None
                errores.append(f'{nombre}: {sin_fallo(e)}')
            if Lh is not None:
                verificar(Lh)
            # la vertical ancha, para el ordenador (454): caben varias columnas (452, 453); si no cabe, solo la de 400
            try:
                Lw = esqueleto(dict(mm, id=mm['id'] + '-va', _ancho_v=ANCHO_VA), 'v', *elegida, abiertas=ab, uniones=True)
                verificar(Lw)
                if medidas(Lw, Lw.m)['por_caja']:
                    raise Error(f'cruza una caja ({medidas(Lw, Lw.m)["por_caja"][0]})')
            except Error as e:
                Lw = None
                errores.append(f'{nombre}: sin vertical ancha: {sin_fallo(e)}')
            hechas.append((nombre, Lv, Lh, Lw))
        # (474) la horizontal, vista a vista: la que no cabe se ve en vertical (la ancha, si hay sitio); las demás, no
        con_h = any(Lh is not None for _, _, Lh, _ in hechas)
        con_va = all(Lw is not None for *_, Lw in hechas)
        desliza = con_h and any(Lh.scroll for _, _, Lh, _ in hechas if Lh is not None)
        if desliza:     # todas a su tamaño, con scroll: a la misma escala, ninguna carpeta se mueve al abrir otra
            for _, _, Lh, _ in hechas:
                if Lh is not None:
                    Lh.scroll = True
        inicial = 'todo' if m.get('abiertos') else 'cerrado'
        vistas = []
        for nombre, Lv, Lh, Lw in hechas:
            par = []
            if Lh is not None:
                t = Lh.svg('ancho d-h-scroll' if desliza else 'ancho solo-ancho', aria)
                par.append(f'<div class="d-desliza d-h-scroll">{t}</div>' if Lh.scroll else t)
            elif con_h:       # esta vista no cabe en horizontal: si se elige «Horizontal», lo dice
                par.append('<p class="d-aviso-h-vista">Con estas carpetas abiertas no cabe en horizontal: se ve en vertical.</p>')
            cl = ('vertical d-v-scroll' if desliza else 'vertical solo-estrecho') if Lh is not None else 'vertical'
            # con la ancha, la de 400 es la del móvil: la página enseña una u otra según su ancho (454)
            par.append(Lv.svg(cl + (' d-vn' if con_va else ''), aria))
            if con_va:
                par.append(Lw.svg(cl + ' d-vw', aria))
            vistas.append(f'<div class="d-vista" data-vista="{nombre}"{"" if nombre == inicial else " hidden"}>' + ''.join(par) + '</div>'
                          if m['zonas'] else ''.join(par))
        notas = ''
        if m['notas']:
            grupos, altos = notas_svg(m, 'v', ANCHO['v'] - 16)
            pref = f'{m["id"]}-nv-debajo'
            notas = ''.join(f'<svg class="d-notas-svg vertical" data-lugar="debajo" data-tam="{t}" viewBox="0 0 {ANCHO["v"]} {altos[t] + 16:g}" role="img" '
                            f'aria-labelledby="{pref}-{t}"><title id="{pref}-{t}">Notas</title>{g}</svg>' for t, g in grupos.items())
        todo = {o: L for o, L in (('v', hechas[-1][1]), ('h', hechas[-1][2])) if L is not None}
        variantes = [(c, f) for c in VARIANTES['cajas'] for f in VARIANTES['forma']]
        return dict(svgs=vistas + [notas], estados=vistas if m['zonas'] else [], dib={o: {elegida: L} for o, L in todo.items()},
                    sin_h='' if con_h else ' '.join(f'{c}-{f}' for c, f in variantes), errores=errores, hueco=False, elegida=elegida)

    def dibujos(m):
        """Todo lo que se dibuja de la figura (variantes; con carpetas, sus vistas): sus trozos y lo que hace falta luego."""
        if por_niveles(m):
            return niveles(m)
        dib = {}
        errores = []
        variantes = [(c, f) for c in VARIANTES['cajas'] for f in VARIANTES['forma']]
        # La vertical, siempre. La croqueta, más ancha, puede no caber: entonces esa variante usa el dibujo redondeado
        # (data-forma-dibujo lo dice) y se avisa; la redondeada tiene que caber.
        dib = {'v': {}, 'h': {}}
        sustituidas = set()
        for v in variantes:
            try:
                dib['v'][v] = dibujar(m, 'v', *v)
            except Error as e:
                if v[1] == 'redondeada':
                    raise Error(f'fallo de la skill: no sabe dibujar la vertical ({sin_fallo(e)})')
                if (v[0], 'redondeada') not in dib['v']:
                    continue
                dib['v'][v] = dib['v'][(v[0], 'redondeada')]
                sustituidas.add(v)
                print(f'Aviso: la croqueta no cabe en la vertical ({", ".join(v)}: {e}); con «Croqueta» se ve redondeada', file=sys.stderr)
        for v in variantes:
            try:
                dib['h'][v] = dibujar(m, 'h', *v)
            except Error as e:
                errores.append(f'{"" if v == variantes[0] else ", ".join(v) + ": "}{e}')
        # Las notas, en el hueco de la horizontal solo si caben en las cuatro variantes: así el ajuste vale para todas.
        hueco = bool(dib['h']) and all(L.notas_dentro for L in dib['h'].values())
        if dib['h'] and not hueco and any(L.notas_dentro for L in dib['h'].values()):
            dib['h'] = {v: dibujar(m, 'h', *v, hueco=False) for v in dib['h']}
        aria = m['descripcion'] or m['titulo']
        hay_h = bool(dib['h'])
        # una horizontal más ancha que la figura (decisión 431): solo si se elige «Horizontal», con scroll lateral; por
        # defecto, la vertical
        desliza = any(L.scroll for L in dib['h'].values())
        cl_h = lambda L: 'ancho d-h-scroll' if L.scroll else 'ancho solo-ancho'
        cl_v = lambda Lh: ('vertical d-v-scroll' if Lh.scroll else 'vertical solo-estrecho') if Lh is not None else 'vertical'
        envuelve = lambda L, t: f'<div class="d-desliza d-h-scroll">{t}</div>' if L.scroll else t

        def svg_notas(o, lugar):
            if not m['notas']:
                return ''
            w = ANCHO[o] if lugar == 'debajo' else ANCHO_LADO
            grupos, altos = notas_svg(m, o, w - 16)
            clase = ((('ancho ' if lugar == 'debajo' else '') + ('d-h-scroll' if desliza else 'solo-ancho')) if o == 'h'
                     else ('vertical ' + ('d-v-scroll' if desliza else 'solo-estrecho') if hay_h else 'vertical'))
            # (con la horizontal solo en algunas variantes, diagramas.css enseña estas notas con las que no la tienen)
            pref = f'{m["id"]}-n{o}-{lugar}'
            return ''.join(f'<svg class="d-notas-svg {clase}" data-lugar="{lugar}" data-tam="{t}" viewBox="0 0 {w} {altos[t] + 16:g}" role="img" '
                           f'aria-labelledby="{pref}-{t}"><title id="{pref}-{t}">Notas</title>{g}</svg>' for t, g in grupos.items())

        svgs = []
        if hay_h:
            svgs.append('<div class="d-fila">' + ''.join(envuelve(dib['h'][v],
                dib['h'][v].svg(cl_h(dib['h'][v]), aria).replace('<svg ', f'<svg data-cajas="{v[0]}" data-forma="{v[1]}" ', 1)) for v in variantes if v in dib['h'])
                + svg_notas('h', 'lado') + '</div>' + svg_notas('h', 'debajo'))
        # Cada vertical, solo para lo estrecho si su variante tiene horizontal; si no (la croqueta, más ancha, puede no
        # caber), se ve siempre: nunca se queda la figura sin dibujo.
        def svg_v(v):
            L = dib['v'][v]
            s = L.svg(cl_v(dib['h'].get(v)), aria)
            if v in sustituidas:     # el mismo dibujo dos veces: ids propios en la copia
                s = s.replace(f'{L.pref}-', f'{L.pref}-cr-').replace('<svg ', '<svg data-forma-dibujo="redondeada" ', 1)
            return s.replace('<svg ', f'<svg data-cajas="{v[0]}" data-forma="{v[1]}" ', 1)
        svgs += [svg_v(v) for v in variantes if v in dib['v']]
        sin_h = ' '.join(f'{c}-{f}' for c, f in variantes if (c, f) not in dib['h'])
        svgs.append(svg_notas('v', 'debajo'))
        if desliza:     # una horizontal de la figura va con scroll: todas se ven solo si se elige «Horizontal» (431)
            svgs = [t.replace('solo-ancho', 'd-h-scroll').replace('solo-estrecho', 'd-v-scroll') for t in svgs]
        return dict(svgs=svgs, estados=[], dib=dib, sin_h=sin_h, errores=errores, hueco=hueco,
                    elegida=('plegadas' if m['opciones']['cajas'] != 'desplegadas' else 'desplegadas', m['opciones']['forma']))

    # Chips (decisión del propietario): apagados, las cajas no les guardan sitio (la plegada, 40); encendidos, la figura
    # usa su otro dibujo (la plegada, 64). Con chips en los datos se dibujan los dos y la figura enseña el de su ajuste.
    con_chips = any(n['chip'] for n in m['nodos'].values())
    sin = dict(m, nodos={k: dict(v, chip='') for k, v in m['nodos'].items()})
    d = dibujos(m if m['opciones']['chips'] or not con_chips else sin)
    svgs, estados, dib, sin_h, errores, hueco, elegida = (d[k] for k in ('svgs', 'estados', 'dib', 'sin_h', 'errores', 'hueco', 'elegida'))
    if con_chips:
        si = 'si' if m['opciones']['chips'] else 'no'
        otro = dibujos(dict(sin if si == 'si' else m, id=m['id'] + '-k'))['svgs']
        marca = lambda trozos, v: [re.sub(r'^<div |<svg ', lambda x: f'{x.group(0)}data-chips="{v}" ', t) for t in trozos]
        svgs = marca(svgs, si) + marca(otro, 'no' if si == 'si' else 'si')
    dib = {o: d[elegida] for o, d in dib.items() if elegida in d}
    op = m['opciones']
    cab = [f'<p class="d-antetitulo">{escape(m["antetitulo"])}</p>']
    if m['titulo']:
        cab.append(f'<p class="d-titulo">{escape(m["titulo"])}</p>')
    if m['descripcion']:
        primera, _, resto = m['descripcion'].partition('. ')
        cab.append(f'<p class="d-desc"><span class="d-desc-1">{escape(primera + ("." if resto else ""))}</span>'
                   + (f'<span class="d-desc-resto"> {escape(resto)}</span>' if resto else '') + '</p>')
    pasos = m['recorrido'] if dib.get('v') or not estados else []     # sin el dibujo entero, sin recorrido
    ayuda = ('<p class="d-ayuda">' + ('Pulsa una carpeta para abrirla en su sitio; su nombre la vuelve a cerrar. ' if estados else '')
             + 'Pulsa un elemento para ver su ficha; pasa el ratón o llega con el tabulador para resaltar su recorrido. Escape la cierra.'
             + (' «Recorrer» lo cuenta paso a paso, con ← y →.' if pasos else '') + '</p>'
             if m['fichas'] or pasos or estados else '')
    if pasos:
        def paso(p):
            if 'nodo' in p:
                return f'<div data-paso-nodo="{p["nodo"]}">{escape(p["texto"])}</div>'
            return f'<div data-paso-de="{p["de"]}" data-paso-a="{p["a"]}">{escape(p["texto"])}</div>'
        pasos_html = '<div class="d-pasos" hidden>' + ''.join(paso(p) for p in pasos) + '</div>'
    else:
        pasos_html = ''
    fichas = ''
    if m['fichas']:
        f = []
        for nid in m['orden']:
            if nid not in m['fichas']:
                continue
            resumen, lineas = m['fichas'][nid]
            cuerpo = (f'<p>{escape(resumen)}</p>' if resumen else '') + ('<ul>' + ''.join(linea_ficha(x, m) for x in lineas) + '</ul>' if lineas else '')
            chip = m['nodos'][nid]['chip']
            tipo = f' data-tipo="{escape(chip)}"' if chip else ''
            f.append(f'<div data-ficha="{nid}" data-nombre="{escape(m["nodos"][nid]["nombre"])}"{tipo}>{cuerpo}</div>')
        fichas = '<div class="d-fichas" hidden>' + ''.join(f) + '</div>'
    if estados:     # la ficha de cada bloque cerrado (lo que lleva dentro), para el foco y el lector de pantalla
        f = []
        for z, (nombre, ids) in enumerate(m['zonas']):
            pasos_z = [m['nodos'][i]['nombre'] for i in ids if 'accion' not in m['nodos'][i]['clases']]
            f.append(f'<div data-ficha="_b{z}" data-nombre="{escape(nombre)}"><p>{escape(", ".join(pasos_z))}.</p></div>')
        fichas = (fichas[:-len('</div>')] if fichas else '<div class="d-fichas" hidden>') + ''.join(f) + '</div>'
    izq, der = (m['pie'] + ['', ''])[:2] if m['pie'] else ('', '')
    recuento = f'<span class="d-recuento">{"· " if der else ""}{len(m["nodos"])} NODOS · {len(m["flechas"])} FLECHAS</span>'
    vacio = '' if der else ' class="d-vacio"'
    pie = (f'<div class="d-pie{"" if izq or der else " d-pie-vacio"}"><span>{escape(izq)}</span>'
           f'<span{vacio}>{escape(der)}{" " if der else ""}{recuento}</span></div>')
    nuevo = any('nuevo' in n['clases'] for n in m['nodos'].values()) or any('nuevo' in f['clases'] for f in m['flechas'])
    attr = ' data-diagrama' if m['fichas'] or pasos or nuevo or estados else ''
    if estados:     # cuántas carpetas: todas abiertas es «todo»; y la vista con que empieza
        attr += f' data-carpetas="{len(m["zonas"])}"' + (' data-vista-inicial="todo"' if m.get('abiertos') else '')
    if pasos:
        attr += ' data-modo="recorrer"'
    no = ' '.join(f'd-no-{k}' for k in CASILLAS if not op[k])
    datos = ''.join(f' data-d-{k}="{op[k]}"' for k in SELECTORES)
    if tema:
        datos += f' data-d-tema="{escape(tema)}"'
    if hueco and m['notas']:
        no += ' d-hueco'
    aviso_h = ''
    if sin_h:   # la horizontal no cabe (en todas o en algunas variantes): la figura lo dice si se elige
        datos += f' data-sin-h="{sin_h}" data-sin-horizontal="{escape(errores[0] if errores else "")}"'
        aviso_h = '<p class="d-aviso-h" role="note">No cabe en horizontal a este ancho: se ve en vertical.</p>'
    # con dos cauces o más, su leyenda: una raya de su color y su nombre
    leyenda = ('<p class="d-cauces" role="note">' + ''.join(
        f'<span class="d-cauce"><span class="d-cauce-m d-c-{c}" aria-hidden="true"></span>{escape(n)}</span>' for n, c in m['cauces'])
        + '</p>') if len(m.get('cauces', [])) >= 2 else ''
    if m.get('puntos_clave'):   # el comprobador mira que cada uno se vea (decisión 385)
        pk = [{'texto': p['texto'], 'nodos': [x[0] for x in p['donde'] if len(x) == 1 and x[0] in m['nodos']],
               'zonas': [m['zona_nombre'][x[0]] for x in p['donde'] if len(x) == 1 and x[0] in m.get('zona_nombre', {})],
               'flechas': [[a, b] for x in p['donde'] for a, b in zip(x, x[1:])]} for p in m['puntos_clave']]
        datos += f' data-puntos-clave="{escape(json.dumps(pk, ensure_ascii=False))}"'
        if estados:     # de cada nodo, su bloque cerrado: una flecha entre bloques se ve en las vistas de los bloques
            de = {n: f'_b{k}' for k, (_, ids) in enumerate(m['zonas']) for n in ids}
            datos += f' data-bloque-de="{escape(json.dumps(de, ensure_ascii=False))}"'
    html = (f'<figure class="diagrama d-gen {no}" id="{m["id"]}"{attr}{datos} data-marca-on="auto">'
            f'<div class="d-cabecera">{"".join(cab)}</div>' + leyenda + ayuda + aviso_h + ''.join(svgs) + pie + fichas + pasos_html + '</figure>')
    return html, dib, errores


def css_tema(nombre):
    ruta = Path(nombre) if nombre.endswith('.json') else TEMAS / f'{nombre}.json'
    tema = json.loads(ruta.read_text(encoding='utf-8'))
    comun = SKILL.parent / 'crear_documentos' / 'scripts'
    if (comun / 'tema_identidad.py').is_file():  # los roles completos, con la paleta oscura derivada si falta (348)
        sys.path.insert(0, str(comun))
        from tema_identidad import normalizar_tema
        completo = normalizar_tema(json.loads(json.dumps(tema)), ruta.name)
        tema['colores'], tema['colores-oscuro'] = completo['colores'], completo['colores-oscuro']
    claro = ' '.join(f'--{k}:{v};' for k, v in tema['colores'].items())
    oscuro = ' '.join(f'--{k}:{v};' for k, v in tema.get('colores-oscuro', {}).items())
    b_claro = ' '.join(f'--b-{k}:{v[0]};' for k, v in BOTONES.items())
    b_oscuro = ' '.join(f'--b-{k}:{v[1]};' for k, v in BOTONES.items())
    t = tema.get('tipografias', {})
    fuentes = f'--fuente-texto:{t.get("texto", "system-ui, sans-serif")}; --fuente-escena:{t.get("escena", "Georgia, serif")}; --fuente-titulos:{t.get("titulos", "system-ui, sans-serif")};'
    css = f':root {{ {claro} {b_claro} {fuentes} --diagrama-papel:var(--pagina); }}\n'
    if oscuro:
        css += f':root[data-theme="dark"] {{ {oscuro} {b_oscuro} }}\n'
    return css, t.get('url', '')


def pagina(m, tema):
    fig, dib, errores = figura(m)
    css_t, url = css_tema(tema)
    base = (SKILL / 'assets' / 'diagramas.css').read_text(encoding='utf-8')
    js = (SKILL / 'assets' / 'diagramas.js').read_text(encoding='utf-8')
    fuentes = f'<link rel="stylesheet" href="{url}">' if url else ''
    return (f'<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{escape(m["titulo"] or "Diagrama")}</title>\n{fuentes}\n<style>\n{css_t}'
            'body { margin:0; padding:1.5rem 16px 3rem; background:var(--pagina); color:var(--texto); font:17px/1.55 var(--fuente-texto); }\n'
            'main { max-width:62rem; margin:0 auto; }\n'
            f'{base}\n</style>\n</head>\n<body>\n<main>\n{fig}\n</main>\n<script>\n{js}\n</script>\n</body>\n</html>\n'), errores


FIJO = ('pasos', 'decisiones', 'flechas', 'bucles', 'etiquetas')


def ciclos(m, por_id=False):
    """Los bucles del grafo: cada ciclo simple, empezando por su nodo más pequeño (por nombres o, con por_id, por ids)."""
    nombre = (lambda n: n) if por_id else (lambda n: m['nodos'][n]['nombre'] if n in m['nodos'] else n)
    suc = {}
    for f in m['flechas']:
        if f['de'] != 'inicio':
            suc.setdefault(f['de'], []).append(f['a'])
    out = set()

    def ir(ini, n, camino):
        for v in suc.get(n, []):
            if v == ini:
                c = [nombre(x) for x in camino]
                k = c.index(min(c))
                out.add(tuple(c[k:] + c[:k]))
            elif v not in camino and v > ini:
                ir(ini, v, camino + [v])
    for n in sorted(suc):
        ir(n, n, [n])
    return out


def grafo(m):
    """Lo que dice el diagrama, por ids (el rótulo puede mejorar al rehacerlo): pasos, decisiones, flechas (de → a),
    sus etiquetas y sus bucles."""
    fl = {(f['de'], f['a']): f['etiqueta'] for f in m['flechas']}
    return {'pasos': set(m['nodos']), 'decisiones': {x for x, n in m['nodos'].items() if 'dec' in n['clases']},
            'flechas': set(fl), 'etiquetas': fl, 'bucles': ciclos(m, por_id=True)}


def comparar_grafos(antes, ahora, fijo=FIJO):
    """Lo que cambia de un diagrama a otro en lo que no puede cambiar (rehacer o convertir conserva el concepto), por
    ids; en el texto, con su rótulo."""
    a, b, out = grafo(antes), grafo(ahora), []
    rot = lambda x: (ahora['nodos'].get(x) or antes['nodos'].get(x) or {}).get('nombre') or x
    uno = lambda x: ' → '.join(rot(y) for y in x) if isinstance(x, tuple) else rot(x)
    lista = lambda xs: '», «'.join(sorted(uno(x) for x in xs))
    for k in ('pasos', 'decisiones', 'flechas', 'bucles'):
        if k in fijo:
            if a[k] - b[k]:
                out.append(f'faltan {k} del concepto: «{lista(a[k] - b[k])}»')
            if b[k] - a[k]:
                out.append(f'sobran {k} que el concepto no tiene: «{lista(b[k] - a[k])}»')
    if 'etiquetas' in fijo:
        for k in sorted(a['flechas'] & b['flechas']):
            if a['etiquetas'][k] != b['etiquetas'][k]:
                out.append(f'la flecha «{uno(k)}» decía «{a["etiquetas"][k]}» y ahora «{b["etiquetas"][k]}»')
    return out


# Lo que no es verbo + objeto en un rótulo (decisión 422): un modo («a ojo») en vez de qué se hace.
ADVERBIOS = re.compile(r'\b(a ojo|a mano|uno a uno|uno por uno|a ciegas|a la vez|sin más|tal cual|así|bien|mal|rápido|despacio|\w{4,}mente)\b', re.I)
VACIAS = set("""a al algo ante con contra de del desde el en entre es hasta la las le lo los más mi no o para pero por que qué
se si sí sin sobre su sus te tu un una uno unos unas y ya yo cada cuál cómo como este esta esto ese esa eso otro otra
todo toda todos todas muy hay ha han son ser va van vez veces lo cual cuando donde dónde""".split())


def palabras(t):
    """Las palabras con contenido de un texto, en minúsculas y sin plural sencillo."""
    out = set()
    for w in re.findall(r'[a-záéíóúüñ]{4,}', t.lower()):
        if w not in VACIAS:
            out.add(w[:-2] if w.endswith('es') and len(w) > 5 else w[:-1] if w.endswith('s') else w)
    return out


def rotulos(m, base=Path('.')):
    """Avisos de los rótulos (decisiones 422 y 423): en un proceso, cada paso, verbo y objeto («Decidir qué tests
    lanzar»), sin un modo en su lugar; con varios actores, cada paso dice cuál. El glosario inspira, no obliga (426):
    no se avisa de sus términos sin usar ni de las palabras de fuera."""
    avisos = [f'{x}: marca de colocación obsoleta (decisión 428): el generador la ignora; la colocación es suya'
              for x in m.get('obsoletas', [])] + m.get('avisos_concretado', [])
    if m['tipo'] == 'proceso':
        for nid, n in m['nodos'].items():
            nombre, sub = n['nombre'], n.get('sub', '')
            if n['clases'] & {'final', 'bloque'} or nombre.startswith('¿'):
                continue
            sin_pref = re.sub(r'^[^:]{1,14}:\s*', '', nombre)      # «Ronda 1: seleccionar»: lo de después
            primera = sin_pref.split()[0].lower() if sin_pref.split() else ''
            if not re.search(r'(ar|er|ir|ír)(se|lo|la|los|las|le)?$', primera) or len(sin_pref.split()) < 2:
                avisos.append(f'«{nombre}»: ¿verbo y objeto («Decidir qué tests lanzar»)?')
            for t in (nombre, sub):
                a = ADVERBIOS.search(t)
                if a:
                    avisos.append(f'«{t}» dice cómo («{a.group(0)}»), no qué: el objeto o la consecuencia')
    avisos += avisos_si_recto(m)
    pasos = [x for x in m['orden'] if not m['nodos'][x]['clases'] & {'final', 'bloque'}]
    if len(m['actores']) > 1 and m['tipo'] == 'proceso' and pasos:
        # quién: el primer paso lo dice y, después, solo donde cambia, mejor en el detalle que en cada título
        dice = lambda x, campo: any(a.lower() in (m['nodos'][x].get(campo) or '').lower() for a in m['actores'])
        if not (dice(pasos[0], 'nombre') or dice(pasos[0], 'sub') or dice(pasos[0], 'chip')):
            avisos.append(f'«{m["nodos"][pasos[0]]["nombre"]}»: ¿quién? Hay varios actores ({", ".join(m["actores"])}): '
                          'el primer paso dice cuál y, después, donde cambia')
        en_titulo = [x for x in pasos if dice(x, 'nombre')]
        if len(en_titulo) > 2 and len(en_titulo) * 2 > len(pasos):
            avisos.append('el actor va en el título de casi todos los pasos: solo donde cambia, y en el detalle')
    if m['tipo'] == 'proceso':
        sale = {}
        for f in m['flechas']:
            if f['de'] != 'inicio':
                sale.setdefault(f['de'], []).append(f)
        # un bucle dice cuándo acaba: alguna flecha sale de él con su etiqueta (o de una decisión suya)
        rot = lambda c: ' → '.join(m['nodos'][x]['nombre'] for x in c)
        for c in ciclos(m, por_id=True):
            ids = set(c)
            salidas = [f for x in ids for f in sale.get(x, []) if f['a'] not in ids and 'discontinua' not in f['clases']]
            if not any(f['etiqueta'] for f in salidas):
                avisos.append(f'el bucle «{rot(c)}» no dice cuándo acaba: una flecha que sale de él, con su condición')
            # la estructura del concepto: un bucle vuelve desde una decisión (su pregunta y sus salidas), no desde una acción
            if not any('dec' in m['nodos'][x]['clases'] for x in ids):
                avisos.append(f'el bucle «{rot(c)}» vuelve desde una acción: desde una decisión, con su pregunta («¿Falló o cambió?», dec)')
        # cada «si …» del concepto es una decisión: un paso cuyo detalle o nombre empieza por «si» lo es
        for x, n in m['nodos'].items():
            if 'dec' not in n['clases'] and any(re.match(r'(si|tras cada|cuando)\b', t.strip(), re.I) for t in (n['nombre'], n.get('sub') or '')):
                avisos.append(f'«{n["nombre"]}» es una condición: una decisión (dec) con la pregunta y sus salidas como etiquetas')
        # una rama que no vuelve dice en qué acaba (en su detalle), salvo un final, un fin o lo externo (un registro)
        for x, n in m['nodos'].items():
            if x in sale or n['clases'] & {'final', 'fin', 'externo', 'salida'}:
                continue
            origenes = [f['de'] for f in m['flechas'] if f['a'] == x and f['de'] != 'inicio']
            entra = [f for f in m['flechas'] if f['a'] == x]
            fin_flujo = any('flujo' in f['clases'] for f in entra) or (x == pasos[-1] and not any('flujo' in f['clases'] for f in m['flechas']))
            if any(len(sale.get(o, [])) > 1 for o in origenes) and not fin_flujo \
                    and not re.search(r'\b(acaba|termina|hasta|vuelve|fin|queda)\w*', n.get('sub') or '', re.I):
                avisos.append(f'«{n["nombre"]}» no vuelve al camino: ¿en qué acaba? (en su detalle)')
    # la idea, no todo el detalle (decisión 387, criterio): el número de cajas lo decide el objetivo, no el concepto
    # entero; los códigos y las cifras, a las fichas
    if m['semantica']['objetivo'] and m['tipo'] in ('proceso', 'estados') and len(m['nodos']) > 8:
        avisos.append(f'{len(m["nodos"])} cajas: ¿la versión más simple que transmite el objetivo? Una caja puede resumir '
                      'varias cosas y un punto clave verse en ella; el detalle, a las fichas (o, si todo hace falta, zonas '
                      'por actor que se abren, 415)')
    for t in [n['nombre'] for n in m['nodos'].values()] + [f['etiqueta'] or '' for f in m['flechas']]:
        c = re.search(r'\b\d{3}\b|\b\d+\s?(?:s|ms|min|seg\w*|minutos?)\b', t, re.I)
        if c:
            avisos.append(f'«{t}» lleva un código o una cifra («{c.group(0)}»): a la ficha; el dibujo, la idea')
    if m['tipo'] in ('proceso', 'estados') and m['nodos'] and not any(f['de'] == 'inicio' for f in m['flechas']):
        avisos.append('sin punto de inicio («inicio > id» en las flechas): ¿por dónde se empieza a leer?')
    # la etiqueta de una flecha dice lo que pasa o lo que viaja, no una razón
    for f in m['flechas']:
        e = f['etiqueta'] or ''
        if len(e.split()) > 3 or re.search(r'\b(porque|para|ya que|dice|según)\b', e, re.I):
            avisos.append(f'la etiqueta «{e}» explica; corta, lo que pasa o lo que viaja (el porqué, a la ficha)')
    # la discontinua, con un solo sentido en todo el diagrama: atajo del camino o efecto lateral, no los dos
    disc = [f for f in m['flechas'] if 'discontinua' in f['clases'] and f['de'] != 'inicio']
    # un atajo llega a una caja del camino (a la que llega también una flecha continua); un efecto lateral, no
    lateral = lambda x: not any(g['a'] == x and 'discontinua' not in g['clases'] for g in m['flechas'])
    if any(lateral(f['a']) for f in disc) and any(not lateral(f['a']) for f in disc):
        avisos.append('la discontinua tiene dos sentidos (un atajo del camino y un efecto lateral): uno solo, o el otro con otro trazo')
    # el id y el rótulo hablan de lo mismo: el rótulo usa la palabra del id o un término del glosario
    terminos = palabras(' '.join(t for t, _ in m['glosario']))
    for x, n in m['nodos'].items():
        if len(x) < 5 or not x.isalpha() or 'dec' in n['clases']:
            continue
        rot = palabras(n['nombre'] + ' ' + (n.get('sub') or ''))
        if not any(SequenceMatcher(None, w, x.lower()).ratio() >= .5 for w in rot) and not rot & terminos:
            avisos.append(f'«{n["nombre"]}» no habla de «{x}», su id, ni usa un término del glosario: ¿es el mismo concepto?')
    if m['glosario']:
        if not 5 <= len(m['glosario']) <= 10:
            avisos.append(f'el glosario tiene {len(m["glosario"])} términos: de cinco a diez, los importantes del gráfico')
        for t, q in m['glosario']:
            if not q:
                avisos.append(f'el término «{t}» del glosario no dice qué es («término | qué es»)')
    return avisos


def lectura(m):
    """Solo lo que se ve escrito en el dibujo, en texto, para la lectura en frío (decisión 422): las cajas con su
    detalle y su zona, y las flechas con su etiqueta; sin fichas, ni título, ni lo fijado antes de dibujar."""
    zona = {n: nombre for nombre, ids in m['zonas'] + m.get('subzonas', []) for n in ids}
    nombre = lambda x: m['nodos'][x]['nombre'] if x in m['nodos'] else (m['corchetes'][x][0] if x in m.get('corchetes', {}) else x)
    out = (['Glosario:'] + [f'- {t}: {q}' for t, q in m['glosario']] if m['glosario'] else []) + ['Cajas:']
    for x in m['orden']:
        n = m['nodos'][x]
        out.append(f'- {n["nombre"]}' + (f' ({n["sub"]})' if n.get('sub') else '') + (f' [{zona[x]}]' if x in zona else ''))
    out.append('Flechas:')
    for f in m['flechas']:
        de = 'el inicio' if f['de'] == 'inicio' else nombre(f['de'])
        out.append(f'- {de} → {nombre(f["a"])}' + (f': {f["etiqueta"]}' if f['etiqueta'] else ''))
    if m.get('exterior'):             # lo de fuera (447): quién o qué, y su flecha a su caja o desde ella
        out.append('De fuera:')
        for e in m['exterior']:
            q, c = e['quien'] or 'fuera', nombre(e['caja'])
            out.append((f'- {q} → {c}' if e['sentido'] == 'entrada' else f'- {c} → {q}')
                       + (f': {e["etiqueta"]}' if e['etiqueta'] else ''))
    return chr(10).join(out)


def concepto(m, base=Path('.'), exigir=False):
    """Lo que el dibujo debe respetar de lo fijado antes de dibujar (decisiones 385 y 387): (errores, avisos).
    Errores: un punto clave sin dónde se ve o que no aparece, un módulo clave que no aparece, una carpeta que no es un
    módulo clave, una interconexión clave (o un bucle) que no aparece, un cambio de lo fijo respecto al diagrama de antes
    y, con exigir, que falten el objetivo, el concepto o los puntos clave. Sin exigir, eso último es un aviso; y otra
    forma que el diagrama con que se compara, también."""
    sem, errores, avisos = m['semantica'], [], rotulos(m, base)
    falta = [k for k, v in (('objetivo', sem['objetivo']), ('concepto', sem['concepto']), ('puntos-clave', m['puntos_clave'])) if not v]
    if falta:
        texto = (f'faltan {", ".join(f"«{k}:»" for k in falta)}: lo que los pasos 0 y 1 de la skill fijan antes de dibujar '
                 '(decisiones 385 y 387), por escrito en los datos (references/datos.md, «Antes de dibujar»)')
        (errores if exigir else avisos).append(texto)
    zonas = m.get('zona_ids_todas', [])
    pares = {(f['de'], f['a']) for f in m['flechas']}

    sig = {}
    for f in m['flechas']:
        if f['de'] != 'inicio':
            sig.setdefault(f['de'], set()).add(f['a'])

    def llega(a, b):   # hay un camino de a a b siguiendo las flechas
        vistos, pila = set(), [a]
        while pila:
            for v in sig.get(pila.pop(), ()):
                if v == b:
                    return True
                if v not in vistos:
                    vistos.add(v)
                    pila.append(v)
        return False

    def no_esta(x):    # lo que falta de un elemento de un punto clave o de una interconexión clave
        if len(x) == 1:
            return [] if x[0] in m['nodos'] or x[0] in zonas else [f'«{x[0]}»']
        # un bucle («a > b > a») nombra sus pasos clave, no todos: cada tramo, por un camino del dibujo
        bucle = len(x) > 2 and x[0] == x[-1]
        return [f'«{a} > {b}»' for a, b in zip(x, x[1:]) if (a, b) not in pares and not (bucle and llega(a, b))]
    for x in m['decisiones']:     # «decisiones:» fija qué pasos del concepto son decisiones (su pregunta, dec)
        if x not in m['nodos']:
            errores.append(f'la decisión «{x}» del concepto no es ningún nodo')
        elif 'dec' not in m['nodos'][x]['clases']:
            errores.append(f'«{m["nodos"][x]["nombre"]}» es una decisión del concepto: dec, con su pregunta y sus salidas')
    for p in m['puntos_clave']:
        if not p['donde']:
            errores.append(f'el punto clave «{p["texto"]}» no dice dónde se ve («| nodo, a > b, a > b > a»)')
        mal = [y for x in p['donde'] for y in no_esta(x)]
        if mal:
            errores.append(f'el punto clave «{p["texto"]}» no aparece: falta {", ".join(mal)}')
    if m['modulos_clave']:
        for x in m['modulos_clave']:
            if x not in m['nodos'] and x not in zonas:
                errores.append(f'el módulo clave «{x}» no aparece (ni nodo ni zona)')
        for z in zonas:
            if z not in m['modulos_clave']:
                errores.append(f'la carpeta «{z}» no es un módulo clave del concepto: las carpetas solo agrupan etapas reales')
    for b in m['interconexiones_clave']:
        mal = no_esta(b)
        if mal:
            que = 'el bucle' if len(b) > 2 and b[0] == b[-1] else 'la interconexión clave'
            errores.append(f'{que} «{" → ".join(b)}» no aparece: falta {", ".join(mal)}')
    # una pareja que se compara va en la misma forma sin tener que leer la otra (se dibujan por separado): en vertical,
    # que siempre cabe, salvo que los datos fijen otra
    if sem['compara-con'] and m['opciones']['orientacion'] == 'auto':
        m['opciones']['orientacion'] = 'vertical'
    for clave in ('antes', 'compara-con'):
        if not sem[clave]:
            continue
        ruta = (base / sem[clave])
        try:
            otro = modelo(leer(ruta.read_text(encoding='utf-8')))
        except (OSError, Error) as e:
            (errores if clave == 'antes' else avisos).append(f'«{clave}: {sem[clave]}» no se puede leer ({e})')
            continue
        if clave == 'antes':
            fijo = [x.strip() for x in sem['fijo'].split(',') if x.strip()] or FIJO
            errores += [f'respecto a {sem[clave]}: {x}' for x in comparar_grafos(otro, m, fijo)]
        else:
            if {t for t, _ in otro['glosario']} != {t for t, _ in m['glosario']}:
                avisos.append(f'el glosario no es el mismo que el de {sem[clave]}, con el que se compara: los dos, el mismo (decisión 423)')
            for k in ('cajas', 'forma'):
                if otro['opciones'][k] != m['opciones'][k]:
                    avisos.append(f'«{k}» es «{m["opciones"][k]}» y en {sem[clave]}, con el que se compara, «{otro["opciones"][k]}»: misma forma y escala')
            if otro['tipo'] != m['tipo']:
                avisos.append(f'es de tipo «{m["tipo"]}» y {sem[clave]}, con el que se compara, de «{otro["tipo"]}»')
    return errores, avisos


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Genera un diagrama de la SF a partir de datos breves.')
    ap.add_argument('datos', type=Path)
    ap.add_argument('-o', '--salida', type=Path)
    ap.add_argument('--tema', default='tinta')
    ap.add_argument('--fragmento', action='store_true', help='solo la <figure>, sin página')
    ap.add_argument('--sin-comprobar', action='store_true')
    ap.add_argument('--medidas', action='store_true', help='las medidas de lectura de cada dibujo (bucle de afinado)')
    ap.add_argument('--lectura', action='store_true', help='solo los rótulos y las flechas en texto, para la lectura en frío')
    ap.add_argument('--exigir', action='store_true', help='sin objetivo, concepto o puntos clave en los datos, no genera')
    ap.add_argument('--antes', type=Path, help='el diagrama de antes: rehacerlo conserva su concepto (pasos, flechas, bucles y etiquetas)')
    ap.add_argument('--capturas', type=Path, help='carpeta para la captura de la figura en cada ancho y modo (comprobador)')
    a = ap.parse_args(argv)
    try:
        m = modelo(leer(a.datos.read_text(encoding='utf-8')))
        m['id'] = re.sub(r'[^a-z0-9]+', '-', a.datos.stem.lower()).strip('-') or 'd'
        if a.antes:
            m['semantica']['antes'] = str(a.antes.resolve())
        if a.lectura:
            print(lectura(m))
            return 0
        m['exigir'] = a.exigir
        mal, avisos = concepto(m, a.datos.parent, a.exigir)
        for x in avisos:
            print(f'· {x}', file=sys.stderr)
        if mal:
            raise Error('el dibujo contradice su cabecera semántica:' + ''.join(chr(10) + '  ' + x for x in mal))
        if a.fragmento:
            html, _, errores = figura(m, Path(a.tema).stem)
        else:
            html, errores = pagina(m, a.tema)
        if a.medidas:
            for o, nombre in (('v', 'vertical'), ('h', 'horizontal')):
                for v in [(c, f) for c in VARIANTES['cajas'] for f in VARIANTES['forma'][:1]]:
                    try:
                        print(texto_medidas(medidas(dibujar(m, o, *v), m), f'{nombre}, {v[0]}'))
                    except Error:
                        pass
    except Error as e:
        print(f'✕ {e}', file=sys.stderr)
        return 2
    for e in errores:
        print(f'· sin horizontal: {e}', file=sys.stderr)
    if errores and m['opciones']['orientacion'] == 'horizontal':
        print('Aviso: los datos piden la horizontal y no cabe: la figura se ve en vertical y lo dice al lector', file=sys.stderr)
    salida = a.salida or a.datos.with_suffix('.html')
    salida.write_text(html, encoding='utf-8')
    print(f'{salida} ({len(html)} caracteres)')
    if a.fragmento or a.sin_comprobar:
        return 0
    extra = ['--capturas', str(a.capturas)] if a.capturas else []
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(AQUI / 'comprobar_diagramas.py'), str(salida), '--oscuro'] + extra)
    return r.returncode


if __name__ == '__main__':
    sys.exit(main())
