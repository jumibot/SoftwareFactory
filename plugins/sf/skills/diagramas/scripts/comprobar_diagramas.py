"""Comprueba los diagramas SVG de una página HTML, abierta en un navegador de verdad (skill diagramas).

    python -I -X utf8 comprobar_diagramas.py <página.html> [--anchos 375,1440] [--letra-min 6.5] [--oscuro] [--json] [--capturas carpeta]

En cada ancho, para cada <svg> de una <figure> que se vea:
  - geometría: textos que se pisan, que se salen del dibujo o de su caja, cajas con borde que se pisan, una etiqueta
    (rectángulo sin borde con texto) bajo una caja pintada después, una línea que cruza un texto, y la página o el
    dibujo más anchos que la pantalla;
  - letra: ningún texto por debajo de --letra-min píxeles en pantalla (6,5 por defecto: la etiqueta de 8 de diagram-design
    en la horizontal vista desde 800 px, al 83 %; el propietario manda la letra de la original, no el mínimo de 13);
  - contraste WCAG: 4,5:1 el texto (3:1 si es grande), 3:1 las flechas; los bordes de caja por debajo de 3:1, aviso;
  - accesibilidad: nombre accesible, ningún role="img" con hijos que se pulsan, y nodos pulsables de 24 px o más;
  - interacción (figuras data-diagrama): cada nodo se pulsa en su centro, Intro abre su ficha en el HUD (sin salirse de
    la figura por los lados) y resalta su recorrido, y Escape la cierra y devuelve el foco; con recorrido (replay),
    «Recorrer» abre el primer paso, → pasa al siguiente e ilumina su nodo o su flecha, y Escape sale;
  - las figuras que dibuja el motor de la página (assets/motor.js) al cargar: la que no ha podido dibujar es un error,
    con su motivo (la página no dice nada al lector); lo que el autor puede arreglar en los datos (sin horizontal, la
    croqueta que no cabe), un aviso. Las combinaciones de carpetas, que la página dibuja al abrirlas, aquí se dibujan y se
    miden todas; la interacción se prueba en la página como la abre el lector;
  - esquemas (red, infraestructura y sistemas): en cada estado de plegado (desplegada, todo plegado y cada cosa sola),
    rodeos, paralelas pegadas, etiquetas lejos de su flecha, cajas sobre una frontera y marcos de foco en lo plegado.
Con --oscuro, también con data-theme="dark" en <html> (los temas con «colores-oscuro»). Un documento que abre en la
historia (data-al-abrir="historia", el lector de crear_documentos) se mide después de salir de ella, como el lector que
pasa al documento. Sale con 1 si hay errores. Requiere Playwright (pip install playwright); sin su Chromium, usa el
Chrome o el Edge del equipo.

Los generadores (generar_diagrama.py y documento_a_html.py de crear_documentos) escriben su página con escribir_dibujada:
si tiene figuras que dibuja el navegador, la abre una vez y, si alguna no se puede dibujar (con cualquier combinación de
carpetas), no la deja (decisión 584).
"""
import argparse
import json
import os
import re
import shutil
import sys
import time
import uuid
from html import escape, unescape
from pathlib import Path

# ── Contraste (WCAG 2.x), en Python para poder probarlo sin navegador ──


def lineal(c: float) -> float:
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminancia(rgb) -> float:
    r, g, b = (lineal(x) for x in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b) -> float:
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def componer(arriba, abajo):
    """Pinta un color rgba (alfa 0..1) sobre uno opaco."""
    al = arriba[3] if len(arriba) > 3 else 1.0
    return tuple(arriba[i] * al + abajo[i] * (1 - al) for i in range(3))


def fondo_de(pila, pagina):
    """El color opaco bajo un elemento: la página y, encima, las capas de la pila, en orden de pintado."""
    c = tuple(pagina[:3])
    for capa in pila:
        c = componer(capa, c)
    return c


def coma(x: float, d: int = 2) -> str:
    return f'{x:.{d}f}'.replace('.', ',')


def texto_grande(px: float, peso: int) -> bool:
    return px >= 24 or (px >= 18.66 and peso >= 700)


# ── Lo que se mide en la página ──

