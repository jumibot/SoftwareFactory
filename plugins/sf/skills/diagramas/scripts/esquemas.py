"""Esquemas de red, de infraestructura y de sistemas de información (skill diagramas, tarea 550): leer la descripción,
validarla y dejarla en el JSON que la página incrusta.

    python -I -X utf8 esquemas.py <datos.diagrama> [--json]

Aquí no hay geometría (decisión 572): ni colocación, ni trazado, ni plegado; eso es del motor de la página
(assets/esquemas.js), que dibuja al cargar y vuelve a dibujar al plegar y desplegar. Lo que decide quien pide el esquema
(el tipo, la vista, las regiones, las zonas, los nodos, las flechas, el foco y qué empieza plegado) viene en los datos;
este módulo lo lee, lo comprueba (ids, iconos, contenidos, fronteras, NAT, vistas) y lo pasa a un JSON sin coordenadas.
El formato, en references/datos.md («Esquemas»). Solo la biblioteca estándar de Python 3.9.
"""
import argparse
import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SKILL = AQUI.parent
ICONOS_SVG = SKILL / 'assets' / 'esquemas-iconos.svg'

TIPOS = ('red', 'infraestructura', 'sistemas')
# Las vistas de cada tipo (decisión 565): la primera, por omisión.
VISTAS = {'red': ('tecnica', 'topologica', 'logica', 'flujo'),
          'infraestructura': ('tecnica',),
          'sistemas': ('negocio', 'caso')}
NOMBRE_VISTA = {'tecnica': 'Técnica', 'topologica': 'Topológica', 'logica': 'Lógica', 'flujo': 'De flujo',
                'negocio': 'De negocio', 'caso': 'Caso de uso'}
# Para quién es cada vista: la línea que acompaña a su pestaña.
LECTOR = {'tecnica': 'Para quien instala o depura: cada red con su frontera, y cada máquina con lo que contiene.',
          'topologica': 'Para quien quiere ver cómo se unen las redes: cada red, un segmento, y cada equipo, entre las redes que une.',
          'logica': 'Para quien sigue una petición: máquinas y contenedores sueltos, y los routers funcionales, con IP y puertos en los enlaces.',
          'flujo': 'Para quien no es técnico: qué pasa, en lenguaje llano, sin IP ni puertos.',
          'negocio': 'Qué datos van de un sistema a otro, sin máquinas ni puertos.',
          'caso': 'Un caso de uso: solo los actores, sistemas y datos que intervienen.'}
# Marcas sueltas (las demás van como clave=valor).
MARCAS = {'externo', 'previsto', 'nuevo', 'foco', 'funcional', 'plegada', 'sin-frontera', 'mono', 'discontinua',
          'nat', 'segmento', 'nube'}
# Flechas: la clase del trazo. principal (camino principal), normal (existe), nuevo o previsto, enlace (sin punta: la
# topológica); en la vista de flujo, frases llanas.
FLECHAS = {'principal': 'p', 'normal': 'g', 'nuevo': 'nv', 'previsto': 'nv', 'enlace': 'l'}
LEYENDA = {'p': 'camino principal', 'g': 'existe', 'nv': 'nuevo o previsto', 'l': 'enlace', 'lnv': 'enlace previsto',
           'fp': 'camino principal', 'f': 'existe'}
ETQ_MAX = 14
PUERTO_O_IP = re.compile(r'(?<![\w.])(?::\d{2,5}\b|\d{1,3}(?:\.\d{1,3}){3})')


class Error(Exception):
    pass


def iconos():
    """Los 27 iconos: {nombre: (grupo, rótulo)}, del único archivo de iconos."""
    t = ICONOS_SVG.read_text(encoding='utf-8')
    return {m.group(1): (m.group(2), m.group(3))
            for m in re.finditer(r'<symbol id="i-([a-z]+)" data-grupo="([^"]+)" data-nombre="([^"]+)"', t)}


