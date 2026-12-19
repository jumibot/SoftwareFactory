"""Comprueba un documento generado con una sola orden (skill crear_documentos, «Comprobación»).

    python -I -X utf8 comprobar_documento.py <documento>.html [--pdf <ruta.pdf>] [--sin-diagramas] [--json]

Abre el HTML en un navegador de verdad, en escritorio (1300 px) y en móvil (390 × 844), en claro y, si el documento
tiene paleta oscura (`:root[data-theme="dark"]`, la del modo oscuro de «Lectura»), también en oscuro; con las secciones
y las tarjetas abiertas, para ver todo lo que el lector puede abrir. En cada vista dice:
  - desplazamiento horizontal y desbordes: la página más ancha que la pantalla y cada elemento que se sale por un lado
    (lo que está dentro de una caja con su propio desplazamiento, como una tabla ancha, no cuenta);
  - errores de JS de la página (los mensajes de error de la consola, como un recurso que no carga, van como aviso);
  - contraste WCAG del texto: 4,5:1 (3:1 el grande) sobre el fondo que tiene debajo; el texto sobre una imagen o un
    degradado no se puede medir y no se mira;
  - las líneas del texto de la portada (la entradilla bajo el título): más de tres en escritorio es error; en móvil,
    aviso;
  - lo mismo en el título de una sección seleccionada (abierta desde el índice, con el título fijo, con el foco y con
    su destello), en claro y en oscuro, pasando de claro a oscuro con la sección ya fija, como el lector;
y una vez, en la primera vista: restos de sintaxis en el texto visible (`:::`, `{:`, `[!aviso]`, `**`, fuera del código)
y enlaces internos a un `#id` que no existe.
Luego lo imprime en A4 (el PDF, en --pdf o en la carpeta temporal) y mira, con la hoja de impresión: nada cortado por la
derecha, sin menú ni herramientas, la portada sola en la primera página y ninguna tarjeta ni figura (que no se parten)
más alta que una página.
Un documento que abre en la historia (data-al-abrir="historia") se mide después de salir de ella, como el lector que
pasa al documento: si no, la capa lo deja oculto y no se mide nada.
Por último, si tiene diagramas, pasa la comprobación de la skill diagramas (comprobar_diagramas.py, a 375 y 1440, con
--oscuro si hay paleta oscura). Sale con 1 si hay errores. Requiere Playwright (pip install playwright); sin su
Chromium, usa el Chrome o el Edge del equipo.
"""
import argparse
import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    'comprobar_diagramas', AQUI.parents[1] / 'diagramas' / 'scripts' / 'comprobar_diagramas.py')
cd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cd)

VISTAS = (('escritorio', 1300, 900), ('móvil', 390, 844))
# A4 con los márgenes de la hoja de impresión (@page 15mm 15mm 17mm), en px CSS (96 por pulgada).
MM = 96 / 25.4
A4_ANCHO = round((210 - 30) * MM)   # 680
A4_ALTO = round((297 - 32) * MM)    # 1002
# Lo que la hoja de impresión oculta (estilo_documento.css y herramientas.css).
NO_SE_IMPRIME = ('.menu', '.buscador', '.imprimir', '.saltar', '.plegar-tarjetas', '.barra-doc', '.boton-anotar', '.codigo-copiar',
                 '.modal-lectura', '.columna-herramientas', '.herramienta', '.abrir-herramienta')
PORTADA_LINEAS = 3   # el texto de la portada, como mucho, en escritorio (en móvil, solo aviso)
TOPE = 12   # cuántos de cada clase se listan en el informe (el JSON los lleva todos)