MEDIR = r"""
([letraMin]) => {
  const res = {pagina: null, figuras: []};
  const de = document.documentElement;
  if (de.scrollWidth > innerWidth + 1) res.pagina = `la página mide ${de.scrollWidth} px de ancho en una pantalla de ${innerWidth}`;
  const rgba = s => { const m = (s || '').match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const fondoPagina = el => { for (let e = el; e; e = e.parentElement) { const c = rgba(getComputedStyle(e).backgroundColor);
    if (c && c[3] > 0) return c; } return [255, 255, 255, 1]; };
  const opacidad = el => { let o = 1; for (let e = el; e && e.tagName.toLowerCase() !== 'html'; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
  const visible = el => { const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden' && +cs.opacity > 0; };
  const enDefs = el => !!el.closest('defs, marker, symbol, pattern, clipPath, mask');
  // Aquí no se cambia nada de la página: lo medido de cada elemento vale para toda la medida, y se calcula una vez.
  const una = fn => { const hecho = new Map(); return el => { let v = hecho.get(el); if (v === undefined) hecho.set(el, v = fn(el)); return v; }; };
  const caja = una(el => { const r = el.getBoundingClientRect(); return Object.freeze({x: r.left, y: r.top, w: r.width, h: r.height}); });
  // Los puntos de un trazo, cada 2, en la pantalla.
  const puntos = una(el => { const L = el.getTotalLength(), m = el.getScreenCTM(), ps = [];
    for (let s = 0; s <= L; s += 2) { const p = el.getPointAtLength(s); ps.push([m.a * p.x + m.c * p.y + m.e, m.b * p.x + m.d * p.y + m.f]); }
    return ps; });
  const corta = (a, b, m = 0) => Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) > m && Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) > m;
  const dentro = (a, b, t = 1) => a.x >= b.x - t && a.y >= b.y - t && a.x + a.w <= b.x + b.w + t && a.y + a.h <= b.y + b.h + t;
  const escala = el => { const m = el.getScreenCTM(); return m ? Math.hypot(m.a, m.b) : 1; };
  const nombreTexto = t => (t.textContent || '').trim().slice(0, 40);
  const antes = (a, b) => !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);

  document.querySelectorAll('figure svg').forEach((svg, i) => {
    if (svg.getAttribute('aria-hidden') === 'true' || !visible(svg) || svg.getBoundingClientRect().width < 1) return;
    let vivo = true; for (let e = svg; e; e = e.parentElement) if (getComputedStyle(e).display === 'none') vivo = false;
    if (!vivo) return;
    const f = {n: i + 1, nombre: svg.getAttribute('aria-label') || svg.querySelector('title')?.textContent || '', errores: [], avisos: [], textos: [], trazos: []};
    res.figuras.push(f);
    const R = caja(svg), papel = fondoPagina(svg);
    f.papel = papel;
    // una horizontal con scroll lateral (decisión 431) va más ancha que la pantalla: su ancho no es error
    if (!svg.closest('.d-desliza') && (R.x < -0.5 || R.x + R.w > innerWidth + 0.5)) f.errores.push(`el dibujo se sale de la pantalla (${Math.round(R.x)}–${Math.round(R.x + R.w)} px)`);

    // Accesibilidad
    const rol = svg.getAttribute('role');
    if (!(svg.getAttribute('aria-label') || svg.getAttribute('aria-labelledby') || svg.querySelector(':scope > title')))
      f.errores.push('sin nombre accesible: aria-label, aria-labelledby o <title>');
    const pulsables = [...svg.querySelectorAll('[tabindex], a, [role="button"]')].filter(e => e.getAttribute('tabindex') !== '-1');
    if (rol === 'img' && pulsables.length) f.errores.push('role="img" con elementos que se pulsan: el lector de pantalla no los ve');
    pulsables.forEach(e => { const c = caja(e); if (c.w < 24 || c.h < 24) f.errores.push(`«${nombreTexto(e)}» se pulsa en ${Math.round(c.w)}×${Math.round(c.h)} px (mín. 24×24)`); });

    // Visible él y todo lo que lo contiene dentro del svg (un grupo oculto oculta a sus hijos: las notas de otro tamaño).
    const visto = una(e => { for (let x = e; x && x !== svg; x = x.parentElement) if (!visible(x)) return false; return true; });
    // Cada elemento, una vez (decisión 428): ni una caja ni una carpeta dos veces en un mismo dibujo.
    const veces = {};
    svg.querySelectorAll('g[data-nodo]').forEach(g => { if (visto(g)) veces['«' + g.dataset.nodo + '»'] = (veces['«' + g.dataset.nodo + '»'] || 0) + 1; });
    svg.querySelectorAll('.d-zona-g[data-nombre]').forEach(g => { if (visto(g)) veces['la carpeta «' + g.dataset.nombre + '»'] = (veces['la carpeta «' + g.dataset.nombre + '»'] || 0) + 1; });
    Object.entries(veces).filter(([, v]) => v > 1).forEach(([k, v]) => f.errores.push(`${k} se dibuja ${v} veces: cada elemento, una vez`));
    const formas = [...svg.querySelectorAll('rect, circle, ellipse, polygon, path, line, polyline')].filter(e => !enDefs(e) && visto(e));
    const textos = [...svg.querySelectorAll('text')].filter(e => !enDefs(e) && visto(e) && (e.textContent || '').trim());
    const tieneTrazo = e => { const cs = getComputedStyle(e); return cs.stroke !== 'none' && parseFloat(cs.strokeWidth) > 0 && rgba(cs.stroke); };
    const tieneRelleno = e => { const cs = getComputedStyle(e); const c = rgba(cs.fill); return cs.fill !== 'none' && c && c[3] * +cs.fillOpacity > 0; };
    // Una caja de nodo (.d-caja) es una caja aunque no lleve borde (ajuste «Borde: sin borde»): no es una máscara.
    const esCaja = e => tieneTrazo(e) || (e.classList.contains('d-caja') && !e.classList.contains('d-toque'));
    const cajas = formas.filter(e => e.tagName === 'rect' && esCaja(e) && caja(e).w < R.w - 1);
    const mascaras = formas.filter(e => e.tagName === 'rect' && !esCaja(e) && tieneRelleno(e) && caja(e).w < R.w - 1);
    const conectores = formas.filter(e => ['path', 'line', 'polyline'].includes(e.tagName) && tieneTrazo(e) && (e.tagName !== 'path' || getComputedStyle(e).fill === 'none' || e.hasAttribute('marker-end')));

    // Textos: letra, desbordes, solapes, caja
    const T = textos.map(t => ({t, c: caja(t)}));
    T.forEach(({t, c}) => {
      const cs = getComputedStyle(t), px = parseFloat(cs.fontSize) * escala(t);
      if (px < letraMin - 0.05) f.errores.push(`letra de ${px.toFixed(1).replace('.', ',')} px en «${nombreTexto(t)}» (mín. ${letraMin})`);
      if (!dentro(c, R, 0.5)) f.errores.push(`«${nombreTexto(t)}» se sale del dibujo`);
      const centro = {x: c.x + c.w / 2, y: c.y + c.h / 2, w: 0, h: 0};
      const suya = cajas.concat(mascaras).map(e => ({e, b: caja(e)})).filter(o => dentro(centro, o.b, 0)).sort((a, b) => a.b.w * a.b.h - b.b.w * b.b.h)[0];
      if (suya && !dentro(c, suya.b, 1)) f.errores.push(`«${nombreTexto(t)}» se sale de su caja`);
      else if (suya && cajas.includes(suya.e) && !dentro(c, {x: suya.b.x + 4, y: suya.b.y + 2, w: suya.b.w - 8, h: suya.b.h - 4}, 0))
        f.errores.push(`«${nombreTexto(t)}» va pegado al borde de su caja (deja 4 px a los lados)`);
      // Contraste: las formas rellenas pintadas antes que cubren su centro
      const pila = formas.filter(e => antes(e, t) && tieneRelleno(e) && e.tagName !== 'line' && dentro(centro, caja(e), 0))
        .map(e => { const k = rgba(getComputedStyle(e).fill); k[3] *= +getComputedStyle(e).fillOpacity * opacidad(e); return k; });
      const color = rgba(cs.fill); if (color) color[3] *= +cs.fillOpacity * opacidad(t);
      f.textos.push({texto: nombreTexto(t), color, pila, px, peso: parseInt(cs.fontWeight) || 400});
    });
    for (let a = 0; a < T.length; a++) for (let b = a + 1; b < T.length; b++)
      if (corta(T[a].c, T[b].c, 1)) f.errores.push(`«${nombreTexto(T[a].t)}» y «${nombreTexto(T[b].t)}» se pisan`);

    // Cajas que se pisan sin contenerse, y etiquetas bajo una caja pintada después
    const B = cajas.map(e => ({e, c: caja(e)}));
    for (let a = 0; a < B.length; a++) for (let b = a + 1; b < B.length; b++)
      if (corta(B[a].c, B[b].c, 1) && !dentro(B[a].c, B[b].c) && !dentro(B[b].c, B[a].c)) f.errores.push('dos cajas se pisan sin contenerse');
    mascaras.forEach(m => { const mc = caja(m); if (!T.some(o => dentro(o.c, mc, 2))) return;
      B.forEach(o => { if (antes(m, o.e) && corta(mc, o.c, 0.5) && !dentro(mc, o.c)) f.errores.push('una etiqueta queda bajo una caja pintada después'); }); });

    // Líneas que cruzan un texto (salvo si lo tapa una máscara pintada después: eso lo mira la regla de las máscaras)
    const tapados = e => new Set(T.map((o, k) => mascaras.some(mk => antes(e, mk) && dentro(o.c, caja(mk), 2)) ? k : -1).filter(k => k >= 0));
    conectores.forEach(e => {
      let L = 0; try { L = e.getTotalLength(); } catch (_) { return; }
      const m = e.getScreenCTM(); if (!m || !L) return;
      const cs = getComputedStyle(e);
      f.trazos.push({color: rgba(cs.stroke), opacidad: +cs.strokeOpacity * opacidad(e), flecha: e.hasAttribute('marker-end') || e.hasAttribute('data-de')});
      const cruzados = new Set(), tap = tapados(e);
      for (const [x, y] of puntos(e)) {
        T.forEach(({t, c}, k) => { if (tap.has(k)) return; if (x > c.x + 1 && x < c.x + c.w - 1 && y > c.y + 1 && y < c.y + c.h - 1) cruzados.add(k); });
      }
      cruzados.forEach(k => f.errores.push(`una línea cruza «${nombreTexto(T[k].t)}»`));
      // Una máscara de etiqueta pintada después no tapa una línea: entre las dos, 6 o más (regla de diagram-design)
      mascaras.filter(mk => antes(e, mk) && T.some(o => dentro(o.c, caja(mk), 2))).forEach(mk => {
        const b = caja(mk), g = 6 * escala(mk) - 0.5; let tapa = false;
        for (const [x, y] of puntos(e)) if (x > b.x - g && x < b.x + b.w + g && y > b.y - g && y < b.y + b.h + g) { tapa = true; break; }
        if (tapa) f.errores.push(`la máscara de «${nombreTexto(T.find(o => dentro(o.c, b, 2)).t)}» tapa una línea o queda a menos de 6 de ella`);
      });
    });
    // Flechas que no tocan su caja: cada extremo, en el borde (4 hacia la caja, dentro; 4 hacia fuera, fuera), en el
    // origen y en el destino. No en la secuencia: sus mensajes van entre líneas de vida, no entre cajas.
    if (!svg.querySelector('.d-vida')) svg.querySelectorAll('path[data-de][data-a]').forEach(p => {
      let L = 0; try { L = p.getTotalLength(); } catch (_) { return; }
      if (L < 6 || !visto(p)) return;
      const toca = (id, punto, vecino) => {   // vecino: el punto del camino a 3 del extremo; la caja queda al otro lado
        const c = svg.querySelector(`[data-nodo="${CSS.escape(id)}"] .d-caja`);
        if (!c || !c.isPointInFill) return true;
        const dx = punto.x - vecino.x, dy = punto.y - vecino.y, k = Math.hypot(dx, dy) || 1;
        const en = (x, y) => { const q = svg.createSVGPoint(); q.x = x; q.y = y; return c.isPointInFill(q); };
        return en(punto.x + 4 * dx / k, punto.y + 4 * dy / k) && !en(punto.x - 4 * dx / k, punto.y - 4 * dy / k);
      };
      const ini = p.getPointAtLength(0), fin = p.getPointAtLength(L);
      if (p.classList.contains('d-fl-bloque')) {      // la punta, un polígono aparte: el trazo acaba 14 antes
        const v = p.getPointAtLength(Math.max(0, L - 3)), k = Math.hypot(fin.x - v.x, fin.y - v.y) || 1;
        fin.x += 14 * (fin.x - v.x) / k; fin.y += 14 * (fin.y - v.y) / k;
      }
      const de = toca(p.dataset.de, ini, p.getPointAtLength(Math.min(3, L)));
      const a = toca(p.dataset.a, fin, p.getPointAtLength(Math.max(0, L - 3)));
      if (!de || !a) f.errores.push(`la flecha ${p.dataset.de} → ${p.dataset.a} no toca ${!a ? 'su destino' : 'su origen'}`);
    });
    // Una flecha que se sale del dibujo queda cortada: trocitos sueltos sin recorrido. Y la etiqueta de una flecha, junto
    // a ella (a 16 como mucho); la de una salida de una decisión, cerca de la decisión, no en medio de una vuelta larga.
    svg.querySelectorAll('path[data-de][data-a]').forEach(p => {
      if (!visto(p)) return;
      const c = caja(p);
      if (c.w + c.h > 0 && !dentro(c, R, 1)) f.errores.push(`la flecha ${p.dataset.de} → ${p.dataset.a} se sale del dibujo: queda cortada`);
    });
    if (!svg.querySelector('.d-vida')) svg.querySelectorAll('g.d-et[data-de][data-a]').forEach(g => {
      if (!visto(g)) return;
      const ps = [...svg.querySelectorAll(`path[data-de="${CSS.escape(g.dataset.de)}"][data-a="${CSS.escape(g.dataset.a)}"]`)], p = ps[0];
      const t = g.querySelector('text'), mk = g.querySelector('rect');
      if (!p || !t || !mk || !visto(p)) return;
      let L = 0; try { L = p.getTotalLength(); } catch (_) { return; }
      const m = p.getScreenCTM(), b = caja(mk), k = escala(mk);
      if (!m || !L) return;
      let mejor = Infinity, en = 0;
      // dos flechas entre las mismas cajas: la etiqueta, junto a una de ellas
      for (const p of ps) for (let s = 0, L = p.getTotalLength(); s <= L; s += 2) {
        const q = p.getPointAtLength(s), x = m.a * q.x + m.c * q.y + m.e, y = m.b * q.x + m.d * q.y + m.f;
        const d = Math.hypot(Math.max(b.x - x, 0, x - b.x - b.w), Math.max(b.y - y, 0, y - b.y - b.h));
        if (d < mejor) { mejor = d; en = s; }
      }
      // la de una entrada o una salida de fuera (451) puede ir junto a su bolita, al final de su flecha corta
      const fu = svg.querySelector(`[data-fuera="${CSS.escape(g.dataset.de)}"], [data-fuera="${CSS.escape(g.dataset.a)}"]`);
      if (fu) {
        const cf = caja(fu.querySelector('circle.d-bola, .d-icono-persona') || fu);
        mejor = Math.min(mejor, Math.hypot(Math.max(cf.x - b.x - b.w, 0, b.x - cf.x - cf.w), Math.max(cf.y - b.y - b.h, 0, b.y - cf.y - cf.h)));
      }
      if (mejor > 16 * k) f.errores.push(`la etiqueta «${nombreTexto(t)}» queda a ${Math.round(mejor / k)} de su flecha (${g.dataset.de} → ${g.dataset.a}): junto a ella`);
      else if (svg.querySelector(`[data-nodo="${CSS.escape(g.dataset.de)}"].dec`) && L > 240 && en > Math.max(120, L / 3))
        f.avisos.push(`la etiqueta «${nombreTexto(t)}» queda lejos de la decisión de la que sale (${g.dataset.de}): cerca de ella`);
    });
    // Una caja lejos de la única con la que se une: otra caja en medio de las dos (en una columna, una rama que cuelga
    // de un paso del medio acaba al fondo y parece el final). Aviso: puede que una columna más se lea mejor.
    if (!svg.querySelector('.d-vida')) {
      const nodo = {}, vec = {};
      svg.querySelectorAll('[data-nodo]').forEach(g => { const c = g.querySelector('.d-caja'); if (c && visto(c) && caja(c).w) nodo[g.dataset.nodo] = {c: caja(c), nombre: g.querySelector('.d-nn, .d-cl')?.textContent || g.dataset.nodo}; });
      svg.querySelectorAll('path[data-de][data-a]').forEach(p => {
        const a = p.dataset.de, b = p.dataset.a;
        if (!visto(p) || a === b || !nodo[a] || !nodo[b]) return;
        (vec[a] = vec[a] || new Set()).add(b); (vec[b] = vec[b] || new Set()).add(a);
      });
      Object.entries(vec).filter(([, vs]) => vs.size === 1).forEach(([n, vs]) => {
        const v = [...vs][0], A = nodo[n].c, B = nodo[v].c;
        const cx = r => r.x + r.w / 2, cy = r => r.y + r.h / 2;
        const medio = Object.entries(nodo).filter(([k, o]) => k !== n && k !== v && [...Array(41).keys()].some(i => {
          const x = cx(A) + (cx(B) - cx(A)) * i / 40, y = cy(A) + (cy(B) - cy(A)) * i / 40;
          return x > o.c.x + 2 && x < o.c.x + o.c.w - 2 && y > o.c.y + 2 && y < o.c.y + o.c.h - 2;
        }));
        if (medio.length) f.avisos.push(`«${nodo[n].nombre}» queda lejos de «${nodo[v].nombre}», la única con que se une (en medio, «${medio.map(([, o]) => o.nombre).join('», «')}»): la colocación es de la skill, que no la acerca`);
      });
      // Cada caja, cerca de las que se une (decisión 453): una flecha que salta dos cajas o más que no son suyas (ni se
      // unen con ninguna de sus dos puntas), aviso. Las vueltas atrás no cuentan.
      const vistas_ = new Set();
      svg.querySelectorAll('path[data-de][data-a]').forEach(p => {
        const a = p.dataset.de, b = p.dataset.a, k = a + '>' + b;
        if (!visto(p) || a === b || !nodo[a] || !nodo[b] || vistas_.has(k) || p.classList.contains('vuelta')) return;
        vistas_.add(k);
        const A = nodo[a].c, B = nodo[b].c, cx = r => r.x + r.w / 2, cy = r => r.y + r.h / 2;
        const ajenas = Object.entries(nodo).filter(([n, o]) => n !== a && n !== b && !(vec[n] && (vec[n].has(a) || vec[n].has(b)))
          && [...Array(41).keys()].some(i => { const x = cx(A) + (cx(B) - cx(A)) * i / 40, y = cy(A) + (cy(B) - cy(A)) * i / 40;
            return x > o.c.x + 2 && x < o.c.x + o.c.w - 2 && y > o.c.y + 2 && y < o.c.y + o.c.h - 2; }));
        if (ajenas.length >= 2) f.avisos.push(`la flecha de «${nodo[a].nombre}» a «${nodo[b].nombre}» salta ${ajenas.length} cajas que no son suyas («${ajenas.map(([, o]) => o.nombre).join('», «')}»): cada caja, cerca de las que se une`);
      });
      // Un flujo lineal va recto si cabe: una cadena de tres pasos o más dentro de una zona (cada uno, una entrada y una
      // salida dentro de ella) que no va en una fila ni en una columna, con sitio en la zona para ir recta.
      const zr = [...svg.querySelectorAll('rect.d-zona')].filter(visto).map(caja);
      const zde = {};
      Object.entries(nodo).forEach(([k, o]) => { const x = o.c.x + o.c.w / 2, y = o.c.y + o.c.h / 2;
        const d = zr.filter(z => z.x <= x && x <= z.x + z.w && z.y <= y && y <= z.y + z.h); zde[k] = d.sort((p, q) => p.w * p.h - q.w * q.h)[0]; });
      const ar = [];
      svg.querySelectorAll('path[data-de][data-a]').forEach(p => { const a = p.dataset.de, b = p.dataset.a;
        const sub = k => svg.querySelector(`[data-nodo="${CSS.escape(k)}"]`).dataset.sub;
        if (visto(p) && a !== b && nodo[a] && nodo[b] && zde[a] && zde[a] === zde[b] && sub(a) === sub(b) && !p.classList.contains('d-vuelta')) ar.push([a, b]); });
      const sal = n => ar.filter(([a]) => a === n).map(([, b]) => b), ent = n => ar.filter(([, b]) => b === n).map(([a]) => a);
      const lineal = n => sal(n).length <= 1 && ent(n).length <= 1;
      Object.keys(nodo).forEach(n => {
        if (!lineal(n) || (ent(n).length && lineal(ent(n)[0]) && sal(ent(n)[0]).length === 1)) return;
        const cad = [n];
        while (sal(cad[cad.length - 1]).length === 1 && !cad.includes(sal(cad[cad.length - 1])[0]) && lineal(sal(cad[cad.length - 1])[0])) cad.push(sal(cad[cad.length - 1])[0]);
        if (cad.length < 3) return;
        const cs = cad.map(k => nodo[k].c), cx = c => c.x + c.w / 2, cy = c => c.y + c.h / 2;
        if (cs.every(c => Math.abs(cy(c) - cy(cs[0])) < 2) || cs.every(c => Math.abs(cx(c) - cx(cs[0])) < 2)) return;
        const z = zde[n], suma = k => cs.reduce((t, c) => t + c[k], 0) + 24 * (cs.length - 1);
        if (suma('w') <= z.w - 16 || suma('h') <= z.h - 40)
          f.avisos.push(`el flujo «${cad.map(k => nodo[k].nombre).join(' → ')}» hace requiebros y cabe recto en su zona: en una fila o una columna`);
      });
    }
    // Cada zona, una sola carpeta: su nombre, una vez por dibujo (partida en dos, el lector la toma por dos sitios).
    const zonasN = {};
    svg.querySelectorAll('.d-zona-n').forEach(t => { const k = t.textContent.trim(); zonasN[k] = (zonasN[k] || 0) + 1; });
    Object.entries(zonasN).forEach(([k, n]) => { if (n > 1) f.errores.push(`la zona «${k}» se pinta en ${n} carpetas: una sola`); });
    // Un tramo de flecha que corre junto al borde de una caja o de una carpeta, a menos de 6, se confunde con él: con
    // aire (encargo del propietario, caso 475 por actor). Se mira en unidades del dibujo, los tramos rectos de 12 o más.
    {
      const ctm = svg.getScreenCTM(); const k = ctm ? Math.hypot(ctm.a, ctm.b) : 1;
      const bordes = [...svg.querySelectorAll('.d-nodo .d-caja:not(.d-toque), .d-nodo rect.d-caja, rect.d-zona, path.d-carpeta-dentro')]
        .filter(visto).map(e => { const c = caja(e), carpeta = e.matches('rect.d-zona, path.d-carpeta-dentro') || /^_b/.test(e.closest('[data-nodo]')?.dataset.nodo || '');
          // (de una carpeta, su borde de arriba es el de su cuerpo, bajo la franja de su pestaña)
          return {x: c.x / k, y: c.y / k + (carpeta ? 22 : 0), r: (c.x + c.w) / k, b: (c.y + c.h) / k,
          nombre: e.closest('[data-nodo]') ? `«${e.closest('[data-nodo]').querySelector('text')?.textContent.trim() || ''}»` : 'una carpeta',
          // de una carpeta (abierta o cerrada), 12 de aire o más: el generador deja 16 (483); de una caja, 6
          aire: carpeta ? 12 : 6}; });
      const pegados = new Set();
      svg.querySelectorAll('path.d-fl[data-de]').forEach(e => {
        if (!visto(e)) return;
        const pts = (e.getAttribute('d').match(/-?[\d.]+,-?[\d.]+/g) || []).map(t => t.split(',').map(Number));
        const m = e.getScreenCTM(); if (!m) return;
        const ab = pts.map(([x, y]) => [(m.a * x + m.c * y + m.e) / k, (m.b * x + m.d * y + m.f) / k]);
        for (let i = 0; i + 1 < ab.length; i++) {
          const [p, q] = [ab[i], ab[i + 1]], vert = Math.abs(p[0] - q[0]) < 0.5, hor = Math.abs(p[1] - q[1]) < 0.5;
          if (!vert && !hor) continue;
          const a0 = vert ? Math.min(p[1], q[1]) : Math.min(p[0], q[0]), a1 = vert ? Math.max(p[1], q[1]) : Math.max(p[0], q[0]);
          if (a1 - a0 < 12) continue;
          const c = vert ? p[0] : p[1];
          bordes.forEach(b => {
            const lados = vert ? [b.x, b.r] : [b.y, b.b], [e0, e1] = vert ? [b.y, b.b] : [b.x, b.r];
            if (Math.min(a1, e1) - Math.max(a0, e0) < 12) return;
            if (lados.some(l => Math.abs(c - l) > 0.75 && Math.abs(c - l) < b.aire))
              pegados.add(`la flecha ${e.dataset.de} → ${e.dataset.a} corre pegada al borde de ${b.nombre}: con más aire`);
          });
        }
      });
      pegados.forEach(t => f.avisos.push(t));
    }
    // Desequilibrio: con bloques cerrados, cada fila (lo que se solapa en altura: carpetas de zona y nodos sueltos) que
    // lleva uno debe repartirse respecto a la figura; su centro de masas lejos del centro, con sitio para centrarla, avisa.
    if (svg.querySelector('[data-nodo^="_b"]')) {
      const zs = [...svg.querySelectorAll('.d-carpeta-zona')].map(e => ({b: e.getBBox(), bloque: false}));
      const dentroZ = b => zs.some(z => b.x >= z.b.x - 1 && b.x + b.width <= z.b.x + z.b.width + 1 && b.y >= z.b.y - 1 && b.y + b.height <= z.b.y + z.b.height + 1);
      const us = zs.concat([...svg.querySelectorAll('[data-nodo] > .d-caja')].map(e => ({b: e.getBBox(), id: e.parentNode.dataset.nodo, bloque: e.parentNode.dataset.nodo.startsWith('_b')}))
        .filter(u => !dentroZ(u.b)));
      // un bloque solo en su fila, encima o debajo del paso o el bloque con que se une, ya está en su sitio
      const enSuSitio = u => [...svg.querySelectorAll(`path[data-de="${u.id}"], path[data-a="${u.id}"]`)].some(p => {
        const o = svg.querySelector(`[data-nodo="${CSS.escape(p.dataset.de === u.id ? p.dataset.a : p.dataset.de)}"] > .d-caja`);
        if (!o) return false;
        const b = o.getBBox();
        return Math.abs(b.x + b.width / 2 - (u.b.x + u.b.width / 2)) < 8;
      });
      if (us.length > 1) {
        const F0 = Math.min(...us.map(u => u.b.x)), F1 = Math.max(...us.map(u => u.b.x + u.b.width)), Fc = (F0 + F1) / 2;
        const filas = [];
        us.slice().sort((a, b) => a.b.y - b.b.y).forEach(u => {
          const fl = filas.find(r => u.b.y < r.y1 - 4 && u.b.y + u.b.height > r.y0 + 4);
          if (fl) { fl.us.push(u); fl.y1 = Math.max(fl.y1, u.b.y + u.b.height); } else filas.push({us: [u], y0: u.b.y, y1: u.b.y + u.b.height});
        });
        filas.filter(r => r.us.some(u => u.bloque) && !(r.us.length === 1 && enSuSitio(r.us[0]))).forEach(r => {
          const a = r.us.reduce((t, u) => t + u.b.width * u.b.height, 0);
          const c = r.us.reduce((t, u) => t + (u.b.x + u.b.width / 2) * u.b.width * u.b.height, 0) / a;
          const r0 = Math.min(...r.us.map(u => u.b.x)), r1 = Math.max(...r.us.map(u => u.b.x + u.b.width));
          if (Math.abs(c - Fc) > 0.12 * (F1 - F0) && (F1 - F0) - (r1 - r0) > 24)
            f.avisos.push(`desequilibrio: la fila de «${r.us.filter(u => u.bloque).length} bloque(s)» carga ${c < Fc ? 'a la izquierda' : 'a la derecha'} con sitio para repartirse: centrada o cada uno bajo el paso con que se une`);
        });
      }
    }
    // Lo de fuera (447): cada bolita (o, si es una persona, su icono en lugar de la bolita: 450), sin caja, con su
    // flecha, que sale de ella o llega a ella.
    svg.querySelectorAll('[data-fuera]').forEach(g => {
      const id = g.dataset.fuera, c = g.querySelector('circle.d-bola'), ic = g.querySelector('.d-icono-persona');
      if (c && ic) { f.errores.push(`el punto de fuera «${id}» lleva icono y bolita: el icono de la persona sustituye a la bolita`); return; }
      if (!(c || ic) || g.querySelector('rect')) { f.errores.push(`el punto de fuera «${id}» no es una bolita (o un icono de persona) sin caja`); return; }
      const bb = (c || ic).getBBox(), cx = bb.x + bb.width / 2, cy = bb.y + bb.height / 2, r = Math.max(bb.width, bb.height) / 2;
      const toca = [...svg.querySelectorAll(`path.d-fl[data-de="${id}"], path.d-fl[data-a="${id}"]`)].some(p => {
        const n = p.getTotalLength(), q = p.dataset.de === id ? p.getPointAtLength(0) : p.getPointAtLength(n);
        return Math.hypot(q.x - cx, q.y - cy) <= r + 5;
      });
      // (en la secuencia en vertical, cada mensaje es una fila: la suya, «actor → quien», con la bolita al final: 455)
      const fila = svg.querySelector(`.d-paso[data-de="${id}"], .d-paso[data-a="${id}"]`);
      if (!toca && !fila) f.errores.push(`el punto de fuera «${id}» no tiene su flecha: de la bolita a su caja (o de su caja a ella)`);
    });
    // Centrado: con carpetas, la vista cerrada, centrada; las demás conservan su sitio (abrir una carpeta no mueve las
    // de antes: 483). Márgenes izquierdo y derecho muy distintos, o un hueco grande arriba, es un dibujo descentrado.
    if (svg.closest('.d-vista') && !svg.classList.contains('d-notas-svg')) {
      const vb = svg.viewBox.baseVal, b = svg.getBBox();
      if (vb && vb.width && b.width) {
        const izq = b.x - vb.x, der = vb.x + vb.width - (b.x + b.width), arr = b.y - vb.y;
        if (svg.closest('.d-vista').dataset.vista === 'cerrado' && Math.abs(izq - der) > Math.max(24, 0.06 * vb.width))
          f.errores.push(`descentrado: ${Math.round(izq)} a la izquierda y ${Math.round(der)} a la derecha del dibujo (de ${Math.round(vb.width)}): centrado en su espacio`);
        if (arr > 40) f.errores.push(`hueco de ${Math.round(arr)} arriba del dibujo: ajustado a lo que dibuja`);
      }
    }
    cajas.forEach(e => { const cs = getComputedStyle(e); f.trazos.push({color: rgba(cs.stroke), opacidad: +cs.strokeOpacity * opacidad(e), flecha: false}); });
  });
  return res;
}
"""

