"""Genera un diagrama de la SF a partir de datos breves (skill diagramas): Claude escribe los datos, este programa los
valida y los incrusta en la página, y el motor de la página (assets/motor.js) dibuja la figura al abrirla.

    python -I -X utf8 generar_diagrama.py <datos.diagrama> [-o salida.html] [--tema tinta] [--fragmento] [--sin-comprobar]
                                          [--lectura [--imagen captura.png]] [--capturas carpeta]

Escribe una página con la figura: su vertical (400) y, si cabe, su horizontal (960), con los mismos ids, cada una con
cajas desplegadas y plegadas, redondeadas y en croqueta (los ajustes «Plegadas» y «Forma» del grupo Cajas eligen cuál se ve); las
fichas en el HUD al pulsar, el resaltado y Escape (assets/diagramas.css y .js, en línea); el tema (tinta por defecto, en
claro y en oscuro) y los ajustes por defecto de la decisión 302. Con --fragmento, solo la <figure>, para pegarla en un documento.
Al generar se abre la página una vez, con todas las combinaciones de carpetas dibujadas: si la figura no se puede
dibujar, no se deja la página ni se toca la de antes, con el motivo y código 2. En la misma apertura la mide
comprobar_diagramas.py (a 375 y a 1440, en claro y en oscuro), salvo con --sin-comprobar. Sin Playwright o sin navegador,
la genera igual y avisa de que queda sin comprobar.

Tipos: estados, proceso, arquitectura, piezas, secuencia y fases. Formato de los datos: references/datos.md.
Solo la biblioteca estándar de Python 3.9.
"""
import argparse
import json
import re
import sys
from html import escape
from difflib import SequenceMatcher
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SKILL = AQUI.parent
TEMAS = SKILL.parent / 'crear_documentos' / 'assets' / 'temas'
TIPOS = ('estados', 'proceso', 'arquitectura', 'piezas', 'secuencia', 'fases')
# Los coloca, traza y dibuja el motor de la página (assets/motor.js; decisiones 572, 582 a 584): Python lee y valida sus
# datos y los incrusta.

# Ajustes por defecto (decisión 302): encendidos y apagados. Se cambian con «opciones:» en los datos.
# Casillas (la figura lleva d-no-<clave> si está apagada) y selectores (data-d-<clave>); los mismos que la herramienta
# «diagramas» de los documentos (tools/kit_documentos/diagramas.js), que los cambia en todas las figuras a la vez.
# Carriles y chips cambian el dibujo: solo existen si los datos los piden; luego se pueden ocultar.
CASILLAS = {'tarjeta': True, 'color': True, 'notas': True, 'foco': True,
            'resaltado': True, 'fichas': True, 'carriles': False, 'chips': False, 'recuento': False, 'regla': True,
            'letra': False, 'estilos': True}