# Funciones comunes de las medidas, en la página.
COMUN = r"""
  const rgba = s => { const m = (s || '').match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const describir = el => { let d = el.tagName.toLowerCase();
    if (el.id) d += '#' + el.id; else if (el.classList.length) d += '.' + [...el.classList].slice(0, 2).join('.');
    const t = (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40); return t ? `${d} «${t}»` : d; };
  // Textos: el color y las capas de fondo que tiene debajo, de fuera a dentro; el contraste se calcula en Python.
  const textosDe = raiz => {
    const visible = el => { const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden'; };
    const textos = [], vistos = new Set(), w = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      const el = n.parentElement;
      if (!el || vistos.has(el) || !n.textContent.trim()) continue;
      vistos.add(el);
      if (el.closest('svg, script, style, noscript, template, [aria-hidden="true"], :disabled')) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2 || r.right <= 0 || r.left >= innerWidth || !visible(el)) continue;
      let capas = [], opacidad = 1, medible = true, opaco = false;
      for (let e = el; e; e = e.parentElement) {
        const cs = getComputedStyle(e);
        opacidad *= +cs.opacity;
        if (cs.clipPath !== 'none' || (cs.clip && cs.clip !== 'auto') || cs.filter !== 'none' || cs.mixBlendMode !== 'normal') { medible = false; break; }
        if (!opaco && cs.backgroundImage !== 'none') { medible = false; break; }
        const c = rgba(cs.backgroundColor);
        if (!opaco && c && c[3] > 0) { capas.unshift(c); if (c[3] >= 1) opaco = true; }
      }
      if (!medible || opacidad <= 0) continue;
      const cs = getComputedStyle(el), color = rgba(cs.color);
      if (!color) continue;
      color[3] *= opacidad;
      textos.push({elemento: describir(el), color, capas, px: parseFloat(cs.fontSize), peso: parseInt(cs.fontWeight) || 400});
    }
    return textos;
  };
  const desbordes = () => {
    const W = innerWidth, fuera = [];
    for (const el of document.body.querySelectorAll('*')) {
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1 || (r.right <= W + 1 && r.left >= -1)) continue;
      if (r.right <= 0 || r.left >= W) continue;   // entero fuera: escondido a propósito (un panel lateral cerrado)
      const cs = getComputedStyle(el);
      if (cs.visibility === 'hidden' || cs.position === 'fixed' && cs.transform !== 'none') continue;
      let caja = false;   // dentro de algo que recorta o desplaza: no se sale de la página
      for (let p = el.parentElement; p && p !== document.body && p !== document.documentElement; p = p.parentElement)
        if (getComputedStyle(p).overflowX !== 'visible') { caja = true; break; }
      if (caja || fuera.some(f => f.el.contains(el))) continue;
      fuera.push({el, de: Math.round(r.left), a: Math.round(r.right)});
    }
    return fuera.map(f => ({elemento: describir(f.el), de: f.de, a: f.a}));
  };
"""

MEDIR = r"""
([primera]) => {
""" + COMUN + r"""
  const de = document.documentElement, res = {ancho: innerWidth};
  res.scroll = de.scrollWidth > innerWidth + 1 ? de.scrollWidth : 0;
  res.desbordes = desbordes();

  res.textos = textosDe(document.body);
  // Líneas del texto de la portada (la entradilla bajo el título): los renglones que ocupa de verdad, por su altura.
  const idea = document.querySelector('.portada .idea');
  if (idea) {
    const cajas = [], w = document.createTreeWalker(idea, NodeFilter.SHOW_TEXT), r = document.createRange();
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      if (!n.textContent.trim()) continue;
      r.selectNodeContents(n);
      for (const c of r.getClientRects()) if (c.width > 0 && c.height > 0) cajas.push([c.top, c.bottom]);
    }
    cajas.sort((a, b) => a[0] - b[0]);
    let lineas = 0, fin = -Infinity;
    for (const [arriba, abajo] of cajas) {
      if (arriba >= fin - 2) { lineas++; fin = abajo; } else fin = Math.max(fin, abajo);
    }
    res.portada_lineas = lineas;
  }

  if (primera) {
    // Restos de sintaxis en el texto visible, fuera del código.
    const texto = [], t = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n = t.nextNode(); n; n = t.nextNode())
      if (!n.parentElement.closest('pre, code, kbd, samp, script, style, textarea, template')) texto.push(n.textContent);
    const todo = texto.join(' ');
    res.restos = [];
    for (const [patron, nombre] of [[/:::/g, ':::'], [/\{:/g, '{:'], [/\[!\w+\]/g, '[!…]'], [/\*\*/g, '**']]) {
      const m = todo.match(patron);
      if (m) { const i = todo.search(patron); res.restos.push(`${nombre} (${m.length}) en «…${todo.slice(Math.max(0, i - 25), i + 25).replace(/\s+/g, ' ').trim()}…»`); }
    }
    // Enlaces internos a un id que no existe.
    res.enlaces = [...new Set([...document.querySelectorAll('a[href^="#"]')].map(a => a.getAttribute('href'))
      .filter(h => h.length > 1 && !document.getElementById(decodeURIComponent(h.slice(1)))))];
  }
  return res;
}
"""

