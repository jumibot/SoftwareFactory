/* Kit de comentarios para una aplicación web en marcha (tareas 557 y 558, decisiones 537 y 567; informe «Comentar una aplicación web
 * en marcha»). sf_proxy lo sirve en /__sf/kit.js: primero la línea que pone window.SF (congelado)
 *   { token, pagina, ruta, aplicacion, api: '/api/', acuses: '/sf/acuses', estado: '/sf/estado', ultimo },
 * después kit_documentos/comentarios.js (en una aplicación solo deja window.sfComentariosNucleo: el envío con numeración, el
 * borrador en el navegador y el reintento al reconectar, los mismos de los documentos) y, al final, este archivo. El proxy mete
 * <script src="/__sf/kit.js"> al principio de <head>: corre antes que la aplicación y antes de que exista <body>, así que lo que
 * toca el DOM espera a DOMContentLoaded. Sin window.SF, o sin SF.aplicacion, no hace nada.
 *
 * Pone una ventanita propia en un shadow DOM (no choca con los estilos de la aplicación, ni ella con los suyos; los estilos van
 * aquí dentro): el botón de comentar, la lista de comentarios con su estado y la respuesta de Claude, y el formulario. El modo
 * señalar: Ctrl+Mayús+clic (Cmd+Mayús+clic) o el botón «Señalar»; resalta el elemento bajo el ratón, Alt+↑ sube al contenedor
 * (Alt+↓ vuelve), Esc sale. De cada elemento recoge varias pistas: la pantalla, el elemento y su papel accesible, atributos
 * estables, selector, texto cercano y, con React en desarrollo, la cadena de componentes y el archivo, con su línea si se sabe la
 * del original (tarea 566: con React 19, por el mapa de fuentes del módulo, al elegir el elemento). Los avisos de Claude
 * (para = comentario, ref, estado) los lee de SF.estado cada pocos segundos. No sale al imprimir. Expone window.sfAplicacion. */