INTERACCION = r"""
async () => {
  const errores = [];
  const espera = () => new Promise(r => setTimeout(r, 30));
  for (const fig of document.querySelectorAll('[data-diagrama]')) {
    const panel = fig.closest('[role=tabpanel][hidden]');            // otra vista de un esquema: su pestaña
    if (panel) document.querySelector(`[aria-controls="${panel.id}"]`).click();
    // En un documento, la figura puede estar en una sección plegada: se abre (y las que la contienen) antes de probarla.
    for (let d = fig.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) d.open = true;
    await espera(); await espera();
    // Carpetas (por niveles): empiezan como dice la figura; cerradas, pulsar una la abre en su sitio, su nombre la cierra y «Abrir todas»
    // abre el dibujo entero.
    const vistas = fig.querySelectorAll(':scope > .d-vista');
    if (vistas.length) {
      const vis = () => [...new Set([...vistas].filter(d => !d.hidden).map(d => d.dataset.vista))].join(' ');   // (dos juegos, con chips)
      const ini = fig.dataset.vistaInicial || 'cerrado';
      if (vis() !== ini) errores.push(`la figura no empieza con «${ini}» (se ve «${vis()}»)`);
      if (ini !== 'cerrado') { fig.querySelector('.d-bloques-b[data-ver="cerrado"]').click(); await espera(); }
      const b = [...fig.querySelectorAll('[data-nodo^="_b"]')].find(n => n.getBoundingClientRect().width > 0);
      if (!b) errores.push('carpetas cerradas sin una que se pulse');
      else {
        b.dispatchEvent(new MouseEvent('click', {bubbles: true})); await espera();
        const k = +fig.dataset.carpetas === 1 ? 'todo' : 'b' + b.dataset.nodo.slice(2);
        if (vis() !== k) errores.push(`pulsar «${b.dataset.nodo}» no abre su carpeta (se ve «${vis()}»)`);
        // y no queda a la vista nada de la vista anterior (ni un contorno de caja detrás de la nueva)
        await espera(); await espera();
        const pintadas = [...vistas].filter(d => { const r = d.getBoundingClientRect(), cs = getComputedStyle(d);
          return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && +cs.opacity > 0; }).map(d => d.dataset.vista);
        const otras = [...new Set(pintadas)].filter(v => v !== k);
        if (otras.length) errores.push(`al abrir «${b.dataset.nodo}» se sigue viendo la vista «${otras.join(' ')}» detrás de la nueva`);
        const g = [...fig.querySelectorAll(`.d-vista[data-vista="${k}"] .d-zona-g`)].find(n => n.getBoundingClientRect().width > 0);
        if (!g) errores.push(`la carpeta abierta «${k}» no tiene un nombre que la cierre`);
        else { g.dispatchEvent(new MouseEvent('click', {bubbles: true})); await espera();
          if (vis() !== 'cerrado') errores.push(`el nombre de la carpeta abierta no la vuelve a cerrar (se ve «${vis()}»)`); }
      }
      const todo = fig.querySelector('.d-bloques-b[data-ver="todo"]');
      const hayTodo = [...vistas].some(d => d.dataset.vista === 'todo');
      if (!todo || !hayTodo) errores.push('carpetas sin «Abrir todas» o sin el dibujo entero');
      else { todo.click(); await espera(); if (vis() !== 'todo') errores.push('«Abrir todas» no abre el dibujo entero'); }
    }
    const nodo = [...fig.querySelectorAll('[data-nodo][tabindex]')].find(n => n.getBoundingClientRect().width > 0 && !n.dataset.nodo.startsWith('_b'));
    for (const n of fig.querySelectorAll('[data-nodo][tabindex]')) { if (!n.getBoundingClientRect().width) continue;
      n.scrollIntoView({block: 'center', behavior: 'instant'});
      // Se espera a que la página asiente: el título fijo de la sección se recoloca en el fotograma siguiente al desplazamiento
      // y, a medias, puede tapar el nodo (no es un fallo de la figura).
      await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      const r = n.getBoundingClientRect();
      const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
      if (!e || !n.contains(e)) errores.push(`«${n.dataset.nodo}» no se pulsa en su centro (falta .d-caja o pointer-events)`); }
    const hud = fig.querySelector('.d-hud');
    if (!nodo) { if (fig.querySelector('[data-ficha]:not([data-ficha^="_b"])')) errores.push('figura con fichas y sin nodos que se pulsen'); continue; }
    nodo.focus();
    nodo.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true}));
    await espera();
    // La ficha sale en el HUD, en cualquier ancho; en una figura estrecha, sin salirse de ella por los lados.
    const abierta = () => hud && !hud.hidden;
    if (!abierta()) errores.push(`Intro en «${nodo.dataset.nodo}» no abre su ficha en el HUD`);
    else { const f = fig.getBoundingClientRect(), h = hud.getBoundingClientRect();
      if (h.left < f.left - 1 || h.right > f.right + 1) errores.push('el HUD se sale de la figura por un lado'); }
    if (!fig.classList.contains('d-resaltando')) errores.push(`«${nodo.dataset.nodo}» no resalta su recorrido`);
    nodo.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
    await espera();
    if (abierta()) errores.push('Escape no cierra la ficha');
    if (document.activeElement !== nodo) errores.push('al cerrar la ficha, el foco no vuelve al nodo');
    // Recorrer (replay): el botón abre el primer paso en el HUD, → pasa al siguiente y Escape sale.
    const rec = fig.querySelector('.d-rec:not(.d-bloques-b):not(.d-nuevo-b)'), n = fig.querySelectorAll('.d-pasos > div').length;
    if (n && !rec) errores.push('figura con recorrido y sin el botón «Recorrer»');
    if (rec) {
      const r = rec.getBoundingClientRect();
      if (r.width < 24 || r.height < 24) errores.push(`el botón «Recorrer» mide ${Math.round(r.width)}×${Math.round(r.height)} px (mín. 24×24)`);
      rec.click(); await espera();
      const num = () => (hud.querySelector('.d-paso-n') || {}).textContent || '';
      if (!abierta() || !num().startsWith('Paso 1 de')) errores.push('«Recorrer» no abre el primer paso en el HUD');
      document.activeElement.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true}));
      await espera();
      if (n > 1 && !num().startsWith('Paso 2 de')) errores.push('→ no pasa al paso siguiente del recorrido');
      const on = fig.querySelectorAll('.d-on').length;
      if (!on) errores.push('el paso del recorrido no ilumina su nodo ni su flecha');
      document.activeElement.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
      await espera();
      if (abierta() || fig.classList.contains('d-recorriendo')) errores.push('Escape no sale del recorrido');
    }
  }
  return errores;
}
"""