# Una sección seleccionada: la primera con texto, abierta desde el índice (#id), con el título fijo arriba (se mide en
# claro y, en oscuro, después de pasar de claro a oscuro, como el lector), con el foco del teclado y con el destello con
# que se salta a ella (parado en su primer fotograma, el más marcado). Solo el texto de su título.
SELECCION = r"""
async ([modo]) => {
""" + COMUN + r"""
  const d = document.querySelector('.seccion'), sm = d && d.querySelector(':scope > summary');
  if (!sm) return null;
  const tema = () => { const r = document.documentElement; if (modo === 'oscuro') { r.dataset.modo = 'oscuro'; r.dataset.theme = 'dark'; } };
  const esperar = ms => new Promise(f => setTimeout(f, ms));
  d.open = true;
  location.hash = '#' + d.id; await esperar(150);
  // se recorre la sección hasta que el título se queda fijo
  const alto = d.getBoundingClientRect().height;
  scrollTo(0, scrollY + Math.min(alto / 2, 600)); await esperar(200);
  tema(); await esperar(250);            // el cambio de tema con el título ya fijo
  sm.focus({focusVisible: true});
  await esperar(100);
  const fijo = sm.classList.contains('titulo-fijo'), textos = textosDe(sm);
  const destello = window.herramientasDocumento && window.herramientasDocumento.destellar;
  let destellando = [];
  if (destello) { destello(d); sm.getAnimations().forEach(a => { a.pause(); a.currentTime = 0; }); destellando = textosDe(sm); }
  return {fijo, textos, destellando};
}
"""

IMPRESION = r"""
([alto, ocultos]) => {
""" + COMUN + r"""
  const res = {desbordes: desbordes(), visibles: [], portada: null, altas: [], partibles: []};
  for (const s of ocultos) document.querySelectorAll(s).forEach(e => {
    const r = e.getBoundingClientRect();
    if (r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden') res.visibles.push(describir(e)); });
  const p = document.querySelector('.portada');
  if (p) {
    const sig = p.nextElementSibling, cs = getComputedStyle(p);
    res.portada = {alto: Math.round(p.getBoundingClientRect().height),
                   salto: cs.breakAfter === 'page' || (sig && getComputedStyle(sig).breakBefore === 'page')};
  }
  // Las tarjetas y las figuras no se parten (break-inside: avoid); si miden más que una página, se cortan igual. Un diagrama
  // muy alto va en varias páginas (diagramas.js, partir): lo que no se parte es cada uno de sus trozos.
  document.querySelectorAll('.tarjeta, figure:not(.d-en-partes), .d-en-partes .d-trozo').forEach(e => {
    const r = e.getBoundingClientRect(); if (r.height < 1) return;
    if (getComputedStyle(e).breakInside !== 'avoid') res.partibles.push(describir(e));
    else if (r.height > alto) res.altas.push({elemento: describir(e), alto: Math.round(r.height)});
  });
  return res;
}
"""

ABRIR_TODO = """() => { document.querySelectorAll('details').forEach(d => d.open = true);
  document.querySelectorAll('[hidden]').forEach(e => { if (e.matches('.ficha')) e.hidden = false; }); }"""


def coma(x: float, d: int = 1) -> str:
    return cd.coma(x, d)


def contrastes(textos):
    """Los textos por debajo del mínimo, con el cálculo de la skill diagramas."""
    fallos = []
    for t in textos:
        fondo = cd.fondo_de(t['capas'], (255, 255, 255))
        k = cd.contraste(cd.componer(t['color'], fondo), fondo)
        minimo = 3.0 if cd.texto_grande(t['px'], t['peso']) else 4.5
        if k < minimo - 0.005:
            fallos.append(f"contraste {coma(k, 2)}:1 en {t['elemento']} (mín. {coma(minimo)}:1)")
    return list(dict.fromkeys(fallos))