(function () {
  const SF = window.SF && typeof window.SF === 'object' && typeof window.SF.token === 'string' && window.SF.aplicacion && location.protocol.startsWith('http') ? window.SF : null;
  if (!SF || window.sfAplicacion) return;
  const N = window.sfComentariosNucleo;
  if (!N) { try { console.warn('[SF] El kit de la aplicación necesita comentarios.js antes que él.'); } catch (_) {} return; }
  const VERSION = '1.2.0', MAX = 4000, CADA = 3000, CADA_OCULTA = 10000, ESPERA_LINEAS = 1500, RECIENTE = 3 * 60 * 1000;
  const RUTA = SF.ruta || SF.pagina || '';
  const limpio = s => String(s || '').replace(/\s+/g, ' ').trim();
  const corto = (s, n) => { s = limpio(s); return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; };
  const AVISO_EMPIEZA = 'Claude está con lo que enviaste.';

  // ── Las pistas del elemento ──
  const ROLES = { button: 'botón', link: 'enlace', textbox: 'campo', heading: 'título', img: 'imagen', checkbox: 'casilla', radio: 'opción', combobox: 'lista desplegable',
    listbox: 'lista', list: 'lista', listitem: 'elemento de lista', table: 'tabla', row: 'fila', cell: 'celda', form: 'formulario', navigation: 'navegación', dialog: 'diálogo',
    tab: 'pestaña', switch: 'interruptor', slider: 'control deslizante', main: 'zona principal', banner: 'cabecera', contentinfo: 'pie', menuitem: 'opción de menú' };
  function rolDe(el) {
    const r = el.getAttribute('role');
    if (r) return r.split(/\s+/)[0];
    const t = el.tagName.toLowerCase();
    if (t === 'input') { const ty = (el.getAttribute('type') || 'text').toLowerCase(); return ['button', 'submit', 'reset', 'image'].includes(ty) ? 'button' : ty === 'checkbox' ? 'checkbox' : ty === 'radio' ? 'radio' : ty === 'range' ? 'slider' : 'textbox'; }
    if (t === 'a') return el.hasAttribute('href') ? 'link' : '';
    return { button: 'button', textarea: 'textbox', select: 'combobox', img: 'img', ul: 'list', ol: 'list', li: 'listitem', table: 'table', tr: 'row', td: 'cell', th: 'cell',
      form: 'form', nav: 'navigation', main: 'main', header: 'banner', footer: 'contentinfo', dialog: 'dialog', h1: 'heading', h2: 'heading', h3: 'heading', h4: 'heading', h5: 'heading', h6: 'heading' }[t] || '';
  }
  function nombreDe(el) {
    const a = el.getAttribute('aria-label');
    if (a) return limpio(a);
    const por = el.getAttribute('aria-labelledby');
    if (por) { const t = por.split(/\s+/).map(i => { const e = document.getElementById(i); return e ? e.textContent : ''; }).join(' '); if (limpio(t)) return limpio(t); }
    if (el.id) { try { const l = document.querySelector('label[for="' + CSS.escape(el.id) + '"]'); if (l && limpio(l.textContent)) return limpio(l.textContent); } catch (_) {} }
    const l = el.closest && el.closest('label');
    if (l && /^(input|select|textarea)$/i.test(el.tagName) && limpio(l.textContent)) return limpio(l.textContent);
    for (const k of ['alt', 'title', 'placeholder', 'value']) { const v = el.getAttribute && el.getAttribute(k); if (v && !(k === 'value' && el.type === 'password')) return limpio(v); }
    return limpio(el.innerText || el.textContent);
  }
  const ESTABLES = ['data-testid', 'data-test', 'data-cy', 'name', 'aria-label'];
  const GENERADO = /^(:r|react-|radix-|headlessui-|mui-|_)|\d{4,}|^[a-z]+-[0-9a-f]{6,}$/i;   // identificadores que cambian en cada carga
  const estable = v => v && !GENERADO.test(v);
  function segmento(e) {
    const t = e.tagName.toLowerCase();
    if (estable(e.id)) return { s: '#' + CSS.escape(e.id), ancla: true };
    for (const a of ESTABLES) { const v = e.getAttribute(a); if (v && v.length < 60) return { s: t + '[' + a + '="' + v.replace(/(["\\])/g, '\\$1') + '"]', ancla: true }; }
    const c = [...e.classList].find(x => /^[a-z][a-z-]{2,24}$/i.test(x) && !GENERADO.test(x));
    return { s: t + (c ? '.' + CSS.escape(c) : ''), ancla: false };
  }
  // Un selector corto y que da con él: desde el propio elemento hacia arriba, hasta que sea único (con el ancla estable más cercana).
  function selectorDe(el) {
    const partes = [];
    for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
      let { s } = segmento(e);
      if (e !== document.body && !/^[#]|\[/.test(s) && e.parentElement) {
        const hermanos = [...e.parentElement.children].filter(x => x.tagName === e.tagName);
        if (hermanos.length > 1) s += ':nth-of-type(' + (hermanos.indexOf(e) + 1) + ')';
      }
      partes.unshift(s);
      const sel = partes.join(' > ');
      try { if (document.querySelectorAll(sel).length === 1) return sel; } catch (_) {}
    }
    return partes.join(' > ');
  }
  function rutaDe(el) {   // por nth-child, desde el ancestro con id más cercano
    const partes = [];
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      if (e.id) { partes.unshift('#' + CSS.escape(e.id)); break; }
      const i = e.parentElement ? [...e.parentElement.children].indexOf(e) + 1 : 1;
      partes.unshift(e.tagName.toLowerCase() + ':nth-child(' + i + ')');
    }
    return partes.join(' > ');
  }
  function atributosDe(el) {
    const a = {};
    for (const k of ['id', 'data-testid', 'data-test', 'data-cy', 'name', 'aria-label', 'role', 'type', 'href', 'placeholder', 'title', 'alt', 'for']) {
      const v = el.getAttribute(k);
      if (v) a[k] = corto(v, 80);
    }
    return a;
  }
  function tituloCercano(el) {
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      for (let h = e.previousElementSibling, i = 0; h && i < 8; h = h.previousElementSibling, i++) {
        if (/^h[1-6]$/i.test(h.tagName)) return corto(h.textContent, 80);
        const dentro = h.querySelector && h.querySelector('h1, h2, h3, h4, h5, h6');
        if (dentro) return corto(dentro.textContent, 80);
      }
    }
    const h1 = document.querySelector('h1');
    return h1 ? corto(h1.textContent, 80) : '';
  }
  function cercaDe(el) {
    const sel = limpio(String(window.getSelection ? window.getSelection() : ''));
    if (sel) return corto(sel, 240);
    for (let e = el, i = 0; e && e !== document.body && i < 4; e = e.parentElement, i++) {
      const t = limpio(e.innerText || e.textContent);
      if (t.length > 3 && (t.length > 40 || i >= 3)) return corto(t, 220);
    }
    return corto(el.innerText || el.textContent, 220);
  }

  // ── El componente React y su archivo (en desarrollo; sin tocar el proyecto) ──
  // Hasta React 18, cada fibra de un elemento escrito con JSX en desarrollo lleva _debugSource {fileName, lineNumber}; React 19 solo
  // guarda en _debugStack la pila de quien lo creó, que nombra el archivo, pero con la línea del código transformado por Vite: esa
  // no se da nunca; la del original la pone después lineasDe, con el mapa de fuentes. Sirve el archivo donde se escribió el elemento, que es
  // el del componente que lo dibuja (_debugOwner); el de cada componente de la cadena, el de lo que él mismo dibuja.
  const SIN_ARCHIVO = /node_modules|\.vite\/deps|react-stack|jsx-dev-runtime|jsx-runtime|react_jsx|@react-refresh|@vite\/client|react-dom/;
  function normalizar(url) {
    let u = String(url).replace(/^[a-z]+:\/\/[^/]*/i, '').replace(/[?#].*$/, '');
    try { u = decodeURIComponent(u); } catch (_) {}
    u = u.replace(/^\/@fs\//, '/').replace(/\\/g, '/');
    const i = u.indexOf('/src/');
    return i >= 0 ? u.slice(i + 1) : u.replace(/^\/+/, '');
  }
  function desdePila(pila) {   // Chrome («at f (url:1:2)») y Firefox («f@url:1:2»)
    const texto = pila && typeof pila === 'object' ? pila.stack : pila;
    for (const linea of String(texto || '').split('\n')) {
      const m = /([a-z][a-z-]*:\/\/\S+?):(\d+):(\d+)\)?\s*$/i.exec(linea.trim());
      if (m && !SIN_ARCHIVO.test(m[1])) return { archivo: normalizar(m[1]), linea: 0, servido: { url: m[1], linea: Number(m[2]), columna: Number(m[3]) } };
    }
    return null;
  }
  function fuenteDe(f) {
    if (!f) return null;
    try {
      if (f._debugSource && f._debugSource.fileName) return { archivo: normalizar(f._debugSource.fileName), linea: f._debugSource.lineNumber || 0 };
      return desdePila(f._debugStack);
    } catch (_) { return null; }
  }
  // ── La línea del original, por el mapa de fuentes que Vite sirve dentro de cada módulo ──
  // Solo al elegir un elemento, sin parar la página. Tras un cambio en caliente, React conserva la pila de la versión anterior del
  // módulo: lo ejecutado se lee de la caché del navegador (Vite da una dirección distinta a cada versión) y su línea se lleva al
  // archivo de ahora. Solo vale si el mapa es de ese archivo y en ese sitio del original se crea un elemento («<» o createElement);
  // si algo no cuadra, o lo ejecutado ya no está en la caché, sin línea.
  const modulos = new Map(), MAX_MODULOS = 12, B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  async function leerMapa(url, cache) {
    const u = new URL(url, location.href);
    if (u.origin !== location.origin) return null;
    const r = await fetch(u.href, { cache, mode: 'same-origin' });
    if (!r.ok) return null;
    const codigo = await r.text(), i = codigo.lastIndexOf('sourceMappingURL=');
    const datos = i < 0 ? null : /^data:[^,]*;base64,([\w+/=]+)/.exec(codigo.slice(i + 17));   // Vite lo pone dentro del módulo
    return datos ? JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(datos[1]), x => x.charCodeAt(0)))) : null;
  }
  function mapaEjecutado(url) {
    if (modulos.has(url)) return modulos.get(url);
    const p = leerMapa(url, 'only-if-cached').catch(() => null);
    if (modulos.size >= MAX_MODULOS) modulos.delete(modulos.keys().next().value);
    modulos.set(url, p);
    p.then(m => { if (!m) modulos.delete(url); });
    return p;
  }
  const enLineas = s => String(s).split(/\r\n|\r|\n/);
  // La línea n del archivo de antes, en el de ahora. Las líneas que salen una sola vez en los dos sirven de ancla: si n lo es, la
  // suya; si no, solo si entre el ancla de encima y la de debajo hay las mismas líneas y en su sitio sigue la misma etiqueta. Si no, 0.
  function lineaDeAhora(antes, ahora, n, etiqueta) {
    const contar = ls => ls.reduce((m, x, i) => m.set(x, m.has(x) ? -1 : i), new Map());   // texto → su sitio, o -1 si se repite
    const va = contar(antes), vb = contar(ahora);
    const ancla = i => i < 0 ? -1 : i >= antes.length ? ahora.length : va.get(antes[i]) >= 0 && vb.get(antes[i]) >= 0 ? vb.get(antes[i]) : null;
    let a = n - 1, b = n - 1;
    if (ancla(a) !== null) return ancla(a) + 1;
    while (ancla(a) === null) a--;
    while (ancla(b) === null) b++;
    const j = ancla(a) + (n - 1 - a);
    return ancla(b) - ancla(a) === b - a && ahora[j].split(/(?=<)/).some(x => (/^<[\w.]*/.exec(x) || [''])[0] === etiqueta) ? j + 1 : 0;
  }
  function original(mapa, linea, columna) {   // línea desde 1 y columna desde 0 de lo servido → { fuente, linea, columna } del original
    const lineas = String(mapa.mappings || '').split(';');
    let fuente = 0, l = 0, c = 0, dada = null;
    for (let i = 0; i < linea && i < lineas.length; i++) {
      let gen = 0;
      for (const seg of lineas[i].split(',')) {
        const n = [];
        let v = 0, paso = 0;
        for (const x of seg) {
          const d = B64.indexOf(x);
          if (d < 0) return null;
          v += (d & 31) << paso;
          if (d & 32) paso += 5; else { n.push(v & 1 ? -(v >> 1) : v >> 1); v = 0; paso = 0; }
        }
        if (!n.length) continue;
        gen += n[0];
        if (n.length >= 4) { fuente += n[1]; l += n[2]; c += n[3]; }
        if (i === linea - 1 && gen <= columna) dada = n.length >= 4 ? { fuente, linea: l + 1, columna: c } : null;
      }
    }
    return dada;
  }
  async function lineaOriginal(servido) {
    const mapa = await mapaEjecutado(servido.url), o = mapa && original(mapa, servido.linea, servido.columna - 1);
    if (!o) return 0;
    const nombre = s => normalizar(s).split('/').pop(), texto = (mapa.sourcesContent || [])[o.fuente];
    if (typeof texto !== 'string' || nombre(mapa.sources[o.fuente] || '') !== nombre(servido.url)) return 0;
    const antes = enLineas(texto), m = /^(<[\w.]*|([\w$]+\.)?createElement\b)/.exec((antes[o.linea - 1] || '').slice(o.columna));
    if (!m) return 0;
    const u = new URL(servido.url); u.searchParams.delete('t');
    const deAhora = await leerMapa(u.href, 'no-store'), i = deAhora ? (deAhora.sources || []).findIndex(s => nombre(s) === nombre(servido.url)) : -1;
    const actual = i >= 0 ? (deAhora.sourcesContent || [])[i] : null;
    return typeof actual === 'string' ? lineaDeAhora(antes, enLineas(actual), o.linea, m[1]) : 0;
  }
  const porResolver = new WeakMap();   // componente de unas pistas → lo que falta por saber de él, y la promesa que lo pone
  function lineasDe(sitio) {   // pone en las pistas las líneas que se puedan saber; nunca falla
    const p = sitio && sitio.componente && porResolver.get(sitio.componente);
    if (!p) return Promise.resolve(sitio);
    if (!p.promesa) p.promesa = Promise.all(p.faltan.map(async f => { const n = await lineaOriginal(f.servido).catch(() => 0); if (n) f.poner(n); })).then(() => sitio);
    return p.promesa;
  }

  const fibraDe = el => { for (const k of Object.keys(el)) if (k.startsWith('__reactFiber$') || k.startsWith('__reactInternalInstance$')) return el[k]; return null; };
  const ES_COMPONENTE = { 0: 1, 1: 1, 2: 1, 11: 1, 14: 1, 15: 1 };
  function nombreComp(f) {
    const t = f && f.type;
    if (!t || !ES_COMPONENTE[f.tag]) return '';
    const n = x => x && (x.displayName || x.name) || '';
    return n(t) || (t.render && n(t.render)) || (t.type && (n(t.type) || (t.type.render && n(t.type.render)))) || '';
  }
  function archivoDeComponente(c) {   // lo que el propio componente dibuja lleva su archivo
    const cola = [c.child];
    for (let vistos = 0; cola.length && vistos < 60; vistos++) {
      const f = cola.shift();
      if (!f) continue;
      if (f._debugOwner === c) { const s = fuenteDe(f); if (s) return s; }
      cola.push(f.sibling, f.child);
    }
    return null;
  }
  function componenteDe(el) {
    let fibra = null;
    for (let e = el; e && !fibra; e = e.parentElement) fibra = fibraDe(e);
    if (!fibra) return null;
    const cadena = [];
    for (let f = fibra.return; f; f = f.return) { const n = nombreComp(f); if (n) cadena.unshift({ nombre: n, fibra: f }); }
    const duenoFibra = fibra._debugOwner && nombreComp(fibra._debugOwner) ? fibra._debugOwner : null;
    const cercanos = cadena.slice(-6);
    const dueno = duenoFibra ? { nombre: nombreComp(duenoFibra), fibra: duenoFibra } : cercanos[cercanos.length - 1];
    if (!dueno) return null;
    const propia = fuenteDe(fibra) || archivoDeComponente(dueno.fibra);
    const archivos = {}, faltan = [];
    for (const c of cercanos) {
      const s = c.fibra === dueno.fibra ? propia : archivoDeComponente(c.fibra);
      if (!s) continue;
      archivos[c.nombre] = s.archivo + (s.linea ? ':' + s.linea : '');
      if (s.servido && s !== propia) faltan.push({ servido: s.servido, poner: n => { archivos[c.nombre] = s.archivo + ':' + n; } });
    }
    const i = cercanos.findIndex(c => c.fibra === dueno.fibra);
    const padre = i > 0 ? cercanos[i - 1].nombre : (cercanos.length > 1 && i < 0 ? cercanos[cercanos.length - 2].nombre : '');
    const comp = { nombre: dueno.nombre, archivo: propia ? propia.archivo : '', linea: propia ? propia.linea : 0, dentroDe: padre,
      cadena: cercanos.map(c => c.nombre), archivos };
    if (propia && propia.servido) faltan.push({ servido: propia.servido, poner: n => { comp.linea = n; if (archivos[comp.nombre]) archivos[comp.nombre] = propia.archivo + ':' + n; } });
    if (faltan.length) porResolver.set(comp, { faltan, promesa: null });
    return comp;
  }

  function pistasDe(el) {
    const rol = rolDe(el), nombre = nombreDe(el), r = el.getBoundingClientRect();
    const tipo = ROLES[rol] || el.tagName.toLowerCase();
    const texto = corto(el.innerText || el.textContent, 90);
    return {
      pantalla: { ruta: location.pathname + location.search + location.hash, titulo: corto(document.title, 80), ventana: innerWidth + '×' + innerHeight },
      resumen: tipo + ((nombre || texto) ? ': ' + corto(nombre || texto, 60) : ''),
      elemento: { etiqueta: el.tagName.toLowerCase(), rol, nombre: corto(nombre, 80), texto, tamano: Math.round(r.width) + '×' + Math.round(r.height) },
      atributos: atributosDe(el), selector: selectorDe(el), ruta: rutaDe(el),
      cerca: cercaDe(el), tituloCercano: tituloCercano(el), componente: componenteDe(el),
    };
  }

  // ── El mensaje a Claude ──
  N.mensaje = c => {
    const s = c.sitio || {}, comp = s.componente, el = s.elemento || {};
    const donde = '«' + (s.resumen || 'elemento') + '»' + (comp ? ' (`' + comp.nombre + '`' + (comp.archivo ? ' en `' + comp.archivo + (comp.linea ? ':' + comp.linea : '') + '`' : '') + (comp.dentroDe ? ', dentro de `' + comp.dentroDe + '`' : '') + ')' : '');
    const lineas = ['Comentario desde la aplicación «' + SF.pagina + '» (' + SF.aplicacion + '), pantalla `' + (s.pantalla ? s.pantalla.ruta : '') + '`, en ' + donde + ':', '', c.texto, ''];
    if (s.cerca) lineas.push('Texto cercano: «' + s.cerca + '»' + (s.tituloCercano ? ' (título más próximo: «' + s.tituloCercano + '»)' : ''));
    if (s.selector) lineas.push('Selector: `' + s.selector + '`');
    const attrs = Object.entries(s.atributos || {}).map(([k, v]) => k + '="' + v + '"').join(' ');
    if (attrs) lineas.push('Atributos: ' + attrs);
    if (el.etiqueta) lineas.push('Elemento: <' + el.etiqueta + '>' + (el.rol ? ', papel ' + el.rol : '') + (el.nombre ? ', nombre «' + el.nombre + '»' : '') + ', ' + el.tamano + ' px en una ventana de ' + (s.pantalla ? s.pantalla.ventana : '?') + '.');
    if (comp && comp.cadena.length) lineas.push('Componentes de React: ' + comp.cadena.join(' › ') + (Object.keys(comp.archivos).length ? ' (archivos: ' + Object.entries(comp.archivos).map(([k, v]) => k + ' = ' + v).join('; ') + (Object.values(comp.archivos).some(v => /:\d+$/.test(v)) ? '; la línea es aproximada' : '') + ')' : '') + '.');
    lineas.push('Es un comentario del propietario sobre ese elemento de la aplicación (referencia ' + (c.ref || '?') + '): respóndele o, si pide un cambio, aplícalo (los cambios van como pasos de una sola tarea, según la orquestación).');
    if (c.ref) lineas.push('Para contestarle en la página, usa mcp__sf__abrir_pagina con la url «' + SF.aplicacion + '», un «aviso» corto, «para» = comentario, «ref» = ' + c.ref + ' y «estado» = en-curso al empezar el cambio y resuelto al acabarlo.');
    return lineas.join('\n');
  };

  // ── La ventanita, en un shadow DOM ──
  const host = document.createElement('div');
  host.id = 'sf-kit-aplicacion'; host.setAttribute('data-sf-kit', 'aplicacion');
  host.style.cssText = 'all:initial;position:fixed;inset:0;z-index:2147483647;pointer-events:none;display:block';
  const raiz = host.attachShadow({ mode: 'open' });
  raiz.innerHTML = '<style>' + `
    :host { all: initial; }
    * { box-sizing: border-box; }
    .marco { position: fixed; display: none; pointer-events: none; border: 2px solid #ff5a36; background: rgba(255, 90, 54, .13); border-radius: 3px; box-shadow: 0 0 0 1px #fff; }
    .marco.visible { display: block; }
    .rotulo { position: absolute; left: -2px; top: -1.55rem; max-width: 36rem; padding: .1rem .45rem; font: 600 12px/1.4 system-ui, sans-serif; color: #fff; background: #ff5a36; border-radius: 3px 3px 0 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .marco.abajo .rotulo { top: auto; bottom: -1.55rem; border-radius: 0 0 3px 3px; }
    .lanzador, .panel { pointer-events: auto; font: 14px/1.4 system-ui, -apple-system, 'Segoe UI', sans-serif; color: #f4f4f6; }
    .lanzador { position: fixed; right: 16px; bottom: 16px; display: flex; align-items: center; gap: .5rem; padding: .5rem .9rem; cursor: pointer; font-weight: 700; font-size: 13px;
      background: #1c1c24; border: 1.5px solid #ff5a36; border-radius: 999px; box-shadow: 0 4px 16px rgba(0, 0, 0, .35); }
    :host([data-lado="izq"]) .lanzador { right: auto; left: 16px; }
    .lanzador:focus-visible, button:focus-visible, textarea:focus-visible { outline: 3px solid #ffb199; outline-offset: 2px; }
    .cuenta { min-width: 1.4rem; padding: 0 .35rem; text-align: center; font-size: 12px; background: #ff5a36; border-radius: 999px; }
    .cuenta[hidden], [hidden] { display: none !important; }
    .led { width: .6rem; height: .6rem; border-radius: 50%; background: #3ecf8e; flex: none; }
    .led[data-estado="reconectando"] { background: #f5a524; }
    .led[data-estado="caducada"] { background: #f31260; }
    .panel { position: fixed; right: 16px; bottom: 64px; width: min(24rem, calc(100vw - 32px)); max-height: min(34rem, calc(100vh - 88px)); display: flex; flex-direction: column;
      background: #1c1c24; border: 1.5px solid #ff5a36; border-radius: 10px; box-shadow: 0 10px 32px rgba(0, 0, 0, .4); overflow: hidden; }
    :host([data-lado="izq"]) .panel { right: auto; left: 16px; }
    .cab { display: flex; align-items: center; gap: .5rem; padding: .55rem .75rem; border-bottom: 1px solid #34343f; }
    .cab h2 { margin: 0; flex: 1; font-size: 14px; font-weight: 750; }
    button { font: inherit; font-size: 13px; font-weight: 700; cursor: pointer; padding: .3rem .8rem; color: inherit; background: transparent; border: 1.5px solid #8a8a99; border-radius: 6px; }
    button.principal { background: #ff5a36; border-color: #ff5a36; color: #fff; }
    button[aria-pressed="true"] { background: #ff5a36; border-color: #ff5a36; }
    button:disabled { opacity: .5; cursor: default; }
    .cuerpo { overflow-y: auto; padding: .6rem .75rem .75rem; display: grid; gap: .6rem; }
    .form { display: grid; gap: .4rem; }
    .donde { margin: 0; font-size: 12px; opacity: .85; overflow-wrap: anywhere; }
    .donde b { font-weight: 700; }
    textarea { display: block; width: 100%; min-height: 6.5rem; padding: .5rem .6rem; font: inherit; color: #111; background: #fff; border: 1.5px solid #8a8a99; border-radius: 6px; resize: vertical; }
    .estado { min-height: 1.2em; margin: 0; font-size: 12px; font-weight: 700; }
    .botones { display: flex; flex-wrap: wrap; gap: .5rem; }
    .ayuda, .vacio { margin: 0; font-size: 12px; opacity: .7; }
    ol { list-style: none; margin: 0; padding: 0; display: grid; gap: .4rem; }
    li { position: relative; padding: .45rem 1.8rem .45rem .6rem; background: #262631; border: 1px solid #34343f; border-radius: 6px; }
    .lin { display: flex; gap: .5rem; align-items: baseline; }
    .chip { flex: none; padding: 0 .45rem; font-size: 11px; font-weight: 700; color: #111; background: #c9c9d4; border-radius: 999px; }
    .chip.sin-enviar { background: #f31260; color: #fff; } .chip.en-curso { background: #f5a524; } .chip.resuelto { background: #3ecf8e; } .chip.enviado { background: #7aa7ff; }
    .txt { font-size: 13px; overflow-wrap: anywhere; }
    .ir { display: block; margin-top: .25rem; padding: 0; font-size: 11px; font-weight: 400; text-align: left; border: 0; opacity: .75; text-decoration: underline; overflow-wrap: anywhere; }
    .resp, .general { margin: .3rem 0 0; font-size: 12px; color: #b9f3d6; overflow-wrap: anywhere; }
    .quitar { position: absolute; top: .2rem; right: .25rem; padding: 0 .4rem; border: 0; font-size: 16px; line-height: 1.2; opacity: .7; }
    @media print { :host { display: none !important; } }
    @media (prefers-reduced-motion: no-preference) { .panel { animation: entra .18s ease-out; } @keyframes entra { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } } }
  ` + '</style>' +
    '<div class="marco" aria-hidden="true"><span class="rotulo"></span></div>' +
    '<button type="button" class="lanzador" aria-expanded="false" aria-label="Comentar esta aplicación a Claude"><span class="led" data-estado="conectada" role="img"></span><span>Comentar</span><span class="cuenta" hidden>0</span></button>' +
    '<section class="panel" role="region" aria-label="Comentarios de la aplicación para Claude" hidden>' +
      '<div class="cab"><h2>Comentarios</h2><button type="button" class="senalar" aria-pressed="false" title="Señalar un elemento de la aplicación (también Ctrl+Mayús+clic)">Señalar</button><button type="button" class="cerrar" aria-label="Cerrar" title="Cerrar">×</button></div>' +
      '<div class="cuerpo"><p class="ayuda ayuda-senalar">Pulsa «Señalar» o haz Ctrl+Mayús+clic sobre un elemento de la aplicación. Alt+↑ sube al contenedor.</p>' +
      '<div class="form" hidden><p class="donde"></p><textarea rows="5" maxlength="' + MAX + '" aria-label="Tu comentario" placeholder="Escribe tu comentario para Claude"></textarea>' +
        '<p class="estado" role="status" aria-live="polite"></p>' +
        '<div class="botones"><button type="button" class="principal enviar">Enviar</button><button type="button" class="copiar" hidden>Copiar</button><button type="button" class="cancelar">Cancelar</button></div>' +
        '<p class="ayuda">Ctrl+Intro envía · Alt+↑ sube al contenedor · Esc cierra</p></div>' +
      '<p class="general" role="status" aria-live="polite" hidden></p>' +
      '<ol class="lista" aria-label="Comentarios de esta aplicación"></ol><p class="vacio" hidden>Aún no hay comentarios.</p></div></section>';
  const q = s => raiz.querySelector(s);
  const marco = q('.marco'), rotulo = q('.rotulo'), lanzador = q('.lanzador'), panel = q('.panel'), cuenta = q('.cuenta'), led = q('.led');
  const botonSenalar = q('.senalar'), form = q('.form'), donde = q('.donde'), area = q('textarea'), estadoEl = q('.estado');
  const enviarB = q('.enviar'), copiarB = q('.copiar'), lista = q('.lista'), vacio = q('.vacio'), avisoGeneral = q('.general'), ayudaSenalar = q('.ayuda-senalar');

  // ── Señalar ──
  let senalando = false, objetivo = null, base = null, elegido = null, sitio = null, tecla = false, raton = null, subidas = [];
  const dentroDelKit = ev => { const p = ev.composedPath ? ev.composedPath() : []; return p.includes(host); };
  const combo = ev => (ev.ctrlKey || ev.metaKey) && ev.shiftKey;
  const bajoPuntero = (x, y) => { const e = document.elementFromPoint(x, y); return e && e !== host && !host.contains(e) && e !== document.documentElement ? e : null; };
  function resaltar() {
    const el = objetivo;
    if (!el || !el.isConnected) { marco.classList.remove('visible'); return; }
    const r = el.getBoundingClientRect();
    Object.assign(marco.style, { left: r.left + 'px', top: r.top + 'px', width: Math.max(r.width, 4) + 'px', height: Math.max(r.height, 4) + 'px' });
    marco.classList.toggle('abajo', r.top < 28);
    marco.classList.add('visible');
    const p = pistasResumen(el);
    rotulo.textContent = p;
  }
  function pistasResumen(el) {
    const rol = rolDe(el), n = corto(nombreDe(el), 40), c = (() => { try { return componenteDe(el); } catch (_) { return null; } })();
    return (ROLES[rol] || el.tagName.toLowerCase()) + (n ? ': ' + n : '') + (c ? ' · ' + c.nombre : '');
  }
  function lado() { if (!objetivo) return; const r = objetivo.getBoundingClientRect(); host.dataset.lado = r.left + r.width / 2 > innerWidth / 2 ? 'izq' : 'der'; }
  function mirar(el) { objetivo = el; resaltar(); }
  function quitarResalte() { if (elegido || senalando || tecla) return; objetivo = null; base = null; subidas = []; marco.classList.remove('visible'); }
  function senalar(si) {
    senalando = si; botonSenalar.setAttribute('aria-pressed', String(si));
    document.documentElement.style.cursor = si ? 'crosshair' : '';
    if (si) { abrirPanel(); ayudaSenalar.textContent = 'Haz clic en el elemento que quieres comentar. Alt+↑ sube al contenedor; Esc cancela.'; }
    else { ayudaSenalar.textContent = 'Pulsa «Señalar» o haz Ctrl+Mayús+clic sobre un elemento de la aplicación. Alt+↑ sube al contenedor.'; quitarResalte(); }
  }
  function describir(s) {
    donde.replaceChildren();
    const b = document.createElement('b'); b.textContent = s.resumen;
    donde.append(b, ' · ' + s.pantalla.ruta + (s.componente ? ' · ' + s.componente.cadena.slice(-3).join(' › ') + (s.componente.archivo ? ' (' + s.componente.archivo + (s.componente.linea ? ':' + s.componente.linea : '') + ')' : '') : ''));
  }
  function ponerSitio(s) {   // enseña las pistas ya y, cuando se sepan, sus líneas
    sitio = s; describir(s);
    if (s.componente && porResolver.has(s.componente)) lineasDe(s).then(() => { if (sitio === s) { describir(s); if (area.value) guardarBorrador(); } });
  }
  function elegir(el, borrador) {
    elegido = el; objetivo = el; senalar(false);
    ponerSitio(borrador ? borrador.sitio : pistasDe(el)); resaltar(); lado();
    form.hidden = false; abrirPanel(); estadoEl.textContent = ''; copiarB.hidden = true; enviarB.disabled = false; area.readOnly = false;
    if (borrador) area.value = borrador.texto || '';
    else if (!area.value) area.value = '';
    area.focus({ preventScroll: true });
  }
  function cerrarForm(borrar) {
    elegido = null; sitio = null; form.hidden = true; area.value = '';
    if (borrar !== false) borrarBorrador();
    objetivo = null; base = null; subidas = []; marco.classList.remove('visible');
  }
  function subir() {
    const el = objetivo || elegido;
    if (!el) return false;
    const p = el.parentElement;
    if (!p || p === document.documentElement || p === host) return true;
    subidas.push(el); mirar(p);
    if (elegido) { elegido = p; ponerSitio(pistasDe(p)); lado(); guardarBorrador(); }
    return true;
  }
  function bajar() {
    const el = subidas.pop();
    if (!el) return !!(objetivo || elegido);
    mirar(el);
    if (elegido) { elegido = el; ponerSitio(pistasDe(el)); lado(); guardarBorrador(); }
    return true;
  }
  const alMover = ev => {
    raton = { x: ev.clientX, y: ev.clientY };
    if (elegido || dentroDelKit(ev)) return;
    if (!(senalando || combo(ev))) { tecla = false; quitarResalte(); return; }
    tecla = !senalando;
    const el = bajoPuntero(ev.clientX, ev.clientY);
    if (el && el !== base) { base = el; subidas = []; mirar(el); }
  };
  // Mientras se señala, la aplicación no recibe el ratón: ni el clic ni lo que lo precede.
  const traga = ev => { if (dentroDelKit(ev) || elegido) return; if (senalando || combo(ev)) { ev.preventDefault(); ev.stopPropagation(); ev.stopImmediatePropagation(); } };
  const alClic = ev => {
    if (dentroDelKit(ev) || ev.button !== 0) return;
    if (!(senalando || combo(ev))) return;
    ev.preventDefault(); ev.stopPropagation(); ev.stopImmediatePropagation();
    const el = objetivo && objetivo.isConnected && objetivo.contains(ev.target) ? objetivo : (bajoPuntero(ev.clientX, ev.clientY) || ev.target);
    if (el && el.nodeType === 1) elegir(el);
  };
  const alTeclear = ev => {
    if (ev.type === 'keyup') { if (!combo(ev)) { tecla = false; quitarResalte(); } return; }
    if (combo(ev) && raton && !elegido && !senalando) { tecla = true; const el = bajoPuntero(raton.x, raton.y); if (el) { base = el; mirar(el); } }
    if (ev.altKey && (ev.key === 'ArrowUp' || ev.key === 'ArrowDown') && (objetivo || elegido)) {
      ev.preventDefault(); ev.stopPropagation();
      if (ev.key === 'ArrowUp') subir(); else bajar();
      return;
    }
    if (ev.key === 'Escape') {
      if (elegido) { ev.preventDefault(); ev.stopPropagation(); cerrarForm(); lanzador.focus({ preventScroll: true }); }
      else if (senalando || tecla) { ev.preventDefault(); ev.stopPropagation(); tecla = false; senalar(false); quitarResalte(); }
      else if (!panel.hidden && dentroDelKit(ev)) { ev.preventDefault(); cerrarPanel(); }
    }
  };
  let marcoPendiente = 0;
  const alDesplazar = () => { if (!objetivo || marcoPendiente) return; marcoPendiente = requestAnimationFrame(() => { marcoPendiente = 0; resaltar(); }); };

  // ── El borrador: lo que se escribe, en el navegador, por si la página se recarga ──
  const CLAVE_BORRADOR = 'sf-aplicacion-borrador:' + RUTA;
  let tBorrador = 0;
  function guardarBorrador() { clearTimeout(tBorrador); tBorrador = setTimeout(() => { try { if (sitio) localStorage.setItem(CLAVE_BORRADOR, JSON.stringify({ texto: area.value, sitio, ts: Date.now() })); } catch (_) {} }, 250); }
  function borrarBorrador() { clearTimeout(tBorrador); try { localStorage.removeItem(CLAVE_BORRADOR); } catch (_) {} }
  function leerBorrador() { try { const b = JSON.parse(localStorage.getItem(CLAVE_BORRADOR)); return b && b.sitio && (b.texto || '').length ? b : null; } catch (_) { return null; } }

  // ── Enviar ──
  async function enviar() {
    const texto = area.value.trim();
    if (!texto || enviarB.disabled) { if (!texto) estadoEl.textContent = 'Escribe algo antes de enviar.'; return; }
    const c = { texto, sitio, ts: Date.now(), ref: N.nuevaRef() };
    enviarB.disabled = true; area.readOnly = true; estadoEl.textContent = 'Enviando…';
    await Promise.race([lineasDe(c.sitio), new Promise(ok => setTimeout(ok, ESPERA_LINEAS))]);   // si tarda, sale sin línea
    const r = await N.enviar(c);
    pintarLista();
    if (r === 'ok') { estadoEl.textContent = 'Enviado a Claude.'; borrarBorrador(); setTimeout(() => { if (elegido && sitio === c.sitio) cerrarForm(false); }, 700); return; }
    borrarBorrador();
    copiarB.hidden = false; copiarB.onclick = () => N.copiar(N.mensaje(c), estadoEl);
    estadoEl.textContent = r === 'caducada' ? 'Esta aplicación ya no está conectada: ábrela de nuevo desde Claude. Tu comentario queda guardado aquí; cópialo si quieres.'
      : r === 'error' ? 'No se ha podido enviar. Tu comentario queda guardado aquí y se reintenta.'
      : 'Sin conexión con la sesión de Claude: tu comentario queda guardado y se envía al reconectar.';
  }

  // ── La lista de comentarios ──
  function estadoDe(c, pendiente) { return pendiente ? 'Sin enviar' : c.estado === 'en-curso' ? 'En curso' : c.respuesta ? 'Resuelto' : 'Enviado'; }
  function irA(c) {
    let el = null;
    try { if (c.sitio && c.sitio.selector) el = document.querySelector(c.sitio.selector); } catch (_) {}
    if (!el) { try { if (c.sitio && c.sitio.ruta) el = document.querySelector(c.sitio.ruta); } catch (_) {} }
    if (!el) { estadoEl.textContent = 'No lo encuentro en esta pantalla' + (c.sitio && c.sitio.pantalla ? ' (era ' + c.sitio.pantalla.ruta + ').' : '.'); form.hidden = !elegido && form.hidden; return; }
    el.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    mirar(el); setTimeout(() => { if (objetivo === el && !elegido) { objetivo = null; marco.classList.remove('visible'); } }, 1800);
  }
  function pintarLista() {
    const pend = N.pendientes, env = N.enviados;
    const todos = [...pend.map(c => ({ c, pendiente: true })), ...env.slice().reverse().map(c => ({ c, pendiente: false }))];
    lista.replaceChildren();
    for (const { c, pendiente } of todos) {
      const li = document.createElement('li'), e = estadoDe(c, pendiente);
      const lin = document.createElement('div'), chip = document.createElement('span'), txt = document.createElement('span');
      lin.className = 'lin'; chip.className = 'chip ' + { 'Sin enviar': 'sin-enviar', 'En curso': 'en-curso', Resuelto: 'resuelto', Enviado: 'enviado' }[e]; chip.textContent = e;
      txt.className = 'txt'; txt.textContent = corto(c.texto, 140); lin.append(chip, txt);
      const ir = document.createElement('button'); ir.type = 'button'; ir.className = 'ir';
      ir.textContent = (c.sitio && c.sitio.resumen) || 'elemento'; ir.title = 'Ir a este elemento'; ir.addEventListener('click', () => irA(c));
      li.append(lin, ir);
      if (c.respuesta) { const p = document.createElement('p'); p.className = 'resp'; p.textContent = 'Claude: ' + c.respuesta; li.append(p); }
      const x = document.createElement('button'); x.type = 'button'; x.className = 'quitar'; x.textContent = '×';
      x.title = 'Quitar de la lista (no deshace nada en Claude)'; x.setAttribute('aria-label', 'Quitar el comentario: ' + corto(c.texto, 40));
      x.addEventListener('click', () => N.quitar([c]));
      li.append(x); lista.append(li);
    }
    vacio.hidden = todos.length > 0;
    const abiertos = todos.filter(t => t.pendiente || !t.c.respuesta || t.c.estado === 'en-curso').length;
    cuenta.hidden = !abiertos; cuenta.textContent = String(abiertos);
  }

  // ── Los avisos de Claude y el estado de la conexión ──
  const CLAVE_AVISO = 'sf-aplicacion-aviso:' + RUTA;
  // El envío que espera respuesta, como en los documentos («Claude está con ello»): lo anota comentarios.js al enviar y lo cierra el
  // primer aviso que no sea «en curso». Un aviso sin «para» solo va a un comentario si hay uno; si no, sale en la ventanita.
  const CLAVE_ESPERA = 'sf-comentario-enviado:' + RUTA;
  const envio = {
    get hay() { try { return !!sessionStorage.getItem(CLAVE_ESPERA); } catch (_) { return false; } },
    empezar() { try { sessionStorage.setItem(CLAVE_ESPERA, String(Date.now())); } catch (_) {} },
    acabar() { try { sessionStorage.removeItem(CLAVE_ESPERA); } catch (_) {} },
  };
  try { if (Date.now() - Number(sessionStorage.getItem(CLAVE_ESPERA) || 0) >= RECIENTE) envio.acabar(); } catch (_) {}
  let ultimoAviso = null, conectada = null, reintentoTimer = 0;
  try { const v = localStorage.getItem(CLAVE_AVISO); if (v !== null) ultimoAviso = Number(v) || 0; } catch (_) {}
  function emitir(c, motivo) {
    const estado = c ? 'conectada' : motivo === 'token' ? 'caducada' : 'reconectando';
    const texto = c ? 'Conectada a la sesión de Claude' : motivo === 'token' ? 'La aplicación ya no está conectada: ábrela de nuevo desde Claude' : 'Sin conexión con la sesión de Claude: los comentarios se guardan y se envían al reconectar';
    led.dataset.estado = estado; led.title = texto; led.setAttribute('aria-label', texto); lanzador.title = texto;
    if (c === conectada) return;
    const antes = conectada; conectada = c;
    document.dispatchEvent(new CustomEvent('sf-conexion', { detail: { conectada: c, motivo: motivo || '' } }));
    if (c && antes === false && N.pendientes.length) N.reintentar();   // al reconectar, lo guardado sale solo
  }
  function avisos(lista) {
    const todos = Array.isArray(lista) ? lista : [];
    if (ultimoAviso === null) { ultimoAviso = todos.length ? todos[todos.length - 1].id : 0; try { localStorage.setItem(CLAVE_AVISO, String(ultimoAviso)); } catch (_) {} return; }   // los de antes de abrir no cuentan
    let cambia = false;
    for (const av of todos.filter(x => x.id > ultimoAviso)) {
      ultimoAviso = av.id;
      const automatico = av.texto === AVISO_EMPIEZA || /^Claude ha acabado/.test(av.texto);
      document.dispatchEvent(new CustomEvent('sf-aviso', { detail: { destino: av.para === 'comentario' ? 'comentarios' : '', ref: av.ref || '', texto: av.texto, automatico, estado: av.estado || '' } }));
      const suyo = av.para === 'comentario' || (!av.para && envio.hay);
      if (av.texto === AVISO_EMPIEZA) continue;                   // sigue en marcha
      if (av.estado === 'en-curso') envio.empezar(); else envio.acabar();
      if (automatico) continue;
      if (!suyo) { avisoGeneral.textContent = 'Claude: ' + av.texto; avisoGeneral.hidden = false; continue; }
      const todosC = [...N.enviados, ...N.pendientes];
      const c = (av.ref && todosC.find(x => x.ref === av.ref)) || [...todosC].reverse().find(x => !x.respuesta) || [...todosC].reverse().find(x => x.estado === 'en-curso');
      if (!c) continue;
      c.respuesta = av.texto;
      // Como en los documentos: sin estado, resuelto, salvo que ya esté en curso; ese lo resuelve el aviso de Claude al acabar.
      if (av.estado === 'en-curso') { c.estado = 'en-curso'; c.tCurso = Date.now(); } else if (av.estado === 'resuelto' || c.estado !== 'en-curso') delete c.estado;
      cambia = true;
    }
    try { localStorage.setItem(CLAVE_AVISO, String(ultimoAviso)); } catch (_) {}
    if (cambia) { N.guardar(); N.guardarEnviados(); pintarLista(); }
  }
  async function consultar() {
    clearTimeout(reintentoTimer);
    let espera = document.hidden ? CADA_OCULTA : CADA;
    try {
      const r = await fetch(SF.estado || '/sf/estado', { headers: { 'X-SF-Token': SF.token }, cache: 'no-store' });
      if (r.status === 401) emitir(false, 'token');
      else { const e = r.ok ? await r.json() : {}; emitir(true); avisos(e.avisos); }
    } catch (_) { emitir(false); }
    reintentoTimer = setTimeout(consultar, espera);
  }

  // ── Abrir y cerrar ──
  function abrirPanel() { panel.hidden = false; lanzador.setAttribute('aria-expanded', 'true'); pintarLista(); }
  function cerrarPanel() { if (elegido) return; senalar(false); panel.hidden = true; lanzador.setAttribute('aria-expanded', 'false'); }

  lanzador.addEventListener('click', () => { if (panel.hidden) abrirPanel(); else cerrarPanel(); });
  q('.cerrar').addEventListener('click', cerrarPanel);
  botonSenalar.addEventListener('click', () => { if (elegido) cerrarForm(); senalar(!senalando); });
  enviarB.addEventListener('click', enviar);
  q('.cancelar').addEventListener('click', () => { cerrarForm(); lanzador.focus({ preventScroll: true }); });
  area.addEventListener('input', guardarBorrador);
  area.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); enviar(); } });
  N.alCambiar.push(pintarLista);

  for (const t of ['pointerdown', 'mousedown', 'mouseup', 'pointerup', 'dblclick', 'auxclick', 'contextmenu']) window.addEventListener(t, traga, true);
  window.addEventListener('click', alClic, true);
  window.addEventListener('mousemove', alMover, true);
  window.addEventListener('keydown', alTeclear, true);
  window.addEventListener('keyup', alTeclear, true);
  window.addEventListener('scroll', alDesplazar, true);
  window.addEventListener('resize', alDesplazar);
  window.addEventListener('blur', () => { tecla = false; quitarResalte(); });

  function montar() {
    document.documentElement.appendChild(host);
    N.reanudar(); pintarLista();
    setTimeout(consultar, 400);
    const b = leerBorrador();   // lo que se estaba escribiendo cuando la página se recargó
    if (b) {
      let el = null;
      try { el = b.sitio.selector && document.querySelector(b.sitio.selector); } catch (_) {}
      elegir(el || document.body, b);
      if (!el) { objetivo = null; marco.classList.remove('visible'); }
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', montar, { once: true }); else montar();
  window.sfAplicacion = { VERSION, host, pistas: pistasDe, lineas: lineasDe, componente: componenteDe, desdePila, senalar, abrir: abrirPanel, cerrar: cerrarPanel, enviar,
    get conectada() { return conectada; }, get elegido() { return elegido; } };
})();
