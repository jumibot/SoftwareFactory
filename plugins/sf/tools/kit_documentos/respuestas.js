/* Respuestas de las preguntas de un documento (kit de la SF, tarea 475; decisiones 416, 417, 419 y 434).
 * Lo pone el generador común (crear_documentos) en los documentos con alguna pregunta abierta («::: preguntas»), con
 * los datos del documento en el bloque JSON #sf-documento (título, tipo, versión, tarea, fuente, huella, skill).
 * · Cada pregunta abierta se contesta eligiendo una opción (su botón «Elegir», o pulsando la opción) y, si hace
 *   falta, un matiz. Lo elegido es un borrador del navegador (localStorage, por la ruta de la página sin el token):
 *   sigue ahí al abrirla otra vez. Una pregunta que el documento ya da por decidida o separada lo olvida.
 * · Las decididas o separadas ya aplicadas no salen en el documento (decisión 511): tampoco en «Preguntas». Las que
 *   están por aplicar salen con su marca y, en la lista, como «Por aplicar».
 * · Abierta por la SF (sf_proxy pone window.SF con el token), la barra fija lleva «Enviar todas»:
 *   manda todo lo elegido sin enviar en una sola petición numerada (POST api/respuestas, con el mensaje en «texto»),
 *   que llega al chat como mensaje del propietario. Lo ya enviado y sin cambios no se manda otra vez; lo cambiado
 *   sí, y prevalece lo último. Sin sesión, se queda «Guardada aquí» y se reintenta cada 10 s.
 * · «Copiar las respuestas», con el mismo texto, para pegarlo en el chat si la sesión ya no la atiende.
 * · Abierta desde el disco, sin SF, se lee igual pero no se contesta: una página conectada solo se conecta por sf_proxy
 *   (decisión 434). Las fichas no llevan controles, y la barra dice «Para contestar, ábrela desde Claude».
 * · El estado de cada ficha: Sin contestar, Pendiente envío, Enviada (también cuando ya está en el chat: se dice igual), Escrita en tu prompt, No entregada, Guardada aquí.
 * · Conectada, pregunta a sf_proxy cada pocos segundos (GET sf/estado) y se pone al día en su sitio: el acuse de cada
 *   envío, los avisos de Claude y, si el archivo se ha regenerado, la versión nueva: las preguntas que esta ya da por
 *   decididas o separadas se cambian en su sitio, y se ofrece recargar con el aviso del centro («Recargar» o «Más tarde»,
 *   que deja la marca «Versión nueva» junto al led), igual que cuando Claude vuelve a abrir la página. No se aplica sola
 *   (decisiones 419 y 462).
 * · Lo pendiente: cada punto de una sección de pendientes (la clase «pendientes» que pone el generador a «Pendiente»,
 *   «Por decidir»…: cada ### o, sin ###, cada elemento de sus listas) es una pregunta más, de texto libre: sale en
 *   «Preguntas», se contesta con «Contestar» junto al punto y viaja en el mismo mensaje.
 * · Elegir en su sitio: un bloque con data-pregunta y data-opcion (un ejemplo, una vista, una tarjeta con
 *   «pregunta=p7 opcion=A») es una opción de esa pregunta: lleva «Elegir esta» en su cabecera, queda marcado al
 *   elegirlo y el matiz va junto a él. Lo elegido es lo mismo que en la ficha de la pregunta, si la hay; si no la
 *   hay, la pregunta sale igual en «Preguntas», con el nombre de data-titulo o de su sección.
 * No sale al imprimir ni en la copia que guarda «Guardar» de las herramientas. Sin JavaScript, el documento se lee igual. */
