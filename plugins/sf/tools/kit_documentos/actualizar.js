/* Poner al día la página abierta cuando Claude la regenera (kit de la SF, tarea 475, decisiones 462 y 471).
 * Solo en una página conectada (window.SF, la abre sf_proxy). Pregunta a sf_proxy cada pocos segundos (GET sf/estado):
 *   · «version» cambia cuando el archivo se regenera en el disco: se descarga la versión nueva y se comparan las
 *     secciones por su id y su huella (el HTML de cada <details class="seccion">, sin su estado abierto). Se sustituyen
 *     solo las que cambiaron, sin recargar, conservando la posición de lectura, las secciones abiertas y lo elegido sin
 *     enviar; cada pieza del kit se reinicializa sobre la sección nueva (window.sfAlActualizar, ver abajo).
 *     La versión nueva puede ser de otra carpeta de trabajo: sf_proxy pasa a servirla en la misma dirección (tarea 531).
 *   · «recargar» llega cuando Claude vuelve a abrir la página (token nuevo): se recarga entera en la dirección nueva. Antes de
 *     cualquier recarga se vuelve a preguntar, porque la dirección pudo cambiar tras la última consulta (tarea 566).
 * Si hay una sección nueva o quitada, cambia la portada o el menú, una pieza no puede reinicializarse o algo falla, se
 * recarga la página entera guardando el sitio donde se leía (sección, desplazamiento y secciones abiertas).
 * Si el propietario envió un comentario hace poco (comentarios.js), se aplica solo: la regeneración es la respuesta; si no,
 * sale el aviso del centro con «Actualizar» y «Más tarde»; «Más tarde» deja la marca «Versión nueva». No se aplica solo
 * mientras haya una ventana de comentario o un campo a medio escribir. Las secciones cambiadas llevan un aura dorada en ondas unos 9 s (esperan a verse).
 * Antes de actualizar, el aviso lista lo que trae la versión nueva: las secciones que se añaden, se quitan o cambian, por su
 * título, y en las cambiadas, qué partes (un título, un párrafo, una tabla, una tarjeta…), con un máximo y «y N más».
 * Con comentarios tuyos pendientes, dice a cuál responde la versión nueva o que es «otra puesta al día» (tarea 529): lo sabe sf_proxy
 * por el aviso de Claude que los cita, y una versión que no cita ninguno tampoco cierra «Claude está con ello…».
 * También avisa del estado de la conexión (evento «sf-conexion» en document, con detail.conectada) y guarda el
 * «Página actualizada» que se enseña tras recargar.
 * Cada pieza del kit se registra en window.sfAlActualizar con {nombre, bloquea?, antes?(viva), reiniciar(nueva, ctx)}:
 *   «reiniciar» vuelve a ponerle a la sección nueva lo que la pieza hizo al cargar (sin duplicar lo global); «antes» deja
 *   leer la sección vieja y devuelve un contexto; «bloquea» es un selector: si lo lleva una sección que cambia, esa pieza
 *   no sabe reinicializarse y se recarga entera. */