def tiene_oscuro(html: str) -> bool:
    return '[data-theme="dark"]' in html


def tiene_diagramas(html: str) -> bool:
    """Un <svg> dentro de una <figure>, lo que mira comprobar_diagramas.py (los iconos de las tarjetas no cuentan), o
    el contenedor de una figura que dibuja el motor de la página."""
    cuerpo = re.sub(r'<(style|script)\b.*?</\1>', '', html, flags=re.S | re.I)
    # (las que dibuja el motor de la página al cargar: en el HTML, su contenedor)
    return bool(re.search(r'<figure\b(?:(?!</figure>).)*?<svg\b', cuerpo, re.S)) or 'class="diagrama d-gen d-motor' in cuerpo


# Todas las figuras del documento tal como las deja la página al cargar (con las que dibujan el motor y esquemas.js), cada
# una con los índices de sus <svg> en `figure svg` (el «n» de comprobar_diagramas) y, si no se puede medir, el motivo.
INVENTARIO = r"""
() => {
  const svgs = [...document.querySelectorAll('figure svg')];
  const esqs = [...document.querySelectorAll('figure[data-esquema]')];
  const todas = new Set([...document.querySelectorAll('figure.diagrama, figure.esq-figura, figure[data-esquema], figure.d-motor, figure[data-motor-error]'),
                         ...svgs.map(s => s.closest('figure'))].filter(Boolean));
  const quien = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList.length ? '.' + [...e.classList].slice(0, 2).join('.') : '');
  const oculto = svg => {
    if (svg.getAttribute('aria-hidden') === 'true') return 'es decorativo (aria-hidden) y no se mide';
    for (let e = svg; e; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.display === 'none') return `está dentro de ${quien(e)}, oculto (display: none${e.hidden ? ', atributo hidden' : ''})`;
      if (cs.visibility === 'hidden') return `está dentro de ${quien(e)}, con visibility: hidden`;
      if (+cs.opacity === 0) return `está dentro de ${quien(e)}, transparente`;
    }
    return svg.getBoundingClientRect().width < 1 ? 'mide menos de 1 px de ancho' : '';
  };
  return [...todas].sort((a, b) => a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1).map(f => {
    const mios = [...f.querySelectorAll('svg')], indices = mios.map(s => svgs.indexOf(s) + 1);
    const esq = f.hasAttribute('data-esquema'), motor = f.classList.contains('d-motor') || f.hasAttribute('data-motor-error');
    let motivo = '';
    if (f.dataset.motorError) motivo = `el motor no la ha dibujado: ${f.dataset.motorError}`;
    else if ((esq || motor) && !f._esq) motivo = esq ? 'esquemas.js no la ha dibujado' : 'el motor no la ha dibujado';
    else if (!mios.length) motivo = 'no lleva ningún <svg>';
    const ocultos = mios.map((s, k) => [indices[k], oculto(s)]).filter(x => x[1]);
    const nombre = f.querySelector('svg[aria-label]')?.getAttribute('aria-label') || f.querySelector('svg title')?.textContent
      || f.querySelector('figcaption')?.textContent.trim().slice(0, 60) || '';
    return {id: f.id || '', nombre: nombre.trim(), tipo: esq ? 'esquema' : (motor || f.classList.contains('d-gen')) ? 'diagrama' : 'gráfico',
            indices, esquema: esq ? 'esquema ' + (f.id || esqs.indexOf(f) + 1) : '', motivo, ocultos};
  });
}
"""


def inventario(ruta: Path) -> list:
    """Las figuras del documento, vistas en un escritorio, con el motor dibujándolas enteras (como comprobar_diagramas)."""
    with cd.playwright() as pw:
        nav = cd.navegador(pw)
        try:
            p = nav.new_page(viewport={'width': 1440, 'height': 900})
            p.add_init_script(cd.ENTERO)
            cd.abrir(p, ruta, [], False)
            p.evaluate('document.fonts.ready')
            return p.evaluate(INVENTARIO)
        finally:
            nav.close()


