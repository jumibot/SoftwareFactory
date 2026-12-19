/* Herramienta «diagramas» del documento (biblioteca tools/kit_documentos/, tras herramientas.js y lectura.js).
 * Ajustes de los diagramas de la skill diagramas (decisión 302) en una herramienta de la barra lateral, como el buscador
 * o las notas: se ancla en la columna, flota o, en pantalla pequeña, se abre con su botón. Solo aparece si el documento
 * tiene diagramas (<figure class="diagrama">) y está en <html data-herramientas>. Cada cambio vale para todas las figuras.
 * Cada figura parte de lo que eligió su autor: casillas como clases d-no-<ajuste>, selectores como data-d-<ajuste>,
 * tema como data-d-tema (los colores de cada tema los trae el documento, en .diagrama[data-d-tema]). Lo que cambia el
 * lector se recuerda en su navegador, por documento; la copia guardada lleva lo del autor.
 * Grupos de lo general a lo fino: Aspecto general, Cabecera, Cajas, Flechas y etiquetas, Notas, Interacción y Pie;
 * empiezan plegados y se recuerda cuáles abre el lector. «Por defecto» olvida lo que cambió el lector y deja cada figura
 * como la dejó su autor (tarea 576); «Como el original», lo que hace diagram-design, con tinta. */