(function () {
  // ── El aura de lo cambiado (actualizar.css, .sf-aura): un círculo de diámetro fijo (el lado mayor × 1,2), centrado en
  // el elemento, en una capa detrás del contenido que nada recorta salvo los bordes de la página. Dura DESTELLO ms; si el
  // elemento está fuera de la vista, espera a verse. window.sfAura(el) la lanza (también sin conexión: páginas de prueba). ──
  const DESTELLO = 9000;
  function capaAuras() {
    let c = document.querySelector('body > .sf-auras');
    if (!c) { c = document.createElement('div'); c.className = 'sf-auras'; c.setAttribute('aria-hidden', 'true'); document.body.appendChild(c); }
    return c;
  }
  function aura(el, fin) {
    const lanzar = () => {
      const capa = capaAuras(), r = el.getBoundingClientRect(), d = Math.max(r.width, r.height) * 1.2;
      capa.style.height = document.documentElement.scrollHeight + 'px';
      const a = document.createElement('div');
      a.className = 'sf-aura';
      Object.assign(a.style, { width: d + 'px', height: d + 'px', left: (r.left + scrollX + r.width / 2 - d / 2) + 'px', top: (r.top + scrollY + r.height / 2 - d / 2) + 'px' });
      capa.appendChild(a);
      setTimeout(() => { a.remove(); if (fin) fin(); }, DESTELLO);
    };
    if (typeof IntersectionObserver !== 'function') return lanzar();
    const o = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { o.disconnect(); lanzar(); } }, { threshold: 0.1 });
    o.observe(el);
  }
  window.sfAura = aura;
  window.addEventListener('beforeprint', () => document.querySelectorAll('.sf-aura').forEach(e => e.remove()));
  const SF = window.SF && typeof window.SF === 'object' && typeof window.SF.token === 'string' && location.protocol.startsWith('http') ? window.SF : null;
  if (!SF) return;
  const VERSION = '1.8.0', CADA = 1500, REINTENTO = 5000, RECIENTE = 10 * 60 * 1000;
  const CLAVE_POS = 'sf-posicion:' + SF.ruta, CLAVE_REC = 'sf-recargada:' + SF.ruta, CLAVE_COM = 'sf-comentario-enviado:' + SF.ruta;
  // Lo que no se puede reinicializar sin más (scripts propios, lector de libros, escenas, lienzos): recarga entera.
  // Los datos de una figura (el modelo que dibujan motor.js y esquemas.js) no son un script: esas piezas la reinicializan.
  const DATOS_FIGURA = 'script.d-modelo, script.esq-spec';
  const SIN_REINICIO = 'script:not(.d-modelo):not(.esq-spec), .lector, .escena, canvas, iframe, video';
  const piezas = window.sfAlActualizar = window.sfAlActualizar || [];
  const principal = document.querySelector('main, .report-body') || document.body;
  const suave = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
  let urlRecarga = '', versionVista = SF.version || '', versionPuesta = SF.version || '', firmas = null, temporizador = null, enCurso = false, pendiente = null, marca = null, dialogo = null;

  // ── Firmas de lo que hay en el servidor ──
  const hash = s => { let h = 5381; for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0; return String(h); };
  const firmaSeccion = d => { const c = d.cloneNode(true); c.removeAttribute('open'); return hash(c.outerHTML.replace(/\s+/g, ' ')); };
  // Lo estático que cambia con cada versión (la portada y el pie llevan la versión y la fecha) se sustituye tal cual; de lo demás
  // (el menú de secciones, lo que añaden los scripts) solo se comparan los enlaces del menú, y si cambia algo más, se recarga entera.
  const ESTATICO = 'header.portada, footer';
  const firmaEstatico = doc => hash([...doc.querySelectorAll(ESTATICO)].map(x => x.outerHTML).join('').replace(/\s+/g, ' '));
  const firmaResto = doc => {
    const c = doc.body.cloneNode(true);
    c.querySelectorAll('script, style, details.seccion, ' + ESTATICO).forEach(x => x.remove());
    c.querySelectorAll('nav.menu').forEach(m => m.replaceWith(doc.createTextNode([...m.querySelectorAll('a')].map(x => x.getAttribute('href') + x.textContent).join('|'))));
    return hash(c.innerHTML.replace(/\s+/g, ' '));
  };
  const firmasDe = doc => ({ resto: firmaResto(doc), estatico: firmaEstatico(doc), secciones: new Map([...doc.querySelectorAll('details.seccion')].map(d => [d.id, firmaSeccion(d)])),
    resumen: resumenDe(doc) });

  // Los datos del documento (#sf-documento: su versión, su huella…), los de lo que se enseña: comentarios.js y respuestas.js los
  // vuelven a leer con «sf-documento» para decir en sus mensajes la versión puesta, no la que había al abrir la página.
  function ponerDatos(doc) {
    const viejo = document.getElementById('sf-documento'), nuevo = doc.getElementById('sf-documento');
    if (!viejo || !nuevo || viejo.textContent === nuevo.textContent) return;
    viejo.textContent = nuevo.textContent;
    document.dispatchEvent(new CustomEvent('sf-documento'));
  }

  // ── Qué cambia: la lista del aviso ──
  // De cada sección se guarda su título y sus partes (título, párrafo, tabla, lista, tarjeta…), cada una con su huella; las
  // tarjetas y las subsecciones se abren para ver sus partes. Al llegar una versión nueva se comparan con las de la que se
  // ve: se emparejan primero las iguales, luego las del mismo id o nombre y luego las del mismo tipo por orden.
  const NUM = /^\s*\d+\s*\/\s*/;
  const textoLimpio = el => (el ? el.textContent : '').replace(/\s+/g, ' ').trim();
  const corto = (t, n = 40) => (t.length > n ? t.slice(0, n - 1).trimEnd() + '…' : t);
  function tituloSeccion(d) {
    const h = d.querySelector(':scope > summary h2'), c = h ? h.cloneNode(true) : null;
    if (c) c.querySelectorAll('.seccion-numero').forEach(x => x.remove());
    return { titulo: textoLimpio(c), etiqueta: textoLimpio(d.querySelector(':scope > summary .etiqueta')).replace(NUM, '') };
  }
  function tipoDe(el) {
    const t = el.tagName.toLowerCase(), cl = el.classList;
    if (/^h[3-6]$/.test(t) || t === 'summary') return 'título';
    if (cl.contains('tarjeta')) return cl.contains('pregunta') ? 'pregunta' : 'tarjeta';
    if ([...cl].some(c => c.startsWith('recuadro'))) return 'recuadro';
    if (t === 'table' || el.querySelector(':scope > table')) return 'tabla';
    if (t === 'p') return 'párrafo';
    if (/^(ul|ol|dl)$/.test(t)) return 'lista';
    if (t === 'pre' || cl.contains('codigo')) return 'código';
    if (cl.contains('diagrama') || t === 'svg' || el.querySelector('svg, figure.diagrama')) return 'diagrama';
    if (cl.contains('fichas')) return 'fichas';
    if (t === 'blockquote') return 'cita';
    if (t === 'figure' || t === 'img') return 'figura';
    return 'bloque';
  }
  function nombreDe(el, tipo) {
    const datos = tipo === 'diagrama' && el.querySelector(DATOS_FIGURA);
    if (datos) { try { return corto(JSON.parse(datos.textContent).titulo || ''); } catch (e) { return ''; } }
    const sub = tipo === 'título' ? null : el.querySelector(tipo === 'tabla' ? 'th' : '.tarjeta-titulo, .recuadro-etiqueta');
    return corto(textoLimpio(sub || el));
  }
  function partesDe(cont, out) {
    for (const el of cont.children) {
      if (el.matches('div.tarjetas, details.subseccion, details.subsubseccion')) { partesDe(el, out); continue; }
      if (el.matches('script, style, .pregunta-aplicada')) continue;  // el ancla de una pregunta que ya no sale (decisión 511)
      const tipo = tipoDe(el), c = el.cloneNode(true);
      c.removeAttribute('open'); c.querySelectorAll('[open]').forEach(x => x.removeAttribute('open'));
      const id = el.id || (el.tagName === 'SUMMARY' && el.parentElement.id ? el.parentElement.id : '');
      out.push({ tipo, nombre: nombreDe(el, tipo), id, huella: hash(c.outerHTML.replace(/\s+/g, ' ')) });
    }
    return out;
  }
  function resumenDe(doc) {
    return new Map([...doc.querySelectorAll('details.seccion')].map(d => {
      const cuerpo = d.querySelector(':scope > .seccion-cuerpo');
      return [d.id, Object.assign(tituloSeccion(d), { partes: cuerpo ? partesDe(cuerpo, []) : [] })];
    }));
  }
  // Las partes que cambian, se añaden o se quitan en una sección.
  function compararPartes(viejas, nuevas) {
    const v = viejas.slice(), n = nuevas.slice(), cambia = [];
    const quitar = (lista, x) => lista.splice(lista.indexOf(x), 1);
    for (const x of nuevas) { const igual = v.find(y => y.huella === x.huella); if (igual) { quitar(v, igual); quitar(n, x); } }
    const emparejar = misma => { for (const x of n.slice()) { const y = v.find(z => misma(z, x)); if (y) { quitar(v, y); quitar(n, x); cambia.push(x); } } };
    emparejar((a, b) => a.id && a.id === b.id);
    emparejar((a, b) => a.tipo === b.tipo && a.nombre && a.nombre === b.nombre);
    emparejar((a, b) => a.tipo === b.tipo && !(a.id && b.id));  // dos con id distinto son dos cosas: una sale y otra entra
    cambia.sort((a, b) => nuevas.indexOf(a) - nuevas.indexOf(b));
    return { cambia, entra: n, sale: v };
  }
  // La lista de cambios entre lo que se ve y la versión nueva, en el orden de la nueva (las quitadas, al final). Un cambio
  // solo de número (porque se añade o se quita otra sección antes) no cuenta.
  function cambios(doc) {
    if (!firmas || !firmas.resumen) return null;
    const viejo = firmas.resumen, nuevo = resumenDe(doc), lista = [];
    for (const [id, s] of nuevo) {
      const antes = viejo.get(id), titulo = s.titulo || s.etiqueta || id;
      if (!antes) { lista.push({ que: 'nueva', titulo, id }); continue; }
      const partes = compararPartes(antes.partes, s.partes);
      const retitulada = antes.titulo !== s.titulo || antes.etiqueta !== s.etiqueta;
      if (retitulada || partes.cambia.length || partes.entra.length || partes.sale.length)
        lista.push({ que: 'cambiada', titulo, id, antes: retitulada ? (antes.titulo || antes.etiqueta) : '', partes });
    }
    for (const [id, s] of viejo) if (!nuevo.has(id)) lista.push({ que: 'quitada', titulo: s.titulo || s.etiqueta || id });
    return lista;
  }
  const MAX_SECCIONES = 5, MAX_PARTES = 3;
  const parte = x => x.tipo + (x.nombre ? ' «' + x.nombre + '»' : '');
  function textoCambio(c) {
    if (c.que === 'nueva') return ['Se añade la sección', '«' + c.titulo + '»'];
    if (c.que === 'quitada') return ['Se quita la sección', '«' + c.titulo + '»'];
    const trozos = c.antes ? ['título cambiado, antes «' + c.antes + '»'] : [];
    const todas = [['cambia', c.partes.cambia], ['se añade', c.partes.entra], ['se quita', c.partes.sale]].flatMap(([v, l]) => l.map(x => [v, x]));
    let verbo = '';
    for (const [v, x] of todas.slice(0, MAX_PARTES)) { trozos.push((v !== verbo ? v + ' ' : '') + parte(x)); verbo = v; }
    const mas = todas.length > MAX_PARTES ? ' y ' + (todas.length - MAX_PARTES) + ' más' : '';
    return ['«' + c.titulo + '»', trozos.join(', ') + mas];
  }
  // «ir»: cada cambio de una sección que sigue en la página es un enlace que salta a ella (ir(id) al pulsarlo).
  function pintarCambios(ul, lista, ir) {
    ul.textContent = '';
    ul.hidden = !lista || !lista.length;
    if (ul.hidden) return;
    for (const c of lista.slice(0, MAX_SECCIONES)) {
      const [a, b] = textoCambio(c), li = document.createElement('li'), fuerte = document.createElement('strong');
      if (ir && c.id && c.que !== 'quitada') {
        const enlace = document.createElement('a');
        enlace.href = '#' + c.id; enlace.className = 'sf-cambio-ir'; enlace.textContent = a; enlace.title = 'Ir a esta sección';
        enlace.addEventListener('click', ev => { ev.preventDefault(); ir(c.id); });
        fuerte.appendChild(enlace);
      } else fuerte.textContent = a;
      li.appendChild(fuerte);
      if (b) li.appendChild(document.createTextNode((c.que === 'cambiada' ? ': ' : ' ') + b));
      li.dataset.que = c.que; ul.appendChild(li);
    }
    if (lista.length > MAX_SECCIONES) {
      const li = document.createElement('li'); li.className = 'sf-cambios-mas';
      li.textContent = 'y ' + (lista.length - MAX_SECCIONES) + ' secciones más'; ul.appendChild(li);
    }
  }
  async function bajar() {
    const r = await fetch(location.pathname, { cache: 'no-store' });
    if (!r.ok) throw new Error('estado ' + r.status);
    return new DOMParser().parseFromString(await r.text(), 'text/html');
  }

  // ── Avisos del centro: «Página actualizada», y el de la versión nueva con «Actualizar» y «Más tarde» ──
  function logo() {
    const orig = document.querySelector('.portada .marca img, .marca img');
    if (!orig || !orig.src) return null;
    const i = document.createElement('img'); i.src = orig.src; i.alt = ''; i.className = 'sf-toast-logo';
    return i;
  }
  function aviso(texto, ms) {
    const viejo = document.querySelector('.sf-toast'); if (viejo) viejo.remove();
    const el = document.createElement('div');
    el.className = 'sf-toast sf-toast-grande sf-resp'; el.setAttribute('role', 'status'); el.setAttribute('aria-live', 'polite');
    const l = logo(); if (l) el.appendChild(l);
    const t = document.createElement('p'); t.textContent = texto; el.appendChild(t);
    document.body.appendChild(el);
    if (ms) setTimeout(() => el.remove(), ms);
  }
  function lugarDeLaMarca() {
    if (marca) return marca;
    marca = document.querySelector('.sf-recargar-marca');
    if (!marca) {   // sin la herramienta «Respuestas»: una pastilla discreta abajo a la izquierda
      marca = document.createElement('button'); marca.type = 'button'; marca.className = 'sf-recargar-marca sf-recargar-flota'; marca.hidden = true;
      marca.textContent = 'Versión nueva'; document.body.appendChild(marca);
    }
    marca.title = 'Hay una versión nueva de esta página: actualizar'; marca.setAttribute('aria-label', marca.title);
    marca.onclick = () => ejecutar();
    return marca;
  }
  // ── A qué comentario responde la versión nueva (tarea 529): null si no hay ninguno pendiente, o si lo último enviado son
  // respuestas (la regeneración es por ellas); si no, el texto, y «otra» si no cita ninguno. ──
  function queEs() {
    const c = window.comentariosDocumento && window.comentariosDocumento.espera ? window.comentariosDocumento.espera() : null;
    if (!c || !c.abiertos || (trab && trab.origen === 'respuestas')) return null;
    if (!c.citados.length) return { otra: true, texto: 'Claude no ha dicho (todavía) que responda a ninguno de tus comentarios: siguen pendientes.' };
    return { otra: false, texto: (c.citados.length === 1 ? 'Responde a tu comentario ' : 'Responde a tus comentarios ') + c.citados.map(t => '«' + t + '»').join(', ') + '.' };
  }
  function pintarCita(el, que) {
    const t = que ? (el === hechos || !que.otra ? '' : 'Otra puesta al día. ') + que.texto : '', p = el.querySelector('.sf-toast-cita');
    if (p.textContent !== t) p.textContent = t;
    p.hidden = !t;
    if (el === hechos) { el.dataset.otra = que && que.otra ? '1' : ''; el.querySelector('.sf-cambios-hechos-titulo').textContent = que && que.otra ? 'Otra puesta al día' : 'Lo que ha cambiado'; }
  }
  // En cada consulta: la cita puede llegar después que la versión.
  function repintarCitas() {
    if (dialogo) pintarCita(dialogo.el, queEs());
    if (hechos && hechos.dataset.otra) { const q = queEs(); if (!q || !q.otra) pintarCita(hechos, q); }
  }
  function cerrarDialogo() { if (!dialogo) return; dialogo.el.remove(); document.removeEventListener('keydown', dialogo.tecla); dialogo = null; }
  // «lista»: los cambios que trae la versión nueva (cambios(doc)); sin ella, el aviso no enseña ninguno.
  function ofrecer(modo, lista) {
    pendiente = modo;
    const m = lugarDeLaMarca();
    // Antes de actualizar, un enlace aplica la versión nueva y lleva a su sección (solo si se pone al día por secciones).
    const ir = modo === 'secciones' ? async id => { cerrarDialogo(); await ejecutar(); irA(id); } : null;
    if (dialogo) { if (lista !== undefined) pintarCambios(dialogo.el.querySelector('.sf-toast-cambios'), lista, ir); return; }
    m.hidden = true;
    const el = document.createElement('div');
    el.className = 'sf-toast sf-toast-grande sf-toast-pregunta sf-resp'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Hay una versión nueva de esta página');
    const l = logo(); if (l) el.appendChild(l);
    const nota = modo === 'secciones' ? 'Se cambian solo las secciones que han cambiado; lo que has elegido se conserva.' : 'Se recarga la página; lo que has elegido se conserva.';
    el.insertAdjacentHTML('beforeend', '<p>Hay una versión nueva de esta página.</p><p class="sf-toast-cita" hidden></p><ul class="sf-toast-cambios" aria-label="Qué cambia"></ul><p class="sf-toast-nota"></p><div class="sf-toast-botones"><button type="button" class="sf-toast-si"></button><button type="button" class="sf-toast-luego">Más tarde</button></div>');
    el.querySelector('.sf-toast-nota').textContent = nota;
    pintarCambios(el.querySelector('.sf-toast-cambios'), lista, ir);
    pintarCita(el, queEs());
    el.querySelector('.sf-toast-si').textContent = modo === 'recargar' ? 'Recargar' : 'Actualizar';
    const luego = () => { cerrarDialogo(); m.hidden = false; };
    const tecla = ev => { if (ev.key === 'Escape') luego(); };
    el.querySelector('.sf-toast-si').addEventListener('click', () => { cerrarDialogo(); ejecutar(); });
    el.querySelector('.sf-toast-luego').addEventListener('click', luego);
    document.addEventListener('keydown', tecla);
    document.body.appendChild(el);
    el.querySelector('.sf-toast-si').focus();
    dialogo = { el, tecla };
  }

  // ── La posición de lectura ──
  function ancla() {
    const arriba = 0, abajo = innerHeight;
    for (const el of principal.querySelectorAll('[id]')) {
      if (el.closest('.sf-resp, .columna-herramientas, .herramienta')) continue;
      const r = el.getBoundingClientRect();
      if (r.bottom > arriba + 4 && r.top < abajo && r.height > 0) return { id: el.id, top: r.top };
    }
    return null;
  }
  function volverAlAncla(a) {
    if (!a) return;
    const el = document.getElementById(a.id);
    if (el) window.scrollBy({ top: el.getBoundingClientRect().top - a.top, behavior: 'auto' });
  }
  // La dirección de esta pestaña deja de valer en cuanto Claude vuelve a abrir la página, aunque la última consulta aún no lo
  // supiera: se pregunta a sf_proxy justo antes de recargar y se va a la dirección que diga. Sin conexión o sin token que valga no
  // se recarga (la pestaña acabaría en un error): se queda como está, lo dice y deja la marca «Versión nueva».
  async function recargarEntera() {
    let url = '';
    try {
      const r = await preguntar();
      if (r.status === 401) { clearTimeout(temporizador); emitir(false, 'token'); aviso('Esta página ya no está conectada: ábrela de nuevo desde Claude.', 6000); return; }
      if (!r.ok) throw new Error('estado ' + r.status);
      url = (await r.json()).recargar || '';
    } catch (_) {
      emitir(false); lugarDeLaMarca().hidden = false;
      aviso('Sin conexión con la sesión de Claude: la página se pondrá al día al reconectar.', 6000); return;
    }
    const a = ancla();
    try {
      sessionStorage.setItem(CLAVE_POS, JSON.stringify({ ancla: a, abiertas: [...document.querySelectorAll('details[id]')].filter(d => d.open).map(d => d.id), t: Date.now() }));
      sessionStorage.setItem(CLAVE_REC, versionPuesta || '1');
    } catch (_) {}
    if (url) location.replace(url); else location.reload();
  }
  // Tras recargar: las secciones que estaban abiertas, el sitio donde se leía y «Página actualizada».
  (function alCargar() {
    let pos = null, recargada = '';
    try {
      pos = JSON.parse(sessionStorage.getItem(CLAVE_POS)); sessionStorage.removeItem(CLAVE_POS);
      recargada = sessionStorage.getItem(CLAVE_REC) || ''; sessionStorage.removeItem(CLAVE_REC);
    } catch (_) {}
    const hacer = () => {
      if (pos && Date.now() - pos.t < 60000) {
        for (const id of pos.abiertas || []) { const d = document.getElementById(id); if (d && d.tagName === 'DETAILS') d.open = true; }
        if (pos.ancla) requestAnimationFrame(() => volverAlAncla(pos.ancla));
      }
      if (recargada) {
        const que = queEs(), otra = !!que && que.otra;
        // Recargada con la misma versión (Claude volvió a abrirla): no es otra puesta al día, pero tampoco responde a nada.
        if (otra && recargada !== SF.version) aviso('Página actualizada: otra puesta al día. ' + que.texto, 8000); else aviso('Página actualizada', 3500);
        if (!otra) trabajo.terminar('listo', 'Claude ha terminado: página actualizada.');
      }
    };
    if (pos || recargada) { if (document.readyState === 'complete') setTimeout(hacer, 0); else addEventListener('load', hacer, { once: true }); }
  })();


  // ── «Claude está con ello»: tras enviar un comentario o las respuestas, hasta que la página se pone al día o llega un aviso ──
  // Lo enseñan las herramientas de la columna lateral (comentarios.js y respuestas.js llaman a sfTrabajo.montar), en su cabecera,
  // para que se vea también plegadas. Termina cuando la página se actualiza (secciones o recarga entera) o cuando llega un aviso
  // de Claude para esta página (mcp__sf__abrir_pagina con «aviso»). Sin nada tras unos minutos, «Sin respuesta todavía», sin alarma.
  // No hace falta un id: es de la página, y una sola cosa a la vez.
  const CLAVE_TRAB = 'sf-trabajo:' + SF.ruta, ESPERA_TRAB = 3 * 60 * 1000, VISTO_TRAB = 8000;
  const AVISO_EMPIEZA = 'Claude está con lo que enviaste.';
  let trab = null, tTrab = null, tFin = null, actual = { estado: '', origen: '', texto: '' };
  const montados = [];
  function emitirTrabajo(estado, texto) {
    actual = { estado, origen: trab ? trab.origen : actual.origen, texto: texto || '' };
    montados.forEach(m => m.pintar());
    document.dispatchEvent(new CustomEvent('sf-trabajo', { detail: actual }));
  }
  function guardarTrab() { try { if (trab) sessionStorage.setItem(CLAVE_TRAB, JSON.stringify(trab)); else sessionStorage.removeItem(CLAVE_TRAB); } catch (_) {} }
  function esperar(resto) {
    clearTimeout(tTrab);
    tTrab = setTimeout(() => {   // en curso, lo que se espera lo dice su tarjeta (tarea 528)
      const enCurso = trab && trab.origen === 'comentarios' && window.comentariosDocumento && window.comentariosDocumento.espera().enCurso;
      emitirTrabajo('sin-respuesta', enCurso ? 'Sigue en curso: mira su tarjeta.' : 'Sin respuesta todavía.');
    }, Math.max(0, resto));
  }
  const trabajo = {
    espera: ESPERA_TRAB,   // lo que se espera antes de «Sin respuesta todavía» (se puede cambiar en una prueba)
    empezar(origen) {
      clearTimeout(tFin); trab = { origen, t: Date.now() }; guardarTrab();
      emitirTrabajo('trabajando', 'Claude está con ello…'); esperar(trabajo.espera);
    },
    terminar(motivo, texto) {
      if (!trab) return;
      // Claude acaba su turno, o llega una versión, con un comentario aún en curso (lo lleva un subagente): no ha terminado.
      if (motivo === 'listo' && window.comentariosDocumento && window.comentariosDocumento.sigue()) {
        trab.origen = 'comentarios'; guardarTrab();
        emitirTrabajo('trabajando', 'Claude sigue con ello: mira su tarjeta.'); esperar(trabajo.espera); return;
      }
      clearTimeout(tTrab); trab = null; guardarTrab();
      emitirTrabajo(motivo === 'aviso' ? 'aviso' : 'listo', texto || 'Claude ha terminado.');
      clearTimeout(tFin); tFin = setTimeout(() => emitirTrabajo('', ''), motivo === 'aviso' ? 5 * VISTO_TRAB : VISTO_TRAB);
    },
    get estado() { return actual; },
    // La cabecera de una herramienta enseña el estado cuando es la suya (o la primera, si la suya no está).
    montar(cabecera, origen) {
      const el = document.createElement('div');
      el.className = 'sf-trabajo'; el.setAttribute('role', 'status'); el.setAttribute('aria-live', 'polite'); el.hidden = true;
      el.innerHTML = '<span class="sf-trabajo-texto"></span><span class="sf-trabajo-barra" aria-hidden="true"></span>';
      cabecera.appendChild(el);
      const m = { origen, el, cabecera, pintar() {
        const dueno = montados.find(x => x.origen === actual.origen) || montados[0];
        const ver = !!actual.estado && dueno === m;
        el.hidden = !ver; cabecera.classList.toggle('con-trabajo', ver);
        el.dataset.estado = actual.estado;
        el.querySelector('.sf-trabajo-texto').textContent = actual.texto;
      } };
      montados.push(m); m.pintar();
    },
  };
  window.sfTrabajo = trabajo;
  // Si se recargó (o se volvió) con algo en marcha, sigue donde iba.
  try {
    const g = JSON.parse(sessionStorage.getItem(CLAVE_TRAB));
    if (g && g.t && Date.now() - g.t < ESPERA_TRAB) { trab = g; emitirTrabajo('trabajando', 'Claude está con ello…'); esperar(ESPERA_TRAB - (Date.now() - g.t)); }
    else if (g) sessionStorage.removeItem(CLAVE_TRAB);
  } catch (_) {}
  // Los avisos de Claude para esta página: el primero que llega tras enviar cierra el estado.
  let ultimoAvisoA = null;
  function avisosNuevos(lista) {
    const todos = Array.isArray(lista) ? lista : [];
    if (ultimoAvisoA === null) { ultimoAvisoA = todos.length ? todos[todos.length - 1].id : 0; return; }   // los de antes de abrir no cuentan
    for (const av of todos.filter(x => x.id > ultimoAvisoA)) {
      ultimoAvisoA = av.id;
      // A qué herramienta va: la que dice el aviso («para»: comentario o respuestas) o, sin eso, la del último envío pendiente.
      const destino = av.para === 'comentario' ? 'comentarios' : av.para === 'respuestas' ? 'respuestas' : (trab ? trab.origen : 'respuestas');
      const automatico = av.texto === AVISO_EMPIEZA || /^Claude ha acabado/.test(av.texto);
      document.dispatchEvent(new CustomEvent('sf-aviso', { detail: { destino, ref: av.ref || '', texto: av.texto, automatico, estado: av.estado || '' } }));
      if (av.texto === AVISO_EMPIEZA) continue;                                   // «con lo que enviaste»: sigue en marcha
      if (av.estado === 'en-curso') { trabajo.empezar(destino); continue; }   // viene un cambio: sigue en marcha
      if (/^Claude ha acabado/.test(av.texto)) trabajo.terminar('listo', 'Claude ha terminado.');
      else { if (trab) trab.origen = destino; trabajo.terminar('aviso', destino === 'comentarios' ? 'Claude ha respondido.' : 'Claude: ' + av.texto); }
    }
  }

  // ── Aplicar la versión nueva ──
  // La versión puesta se le dice a sf_proxy en cada consulta (X-SF-Version), y él resuelve los comentarios que cita (tarea 529).
  const reciente = () => { try { return Date.now() - Number(sessionStorage.getItem(CLAVE_COM) || 0) < RECIENTE; } catch (_) { return false; } };
  const ocupado = () => {
    if (document.querySelector('.sf-cm-ventana')) return true;
    const a = document.activeElement;
    return !!(a && /^(TEXTAREA|INPUT)$/.test(a.tagName) && !a.closest('.buscador, .bd-campo, .herramienta') && String(a.value || '').trim());
  };
  // Los estilos y los scripts de la página (el CSS del tema, el del kit y el de cada recurso, y los scripts del kit): si la versión
  // nueva trae alguno que esta página no tiene (un diagrama nuevo pide su CSS y su script) o distinto (otra versión del kit), las
  // secciones nuevas no se verían bien aquí: recarga entera. Se comparan por su texto; los datos JSON y la conexión no cuentan.
  const BLOQUES = 'style, script:not([type="application/json"]):not(#sf-conexion)';
  const textoDe = el => hash((el.textContent || '').replace(/\s+/g, ' '));
  const faltaAlgo = doc => {
    const mios = new Set([...document.querySelectorAll(BLOQUES)].filter(x => !x.src).map(textoDe));
    return [...doc.querySelectorAll(BLOQUES)].some(x => !x.src && (x.textContent || '').trim() && !mios.has(textoDe(x)));
  };
  // Qué hay que hacer con la versión que hay en el servidor: 'nada', 'secciones' o 'entera' (y las cambiadas).
  function planear(doc) {
    const nuevas = [...doc.querySelectorAll('details.seccion')], vivas = [...document.querySelectorAll('details.seccion')];
    if (!nuevas.length || nuevas.length !== vivas.length || nuevas.some((n, i) => !n.id || n.id !== vivas[i].id)) return { modo: 'entera' };
    if (!firmas || firmaResto(doc) !== firmas.resto || faltaAlgo(doc)) return { modo: 'entera' };
    const cambiadas = nuevas.filter(n => firmas.secciones.get(n.id) !== firmaSeccion(n));
    const estatico = firmaEstatico(doc) !== firmas.estatico;
    if (estatico && document.querySelector(ESTATICO.split(', ').map(x => x + ' .barra-doc').join(', '))) return { modo: 'entera' };
    if (!cambiadas.length && !estatico) return { modo: 'nada', doc };
    for (const n of cambiadas) {
      const viva = document.getElementById(n.id);
      if (n.querySelector(SIN_REINICIO) || viva.querySelector(SIN_REINICIO)) return { modo: 'entera' };
      if (piezas.some(p => p.bloquea && (n.querySelector(p.bloquea) || viva.querySelector(p.bloquea)))) return { modo: 'entera' };
    }
    return { modo: 'secciones', cambiadas, estatico, doc };
  }
  // Marca la sección cambiada (sf-seccion-cambiada) mientras dura su aura, que espera a verse si está fuera de la vista.
  function destacar(el) {
    el.classList.add('sf-seccion-cambiada');
    aura(el, () => el.classList.remove('sf-seccion-cambiada'));
  }
  // ── Lo cambiado fuera de la vista (tras aplicar): la lista de cambios con enlaces, y una pastilla en el borde («2 cambios ↓»)
  // que lleva al siguiente y se apaga cuando ya se han visto todos. Nunca mueve la lectura sin que se pida. ──
  let porVer = [], vigia = null, pastilla = null, hechos = null;
  function irA(id) {
    const el = document.getElementById(id);
    if (!el) return;
    if (el.tagName === 'DETAILS' && !el.open) el.open = true;
    el.scrollIntoView({ behavior: suave, block: 'start' });
    if (!porVer.includes(el)) { el.classList.add('sf-seccion-cambiada'); aura(el, () => el.classList.remove('sf-seccion-cambiada')); }
  }
  // El siguiente por ver: el primero por debajo de lo que se lee; si no hay, el más cercano por encima.
  function siguiente() {
    const arriba = el => el.getBoundingClientRect().top;
    const abajo = porVer.filter(el => arriba(el) > 0).sort((a, b) => arriba(a) - arriba(b));
    return abajo[0] || porVer.slice().sort((a, b) => arriba(b) - arriba(a))[0];
  }
  function pintarPastilla() {
    porVer = porVer.filter(el => el.isConnected);
    if (!porVer.length) { if (pastilla) pastilla.hidden = true; if (vigia) { vigia.disconnect(); vigia = null; } return; }
    if (!pastilla) {
      pastilla = document.createElement('button'); pastilla.type = 'button'; pastilla.className = 'sf-cambios-pastilla';
      pastilla.addEventListener('click', () => { const s = siguiente(); if (s) irA(s.id); });
      document.body.appendChild(pastilla);
    }
    const abajo = porVer.some(el => el.getBoundingClientRect().top > 0), n = porVer.length;
    pastilla.hidden = false; pastilla.dataset.lado = abajo ? 'abajo' : 'arriba';
    pastilla.textContent = n + (n === 1 ? ' cambio ' : ' cambios ') + (abajo ? '↓' : '↑');
    pastilla.title = (n === 1 ? 'Hay un cambio' : 'Hay ' + n + ' cambios') + ' fuera de la vista: ir al siguiente';
  }
  function vigilar(secciones) {
    porVer = secciones.filter(el => { const r = el.getBoundingClientRect(); return r.bottom <= 0 || r.top >= innerHeight; });
    if (vigia) { vigia.disconnect(); vigia = null; }
    if (typeof IntersectionObserver === 'function') {
      vigia = new IntersectionObserver(es => {
        for (const e of es) if (e.isIntersecting) { porVer = porVer.filter(x => x !== e.target); vigia.unobserve(e.target); }
        pintarPastilla();
      }, { threshold: 0.1 });
      porVer.forEach(el => vigia.observe(el));
    }
    pintarPastilla();
  }
  addEventListener('scroll', () => { if (porVer.length) pintarPastilla(); }, { passive: true });
  // La lista de lo que ha cambiado, tras aplicar: discreta, abajo a la derecha, con un enlace a cada sección; se cierra con ×.
  function ensenarHechos(lista, que) {
    if (hechos) { hechos.remove(); hechos = null; }
    if (!lista || !lista.length) { if (que && que.otra) aviso('Otra puesta al día. ' + que.texto, 8000); return; }
    hechos = document.createElement('div');
    hechos.className = 'sf-cambios-hechos sf-resp'; hechos.setAttribute('role', 'region'); hechos.setAttribute('aria-label', 'Lo que ha cambiado');
    hechos.innerHTML = '<p class="sf-cambios-hechos-titulo">Lo que ha cambiado</p><button type="button" class="sf-cambios-cerrar" aria-label="Cerrar">×</button><p class="sf-toast-cita" hidden></p><ul class="sf-toast-cambios"></ul>';
    pintarCambios(hechos.querySelector('ul'), lista, irA);
    pintarCita(hechos, que);
    hechos.querySelector('.sf-cambios-cerrar').addEventListener('click', () => { hechos.remove(); hechos = null; });
    document.body.appendChild(hechos);
  }
  function aplicarSecciones(plan, lista) {
    const a = ancla(), nuevas = [];
    try {
      if (plan.estatico) {   // la portada y el pie, con su versión y su fecha, se sustituyen tal cual
        const nuevos = [...plan.doc.querySelectorAll(ESTATICO)], vivos = [...document.querySelectorAll(ESTATICO)];
        if (nuevos.length !== vivos.length) throw new Error('la portada o el pie han cambiado de forma');
        nuevos.forEach((n, i) => vivos[i].replaceWith(document.importNode(n, true)));
      }
      for (const n of plan.cambiadas) {
        const viva = document.getElementById(n.id);
        const ctx = piezas.map(p => (p.antes ? p.antes(viva) : undefined));
        const nueva = document.importNode(n, true);
        if (viva.open) nueva.setAttribute('open', ''); else nueva.removeAttribute('open');
        viva.replaceWith(nueva);
        piezas.forEach((p, i) => { if (p.reiniciar) p.reiniciar(nueva, ctx[i]); });
        destacar(nueva);
        nuevas.push(nueva);
      }
    } catch (err) {
      try { console.error('sf: no se pudo poner al día por secciones', err); } catch (_) {}
      recargarEntera();
      return;
    }
    firmas = firmasDe(plan.doc); versionPuesta = versionDe(plan.doc) || versionPuesta; ponerDatos(plan.doc);
    volverAlAncla(a);
    vigilar(nuevas);
    const que = queEs();
    ensenarHechos(lista, que);
    if (!que || !que.otra) trabajo.terminar('listo', 'Claude ha terminado: página actualizada.');
  }
  // Lo que hace el botón «Actualizar» (o el aviso solo): baja lo que hay ahora y lo aplica por secciones o entero.
  async function ejecutar(porAviso) {
    if (enCurso) return;
    enCurso = true;
    try {
      if (pendiente === 'recargar') { await recargarEntera(); return; }
      const doc = await bajar();
      const plan = planear(doc);
      if (plan.modo === 'nada') { firmas = firmasDe(doc); versionPuesta = versionDe(doc) || versionPuesta; ponerDatos(doc); if (marca) marca.hidden = true; pendiente = null; return; }
      if (plan.modo === 'entera') { await recargarEntera(); return; }
      aplicarSecciones(plan, cambios(doc));
      if (marca) marca.hidden = true;
      pendiente = null;
    } catch (_) {
      if (!porAviso) await recargarEntera();
    } finally { enCurso = false; }
  }
  // Una versión nueva en el servidor: se aplica sola si acaba de enviarse un comentario; si no, se ofrece. Con algo a medio
  // escribir, espera: ni se aplica (una recarga entera lo borraría) ni se ofrece (el aviso se llevaría el foco).
  let tOcupado = null;
  async function hayVersionNueva() {
    clearTimeout(tOcupado);
    if (ocupado()) { tOcupado = setTimeout(hayVersionNueva, 1000); return; }
    try {
      const doc = await bajar();
      const plan = planear(doc);
      if (plan.modo === 'nada') { firmas = firmasDe(doc); versionPuesta = versionDe(doc) || versionPuesta; ponerDatos(doc); return; }   // ya se ve igual
      if (reciente()) { pendiente = plan.modo; await ejecutar(true); return; }
      ofrecer(plan.modo, cambios(doc));
    } catch (_) { ofrecer('entera'); }
  }

  // ── Preguntar a sf_proxy ──
  let conectada = null, sinDocumento = 0;
  function emitir(c, motivo) {
    if (c === conectada) return;
    conectada = c;
    document.dispatchEvent(new CustomEvent('sf-conexion', { detail: { conectada: c, motivo: motivo || '' } }));
  }
  // Con la versión que se enseña (no la última vista): sf_proxy resuelve con ella los comentarios que cita (tareas 530 y 529).
  const preguntar = () => fetch(SF.estado || '/sf/estado', { headers: { 'X-SF-Token': SF.token, 'X-SF-Version': versionPuesta }, cache: 'no-store' });
  async function consultar() {
    clearTimeout(temporizador);
    let espera = CADA;
    try {
      const r = await preguntar();
      if (r.status === 401) { emitir(false, 'token'); return; }
      const e = r.ok ? await r.json() : {};
      emitir(true);
      avisosNuevos(e.avisos);
      if (r.ok) document.dispatchEvent(new CustomEvent('sf-comentarios', { detail: e.comentarios }));
      repintarCitas();
      // Sin documento en dos preguntas seguidas (no por un hueco de un instante: se reescribe o git cambia de rama): se avisa una vez.
      if (e.sinDocumento) { sinDocumento++; if (sinDocumento === 2) aviso('Este documento ya no existe en el proyecto (se descartó su tarea o se borró). Lo que ves es lo último cargado; comentar sigue conectado.', 10000); }
      else sinDocumento = 0;
      if (e.recargar) { const nuevo = e.recargar !== urlRecarga; urlRecarga = e.recargar; if (nuevo) { if (dialogo) pendiente = 'recargar'; else ofrecer('recargar'); } }
      else if (e.version && versionVista && e.version !== versionVista) { versionVista = e.version; await hayVersionNueva(); }
    } catch (_) { emitir(false); espera = REINTENTO; }
    temporizador = setTimeout(consultar, espera);
  }
  // La huella de lo que se cargó: se baja una vez, al empezar, para poder comparar cuando cambie.
  // Solo vale si es la misma versión que se cargó (la del window.SF que lleva dentro); si el archivo cambió entre medias,
  // no hay con qué comparar y la primera versión nueva recarga la página entera.
  const versionDe = doc => { const m = /"version":\s*"([^"]*)"/.exec((doc.getElementById('sf-conexion') || {}).textContent || ''); return m ? m[1] : null; };
  setTimeout(() => { bajar().then(doc => { if (!firmas && versionDe(doc) === (SF.version || '')) firmas = firmasDe(doc); }).catch(() => undefined); }, 50);
  temporizador = setTimeout(consultar, 900);
  window.sfActualizar = { VERSION, trabajo, piezas, planear, cambios, aplicar: ejecutar, ofrecer, aviso, irA, get porVer() { return porVer.length; }, get conectada() { return conectada; }, get pendiente() { return pendiente; } };
})();