def contar_figuras(inv: list, diagramas: list) -> dict:
    """Cuántas figuras tiene el documento, cuántas han medido comprobar_diagramas.py y, de las que no, cuál y por qué."""
    medidas, esquemas = set(), set()
    for m in diagramas or []:
        for f in m['figuras']:
            nombre = f['nombre'] or ''
            if nombre.startswith('esquema '):
                esquemas.add(nombre.split(' (')[0])
            elif f['n'] and not nombre.startswith('puntos clave'):
                medidas.add(f['n'])
    sin, parciales = [], []
    for k, f in enumerate(inv, 1):
        nombre = f"{f['tipo']} {f['id'] or k}" + (f" ({f['nombre'][:50]})" if f['nombre'] else '')
        de_esquema = bool(f['esquema']) and f['esquema'] in esquemas         # esquemas.js mide el esquema entero, lo oculto también
        hecha = any(i in medidas for i in f['indices']) or de_esquema
        if not hecha:
            sin.append({'n': k, 'nombre': nombre, 'motivo': f['motivo'] or '; '.join(
                f"el dibujo {i} {m}" for i, m in f['ocultos']) or 'comprobar_diagramas.py no la ha medido y no dice por qué'})
        else:
            # (los dibujos de un diagrama del motor que no se ven son su otra orientación: los mide comprobar_diagramas)
            falta = [(i, m) for i, m in f['ocultos'] if i not in medidas] if f['tipo'] == 'gráfico' or (f['tipo'] == 'esquema' and not de_esquema) else []
            if falta:
                parciales.append({'n': k, 'nombre': nombre, 'motivo': '; '.join(f'el dibujo {i} {m}' for i, m in falta)})
    tipos = {}
    for f in inv:
        tipos[f['tipo']] = tipos.get(f['tipo'], 0) + 1
    return {'total': len(inv), 'comprobadas': len(inv) - len(sin), 'tipos': tipos, 'sin_comprobar': sin, 'parciales': parciales}


def contar_paginas(pdf: Path) -> int:
    return len(re.findall(rb'/Type\s*/Page(?![a-zA-Z])', pdf.read_bytes()))


