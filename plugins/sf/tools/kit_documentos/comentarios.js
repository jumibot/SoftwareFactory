/* Comentarios en la página (kit de la SF, tarea 475): en una página conectada, Ctrl+Mayús+clic (o Cmd+Mayús+clic) sobre cualquier punto
 * abre una ventana para escribir un comentario; al enviarlo, llega a Claude por sf_proxy como un mensaje del propietario
 * con el sitio exacto: la sección (título y ancla), el elemento (ficha de pregunta, diagrama, tabla, párrafo…, con su texto
 * corto) y el texto cercano. Escape cierra; Ctrl+Intro envía. Mientras la ventana está abierta, una marca discreta señala
 * el punto. Sin conexión, el comentario se guarda en el navegador (clave sf-comentarios:<página>) y se envía solo al
 * reconectar; también se puede copiar. Desde el disco (sin window.SF) no hace nada. No sale al imprimir.
 * Usa los datos del documento de #sf-documento si están (título, tipo, versión) y la numeración de peticiones de sf_proxy
 * (X-SF-N): si coincide con la de las respuestas, reintenta con el número que le dice el servidor.
 * El estado de cada comentario lo lleva sf_proxy (tarea 530): lo da en SF.comentarios al cargar la página y, después, en el evento
 * «sf-comentarios» de quien consulta SF.estado; aquí solo se aplica lo más nuevo que lo que ya se tiene. También decide él cuándo
 * una versión nueva resuelve un comentario en curso: solo si lo cita (tarea 529); si no, la tarjeta dice por qué sigue en curso.
 * La tarjeta dice en qué va (tarea 528): «Anotado», «En curso» o «Resuelto» y, debajo, porQue(c): dónde ha quedado, desde cuándo y lo que
 * calcula Claude. Solo se reescribe ese texto al pasar el tiempo (ponerNota); la lista no se vuelve a pintar si no cambia un estado.
 * En una aplicación en marcha (tarea 558: window.SF.aplicacion, la dirección de la aplicación) no pinta nada de documento: solo
 * deja en window.sfComentariosNucleo el envío con numeración, el borrador en el navegador y el reintento al reconectar,
 * que usa aplicacion.js con su ventanita propia. */