# Salir de la historia completa (lector.js): con data-al-abrir="historia", el documento queda oculto debajo de la capa
# hasta que el lector sale de ella; se sale con Escape, como el lector, y si no, se quita la capa.
SALIR_HISTORIA = """() => {
  if (document.querySelector('.lector-capa')) document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
  document.querySelectorAll('.lector-capa').forEach(c => c.remove());
  document.documentElement.classList.remove('lector-abierto', 'historia-primero');
}"""


# Los puntos clave (decisión 385): cada nodo, zona o flecha de los que dice dónde se ve tiene que estar en el dibujo y
# verse; si solo se ve al abrir un bloque, se avisa. El glosario no se comprueba: inspira, no obliga (decisión 426).
PUNTOS = r"""
() => {
  const out = [];
  const visto = e => { if (!e.getClientRects().length) return false; const r = e.getBoundingClientRect(); return r.width > 0 || r.height > 0; };
  document.querySelectorAll('figure.d-gen[data-puntos-clave]').forEach((fig, i) => {
    const f = {n: i + 1, nombre: 'puntos clave · ' + (fig.querySelector('.d-titulo')?.textContent.trim() || ''), errores: [], avisos: []};
    const inicial = fig.querySelector('.d-vista[data-vista="cerrado"]');
    // con carpetas, en sus vistas: cerradas, cada una abierta en su sitio y todas abiertas (las de varias, de más)
    const vistas = [...fig.querySelectorAll(':scope > .d-vista')].filter(d => /^(cerrado|todo|b\d+)$/.test(d.dataset.vista));
    const antes = vistas.map(d => d.hidden);
    const svgsDe = () => [...fig.querySelectorAll('svg')].filter(visto);
    const enVistas = fn => {
      if (!vistas.length) return fn(svgsDe());
      const out = [];
      vistas.forEach(v => { vistas.forEach(d => { d.hidden = d !== v; }); out.push(...fn(svgsDe())); });
      vistas.forEach((d, k) => { d.hidden = antes[k]; });
      return [...new Set(out)];
    };
    const bloqueDe = JSON.parse(fig.dataset.bloqueDe || '{}');
    const busca = (sel, en) => en.filter(s => [...s.querySelectorAll(sel)].some(visto));
    const zona = (n, en) => en.filter(s => [...s.querySelectorAll('text')].some(t => visto(t) && t.textContent.trim().toLowerCase() === n.toLowerCase()));
    // una flecha entre dos bloques se ve aunque uno esté cerrado: la que va de él (o de su bloque) a él (o a su bloque)
    const flecha = (a, b) => [a, bloqueDe[a]].filter(Boolean).flatMap(x => [b, bloqueDe[b]].filter(Boolean)
      .map(y => `path.d-fl[data-de="${x}"][data-a="${y}"]`)).join(', ');
    for (const p of JSON.parse(fig.dataset.puntosClave)) {
      const cosas = [...p.nodos.map(n => [`«${n}»`, en => busca(`[data-nodo="${n}"] .d-caja`, en)]),
                     ...p.zonas.map(n => [`la zona «${n}»`, en => zona(n, en)]),
                     ...p.flechas.map(([a, b]) => [`«${a} > ${b}»`, en => busca(flecha(a, b), en)])];
      for (const [que, donde] of cosas) {
        const hay = enVistas(donde);
        if (!hay.length) f.errores.push(`el punto clave «${p.texto}» no se ve: ${que} no está en el dibujo`);
        // con las carpetas cerradas al empezar, se ve su carpeta: cuenta como visible
        else if (inicial && !inicial.querySelector('.d-nodo.bloque') && !hay.some(s => inicial.contains(s)))
          f.avisos.push(`el punto clave «${p.texto}»: ${que} solo se ve al abrir su carpeta`);
      }
    }
    if (f.errores.length || f.avisos.length) out.push(f);
  });
  return out;
}
"""