def comprobar(ruta: Path, pdf: Path, diagramas: bool = True) -> dict:
    from playwright.sync_api import sync_playwright
    html = ruta.read_text(encoding='utf-8', errors='replace')
    modos = ('claro', 'oscuro') if tiene_oscuro(html) else ('claro',)
    res = {'documento': str(ruta), 'vistas': [], 'seleccion': [], 'a4': None, 'diagramas': None, 'figuras': None}
    with sync_playwright() as pw:
        nav = cd.navegador(pw)
        try:
            primera = True
            for modo in modos:
                for nombre, ancho, alto in VISTAS:
                    p = nav.new_page(viewport={'width': ancho, 'height': alto})
                    js, consola = [], []
                    p.on('pageerror', lambda e, js=js: js.append(str(e)))
                    p.on('console', lambda m, c=consola: c.append(m.text) if m.type == 'error' else None)
                    p.goto(ruta.resolve().as_uri())
                    p.evaluate(cd.SALIR_HISTORIA)
                    p.add_style_tag(content='*, *::before, *::after { transition: none !important; animation: none !important; }'
                                            ' html { scroll-behavior: auto !important; }')
                    if modo == 'oscuro':   # lo que hace el modo oscuro de «Lectura» (lectura.js)
                        p.evaluate("document.documentElement.dataset.modo = 'oscuro'; document.documentElement.dataset.theme = 'dark'")
                    p.evaluate('document.fonts.ready')
                    p.evaluate(ABRIR_TODO)
                    p.wait_for_timeout(250)
                    m = p.evaluate(MEDIR, [primera])
                    m.update(vista=nombre, modo=modo, js=js, consola=list(dict.fromkeys(consola)),
                             contraste=contrastes(m.pop('textos')))
                    res['vistas'].append(m)
                    primera = False
                    p.close()
            res['seleccion'] = []
            for modo in modos:   # sección seleccionada, en escritorio (el título fijo solo se da con pantalla ancha)
                p = nav.new_page(viewport={'width': 1300, 'height': 900})
                p.goto(ruta.resolve().as_uri())
                p.evaluate(cd.SALIR_HISTORIA)
                p.add_style_tag(content='html { scroll-behavior: auto !important; }')
                p.evaluate('document.fonts.ready')
                m = p.evaluate(SELECCION, [modo])
                if m:
                    res['seleccion'].append({'modo': modo, 'fijo': m['fijo'], 'contraste': contrastes(m['textos']),
                                           'destello': contrastes(m['destellando'])})
                p.close()
            # A4: el PDF y, con la hoja de impresión al ancho de la caja de la página, lo que se mide.
            p = nav.new_page(viewport={'width': A4_ANCHO, 'height': A4_ALTO})
            p.goto(ruta.resolve().as_uri())
            p.evaluate(cd.SALIR_HISTORIA)
            p.emulate_media(media='print')
            p.evaluate("window.dispatchEvent(new Event('beforeprint'))")
            p.evaluate(ABRIR_TODO)
            p.evaluate('document.fonts.ready')
            p.wait_for_timeout(250)
            a4 = p.evaluate(IMPRESION, [A4_ALTO, list(NO_SE_IMPRIME)])
            pdf.parent.mkdir(parents=True, exist_ok=True)
            p.pdf(path=str(pdf), format='A4', print_background=True)
            a4.update(pdf=str(pdf), paginas=contar_paginas(pdf))
            res['a4'] = a4
            p.close()
        finally:
            nav.close()
    inv = inventario(ruta) if diagramas else []
    if diagramas and (inv or tiene_diagramas(html)):
        res['diagramas'] = [{'ancho': m['ancho'], 'modo': m['modo'], 'interaccion': m['interaccion'], 'motor': m['motor'],
                             'figuras': [{k: f[k] for k in ('n', 'nombre', 'errores', 'avisos')} for f in m['figuras']]}
                            for m in cd.comprobar(ruta, [375, 1440], 6.5, modos)]
        res['figuras'] = contar_figuras(inv, res['diagramas'])
    return res


def errores(res) -> list:
    """Todos los errores, como líneas «dónde: qué»."""
    salida = []
    for v in res['vistas']:
        donde = f"{v['vista']} ({v['ancho']} px), {v['modo']}"
        if v['scroll']:
            salida.append(f"{donde}: desplazamiento horizontal, la página mide {v['scroll']} px")
        salida += [f"{donde}: se sale de la pantalla {d['elemento']} ({d['de']}–{d['a']} px)" for d in v['desbordes']]
        salida += [f'{donde}: error de JS: {e}' for e in v['js']]
        salida += [f'{donde}: {e}' for e in v['contraste']]
        if v['vista'] == 'escritorio' and v['modo'] == 'claro' and v.get('portada_lineas', 0) > PORTADA_LINEAS:
            salida.append(f"{donde}: el texto de la portada ocupa {v['portada_lineas']} líneas, más de "
                          f"{PORTADA_LINEAS}: lo demás va en un recuadro introductorio antes de la primera sección")
        salida += [f'restos de sintaxis: {r}' for r in v.get('restos', [])]
        salida += [f'enlace interno a {h}, que no existe' for h in v.get('enlaces', [])]
    for v in res.get('seleccion', []):
        salida += [f"sección seleccionada, {v['modo']}: {e}" for e in v['contraste']]
        salida += [f"sección seleccionada con destello, {v['modo']}: {e}" for e in v['destello']]
    a4 = res['a4']
    if a4:
        salida += [f"A4: se corta por la derecha {d['elemento']} ({d['de']}–{d['a']} px de {A4_ANCHO})" for d in a4['desbordes']]
        salida += [f'A4: se imprime {e}, que no debería' for e in a4['visibles']]
        if a4['portada'] and not a4['portada']['salto']:
            salida.append('A4: la portada no acaba en un salto de página (break-after: page)')
        if a4['portada'] and a4['portada']['alto'] > A4_ALTO:
            salida.append(f"A4: la portada mide {a4['portada']['alto']} px y no cabe sola en la primera página ({A4_ALTO})")
        salida += [f"A4: {e['elemento']} mide {e['alto']} px, más que una página ({A4_ALTO}): se corta" for e in a4['altas']]
        salida += [f'A4: {e} se puede partir entre dos páginas (sin break-inside: avoid)' for e in a4['partibles']]
    for f in (res.get('figuras') or {}).get('sin_comprobar', []):
        salida.append(f"diagramas: no se ha podido comprobar la figura {f['n']} ({f['nombre']}): {f['motivo']}")
    for m in res['diagramas'] or []:
        donde = f"diagramas a {m['ancho']} px, {m['modo']}"
        salida += [f'{donde}: {e}' for e in m['interaccion']]
        for f in m['figuras']:
            salida += [f"{donde}: figura {f['n']}" + (f" ({f['nombre'][:50]})" if f['nombre'] else '') + f': {e}'
                       for e in f['errores']]
    return salida