(function () {
  const SF = window.SF && typeof window.SF === 'object' && typeof window.SF.token === 'string' && location.protocol.startsWith('http') ? window.SF : null;
  if (!SF) return;
  const APP = !!SF.aplicacion;   // una aplicación en marcha, no un documento
  const VERSION = '1.10.0', REINTENTO = 5000, CADA_NOTA = 10000, MAX = 4000;
  const limpio = s => String(s || '').replace(/\s+/g, ' ').trim();
  const corto = (s, n) => { s = limpio(s); return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; };
  let meta = {}, titulo = '';
  function leerDatos() {
    try { meta = JSON.parse(document.getElementById('sf-documento').textContent) || {}; } catch (_) {}
    titulo = meta.titulo || (APP && SF.pagina) || document.title;
  }
  leerDatos();
  document.addEventListener('sf-documento', leerDatos);   // al ponerse al día sin recargar (actualizar.js)
  const RUTA = SF.ruta || SF.pagina || '';
  const nucleo = { mensaje: null };   // en una aplicación, aplicacion.js pone aquí cómo se escribe el mensaje
  const CLAVE = 'sf-comentarios:' + RUTA;
  const leer = () => { try { const v = JSON.parse(localStorage.getItem(CLAVE)); return Array.isArray(v) ? v : []; } catch (_) { return []; } };
  let pendientes = leer();
  const CLAVE_ENV = 'sf-comentarios-enviados:' + RUTA;
  let enviados = (() => { try { const v = JSON.parse(localStorage.getItem(CLAVE_ENV)); return Array.isArray(v) ? v : []; } catch (_) { return []; } })();
  const guardarEnviados = () => { try { localStorage.setItem(CLAVE_ENV, JSON.stringify(enviados.slice(-30))); } catch (_) {} };
  const alCambiar = [];  // lo que se repinta al cambiar los comentarios (la herramienta «Comentarios»)
  let notas = [];        // [comentario, elemento] de la lista pintada, para reescribir su nota sin volver a pintarla
  const nuevos = new Set();   // las referencias enviadas desde aquí que sf_proxy aún no ha devuelto: no son de otra sesión
  let sinConexion = false;
  const guardar = () => { try { localStorage.setItem(CLAVE, JSON.stringify(pendientes)); } catch (_) {} };
  const plegado = new Map();   // ref (o ts) → plegada, si el lector la ha tocado
  const claveDe = c => c.ref || String(c.ts);
  // Lo que dice sf_proxy de cada comentario, por su referencia: su estado, «t», «id», la respuesta y, en curso, «cita» (una versión le
  // responde y aún no se enseña) u «otra» (se ha enseñado una que no lo cita). Sin cambios desde su «t», manda lo de aquí. Otro
  // «id» es el comentario de otro navegador con la misma referencia. Uno sin resolver que sf_proxy no conoce es de otra sesión:
  // nadie lo va a resolver («perdida»).
  let conocidos = {};
  function suyo(c) {
    const s = c.ref && Object.prototype.hasOwnProperty.call(conocidos, c.ref) ? conocidos[c.ref] : null;
    return s && !(s.id && c.id && s.id !== c.id) ? s : null;
  }
  function ponerAlDia(mapa) {
    let cambia = false, resuelto = false;
    conocidos = mapa || {};
    for (const c of enviados) {
      const s = suyo(c);
      if (s) nuevos.delete(c.ref);
      const perdida = !s && !nuevos.has(c.ref) && (c.estado === 'en-curso' || !c.respuesta);
      if (perdida !== !!c.perdida) { if (perdida) c.perdida = true; else delete c.perdida; cambia = true; }
      if (!s || !(s.t > (c.t || 0))) continue;
      c.t = s.t; cambia = true;
      if (s.estado === 'anotado') continue;   // así empieza: no borra una respuesta que ya esté aquí
      const antes = c.respuesta ? c.estado || 'resuelto' : '';
      if (s.respuesta) c.respuesta = s.respuesta;
      if (s.estado === 'en-curso') { c.estado = 'en-curso'; c.cita = !!s.cita; c.otra = !!s.otra; c.desde = s.desde; c.estimacion = s.estimacion; }
      else { delete c.estado; delete c.desde; delete c.estimacion; }
      if (antes !== s.estado) { plegado.delete(claveDe(c)); if (s.estado === 'resuelto') resuelto = true; }
    }
    if (!cambia) { repasarNotas(); return; }   // el acuse puede haber cambiado
    guardarEnviados(); alCambiar.forEach(f => f());
    // La respuesta llegó mientras la página se recargaba: se apaga «Claude está con ello…».
    if (resuelto && window.sfTrabajo && window.sfTrabajo.estado.origen === 'comentarios') window.sfTrabajo.terminar('aviso', 'Claude ha respondido.');
  }
  document.addEventListener('sf-comentarios', ev => ponerAlDia(ev.detail));
  ponerAlDia(SF.comentarios);
  // Por qué sigue en curso, en su tarjeta: que nunca se quede así sin explicación.
  // Sin cuenta atrás: cuándo lo dijo Claude y cuánto calculaba; si se pasa, se dice y ya.
  function hace(t) {
    const m = Math.max(0, Math.floor((Date.now() - t) / 60000));
    return m < 1 ? 'hace un momento' : m < 60 ? 'hace ' + m + ' min' : m < 1440 ? 'hace ' + Math.floor(m / 60) + ' h' : 'hace más de un día';
  }
  function reloj(c) {
    if (!c.desde) return '';
    if (!Array.isArray(c.estimacion)) return 'Claude lo tomó ' + hace(c.desde) + ', sin decir cuánto tardará.';
    const [a, b] = c.estimacion, rango = a === b ? (a === 1 ? '1 min' : 'unos ' + a + ' min') : 'de ' + a + ' a ' + b + ' min';
    return Math.floor((Date.now() - c.desde) / 60000) > b ? 'Tarda más de lo previsto: Claude calculó ' + rango + ', ' + hace(c.desde) + '. Sigue en curso.'
      : 'Claude calcula ' + rango + ' (lo dijo ' + hace(c.desde) + ').';
  }
  // En qué anda el subagente que lo atiende (tarea 535): lo deduce el mod y sf_proxy da solo la clave.
  const PASOS = { leyendo: 'leyendo lo que necesita', cambiando: 'haciendo el cambio', regenerando: 'regenerando la página', comprobando: 'comprobando el resultado' };
  function paso(c) {
    const p = (suyo(c) || {}).paso;
    return typeof p === 'string' && Object.prototype.hasOwnProperty.call(PASOS, p) ? 'Ahora está ' + PASOS[p] + '.' : '';
  }
  const SIN_SABER = 'Sin conexión con la sesión de Claude: no se sabe cómo va.';
  function anotado(c) {
    const s = suyo(c) || {}, cuando = s.enviado ? ' ' + hace(s.enviado) : '';
    return s.acuse === 'no-entregada' ? 'No ha llegado al chat de Claude: díselo allí o vuelve a comentarlo.'
      : s.acuse === 'en-el-prompt' ? 'Está escrito en el prompt de Claude, sin enviar: envíalo allí con Intro.'
      : s.acuse === 'enviada' ? 'Enviado' + cuando + ': aún no consta en el chat de Claude.'
      : s.acuse ? 'Ha llegado a Claude' + cuando + ' y espera a que lo tome.' : 'Enviado' + cuando + ': espera a que Claude lo tome.';
  }
  function porQue(c) {
    if (pendientes.includes(c)) return '';
    if (c.estado !== 'en-curso') return c.respuesta ? '' : c.perdida ? 'Es de una sesión anterior de Claude, que no llegó a contestarlo: si aún hace falta, vuelve a comentarlo.' : sinConexion ? SIN_SABER : anotado(c);
    if (c.perdida) return 'Es de una sesión anterior de Claude, que ya no lo sigue: si el cambio no está, vuelve a comentarlo.';
    if (c.cita) return 'El cambio ya está en el documento: se resuelve cuando esta página enseñe la versión nueva.';
    if (sinConexion) return SIN_SABER;
    return [paso(c), reloj(c), c.otra ? 'La página se ha puesto al día, pero Claude no ha dicho (todavía) que sea por este comentario.' : ''].filter(Boolean).join(' ');
  }
  const enQueVa = c => pendientes.includes(c) ? 'Sin enviar' : c.estado === 'en-curso' ? 'En curso' : c.respuesta ? 'Resuelto' : 'Anotado';
  const CLASES = { 'Sin enviar': 'sin-enviar', Anotado: 'enviado', 'En curso': 'en-curso', Resuelto: 'resuelto' };
  function ponerNota(c, el) {
    const t = porQue(c);
    if (el.textContent !== t) el.textContent = t;
    if (el.hidden !== !t) el.hidden = !t;
  }
  function repasarNotas() { for (const [c, el] of notas) ponerNota(c, el); }
  // Cambia las tarjetas de una vez (así la lista no se queda vacía ni salta lo desplazado) y deja el foco donde estaba.
  function ponerFilas(lista, filas) {
    const el = lista.getRootNode().activeElement, li = el && lista.contains(el) ? el.closest('li') : null;
    notas = filas.map(f => [f.c, f.nota]);
    filas.forEach(f => { f.li.dataset.clave = claveDe(f.c); ponerNota(f.c, f.nota); });
    lista.replaceChildren(...filas.map(f => f.li));
    const fila = li && filas.find(f => f.li.dataset.clave === li.dataset.clave);
    if (!fila) return;
    const botones = [...fila.li.querySelectorAll('button')], mismo = botones.find(b => b.className === el.className);
    if (mismo) mismo.focus({ preventScroll: true });
    if (lista.getRootNode().activeElement !== mismo) botones[0].focus({ preventScroll: true });   // se ha plegado con la respuesta
  }
  setInterval(repasarNotas, CADA_NOTA);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) repasarNotas(); });
  document.addEventListener('sf-conexion', ev => { sinConexion = ev.detail.conectada === false; repasarNotas(); });
  // Para actualizar.js: cuántos comentarios tuyos esperan algo de esta sesión, y el texto de los que cita una versión por enseñar.
  function espera() {
    const abiertos = enviados.filter(c => suyo(c) && (!c.respuesta || c.estado === 'en-curso'));
    return { abiertos: abiertos.length, enCurso: abiertos.some(c => c.estado === 'en-curso'), citados: abiertos.filter(c => c.estado === 'en-curso' && c.cita).map(c => corto(c.texto, 60)) };
  }
  // Si Claude sigue con alguno: en curso en esta sesión y sin versión que le responda. La cabecera no dice entonces que ha terminado.
  const sigue = () => enviados.some(c => c.estado === 'en-curso' && !c.cita && !c.perdida);
  let numero = SF.ultimo || 0, abierta = null, enviando = false, temporizador = null;

  // ── Dónde se ha comentado ──
  const TIPOS = [
    ['.tarjeta.pregunta', 'ficha de pregunta', e => (e.querySelector('.tarjeta-titulo') || e).textContent],
    ['.tarjeta', 'tarjeta', e => (e.querySelector('.tarjeta-titulo') || e).textContent],
    ['svg', 'diagrama', e => e.getAttribute('aria-label') || (e.querySelector('title') || {}).textContent || 'diagrama'],
    ['table', 'tabla', e => (e.querySelector('caption') || e.querySelector('tr') || e).textContent],
    ['figure', 'figura', e => (e.querySelector('figcaption') || e).textContent],
    ['pre', 'bloque de código', e => e.textContent],
    ['blockquote', 'cita', e => e.textContent],
    ['dt, dd', 'opción', e => e.textContent],
    ['li', 'elemento de lista', e => e.textContent],
    ['h1, h2, h3, h4, h5', 'título', e => e.textContent],
    ['p', 'párrafo', e => e.textContent],
  ];
  function seccionDe(el) {
    if (el.closest('header.portada, .portada')) return { titulo: 'Portada', ancla: '' };
    const d = el.closest('details.seccion, section.seccion, section[id]');
    if (!d) return { titulo: '', ancla: '' };
    const enlace = d.id && document.querySelector('nav.menu a[href="#' + d.id + '"]');
    const h = d.querySelector('.etiqueta, .seccion-titulo h2, h2');
    return { titulo: limpio(enlace ? enlace.textContent : h ? h.textContent : '').replace(/^\d+\s*\/\s*/, ''), ancla: d.id ? '#' + d.id : '' };
  }
  const CONTENEDORES = ['.tarjeta.pregunta', '.tarjeta', 'svg', 'table', 'figure'];
  // El contenedor mayor en que está el elemento (la ficha, el diagrama, la tabla…), si lo hay.
  function dentroDe(el) {
    for (let e = el && el.parentElement; e && e !== document.body; e = e.parentElement) {
      for (const sel of CONTENEDORES) if (e.matches(sel)) return elementoDe(e, true);
    }
    return null;
  }
  function elementoDe(el, soloEste) {
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      for (const [sel, tipo, texto] of TIPOS) {
        if (!e.matches || !e.matches(sel)) continue;
        let t = texto(e);
        if (tipo === 'diagrama') {   // la caja o el rótulo pulsado dentro del diagrama
          const nodo = el.closest && el.closest('svg g, svg text');
          const dentro = nodo && limpio(nodo.textContent);
          t = dentro && dentro.length < 120 ? dentro + ' (' + limpio(t) + ')' : t;
        }
        return { tipo, texto: corto(t, 90), id: e.id ? '#' + e.id : '' };
      }
    }
    return { tipo: 'zona', texto: corto(el.textContent, 90), id: '' };
  }
  function cercaDe(x, y, el) {
    const sel = limpio(String(window.getSelection ? window.getSelection() : ''));
    if (sel) return corto(sel, 240);
    let nodo = null, desplazamiento = 0;
    try {
      if (document.caretPositionFromPoint) { const p = document.caretPositionFromPoint(x, y); if (p) { nodo = p.offsetNode; desplazamiento = p.offset; } }
      else if (document.caretRangeFromPoint) { const r = document.caretRangeFromPoint(x, y); if (r) { nodo = r.startContainer; desplazamiento = r.startOffset; } }
    } catch (_) {}
    if (nodo && nodo.nodeType === 3 && nodo.parentElement && !nodo.parentElement.closest('.sf-cm')) {
      const t = nodo.textContent;
      const a = Math.max(0, desplazamiento - 110), b = Math.min(t.length, desplazamiento + 110);
      const trozo = (a ? '…' : '') + t.slice(a, b).trim() + (b < t.length ? '…' : '');
      if (limpio(trozo).length > 3) return limpio(trozo);
    }
    return corto(el.textContent, 220);
  }
  // Cómo volver a un punto: la ruta por nth-child desde el ancestro con id más cercano (y, si falla, la sección).
  function rutaDe(el) {
    const partes = [];
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      if (e.id) { partes.unshift('#' + CSS.escape(e.id)); break; }
      const i = e.parentElement ? [...e.parentElement.children].indexOf(e) + 1 : 1;
      partes.unshift(e.tagName.toLowerCase() + ':nth-child(' + i + ')');
    }
    return partes.join(' > ');
  }
  function sitioDe(ev, cerca) {
    const elemento = elementoDe(ev.target);
    const dentro = dentroDe(ev.target.closest(TIPOS.map(t => t[0]).join(',')) || ev.target);
    return { seccion: seccionDe(ev.target), dentro: dentro && dentro.tipo !== elemento.tipo ? dentro : null, elemento,
      cerca: cerca || cercaDe(ev.clientX, ev.clientY, ev.target), ruta: rutaDe(ev.target) };
  }

  // La referencia de cada comentario («c3»): va en el mensaje a Claude, que la devuelve en su aviso (para = comentario, ref = c3).
  const CLAVE_SEC = 'sf-comentarios-sec:' + RUTA;
  function nuevaRef() {
    let n = 0;
    try { n = Number(localStorage.getItem(CLAVE_SEC)) || 0; localStorage.setItem(CLAVE_SEC, String(n + 1)); } catch (_) { n = Date.now() % 100000; }
    return 'c' + (n + 1);
  }
  // ── El mensaje ──
  function mensaje(c) {
    if (APP && nucleo.mensaje) return nucleo.mensaje(c);
    const datos = [meta.tipo ? meta.tipo.toLowerCase() + (meta.tarea ? ' de la tarea ' + meta.tarea : '') : meta.tarea ? 'tarea ' + meta.tarea : '',
      meta.version ? 'versión ' + meta.version : ''].filter(Boolean).join(', ');
    const s = c.sitio, sec = s.seccion.titulo ? '«' + s.seccion.titulo + '»' + (s.seccion.ancla ? ' (' + s.seccion.ancla + ')' : '') : '';
    const como = x => '«' + x.tipo + (x.texto ? ': ' + x.texto : '') + '»' + (x.id ? ' (' + x.id + ')' : '');
    const el = (s.dentro ? como(s.dentro) + ' › ' : '') + como(s.elemento);
    const lineas = ['Comentario desde la página «' + titulo + '»' + (datos ? ' (' + datos + ')' : '') + ', en ' + (sec ? sec + ' › ' : '') + el + ':', '',
      c.texto, ''];
    if (s.cerca) lineas.push('Texto cercano: «' + s.cerca + '»');
    lineas.push('Es un comentario del propietario sobre ese punto de la página (referencia ' + (c.ref || '?') + '): respóndele o, si pide un cambio, aplícalo (los cambios van como pasos de una sola tarea, según la orquestación).');
    if (c.ref) lineas.push('Para contestarle en la página, usa mcp__sf__abrir_pagina con la ruta «' + SF.ruta + '», un «aviso» corto, «para» = comentario y «ref» = ' + c.ref + '. Si pide un cambio, mándalo ya con «estado» = en-curso y «estimacion» = los minutos que calculas («2», «5-10») y, en cuanto se regenere el documento, manda otro sin «estado» con lo cambiado: es lo que dice a la página que esa versión responde a este comentario.');
    return lineas.join('\n');
  }

  // ── Enviar: 'ok', 'sin-conexion', 'caducada' o 'error' ──
  async function enviarUno(c, otraVez) {
    let r = null, datos = {};
    try {
      r = await fetch(SF.api + 'comentarios', { method: 'POST', cache: 'no-store',
        headers: { 'Content-Type': 'application/json', 'X-SF-Token': SF.token, 'X-SF-N': String(numero + 1) },
        body: JSON.stringify({ texto: mensaje(c), documento: titulo, ruta: RUTA, sitio: c.sitio, comentario: c.texto, ref: c.ref, tarea: meta.tarea || undefined }) });
      try { datos = await r.json(); } catch (_) {}
    } catch (_) { return 'sin-conexion'; }
    if (r.status === 202) { numero = datos.n || numero + 1; c.id = datos.id; if (c.ref) nuevos.add(c.ref); try { sessionStorage.setItem('sf-comentario-enviado:' + RUTA, String(Date.now())); } catch (_) {} if (window.sfTrabajo) window.sfTrabajo.empezar('comentarios'); return 'ok'; }
    if (r.status === 409 && !otraVez) { numero = Math.max(numero, datos.ultimo || 0); return enviarUno(c, true); }
    if (r.status === 401) return 'caducada';
    return r.status === 429 ? 'sin-conexion' : 'error';
  }
  async function vaciar() {
    clearTimeout(temporizador);
    if (enviando || !pendientes.length) { pintarPendientes(); return; }
    enviando = true;
    let estado = 'ok';
    while (pendientes.length && (estado = await enviarUno(pendientes[0])) === 'ok') { enviados.push(pendientes.shift()); guardar(); guardarEnviados(); }
    enviando = false;
    pintarPendientes();
    if (pendientes.length && estado !== 'caducada') temporizador = setTimeout(vaciar, REINTENTO);
  }

  // ── La marca de los comentarios sin enviar, con «Copiar» ──
  let pastilla = null;
  function pintarPendientes() {
    alCambiar.forEach(f => f());
    if (APP) return;   // en una aplicación, el aviso de lo pendiente es de su ventanita
    if (!pendientes.length) { if (pastilla) { pastilla.remove(); pastilla = null; } return; }
    if (!pastilla) {
      pastilla = document.createElement('div');
      pastilla.className = 'sf-cm sf-cm-pendientes'; pastilla.setAttribute('role', 'status');
      pastilla.innerHTML = '<span class="sf-cm-pend-texto"></span><button type="button" class="sf-cm-copiar-todo">Copiar</button>';
      pastilla.querySelector('button').addEventListener('click', () => copiar(pendientes.map(mensaje).join('\n\n---\n\n'), pastilla.querySelector('.sf-cm-pend-texto')));
      document.body.appendChild(pastilla);
    }
    pastilla.querySelector('.sf-cm-pend-texto').textContent = pendientes.length === 1 ? '1 comentario sin enviar: se envía al reconectar.' : pendientes.length + ' comentarios sin enviar: se envían al reconectar.';
  }
  async function copiar(texto, aviso) {
    let ok = false;
    try { await navigator.clipboard.writeText(texto); ok = true; } catch (_) {
      const a = document.createElement('textarea'); a.value = texto; a.style.cssText = 'position:fixed;opacity:0'; document.body.appendChild(a); a.select();
      try { ok = document.execCommand('copy'); } catch (_) {} a.remove();
    }
    if (aviso) aviso.textContent = ok ? 'Copiado: pégalo en el chat de Claude.' : 'No se ha podido copiar.';
  }

  // ── La ventana ──
  function cerrar() {
    if (!abierta) return;
    // Tras enviar se cierra sola: si ya se está en otro sitio (escribiendo, en una tarjeta), el foco se queda allí (tarea 592).
    const foco = document.activeElement, suyo = !foco || foco === document.body || abierta.ventana.contains(foco);
    abierta.ventana.remove(); abierta.marca.remove(); document.removeEventListener('keydown', abierta.teclas, true);
    const volver = abierta.volver; abierta = null;
    if (suyo && volver && volver.focus) volver.focus({ preventScroll: true });
  }
  function abrir(ev, cerca) {
    cerrar();
    const sitio = sitioDe(ev, cerca);
    const marca = document.createElement('span');
    marca.className = 'sf-cm sf-cm-marca'; marca.setAttribute('aria-hidden', 'true');
    marca.style.left = ev.pageX + 'px'; marca.style.top = ev.pageY + 'px';
    document.body.appendChild(marca);
    const v = document.createElement('div');
    v.className = 'sf-cm sf-cm-ventana'; v.setAttribute('role', 'dialog'); v.setAttribute('aria-label', 'Comentar este punto de la página');
    const parte = x => x.tipo + (x.texto ? ': ' + x.texto : '');
    const donde = (sitio.seccion.titulo ? sitio.seccion.titulo + ' › ' : '') + (sitio.dentro ? parte(sitio.dentro) + ' › ' : '') + parte(sitio.elemento);
    v.innerHTML = '<div class="sf-cm-cabecera" title="Arrastra para mover la ventana"><span class="sf-cm-asa" aria-hidden="true"></span><p class="sf-cm-titulo">Comentar</p></div><p class="sf-cm-donde"></p><textarea class="sf-cm-texto" rows="8" maxlength="' + MAX + '" aria-label="Tu comentario" placeholder="Escribe tu comentario para Claude"></textarea>' +
      '<p class="sf-cm-estado" role="status" aria-live="polite"></p>' +
      '<div class="sf-cm-botones"><button type="button" class="sf-cm-enviar">Enviar</button><button type="button" class="sf-cm-copiar" hidden>Copiar</button><button type="button" class="sf-cm-cerrar">Cancelar</button></div>' +
      '<p class="sf-cm-ayuda">Ctrl+Intro envía · Esc cierra</p>';
    v.querySelector('.sf-cm-donde').textContent = donde;
    document.body.appendChild(v);
    // Cerca del punto, sin salirse de la pantalla.
    const ancho = v.offsetWidth, alto = v.offsetHeight;
    v.style.left = Math.max(8, Math.min(ev.clientX - 24, innerWidth - ancho - 8)) + 'px';
    v.style.top = Math.max(8, Math.min(ev.clientY + 18, innerHeight - alto - 8)) + 'px';
    // Se mueve arrastrando su cabecera, con ratón o con el dedo, y no sale de la pantalla (el teclado no la mueve ni la estorba).
    const cab = v.querySelector('.sf-cm-cabecera');
    const dentro = (x, y) => { v.style.left = Math.max(8, Math.min(x, innerWidth - v.offsetWidth - 8)) + 'px'; v.style.top = Math.max(8, Math.min(y, innerHeight - v.offsetHeight - 8)) + 'px'; };
    cab.addEventListener('pointerdown', e => {
      if (e.button !== undefined && e.button !== 0) return;
      const r = v.getBoundingClientRect(), dx = e.clientX - r.left, dy = e.clientY - r.top;
      cab.setPointerCapture(e.pointerId); v.classList.add('moviendo');
      const mover = ev => dentro(ev.clientX - dx, ev.clientY - dy);
      const soltar = () => { v.classList.remove('moviendo'); cab.removeEventListener('pointermove', mover); };
      cab.addEventListener('pointermove', mover);
      cab.addEventListener('pointerup', soltar, { once: true });
      cab.addEventListener('pointercancel', soltar, { once: true });
    });
    addEventListener('resize', () => { if (abierta && abierta.ventana === v) dentro(v.getBoundingClientRect().left, v.getBoundingClientRect().top); });
    const area = v.querySelector('textarea'), estado = v.querySelector('.sf-cm-estado');
    const enviarB = v.querySelector('.sf-cm-enviar'), copiarB = v.querySelector('.sf-cm-copiar');
    let comentario = null;
    async function enviar() {
      const texto = area.value.trim();
      if (!texto || enviarB.disabled) { if (!texto) estado.textContent = 'Escribe algo antes de enviar.'; return; }
      comentario = { texto, sitio, ts: Date.now(), ref: nuevaRef() };
      enviarB.disabled = true; area.readOnly = true; estado.textContent = 'Enviando…';
      const r = await enviarUno(comentario);
      if (r === 'ok') { enviados.push(comentario); guardarEnviados(); alCambiar.forEach(f => f()); estado.textContent = 'Enviado a Claude.'; setTimeout(() => { if (abierta && abierta.ventana === v) cerrar(); }, 900); return; }
      pendientes.push(comentario); guardar(); pintarPendientes(); alCambiar.forEach(f => f());
      copiarB.hidden = false;
      estado.textContent = r === 'caducada' ? 'Esta página ya no está conectada: ábrela de nuevo desde Claude. Tu comentario queda guardado aquí; cópialo si quieres.'
        : r === 'error' ? 'No se ha podido enviar. Tu comentario queda guardado aquí y se reintenta.'
        : 'Sin conexión con la sesión de Claude: tu comentario queda guardado y se envía al reconectar.';
      if (r !== 'caducada') temporizador = setTimeout(vaciar, REINTENTO);
    }
    enviarB.addEventListener('click', enviar);
    copiarB.addEventListener('click', () => copiar(mensaje(comentario), estado));
    v.querySelector('.sf-cm-cerrar').addEventListener('click', cerrar);
    const teclas = e => {
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); cerrar(); return; }
      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); enviar(); return; }
      if (e.key === 'Tab') {   // el foco se queda dentro de la ventana
        const f = [...v.querySelectorAll('textarea, button:not([hidden]):not(:disabled)')];
        if (!f.length) return;
        const i = f.indexOf(document.activeElement);
        if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
        else if (!e.shiftKey && i === f.length - 1) { e.preventDefault(); f[0].focus(); }
      }
    };
    document.addEventListener('keydown', teclas, true);
    abierta = { ventana: v, marca, teclas, volver: document.activeElement };
    area.focus();
  }

  // ── La herramienta «Comentarios» de la columna lateral (decisión 472): «Comentar» sobre el texto seleccionado (también en el
  // móvil y para quien no use Ctrl+Mayús+clic), la lista de los comentarios de esta página, enviados y sin enviar, con su sitio
  // (se pulsa para ir a él), y el estado de la conexión ──
  const api = window.herramientasDocumento;
  if (api && typeof api.herramienta === 'function') {
    const t = api.herramienta('comentarios', 'Comentarios', 'Comentarios',
      '<button type="button" class="sf-cm-comentar" disabled title="Selecciona un texto de la página para comentarlo (o Ctrl+Mayús+clic sobre cualquier punto)">Comentar la selección</button>' +
      '<p class="sf-cm-tool-ayuda">Selecciona un texto y pulsa «Comentar», o Ctrl+Mayús+clic sobre cualquier punto de la página.</p>' +
      '<ol class="sf-cm-lista" aria-label="Comentarios de esta página"></ol>' +
      '<div class="sf-cm-pie" hidden><p class="sf-cm-deshacer" role="status" aria-live="polite" hidden><span class="sf-cm-deshacer-texto"></span> <button type="button" class="sf-cm-deshacer-b">Deshacer</button></p>' +
      '<button type="button" class="sf-cm-limpiar" title="Quita todos los comentarios de esta lista y de este navegador; no deshace nada en Claude">Limpiar todos</button></div>');
    const led = document.createElement('span'); led.className = 'sf-led'; led.setAttribute('role', 'img');
    t.el.querySelector('.herr-titulo').after(led);
    if (window.sfTrabajo) window.sfTrabajo.montar(t.cab, 'comentarios');   // «Claude está con ello…», en su cabecera
    const boton = t.q('.sf-cm-comentar'), lista = t.q('.sf-cm-lista'), ayuda = t.q('.sf-cm-tool-ayuda');
    const pie = t.q('.sf-cm-pie'), limpiarB = t.q('.sf-cm-limpiar'), deshacerEl = t.q('.sf-cm-deshacer'), deshacerB = t.q('.sf-cm-deshacer-b');
    const pintarLed = () => {
      const c = window.sfActualizar ? window.sfActualizar.conectada : null;
      const e = c === false ? 'reconectando' : 'conectada';
      const texto = c === false ? 'Sin conexión con la sesión de Claude: los comentarios se guardan y se envían al reconectar' : 'Conectada a la sesión de Claude';
      led.dataset.estado = e; led.title = texto; led.setAttribute('aria-label', texto);
    };
    pintarLed();
    document.addEventListener('sf-conexion', pintarLed);
    // La selección: el botón se activa con un texto seleccionado en el documento; se recuerda porque pulsar el botón puede quitarla.
    let seleccion = null;
    const leerSeleccion = () => {
      const s = window.getSelection ? window.getSelection() : null;
      if (!s || s.isCollapsed || !s.rangeCount) return null;
      const r = s.getRangeAt(0), texto = limpio(String(s));
      const base = r.commonAncestorContainer.nodeType === 1 ? r.commonAncestorContainer : r.commonAncestorContainer.parentElement;
      if (!texto || !base || base.closest('.sf-cm, .sf-barra, .sf-toast, .herramienta, .columna-herramientas')) return null;
      const caja = r.getBoundingClientRect();
      return { texto, base, x: caja.left + caja.width / 2, y: caja.bottom };
    };
    document.addEventListener('selectionchange', () => {
      const s = leerSeleccion();
      if (s) seleccion = s;
      boton.disabled = !seleccion;
    });
    boton.addEventListener('mousedown', ev => ev.preventDefault());   // no quita la selección
    boton.addEventListener('click', () => {
      const s = seleccion || leerSeleccion();
      if (!s) { ayuda.hidden = false; ayuda.textContent = 'Primero selecciona un texto de la página.'; return; }
      abrir({ clientX: s.x, clientY: s.y, pageX: s.x + scrollX, pageY: s.y + scrollY, target: s.base }, corto(s.texto, 240));
      seleccion = null; boton.disabled = true;
    });
    // Ir al sitio de un comentario: abre lo plegado, se desplaza y lo destaca un momento.
    function irA(c) {
      let el = null;
      try {
        if (c.sitio && c.sitio.ruta) {
          if (window.sfDiagramas && window.sfDiagramas.ensenar) window.sfDiagramas.ensenar(c.sitio.ruta);   // en una carpeta cerrada de un diagrama, la abre
          el = document.querySelector(c.sitio.ruta);
        }
      } catch (_) {}
      if (!el && c.sitio && c.sitio.seccion && c.sitio.seccion.ancla) el = document.querySelector(c.sitio.seccion.ancla);
      if (!el) return;
      for (let d = el; d; d = d.parentElement && d.parentElement.closest('details')) if (d.tagName === 'DETAILS') d.open = true;
      el.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      el.classList.add('sf-cm-destello'); setTimeout(() => el.classList.remove('sf-cm-destello'), 1800);
    }
    // La respuesta de Claude a un comentario (su aviso con para = comentario): junto a él en la lista, y apaga su indicador.
    document.addEventListener('sf-aviso', ev => {
      const d = ev.detail;
      if (d.destino !== 'comentarios' || d.automatico) return;
      const todos = [...enviados, ...pendientes];
      const c = (d.ref && todos.find(x => x.ref === d.ref)) || [...todos].reverse().find(x => !x.respuesta) || [...todos].reverse().find(x => x.estado === 'en-curso');
      if (!c) return;
      c.respuesta = d.texto; plegado.delete(claveDe(c));   // resuelto: sale plegado; en curso, abierto
      // en-curso: viene un cambio; resuelto, o sin estado, resuelto, salvo que ya esté en curso (el aviso con la lista de
      // cambios cita la versión nueva: lo resuelve enseñarla, y lo dice sf_proxy).
      if (d.estado === 'en-curso') c.estado = 'en-curso'; else if (d.estado === 'resuelto' || c.estado !== 'en-curso') delete c.estado;
      guardar(); guardarEnviados(); pintarLista();
    });
    const donde = c => (c.sitio.seccion.titulo ? c.sitio.seccion.titulo + ' › ' : '') + c.sitio.elemento.tipo + (c.sitio.elemento.texto ? ': ' + corto(c.sitio.elemento.texto, 40) : '');
    // Cada comentario es una tarjeta plegable por su cabecera (estado y texto), como las de las notas: plegada, deja el texto en
    // una línea; desplegada, su sitio (se pulsa para ir a él) y la respuesta de Claude. Los resueltos (con respuesta de Claude)
    // salen plegados, también al recargar o al llegar su respuesta; lo que el lector abra o pliegue se recuerda mientras dure la página.
    function pintarLista() {
      const todos = [...pendientes, ...enviados.slice().reverse()], filas = [];
      ayuda.hidden = todos.length > 0;
      for (const c of todos) {
        const li = document.createElement('li'), cab = document.createElement('button'), cuerpo = document.createElement('div');
        li.className = 'sf-cm-fila';
        const clave = claveDe(c), plegada = plegado.has(clave) ? plegado.get(clave) : !!c.respuesta && c.estado !== 'en-curso';
        li.classList.toggle('plegada', plegada);
        cab.type = 'button'; cab.className = 'sf-cm-item sf-cm-item-cab';
        cab.setAttribute('aria-expanded', String(!plegada));
        cab.title = 'Plegar o desplegar este comentario';
        cab.innerHTML = '<span class="sf-cm-item-linea"><span class="sf-cm-item-estado"></span><span class="nt-flecha" aria-hidden="true"></span></span><span class="sf-cm-item-texto"></span>';
        const chip = cab.querySelector('.sf-cm-item-estado');
        chip.textContent = enQueVa(c); chip.classList.add(CLASES[enQueVa(c)]);
        cab.querySelector('.sf-cm-item-texto').textContent = corto(c.texto, 90);
        cab.addEventListener('click', () => {
          const v = li.classList.toggle('plegada'); plegado.set(clave, v); cab.setAttribute('aria-expanded', String(!v));
        });
        cuerpo.className = 'sf-cm-item-cuerpo';
        cuerpo.innerHTML = '<button type="button" class="sf-cm-item-donde"></button><span class="sf-cm-item-resp"></span><span class="sf-cm-item-nota"></span>';
        const ir = cuerpo.children[0], resp = cuerpo.children[1], nota = cuerpo.children[2];
        ir.textContent = donde(c); ir.title = 'Ir a este punto de la página';
        ir.setAttribute('aria-label', 'Ir a ' + donde(c));
        ir.addEventListener('click', () => irA(c));
        resp.textContent = c.respuesta ? 'Claude: ' + c.respuesta : ''; resp.hidden = !c.respuesta;
        const x = document.createElement('button');
        x.type = 'button'; x.className = 'sf-cm-quitar'; x.textContent = '×';
        x.title = 'Quitar este comentario de la lista (no deshace nada en Claude)';
        x.setAttribute('aria-label', 'Quitar el comentario: ' + corto(c.texto, 60));
        x.addEventListener('click', () => quitar([c]));
        li.append(cab, cuerpo, x); filas.push({ c, li, nota });
      }
      ponerFilas(lista, filas);
      pie.hidden = todos.length === 0 && deshacerEl.hidden;
      limpiarB.hidden = todos.length === 0;
    }
    // Quitar uno o todos: solo de la lista y del navegador. Se puede deshacer unos segundos, también con lo sin enviar.
    let quitados = [], tDeshacer = null;
    function quitar(cs) {
      const mios = new Set(cs);
      const sinEnviar = cs.filter(c => pendientes.includes(c)).length;
      quitados = [...cs.map(c => ({ c, enviado: !pendientes.includes(c) }))];
      enviados = enviados.filter(c => !mios.has(c)); pendientes = pendientes.filter(c => !mios.has(c));
      guardar(); guardarEnviados(); pintarPendientes();
      deshacerEl.querySelector('.sf-cm-deshacer-texto').textContent = (cs.length === 1 ? 'Comentario quitado' : cs.length + ' comentarios quitados') + (sinEnviar ? ' (' + sinEnviar + ' sin enviar)' : '') + '.';
      deshacerEl.hidden = false;
      clearTimeout(tDeshacer); tDeshacer = setTimeout(cerrarDeshacer, 8000);
      pintarLista();
    }
    function cerrarDeshacer() { clearTimeout(tDeshacer); quitados = []; deshacerEl.hidden = true; pintarLista(); }
    deshacerB.addEventListener('click', () => {
      for (const { c, enviado } of quitados) (enviado ? enviados : pendientes).push(c);
      enviados.sort((a, b) => (a.ts || 0) - (b.ts || 0)); pendientes.sort((a, b) => (a.ts || 0) - (b.ts || 0));
      guardar(); guardarEnviados(); pintarPendientes();
      cerrarDeshacer();
      if (pendientes.length) temporizador = setTimeout(vaciar, 1500);
    });
    limpiarB.addEventListener('click', () => { const todos = [...pendientes, ...enviados]; if (todos.length) quitar(todos); });
    alCambiar.push(pintarLista);
    pintarLista();
    api.aplicar();   // la herramienta entra en la columna (o en su botón, en pantalla pequeña)
  }

  if (APP) {   // sin la interfaz de documento: solo el núcleo del envío (lo usa aplicacion.js)
    Object.assign(nucleo, { VERSION, alCambiar, guardar, guardarEnviados, nuevaRef, enviarUno, copiar, titulo, enQueVa, CLASES, ponerFilas,
      get pendientes() { return pendientes; }, get enviados() { return enviados; },
      reanudar() { pintarPendientes(); if (pendientes.length) temporizador = setTimeout(vaciar, 1500); },
      reintentar: vaciar,
      // Quita comentarios de la lista y del navegador (no deshace nada en Claude).
      quitar(cs) { const mios = new Set(cs); enviados = enviados.filter(c => !mios.has(c)); pendientes = pendientes.filter(c => !mios.has(c)); guardar(); guardarEnviados(); pintarPendientes(); },
      // Pone un comentario en la cola de envío y lo intenta ya (el borrador se guarda en el navegador).
      async enviar(c) {
        const r = await enviarUno(c);
        if (r === 'ok') { enviados.push(c); guardarEnviados(); } else { pendientes.push(c); guardar(); if (r !== 'caducada') temporizador = setTimeout(vaciar, REINTENTO); }
        pintarPendientes();
        return r;
      } });
    window.sfComentariosNucleo = nucleo;
    return;
  }
  document.addEventListener('click', ev => {
    if (!(ev.ctrlKey || ev.metaKey) || !ev.shiftKey || ev.button !== 0) return;   // Ctrl+Mayús+clic (Cmd+Mayús+clic)
    if (ev.target.closest('.sf-cm, .sf-barra, .sf-toast, .herramienta, .columna-herramientas, .botones-herramientas, .menu-botones')) return;
    ev.preventDefault(); ev.stopPropagation();
    abrir(ev);
  }, true);

  pintarPendientes();
  if (pendientes.length) temporizador = setTimeout(vaciar, 1500);
  window.comentariosDocumento = { VERSION, abrir, enviar: vaciar, mensaje, espera, sigue, get pendientes() { return pendientes; } };
})();