(function () {
  const api = window.herramientasDocumento;
  if (!api || !api.ACTIVAS.has('diagramas')) return;
  let figs = [...document.querySelectorAll('figure.diagrama')];
  if (!figs.length) return;
  const { ruta, leer, escribir, alCopiar, herramienta, aplicar } = api;
  const temas = (() => { try { return JSON.parse(document.getElementById('diagramas-temas').textContent); } catch (_) { return []; } })();

  // [clave, texto, grupo, como el original]; los selectores llevan además sus opciones. Las etiquetas de los
  // selectores, cortas y de una línea (el grupo ya dice de qué son); las opciones, sin cortar en el ancho de la barra.
  // Solo ajustes que valen en cualquier diagrama: el color y el estilo de cada flecha y etiqueta los dan sus datos.
  const CASILLAS = [
    ['tarjeta', 'Tarjeta: fondo claro, borde fino y esquinas', 'aspecto', true],
    ['letra', 'Letra más grande', 'aspecto', false],
    ['foco', 'Acento de foco', 'aspecto', true],
    ['carriles', 'Carriles con nombre', 'aspecto', true],
    ['chips', 'Chips de tipo', 'cajas', true],
    ['color', 'Colores de los datos', 'flechas', false],
    ['estilos', 'Estilos de los datos (cursiva y discontinua)', 'flechas', true],
    ['notas', 'Notas', 'notas', false],
    ['resaltado', 'Resaltado del recorrido al pasar', 'interaccion', false],
    ['fichas', 'Fichas y HUD al pulsar', 'interaccion', false],
    ['regla', 'Línea sobre el pie', 'pie', true],
    ['recuento', 'Recuento de nodos y flechas', 'pie', true],
  ];
  const SELECTORES = [
    ['tema', 'Tema', 'aspecto', [['documento', 'El del documento']].concat(temas), 'tinta'],
    ['lienzo', 'Fondo', 'aspecto', [['ninguno', 'Sin fondo'], ['papel', 'Claro'], ['tintado', 'Tintado']], 'papel'],
    ['orientacion', 'Orientación', 'aspecto', [['auto', 'Automática'], ['vertical', 'Vertical'], ['horizontal', 'Horizontal']], 'horizontal'],
    ['antetitulo', 'Antetítulo', 'cabecera', [['oculto', 'Oculto'], ['encima', 'Encima del título'], ['lado', 'Al lado del título']], 'encima'],
    ['titulo', 'Título', 'cabecera', [['sans', 'Sans'], ['serifa', 'Serifa grande'], ['serifa-p', 'Serifa pequeña'], ['mono', 'Mono'], ['oculto', 'Oculto']], 'serifa'],
    ['desc', 'Descripción', 'cabecera', [['linea', 'En una línea'], ['completa', 'Completa'], ['corta', 'Primera frase'], ['oculta', 'Oculta']], 'completa'],
    ['forma', 'Forma', 'cajas', [['redondeada', 'Redondeada'], ['croqueta', 'Croqueta']], 'redondeada'],
    ['borde', 'Borde', 'cajas', [['fino', 'Fino'], ['ninguno', 'Sin borde'], ['grueso', 'Grueso']], 'fino'],
    ['fondo', 'Fondo', 'cajas', [['ninguno', 'Sin fondo'], ['papel', 'Claro'], ['tintado', 'Tintado']], 'papel'],
    ['detalle', 'Detalle', 'cajas', [['sans', 'Sans'], ['mono', 'Mono']], 'mono'],
    ['grosor', 'Grosor', 'flechas', [['fino', 'Fino'], ['normal', 'Normal'], ['grueso', 'Grueso']], 'fino'],
    ['punta', 'Punta', 'flechas', [['llena', 'Triángulo lleno'], ['abierta', 'Abierta'], ['ninguna', 'Ninguna']], 'llena'],
    ['esquinas', 'Esquinas', 'flechas', [['redondeadas', 'Redondeadas'], ['rectas', 'En ángulo recto']], 'redondeadas'],
    ['recuadro', 'Recuadro', 'notas', [['sin', 'Sin borde'], ['fino', 'Borde fino'], ['barra', 'Barra de acento']], 'sin'],
    ['fondo-nota', 'Fondo', 'notas', [['ninguno', 'Sin fondo'], ['papel', 'Claro'], ['tintado', 'Tintado']], 'tintado'],
    ['tamano-nota', 'Tamaño', 'notas', [['compacto', 'Compacto'], ['normal', 'Normal'], ['amplio', 'Amplio']], 'normal'],
    ['lugar-nota', 'Ubicación', 'notas', [['hueco', 'En el hueco libre'], ['debajo', 'Debajo'], ['lado', 'Al lado']], 'hueco'],
    ['cabecera-nota', 'Cabecera', 'notas', [['mono', 'Mono'], ['negrita', 'Negrita']], 'mono'],
    ['ayuda', 'Ayuda', 'interaccion', [['encima', 'Encima'], ['debajo', 'Debajo'], ['discreta', 'Debajo, discreta'], ['oculta', 'Oculta']], 'oculta'],
    ['cajas', 'Plegado', 'interaccion', [['plegadas', 'Todas plegadas'], ['desplegadas', 'Todas desplegadas'], ['acordeon', 'Máximo una desplegada']], 'desplegadas'],
    ['recorrido', 'Recorrido', 'interaccion', [['segundo', 'Segundo color'], ['acento', 'Acento'], ['grueso', 'Más grueso']], 'acento'],
    ['pie', 'Pie', 'pie', [['dos', 'A dos lados'], ['izquierda', 'Todo a la izquierda'], ['derecha', 'Todo a la derecha'], ['centrado', 'Centrado'], ['oculto', 'Oculto']], 'dos'],
  ];
  const GRUPOS = [['aspecto', 'Aspecto general'], ['cabecera', 'Cabecera'], ['cajas', 'Cajas'], ['flechas', 'Flechas y etiquetas'],
    ['notas', 'Notas'], ['interaccion', 'Interacción'], ['pie', 'Pie']];
  if (!temas.some(t => t[0] === 'tinta')) SELECTORES[0][4] = 'documento';

  // Lo que eligió el autor en cada figura, para la copia guardada.
  let autor = figs.map(f => ({ clase: f.className, tema: f.getAttribute('data-d-tema'),
    datos: Object.fromEntries(SELECTORES.slice(1).map(([k]) => [k, f.getAttribute('data-d-' + k)])) }));
  const leerFig = (f, k) => k === 'tema' ? (f.getAttribute('data-d-tema') || 'documento') : f.getAttribute('data-d-' + k);
  function poner(f, k, v) {
    if (typeof v === 'boolean') f.classList.toggle('d-no-' + k, !v);
    else if (k === 'tema') { if (v === 'documento') f.removeAttribute('data-d-tema'); else f.setAttribute('data-d-tema', v); }
    else f.setAttribute('data-d-' + k, v);
  }
  // Una figura, como la dejó su autor; las clases que no son ajustes (las que pone la página al usarla) no se tocan.
  function comoElAutor(f, a) {
    const de = new Set(a.clase.split(/\s+/));
    CASILLAS.forEach(([k]) => f.classList.toggle('d-no-' + k, de.has('d-no-' + k)));
    poner(f, 'tema', a.tema || 'documento');
    Object.entries(a.datos).forEach(([k, v]) => { if (v == null) f.removeAttribute('data-d-' + k); else if (f.getAttribute('data-d-' + k) !== v) f.setAttribute('data-d-' + k, v); });
  }
  const CLAVE = 'documento-diagramas:' + ruta;
  let pref = leer(CLAVE, {}) || {};
  const todo = () => { figs.forEach(f => Object.entries(pref).forEach(([k, v]) => poner(f, k, v))); };
  todo();
  // Poner al día por secciones (actualizar.js, decisión 471): las figuras nuevas entran en la lista y reciben los ajustes.
  (window.sfAlActualizar = window.sfAlActualizar || []).push({ nombre: 'diagramas-ajustes', reiniciar: () => {
    const conocidas = new Map(figs.map((f, i) => [f, autor[i]]));
    figs = [...document.querySelectorAll('figure.diagrama')];
    autor = figs.map(f => conocidas.get(f) || { clase: f.className, tema: f.getAttribute('data-d-tema'),
      datos: Object.fromEntries(SELECTORES.slice(1).map(([k]) => [k, f.getAttribute('data-d-' + k)])) });
    todo();
  } });

  // Carriles y chips solo existen si los datos de la figura los pidieron: si ninguna los lleva, la casilla no se usa.
  // (Los chips de una carpeta cerrada aún no están dibujados: lo dice su data-chips.)
  const hay = { carriles: !!document.querySelector('.diagrama .d-carril-g'), chips: !!document.querySelector('.diagrama .d-chip, .diagrama .d-vista[data-chips]'),
    fichas: !!document.querySelector('.diagrama [data-ficha]'),
    foco: !!document.querySelector('.diagrama .foco, .diagrama .d-principal') || [...document.querySelectorAll('.diagrama script.esq-spec')].some(conFoco) };
  // Un esquema dibuja su foco al desplegarse: lo dicen sus datos.
  function conFoco(s) { try { const d = JSON.parse(s.textContent); return !!d.foco || d.cajas.some(c => c.estilo === 'foco'); } catch (_) { return false; } }
  const fila = ([k, texto]) => {
    const falta = k in hay && !hay[k];
    return `<label class="lc-fila"${falta ? ' title="Ninguna figura los lleva: se piden en sus datos"' : ''}><input type="checkbox" data-dg="${k}"${falta ? ' disabled' : ''}> ${texto}</label>`;
  };
  const selector = ([k, texto, , ops]) => `<label class="lc-fila lc-modo dg-sel"><span>${texto}</span><select data-dg="${k}">` +
    ops.map(([v, t]) => `<option value="${v}">${t}</option>`).join('') + '</select></label>';
  const grupo = ([g, titulo]) => `<details class="dg-grupo" data-grupo="${g}"><summary>${titulo}</summary>` +
    SELECTORES.filter(x => x[2] === g).map(selector).join('') + CASILLAS.filter(x => x[2] === g).map(fila).join('') + '</details>';
  const t = herramienta('diagramas', 'Diagramas', 'Diagramas',
    '<div class="herr-lectura dg-ajustes"><div class="dg-acciones"><button type="button" class="lc-tablas" data-dg-poner="def">Por defecto</button>' +
    '<button type="button" class="lc-tablas" data-dg-poner="orig">Como el original</button></div>' + GRUPOS.map(grupo).join('') +
    `<p class="lc-ayuda">Vale para ${figs.length === 1 ? 'la figura' : 'las ' + figs.length + ' figuras'} del documento. Se recuerda en este navegador, para este documento.</p></div>`);
  // Los grupos empiezan plegados; el que abra el lector se recuerda, como los ajustes («Por defecto» no los toca).
  const CLAVE_G = 'documento-diagramas-grupos:' + ruta;
  const abiertos = leer(CLAVE_G, []) || [];
  t.el.querySelectorAll('.dg-grupo').forEach(d => {
    d.open = abiertos.includes(d.dataset.grupo);
    d.addEventListener('toggle', () => escribir(CLAVE_G, [...t.el.querySelectorAll('.dg-grupo[open]')].map(x => x.dataset.grupo)));
  });

  const controles = [...t.el.querySelectorAll('[data-dg]')];

  // La horizontal que no cabe (data-sin-h en la figura, con las variantes que no la tienen): si no cabe en ninguna
  // figura, la opción se desactiva; si no cabe en algunas, al elegirla se dice cuántas se quedan en vertical.
  const sinH = f => (f.dataset.sinH || '').split(' ').filter(Boolean).length;
  const opH = t.el.querySelector('select[data-dg="orientacion"] option[value="horizontal"]');
  if (opH && figs.every(f => sinH(f) === 4)) { opH.disabled = true; opH.textContent = 'Horizontal (no cabe)'; }
  const avisoH = document.createElement('p');
  avisoH.className = 'lc-ayuda dg-aviso-h'; avisoH.hidden = true;
  const selH = t.el.querySelector('select[data-dg="orientacion"]');
  if (selH) selH.closest('label').after(avisoH);

  function pintar() {
    const f = figs[0];
    for (const c of controles) {
      const k = c.dataset.dg;
      if (c.type === 'checkbox') c.checked = !f.classList.contains('d-no-' + k) && !c.disabled;
      else c.value = leerFig(f, k) || c.options[0].value;
    }
    const n = figs.filter(f => sinH(f)).length;
    avisoH.hidden = !(selH && selH.value === 'horizontal' && n);
    avisoH.textContent = n === figs.length ? 'No cabe en horizontal: se ve en vertical.'
      : `${n} de ${figs.length} no caben en horizontal: se ven en vertical.`;
  }
  controles.forEach(c => c.addEventListener('change', () => {
    pref[c.dataset.dg] = c.type === 'checkbox' ? c.checked : c.value;
    escribir(CLAVE, pref); todo(); pintar();
  }));
  t.el.querySelectorAll('[data-dg-poner]').forEach(b => b.addEventListener('click', () => {
    pref = {};
    if (b.dataset.dgPoner === 'orig') {       // tinta, la piel de diagram-design
      CASILLAS.forEach(x => { if (!(x[0] in hay) || hay[x[0]]) pref[x[0]] = x[3]; });
      SELECTORES.forEach(x => { pref[x[0]] = x[4]; });
    } else figs.forEach((f, i) => comoElAutor(f, autor[i]));
    escribir(CLAVE, pref); todo(); pintar();
  }));
  pintar();
  aplicar();

  // En la copia guardada, cada figura como la dejó su autor.
  alCopiar.push(c => c.querySelectorAll('figure.diagrama').forEach((f, i) => {
    const a = autor[i]; if (!a) return;
    f.className = a.clase;
    if (a.tema) f.setAttribute('data-d-tema', a.tema); else f.removeAttribute('data-d-tema');
    Object.entries(a.datos).forEach(([k, v]) => { if (v == null) f.removeAttribute('data-d-' + k); else f.setAttribute('data-d-' + k, v); });
  }));
})();