def informe(res) -> int:
    lista = errores(res)
    print(f"Documento: {res['documento']}")
    vistas = ', '.join(f"{v['vista']} {v['modo']}" for v in res['vistas'])
    print(f'Vistas: {vistas}.')
    a4 = res['a4']
    if a4:
        print(f"A4: {a4['paginas'] or '?'} página(s), en {a4['pdf']}")
    if res['diagramas'] is not None:
        fg = res['figuras']
        tipos = ', '.join(f'{n} {t}' for t, n in fg['tipos'].items())
        print(f"Diagramas: {fg['comprobadas']} de {fg['total']} figura(s) comprobada(s)" + (f' ({tipos})' if tipos else ''))
    vistos = {}
    for e in lista:
        clase = e.split(':', 1)[0]
        vistos[clase] = vistos.get(clase, 0) + 1
        if vistos[clase] <= TOPE:
            print(f'  ✕ {e}')
    for clase, n in vistos.items():
        if n > TOPE:
            print(f'  … y {n - TOPE} más en «{clase}» (todos, con --json)')
    for v in res['vistas']:
        if v['vista'] == 'móvil' and v['modo'] == 'claro' and v.get('portada_lineas', 0) > PORTADA_LINEAS:
            print(f"  · móvil: el texto de la portada ocupa {v['portada_lineas']} líneas (en escritorio, como mucho "
                  f"{PORTADA_LINEAS})")
        for c in v['consola']:
            print(f"  · {v['vista']}, {v['modo']}: consola: {c[:160]}")
    for f in (res.get('figuras') or {}).get('parciales', []):
        print(f"  · diagramas: figura {f['n']} ({f['nombre']}): parte sin comprobar: {f['motivo']}")
    for m in res['diagramas'] or []:
        for a in m['motor']:
            print(f'  · diagramas: {a}')
        for f in m['figuras']:
            for a in f['avisos']:
                print(f"  · diagramas a {m['ancho']} px, {m['modo']}: figura {f['n']}: {a}")
    print('Sin errores.' if not lista else f'{len(lista)} error(es).')
    return 1 if lista else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Comprueba un documento generado: escritorio, móvil, claro y oscuro, A4 y diagramas.')
    ap.add_argument('html', type=Path)
    ap.add_argument('--pdf', type=Path, help='dónde dejar el PDF en A4 (por defecto, en la carpeta temporal)')
    ap.add_argument('--sin-diagramas', action='store_true', help='no pasar la comprobación de los diagramas')
    ap.add_argument('--json', action='store_true', help='salida en JSON')
    a = ap.parse_args(argv)
    if not a.html.is_file():
        print(f'No existe {a.html}', file=sys.stderr)
        return 2
    pdf = a.pdf or Path(tempfile.gettempdir()) / 'sf-comprobar-documento' / (a.html.stem + '.pdf')
    res = comprobar(a.html, pdf, not a.sin_diagramas)
    if a.json:
        res['errores'] = errores(res)
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 1 if res['errores'] else 0
    return informe(res)


if __name__ == '__main__':
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows sin UTF-8: «✕» no la corta
        if hasattr(_flujo, 'reconfigure'):
            _flujo.reconfigure(encoding='utf-8')
    sys.exit(main())