# Esquemas (red, infraestructura y sistemas; tarea 550): cinco detectores del dibujo del motor, en cada estado de
# plegado: desplegada, todo plegado y cada cosa plegable sola. Rodeos (más de 40 sobre lo mínimo), paralelas pegadas (a
# menos de 8 en más de 16, salvo un tronco común desde el mismo punto), etiquetas lejos de su flecha (más de 14), cajas
# sobre una frontera de red y marcos de foco en lo plegado o en los rótulos (el foco va en color y subrayado).
ESQUEMAS = r"""
() => {
  const out = [];
  const largo = p => { let l = 0; for (let i = 0; i < p.length - 1; i++) l += Math.abs(p[i+1][0]-p[i][0]) + Math.abs(p[i+1][1]-p[i][1]); return l; };
  const segs = p => { const s = []; for (let i = 0; i < p.length - 1; i++) s.push([p[i], p[i+1]]); return s; };
  const dist = (m, a, b) => {
    const x0 = Math.min(a[0], b[0]), x1 = Math.max(a[0], b[0]), y0 = Math.min(a[1], b[1]), y1 = Math.max(a[1], b[1]);
    return Math.hypot(Math.max(0, x0 - (m.x + m.w), m.x - x1), Math.max(0, y0 - (m.y + m.h), m.y - y1));
  };
  // Por niveles (tarea 576): nada pisa nada. Cada flecha, con un solo carril, puede apartarse para no cruzar a otra.
  function niveles(G, err) {
    const corta = (a, b, r) => Math.max(a[0], b[0]) > r.x && Math.min(a[0], b[0]) < r.x + r.w && Math.max(a[1], b[1]) > r.y && Math.min(a[1], b[1]) < r.y + r.h;
    const pisa = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
    G.flechas.forEach(f => {
      const p = f.pts, u = p[p.length - 1];
      if (largo(p) > Math.abs(u[0] - p[0][0]) + Math.abs(u[1] - p[0][1]) + 360) err(`rodeo en ${f.de} → ${f.a}: ${Math.round(largo(p))}`);
      G.cajas.forEach(c => { if (c.id !== f.de && c.id !== f.a && c.cuerpos.some(r => segs(p).some(([a, b]) => corta(a, b, r)))) err(`${f.de} → ${f.a} pasa por encima de «${c.id}»`); });
      G.etiquetas.forEach(e => { if (segs(p).some(([a, b]) => corta(a, b, e.m))) err(`${f.de} → ${f.a} pisa la etiqueta «${e.t}»`); });
    });
    G.etiquetas.forEach((e, i) => {
      G.cajas.forEach(c => { if (c.cuerpos.some(r => pisa(r, e.m))) err(`la etiqueta «${e.t}» pisa «${c.id}»`); });
      G.etiquetas.slice(i + 1).forEach(o => { if (pisa(e.m, o.m)) err(`las etiquetas «${e.t}» y «${o.t}» se pisan`); });
    });
    Object.keys(G.rotulos).forEach(id => { if (G.rotulos[id].pisado) err(`una flecha pisa el rótulo de «${id}»`); });
  }
  function revisar(G, err) {
    if (G.niveles) niveles(G, err);
    else G.flechas.forEach(f => {
      const p = f.pts, u = p[p.length-1];
      let min = Math.abs(u[0]-p[0][0]) + Math.abs(u[1]-p[0][1]);
      // la que va por fuera de los contenedores (decisión 591): lo mínimo, hasta 20 más allá de su borde y volver
      const y0 = Math.min(p[0][1], u[1]), y1 = Math.max(p[0][1], u[1]), zs = G.cajas.filter(c => c.tipo === 'zona' && !c.plegada && c.r.y < y1 && c.r.y + c.r.h > y0);
      const lado = p.length === 4 && p[0][1] === p[1][1] && (p[1][0] - p[0][0]) * (p[2][0] - p[3][0]) > 0;
      // la que rodea por un lado lo que hay entre las dos: sus tramos rectos junto a las cajas (20 al salir y 32 al llegar) no son rodeo
      if (lado) min = Math.max(min, y1 - y0 + 52);
      // ni rodear, por su lado más corto, la caja que está justo en medio
      const recto = min, medio = G.cajas.filter(c => c.id !== f.de && c.id !== f.a && (c.tipo !== 'zona' || c.plegada) && c.r.y >= y0 && c.r.y + c.r.h <= y1
        && Math.min(p[0][0], u[0]) > c.r.x - 8 && Math.max(p[0][0], u[0]) < c.r.x + c.r.w + 8);
      medio.forEach(c => { min = Math.max(min, recto + 2 * Math.min(Math.min(p[0][0], u[0]) - c.r.x + 8, c.r.x + c.r.w - Math.max(p[0][0], u[0]) + (c.plegada ? 23 : 8))); });
      if (zs.length && p.length === 4) {
        const i = Math.min(...zs.map(c => c.r.x)) - 20, d = Math.max(...zs.map(c => c.r.x + c.r.w)) + 20;
        if (p[1][0] <= i + 0.5) min = p[0][0] + u[0] - 2 * i + y1 - y0;
        else if (p[1][0] >= d - 0.5) min = 2 * d - p[0][0] - u[0] + y1 - y0;
      }
      if (largo(p) > min + 40) err(`rodeo en ${f.de} → ${f.a}: ${Math.round(largo(p))} frente a ${Math.round(min)}`);
    });
    for (let i = 0; i < G.flechas.length; i++) for (let j = i + 1; j < G.flechas.length; j++) {
      const P = G.flechas[i].pts, Q = G.flechas[j].pts;
      segs(P).forEach(([a, b]) => segs(Q).forEach(([c, d]) => {
        const va = a[0] === b[0], vc = c[0] === d[0];
        if (va !== vc) return;
        const k = va ? 0 : 1, o = 1 - k, sep = Math.abs(a[k] - c[k]);
        const sol = Math.min(Math.max(a[o], b[o]), Math.max(c[o], d[o])) - Math.max(Math.min(a[o], b[o]), Math.min(c[o], d[o]));
        const tronco = sep < 0.5 && P[0][0] === Q[0][0] && P[0][1] === Q[0][1];
        if (!tronco && sep < 8 && sol > 16) err(`paralelas pegadas (${Math.round(sep)} px en ${Math.round(sol)} px): ${G.flechas[i].de} → ${G.flechas[i].a} y ${G.flechas[j].de} → ${G.flechas[j].a}`);
      }));
    }
    // la que entra y la que sale de una caja, nunca por el mismo punto; un cable, sin punta, no entra ni sale (570)
    G.flechas.forEach(f => G.flechas.forEach(g => {
      const a = f.pts[f.pts.length - 1], b = g.pts[0];
      if (f !== g && f.punta && g.punta && f.a === g.de && Math.hypot(a[0] - b[0], a[1] - b[1]) < 4) err(`ancla compartida en «${f.a}»: entra ${f.de} → ${f.a} y sale ${g.de} → ${g.a}`);
    }));
    // el botón «+» de lo plegado es parte de la pieza: ninguna flecha lo toca (570)
    G.cajas.filter(c => c.plegada).forEach(c => {
      const m = { x: c.r.x + c.r.w + 8, y: c.r.y + c.r.h - 6, w: 0, h: 0 };
      G.flechas.forEach(f => { if (segs(f.pts).some(([a, b]) => dist(m, a, b) < 7)) err(`${f.de} → ${f.a} toca el «+» de «${c.id}»`); });
    });
    G.etiquetas.forEach(e => {
      const d = Math.min(...segs(e.pts).map(([a, b]) => dist(e.m, a, b)));
      if (d > 14) err(`etiqueta lejos de su flecha: «${e.t}», a ${Math.round(d)} px`);
    });
    G.cajas.forEach(c => G.fronteras.forEach(([x1, x2, y]) => {
      const r = c.r;
      if (y > r.y + 1 && y < r.y + r.h - 1 && Math.min(x2, r.x + r.w) - Math.max(x1, r.x) > 1) err(`«${c.id}» pisa la frontera de y=${Math.round(y)}`);
    }));
  }
  function focos(svg, err) {
    svg.querySelectorAll('.esq-chip, .esq-rotulo').forEach(g => {
      g.focus();
      const r = g.querySelector('rect');
      if (r) { const cs = getComputedStyle(r); if (cs.stroke !== 'none' && parseFloat(cs.strokeWidth) > 0 && cs.strokeOpacity !== '0') err(`marco de foco en «${g.getAttribute('data-esq-id')}»`); }
      g.blur();
    });
  }
  document.querySelectorAll('figure[data-esquema]').forEach((fig, n) => {
    const F = fig._esq, errores = [], nombre = 'esquema ' + (fig.id || n + 1);
    if (!F) return;                       // sin dibujar: lo dice SIN_DIBUJAR
    const antes = Object.keys(F.plegadas), pleg = F.plegables();
    const estados = [['desplegada', []], ['plegada', pleg]].concat(pleg.map(id => ['solo ' + id, [id]]));
    estados.forEach(([est, ids]) => {
      F.estado(ids);
      const err = t => { const x = `${est}: ${t}`; if (errores.indexOf(x) < 0) errores.push(x); };
      (F.geometrias ? F.geometrias() : [F.geometria()]).forEach(G => revisar(G, t => err((G.forma ? G.forma + ', ' : '') + t)));
      if (est === 'desplegada' || est === 'plegada') fig.querySelectorAll('svg.esq-svg').forEach(svg => focos(svg, err));
    });
    F.estado(antes);
    out.push({ nombre, errores, estados: estados.length });
  });
  return out;
}
"""


