/* Kit de comentarios para una aplicación web en marcha (tareas 557 y 558, decisiones 537 y 567; informe «Comentar una aplicación web
 * en marcha»). sf_proxy lo sirve en /__sf/kit.js: primero la línea que pone window.SF (congelado)
 *   { token, pagina, ruta, aplicacion, api: '/api/', acuses: '/sf/acuses', estado: '/sf/estado',
 *   procedencia: '/sf/procedencia', movil: '/sf/movil', deQuien (solo en la web en caliente, tarea 598), ultimo, comentarios (si hay, el
 *   estado de cada uno, tarea 530) },
 * después kit_documentos/comentarios.js (en una aplicación solo deja window.sfComentariosNucleo: el envío con numeración, el
 * borrador en el navegador y el reintento al reconectar, los mismos de los documentos) y, al final, este archivo. El proxy mete
 * <script src="/__sf/kit.js"> al principio de <head>: corre antes que la aplicación y antes de que exista <body>, así que lo que
 * toca el DOM espera a DOMContentLoaded. Sin window.SF, o sin SF.aplicacion, no hace nada.
 *
 * Pone una ventanita propia en un shadow DOM (no choca con los estilos de la aplicación, ni ella con los suyos; los estilos van
 * aquí dentro): el botón de comentar, la lista de comentarios con su estado y la respuesta de Claude, y el formulario. El modo
 * señalar: Ctrl+Mayús+clic (Cmd+Mayús+clic) o el botón «Señalar»; resalta el elemento bajo el ratón, Alt+↑ sube al contenedor
 * (Alt+↓ vuelve), Esc sale. El panel y el botón se mueven arrastrando (el panel por su cabecera, y su esquina cambia su tamaño) y
 * recuerdan su sitio. De cada elemento recoge varias pistas: la pantalla, el elemento y su papel accesible, atributos
 * estables, selector, texto cercano y, con React en desarrollo, la cadena de componentes y el archivo, con su línea si se sabe la
 * del original (tarea 566: con React 19, por el mapa de fuentes del módulo, al elegir el elemento). Los avisos de Claude
 * (para = comentario, ref, estado) los lee de SF.estado cada pocos segundos. Al pie del panel dice de qué carpeta, rama y tarea es la
 * pantalla y a dónde va la API (SF.procedencia, tarea 577), y avisa una vez por sesión si la API no está en localhost. El
 * botón «Ver en el móvil» (SF.movil, tarea 578) abre y cierra una entrada en la red local, y enseña su código QR; esa entrada da la
 * aplicación sin este kit. En la web en caliente (tarea 598: develop y todas las tareas en curso a la vez), el pie dice qué tareas se
 * ven y cuáles se han quedado fuera, y cada comentario dice de qué tarea en curso es el elemento, solo si es seguro (SF.deQuien). No sale
 * al imprimir. Expone window.sfAplicacion. */