def simbolos():
    """Los <symbol> de los iconos, para incrustarlos en la página."""
    t = ICONOS_SVG.read_text(encoding='utf-8')
    return '\n'.join(re.findall(r'<symbol .*?</symbol>', t, re.S))


def leer(texto):
    """El formato breve de los diagramas: «clave: valor» arriba y secciones con una entrada sangrada por línea."""
    d, seccion = {}, None
    for n, linea in enumerate(texto.splitlines(), 1):
        if not linea.strip() or linea.lstrip().startswith('#'):
            continue
        s = re.sub(r'\s+#\s.*$', '', linea.strip())
        if not linea[0].isspace():
            m = re.match(r'([\w-]+):\s*(.*)$', s)
            if not m:
                raise Error(f'línea {n}: se esperaba «clave: valor» ({s})')
            clave, valor = m.groups()
            d[clave] = valor if valor else []
            seccion = None if valor else clave
            continue
        if seccion is None:
            raise Error(f'línea {n}: entrada sangrada fuera de una sección')
        d[seccion].append((n, s))
    return d


def entrada(n, s):
    """«id: Nombre | dato | marca | clave=valor» → (id, nombre, dato, marcas, valores)."""
    m = re.match(r'([\w-]+):\s*(.*)$', s)
    if not m:
        raise Error(f'línea {n}: se esperaba «id: Nombre | …» ({s})')
    ident, resto = m.groups()
    campos = [c.strip() for c in resto.split('|')]
    nombre, dato, marcas, valores = campos[0], None, set(), {}
    for c in campos[1:]:
        k = re.match(r'([\w-]+)=(.*)$', c)
        if k:
            valores[k.group(1)] = k.group(2).strip()
        elif c in MARCAS:
            marcas.add(c)
        elif c and dato is None:
            dato = c
        elif c:
            raise Error(f'línea {n}: «{c}» no es una marca conocida ({", ".join(sorted(MARCAS))}) ni clave=valor')
    if not nombre:
        raise Error(f'línea {n}: «{ident}» sin nombre')
    return ident, nombre, dato, marcas, valores


def lista(v):
    return [x.strip() for x in (v or '').split(',') if x.strip()]


def estilo(marcas):
    for k, v in (('foco', 'foco'), ('funcional', 'func'), ('previsto', 'prev'), ('nuevo', 'prev'), ('externo', 'ext')):
        if k in marcas:
            return v
    return 'normal'


def rotulo(nombre, dato):
    """La norma de las etiquetas: desplegada, la cabecera en mayúsculas con su dato («RED NAT · 10.0.2.0/24»);
    plegada, el nombre como se escribe y, debajo, como mucho una línea con el dato."""
    return nombre.upper() + (f' · {dato}' if dato else '')