(function () {
  const VERSION = '1.15.0';
  let tarjetas = [...document.querySelectorAll('.tarjeta.pregunta')];
  const abiertas = tarjetas.filter(t => t.classList.contains('abierta'));
  // Los puntos de las secciones de pendientes: cada ### (o su subsección plegable) o, sin ###, cada elemento de sus listas.
  function puntosDe(raiz) {
    const secciones = raiz.matches && raiz.matches('.seccion.pendientes') ? [raiz] : [...raiz.querySelectorAll('.seccion.pendientes')];
    return secciones.flatMap(s => {
      const c = s.querySelector(':scope > .seccion-cuerpo') || s;
      const subs = [...c.querySelectorAll(':scope > h3, :scope > details.subseccion')];
      return subs.length ? subs : [...c.querySelectorAll(':scope > ul > li, :scope > ol > li')];
    });
  }
  const puntos = puntosDe(document);
  // Las opciones en su sitio: fuera de las fichas de pregunta, cualquier bloque con data-pregunta y data-opcion.
  const insituDe = raiz => [...raiz.querySelectorAll('[data-pregunta][data-opcion]')].concat(raiz.matches && raiz.matches('[data-pregunta][data-opcion]') ? [raiz] : [])
    .filter(e => !e.closest('.tarjeta.pregunta'));
  const insitu = insituDe(document);
  if (!abiertas.length && !puntos.length && !insitu.length) return;
  const leerDatos = () => { try { return JSON.parse(document.getElementById('sf-documento').textContent) || {}; } catch (_) { return {}; } };
  let meta = leerDatos();
  document.addEventListener('sf-documento', () => { meta = leerDatos(); });   // al ponerse al día sin recargar (actualizar.js)
  const SF = window.SF && typeof window.SF === 'object' && typeof window.SF.token === 'string' && location.protocol.startsWith('http') ? window.SF : null;
  const CLAVE = 'sf-respuestas:' + (SF ? SF.ruta : location.pathname);
  const REINTENTO = 10000, CONSULTA = 4000, RECONEXION = 5000;
  const ESTADOS = { elegida: 'Pendiente envío', enviada: 'Enviada', 'en-el-chat': 'Enviada', 'en-el-prompt': 'Escrita en tu prompt',
    'no-entregada': 'No entregada', guardada: 'Guardada aquí' };
  const leer = () => { try { const v = JSON.parse(localStorage.getItem(CLAVE)); return v && typeof v === 'object' && v.preguntas ? v : null; } catch (_) { return null; } };
  const borrador = leer() || { v: 1, preguntas: {} };
  const guardar = () => { try { localStorage.setItem(CLAVE, JSON.stringify(borrador)); } catch (_) {} };
  const marcaToken = SF ? SF.token.slice(0, 8) : '';

  // En la copia guardada por las herramientas, sin nada de esto ni la conexión de sf_proxy.
  (window.alCopiarDocumento = window.alCopiarDocumento || []).push(c => {
    c.querySelectorAll('.sf-resp, #sf-conexion').forEach(x => x.remove());
    c.querySelectorAll('.sf-marcada').forEach(x => x.classList.remove('sf-marcada'));
    c.querySelectorAll('.sf-con-estado').forEach(x => x.classList.remove('sf-con-estado'));
    c.querySelectorAll('.sf-destello').forEach(x => x.classList.remove('sf-destello'));
    c.querySelectorAll('.sf-elegida-insitu, .sf-elegida-fin').forEach(x => x.classList.remove('sf-elegida-insitu', 'sf-elegida-fin'));
    const b = c.querySelector('body');
    if (b) { b.classList.remove('sf-con-respuestas', 'sf-desde-disco'); if (!b.classList.length) b.removeAttribute('class'); }
  });

  // Lo de cada pregunta: su clave (el id o el título), su número (el «(N)» del título), su nombre y sus opciones.
  let led = null, listaEl = null, cabAcciones = null, recargaMarca = null;  // el led y la lista de la herramienta «Respuestas» (colocarBarra)
  const limpio = s => s.replace(/\s+/g, ' ').trim();
  const sinMarcas = el => { const c = el.cloneNode(true); c.querySelectorAll('.marca-opcion, .sf-resp').forEach(x => x.remove()); return limpio(c.textContent); };
  const cuerpoDe = t => sinMarcas(t.querySelector('.tarjeta-cuerpo') || t);
  const tituloDe = t => { const h = t.querySelector('.tarjeta-titulo'); return h ? limpio(h.textContent) : ''; };
  function datosDe(t, i) {
    const h = t.querySelector('.tarjeta-titulo');
    const titulo = h ? limpio(h.textContent) : 'Pregunta ' + (i + 1);
    const m = titulo.match(/\((\d+)\)\s*$/) || (t.id || '').match(/^p(\d+)$/);
    const opciones = [];
    t.querySelectorAll('dt.opcion').forEach(dt => {
      const letra = (sinMarcas(dt).match(/^Opción\s+(\S+)/) || [])[1];
      const dd = dt.nextElementSibling && dt.nextElementSibling.tagName === 'DD' ? dt.nextElementSibling : null;
      if (!letra || !dd) return;
      const fuerte = dd.querySelector('strong');
      let resumen = limpio(fuerte ? fuerte.textContent : dd.textContent);
      if (resumen.length > 90) resumen = resumen.slice(0, 88).replace(/\s+\S*$/, '') + '…';
      opciones.push({ letra, dt, dd, resumen: resumen.replace(/[.:;,]+$/, '') });
    });
    return { t, clave: t.id || titulo, cuerpo: cuerpoDe(t), titulo, numero: m ? m[1] : '', nombre: m && titulo.endsWith(m[0]) ? limpio(titulo.slice(0, -m[0].length)) : titulo,
      recomendada: t.dataset.recomendada || '', opciones };
  }
  // La sección de un elemento, con el nombre del índice del documento.
  const seccionDe = t => {
    const d = t.closest('details.seccion, section.seccion, section[id]');
    if (!d) return '';
    const enlace = d.id && document.querySelector('nav.menu a[href="#' + d.id + '"]');
    const h = d.querySelector('.etiqueta, .seccion-titulo h2, h2');
    const sinNumero = x => { const c = x.cloneNode(true); c.querySelectorAll('.seccion-numero').forEach(n => n.remove()); return c.textContent; };
    return limpio(enlace ? enlace.textContent : h ? sinNumero(h) : '');
  };
  // Un punto pendiente: una pregunta sin opciones, que se contesta con texto libre (en «matiz»).
  function datosPendiente(t) {
    const c = t.cloneNode(true);
    c.querySelectorAll('ul, ol, .sf-resp').forEach(x => x.remove());
    const h = t.tagName === 'DETAILS' ? t.querySelector(':scope > summary') : t.tagName === 'H3' ? t : null;
    const titulo = limpio((h || c).textContent) || 'Pendiente';
    return { t, libre: true, clave: 'pendiente:' + titulo.slice(0, 100), cuerpo: titulo, titulo, numero: '', recomendada: '', opciones: [],
      nombre: titulo.length > 120 ? titulo.slice(0, 118).replace(/\s+\S*$/, '') + '…' : titulo, seccion: seccionDe(t) };
  }
  const enOrden = (a, b) => (a.t.compareDocumentPosition(b.t) & 4 ? -1 : 1);
  const preguntas = abiertas.map(datosDe).concat(puntos.map(datosPendiente));
  // Cada opción en su sitio se suma a su pregunta (la ficha con ese id); sin ficha, la pregunta es solo la de su sitio.
  // Una ficha ya decidida o separada no se contesta: sus opciones en su sitio, tampoco.
  function opcionInsitu(el) {
    const cab = el.tagName === 'DETAILS' ? el.querySelector(':scope > summary') : el.querySelector(':scope > .tarjeta-cabecera') || (/^H[1-6]$/.test(el.tagName) ? el : null);
    let resumen = sinMarcas(cab ? cab.querySelector('.tarjeta-titulo') || cab : el);
    if (resumen.length > 90) resumen = resumen.slice(0, 88).replace(/\s+\S*$/, '') + '…';
    return { letra: el.dataset.opcion, el, cab, resumen: resumen.replace(/[.:;,]+$/, '') };
  }
  function enlazarInsitu(els) {
    const tocadas = new Map();
    for (const el of els) {
      const id = el.dataset.pregunta, o = opcionInsitu(el);
      if (!id || !o.letra) continue;
      let p = preguntas.find(x => x.clave === id);
      if (!p) {
        const ficha = document.getElementById(id);
        if (ficha && ficha.classList.contains('pregunta')) continue;
        const titulo = limpio((el.dataset.titulo || '').replace(/_/g, ' ')) || seccionDe(el) || 'Pregunta';
        p = { t: el, soloInsitu: true, clave: id, cuerpo: titulo, titulo, numero: (id.match(/^p(\d+)$/) || [])[1] || '', nombre: titulo,
          recomendada: '', opciones: [], insitu: [] };
        preguntas.push(p);
      }
      (p.insitu = p.insitu || []).push(o);
      if (o.el.dataset.titulo && p.soloInsitu) p.titulo = p.nombre = p.cuerpo = limpio(o.el.dataset.titulo.replace(/_/g, ' '));
      tocadas.set(p, (tocadas.get(p) || []).concat(o));
    }
    return tocadas;
  }
  enlazarInsitu(insitu);
  for (let k = preguntas.length - 1; k >= 0; k--) { const p = preguntas[k]; if (!p.libre && !p.opciones.length && !(p.insitu || []).length) preguntas.splice(k, 1); }
  preguntas.sort(enOrden);
  if (!preguntas.length) return;
  // Contestada: con su opción elegida o, si es un pendiente, con algo escrito.
  const hay = (p, r) => !!r && (p.libre ? !!(r.matiz || '').trim() : !!r.opcion);
  // Desde el disco no se contesta (decisión 434): ni controles, ni borrador, ni copiar. Solo cómo contestarla.
  if (!SF) {
    document.body.classList.add('sf-con-respuestas', 'sf-desde-disco');
    const nota = document.createElement('div');
    nota.className = 'sf-barra sf-resp';
    nota.setAttribute('role', 'note');
    nota.setAttribute('aria-label', 'Respuestas a las preguntas');
    nota.innerHTML = '<div class="sf-barra-texto"><p class="sf-cuenta">Para contestar, ábrela desde Claude.</p></div>';
    colocarBarra(nota); pintarLista();
    window.respuestasDocumento = { VERSION, preguntas, conectada: false };
    return;
  }
  // Lo guardado de una pregunta que el documento ya no tiene abierta se olvida.
  const vivas = new Set(preguntas.map(p => p.clave));
  for (const k of Object.keys(borrador.preguntas)) if (!vivas.has(k)) delete borrador.preguntas[k];
  guardar();

  const de = p => borrador.preguntas[p.clave] || (borrador.preguntas[p.clave] = {});
  const igual = (a, b) => !!a && !!b && a.opcion === b.opcion && (a.matiz || '') === (b.matiz || '');
  // Pendiente: elegida y sin enviar, cambiada desde el envío o sin llegar (guardada aquí o no entregada).
  const pendiente = p => { const r = borrador.preguntas[p.clave]; return hay(p, r) && (!igual(r, r.enviada) || r.estado === 'guardada' || r.estado === 'no-entregada'); };
  const estadoDe = p => {
    const r = borrador.preguntas[p.clave];
    if (!hay(p, r)) return '';
    if (r.estado === 'guardada' && igual(r, r.intento)) return 'guardada';
    if (!igual(r, r.enviada)) return 'elegida';
    return r.estado === 'guardada' ? 'elegida' : r.estado || 'enviada';
  };

  // ── Las fichas ──
  // Un pendiente: «Contestar» al final del punto abre el campo de la respuesta; su estado, al lado, cuando lo tiene.
  function decorarPendiente(p) {
    const caja = document.createElement('div');
    caja.className = 'sf-pendiente sf-resp';
    caja.innerHTML = '<div class="sf-pendiente-fila"><button type="button" class="sf-contestar" aria-expanded="false">Contestar</button>' +
      '<span class="estado-pregunta sf-estado" aria-live="polite"></span></div>' +
      '<label class="sf-matiz" hidden>Tu respuesta<textarea rows="2" placeholder="Lo que quieras decir de este punto"></textarea></label>' +
      '<div class="sf-pie-ficha" hidden><button type="button" class="sf-quitar">Quitar la respuesta</button><span class="sf-nota-ficha"></span></div>';
    const t = p.t;
    if (t.tagName === 'H3') { let fin = t; while (fin.nextElementSibling && !/^H[23]$/.test(fin.nextElementSibling.tagName)) fin = fin.nextElementSibling; fin.after(caja); }
    else t.appendChild(caja);
    p.marca = caja.querySelector('.sf-estado'); p.area = caja.querySelector('textarea'); p.pie = caja.querySelector('.sf-pie-ficha');
    const campo = caja.querySelector('.sf-matiz'), boton = caja.querySelector('.sf-contestar');
    p.abrir = (si = true) => { campo.hidden = p.pie.hidden = !si; boton.setAttribute('aria-expanded', String(si)); boton.textContent = si ? 'Cerrar' : 'Contestar'; };
    boton.setAttribute('aria-label', 'Contestar el pendiente «' + p.nombre + '»');
    boton.addEventListener('click', () => { const si = campo.hidden; p.abrir(si); if (si) p.area.focus(); });
    p.area.name = 'pendiente-' + preguntas.indexOf(p);
    p.area.addEventListener('input', () => { const r = de(p); r.matiz = p.area.value; guardar(); pintar(); });
    p.pie.querySelector('.sf-quitar').addEventListener('click', () => { const r = de(p); r.matiz = ''; p.area.value = ''; guardar(); pintar(); });
    const r = borrador.preguntas[p.clave];
    if (r && r.matiz) { p.area.value = r.matiz; p.abrir(); }
  }
  // Las opciones en su sitio: «Elegir esta» en la cabecera de cada una (o al pie, si no tiene) y, junto a la elegida,
  // el matiz y «Quitar la elección». Con ficha, el estado va en la ficha; sin ella, al lado del primer botón.
  function finDe(el) {
    if (!/^H[1-6]$/.test(el.tagName)) return el;
    const nivel = +el.tagName[1];
    let fin = el;
    // Lo suyo llega hasta el siguiente título de su nivel o más alto, o hasta un bloque del catálogo u otra opción.
    const corta = x => (/^H[1-6]$/.test(x.tagName) && +x.tagName[1] <= nivel) || x.matches('.tarjetas, .fichas, .columnas, hr, [data-pregunta], .sf-caja-insitu');
    while (fin.nextElementSibling && !corta(fin.nextElementSibling)) fin = fin.nextElementSibling;
    return fin;
  }
  // Los elementos de una opción: el bloque, o el título y lo suyo.
  function bloqueDe(el) {
    if (!/^H[1-6]$/.test(el.tagName)) return [el];
    const fin = finDe(el), out = [el];
    for (let x = el; x !== fin; ) { x = x.nextElementSibling; out.push(x); }
    return out;
  }
  function decorarInsitu(p, lista) {
    for (const o of lista) {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'sf-elegir sf-elegir-insitu sf-resp';
      b.textContent = 'Elegir esta';
      b.setAttribute('aria-label', 'Elegir la opción ' + o.letra + ' en «' + p.titulo + '»');
      b.addEventListener('click', ev => { ev.preventDefault(); ev.stopPropagation(); elegir(p, o.letra); });
      if (o.cab) o.cab.appendChild(b);
      else { const pie = document.createElement('div'); pie.className = 'sf-pie-insitu sf-resp'; pie.appendChild(b); o.el.appendChild(pie); }
      o.boton = b;
      if (p.soloInsitu && !p.marca) {
        const marca = document.createElement('span');
        marca.className = 'estado-pregunta sf-estado sf-resp'; marca.setAttribute('aria-live', 'polite');
        b.after(marca); p.marca = marca;
      }
    }
    if (p.caja) return;
    const caja = document.createElement('div');
    caja.className = 'sf-caja-insitu sf-resp'; caja.hidden = true;
    caja.innerHTML = '<label class="sf-matiz">Matiz (opcional)<textarea rows="2" placeholder="Lo que quieras añadir a lo que eliges"></textarea></label>' +
      '<div class="sf-pie-ficha"><button type="button" class="sf-quitar">Quitar la elección</button><span class="sf-nota-ficha"></span></div>';
    const area = caja.querySelector('textarea');
    area.name = 'matiz-insitu-' + (p.clave || preguntas.indexOf(p));
    area.addEventListener('input', () => { const r = de(p); r.matiz = area.value; guardar(); pintar(); });
    caja.querySelector('.sf-quitar').addEventListener('click', () => { const r = de(p); delete r.opcion; r.matiz = ''; guardar(); pintar(); });
    p.caja = caja; p.areaInsitu = area;
    if (p.soloInsitu) { p.pie = caja.querySelector('.sf-pie-ficha'); p.area = area; }
    const r = borrador.preguntas[p.clave];
    if (r && r.matiz) area.value = r.matiz;
  }
  // La caja del matiz va junto a la opción elegida: dentro de una tarjeta o un bloque, al final; tras un título, al final de lo suyo.
  function colocarCaja(p, o) {
    const el = o.el;
    if (/^H[1-6]$/.test(el.tagName)) { const fin = finDe(el); if (fin.nextElementSibling !== p.caja) fin.after(p.caja); }
    else { const dentro = el.querySelector(':scope > .tarjeta-cuerpo') || el; if (p.caja.parentElement !== dentro || dentro.lastElementChild !== p.caja) dentro.appendChild(p.caja); }
  }
  function decorar(p) {
    if (p.libre) return decorarPendiente(p);
    if (p.soloInsitu) return decorarInsitu(p, p.insitu);
    decorarFicha(p);
    if ((p.insitu || []).length) decorarInsitu(p, p.insitu);
  }
  function decorarFicha(p) {
    const t = p.t;
    t.classList.add('sf-con-estado');
    const cab = t.querySelector('.tarjeta-cabecera');
    const marca = document.createElement('span');
    marca.className = 'estado-pregunta sf-estado sf-resp';
    marca.setAttribute('aria-live', 'polite');
    (cab.querySelector('.estado-pregunta') || cab.lastChild).after(marca);
    p.marca = marca;
    for (const o of p.opciones) {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'sf-elegir sf-resp';
      b.textContent = 'Elegir ' + o.letra;
      b.setAttribute('aria-label', 'Elegir la opción ' + o.letra + ' en «' + p.titulo + '»');
      b.addEventListener('click', ev => { ev.stopPropagation(); elegir(p, o.letra); });
      o.dt.appendChild(b); o.boton = b;
      // Pulsar en la opción también la elige, salvo en un enlace o al seleccionar texto.
      for (const el of [o.dt, o.dd]) el.addEventListener('click', ev => {
        if (ev.target.closest('a, button, input, textarea, summary') || String(getSelection()).trim()) return;
        elegir(p, o.letra, true);
      });
    }
    const ultima = p.opciones.length ? p.opciones[p.opciones.length - 1].dd : null;
    const dl = ultima && ultima.closest('dl');
    const matiz = document.createElement('label');
    matiz.className = 'sf-matiz sf-resp';
    matiz.innerHTML = 'Matiz (opcional)<textarea rows="2" placeholder="Lo que quieras añadir a lo que eliges"></textarea>';
    const area = matiz.querySelector('textarea');
    area.name = 'matiz-' + (t.id || preguntas.indexOf(p));
    area.addEventListener('input', () => { const r = de(p); r.matiz = area.value; guardar(); pintar(); });
    const pie = document.createElement('div');
    pie.className = 'sf-pie-ficha sf-resp';
    pie.innerHTML = '<button type="button" class="sf-quitar">Quitar la elección</button><span class="sf-nota-ficha"></span>';
    pie.querySelector('.sf-quitar').addEventListener('click', () => { const r = de(p); delete r.opcion; r.matiz = ''; area.value = ''; guardar(); pintar(); });
    if (dl || ultima) (dl || ultima).after(matiz, pie);
    else (t.querySelector('.tarjeta-cuerpo') || t).append(matiz, pie);
    p.area = area; p.pie = pie;
    const r = borrador.preguntas[p.clave];
    if (r && r.matiz) area.value = r.matiz;
  }
  for (const p of preguntas) decorar(p);

  function elegir(p, letra, alternar) {
    const r = de(p);
    r.opcion = r.opcion === letra && alternar !== true ? undefined : letra;
    if (r.opcion === undefined) delete r.opcion;
    guardar(); pintar();
  }

  // La barra va dentro de la herramienta «Respuestas» del documento (herramientas.js), como el buscador y las notas: en la
  // columna lateral si está abierta, y como panel de «Respuestas» en pantalla pequeña. Sin las herramientas del documento,
  // flota abajo, como antes (decisión 458).
  // ── La lista de preguntas de la herramienta (decisión 460): todas las del documento, cada una con su número, un
  // nombre corto y su estado; pulsarla lleva a la pregunta y la abre si está plegada ──
  function corto(t, i) {
    const m = tituloDe(t).match(/^(.*?)\s*\((\d+)\)\s*$/) || (t.id || '').match(/^p(\d+)$/);
    const nombre = limpio(m && m.length === 3 ? m[1] : tituloDe(t)) || 'Pregunta ' + (i + 1);
    return { numero: m ? m[m.length - 1] : String(i + 1), nombre: nombre.length > 46 ? nombre.slice(0, 44).replace(/\s+\S*$/, '') + '…' : nombre };
  }
  function irA(t, p) {
    for (let d = t; d; d = d.parentElement && d.parentElement.closest('details')) if (d.tagName === 'DETAILS') d.open = true;
    if (p && p.libre && p.abrir) { p.abrir(); setTimeout(() => p.area.focus({ preventScroll: true }), 0); }
    t.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    const h = t.querySelector('.tarjeta-titulo');
    if (h) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); }
    t.classList.add('sf-destello'); setTimeout(() => t.classList.remove('sf-destello'), 1600);
    const api = window.herramientasDocumento; if (api && !api.grande.matches) { /* panel inferior: se cierra al ir a la pregunta */ const b = document.querySelector('.herr-respuestas .herr-min'); if (b) b.click(); }
  }
  function pintarLista() {
    if (!listaEl) return;
    const abiertas = new Map(preguntas.map(p => [p.t, p]));
    const foco = [...listaEl.querySelectorAll('.sf-ir')].indexOf(document.activeElement);   // al repintar, el foco sigue en su pregunta
    listaEl.replaceChildren();
    // Las preguntas y los pendientes, en el orden del documento; con más de una sección, un rótulo antes de cada una.
    const elementos = tarjetas.concat(preguntas.filter(p => p.libre || p.soloInsitu).map(p => p.t))
      .sort((a, b) => (a.compareDocumentPosition(b) & 4 ? -1 : 1));
    const secciones = elementos.map(seccionDe);
    const variasSecciones = new Set(secciones).size > 1;
    let ultimaSeccion = null;
    elementos.forEach((t, i) => {
      if (variasSecciones && secciones[i] !== ultimaSeccion) {
        ultimaSeccion = secciones[i];
        const rotulo = document.createElement('li');
        rotulo.className = 'sf-lista-seccion'; rotulo.textContent = ultimaSeccion || 'Otras';
        listaEl.appendChild(rotulo);
      }
      const p = abiertas.get(t);
      const c = p && (p.libre || p.soloInsitu) ? { numero: p.numero, nombre: p.titulo.length > 46 ? p.titulo.slice(0, 44).replace(/\s+\S*$/, '') + '…' : p.titulo } : corto(t, tarjetas.indexOf(t));
      let estado, texto;
      if (p && SF) { estado = estadoDe(p) || 'abierta'; texto = estado === 'abierta' ? 'Sin contestar' : ESTADOS[estado]; }
      else if (p) { estado = 'abierta'; texto = 'Sin contestar'; }
      else { const m = t.querySelector('.estado-pregunta:not(.sf-estado)'); texto = t.classList.contains('por-aplicar') ? 'Por aplicar' : m ? limpio(m.textContent).split('·')[0].trim() : 'Decidida'; estado = t.classList.contains('separada') || /separ/i.test(texto) ? 'separada' : 'decidida'; }
      const li = document.createElement('li');
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'sf-ir';
      b.setAttribute('aria-label', (p && p.libre ? 'Ir al pendiente: ' : 'Ir a la pregunta ' + c.numero + ': ') + c.nombre + '. ' + texto);
      if (p && p.libre) b.classList.add('sf-ir-pendiente');
      b.innerHTML = '<span class="sf-ir-num"></span><span class="sf-ir-nombre"></span><span class="estado-pregunta sf-estado sf-ir-estado"></span>';
      b.children[0].textContent = c.numero; b.children[1].textContent = c.nombre;
      b.children[2].textContent = texto; b.children[2].classList.add(estado);
      b.addEventListener('click', () => irA(t, p));
      li.appendChild(b); listaEl.appendChild(li);
      if (i === foco) b.focus({ preventScroll: true });
    });
  }
  function colocarBarra(barra) {
    const api = window.herramientasDocumento;
    if (api && typeof api.herramienta === 'function') {
      const t = api.herramienta('respuestas', 'Respuestas', 'Respuestas', '');
      t.q('.herr-cuerpo').appendChild(barra);
      const nav = document.createElement('nav'); nav.setAttribute('aria-label', 'Preguntas del documento'); nav.className = 'sf-lista-preguntas';
      nav.innerHTML = '<h3 class="sf-lista-titulo">Preguntas</h3><ol class="sf-lista"></ol>';
      t.q('.herr-cuerpo').appendChild(nav); listaEl = nav.querySelector('ol');
      led = document.createElement('span'); led.className = 'sf-led'; led.setAttribute('role', 'img');
      t.el.querySelector('.herr-titulo').after(led);
      cabAcciones = t.el.querySelector('.herr-acciones');
      if (window.sfTrabajo) window.sfTrabajo.montar(t.cab, 'respuestas');
      // «Reconectar», a la derecha del led, como icono (flechas circulares); solo se ve sin conexión.
      const re = document.createElement('button'); re.type = 'button'; re.className = 'sf-reconectar sf-reconectar-icono'; re.hidden = true;
      re.title = 'Reconectar'; re.setAttribute('aria-label', 'Reconectar');
      re.innerHTML = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 21v-5h5"/><path d="M3 12A9 9 0 0 1 18.5 5.8L21 8"/><path d="M21 3v5h-5"/></svg>';
      led.after(re);
      // La marca de «hay una versión nueva» (tras «Más tarde»): discreta, junto al led.
      t.q('.herr-cuerpo').prepend(marcaRecarga());  // debajo de la cabecera: así no rompe su fila
      const propio = barra.querySelector('.sf-reconectar'); if (propio) propio.remove();
      barra.classList.add('sf-en-herramienta'); document.body.classList.add('sf-barra-dentro');
      api.aplicar();
    } else document.body.appendChild(barra);
  }
  // ── La barra ──
  document.body.classList.add('sf-con-respuestas');
  const barra = document.createElement('div');
  barra.className = 'sf-barra sf-resp';
  barra.setAttribute('role', 'region');
  barra.setAttribute('aria-label', 'Respuestas a las preguntas');
  barra.innerHTML = '<div class="sf-barra-texto"><p class="sf-cuenta" role="status" aria-live="polite"></p><p class="sf-aviso sf-local" role="status" aria-live="polite" hidden></p>' +
    '<p class="sf-aviso sf-claude" role="status" aria-live="polite" hidden></p></div>' +
    '<div class="sf-barra-botones"><button type="button" class="sf-enviar"></button>' +
    '<button type="button" class="sf-copiar">Copiar las respuestas</button><button type="button" class="sf-reconectar" hidden>Reconectar</button></div>';
  colocarBarra(barra);
  const cuentaEl = barra.querySelector('.sf-cuenta'), avisoEl = barra.querySelector('.sf-local'), claudeEl = barra.querySelector('.sf-claude');
  const enviarB = barra.querySelector('.sf-enviar'), copiarB = barra.querySelector('.sf-copiar'), reconectarB = document.querySelector('.sf-reconectar-icono') || barra.querySelector('.sf-reconectar');
  // «Enviar todas» va en la cabecera de la herramienta, a la izquierda del botón de plegar (y a la vista aunque esté plegada).
  if (cabAcciones) { enviarB.classList.add('sf-enviar-cab'); cabAcciones.prepend(enviarB); }
  let desconectada = '', sinConexion = false, enviando = false, reintento = null;
  const avisar = texto => { avisoEl.textContent = texto || ''; avisoEl.hidden = !texto; };
  const avisarClaude = texto => { claudeEl.textContent = texto || ''; claudeEl.hidden = !texto; };

  function pintar() {
    let elegidas = 0;
    for (const p of preguntas) {
      const r = borrador.preguntas[p.clave] || {};
      const estado = estadoDe(p);
      if (!p.libre && !p.soloInsitu) p.t.classList.toggle('sf-elegida', !!r.opcion);
      for (const o of p.insitu || []) {
        const si = r.opcion === o.letra;
        bloqueDe(o.el).forEach((x, i, todos) => { x.classList.toggle('sf-elegida-insitu', si); x.classList.toggle('sf-elegida-fin', si && i === todos.length - 1); });
        if (o.boton) { o.boton.setAttribute('aria-pressed', String(si)); o.boton.textContent = si ? 'Elegida' : 'Elegir esta'; }
      }
      if (p.caja) {
        const o = (p.insitu || []).find(x => x.letra === r.opcion);
        p.caja.hidden = !o;
        if (o) colocarCaja(p, o);
        if (document.activeElement !== p.areaInsitu && p.areaInsitu.value !== (r.matiz || '')) p.areaInsitu.value = r.matiz || '';
        if (p.area && p.area !== p.areaInsitu && document.activeElement !== p.area && p.area.value !== (r.matiz || '')) p.area.value = r.matiz || '';
        const q = p.caja.querySelector('.sf-quitar'); if (q) q.hidden = !r.opcion;
      }
      for (const o of p.opciones) {
        const si = r.opcion === o.letra;
        o.dt.classList.toggle('sf-marcada', si); o.dd.classList.toggle('sf-marcada', si);
        o.boton.setAttribute('aria-pressed', String(si));
        o.boton.textContent = si ? 'Elegida ' + o.letra : 'Elegir ' + o.letra;
      }
      p.marca.className = 'estado-pregunta sf-estado sf-resp' + (estado ? ' ' + estado : ' abierta');
      p.marca.textContent = estado ? ESTADOS[estado] + (p.libre ? '' : ' · ' + r.opcion) : 'Sin contestar';
      if (p.libre) p.marca.hidden = !estado;
      p.pie.querySelector('.sf-quitar').hidden = !hay(p, r);
      const nota = p.cambiada ? (p.libre ? 'Este punto ha cambiado en la versión nueva del documento: míralo antes de enviar.'
        : 'Esta pregunta ha cambiado en la versión nueva del documento: mírala antes de enviar.')
        : r.enviada && hay(p, r) && !igual(r, r.enviada) ? 'Cambiada desde que la enviaste' + (p.libre ? '' : ' (' + r.enviada.opcion + ')') + ': se manda de nuevo y vale la última.' : '';
      const notaEl = p.pie.querySelector('.sf-nota-ficha');
      notaEl.textContent = nota; notaEl.className = 'sf-nota-ficha' + (nota ? ' sf-cambiada' : '');
      if (pendiente(p)) elegidas++;
    }
    // Sin resumen de cuántas van elegidas o enviadas (lo dice la lista): la línea solo sale cuando hay un aviso necesario.
    enviarB.textContent = 'Enviar todas';
    enviarB.disabled = !preguntas.length || !elegidas || enviando || !!desconectada;
    cuentaEl.textContent = desconectada || (sinConexion ? 'Sin conexión con la sesión de Claude: tus respuestas siguen aquí, y se reconecta sola cada 5 s.' : '');
    cuentaEl.hidden = !cuentaEl.textContent;
    pintarLista();
    // El estado de la conexión: el led de la cabecera (verde, rojo, rojo que parpadea al reintentar) y «Reconectar».
    const estadoConexion = desconectada ? 'desconectada' : sinConexion ? 'reconectando' : 'conectada';
    const textoConexion = { conectada: 'Conectada a la sesión de Claude', reconectando: 'Reconectando con la sesión de Claude…',
      desconectada: 'Página desconectada: ábrela de nuevo desde Claude' }[estadoConexion];
    if (led) { led.dataset.estado = estadoConexion; led.title = textoConexion; led.setAttribute('aria-label', textoConexion); }
    reconectarB.hidden = !sinConexion;
    // Sin conexión «Enviar todas» no sirve: se esconde (queda «Copiar las respuestas») y vuelve al reconectar.
    enviarB.hidden = estadoConexion !== 'conectada';
    // «Copiar las respuestas» solo hace falta sin conexión (o con la página desconectada): conectada, se oculta.
    copiarB.hidden = estadoConexion === 'conectada';
    copiarB.disabled = !preguntas.some(p => hay(p, borrador.preguntas[p.clave]));
  }

  // ── El mensaje ──
  function mensaje(lista) {
    const datos = [meta.tipo ? meta.tipo.toLowerCase() + (meta.tarea ? ' de la tarea ' + meta.tarea : '') : meta.tarea ? 'tarea ' + meta.tarea : '',
      meta.version ? 'versión ' + meta.version : ''].filter(Boolean).join(', ');
    const lineas = ['Respuestas al documento «' + (meta.titulo || document.title) + '»' + (datos ? ' (' + datos + ')' : '') + ', enviadas desde la página:', ''];
    for (const p of lista) {
      const r = borrador.preguntas[p.clave];
      if (p.libre) {
        lineas.push('- Pendiente «' + p.nombre.replace(/[.:;,]+$/, '') + '»' + (p.seccion ? ' (sección «' + p.seccion + '»)' : '') + ': «' + limpio(r.matiz) + '».' +
          (r.enviada && !igual(r, r.enviada) ? ' Cambia la que envié antes.' : ''));
        continue;
      }
      const o = p.opciones.find(x => x.letra === r.opcion) || (p.insitu || []).find(x => x.letra === r.opcion);
      let l = '- ' + p.nombre + (p.numero ? ' (pregunta ' + p.numero + ')' : '') + ': ' + r.opcion +
        (r.opcion === p.recomendada ? ', la recomendada' : '') + (o && o.resumen ? ' (' + o.resumen + ')' : '') + '.';
      if (r.matiz && r.matiz.trim()) l += ' Matiz: «' + limpio(r.matiz) + '».';
      if (r.enviada && r.enviada.opcion && !igual(r, r.enviada)) l += ' Cambia la que envié antes (' + r.enviada.opcion + ').';
      lineas.push(l);
    }
    const sin = preguntas.filter(p => !p.libre && !(borrador.preguntas[p.clave] || {}).opcion);
    if (sin.length) lineas.push('- Sin responder: ' + sin.map(p => p.nombre + (p.numero ? ' (pregunta ' + p.numero + ')' : '')).join(', ') + '.');
    lineas.push('');
    if (meta.huella) lineas.push('Contestadas sobre ' + (meta.version ? 'la versión ' + meta.version : 'el documento') + ' generada de ' + (meta.fuente || 'su .md') + ' con la huella ' + meta.huella + '.');
    lineas.push(meta.alResponder || (meta.skill ? 'Regístralas en el documento (una vuelta, con sf:' + meta.skill + ') y en las decisiones que salgan.'
      : 'Sigue con lo elegido y registra las decisiones que salgan.'));
    return lineas.join('\n');
  }

  async function copiar() {
    const lista = preguntas.filter(p => hay(p, borrador.preguntas[p.clave]));
    const texto = mensaje(lista);
    let ok = false;
    try { await navigator.clipboard.writeText(texto); ok = true; } catch (_) {
      const a = document.createElement('textarea');
      a.value = texto; a.setAttribute('readonly', ''); a.style.position = 'fixed'; a.style.opacity = '0';
      document.body.appendChild(a); a.select();
      try { ok = document.execCommand('copy'); } catch (_) {}
      a.remove();
    }
    avisar(ok ? 'Copiadas: pégalas en el chat de Claude.' : 'No se han podido copiar.');
  }
  copiarB.addEventListener('click', copiar);

  // ── El envío: todo junto, en una petición numerada ──
  let numero = Number.isInteger(SF.ultimo) ? SF.ultimo : 0;
  async function enviar(otraVez) {
    if (enviando || desconectada) return;
    const lista = preguntas.filter(pendiente);
    if (!lista.length) return;
    enviando = true; pintar();
    clearTimeout(reintento);
    const cuerpo = { texto: mensaje(lista), documento: meta.titulo || document.title, ruta: SF.ruta, version: meta.version || '',
      huella: meta.huella || '', kit: VERSION,
      respuestas: lista.map(p => { const r = borrador.preguntas[p.clave]; return { pregunta: p.clave, numero: p.numero, titulo: p.titulo, opcion: r.opcion || '', matiz: r.matiz || '', recomendada: p.recomendada, libre: !!p.libre }; }) };
    let r = null, datos = {};
    try {
      r = await fetch(SF.api + 'respuestas', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-SF-Token': SF.token, 'X-SF-N': String(numero + 1) },
        body: JSON.stringify(cuerpo), cache: 'no-store' });
      try { datos = await r.json(); } catch (_) {}
    } catch (_) { r = null; }
    enviando = false;
    if (r && r.status === 202) {
      numero = datos.n || numero + 1;
      for (const p of lista) { const x = borrador.preguntas[p.clave]; x.enviada = { opcion: x.opcion, matiz: x.matiz || '' }; x.estado = 'enviada'; x.id = datos.id; x.tok = marcaToken; delete x.intento; }
      guardar(); avisar(''); pintar();
      if (window.sfTrabajo) window.sfTrabajo.empezar('respuestas');   // «Claude está con ello…», en la cabecera de la herramienta
      return;
    }
    if (r && r.status === 409 && !otraVez) { numero = Math.max(numero, datos.ultimo || 0); return enviar(true); }
    if (r && r.status === 401) {
      desconectada = datos.error || 'Esta página ya no está conectada: ábrela de nuevo desde la SF.';
      for (const p of lista) { const x = de(p); x.estado = 'guardada'; x.intento = { opcion: x.opcion, matiz: x.matiz || '' }; }
      guardar(); avisar('Tus respuestas siguen guardadas aquí: cópialas o abre la página otra vez desde la SF.'); pintar();
      return;
    }
    // Sin sesión (sf_proxy no contesta) o demasiadas seguidas: se quedan aquí y se reintenta.
    for (const p of lista) { const x = de(p); x.estado = 'guardada'; x.intento = { opcion: x.opcion, matiz: x.matiz || '' }; }
    guardar();
    avisar(r ? (datos.error || 'No se han podido enviar (' + r.status + ').') + ' Se reintenta en 10 s.' : 'Sin conexión con la sesión de Claude: guardadas aquí, se reintenta cada 10 s.');
    pintar();
    reintento = setTimeout(() => enviar(), REINTENTO);
  }
  enviarB.addEventListener('click', () => enviar());
  // «Reconectar»: prueba ya, sin esperar a los 5 s; mientras prueba, el led parpadea.
  reconectarB.addEventListener('click', () => { avisar('Comprobando la conexión…'); consultar().then(() => { if (!sinConexion) avisar(''); else avisar('Sigue sin conexión: se reintenta cada 5 s.'); }); });

  // ── Ponerse al día: acuses, avisos de Claude y versión nueva (decisión 419) ──
  let consultando = null;
  // Los avisos de Claude para esta página los reparte actualizar.js: aquí solo los que van a «Respuestas».
  document.addEventListener('sf-aviso', ev => { if (ev.detail.destino === 'respuestas') avisarClaude(ev.detail.texto); });
  // La marca «Versión nueva» de la herramienta «Respuestas» (la enseña y la atiende actualizar.js, que pone el aviso del centro).
  function marcaRecarga() {
    const ma = document.createElement('button'); ma.type = 'button'; ma.className = 'sf-recargar-marca'; ma.hidden = true;
    ma.title = 'Hay una versión nueva de esta página: actualizar'; ma.setAttribute('aria-label', ma.title); ma.textContent = 'Versión nueva';
    recargaMarca = ma;
    return ma;
  }
  async function consultar() {
    clearTimeout(consultando);
    if (desconectada) return;
    let espera = CONSULTA;
    try {
      const r = await fetch(SF.estado || '/sf/estado', { headers: { 'X-SF-Token': SF.token }, cache: 'no-store' });
      if (r.status === 401) { desconectada = 'Esta página ya no está conectada: ábrela de nuevo desde la SF.'; sinConexion = false; pintar(); return; }
      const e = r.ok ? await r.json() : {};
      const acuses = e.acuses || {};
      const volvio = sinConexion;
      let cambio = sinConexion;
      sinConexion = false;
      if (volvio) avisar('');  // vuelta la conexión, se borra el aviso de sin conexión («Sigue sin conexión…», «Comprobando…»)
      // Al volver la conexión, lo guardado sin enviar se puede enviar: se reintenta ya.
      if (volvio && preguntas.some(p => (borrador.preguntas[p.clave] || {}).estado === 'guardada')) { clearTimeout(reintento); reintento = setTimeout(() => enviar(), 300); }
      for (const p of preguntas) {
        const x = borrador.preguntas[p.clave];
        const a = x && x.tok === marcaToken && x.id && x.estado !== 'guardada' ? acuses[String(x.id)] : null;
        if (a && a !== x.estado) { x.estado = a; cambio = true; }
      }
      if (cambio) { guardar(); pintar(); }
    } catch (_) {
      sinConexion = true;
      pintar();
      espera = RECONEXION;
    }
    consultando = setTimeout(consultar, espera);
  }

  // Poner al día por secciones (actualizar.js, decisión 471): las preguntas de la sección que se sustituye se vuelven a leer
  // y a decorar; lo elegido sigue (se guarda por la clave de la pregunta) salvo en una que la versión nueva ya da por decidida.
  (window.sfAlActualizar = window.sfAlActualizar || []).push({
    nombre: 'respuestas',
    antes: viva => preguntas.filter(p => viva.contains(p.t)).map(p => ({ clave: p.clave, cuerpo: p.cuerpo, titulo: p.titulo })),
    reiniciar: (nueva, viejas) => {
      for (let k = preguntas.length - 1; k >= 0; k--) if (!document.contains(preguntas[k].t)) preguntas.splice(k, 1);
      tarjetas = [...document.querySelectorAll('.tarjeta.pregunta')];
      nueva.querySelectorAll('.tarjeta.pregunta').forEach(t => {
        if (!t.classList.contains('abierta')) { delete borrador.preguntas[t.id || tituloDe(t)]; return; }
        const p = datosDe(t, tarjetas.indexOf(t));
        if (!p.opciones.length) return;
        const vieja = (viejas || []).find(v => v.clave === p.clave);
        if (vieja && (vieja.cuerpo !== p.cuerpo || vieja.titulo !== p.titulo)) p.cambiada = true;
        preguntas.push(p); decorar(p);
      });
      for (const p of preguntas) if (p.insitu) p.insitu = p.insitu.filter(o => document.contains(o.el));
      for (const [p, lista] of enlazarInsitu(insituDe(nueva))) { if (!p.caja && !p.soloInsitu && !p.area) continue; decorarInsitu(p, lista); }
      for (let k = preguntas.length - 1; k >= 0; k--) if (preguntas[k].soloInsitu && !preguntas[k].insitu.length) preguntas.splice(k, 1);
      for (const t of puntosDe(nueva)) {
        const p = datosPendiente(t);
        const vieja = (viejas || []).find(v => v.clave === p.clave);
        if (vieja && vieja.cuerpo !== p.cuerpo) p.cambiada = true;
        preguntas.push(p); decorar(p);
      }
      const vivas = new Set(preguntas.map(p => p.clave));
      for (const k of Object.keys(borrador.preguntas)) if (k.startsWith('pendiente:') && !vivas.has(k)) delete borrador.preguntas[k];
      // Una que la versión nueva ya no trae (decidida y aplicada, decisión 511) olvida lo elegido.
      for (const v of viejas || []) if (!vivas.has(v.clave)) delete borrador.preguntas[v.clave];
      preguntas.sort(enOrden);
      guardar(); pintar();
    },
  });

  pintar();
  // Lo guardado sin llegar se reintenta al abrir conectada.
  if (preguntas.some(p => (borrador.preguntas[p.clave] || {}).estado === 'guardada')) reintento = setTimeout(() => enviar(), 500);
  consultar();
  window.respuestasDocumento = { VERSION, preguntas, borrador, mensaje, enviar, consultar, conectada: true };
})();