(function () {
  const SF = window.SF && typeof window.SF === 'object' && typeof window.SF.token === 'string' && window.SF.aplicacion && location.protocol.startsWith('http') ? window.SF : null;
  if (!SF || window.sfAplicacion) return;
  const N = window.sfComentariosNucleo;
  if (!N) { try { console.warn('[SF] El kit de la aplicación necesita comentarios.js antes que él.'); } catch (_) {} return; }
  const VERSION = '1.8.0', MAX = 4000, CADA = 3000, CADA_OCULTA = 10000, ESPERA_LINEAS = 1500, CADA_ORIGEN = 5000, AVISO_LEIDO = 8000, RECIENTE = 3 * 60 * 1000;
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
      if (m && !SIN_ARCHIVO.test(m[1])) return { archivo: normalizar(m[1]), ruta: m[1].replace(/^[a-z][a-z-]*:\/\/[^/]*/i, '').replace(/[?#].*$/, ''), linea: 0, servido: { url: m[1], linea: Number(m[2]), columna: Number(m[3]) } };
    }
    return null;
  }
  function fuenteDe(f) {
    if (!f) return null;
    try {
      if (f._debugSource && f._debugSource.fileName) return { archivo: normalizar(f._debugSource.fileName), ruta: f._debugSource.fileName, linea: f._debugSource.lineNumber || 0 };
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
    const comp = { nombre: dueno.nombre, archivo: propia ? propia.archivo : '', ruta: propia ? propia.ruta : '', linea: propia ? propia.linea : 0, dentroDe: padre,
      cadena: cercanos.map(c => c.nombre), archivos };
    if (propia && propia.servido) faltan.push({ servido: propia.servido, poner: n => { comp.linea = n; if (archivos[comp.nombre]) archivos[comp.nombre] = propia.archivo + ':' + n; } });
    if (faltan.length) porResolver.set(comp, { faltan, promesa: null });
    return comp;
  }

  // De qué tarea en curso es el elemento, en la web en caliente: lo dice sf_proxy por el archivo y la línea, y solo si es seguro.
  async function tareaDe(s) {
    const c = s && s.componente;
    if (!SF.deQuien || !c || !c.ruta || s.tarea) return s;
    try {
      const r = await fetch(SF.deQuien + '?archivo=' + encodeURIComponent(c.ruta) + '&linea=' + (c.linea || 0), { headers: { 'X-SF-Token': SF.token }, cache: 'no-store' });
      const t = r.ok ? (await r.json()).tarea : null;
      if (t) s.tarea = t;
    } catch (_) {}
    return s;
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
    const t = s.tarea, otras = viendo ? viendo.tareas.filter(x => !x.retoques) : [];
    if (t && t.id && !t.retoques) lineas.push('De la tarea ' + t.id + ' («' + t.texto + '»), en curso: ' + (t.por === 'linea' ? 'esa línea' : 'ese archivo') + ' lo trae su rama y aún no está en develop. El cambio va a esa tarea, no a la de retoques.');
    else if (t && t.id) lineas.push('Es de la tarea de retoques (' + t.id + ').');
    else if (!t && otras.length) lineas.push('En la pantalla se ven a la vez varias tareas en curso (' + otras.map(x => x.id).join(', ') + '), y no se sabe si este elemento es de alguna: míralo antes de cambiarlo.');
    if (s.cerca) lineas.push('Texto cercano: «' + s.cerca + '»' + (s.tituloCercano ? ' (título más próximo: «' + s.tituloCercano + '»)' : ''));
    if (s.selector) lineas.push('Selector: `' + s.selector + '`');
    const attrs = Object.entries(s.atributos || {}).map(([k, v]) => k + '="' + v + '"').join(' ');
    if (attrs) lineas.push('Atributos: ' + attrs);
    if (el.etiqueta) lineas.push('Elemento: <' + el.etiqueta + '>' + (el.rol ? ', papel ' + el.rol : '') + (el.nombre ? ', nombre «' + el.nombre + '»' : '') + ', ' + el.tamano + ' px en una ventana de ' + (s.pantalla ? s.pantalla.ventana : '?') + '.');
    if (comp && comp.cadena.length) lineas.push('Componentes de React: ' + comp.cadena.join(' › ') + (Object.keys(comp.archivos).length ? ' (archivos: ' + Object.entries(comp.archivos).map(([k, v]) => k + ' = ' + v).join('; ') + (Object.values(comp.archivos).some(v => /:\d+$/.test(v)) ? '; la línea es aproximada' : '') + ')' : '') + '.');
    lineas.push('Es un comentario del propietario sobre ese elemento de la aplicación (referencia ' + (c.ref || '?') + '): respóndele o, si pide un cambio, aplícalo (los cambios van como pasos de una sola tarea, según la orquestación).');
    if (c.ref) lineas.push('Para contestarle en la página, usa mcp__sf__abrir_pagina con la url «' + SF.aplicacion + '», un «aviso» corto, «para» = comentario, «ref» = ' + c.ref + ' y «estado» = en-curso, con «estimacion» = los minutos que calculas («2», «5-10»), al empezar el cambio y resuelto al acabarlo.');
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
    .lanzador { position: fixed; right: 16px; bottom: 16px; touch-action: none; display: flex; align-items: center; gap: .5rem; padding: .5rem .9rem; cursor: pointer; font-weight: 700; font-size: 13px;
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
    .cab { display: flex; align-items: center; gap: .5rem; padding: .55rem .75rem .55rem 2rem; border-bottom: 1px solid #34343f; cursor: grab; touch-action: none; user-select: none; -webkit-user-select: none; }
    .cab button { cursor: pointer; }
    .agarre { position: absolute; left: 0; top: 0; z-index: 1; width: 26px; height: 26px; padding: 0; border: 0; border-radius: 0; cursor: nwse-resize; touch-action: none; background: linear-gradient(135deg, #ff5a36 0 50%, transparent 50%); }
    .cab h2 { margin: 0; flex: 1; font-size: 14px; font-weight: 750; }
    button { font: inherit; font-size: 13px; font-weight: 700; cursor: pointer; padding: .3rem .8rem; color: inherit; background: transparent; border: 1.5px solid #8a8a99; border-radius: 6px; }
    button.principal { background: #ff5a36; border-color: #ff5a36; color: #fff; }
    button[aria-pressed="true"] { background: #ff5a36; border-color: #ff5a36; }
    button:disabled { opacity: .5; cursor: default; }
    .cuerpo { min-height: 0; overflow-y: auto; padding: .6rem .75rem .75rem; display: grid; gap: .6rem; }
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
    .nota { margin: 0; font-size: 12px; font-weight: 700; color: #ffd6a8; overflow-wrap: anywhere; }
    .resp, .general { margin: .3rem 0 0; font-size: 12px; color: #b9f3d6; overflow-wrap: anywhere; }
    .va { margin: .3rem 0 0; font-size: 12px; overflow-wrap: anywhere; }
    .quitar { position: absolute; top: .2rem; right: .25rem; padding: 0 .4rem; border: 0; font-size: 16px; line-height: 1.2; opacity: .7; }
    .origen { flex: none; font-size: 12px; border-top: 1px solid #34343f; }
    .origen summary { padding: .4rem .75rem; cursor: pointer; overflow-wrap: anywhere; }
    .origen summary:focus-visible { outline: 3px solid #ffb199; outline-offset: -3px; }
    .origen .fuera { color: #ffc46b; font-weight: 700; }
    .origen dl { margin: 0; padding: 0 .75rem .55rem; display: grid; grid-template-columns: auto 1fr; gap: .2rem .6rem; max-height: 11rem; overflow-y: auto; }
    .origen dt { opacity: .7; } .origen dd { margin: 0; overflow-wrap: anywhere; } .origen small { display: block; font-size: 11px; opacity: .75; }
    .fuera-aviso { position: fixed; width: min(21rem, calc(100vw - 16px)); padding: .6rem .75rem; pointer-events: auto; font: 13px/1.4 system-ui, -apple-system, 'Segoe UI', sans-serif; color: #f4f4f6;
      background: #1c1c24; border: 1.5px solid #f5a524; border-radius: 10px; box-shadow: 0 10px 32px rgba(0, 0, 0, .4); }
    .fuera-aviso p { margin: 0 0 .5rem; overflow-wrap: anywhere; } .fuera-aviso b { display: block; color: #ffc46b; }
    .movil { flex: none; display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; padding: .45rem .75rem; border-top: 1px solid #34343f; }
    .movil p { flex: 1 1 100%; margin: 0; font-size: 12px; color: #ffd6a8; overflow-wrap: anywhere; }
    .en-red, .sin-ver { padding: 0 .45rem; font-size: 11px; color: #111; background: #f5a524; border-radius: 999px; }
    .qr { position: fixed; width: min(21rem, calc(100vw - 16px)); max-height: calc(100vh - 16px); overflow-y: auto; padding: .7rem .8rem; pointer-events: auto; font: 13px/1.4 system-ui, -apple-system, 'Segoe UI', sans-serif; color: #f4f4f6;
      background: #1c1c24; border: 1.5px solid #f5a524; border-radius: 10px; box-shadow: 0 10px 32px rgba(0, 0, 0, .4); }
    .qr:focus { outline: none; } .qr h2 { margin: 0 0 .5rem; font-size: 14px; } .qr p { margin: .5rem 0; overflow-wrap: anywhere; } .qr small { display: block; font-size: 11px; opacity: .8; }
    .qr svg { display: block; width: min(13rem, 100%); margin: 0 auto; background: #fff; border-radius: 6px; } .qr .va { color: #ffc46b; font-weight: 700; }
    @media print { :host { display: none !important; } }
    @media (prefers-reduced-motion: no-preference) { .panel { animation: entra .18s ease-out; } @keyframes entra { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } } }
  ` + '</style>' +
    '<div class="marco" aria-hidden="true"><span class="rotulo"></span></div>' +
    '<button type="button" class="lanzador" aria-expanded="false" aria-label="Comentar esta aplicación a Claude"><span class="led" data-estado="conectada" role="img"></span><span>Comentar</span><span class="cuenta" hidden>0</span><span class="en-red" title="Se puede ver desde la red local" hidden>en el móvil</span><span class="sin-ver" hidden></span></button>' +
    '<section class="panel" role="region" aria-label="Comentarios de la aplicación para Claude" hidden>' +
      '<button type="button" class="agarre" aria-label="Cambiar el tamaño de la ventana" title="Arrastra para cambiar el tamaño · Flechas: tamaño · Mayús+flechas: mover · Inicio: volver al sitio inicial"></button>' +
      '<div class="cab" title="Arrastra para mover la ventana · Doble clic: volver al sitio inicial"><h2>Comentarios</h2><button type="button" class="senalar" aria-pressed="false" title="Señalar un elemento de la aplicación (también Ctrl+Mayús+clic)">Señalar</button><button type="button" class="cerrar" aria-label="Cerrar" title="Cerrar">×</button></div>' +
      '<div class="cuerpo"><p class="ayuda ayuda-senalar">Pulsa «Señalar» o haz Ctrl+Mayús+clic sobre un elemento de la aplicación. Alt+↑ sube al contenedor.</p>' +
      '<div class="form" hidden><p class="donde"></p><textarea rows="5" maxlength="' + MAX + '" aria-label="Tu comentario" placeholder="Escribe tu comentario para Claude"></textarea>' +
        '<p class="estado" role="status" aria-live="polite"></p>' +
        '<div class="botones"><button type="button" class="principal enviar">Enviar</button><button type="button" class="copiar" hidden>Copiar</button><button type="button" class="cancelar">Cancelar</button></div>' +
        '<p class="ayuda">Ctrl+Intro envía · Alt+↑ sube al contenedor · Esc cierra</p></div>' +
      '<p class="general" role="status" aria-live="polite" hidden></p><p class="nota" role="status" aria-live="polite" hidden></p>' +
      '<ol class="lista" aria-label="Comentarios de esta aplicación"></ol><p class="vacio" hidden>Aún no hay comentarios.</p></div>' +
      '<details class="origen" hidden><summary></summary><dl></dl></details>' +
      '<div class="movil" hidden><button type="button" class="ver-movil" aria-pressed="false">Ver en el móvil</button><button type="button" class="ver-qr" hidden>Ver el código</button><p role="status" aria-live="polite" hidden></p></div></section>' +
    '<div class="fuera-aviso" role="status" aria-live="polite" hidden></div>' +
    '<section class="qr" role="dialog" aria-label="Ver en el móvil" tabindex="-1" hidden></section>';
  const q = s => raiz.querySelector(s);
  const marco = q('.marco'), rotulo = q('.rotulo'), lanzador = q('.lanzador'), panel = q('.panel'), cuenta = q('.cuenta'), led = q('.led');
  const botonSenalar = q('.senalar'), form = q('.form'), donde = q('.donde'), area = q('textarea'), estadoEl = q('.estado');
  const enviarB = q('.enviar'), copiarB = q('.copiar'), lista = q('.lista'), vacio = q('.vacio'), avisoGeneral = q('.general'), nota = q('.nota'), agarre = q('.agarre'), cab = q('.cab'), ayudaSenalar = q('.ayuda-senalar');
  const origen = q('.origen'), avisoFuera = q('.fuera-aviso');
  const movil = q('.movil'), verMovil = q('.ver-movil'), verQR = q('.ver-qr'), notaMovil = movil.querySelector('p'), enRed = q('.en-red'), sinVer = q('.sin-ver'), ventanaQR = q('.qr');

  // ── Mover y cambiar de tamaño ──
  // Como la ventana del kit de documentos: el panel se mueve por su cabecera, con ratón o con el dedo, y no sale de la pantalla; su
  // esquina de arriba a la izquierda le cambia el tamaño (crece hacia donde tiene sitio: el panel nace abajo a la derecha). El botón
  // flotante también se mueve; arrastrar no cuenta como pulsar. Se recuerda en el navegador; un sitio guardado que ya no cabe se
  // enseña ajustado (sin perder el guardado) y se vuelve a ajustar al cambiar la ventana. Alternativa sin arrastrar: en la esquina,
  // flechas (tamaño) y Mayús+flechas (mover); en el botón, Mayús+flechas. Doble clic en la cabecera, o Inicio, vuelve al sitio inicial.
  const MARGEN = 8, MIN_ANCHO = 260, MIN_ALTO = 200, PASO = 16, UMBRAL = 5, DOBLE = 400;
  const CLAVE_PANEL = 'sf-aplicacion-panel:' + RUTA, CLAVE_LANZADOR = 'sf-aplicacion-lanzador:' + RUTA;
  const entre = (v, a, b) => Math.max(a, Math.min(v, b));   // si no cabe (b < a), gana a
  function leerSitio(clave) { try { const s = JSON.parse(localStorage.getItem(clave)); return s && Number.isFinite(s.x) && Number.isFinite(s.y) ? s : null; } catch (_) { return null; } }
  function guardarSitio(clave, s) { try { if (s) localStorage.setItem(clave, JSON.stringify(s)); else localStorage.removeItem(clave); } catch (_) {} }
  let sitioPanel = leerSitio(CLAVE_PANEL), sitioLanzador = leerSitio(CLAVE_LANZADOR);   // {x, y[, w, h]} en px; null = el de origen
  function colocarPanel(fijar) {   // fijar: lo que se ve pasa a ser lo guardado (tras mover o cambiar de tamaño)
    const s = sitioPanel;
    if (!s) { for (const k of ['left', 'top', 'right', 'bottom', 'width', 'height', 'maxHeight']) panel.style[k] = ''; return; }
    if (panel.hidden) return;
    const ancho = innerWidth - 2 * MARGEN, alto = innerHeight - 2 * MARGEN;
    const w = Number.isFinite(s.w) && Number.isFinite(s.h) ? entre(s.w, Math.min(MIN_ANCHO, ancho), ancho) : 0, h = w ? entre(s.h, Math.min(MIN_ALTO, alto), alto) : 0;
    Object.assign(panel.style, { right: 'auto', bottom: 'auto', width: w ? w + 'px' : '', height: h ? h + 'px' : '', maxHeight: h ? 'none' : '' });
    const r = panel.getBoundingClientRect(), x = entre(s.x, MARGEN, innerWidth - r.width - MARGEN), y = entre(s.y, MARGEN, innerHeight - r.height - MARGEN);   // con decimales, offsetHeight se queda corto
    panel.style.left = x + 'px'; panel.style.top = y + 'px';
    if (fijar) Object.assign(s, { x, y }, w ? { w, h } : {});
  }
  function colocarLanzador(fijar) {
    const s = sitioLanzador;
    if (!s) { for (const k of ['left', 'top', 'right', 'bottom']) lanzador.style[k] = ''; return; }
    const x = entre(s.x, MARGEN, innerWidth - lanzador.offsetWidth - MARGEN), y = entre(s.y, MARGEN, innerHeight - lanzador.offsetHeight - MARGEN);
    Object.assign(lanzador.style, { right: 'auto', bottom: 'auto', left: x + 'px', top: y + 'px' });
    if (fijar) Object.assign(s, { x, y });
    colocarAviso();
  }
  function ajustarPanel(c) {
    if (!sitioPanel) { const r = panel.getBoundingClientRect(); sitioPanel = { x: r.left, y: r.top }; }
    Object.assign(sitioPanel, c); colocarPanel(true);
  }
  function ajustarLanzador(c) {
    if (!sitioLanzador) { const r = lanzador.getBoundingClientRect(); sitioLanzador = { x: r.left, y: r.top }; }
    Object.assign(sitioLanzador, c); colocarLanzador(true);
  }
  function tamano(der, aba, w, h) {   // la esquina de arriba a la izquierda cambia; la de abajo a la derecha se queda
    w = entre(w, Math.min(MIN_ANCHO, innerWidth - 2 * MARGEN), der - MARGEN); h = entre(h, Math.min(MIN_ALTO, innerHeight - 2 * MARGEN), aba - MARGEN);
    ajustarPanel({ w, h, x: der - w, y: aba - h });
  }
  function restablecer() {
    sitioPanel = sitioLanzador = null; guardarSitio(CLAVE_PANEL, null); guardarSitio(CLAVE_LANZADOR, null); colocarPanel(); colocarLanzador();
  }
  // Un arrastre con ratón o dedo. empieza(ev) da el estado del gesto (o null si ese punto no arrastra), mueve(estado, dx, dy) lo sigue
  // y acaba(estado) lo guarda; toque(), si lo hay, es para el que no llega a mover. La aplicación no ve nada de esto: ni los
  // pointer* ni los mouse* (se cancela el pointerdown, y el navegador no los manda) ni el clic con que acaba, y no se selecciona
  // texto. Devuelve «¿acaba de arrastrarse?», para que el botón no cuente el arrastre como una pulsación.
  function gesto(asa, empieza, mueve, acaba, toque) {
    let fin = 0;
    asa.addEventListener('pointerdown', ev => {
      if (ev.button !== 0) return;
      const est = empieza(ev);
      if (!est) return;
      ev.preventDefault(); ev.stopPropagation();
      const x0 = ev.clientX, y0 = ev.clientY;
      let movido = false;
      try { asa.setPointerCapture(ev.pointerId); } catch (_) {}
      const mover = e => {
        if (e.pointerId !== ev.pointerId) return;
        e.stopPropagation();
        if (movido || Math.hypot(e.clientX - x0, e.clientY - y0) >= UMBRAL) { movido = true; mueve(est, e.clientX - x0, e.clientY - y0); }
      };
      const soltar = e => {
        if (e.pointerId !== ev.pointerId) return;
        e.stopPropagation();
        asa.removeEventListener('pointermove', mover); asa.removeEventListener('pointerup', soltar); asa.removeEventListener('pointercancel', soltar);
        if (movido) { fin = Date.now(); acaba(est); } else if (toque && e.type === 'pointerup') toque();
      };
      asa.addEventListener('pointermove', mover); asa.addEventListener('pointerup', soltar); asa.addEventListener('pointercancel', soltar);
    });
    asa.addEventListener('click', ev => { if (Date.now() - fin < 300) ev.stopPropagation(); });
    return () => Date.now() - fin < 300;
  }
  let ultimoToque = 0;
  gesto(cab, ev => {
    if (ev.target.closest && ev.target.closest('button')) return null;
    const r = panel.getBoundingClientRect(); return { x: r.left, y: r.top };
  }, (e, dx, dy) => ajustarPanel({ x: e.x + dx, y: e.y + dy }), () => guardarSitio(CLAVE_PANEL, sitioPanel),
  () => { const t = Date.now(); if (t - ultimoToque < DOBLE) { ultimoToque = 0; restablecer(); } else ultimoToque = t; });   // doble toque o doble clic
  gesto(agarre, () => { const r = panel.getBoundingClientRect(); return { der: r.right, aba: r.bottom, w: r.width, h: r.height }; },
    (e, dx, dy) => tamano(e.der, e.aba, e.w - dx, e.h - dy), () => guardarSitio(CLAVE_PANEL, sitioPanel));
  const arrastrado = gesto(lanzador, () => { const r = lanzador.getBoundingClientRect(); return { x: r.left, y: r.top }; },
    (e, dx, dy) => ajustarLanzador({ x: e.x + dx, y: e.y + dy }), () => guardarSitio(CLAVE_LANZADOR, sitioLanzador));
  const FLECHAS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
  agarre.addEventListener('keydown', ev => {
    if (ev.key === 'Home') { ev.preventDefault(); ev.stopPropagation(); restablecer(); return; }
    const d = FLECHAS[ev.key];
    if (!d || ev.altKey || ev.ctrlKey || ev.metaKey) return;
    ev.preventDefault(); ev.stopPropagation();
    const r = panel.getBoundingClientRect();
    if (ev.shiftKey) ajustarPanel({ x: r.left + d[0] * PASO, y: r.top + d[1] * PASO }); else tamano(r.right, r.bottom, r.width - d[0] * PASO, r.height - d[1] * PASO);
    guardarSitio(CLAVE_PANEL, sitioPanel);
  });
  lanzador.addEventListener('keydown', ev => {
    if (ev.key === 'Home') { ev.preventDefault(); restablecer(); return; }
    const d = FLECHAS[ev.key];
    if (!d || !ev.shiftKey || ev.altKey || ev.ctrlKey || ev.metaKey) return;
    ev.preventDefault(); const r = lanzador.getBoundingClientRect();
    ajustarLanzador({ x: r.left + d[0] * PASO, y: r.top + d[1] * PASO }); guardarSitio(CLAVE_LANZADOR, sitioLanzador);
  });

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
  function lado() { if (!objetivo || sitioPanel) return; const r = objetivo.getBoundingClientRect(); host.dataset.lado = r.left + r.width / 2 > innerWidth / 2 ? 'izq' : 'der'; }   // con sitio puesto a mano, manda ese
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
    donde.append(b, ' · ' + s.pantalla.ruta + (s.componente ? ' · ' + s.componente.cadena.slice(-3).join(' › ') + (s.componente.archivo ? ' (' + s.componente.archivo + (s.componente.linea ? ':' + s.componente.linea : '') + ')' : '') : '') + (s.tarea && s.tarea.id ? ' · de la tarea ' + s.tarea.id : ''));
  }
  function ponerSitio(s) {   // enseña las pistas ya y, cuando se sepan, sus líneas
    sitio = s; describir(s);
    if (s.componente && (porResolver.has(s.componente) || SF.deQuien)) lineasDe(s).then(tareaDe).then(() => { if (sitio === s) { describir(s); if (area.value) guardarBorrador(); } });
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
    delete host.dataset.lado;   // vuelve a su sitio: no se queda encima del menú de la aplicación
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
  // stopImmediatePropagation, no stopPropagation: el kit se registra antes que la aplicación, y así tampoco le llega a otro oyente suyo
  // de la misma ventana (un diálogo que se cierra con Esc, una trampa de foco con Tab).
  const alTeclear = ev => {
    if (ev.key === 'Tab' && dentroDelKit(ev)) { ev.stopImmediatePropagation(); return; }   // el foco lo lleva el navegador por el kit
    if (ev.type === 'keyup') { if (!combo(ev)) { tecla = false; quitarResalte(); } return; }
    if (combo(ev) && raton && !elegido && !senalando) { tecla = true; const el = bajoPuntero(raton.x, raton.y); if (el) { base = el; mirar(el); } }
    if (ev.altKey && (ev.key === 'ArrowUp' || ev.key === 'ArrowDown') && (objetivo || elegido)) {
      ev.preventDefault(); ev.stopImmediatePropagation();
      if (ev.key === 'ArrowUp') subir(); else bajar();
      return;
    }
    if (ev.key === 'Escape') {
      if (!ventanaQR.hidden && dentroDelKit(ev)) { ev.preventDefault(); ev.stopImmediatePropagation(); ocultarQR(); }
      else if (elegido) { ev.preventDefault(); ev.stopImmediatePropagation(); cerrarForm(); lanzador.focus({ preventScroll: true }); }
      else if (senalando || tecla) { ev.preventDefault(); ev.stopImmediatePropagation(); tecla = false; senalar(false); quitarResalte(); }
      else if (!panel.hidden && dentroDelKit(ev)) { ev.preventDefault(); ev.stopImmediatePropagation(); cerrarPanel(); }
    }
  };
  // El foco que entra o sale del kit no es asunto de la aplicación: una trampa de foco (focusin, focusout) lo devolvería a su diálogo.
  const aislaFoco = ev => { if (dentroDelKit(ev)) ev.stopImmediatePropagation(); };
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
    await Promise.race([lineasDe(c.sitio).then(tareaDe), new Promise(ok => setTimeout(ok, ESPERA_LINEAS))]);   // si tarda, sale sin línea y sin tarea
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
  let tNota = 0;
  function avisarNota(texto) { nota.textContent = texto; nota.hidden = false; clearTimeout(tNota); tNota = setTimeout(() => { nota.hidden = true; }, 7000); }
  const pantalla = r => String(r || '').replace(/\?[^#]*/, '').replace(/#(?!\/).*/, '').replace(/(.)\/$/, '$1');   // sin consulta ni ancla (sí la ruta con «#/»)
  function irA(c) {
    const ruta = c.sitio && c.sitio.pantalla && c.sitio.pantalla.ruta;
    if (ruta && pantalla(ruta) !== pantalla(location.pathname + location.hash)) { avisarNota('Ese comentario es de otra pantalla (' + ruta + '). Ábrela y vuelve a pulsarlo.'); return; }   // el mismo selector en otra pantalla sería otro elemento
    let el = null;
    try { if (c.sitio && c.sitio.selector) el = document.querySelector(c.sitio.selector); } catch (_) {}
    if (!el) { try { if (c.sitio && c.sitio.ruta) el = document.querySelector(c.sitio.ruta); } catch (_) {} }
    if (!el) { avisarNota('No lo encuentro en esta pantalla' + (ruta ? ' (era ' + ruta + ').' : '.')); return; }
    nota.hidden = true;
    el.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    mirar(el); setTimeout(() => { if (objetivo === el && !elegido) { objetivo = null; marco.classList.remove('visible'); } }, 1800);
  }
  function pintarLista() {
    const pend = N.pendientes, env = N.enviados;
    const todos = [...pend.map(c => ({ c, pendiente: true })), ...env.slice().reverse().map(c => ({ c, pendiente: false }))], filas = [];
    for (const { c } of todos) {
      const li = document.createElement('li'), e = N.enQueVa(c), va = document.createElement('p');
      const lin = document.createElement('div'), chip = document.createElement('span'), txt = document.createElement('span');
      lin.className = 'lin'; chip.className = 'chip ' + N.CLASES[e]; chip.textContent = e;
      txt.className = 'txt'; txt.textContent = corto(c.texto, 140); lin.append(chip, txt);
      const ir = document.createElement('button'); ir.type = 'button'; ir.className = 'ir';
      ir.textContent = (c.sitio && c.sitio.resumen) || 'elemento'; ir.title = 'Ir a este elemento'; ir.addEventListener('click', () => irA(c));
      li.append(lin, ir);
      if (c.respuesta) { const p = document.createElement('p'); p.className = 'resp'; p.textContent = 'Claude: ' + c.respuesta; li.append(p); }
      const x = document.createElement('button'); x.type = 'button'; x.className = 'quitar'; x.textContent = '×';
      x.title = 'Quitar de la lista (no deshace nada en Claude)'; x.setAttribute('aria-label', 'Quitar el comentario: ' + corto(c.texto, 40));
      x.addEventListener('click', () => N.quitar([c]));
      va.className = 'va'; li.append(va, x); filas.push({ c, li, nota: va });   // en qué va: lo escribe comentarios.js, como en los documentos
    }
    N.ponerFilas(lista, filas);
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
      if (av.estado === 'en-curso') { c.estado = 'en-curso'; } else if (av.estado === 'resuelto' || c.estado !== 'en-curso') delete c.estado;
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
      else { const e = r.ok ? await r.json() : {}; emitir(true); avisos(e.avisos); if (r.ok) document.dispatchEvent(new CustomEvent('sf-comentarios', { detail: e.comentarios })); mirarOrigen(); mirarMovil(); }
    } catch (_) { emitir(false); }
    reintentoTimer = setTimeout(consultar, espera);
  }

  // ── De dónde salen la pantalla y la API (tarea 577) ──
  // Lo dice sf_proxy por su ruta con token; aquí solo se enseña, dentro del shadow DOM: ni se guarda en el navegador ni sale por
  // window.sfAplicacion. Lo que no se sabe se dice, con su motivo; «localhost» puede ser un puerto reenviado, y también se dice.
  // El aviso de que la API está fuera va junto al botón, sin tapar la aplicación ni pararla; cuenta como visto al cerrarlo, al abrir
  // el panel (que dice lo mismo) o tras AVISO_LEIDO: una recarga nada más abrir no se lo come.
  const CLAVE_FUERA = 'sf-aplicacion-api-vista:' + RUTA;
  let ultimoOrigen = 0, loDeOrigen = '', marcaFuera = '', tLeido = 0;
  const nodo = (tipo, texto, clase) => { const e = document.createElement(tipo); e.textContent = texto; if (clase) e.className = clase; return e; };
  const resumida = s => { let h = 5381; for (const c of s) h = (h * 33 ^ c.charCodeAt(0)) >>> 0; return h.toString(36); };   // sin guardar la dirección
  const salvo = d => d.variables.length ? 'salvo que ' + (d.variables.length > 1 ? 'las variables ' : 'la variable ') + d.variables.join(', ') + ' diga' + (d.variables.length > 1 ? 'n' : '') + ' otra cosa al arrancar Vite' : '';
  function vistoFuera() {
    clearTimeout(tLeido); tLeido = 0; avisoFuera.hidden = true;
    if (marcaFuera) { try { sessionStorage.setItem(CLAVE_FUERA, marcaFuera); } catch (_) {} }
  }
  function colocarAviso() { junto(avisoFuera); junto(ventanaQR); }
  function junto(ventana) {   // al lado del botón de comentar, sin salir de la pantalla
    if (ventana.hidden) return;
    const l = lanzador.getBoundingClientRect(), w = ventana.offsetWidth, h = ventana.offsetHeight;
    const y = l.top - h - 10 >= 8 ? l.top - h - 10 : l.bottom + 10;
    Object.assign(ventana.style, { left: Math.max(8, Math.min(l.right - w, innerWidth - w - 8)) + 'px', top: Math.max(8, Math.min(y, innerHeight - h - 8)) + 'px' });
  }
  function avisarFuera(fuera, archivo) {
    const marca = fuera.length ? resumida(SF.token + fuera.map(d => d.direccion).join(' ')) : '';
    if (marca === marcaFuera) return;
    marcaFuera = marca; clearTimeout(tLeido); tLeido = 0; avisoFuera.hidden = true;
    let visto = '';
    try { visto = sessionStorage.getItem(CLAVE_FUERA) || ''; } catch (_) {}
    if (!marca || visto === marca) return;
    if (!panel.hidden) { origen.open = true; vistoFuera(); return; }
    const p = document.createElement('p'), b = nodo('button', 'Entendido');
    const aparte = [...new Set(fuera.map(salvo).filter(Boolean))].join('; ');
    p.append(nodo('b', 'La API no está en localhost'), 'Según ' + archivo + ', va a ' + [...new Set(fuera.map(d => d.direccion))].join(', ') + (aparte ? ' (' + aparte + ')' : '') + '. Lo que guardes en la aplicación se guardará allí.');
    b.type = 'button'; b.addEventListener('click', vistoFuera);
    avisoFuera.replaceChildren(p, b); avisoFuera.hidden = false; colocarAviso();
    const contar = () => { tLeido = setTimeout(() => { if (document.hidden) contar(); else { try { sessionStorage.setItem(CLAVE_FUERA, marca); } catch (_) {} } }, AVISO_LEIDO); };
    contar();
  }
  // La web en caliente (tarea 598): qué tareas se ven a la vez, cuáles se han quedado fuera y cuáles tocan también la API.
  let viendo = null;
  const numeros = l => l.map(x => x.id).join(', ');
  function filasDeLaPrevia(p, fila) {
    if (p.estado !== 'lista' && p.mensaje) fila('Ahora', p.mensaje);
    if (p.aviso) fila('Aviso', p.aviso);
    if (p.deOtra) fila('Sesión', 'La lleva otra sesión de Claude de este proyecto', 'al cerrarla, sigue con esta');
    for (const t of p.tareas) fila('Se ve', t.id + ' · ' + t.texto, t.retoques ? 'retoques: entra al guardar' : 'entra con cada commit', t.nota);
    if (!p.tareas.length) fila('Se ve', 'Solo develop', 'ninguna tarea en curso ha cambiado aún la web');
    for (const t of p.fuera) fila('Fuera', t.id + ' · ' + t.texto, t.motivo);
    for (const t of p.api) fila('API', 'La ' + t.id + ' cambia también ' + t.carpetas.join(', '), 'eso no se ve aquí: la API es la de siempre hasta que se publique su rama');
  }
  function pintarOrigen(o) {
    const nuevo = JSON.stringify(o);
    if (nuevo === loDeOrigen) return;
    loDeOrigen = nuevo;
    const previa = o.pantalla.previsualizacion || null;
    viendo = previa; sinVer.hidden = !(previa && previa.fuera.length);
    if (previa) { sinVer.textContent = previa.fuera.length + ' fuera'; sinVer.title = 'No se ven: ' + numeros(previa.fuera) + '. El motivo, al pie del panel.'; }
    const { pantalla: s, api } = o, fuera = api.destinos.filter(d => d.local === false), sinSaber = !!api.motivo || api.destinos.some(d => !d.direccion);
    const rama = s.motivo ? 'no se sabe' : s.rama || (s.commit ? 'sin rama (commit ' + s.commit + ')' : s.git ? 'no se sabe la rama' : 'sin git');
    const direcciones = [...new Set(api.destinos.map(d => d.direccion || 'no se sabe'))];
    const laApi = direcciones.length ? direcciones.join(', ') : sinSaber ? 'no se sabe' : 'sin reenvío en Vite';
    const resumen = origen.querySelector('summary'), dl = origen.querySelector('dl');
    if (previa) resumen.replaceChildren('Viendo: develop' + (previa.tareas.length ? ' + ' + numeros(previa.tareas) : ''), previa.fuera.length ? nodo('span', ' · fuera: ' + numeros(previa.fuera), 'fuera') : '', ' · ', nodo('span', 'API: ' + laApi, fuera.length ? 'fuera' : ''));
    else resumen.replaceChildren('Pantalla: ' + rama + (s.tarea ? ' (tarea ' + s.tarea + ')' : '') + ' · ', nodo('span', 'API: ' + laApi, fuera.length ? 'fuera' : ''));
    const fila = (t, texto, ...notas) => { const dd = nodo('dd', texto); for (const n of notas.filter(Boolean)) dd.append(nodo('small', n)); dl.append(nodo('dt', t), dd); };
    dl.replaceChildren();
    if (previa) { filasDeLaPrevia(previa, fila); fila('Carpeta', s.carpeta, 'de la SF: nada se cambia en ella'); }
    else if (s.motivo) fila('Pantalla', 'No se sabe', s.motivo);
    else { fila('Carpeta', s.carpeta); fila('Rama', rama); fila('Tarea', s.tarea ? String(s.tarea) : 'La rama no la dice'); }
    const segun = api.archivo ? 'según ' + api.archivo : '';
    for (const d of api.destinos) {
      fila('API', d.rutas.join(', ') + ' → ' + (d.direccion || 'no se sabe'), d.motivo,
        d.local === true ? 'localhost: este equipo, o un puerto reenviado a otro; no se distingue' : d.local === false ? 'fuera de localhost: lo que guardes se guarda allí' : '', d.direccion ? salvo(d) : '', segun);
    }
    if (!api.destinos.length) fila('API', sinSaber ? 'No se sabe' : 'Vite no la reenvía', api.motivo || 'si la aplicación la pide directamente, no se sabe a dónde', segun);
    origen.hidden = false; colocarPanel();
    deLaApi = fuera.length ? 'se guarda en ' + [...new Set(fuera.map(d => d.direccion))].join(', ') + ', fuera de localhost' + (sinSaber ? ' (y hay rutas que no se sabe a dónde van)' : '')
      : sinSaber || !api.destinos.length ? 'se guarda donde lo haga la API, que no se sabe dónde está' : 'se guarda en ' + laApi + ' (este equipo, o un puerto reenviado a otro)';
    const va = ventanaQR.querySelector('.va'); if (va) va.textContent = fraseApi();
    avisarFuera(fuera, api.archivo);
  }
  async function mirarOrigen() {
    if (!SF.procedencia || Date.now() - ultimoOrigen < CADA_ORIGEN) return;
    ultimoOrigen = Date.now();
    try {
      const r = await fetch(SF.procedencia, { headers: { 'X-SF-Token': SF.token }, cache: 'no-store' });
      if (r.ok) pintarOrigen(await r.json());
    } catch (_) {}   // sin conexión: lo dice el punto del botón
  }

  // ── Verla en el móvil (tarea 578) ──
  // sf_proxy abre otra entrada, en la red local y por https, y aquí se enseña su código QR. Esa entrada no lleva este kit: en el móvil
  // se ve y se usa la aplicación, pero no se comenta. El mismo botón la apaga; si se apaga sola, se dice por qué.
  const SVG = 'http://www.w3.org/2000/svg';
  let enElMovil = null, ocupado = false, deLaApi = 'se guarda donde lo haga la API, que no se sabe dónde está';
  const fraseApi = () => 'Lo que guardes desde el móvil ' + deLaApi + '.';
  function dibujarQR(filas, url) {
    const s = document.createElementNS(SVG, 'svg'), p = document.createElementNS(SVG, 'path'), n = filas.length + 8;   // 4 módulos claros alrededor
    s.setAttribute('viewBox', '0 0 ' + n + ' ' + n); s.setAttribute('shape-rendering', 'crispEdges'); s.setAttribute('role', 'img'); s.setAttribute('aria-label', 'Código QR de ' + url);
    p.setAttribute('d', filas.map((f, y) => [...f].map((v, x) => v === '1' ? 'M' + (x + 4) + ' ' + (y + 4) + 'h1v1h-1z' : '').join('')).join(''));
    p.setAttribute('fill', '#000'); s.append(p);
    return s;
  }
  function ocultarQR() { if (ventanaQR.hidden) return; const dentro = ventanaQR.contains(raiz.activeElement); ventanaQR.hidden = true; if (dentro) (panel.hidden ? lanzador : verMovil).focus({ preventScroll: true }); }
  function ensenarQR() {
    const e = enElMovil;
    if (!e || !e.encendida) return;
    const api = nodo('p', fraseApi(), 'va'), botones = nodo('div', '', 'botones'), apagar = nodo('button', 'Apagar'), ocultar = nodo('button', 'Ocultar'), titulo = nodo('h2', 'Ver en el móvil');
    const pie = nodo('p', ''); pie.append(nodo('small', e.lugar));
    if (e.cortafuegos) pie.append(nodo('small', 'Si no carga, permite Python en las redes privadas cuando lo pregunte Windows.'));
    for (const b of [apagar, ocultar]) b.type = 'button';
    apagar.addEventListener('click', () => pedirMovil(false)); ocultar.addEventListener('click', ocultarQR);
    botones.append(apagar, ocultar);
    ventanaQR.replaceChildren(titulo, dibujarQR(e.qr, e.lugar), nodo('p', 'Lee el código con el móvil en la misma red. Avisará de que la conexión no es privada, porque el certificado es de este equipo: pulsa «Avanzado» o «Mostrar detalles» y continúa.'), api,
      nodo('p', 'Quien tenga el código puede ver y usar la aplicación, pero no comentar. Se apaga aquí, al cerrar la sesión de Claude o tras ' + e.minutos + ' minutos sin uso.'), botones, pie);
    ventanaQR.hidden = false; colocarAviso(); ventanaQR.focus({ preventScroll: true });
  }
  function pintarMovil(e) {
    const antes = enElMovil, si = !!e.encendida;
    enElMovil = e; movil.hidden = false; enRed.hidden = !si; verQR.hidden = !si;
    verMovil.setAttribute('aria-pressed', String(si)); verMovil.textContent = si ? 'Dejar de ver en el móvil' : 'Ver en el móvil';
    if (!si || (antes && antes.url !== e.url)) ocultarQR();
    if (si) decirMovil(''); else if (e.motivo && antes && antes.encendida) decirMovil(e.motivo);
    if (!antes || !!antes.encendida !== si) { colocarPanel(); colocarLanzador(); }
  }
  function decirMovil(texto) { notaMovil.textContent = texto; notaMovil.hidden = !texto; colocarPanel(); }
  async function pedirMovil(encender) {
    if (ocupado) return;
    ocupado = true; verMovil.disabled = true; decirMovil(encender ? 'Abriendo…' : '');
    try {
      const r = await fetch(SF.movil, { method: 'POST', headers: { 'X-SF-Token': SF.token, 'Content-Type': 'application/json' }, body: JSON.stringify({ encender, ruta: location.pathname + location.search + location.hash }), cache: 'no-store' });
      const e = await r.json().catch(() => ({}));
      if (r.ok) { pintarMovil(e); if (encender) ensenarQR(); } else decirMovil(e.error || 'No se ha podido.');
    } catch (_) { decirMovil('Sin conexión con la sesión de Claude.'); }
    ocupado = false; verMovil.disabled = false;
  }
  async function mirarMovil() {
    if (!SF.movil || ocupado) return;
    try {
      const r = await fetch(SF.movil, { headers: { 'X-SF-Token': SF.token }, cache: 'no-store' });
      if (r.ok && !ocupado) pintarMovil(await r.json());
    } catch (_) {}
  }
  verMovil.addEventListener('click', () => pedirMovil(!(enElMovil && enElMovil.encendida)));
  verQR.addEventListener('click', ensenarQR);

  // ── Abrir y cerrar ──
  function abrirPanel() { if (!avisoFuera.hidden) { origen.open = true; vistoFuera(); } panel.hidden = false; lanzador.setAttribute('aria-expanded', 'true'); colocarPanel(); pintarLista(); }
  function cerrarPanel() { if (elegido) return; senalar(false); panel.hidden = true; lanzador.setAttribute('aria-expanded', 'false'); }

  lanzador.addEventListener('click', () => { if (arrastrado()) return; if (panel.hidden) abrirPanel(); else cerrarPanel(); });
  q('.cerrar').addEventListener('click', cerrarPanel);
  origen.addEventListener('toggle', () => colocarPanel());   // al desplegarlo, el panel puesto a mano no sale de la pantalla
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
  for (const t of ['focusin', 'focusout', 'focus', 'blur']) window.addEventListener(t, aislaFoco, true);
  window.addEventListener('scroll', alDesplazar, true);
  window.addEventListener('resize', alDesplazar);
  window.addEventListener('resize', () => { colocarPanel(); colocarLanzador(); colocarAviso(); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { ultimoOrigen = 0; mirarOrigen(); } });   // al volver a la pestaña, quizá tras cambiar de rama, al día ya
  window.addEventListener('blur', () => { tecla = false; quitarResalte(); });

  function montar() {
    document.documentElement.appendChild(host);
    colocarLanzador();
    N.reanudar(); pintarLista();
    setTimeout(consultar, 400); mirarOrigen(); mirarMovil();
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