def modelo(d):
    """Valida la descripción y devuelve (spec, avisos). La spec no lleva coordenadas: las pone el motor de la página."""
    avisos, ico = [], iconos()
    tipo = d.get('tipo')
    if tipo not in TIPOS:
        raise Error(f'tipo «{tipo}»: un esquema es {", ".join(TIPOS)}')
    vista = d.get('vista') or VISTAS[tipo][0]
    if vista not in VISTAS[tipo]:
        raise Error(f'vista «{vista}»: la {tipo} tiene {", ".join(VISTAS[tipo])}')
    for k in ('nodos', 'flechas', 'regiones', 'zonas', 'vistas'):
        if isinstance(d.get(k), str):
            raise Error(f'«{k}:» es una sección: una entrada por línea, sangrada')
    items = {}

    def nuevo(ident, n, cosa):
        if ident in items:
            raise Error(f'línea {n}: el id «{ident}» ya está usado')
        items[ident] = cosa

    def icono(n, ident, v, defecto):
        i = v.get('icono', defecto)
        if i not in ico:
            raise Error(f'línea {n}: «{ident}» con icono «{i}»: los iconos son {", ".join(ico)}')
        return i

    regiones = []
    for n, s in d.get('regiones', []):
        ident, nombre, dato, marcas, v = entrada(n, s)
        if vista in ('flujo', 'caso'):
            raise Error(f'línea {n}: la vista {NOMBRE_VISTA[vista].lower()} no tiene regiones')
        r = dict(id=ident, tipo='region', nombre=nombre, dato=dato, rotulo=rotulo(nombre, dato),
                 icono=icono(n, ident, v, 'red'), frontera='sin-frontera' not in marcas and bool(regiones),
                 contiene=lista(v.get('contiene')), plegada='plegada' in marcas, plegado=[nombre, v.get('dato', dato)], n=n)
        nuevo(ident, n, r)
        regiones.append(r)
    zonas = []
    for n, s in d.get('zonas', []):
        ident, nombre, dato, marcas, v = entrada(n, s)
        z = dict(id=ident, tipo='zona', nombre=nombre, dato=dato, rotulo=rotulo(nombre, dato), icono=icono(n, ident, v, 'equipo'),
                 contiene=lista(v.get('contiene')), discontinua='discontinua' in marcas or vista == 'topologica',
                 estilo=estilo(marcas), plegada='plegada' in marcas, plegado=[nombre, v.get('dato', dato)], n=n)
        nuevo(ident, n, z)
        zonas.append(z)
    nodos = []
    for n, s in d.get('nodos', []):
        ident, nombre, dato, marcas, v = entrada(n, s)
        if 'nat' in marcas:
            clase, defecto = 'nat', 'puerta'
        elif 'segmento' in marcas:
            clase, defecto = 'segmento', 'segmento'
        elif 'nube' in marcas:
            clase, defecto = 'nube', 'nubered'
        elif vista == 'flujo':
            clase, defecto = 'pieza', None
        elif 'frontera' in v or 'sobre' in v or 'reglas' in v or 'funcional' in marcas:
            clase, defecto = 'equipo', None
        else:
            clase, defecto = 'nodo', None
        if defecto is None and 'icono' not in v:
            raise Error(f'línea {n}: «{ident}» sin icono (icono=…)')
        x = dict(id=ident, tipo=clase, nombre=nombre, detalle=dato, icono=icono(n, ident, v, defecto),
                 estilo=estilo(marcas), mono='mono' in marcas, plegada='plegada' in marcas, n=n)
        if clase in ('equipo', 'nat', 'segmento'):
            x['rotulo'] = rotulo(nombre, dato)
        # Plegado: el icono, el nombre y, como mucho, una línea con el dato clave: dato=…; si no, en un equipo, su dato
        # o sus reglas; en una NAT, cuántos reenvíos; en un segmento, su rango. Un nodo, sin la línea de descripción.
        n_reenvios = len([r for r in v.get('reenvios', '').split(';') if r.strip()])
        defecto_dato = {'equipo': dato or v.get('reglas'), 'segmento': dato,
                        'nat': f'{n_reenvios} reenvío' + ('s' if n_reenvios != 1 else '') if n_reenvios else dato}.get(clase)
        x['plegado'] = [nombre, v.get('dato', defecto_dato)]
        for k in ('reglas', 'nota', 'texto'):
            if k in v:
                x[k] = v[k]
        if 'frontera' in v:
            par = [p.strip() for p in v['frontera'].split('/')]
            if len(par) != 2:
                raise Error(f'línea {n}: frontera=arriba/abajo, con los ids de dos regiones seguidas')
            x['frontera'] = par
        if 'sobre' in v:
            x['sobre'] = v['sobre']
        if 'reenvios' in v:
            if clase != 'nat':
                raise Error(f'línea {n}: «{ident}» lleva reenvios= sin ser nat')
            x['reenvios'] = [{'t': re.sub(r'\s+nuevo$', '', r.strip()), 'nuevo': r.strip().endswith(' nuevo')}
                             for r in v['reenvios'].split(';') if r.strip()]
        if 'lineas' in v:
            x['lineas'] = []
            for t in v['lineas'].split(';'):
                partes = t.split(None, 1)
                if len(partes) != 2:
                    raise Error(f'línea {n}: cada línea de lineas= es «clave valor» (img nginx:1.27; vol datos)')
                x['lineas'].append([partes[0], re.sub(r'\s+foco$', '', partes[1]), partes[1].endswith(' foco')])
        nuevo(ident, n, x)
        nodos.append(x)
    if not nodos:
        raise Error('un esquema sin nodos')

    # Contenidos: cada cosa en un solo contenedor; una región no va dentro de nada; zonas dentro de zonas, sin ciclos.
    padre = {}
    for c in regiones + zonas:
        for h in c['contiene']:
            if h not in items:
                raise Error(f'línea {c["n"]}: «{c["id"]}» contiene «{h}», que no existe')
            if items[h]['tipo'] == 'region':
                raise Error(f'línea {c["n"]}: una región no va dentro de nada («{h}»)')
            if h in padre:
                raise Error(f'línea {c["n"]}: «{h}» está en «{padre[h]}» y en «{c["id"]}»: cada cosa, en un solo sitio')
            padre[h] = c['id']
    for z in zonas:
        visto, p = {z['id']}, padre.get(z['id'])
        while p:
            if p in visto:
                raise Error(f'línea {z["n"]}: las zonas se contienen en círculo ({z["id"]})')
            visto.add(p)
            p = padre.get(p)
        if not z['contiene']:
            avisos.append(f'línea {z["n"]}: la zona «{z["id"]}» no contiene nada: el anidado, solo para lo que contiene algo (564)')
    for x in nodos + zonas:
        x['padre'] = padre.get(x['id'])
    # Fronteras: el equipo que une dos redes va sobre la frontera entre ellas, no dentro de una (564).
    ids_reg = [r['id'] for r in regiones]
    for x in nodos:
        if 'frontera' in x:
            a, b = x['frontera']
            if a not in ids_reg or b not in ids_reg:
                raise Error(f'línea {x["n"]}: frontera={a}/{b}: las dos tienen que ser regiones')
            if ids_reg.index(b) != ids_reg.index(a) + 1:
                raise Error(f'línea {x["n"]}: frontera={a}/{b}: dos regiones seguidas, la de arriba primero')
            if x['padre']:
                raise Error(f'línea {x["n"]}: «{x["id"]}» va sobre la frontera: no puede estar dentro de «{x["padre"]}»')
        if 'sobre' in x:
            if x['sobre'] not in items or items[x['sobre']]['tipo'] != 'zona':
                raise Error(f'línea {x["n"]}: sobre={x["sobre"]}: tiene que ser una zona (el equipo va en su borde)')
            if 'frontera' in x:
                raise Error(f'línea {x["n"]}: «{x["id"]}» va sobre una frontera o sobre el borde de una zona, no las dos')
        if x['tipo'] == 'nat' and not x.get('reenvios'):
            avisos.append(f'línea {x["n"]}: la NAT «{x["id"]}» sin reenvios= (cada reenvío, «8443 → 443»; los nuevos, con « nuevo»)')
        if regiones and not x['padre'] and 'frontera' not in x and vista == 'tecnica':
            avisos.append(f'línea {x["n"]}: «{x["id"]}» no está en ninguna región ni sobre una frontera')
    for r in regiones:
        r['plegable'] = bool(r['contiene'])
    # Flechas.
    flechas = []
    for n, s in d.get('flechas', []):
        m = re.match(r'([\w-]+)\s*>\s*([\w-]+)\s*(?::\s*([^|]*))?(.*)$', s)
        if not m:
            raise Error(f'línea {n}: se esperaba «de > a: ETIQUETA | marcas» ({s})')
        de, a, etq, resto = m.group(1), m.group(2), (m.group(3) or '').strip(), m.group(4)
        marcas = {x.strip() for x in resto.replace('|', ' ').split() if x.strip()}
        for e in (de, a):
            if e not in items:
                raise Error(f'línea {n}: la flecha «{de} > {a}» nombra «{e}», que no existe')
        malas = marcas - set(FLECHAS)
        if malas:
            raise Error(f'línea {n}: marcas de flecha desconocidas: {", ".join(sorted(malas))} (son {", ".join(FLECHAS)})')
        t = 'g'
        for k in ('principal', 'nuevo', 'previsto'):
            if k in marcas:
                t = FLECHAS[k]
        if 'enlace' in marcas or vista == 'topologica':
            t = 'lnv' if t == 'nv' else 'l'
        if vista == 'flujo':
            t = {'p': 'fp', 'g': 'f'}.get(t, t)
        if etq and vista != 'flujo' and len(etq) > ETQ_MAX:
            avisos.append(f'línea {n}: la etiqueta «{etq}» pasa de {ETQ_MAX} caracteres: al detalle o más corta')
        if etq and vista in ('flujo', 'negocio', 'caso') and PUERTO_O_IP.search(etq):
            avisos.append(f'línea {n}: la vista {NOMBRE_VISTA[vista].lower()} va sin IP ni puertos («{etq}»)')
        flechas.append(dict(de=de, a=a, etq=etq or None, tipo=t, llano=vista == 'flujo', n=n))
    # El foco y lo que empieza plegado.
    foco = d.get('foco') or None
    if foco and foco not in items:
        raise Error(f'foco: «{foco}» no existe')
    if foco:
        items[foco]['estilo'] = 'foco'
    plegadas = lista(d['plegadas']) if isinstance(d.get('plegadas'), str) else []
    for ident in plegadas:
        if ident not in items:
            raise Error(f'plegadas: «{ident}» no existe')
        items[ident]['plegada'] = True
    for r in regiones:
        if r['plegada'] and not r['plegable']:
            raise Error(f'línea {r["n"]}: la región «{r["id"]}» no contiene nada: no se pliega')
    usados = {f['tipo'] for f in flechas}
    leyenda = [[t, LEYENDA[t]] for t in ('p', 'fp', 'g', 'f', 'l', 'nv', 'lnv') if t in usados]
    if any(x['estilo'] == 'func' for x in nodos):
        leyenda.append(['func', 'router funcional'])
    otras = {}
    for n, s in d.get('vistas', []):
        m = re.match(r'([\w-]+):\s*(\S+)$', s)
        if not m or m.group(1) not in VISTAS[tipo]:
            raise Error(f'línea {n}: en «vistas:», «vista: archivo.diagrama», con una vista de la {tipo} ({", ".join(VISTAS[tipo])})')
        otras[m.group(1)] = m.group(2)
    limpio = lambda xs: [{k: v for k, v in x.items() if k != 'n' and v not in (None, [], False)} for x in xs]
    spec = dict(tipo=tipo, vista=vista, nombreVista=NOMBRE_VISTA[vista], lector=LECTOR[vista],
                titulo=d.get('titulo') or '', descripcion=d.get('descripcion') or '', pie=d.get('pie') or '',
                inicial='plegado' if d.get('opciones') == 'plegado' else 'desplegado',
                cajas=limpio(regiones) + limpio(zonas) + limpio(nodos), flechas=limpio(flechas),
                foco=foco, leyenda=leyenda, vistas=otras)
    return spec, avisos