def revisar(medida, letra_min):
    """Añade a cada figura los errores y avisos de contraste, con el cálculo de Python."""
    for f in medida['figuras']:
        papel = f['papel']
        for t in f['textos']:
            if not t['color']:
                continue
            fondo = fondo_de(t['pila'], papel)
            k = contraste(componer(t['color'], fondo), fondo)
            minimo = 3.0 if texto_grande(t['px'], t['peso']) else 4.5
            if k < minimo - 0.005:
                f['errores'].append(f"contraste {coma(k)}:1 en «{t['texto']}» (mín. {coma(minimo, 1)}:1)")
        for s in f['trazos']:
            if not s['color']:
                continue
            c = list(s['color'])
            c[3] *= s['opacidad']
            fondo = tuple(papel[:3])
            k = contraste(componer(c, fondo), fondo)
            if k < 3 - 0.005:
                (f['errores'] if s['flecha'] else f['avisos']).append(
                    f"{'flecha' if s['flecha'] else 'borde de caja'} con contraste {coma(k)}:1 (mín. 3:1)")
        f['errores'] = list(dict.fromkeys(f['errores']))
        f['avisos'] = list(dict.fromkeys(f['avisos']))
        for clave in ('textos', 'trazos', 'papel'):
            f.pop(clave, None)
    return medida