# «color»: los colores que dan los datos (si no, gris); «estilos»: su cursiva y su discontinua.
# Cajas y forma cambian el dibujo: se dibujan las cuatro variantes y la figura enseña la de sus ajustes.
# «acordeon»: el dibujo de las plegadas, con una sola caja desplegada a la vez (diagramas.js).
# Una figura empieza con sus cajas plegadas (no contienen nada; decisión 597).
PLEGADO = ('plegadas', 'desplegadas', 'acordeon')
# Borde y fondo de las cajas: solo CSS, sobre el mismo dibujo.
SELECTORES = {'cajas': PLEGADO, 'forma': ('redondeada', 'croqueta'), 'borde': ('fino', 'ninguno', 'grueso'), 'fondo': ('papel', 'ninguno', 'tintado'),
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
POR_DEFECTO = {**CASILLAS, **{k: v[0] for k, v in SELECTORES.items()}}
CLASES_NODO = {'foco', 'salida', 'final', 'externo', 'fin', 'dec', 'lado', 'izquierda', 'accion', 'previsto', 'nuevo'}
COLOCACION = {'lado', 'izquierda', 'salida'}         # marcas de colocación de los datos: obsoletas (decisión 428)
BOTONES = {'verde': ('#15803d', '#4ade80'), 'rojo': ('#c81e1e', '#f87171'), 'morado': ('#9333ea', '#c084fc')}
# Colores que los datos pueden dar a una etiqueta (color=X o X sola) o a una línea (linea=X): los del tema y estos tres.
COLORES = ('acento', 'segundo', 'gris') + tuple(BOTONES)


class Error(Exception):
    pass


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
            # una sección repetida taparía la de antes sin decirlo («actores: a, b» y la sección «actores:» sí van juntas)
            if clave in d and isinstance(d[clave], str) == bool(valor):
                raise Error(f'línea {n}: «{clave}:» ya está más arriba: solo una vez')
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
    vacios = [k for k in ('objetivo', 'concepto', 'puntos-clave') if k in d and not d[k]]
    if vacios:                # un hueco no se deja para después (decisión 595)
        raise Error(f'{", ".join(f"«{k}:»" for k in vacios)} sin escribir: los objetivos salen del contexto, antes de dibujar '
                    '(references/datos.md, «Objetivos»)')
    m = {'tipo': tipo, 'titulo': d.get('titulo', ''), 'descripcion': d.get('descripcion', ''),
         'antetitulo': d.get('antetitulo', tipo.upper()), 'pie': campos(d.get('pie', '')) if d.get('pie') else [],
         'foco': d.get('foco', ''), 'nodos': {}, 'flechas': [], 'notas': [], 'zonas': [], 'fichas': {},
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
    if 'una-columna' in ops:
        m['obsoletas'].append('«opciones: una-columna»')
    m['abiertos'] = 'abiertos' in ops        # todas las carpetas empiezan abiertas; «cerrados», todas cerradas
    for o in [x for x in ops if x not in ('completo', 'una-columna', 'abiertos', 'cerrados')]:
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
    for nid, nodo in m['nodos'].items():
        for x in sorted(nodo['clases'] & COLOCACION):
            m['obsoletas'].append(f'«{x}» en «{nid}»')
        nodo['clases'] -= COLOCACION
    # Sin corchetes (decisión 420): lo que actúa sobre varias cajas a la vez apunta a la zona que las lleva.
    if d.get('corchetes'):
        raise Error('«corchetes:» ya no existe: usa una zona (las cajas sobre las que actúa, en una carpeta) y apunta la '
                    'flecha a la zona («acc > id_de_la_zona»)')
    sin_nodo = []
    for e in d.get('flechas', d.get('mensajes', [])):
        # «de > a: ETIQUETA | marcas», o sin etiqueta, «de > a | marcas»; las marcas, separadas por «|» o por espacios
        mm = re.match(r'([\w-]+)\s*>\s*([\w-]+)\s*(?::\s*(.*)|(\|.*))?$', e['texto'])
        if not mm:
            raise Error(f'línea {e["n"]}: flecha mal escrita («de > a: ETIQUETA | color | claude» o «de > a | marcas»)')
        de, a, resto, marcas = mm.groups()
        f = campos(resto or marcas or '')
        # un campo «estado=En curso» va entero (el estado puede llevar espacios); los demás se separan por espacios
        f = f[:1] + [p for x in f[1:] for p in ([x] if x.startswith('estado=') else x.split())]
        fl = {'de': de, 'a': a, 'etiqueta': f[0] if f else '', 'clases': set(x for x in f[1:] if x and '=' not in x),
              'estado': next((x[7:] for x in f[1:] if x.startswith('estado=')), ''),
              'cauce': next((x[6:].replace('_', ' ') for x in f[1:] if x.startswith('cauce=')), '')}
        # Marcas genéricas: color de la etiqueta (color=X o X), de la línea (linea=X), cursiva, discontinua y vuelta
        # (discontinua y, entre vecinas hacia atrás, por encima). «claude» es un atajo de estilo: cursiva y vuelta. «principal»
        # y «flujo»: línea en acento. Lo que cada una pinta lo pone el motor.
        for x in f[1:]:
            k, _, v = x.partition('=')
            if k in ('color', 'linea'):
                if v not in COLORES:
                    raise Error(f'línea {e["n"]}: color «{v}» desconocido; colores: {", ".join(COLORES)}')
                fl[k] = v
        fl['color'] = fl.get('color') or next((x for x in fl['clases'] if x in COLORES), '')
        if m['tipo'] == 'secuencia' and 'inicio' in (de, a) and 'inicio' not in m['nodos']:
            raise Error(f'línea {e["n"]}: una secuencia no tiene «inicio»: cada mensaje va de un actor a otro (lo que llega '
                        'de fuera, en «exterior:»)')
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
    for e in d.get('notas', []):
        cab, _, txt = e['texto'].partition(':')
        m['notas'].append((cab.strip(), txt.strip()))
    # Zonas: una zona puede nombrar otra (por su id): va dentro, como una cabecera sin marco (m['subzonas']); en
    # m['zonas'], las de primer nivel con todos sus nodos, en orden.
    zdat, pone = [], {}
    for e in d.get('zonas', []):
        mm = re.match(r'([\w-]+):\s*(.*)$', e['texto'])
        partes = (mm.group(2) if mm else e['texto']).split('|')
        for x in [x for x in partes[2:] if x.strip() in ('plegada', 'desplegada')]:      # cómo empieza, si el autor lo cambia
            partes.remove(x)
            pone[e['n']] = x.strip()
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
    # Las carpetas que empiezan abiertas (decisión 597): las que tienen más de un elemento, salvo lo que diga el autor.
    primeras = [z for z in zdat if z[0] not in madre]
    m['abiertas'] = [k for k, z in enumerate(primeras)
                     if m['abiertos'] or 'cerrados' not in ops and pone.get(z[3], 'desplegada' if len(nodos_de(z)) > 1 else 'plegada') == 'desplegada']
    concretado(m, zdat, zids)
    # Una flecha a una zona (decisión 420): actúa sobre todas sus cajas (sus pasos, sin las acciones) y llega a su carpeta.
    for x, sale, n in sin_nodo:
        if x not in zids:
            raise Error(f'línea {n}: «{x}» no es ningún nodo ni ninguna zona')
        if sale:
            raise Error(f'línea {n}: una flecha sale de un nodo, no de la zona «{x}»')
        if all('accion' in m['nodos'][i]['clases'] for i in nodos_de(zids[x])):
            raise Error(f'línea {n}: la zona «{x}» no tiene pasos a los que llegar')
    m['zonas_datos'] = [[zid, nombre, ids] for zid, nombre, ids, _ in zdat]         # como las escriben los datos
    m['zona_ids_todas'] = [z[0] for z in zdat if z[0]]
    m['zona_nombre'] = {z[0]: z[1] for z in zdat if z[0]}
    # «carriles:», la descripción de lo que pasa entre dos carpetas (decisión 439): «carpeta > carpeta: descripción»,
    # con los ids de dos carpetas de primer nivel (o de un nodo fuera de ellas) entre las que va algún flujo
    carpetas = {z for z in m['zona_ids'] if z}
    carpeta_de = {n: z for z, (_, ids) in zip(m['zona_ids'], m['zonas']) for n in ids}
    m['carriles'] = {}
    for e in d.get('carriles', []):
        mc = re.match(r'([\w-]+)\s*>\s*([\w-]+)\s*:\s*(.+)$', e['texto'])
        if not mc:
            raise Error(f'línea {e["n"]}: un carril va como «carpeta > carpeta: descripción»')
        a, b, t = mc.groups()
        for x in (a, b):
            if x not in carpetas and (x not in m['nodos'] or x in carpeta_de):
                raise Error(f'línea {e["n"]}: «{x}» no es una carpeta de primer nivel (ni un nodo fuera de ellas)')
        if not any(carpeta_de.get(f['de'], f['de']) == a and carpeta_de.get(f['a'], f['a']) == b for f in m['flechas']):
            raise Error(f'línea {e["n"]}: de «{a}» a «{b}» no va ningún flujo')
        m['carriles'][(a, b)] = t.strip()
    # «anillo: a, b, c» o «columnas: a | b | c» (ids de zonas de primer nivel) fijan la forma de los bloques (decisión 415)
    for clave in ('anillo', 'columnas'):
        if d.get(clave):
            m['obsoletas'].append(f'«{clave}:»')
    for e in d.get('fichas', []):
        fid, _, resumen = e['texto'].partition(':')
        m['fichas'][fid.strip()] = (resumen.strip(), e['lineas'])
    # Recorrido (replay): cada paso, un nodo («id: porqué») o una flecha («de > a: porqué»), en el orden de la historia. Sin él,
    # el motor recorre los nodos de las flechas «flujo».
    m['recorrido'] = []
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


def modelo_json(m):
    """El modelo validado, en JSON para el motor de la página (assets/motor.js, decisiones 582 a 584): lo que dicen los
    datos, en su orden; lo que se deduce para dibujarlo es cosa del motor. Los conjuntos, como listas ordenadas."""
    def plano(x):
        if isinstance(x, (set, frozenset)):
            return sorted(x)
        if isinstance(x, (list, tuple)):
            return [plano(y) for y in x]
        if isinstance(x, dict):
            return {k: plano(v) for k, v in x.items()}
        return x
    claves = ('id', 'tipo', 'titulo', 'descripcion', 'antetitulo', 'pie', 'flechas', 'notas', 'zona_desc', 'fichas',
              'recorrido', 'puntos_clave', 'opciones', 'abiertas', 'exterior')
    out = {k: plano(m[k]) for k in claves if k in m}
    out['zonas'] = m['zonas_datos']
    out['carriles'] = [[a, b, t] for (a, b), t in m['carriles'].items()]
    out['nodos'] = [plano(n) for n in m['nodos'].values()]
    return out


def contenedor(m, tema=''):
    """La figura la dibuja el motor de la página (assets/motor.js) al cargar; aquí, solo su contenedor con el modelo
    validado. Las casillas apagadas van en sus clases y el tema en data-d-tema, para que el documento pueda cambiarlos
    (estilo_proyecto.aplicar_diagramas) antes de dibujar."""
    no = ''.join(f' d-no-{k}' for k in CASILLAS if not m['opciones'][k])
    datos = json.dumps(modelo_json(m), ensure_ascii=False).replace('</', '<\\/').replace('<!--', '<\\u0021--')
    t = f' data-d-tema="{escape(tema)}"' if tema else ''
    return (f'<figure class="diagrama d-gen d-motor{no}" id="{m["id"]}"{t}>'
            f'<script type="application/json" class="d-modelo">{datos}</script></figure>')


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
    css_t, url = css_tema(tema)
    base = (SKILL / 'assets' / 'diagramas.css').read_text(encoding='utf-8')
    # el motor dibuja la figura antes de que diagramas.js la monte
    js = '\n</script>\n<script>\n'.join((SKILL / 'assets' / f'{x}.js').read_text(encoding='utf-8') for x in ('motor', 'diagramas'))
    fuentes = f'<link rel="stylesheet" href="{url}">' if url else ''
    return (f'<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{escape(m["titulo"] or "Diagrama")}</title>\n{fuentes}\n<style>\n{css_t}'
            'body { margin:0; padding:1.5rem 16px 3rem; background:var(--pagina); color:var(--texto); font:17px/1.55 var(--fuente-texto); }\n'
            'main { max-width:62rem; margin:0 auto; }\n'
            f'{base}\n</style>\n</head>\n<body>\n<main>\n{contenedor(m)}\n</main>\n<script>\n{js}\n</script>\n</body>\n</html>\n')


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
    pasos = [x for x, n in m['nodos'].items() if not n['clases'] & {'final', 'bloque'}]
    ini = next((f['a'] for f in m['flechas'] if f['de'] == 'inicio'), None)
    if ini in pasos:                  # se empieza a leer por donde dice «inicio»
        pasos.insert(0, pasos.pop(pasos.index(ini)))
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
                avisos.append(f'«{n["nombre"]}» no vuelve al camino: ¿en qué acaba? (en su detalle, o con la clase «fin» si es un final)')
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
    nombre = lambda x: m['nodos'][x]['nombre'] if x in m['nodos'] else m['zona_nombre'].get(x, x)
    out = (['Glosario:'] + [f'- {t}: {q}' for t, q in m['glosario']] if m['glosario'] else []) + ['Cajas:']
    for x, n in m['nodos'].items():
        out.append(f'- {n["nombre"]}' + (f' ({n["sub"]})' if n.get('sub') else '') + (f' [{zona[x]}]' if x in zona else ''))
    orden = m['tipo'] == 'secuencia'      # su orden, de arriba abajo, se ve en el dibujo
    if m['flechas']:
        out.append('Flechas, en orden:' if orden else 'Flechas:')
    for k, f in enumerate(m['flechas'], 1):
        de = 'el inicio' if f['de'] == 'inicio' else nombre(f['de'])
        out.append(f'{f"{k}." if orden else "-"} {de} → {nombre(f["a"])}' + (f': {f["etiqueta"]}' if f['etiqueta'] else '')
                   + (f' (pasa a «{f["estado"]}»)' if f.get('estado') else ''))
    if m.get('exterior'):             # lo de fuera (447): quién o qué, y su flecha a su caja o desde ella
        out.append('De fuera:')
        for e in m['exterior']:
            q, c = e['quien'] or 'fuera', nombre(e['caja'])
            out.append((f'- {q} → {c}' if e['sentido'] == 'entrada' else f'- {c} → {q}')
                       + (f': {e["etiqueta"]}' if e['etiqueta'] else ''))
    return chr(10).join(out)


def encargo_lectura(texto, imagen=None):
    """El encargo literal de la lectura en frío, listo para un subagente nuevo (references/lectura-en-frio.md): las preguntas
    fijas y lo que se ve del dibujo, en texto y, si se da, en su captura."""
    leer_fijo = lambda n: (SKILL / 'assets' / n).read_text(encoding='utf-8').strip()
    out = leer_fijo('encargo-lectura.txt')
    if imagen:
        out += f'\n{leer_fijo("encargo-lectura-imagen.txt")}\n\nEl dibujo, la única imagen que has de abrir: {imagen.resolve().as_posix()}'
    return f'{out}\n\nEl dibujo, en texto: lo que pone en sus cajas y en sus flechas.\n\n{texto}'


def entregar_lectura(texto, a) -> int:
    """El encargo, a su archivo con -o (el lector solo recibe su ruta) o a la salida."""
    encargo = encargo_lectura(texto, a.imagen)
    if a.salida:
        a.salida.write_text(encargo + '\n', encoding='utf-8')
    print(a.salida or encargo)
    return 0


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


def escribir(html, salida, a) -> int:
    """Deja la página si el navegador dibuja su figura (decisión 584), y la comprueba en la misma apertura, salvo con
    --sin-comprobar. Un fragmento no se abre: es una pieza, y se prueba en la página que lo lleva."""
    if a.fragmento:
        salida.write_text(html, encoding='utf-8')
        print(f'{salida} ({len(html)} caracteres)')
        return 0
    sys.path.insert(0, str(AQUI))
    import comprobar_diagramas as cd
    entera = lambda ruta, vistas: cd.comprobar(ruta, [375, 1440], 6.5, ('claro', 'oscuro'), a.capturas, True, salida.stem, vistas)
    try:
        hecho = cd.escribir_dibujada(html, salida, cd.probar_dibujo if a.sin_comprobar else entera)
    except cd.FiguraSinDibujar as e:
        for x in str(e).splitlines():
            print(f'✕ {x}', file=sys.stderr)
        print(f'No se ha generado {salida}' + (': queda el de antes' if salida.exists() else ''), file=sys.stderr)
        return 2
    print(f'{salida} ({len(html)} caracteres)')
    if a.sin_comprobar:
        for x in hecho or []:
            print(f'· {x}', file=sys.stderr)
        return 0
    return cd.informe(hecho) if hecho else 0


def esquema(a) -> int:
    """Red, infraestructura y sistemas de información (tarea 550, decisión 572): Python solo lee la descripción, la
    valida y la incrusta; el motor de la página (assets/esquemas.js) coloca, traza y pliega."""
    sys.path.insert(0, str(AQUI))
    import esquemas
    ident = 'esq-' + (re.sub(r'[^a-z0-9]+', '-', a.datos.stem.lower()).strip('-') or 'figura')
    try:
        if a.lectura:
            return entregar_lectura(esquemas.lectura(esquemas.leer_archivo(a.datos)[0]), a)
        cuerpo, avisos = esquemas.bloque_html(a.datos, ident)
    except esquemas.Error as e:
        print(f'✕ {e}', file=sys.stderr)
        return 2
    for x in avisos:
        print(f'· {x}', file=sys.stderr)
    iconos, css, js = esquemas.recursos()
    # las fichas, el resaltado y los ajustes de la figura, los de todos los diagramas
    css = (SKILL / 'assets' / 'diagramas.css').read_text(encoding='utf-8') + css
    js = (SKILL / 'assets' / 'diagramas.js').read_text(encoding='utf-8') + '\n</script>\n<script>\n' + js
    if a.fragmento:
        html = cuerpo  # los iconos, el CSS y el motor, una vez por documento (crear_documentos)
    else:
        css_t, url = css_tema(a.tema) if a.tema else ('', '')
        fuentes = f'<link rel="stylesheet" href="{url}">' if url else ''
        titulo = escape(esquemas.leer_archivo(a.datos)[0]['titulo'] or 'Esquema')
        html = (f'<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                f'<title>{titulo}</title>\n{fuentes}\n<style>\n{css_t}'
                'body { margin:0; padding:1.5rem 16px 3rem; background:var(--pagina); color:var(--texto); font:17px/1.55 var(--fuente-texto); }\n'
                'main { max-width:62rem; margin:0 auto; }\n'
                f'{css}\n</style>\n</head>\n<body>\n{iconos}\n<main>\n{cuerpo}\n</main>\n<script>\n{js}\n</script>\n</body>\n</html>\n')
    salida = a.salida or a.datos.with_suffix('.html')
    return escribir(html, salida, a)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Genera un diagrama de la SF a partir de datos breves.')
    ap.add_argument('datos', type=Path)
    ap.add_argument('-o', '--salida', type=Path)
    ap.add_argument('--tema', default='tinta')
    ap.add_argument('--fragmento', action='store_true', help='solo la <figure>, sin página')
    ap.add_argument('--sin-comprobar', action='store_true')
    ap.add_argument('--lectura', action='store_true', help='el encargo de la lectura en frío, listo para un subagente (a un archivo con -o): las preguntas fijas y los rótulos y las flechas en texto')
    ap.add_argument('--imagen', type=Path, help='con --lectura, la captura que el lector también mira')
    ap.add_argument('--exigir', action='store_true', help='sin objetivo, concepto o puntos clave en los datos, no genera')
    ap.add_argument('--antes', type=Path, help='el diagrama de antes: rehacerlo conserva su concepto (pasos, flechas, bucles y etiquetas)')
    ap.add_argument('--capturas', type=Path, help='carpeta para la captura de la figura en cada ancho y modo (comprobador)')
    a = ap.parse_args(argv)
    if re.search(r'^tipo:\s*(red|infraestructura|sistemas)\s*$', a.datos.read_text(encoding='utf-8'), re.M):
        return esquema(a)
    try:
        m = modelo(leer(a.datos.read_text(encoding='utf-8')))
        m['id'] = re.sub(r'[^a-z0-9]+', '-', a.datos.stem.lower()).strip('-') or 'd'
        if a.antes:
            m['semantica']['antes'] = str(a.antes.resolve())
        if a.lectura:
            return entregar_lectura(lectura(m), a)
        mal, avisos = concepto(m, a.datos.parent, a.exigir)
        for x in avisos:
            print(f'· {x}', file=sys.stderr)
        if mal:
            raise Error('el dibujo contradice su cabecera semántica:' + ''.join(chr(10) + '  ' + x for x in mal))
        html = contenedor(m, Path(a.tema).stem) if a.fragmento else pagina(m, a.tema)
    except Error as e:
        print(f'✕ {e}', file=sys.stderr)
        return 2
    salida = a.salida or a.datos.with_suffix('.html')
    return escribir(html, salida, a)


if __name__ == '__main__':
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows sin UTF-8: «✓» y «✕» no la cortan
        if hasattr(_flujo, 'reconfigure'):
            _flujo.reconfigure(encoding='utf-8')
    sys.exit(main())