INICIAL = 'Pulsa una caja para plegarla a su icono; la marca «+» la despliega.'


def figura_html(spec, ident):
    """La <figure> de un esquema: la descripción incrustada (sin coordenadas), los botones de plegado y un <svg> vacío
    con su título y su descripción; el motor (assets/esquemas.js) lo dibuja al cargar la página."""
    from html import escape
    datos = dict(spec, id=ident)
    js = json.dumps(datos, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    pleg = any(c['tipo'] not in ('region', 'nube', 'pieza') or c.get('plegable') for c in spec['cajas'])
    botones = ('<div class="esq-botones"><button type="button" data-esq-accion="plegar">Plegar todo</button>'
               '<button type="button" data-esq-accion="desplegar">Desplegar todo</button></div>\n') if pleg else ''
    pie = escape(spec['pie']) + (' ' + INICIAL if pleg else '')
    return (f'<figure class="diagrama vertical esq-figura" id="{ident}" data-esquema data-inicial="{spec["inicial"]}">\n{botones}'
            f'<script type="application/json" class="esq-spec">{js}</script>\n'
            f'<svg class="esq-svg" viewBox="0 0 400 400" role="group" aria-labelledby="{ident}-t {ident}-d">'
            f'<title id="{ident}-t">{escape(spec["titulo"])}</title><desc id="{ident}-d">{escape(spec["descripcion"])}</desc></svg>\n'
            f'<figcaption>{pie}</figcaption>\n</figure>')


def bloque_html(ruta: Path, ident: str):
    """La figura del esquema y, si nombra otras vistas, las pestañas de todas (cada una con la línea de su lector).
    Devuelve (html, avisos)."""
    from html import escape
    spec, avisos = leer_archivo(ruta)
    if not spec['vistas']:
        return figura_html(spec, ident), avisos
    items = [(spec['vista'], spec, ident)]
    for v, archivo in spec['vistas'].items():
        otra, av = leer_archivo(ruta.parent / archivo)
        if otra['tipo'] != spec['tipo'] or otra['vista'] != v:
            raise Error(f'«vistas:» {v}: {archivo} es {otra["tipo"]}, vista {otra["vista"]}')
        avisos += [f'{archivo}: {a}' for a in av]
        items.append((v, otra, f'{ident}-{v}'))
    items.sort(key=lambda x: VISTAS[spec['tipo']].index(x[0]))
    tabs, paneles = [], []
    for i, (v, s, fid) in enumerate(items):
        t, pn = f'{ident}-tab-{v}', f'{ident}-panel-{v}'
        sel = i == 0
        tabs.append(f'<button type="button" role="tab" id="{t}" aria-selected="{"true" if sel else "false"}" aria-controls="{pn}"'
                    + ('' if sel else ' tabindex="-1"') + f'>{NOMBRE_VISTA[v]}</button>')
        paneles.append(f'<div class="vistas-panel" role="tabpanel" id="{pn}" aria-labelledby="{t}"' + ('' if sel else ' hidden')
                       + f'>\n<p class="vistas-lector" data-vista="{NOMBRE_VISTA[v]}">{escape(s["lector"])}</p>\n{figura_html(s, fid)}\n</div>')
    nombre = escape(f'Vistas: {spec["titulo"]}')
    return (f'<div class="vistas" data-vistas>\n<div class="vistas-pestanas" role="tablist" aria-label="{nombre}">'
            + ''.join(tabs) + '</div>\n' + '\n'.join(paneles) + '\n</div>'), avisos


def recursos():
    """Lo que la página necesita una vez: los iconos, el CSS y el motor."""
    css = (SKILL / 'assets' / 'esquemas.css').read_text(encoding='utf-8')
    js = (SKILL / 'assets' / 'esquemas.js').read_text(encoding='utf-8')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" style="position:absolute;width:0;height:0" aria-hidden="true" focusable="false">'
            f'<defs>{simbolos()}</defs></svg>', css, js)


def leer_archivo(ruta: Path):
    return modelo(leer(ruta.read_text(encoding='utf-8')))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Lee y valida la descripción de un esquema (red, infraestructura o sistemas).')
    ap.add_argument('datos', type=Path)
    ap.add_argument('--json', action='store_true', help='escribe la descripción validada en JSON, sin coordenadas')
    a = ap.parse_args(argv)
    try:
        spec, avisos = leer_archivo(a.datos)
    except Error as e:
        print(f'✕ {a.datos.name}: {e}', file=sys.stderr)
        return 2
    for x in avisos:
        print(f'· {x}', file=sys.stderr)
    if a.json:
        print(json.dumps(spec, ensure_ascii=False, indent=1))
    else:
        print(f'{a.datos.name}: {spec["tipo"]}, vista {spec["nombreVista"].lower()}, {len(spec["cajas"])} cajas y '
              f'{len(spec["flechas"])} flechas; sin errores.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