# Las figuras que dibuja el navegador: los contenedores de motor.js y los esquemas de esquemas.js.
CON_FIGURAS = re.compile(r'<figure\b[^>]*(?:[\s"]d-motor[\s"]|\sdata-esquema\b)')
SIN_DIBUJAR = '''[...document.querySelectorAll('figure.d-motor, figure[data-esquema], figure[data-motor-error]')].filter(f => !f._esq).map(f =>
  [f.id, f.dataset.motorError || 'la página no lleva el motor o no ha llegado a ejecutarlo'])'''
# Las combinaciones de carpetas se dibujan al abrirlas (motor.js): aquí, todas, para que un fallo de una cerrada salga al
# generar. Al dibujarlas todas, el motor deja en la figura los hechos que dependen de todas; los lleva luego el documento.
ENTERO = 'window.sfMotorEntero = true'
VISTAS = '''[...document.querySelectorAll('figure[data-motor-vistas]')].map(f => [f.id, f.dataset.motorVistas])'''
CONTENEDOR = re.compile(r'<figure\b[^>]*[\s"]d-motor[\s"][^>]*>')
ANOTADO = re.compile(r'\sdata-motor-vistas="[^"]*"')
AVISOS_MOTOR = '''[...document.querySelectorAll('figure[data-motor-avisos]')].flatMap(f =>
  JSON.parse(f.dataset.motorAvisos).map(a => `figura «${f.id}»: ${a}`))'''


PLAZO_DIBUJO = 120                                  # segundos: una página que no acaba de dibujarse es un fallo


class SinNavegador(SystemExit):
    """En este equipo no hay con qué abrir la página: no es un fallo de la figura."""


class FiguraSinDibujar(Exception):
    """El navegador no ha podido dibujar la página: los motivos, uno por línea."""


def playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise SinNavegador('No está Playwright: pip install playwright') from e
    return sync_playwright()


def navegador(pw):
    for canal in (None, 'chrome', 'msedge'):
        try:
            return pw.chromium.launch(channel=canal) if canal else pw.chromium.launch()
        except Exception:  # noqa: BLE001 — se prueba el siguiente
            continue
    raise SinNavegador('No hay navegador: instala el Chromium de Playwright (python -m playwright install chromium) o Chrome.')


def sin_dibujar(pagina):
    return [f'el motor no ha dibujado la figura «{x}»: {motivo}' for x, motivo in pagina.evaluate(SIN_DIBUJAR)]


def abrir(pagina, ruta: Path, errores_js: list, exigir: bool, espera='load'):
    """Abre la página. Con exigir, FiguraSinDibujar si no acaba, da un error de JavaScript o deja una figura sin dibujar."""
    pagina.on('pageerror', lambda e: errores_js.append(str(e)))
    if not exigir:
        pagina.goto(ruta.resolve().as_uri())
        return
    from playwright.sync_api import Error as ErrorNavegador
    try:
        pagina.goto(ruta.resolve().as_uri(), wait_until=espera, timeout=PLAZO_DIBUJO * 1000)
        fallos = sin_dibujar(pagina)
    except ErrorNavegador as e:
        raise FiguraSinDibujar(f'la página no ha terminado de dibujarse: {str(e).splitlines()[0]}') from e
    fallos += [f'error de JavaScript en la página: {x}' for x in errores_js]
    if fallos:
        raise FiguraSinDibujar('\n'.join(fallos))


def anotar(html: str, vistas=()) -> str:
    """La página con los hechos de las carpetas (VISTAS) en el contenedor de cada figura, en lugar de los que trajera. Si
    dos figuras con el mismo id no coinciden, sin ellos: esas se dibujan enteras al cargar."""
    hechos = {}
    for ident, texto in vistas:
        hechos[ident] = texto if hechos.get(ident, texto) == texto else None

    def uno(m):
        fig = ANOTADO.sub('', m.group(0))
        ident = re.search(r'\sid="([^"]*)"', fig)
        texto = hechos.get(unescape(ident.group(1))) if ident else None
        return f'{fig[:-1]} data-motor-vistas="{escape(texto)}">' if texto else fig
    return CONTENEDOR.sub(uno, html)


def probar_dibujo(ruta: Path, vistas: list) -> list:
    """Abre la página una vez, sin medir nada: FiguraSinDibujar si algo no se dibuja; si no, los avisos del motor. Deja
    en vistas los hechos de sus carpetas."""
    with playwright() as pw:
        nav = navegador(pw)
        try:
            pagina = nav.new_page()
            # sin esperar a la letra de la web: el dibujo no depende de ella
            pagina.route(re.compile(r'^https://fonts\.(googleapis|gstatic)\.com/'), lambda r: r.abort())
            pagina.add_init_script(ENTERO)
            abrir(pagina, ruta, [], True, 'domcontentloaded')
            vistas += pagina.evaluate(VISTAS)
            return pagina.evaluate(AVISOS_MOTOR)
        finally:
            nav.close()


def sustituir(temporal: Path, destino: Path) -> None:
    """Windows no deja sustituir un archivo que otro programa tiene abierto: se reintenta unos dos segundos."""
    if destino.exists():
        shutil.copymode(destino, temporal)
    for espera in (.05, .1, .2, .4, .6, .7, None):
        try:
            os.replace(temporal, destino)
            return
        except PermissionError:
            if espera is None:
                raise
            time.sleep(espera)


def escribir_dibujada(html: str, salida: Path, probar=probar_dibujo):
    """Escribe la página generada (decisión 584: los errores salen al generar). Si tiene figuras que dibuja el navegador,
    primero va a un temporal de la misma carpeta y probar la abre allí, con todas las combinaciones de carpetas dibujadas:
    si una no se dibuja (FiguraSinDibujar), no deja la página nueva ni toca la que hubiera. Sin navegador en el equipo, la
    escribe igual y lo avisa (y al abrirla se dibujan todas: no hay hechos que anotar). Devuelve lo de probar, o None si no
    se ha abierto."""
    if not CON_FIGURAS.search(html):
        salida.write_text(html, encoding='utf-8')
        return None
    salida = salida.resolve()
    temporal = salida.with_name(f'.{salida.stem[:60]}-{uuid.uuid4().hex[:8]}.tmp.html')
    resultado, vistas = None, []
    html = anotar(html)
    try:
        temporal.write_text(html, encoding='utf-8')
        try:
            resultado = probar(temporal, vistas)
            if vistas:
                temporal.write_text(anotar(html, vistas), encoding='utf-8')
        except SinNavegador as e:
            print(f'Aviso: las figuras quedan SIN COMPROBAR. Se dibujan al abrir la página y en este equipo no se ha podido '
                  f'abrir para ver si se dibujan bien. {e}', file=sys.stderr)
        sustituir(temporal, salida)
    finally:
        temporal.unlink(missing_ok=True)
    return resultado


def poner_modo(pagina, modo):
    pagina.evaluate(SALIR_HISTORIA)
    if modo == 'oscuro':
        # Sin transiciones: en una figura oculta (la otra orientación) no avanzan y el color medido sería el del claro.
        pagina.add_style_tag(content='*, *::before, *::after { transition: none !important; }')
        pagina.evaluate("document.documentElement.setAttribute('data-theme', 'dark')")
        # Dos fotogramas: lo que la página haga al cambiar de modo, ya hecho. Sin transiciones, no hay más que esperar.
        pagina.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
    pagina.evaluate('document.fonts.ready')


def comprobar(ruta: Path, anchos, letra_min: float, modos=('claro',), capturas: Path = None, exigir=False, nombre=None, vistas=None):
    """Con capturas, guarda allí la de cada figura que se ve, en cada ancho y modo (para mirarla en el bucle de afinado).
    Con exigir, FiguraSinDibujar en cuanto una no se dibuja; nombre, el de las capturas (por defecto, el del archivo); en
    vistas deja los hechos de sus carpetas (probar_dibujo)."""
    salida = []
    por_partes = bool(ANOTADO.search(ruta.read_text(encoding='utf-8', errors='replace')))
    with playwright() as pw:
        nav = navegador(pw)
        try:
            for modo, ancho in [(m, a) for m in modos for a in anchos]:
                pantalla = {'width': ancho, 'height': 844 if ancho < 800 else 900}
                pagina = nav.new_page(viewport=pantalla)
                pagina.add_init_script(ENTERO)
                errores_js = []
                abrir(pagina, ruta, errores_js, exigir and not salida)
                poner_modo(pagina, modo)
                # Con bloques (decisión 415), cada vista (cerrados, uno abierto, todos abiertos) se mide: todas a la vez.
                pagina.evaluate("document.querySelectorAll('.d-gen > .d-vista').forEach(d => { d.hidden = false; })")
                medida = revisar(pagina.evaluate(MEDIR, [letra_min]), letra_min)
                medida['ancho'], medida['modo'] = ancho, modo
                # Con chips en los datos, la figura lleva dos dibujos (apagados y encendidos): también se mide el otro.
                cambia = "document.querySelectorAll('figure.d-gen').forEach(f => { if (f.querySelector('[data-chips]')) f.classList.toggle('d-no-chips'); })"
                if pagina.evaluate("!!document.querySelector('figure.d-gen [data-chips]')"):
                    pagina.evaluate(cambia)
                    otra = revisar(pagina.evaluate(MEDIR, [letra_min]), letra_min)
                    pagina.evaluate(cambia)
                    for f in otra['figuras']:
                        if f['errores'] or f['avisos']:
                            f['nombre'] = 'con los chips cambiados · ' + (f['nombre'] or '')
                            medida['figuras'].append(f)
                # Una horizontal más ancha que la figura (decisión 431) solo se ve si se elige «Horizontal»: se mide así,
                # con scroll lateral; cuentan solapes, cruces y lo que falte, no su ancho.
                desliza = pagina.evaluate("[...document.querySelectorAll('figure svg')].map((s, i) => s.closest('.d-desliza') ? i + 1 : 0).filter(Boolean)")
                if desliza:
                    poner_h = "v => document.querySelectorAll('.diagrama').forEach(d => { if (d.querySelector('.d-desliza')) { if (v) d.dataset.dOrientacionAntes = d.dataset.dOrientacion || ''; d.dataset.dOrientacion = v || d.dataset.dOrientacionAntes; } })"
                    pagina.evaluate(poner_h, 'horizontal')
                    for f in revisar(pagina.evaluate(MEDIR, [letra_min]), letra_min)['figuras']:
                        if f['n'] in desliza and (f['errores'] or f['avisos']):
                            f['nombre'] = 'en horizontal, con scroll · ' + (f['nombre'] or '')
                            medida['figuras'].append(f)
                    pagina.evaluate(poner_h, '')
                medida['figuras'] += pagina.evaluate(PUNTOS)
                if modo == 'claro':
                    for e in pagina.evaluate(ESQUEMAS):
                        medida['figuras'].append({'n': 0, 'nombre': f"{e['nombre']} ({e['estados']} estados de plegado)",
                                                  'errores': e['errores'], 'avisos': []})
                if capturas:
                    capturas.mkdir(parents=True, exist_ok=True)
                    figs = pagina.locator('figure.diagrama')
                    for i in range(figs.count()):
                        if figs.nth(i).is_visible():
                            destino = capturas / f'{nombre or ruta.stem}-{ancho}-{modo}-{i + 1}.png'
                            figs.nth(i).screenshot(path=str(destino))
                            medida.setdefault('capturas', []).append(str(destino))
                pagina.evaluate("document.querySelectorAll('.d-gen > .d-vista').forEach(d => { d.hidden = d.dataset.vista !== (d.parentNode.dataset.vistaInicial || 'cerrado'); })")
                # el motor de la página sustituye cada contenedor por su figura al cargar; si no puede, deja el motivo en él
                fallos = sin_dibujar(pagina)
                medida['motor'] = pagina.evaluate(AVISOS_MOTOR) if not salida else []     # iguales a cualquier ancho: una vez
                if vistas is not None and not salida:
                    vistas += pagina.evaluate(VISTAS)
                if por_partes:               # la interacción, en la página como la abre el lector: cada combinación, al abrirla
                    pagina.close()
                    pagina = nav.new_page(viewport=pantalla)
                    abrir(pagina, ruta, errores_js, False)
                    poner_modo(pagina, modo)
                medida['interaccion'] = pagina.evaluate(INTERACCION) + (sin_dibujar(pagina) or fallos)
                medida['js'] = errores_js
                salida.append(medida)
                pagina.close()
        finally:
            nav.close()
    return salida


def informe(salida) -> int:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')              # una consola que no es UTF-8 no tiene «✓»
    fallos = 0
    for m in salida:
        print(f"── {m['ancho']} px, {m.get('modo', 'claro')}: {len(m['figuras'])} figura(s)")
        for c in m.get('capturas', []):
            print(f'  · captura: {c}')
        for e in ([m['pagina']] if m['pagina'] else []) + [f'error de la página: {x}' for x in m['js']] + m['interaccion']:
            print(f'  ✕ {e}')
            fallos += 1
        for a in m['motor']:
            print(f'  · {a}')
        for f in m['figuras']:
            titulo = f"figura {f['n']}" + (f" ({f['nombre'][:50]})" if f['nombre'] else '')
            if not f['errores'] and not f['avisos']:
                print(f'  ✓ {titulo}')
            for e in f['errores']:
                print(f'  ✕ {titulo}: {e}')
            for a in f['avisos']:
                print(f'  · {titulo}: {a}')
            fallos += len(f['errores'])
    print('Sin errores.' if not fallos else f'{fallos} error(es).')
    return 1 if fallos else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Comprueba los diagramas SVG de una página HTML.')
    ap.add_argument('html', type=Path)
    ap.add_argument('--anchos', default='375,1440', help='anchos de pantalla en px, separados por comas')
    ap.add_argument('--letra-min', type=float, default=6.5, help='letra mínima en pantalla, en px')
    ap.add_argument('--oscuro', action='store_true', help='comprobar también con data-theme="dark"')
    ap.add_argument('--json', action='store_true', help='salida en JSON')
    ap.add_argument('--capturas', type=Path, help='carpeta donde guardar la captura de cada figura, en cada ancho y modo')
    a = ap.parse_args(argv)
    if not a.html.is_file():
        print(f'No existe {a.html}', file=sys.stderr)
        return 2
    salida = comprobar(a.html, [int(x) for x in a.anchos.split(',') if x.strip()], a.letra_min,
                       ('claro', 'oscuro') if a.oscuro else ('claro',), a.capturas)
    if a.json:
        print(json.dumps(salida, ensure_ascii=False, indent=1))
        return 1 if any(f['errores'] for m in salida for f in m['figuras']) or any(m['pagina'] or m['interaccion'] or m['js'] for m in salida) else 0
    return informe(salida)


if __name__ == '__main__':
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows sin UTF-8: «✓» y «✕» no la cortan
        if hasattr(_flujo, 'reconfigure'):
            _flujo.reconfigure(encoding='utf-8')
    sys.exit(main())
