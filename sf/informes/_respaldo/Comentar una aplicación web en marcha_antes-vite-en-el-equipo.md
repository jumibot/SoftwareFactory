---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Señalas un elemento de tu aplicación y escribes qué cambiar; // Claude lo cambia y la pantalla se pone al día sola, sin recargar.
subtitulo: Cómo puede el sf_proxy de hoy envolver, con cambios mínimos, el frontal React de un proyecto en desarrollo, en la misma máquina, para comentarlo como un documento y ver el cambio al momento.
version: Versión 2.15 · 19/12/2026
estado: Propuesta · Tarea 549
destino: proyecto
herramientas: buscador lectura cabecera tablas diagramas
menu: secciones
tipo: Informe de diseño
pie: Informe de la tarea «Comentar la interfaz de una aplicación web en marcha con sf_proxy» (549). Parte del código de sf_proxy (tools/sf_proxy.py), del mod (hooks/proxy.ts) y del kit de comentarios (kit_documentos/comentarios.js) de la SF, del frontal, el nginx y los scripts de la máquina virtual de ReHuse, y de Vite 5.4 y React 18 instalados en otro proyecto del equipo. Espera la decisión del propietario de la Software Factory.
---
# Comentar una aplicación web en marcha

> **Alcance**
> Solo para el desarrollo y en local, en el equipo donde corre Claude. **El caso principal es el del propietario**: Windows Home, con los contenedores Docker de la aplicación dentro de una máquina virtual de VirtualBox en ese equipo, a la que se llega por los reenvíos de puertos de su tarjeta NAT (así está montado ReHuse). **La primera prueba piloto será ReHuse**, en ese equipo. También vale con la aplicación directamente en Windows o en Docker del propio Windows. Primero, frontales React con Vite y React Fast Refresh; otros frameworks y las aplicaciones sin servidor de desarrollo quedan para después. Nada de producción, servidores remotos ni acceso desde otras máquinas. **Solo para desarrollo local; la aplicación no se expone fuera de la LAN, así que no se diseña protección.**

## Resumen | Un retoque de interfaz en caliente, de punta a punta | Resumen {#resumen}

Señalas un elemento de tu aplicación mientras funciona, escribes qué cambiar y Claude lo cambia en el código; la pantalla se pone al día sola.

Claude abre la aplicación por la dirección de sf_proxy, `http://127.0.0.1:<puerto de sf_proxy>/`, y entras con tu usuario. Señalas un elemento y escribes, por ejemplo, «esto más pequeño» en una ventanita dentro de la página. El comentario llega al chat de Claude con la pantalla, el elemento, su texto, el componente React y su archivo. Claude cambia ese código y **el componente se actualiza sin recargar la página ni perder el estado ni la sesión**. Lo que ves junta dos sitios: la pantalla sale del código de tu tarea; los datos, de la instalación de prueba.

Lo hacen tres piezas de la SF, alrededor de tu aplicación y de Vite, su servidor de desarrollo:

- **sf_proxy** va delante de Vite y mete el kit en las páginas. Hay uno por sesión de Claude, con el puerto de su proyecto.
- **El kit de comentarios** es la ventanita: deja señalar, averigua de qué componente se trata y enseña la respuesta.
- **El mod de la SF**, dentro de Claude Code, arranca sf_proxy y une la página con el chat.

Cada pieza, por dentro, en [Cómo funcionan sf_proxy, el mod y el kit](#minimo). Antes de usarlo conviene leer [lo que no se puede](#limites) y, si tu aplicación está en VirtualBox, [cómo se monta](#recomendacion-virtualbox).

<div id="ciclo-retoque" markdown="1">

<div class="cr-anotado">
<ul class="cr-notas"><li data-de="6" style="--c:var(--segundo)"><b>6</b> sf_proxy nunca llama al kit: por eso es el kit quien pregunta, cada 10 s si la pestaña está oculta.</li><li data-de="C" style="--c:var(--primario-texto, var(--primario))"><b>C</b> El websocket pasa tal cual por sf_proxy, sin tocar el kit.</li><li data-de="/api" style="--c:var(--texto)"><b>/api</b> La API y los datos son los de la instalación de prueba: un cambio que también toca la API no se ve hasta publicarlo allí.</li></ul>
<figure class="diagrama d-gen d-no-tarjeta d-no-letra d-no-carriles d-no-chips d-no-recuento" data-diagrama data-d-cajas="plegadas" data-d-forma="redondeada" data-d-borde="fino" data-d-fondo="papel" data-d-orientacion="auto" data-d-antetitulo="oculto" data-d-titulo="oculto" data-d-desc="oculta" data-d-pie="oculto" data-d-ayuda="oculta" data-d-recorrido="grueso" data-d-lienzo="papel" data-d-grosor="fino" data-d-punta="llena" data-d-esquinas="redondeadas" data-d-detalle="sans" data-d-recuadro="sin" data-d-fondo-nota="ninguno" data-d-tamano-nota="normal" data-d-lugar-nota="lado" data-d-cabecera-nota="mono" data-plegadas="app kit resto coment avisos vite mod claude api bd codigo">
<style>
#ciclo-retoque { --mo: ui-monospace, Consolas, monospace; }
:where(#ciclo-retoque) .d-gen { --rot: color-mix(in srgb, var(--texto-tenue) 55%, var(--texto)); }
:where(#ciclo-retoque) .d-gen svg.ancho { max-width: 946px; }
:where(#ciclo-retoque) .d-gen svg.vertical { max-width: 440px; }
:where(#ciclo-retoque) .d-gen .d-cauces { display: flex; flex-wrap: wrap; gap: .3rem 1.1rem; margin: 0 0 .6rem; font: .75rem/1.4 var(--mono, ui-monospace, monospace); letter-spacing: .06em; text-transform: uppercase; color: var(--texto-suave); }
:where(#ciclo-retoque) .d-gen .d-cauce { display: inline-flex; align-items: center; gap: .4rem; }
:where(#ciclo-retoque) .d-gen .d-cauce-m:not([class*="d-c-"]) { border-color: var(--texto-suave); }
:where(#ciclo-retoque) .d-gen .cr-ico { color: var(--texto-suave); }
:where(#ciclo-retoque) .d-gen .cr-rotulo .cr-ico { color: var(--rot); }
:where(#ciclo-retoque) .d-gen .cr-plegado .cr-ico { color: var(--texto); }
:where(#ciclo-retoque) .d-gen .cr-marco { fill: none; stroke: color-mix(in srgb, var(--texto-tenue) 75%, var(--borde)); stroke-width: 1; }
:where(#ciclo-retoque) .d-gen .d-caja { fill: var(--superficie); stroke: var(--texto-suave); stroke-width: 1.2; }
:where(#ciclo-retoque) .d-gen .d-caja.d-toque, :where(#ciclo-retoque) .d-gen .cr-toque { fill: transparent; stroke: none !important; pointer-events: all; }
:where(#ciclo-retoque) .d-gen .d-on .d-caja, :where(#ciclo-retoque) .d-gen [data-nodo]:focus-visible .d-caja, :where(#ciclo-retoque) .d-gen g:has(+ .cr-plega:focus-visible) .d-caja { stroke: var(--primario-linea, var(--primario)); stroke-width: 2.4; }
:where(#ciclo-retoque) .d-gen .cr-nom { font-size: 14px; font-weight: 650; fill: var(--texto); }
:where(#ciclo-retoque) .d-gen .cr-sub { font-size: 10.5px; fill: var(--texto-suave); }
:where(#ciclo-retoque) .d-gen .cr-mono { font-family: var(--mo); font-size: 10px; fill: var(--texto-suave); }
:where(#ciclo-retoque) .d-gen .cr-rot { font-family: var(--mo); font-size: 9.5px; font-weight: 600; fill: var(--rot); }
:where(#ciclo-retoque) .d-gen .cr-fl { fill: none; stroke-width: calc(var(--d-fl) + .4); }
:where(#ciclo-retoque) .d-gen .cr-fl.cr-fon { stroke: var(--texto-suave); stroke-width: var(--d-fl); }
:where(#ciclo-retoque) .d-gen .d-discontinua { stroke-dasharray: 5 4; }
/* el recorrido «Más grueso», el de partida: cada flecha con su color y la caja con el acento */
:where(#ciclo-retoque) .d-gen[data-d-recorrido="grueso"] .cr-fl[data-de].d-on { stroke-width: calc(var(--d-fl) * 2 + .2); }
:where(#ciclo-retoque) .d-gen[data-d-recorrido="grueso"]:not(.d-no-color) .cr-men[data-de].d-on { stroke: var(--segundo); }
:where(#ciclo-retoque) .d-gen[data-d-recorrido="grueso"]:not(.d-no-color) .cr-mod[data-de].d-on { stroke: var(--primario-linea, var(--primario)); }
:where(#ciclo-retoque) .d-gen[data-d-recorrido="grueso"] .d-nodo.d-on > .d-caja { stroke: var(--primario-linea, var(--primario)); stroke-width: 2.4; }
:where(#ciclo-retoque) .d-gen .cr-p-men path { fill: var(--segundo); fill: context-stroke; }
:where(#ciclo-retoque) .d-gen .cr-p-mod path { fill: var(--primario-linea, var(--primario)); fill: context-stroke; }
:where(#ciclo-retoque) .d-gen .cr-p-fon path { fill: var(--texto-suave); fill: context-stroke; }
:where(#ciclo-retoque) .d-gen .cr-tx, :where(#ciclo-retoque) .d-gen .cr-n { font-family: var(--mo); font-size: 9.5px; fill: var(--texto-suave); }
:where(#ciclo-retoque) .d-gen .cr-n { font-weight: 700; }
:where(#ciclo-retoque) .d-gen .cr-menos { fill: var(--d-papel); stroke: var(--texto-suave); stroke-width: 1; }
:where(#ciclo-retoque) .d-gen .cr-menos-s { fill: none; stroke: var(--texto-suave); stroke-width: 1.2; }
:where(#ciclo-retoque) .d-gen .cr-mas { fill: var(--d-papel); stroke: var(--texto-suave); stroke-width: 1.1; }
:where(#ciclo-retoque) .d-gen .cr-mas-s { fill: none; stroke: var(--texto-suave); stroke-width: 1.3; }
:where(#ciclo-retoque) .d-gen [data-pliega] { cursor: pointer; outline: none; }
:where(#ciclo-retoque) .d-gen :is(.cr-plegado:focus-visible, .cr-rotulo:focus-visible, .cr-plegado.d-on) .cr-ico { color: var(--primario-linea, var(--primario)); }
:where(#ciclo-retoque) .d-gen[data-d-recorrido="segundo"] .cr-plegado.d-on .cr-ico { color: var(--segundo); }
:where(#ciclo-retoque) .d-gen :is(.cr-plegado, .cr-rotulo):focus-visible text { fill: var(--primario-texto, var(--primario)); text-decoration: underline; }
:where(#ciclo-retoque) .d-gen .cr-abre:focus-visible .cr-mas { stroke: var(--primario-linea, var(--primario)); stroke-width: 2.4; }
:where(#ciclo-retoque) .d-gen .cr-tec { margin-top: .6rem; padding-top: .5rem; border-top: 1px solid var(--borde); font-size: .875rem; color: var(--texto-suave); }
#ciclo-retoque { container-type: inline-size; }
#ciclo-retoque .cr-notas { list-style: none; margin: 1.2rem 0 0; padding: 0; font-size: .9rem; line-height: 1.45; color: var(--texto-suave); }
#ciclo-retoque .cr-notas li { margin: 0 0 .45rem; padding: 0; }
#ciclo-retoque .cr-notas li::before { content: none; }
#ciclo-retoque .cr-notas b { margin-right: .35em; font: 700 .95em/1 var(--mo); color: var(--c, var(--texto)); }
#ciclo-retoque .cr-notas + figure { margin-top: 1rem; }
#ciclo-retoque .cr-anotado:has(> :is([data-d-lugar-nota="hueco"], [data-d-lugar-nota="debajo"])) { display: flex; flex-direction: column; }
#ciclo-retoque .cr-anotado > figure { min-width: 0; width: 100%; box-sizing: border-box; }
#ciclo-retoque .cr-anotado:has(> .d-no-notas) > .cr-notas { display: none; }
#ciclo-retoque .cr-anotado:has(> :is([data-d-lugar-nota="hueco"], [data-d-lugar-nota="debajo"])) > .cr-notas { order: 1; margin-top: 1rem; }
@container (min-width: 998px) {
#ciclo-retoque .cr-anotado:has(> [data-d-lugar-nota="lado"]:not(.d-no-notas)) { display: grid; grid-template-columns: minmax(0, 1fr) 946px; column-gap: 10px; margin: 0 -24px 0 -20px; }
#ciclo-retoque .cr-anotado:has(> [data-d-lugar-nota="lado"]) > .cr-notas { position: relative; margin: 0; font-size: .75rem; line-height: 1.35; hyphens: auto; }
#ciclo-retoque .cr-anotado:has(> [data-d-lugar-nota="lado"]) > .cr-notas.cr-puestas li { position: absolute; left: 0; right: 0; margin: 0; }
}
@container (min-width: 1160px) {
#ciclo-retoque .cr-anotado:has(> [data-d-lugar-nota="lado"]:not(.d-no-notas)) { column-gap: 20px; margin-inline: 0; }
#ciclo-retoque .cr-anotado:has(> [data-d-lugar-nota="lado"]) > .cr-notas { font-size: .875rem; line-height: 1.4; hyphens: manual; }
}
#ciclo-retoque .cr-anotado:has(> [data-d-tamano-nota="compacto"]) > .cr-notas li { font-size: .88em; }
#ciclo-retoque .cr-anotado:has(> [data-d-tamano-nota="amplio"]) > .cr-notas li { font-size: 1.14em; }
#ciclo-retoque .cr-anotado:has(> [data-d-cabecera-nota="negrita"]) > .cr-notas b { font-family: inherit; }
#ciclo-retoque .cr-anotado:has(> :is([data-d-fondo-nota="papel"], [data-d-fondo-nota="tintado"], [data-d-recuadro="fino"])) > .cr-notas li { padding: 5px 7px; }
#ciclo-retoque .cr-anotado:has(> [data-d-fondo-nota="papel"]) > .cr-notas li { background: var(--superficie); }
#ciclo-retoque .cr-anotado:has(> [data-d-fondo-nota="tintado"]) > .cr-notas li { background: var(--fondo-medio); color: var(--texto); }
#ciclo-retoque .cr-anotado:has(> [data-d-recuadro="fino"]) > .cr-notas li { border: 1px solid var(--borde); }
#ciclo-retoque .cr-anotado:has(> [data-d-recuadro="barra"]) > .cr-notas li { border-left: 3px solid var(--primario-linea, var(--primario)); padding-left: 8px; }
:where(#ciclo-retoque) .d-gen:not(.d-no-letra) svg :is(.d-et.cr-et, .d-nodo > [text-anchor="start"]) { transform-origin: left center; }
:where(#ciclo-retoque) .d-gen:not(.d-no-letra) svg .d-et.cr-izq { transform-origin: right center; }
/* lo que enciende la herramienta «Diagramas»: cabecera, ayuda, pie y la horizontal donde no cabe */
:where(#ciclo-retoque) .d-gen[data-d-antetitulo="oculto"][data-d-titulo="oculto"][data-d-desc="oculta"] .d-cabecera { display: none; }
:where(#ciclo-retoque) .d-gen[data-d-orientacion="horizontal"] .cr-lienzo { overflow-x: auto; }
:where(#ciclo-retoque) .d-gen[data-d-orientacion="horizontal"] svg.ancho { min-width: 860px; }
@media print {
#ciclo-retoque .cr-anotado { break-inside: avoid; }
#ciclo-retoque .d-gen[data-d-lienzo="papel"]:not([data-d-tema]) { background: none; }
#ciclo-retoque .d-gen .cr-lienzo svg { max-height: none; width: 100%; }
#ciclo-retoque .d-gen svg.ancho { min-width: 0 !important; }
#ciclo-retoque .d-gen:not([data-d-orientacion="vertical"]) svg.ancho { display: block !important; }
#ciclo-retoque .d-gen:not([data-d-orientacion="vertical"]) svg.vertical, #ciclo-retoque .cr-plega, #ciclo-retoque :is(.cr-mas, .cr-mas-s), #ciclo-retoque .cr-rotulo :is(.cr-menos, .cr-menos-s) { display: none !important; }
}
</style>
<svg aria-hidden="true" focusable="false" style="position:absolute;width:0;height:0"><defs><symbol id="cr-navegador" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18"/><path d="M6 6.5h.01M8.6 6.5h.01" stroke-width="2"/></g></symbol><symbol id="cr-terminal" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9.5l3 2.5-3 2.5M12.5 15h4.5"/></g></symbol><symbol id="cr-proxy" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="8" y="4.5" width="8" height="15" rx="1.5"/><path d="M2 8.5h8.5a1.5 1.5 0 0 1 1.5 1.5v4a1.5 1.5 0 0 0 1.5 1.5H21.5M19 13l2.5 2.5L19 18"/></g></symbol><symbol id="cr-equipo" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M8 20h8M12 16v4"/></g></symbol><symbol id="cr-servidor" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="3" width="16" height="8" rx="1.5"/><rect x="4" y="13" width="16" height="8" rx="1.5"/><path d="M7.5 7h.01M7.5 17h.01" stroke-width="2"/><path d="M11 7h6M11 17h6"/></g></symbol><symbol id="cr-almacen" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2.5" width="16" height="19" rx="2"/><circle cx="12" cy="10" r="5"/><circle cx="12" cy="10" r="1"/><path d="M16.5 17.5l-3.6-6.6"/><path d="M7.2 18.5h.01" stroke-width="2"/></g></symbol><symbol id="cr-bd" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5.5" rx="7" ry="2.5"/><path d="M5 5.5v13c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5v-13"/><path d="M5 12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5"/></g></symbol><symbol id="cr-api" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M7 4H6a2 2 0 0 0-2 2v3.6c0 1.1-.7 2-1.6 2.4.9.4 1.6 1.3 1.6 2.4V18a2 2 0 0 0 2 2h1"/><path d="M17 4h1a2 2 0 0 1 2 2v3.6c0 1.1.7 2 1.6 2.4-.9.4-1.6 1.3-1.6 2.4V18a2 2 0 0 1-2 2h-1"/><path d="M10.3 8V6M13.7 8V6"/><rect x="9" y="8" width="6" height="5" rx="1.2"/><path d="M12 13v4.5"/></g></symbol><symbol id="cr-servicio" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M9.5 10l-2 2 2 2M14.5 10l2 2-2 2M12.8 9.3l-1.6 5.4"/></g></symbol><symbol id="cr-correo" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5l8.5 6 8.5-6"/></g></symbol></defs></svg>
<div class="d-cabecera"><p class="d-antetitulo">ARQUITECTURA</p><p class="d-titulo">sf_proxy reparte todo lo que sale del navegador</p><p class="d-desc"><span class="d-desc-1">Los comentarios van a Claude Code y lo demás, a Vite.</span><span class="d-desc-resto"> Las respuestas de Claude esperan en sf_proxy a que el kit pregunte por ellas.</span></p></div>
<p class="d-ayuda">Pulsa una caja para ver su ficha; el «+» y el «−» la despliegan y la pliegan. Pasa el ratón o llega con el tabulador para resaltar su recorrido. Escape cierra la ficha.</p>
<p class="d-cauces" role="note"><span class="d-cauce"><span class="d-cauce-m d-c-segundo" aria-hidden="true"></span>Mensajes</span><span class="d-cauce"><span class="d-cauce-m d-c-acento" aria-hidden="true"></span>Modificaciones</span><span class="d-cauce"><span class="d-cauce-m" aria-hidden="true"></span>Lo demás que pide la aplicación</span></p>
<div class="cr-lienzo"><svg class="ancho solo-ancho" viewBox="0 0 860 884" role="group" aria-labelledby="cra-t cra-d"><title id="cra-t">sf_proxy recibe todo lo que sale del navegador y lo reparte según el tipo de petición</title><desc id="cra-d">Mensajes: el kit envía el comentario a sf_proxy, que lo pasa al mod y este a Claude; Claude contesta por el mod, sf_proxy guarda el aviso y el kit lo recoge al preguntar. Modificaciones: Claude edita el código del proyecto, Vite lo ve y manda la recarga por el websocket, a través de sf_proxy, hasta la aplicación. Todo lo demás que pide la aplicación pasa por sf_proxy a Vite, y Vite lleva /api a la API, que guarda en la base de datos. El código es el de la rama de la tarea, en el disco; la API y la base de datos son las de la instalación de prueba.</desc><defs><marker id="cra-men" class="cr-p-men" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" viewBox="0 0 10 10" refX="9" refY="5" orient="auto-start-reverse"><path class="d-punta d-pl" d="M0,0L10,5L0,10z"/><path class="d-punta d-pa" d="M0,0L10,5L0,10L0,7.6L5.5,5L0,2.4z"/></marker><marker id="cra-mod" class="cr-p-mod" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" viewBox="0 0 10 10" refX="9" refY="5" orient="auto-start-reverse"><path class="d-punta d-pl" d="M0,0L10,5L0,10z"/><path class="d-punta d-pa" d="M0,0L10,5L0,10L0,7.6L5.5,5L0,2.4z"/></marker><marker id="cra-fon" class="cr-p-fon" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" viewBox="0 0 10 10" refX="9" refY="5" orient="auto-start-reverse"><path class="d-punta d-pl" d="M0,0L10,5L0,10z"/><path class="d-punta d-pa" d="M0,0L10,5L0,10L0,7.6L5.5,5L0,2.4z"/></marker></defs><path class="cr-marco" d="M12,4H848q8,0 8,8V107q0,8 -8,8H12q-8,0 -8,-8V12q0,-8 8,-8Z"/><path class="cr-marco" d="M12,173H848q8,0 8,8V298q0,8 -8,8H12q-8,0 -8,-8V181q0,-8 8,-8Z"/><path class="cr-marco" d="M448,364H848q8,0 8,8V584q0,8 -8,8H448q-8,0 -8,-8V372q0,-8 8,-8Z"/><path class="cr-marco" d="M12,650H148q8,0 8,8V870q0,8 -8,8H12q-8,0 -8,-8V658q0,-8 8,-8Z"/><path class="cr-marco" d="M192,650H848q8,0 8,8V753q0,8 -8,8H192q-8,0 -8,-8V658q0,-8 8,-8Z"/><path class="d-fl cr-fl cr-fon" data-de="app" data-a="resto" marker-end="url(#cra-fon)" data-da="M130,60L170,60L170,238L132,238" d="M130,60L162,60Q170,60 170,68L170,230Q170,238 162,238L132,238"/><path class="d-fl cr-fl cr-fon" data-de="resto" data-a="vite" marker-end="url(#cra-fon)" data-da="M130,251L170,251L170,377L132,377" d="M130,251L162,251Q170,251 170,259L170,369Q170,377 162,377L132,377"/><path class="d-fl cr-fl cr-fon" data-de="vite" data-a="api" marker-end="url(#cra-fon)" data-da="M84,396.5L30,396.5L30,730L55,730" d="M84,396.5L38,396.5Q30,396.5 30,404.5L30,722Q30,730 38,730L55,730"/><path class="d-fl cr-fl cr-fon" data-de="api" data-a="bd" marker-end="url(#cra-fon)" data-da="M80,773L80,801" d="M80,773L80,801"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="kit" data-a="coment" marker-end="url(#cra-men)" data-da="M625,60L500,60L500,229" d="M625,60L508,60Q500,60 500,68L500,229"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="coment" data-a="mod" marker-end="url(#cra-men)" data-da="M500,294L500,413.5L623,413.5" d="M500,294L500,405.5Q500,413.5 508,413.5L623,413.5"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="mod" data-a="claude" marker-end="url(#cra-men)" data-da="M625,426.5L500,426.5L500,537L623,537" d="M625,426.5L508,426.5Q500,426.5 500,434.5L500,529Q500,537 508,537L623,537"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="claude" data-a="mod" marker-end="url(#cra-men)" data-da="M671,537L816,537L816,420L673,420" d="M671,537L808,537Q816,537 816,529L816,428Q816,420 808,420L673,420"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="mod" data-a="avisos" marker-end="url(#cra-men)" data-da="M671,407L816,407L816,251L757,251" d="M671,407L808,407Q816,407 816,399L816,259Q816,251 808,251L757,251"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="avisos" data-a="kit" marker-end="url(#cra-men)" data-da="M755,238L816,238L816,60L673,60" d="M755,238L808,238Q816,238 816,230L816,68Q816,60 808,60L673,60"/><path class="d-fl cr-fl cr-men d-l-segundo d-discontinua" data-de="kit" data-a="avisos" marker-end="url(#cra-men)" data-da="M648,103L648,251L707,251" d="M648,103L648,243Q648,251 656,251L707,251"/><path class="d-fl cr-fl cr-mod d-l-acento" data-de="claude" data-a="codigo" marker-end="url(#cra-mod)" data-da="M648,580L648,706L434,706" d="M648,580L648,698Q648,706 640,706L434,706"/><path class="d-fl cr-fl cr-mod d-l-acento" data-de="codigo" data-a="vite" marker-end="url(#cra-mod)" data-da="M386,706L170,706L170,390L132,390" d="M386,706L178,706Q170,706 170,698L170,398Q170,390 162,390L132,390"/><path class="d-fl cr-fl cr-mod d-l-acento" data-de="vite" data-a="resto" marker-end="url(#cra-mod)" data-da="M84,383.5L44,383.5L44,257.5L82,257.5" d="M84,383.5L52,383.5Q44,383.5 44,375.5L44,265.5Q44,257.5 52,257.5L82,257.5"/><path class="d-fl cr-fl cr-mod d-l-acento" data-de="resto" data-a="app" marker-end="url(#cra-mod)" data-da="M84,244.5L44,244.5L44,60L82,60" d="M84,244.5L52,244.5Q44,244.5 44,236.5L44,68Q44,60 52,60L82,60"/><g data-nodo="app" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M84,40H130V84H84ZM69.5,84H144.5V101H69.5Z"/><use class="cr-ico" href="#cr-navegador" x="87" y="40" width="40" height="40"/><text class="d-nn cr-nom" x="107" y="97" text-anchor="middle">Aplicación</text></g><g class="cr-plega cr-abre" data-pliega="app" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Aplicación"><rect class="cr-toque" x="121" y="60" width="28" height="28"/><circle class="cr-mas" cx="135" cy="74" r="6.5"/><path class="cr-mas-s" d="M131.5,74H138.5M135,70.5V77.5"/></g><g data-nodo="kit" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M625,40H671V84H625ZM580.5,84H715.5V101H580.5Z"/><use class="cr-ico" href="#cr-terminal" x="628" y="40" width="40" height="40"/><text class="d-nn cr-nom" x="648" y="97" text-anchor="middle">Kit de comentarios</text></g><g class="cr-plega cr-abre" data-pliega="kit" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Kit de comentarios"><rect class="cr-toque" x="662" y="60" width="28" height="28"/><circle class="cr-mas" cx="676" cy="74" r="6.5"/><path class="cr-mas-s" d="M672.5,74H679.5M676,70.5V77.5"/></g><g class="cr-rotulo" data-pliega="nav" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Navegador"><rect class="cr-toque" x="16" y="5" width="277" height="29"/><use class="cr-ico" href="#cr-navegador" x="20" y="13" width="14" height="14"/><text class="cr-rot" x="40" y="24">NAVEGADOR · la pestaña de tu aplicación</text><circle class="cr-menos" cx="278" cy="20" r="6"/><path class="cr-menos-s" d="M275,20H281"/></g><g data-nodo="resto" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M84,231H130V275H84ZM77,275H137V292H77Z"/><use class="cr-ico" href="#cr-servidor" x="87" y="231" width="40" height="40"/><text class="d-nn cr-nom" x="107" y="288" text-anchor="middle">Lo demás</text></g><g class="cr-plega cr-abre" data-pliega="resto" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Lo demás"><rect class="cr-toque" x="121" y="251" width="28" height="28"/><circle class="cr-mas" cx="135" cy="265" r="6.5"/><path class="cr-mas-s" d="M131.5,265H138.5M135,261.5V268.5"/></g><g data-nodo="coment" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M477,231H523V275H477ZM458.75,275H541.25V292H458.75Z"/><use class="cr-ico" href="#cr-correo" x="480" y="231" width="40" height="40"/><text class="d-nn cr-nom" x="500" y="288" text-anchor="middle">Comentarios</text></g><g class="cr-plega cr-abre" data-pliega="coment" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Comentarios"><rect class="cr-toque" x="514" y="251" width="28" height="28"/><circle class="cr-mas" cx="528" cy="265" r="6.5"/><path class="cr-mas-s" d="M524.5,265H531.5M528,261.5V268.5"/></g><g data-nodo="avisos" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M709,231H755V275H709ZM709.5,275H754.5V292H709.5Z"/><use class="cr-ico" href="#cr-api" x="712" y="231" width="40" height="40"/><text class="d-nn cr-nom" x="732" y="288" text-anchor="middle">Avisos</text></g><g class="cr-plega cr-abre" data-pliega="avisos" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Avisos"><rect class="cr-toque" x="746" y="251" width="28" height="28"/><circle class="cr-mas" cx="760" cy="265" r="6.5"/><path class="cr-mas-s" d="M756.5,265H763.5M760,261.5V268.5"/></g><g class="cr-rotulo" data-pliega="proxy" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar sf_proxy"><rect class="cr-toque" x="180" y="174" width="306" height="29"/><use class="cr-ico" href="#cr-proxy" x="184" y="182" width="14" height="14"/><text class="cr-rot" x="204" y="193">SF_PROXY · reparte según el tipo de petición</text><circle class="cr-menos" cx="471" cy="189" r="6"/><path class="cr-menos-s" d="M468,189H474"/></g><g data-nodo="mod" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M625,400H671V444H625ZM603,444H693V461H603Z"/><use class="cr-ico" href="#cr-servicio" x="628" y="400" width="40" height="40"/><text class="d-nn cr-nom" x="648" y="457" text-anchor="middle">Mod de la SF</text></g><g class="cr-plega cr-abre" data-pliega="mod" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Mod de la SF"><rect class="cr-toque" x="662" y="420" width="28" height="28"/><circle class="cr-mas" cx="676" cy="434" r="6.5"/><path class="cr-mas-s" d="M672.5,434H679.5M676,430.5V437.5"/></g><g data-nodo="claude" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M625,517H671V561H625ZM625.5,561H670.5V578H625.5Z"/><use class="cr-ico" href="#cr-terminal" x="628" y="517" width="40" height="40"/><text class="d-nn cr-nom" x="648" y="574" text-anchor="middle">Claude</text></g><g class="cr-plega cr-abre" data-pliega="claude" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Claude"><rect class="cr-toque" x="662" y="537" width="28" height="28"/><circle class="cr-mas" cx="676" cy="551" r="6.5"/><path class="cr-mas-s" d="M672.5,551H679.5M676,547.5V554.5"/></g><g class="cr-rotulo" data-pliega="cc" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Claude Code"><rect class="cr-toque" x="510" y="365" width="197" height="29"/><use class="cr-ico" href="#cr-equipo" x="514" y="373" width="14" height="14"/><text class="cr-rot" x="534" y="384">CLAUDE CODE · el programa</text><circle class="cr-menos" cx="692" cy="380" r="6"/><path class="cr-menos-s" d="M689,380H695"/></g><g data-nodo="vite" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M84,370H130V414H84ZM92,414H122V431H92Z"/><use class="cr-ico" href="#cr-servidor" x="87" y="370" width="40" height="40"/><text class="d-nn cr-nom" x="107" y="427" text-anchor="middle">Vite</text></g><g class="cr-plega cr-abre" data-pliega="vite" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Vite"><rect class="cr-toque" x="121" y="390" width="28" height="28"/><circle class="cr-mas" cx="135" cy="404" r="6.5"/><path class="cr-mas-s" d="M131.5,404H138.5M135,400.5V407.5"/></g><g data-nodo="api" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M57,710H103V754H57ZM68.75,754H91.25V771H68.75Z"/><use class="cr-ico" href="#cr-api" x="60" y="710" width="40" height="40"/><text class="d-nn cr-nom" x="80" y="767" text-anchor="middle">API</text></g><g class="cr-plega cr-abre" data-pliega="api" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar API"><rect class="cr-toque" x="94" y="730" width="28" height="28"/><circle class="cr-mas" cx="108" cy="744" r="6.5"/><path class="cr-mas-s" d="M104.5,744H111.5M108,740.5V747.5"/></g><g data-nodo="bd" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M57,803H103V847H57ZM31.25,847H128.75V864H31.25Z"/><use class="cr-ico" href="#cr-bd" x="60" y="803" width="40" height="40"/><text class="d-nn cr-nom" x="80" y="860" text-anchor="middle">Base de datos</text></g><g class="cr-plega cr-abre" data-pliega="bd" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Base de datos"><rect class="cr-toque" x="94" y="823" width="28" height="28"/><circle class="cr-mas" cx="108" cy="837" r="6.5"/><path class="cr-mas-s" d="M104.5,837H111.5M108,833.5V840.5"/></g><g class="cr-rotulo" data-pliega="inst" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Instalación de prueba"><rect class="cr-toque" x="40" y="651" width="114" height="53"/><use class="cr-ico" href="#cr-servidor" x="44" y="659" width="14" height="14"/><text class="cr-rot" x="64" y="670">INSTALACIÓN</text><text class="cr-rot" x="45" y="684">DE PRUEBA</text><text class="cr-rot" x="45" y="696">cambia al publicar</text><circle class="cr-menos" cx="141" cy="666" r="6"/><path class="cr-menos-s" d="M138,666H144"/></g><g data-nodo="codigo" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M386,686H432V730H386ZM386.5,730H431.5V747H386.5Z"/><use class="cr-ico" href="#cr-almacen" x="389" y="686" width="40" height="40"/><text class="d-nn cr-nom" x="409" y="743" text-anchor="middle">Código</text></g><g class="cr-plega cr-abre" data-pliega="codigo" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Código"><rect class="cr-toque" x="423" y="706" width="28" height="28"/><circle class="cr-mas" cx="437" cy="720" r="6.5"/><path class="cr-mas-s" d="M433.5,720H440.5M437,716.5V723.5"/></g><g class="cr-rotulo" data-pliega="proy" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Proyecto"><rect class="cr-toque" x="194" y="651" width="300" height="29"/><use class="cr-ico" href="#cr-almacen" x="198" y="659" width="14" height="14"/><text class="cr-rot" x="218" y="670">PROYECTO · la rama de tu tarea, en el disco</text><circle class="cr-menos" cx="479" cy="666" r="6"/><path class="cr-menos-s" d="M476,666H482"/></g><g class="d-et cr-et" data-de="app" data-a="resto"><text class="cr-tx" x="179" y="139">Pide todo lo demás:</text><text class="cr-tx" x="179" y="151">páginas, código, /api</text></g><g class="d-et cr-et" data-de="app" data-a="resto"><text class="cr-tx" x="179" y="218">si es cualquier otra cosa</text></g><g class="d-et cr-et" data-de="resto" data-a="vite"><text class="cr-tx" x="179" y="336">Lo pasa tal cual</text></g><g class="d-et cr-et" data-de="vite" data-a="api"><text class="cr-tx" x="39" y="622">/api</text></g><g class="d-et cr-et" data-de="kit" data-a="coment"><text class="cr-n d-b-segundo" x="509" y="139">1</text><text class="cr-tx d-b-segundo" x="521" y="139">Envía tu comentario</text><text class="cr-tx d-b-segundo" x="521" y="151">con X-SF-Token</text></g><g class="d-et cr-et" data-de="kit" data-a="coment"><text class="cr-tx d-b-segundo" x="509" y="218">si es un comentario</text></g><g class="d-et cr-et" data-de="coment" data-a="mod"><text class="cr-n d-b-segundo" x="509" y="330">2</text><text class="cr-tx d-b-segundo" x="521" y="330">Pasa el comentario</text><text class="cr-tx d-b-segundo" x="521" y="342">una línea JSON</text></g><g class="d-et cr-et" data-de="mod" data-a="claude"><text class="cr-n d-b-segundo" x="509" y="489">3</text><text class="cr-tx d-b-segundo" x="521" y="489">Llega al chat</text></g><g class="d-et cr-et cr-izq" data-de="claude" data-a="mod"><text class="cr-n d-b-segundo" x="729" y="483">4</text><text class="cr-tx d-b-segundo" x="741" y="483">Contesta</text><text class="cr-tx d-b-segundo" x="741" y="495">abrir_pagina</text></g><g class="d-et cr-et cr-izq" data-de="mod" data-a="avisos"><text class="cr-n d-b-segundo" x="723.5" y="330">5</text><text class="cr-tx d-b-segundo" x="735.5" y="330">Deja el aviso</text><text class="cr-tx d-b-segundo" x="735.5" y="342">HTTP /_mod/</text></g><g class="d-et cr-et" data-de="kit" data-a="avisos"><text class="cr-n d-b-segundo" x="657" y="139">6</text><text class="cr-tx d-b-segundo" x="669" y="139">Pregunta cada 3 s</text><text class="cr-tx d-b-segundo" x="669" y="151">y recoge el aviso</text></g><g class="d-et cr-et" data-de="kit" data-a="avisos"><text class="cr-tx d-b-segundo" x="657" y="218">si pregunta por avisos</text></g><g class="d-et cr-et" data-de="claude" data-a="codigo"><text class="cr-n d-b-acento" x="657" y="622">A</text><text class="cr-tx d-b-acento" x="669" y="622">Edita el código</text></g><g class="d-et cr-et" data-de="codigo" data-a="vite"><text class="cr-n d-b-acento" x="179" y="616">B</text><text class="cr-tx d-b-acento" x="191" y="616">Vite lo vigila</text><text class="cr-tx d-b-acento" x="191" y="628">y ve el cambio</text></g><g class="d-et cr-et" data-de="vite" data-a="resto"><text class="cr-n d-b-acento" x="53" y="330">C</text><text class="cr-tx d-b-acento" x="65" y="330">La recarga,</text><text class="cr-tx d-b-acento" x="65" y="342">por websocket</text></g><g class="d-et cr-et" data-de="resto" data-a="app"><text class="cr-n d-b-acento" x="53" y="139">D</text><text class="cr-tx d-b-acento" x="65" y="139">La pantalla</text><text class="cr-tx d-b-acento" x="65" y="151">cambia sola</text></g></svg>
<svg class="vertical solo-estrecho" viewBox="0 0 400 936" role="group" aria-labelledby="crb-t crb-d"><title id="crb-t">sf_proxy recibe todo lo que sale del navegador y lo reparte según el tipo de petición</title><desc id="crb-d">Mensajes: el kit envía el comentario a sf_proxy, que lo pasa al mod y este a Claude; Claude contesta por el mod, sf_proxy guarda el aviso y el kit lo recoge al preguntar. Modificaciones: Claude edita el código del proyecto, Vite lo ve y manda la recarga por el websocket, a través de sf_proxy, hasta la aplicación. Todo lo demás que pide la aplicación pasa por sf_proxy a Vite, y Vite lleva /api a la API, que guarda en la base de datos. El código es el de la rama de la tarea, en el disco; la API y la base de datos son las de la instalación de prueba.</desc><defs><marker id="crb-men" class="cr-p-men" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" viewBox="0 0 10 10" refX="9" refY="5" orient="auto-start-reverse"><path class="d-punta d-pl" d="M0,0L10,5L0,10z"/><path class="d-punta d-pa" d="M0,0L10,5L0,10L0,7.6L5.5,5L0,2.4z"/></marker><marker id="crb-mod" class="cr-p-mod" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" viewBox="0 0 10 10" refX="9" refY="5" orient="auto-start-reverse"><path class="d-punta d-pl" d="M0,0L10,5L0,10z"/><path class="d-punta d-pa" d="M0,0L10,5L0,10L0,7.6L5.5,5L0,2.4z"/></marker><marker id="crb-fon" class="cr-p-fon" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" viewBox="0 0 10 10" refX="9" refY="5" orient="auto-start-reverse"><path class="d-punta d-pl" d="M0,0L10,5L0,10z"/><path class="d-punta d-pa" d="M0,0L10,5L0,10L0,7.6L5.5,5L0,2.4z"/></marker></defs><path class="cr-marco" d="M10,4H390q8,0 8,8V107q0,8 -8,8H10q-8,0 -8,-8V12q0,-8 8,-8Z"/><path class="cr-marco" d="M10,173H390q8,0 8,8V320q0,8 -8,8H10q-8,0 -8,-8V181q0,-8 8,-8Z"/><path class="cr-marco" d="M154,386H390q8,0 8,8V606q0,8 -8,8H154q-8,0 -8,-8V394q0,-8 8,-8Z"/><path class="cr-marco" d="M10,672H96q8,0 8,8V922q0,8 -8,8H10q-8,0 -8,-8V680q0,-8 8,-8Z"/><path class="cr-marco" d="M132,672H390q8,0 8,8V787q0,8 -8,8H132q-8,0 -8,-8V680q0,-8 8,-8Z"/><path class="d-fl cr-fl cr-fon" data-de="app" data-a="resto" marker-end="url(#crb-fon)" data-da="M90,60L114,60L114,260L92,260" d="M90,60L106,60Q114,60 114,68L114,252Q114,260 106,260L92,260"/><path class="d-fl cr-fl cr-fon" data-de="resto" data-a="vite" marker-end="url(#crb-fon)" data-da="M90,273L114,273L114,399L92,399" d="M90,273L106,273Q114,273 114,281L114,391Q114,399 106,399L92,399"/><path class="d-fl cr-fl cr-fon" data-de="vite" data-a="api" marker-end="url(#crb-fon)" data-da="M44,418.5L14,418.5L14,764L38,764" d="M44,418.5L22,418.5Q14,418.5 14,426.5L14,756Q14,764 22,764L38,764"/><path class="d-fl cr-fl cr-fon" data-de="api" data-a="bd" marker-end="url(#crb-fon)" data-da="M63,807L63,835" d="M63,807L63,835"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="kit" data-a="coment" marker-end="url(#crb-men)" data-da="M263,60L180,60L180,251" d="M263,60L188,60Q180,60 180,68L180,251"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="coment" data-a="mod" marker-end="url(#crb-men)" data-da="M180,316L180,435.5L251,435.5" d="M180,316L180,427.5Q180,435.5 188,435.5L251,435.5"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="mod" data-a="claude" marker-end="url(#crb-men)" data-da="M253,448.5L180,448.5L180,559L251,559" d="M253,448.5L188,448.5Q180,448.5 180,456.5L180,551Q180,559 188,559L251,559"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="claude" data-a="mod" marker-end="url(#crb-men)" data-da="M299,559L380,559L380,442L301,442" d="M299,559L372,559Q380,559 380,551L380,450Q380,442 372,442L301,442"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="mod" data-a="avisos" marker-end="url(#crb-men)" data-da="M299,429L380,429L380,273L358,273" d="M299,429L372,429Q380,429 380,421L380,281Q380,273 372,273L358,273"/><path class="d-fl cr-fl cr-men d-l-segundo" data-de="avisos" data-a="kit" marker-end="url(#crb-men)" data-da="M356,260L380,260L380,60L311,60" d="M356,260L372,260Q380,260 380,252L380,68Q380,60 372,60L311,60"/><path class="d-fl cr-fl cr-men d-l-segundo d-discontinua" data-de="kit" data-a="avisos" marker-end="url(#crb-men)" data-da="M286,103L286,273L308,273" d="M286,103L286,265Q286,273 294,273L308,273"/><path class="d-fl cr-fl cr-mod d-l-acento" data-de="claude" data-a="codigo" marker-end="url(#crb-mod)" data-da="M276,602L276,740L220,740" d="M276,602L276,732Q276,740 268,740L220,740"/><path class="d-fl cr-fl cr-mod d-l-acento" data-de="codigo" data-a="vite" marker-end="url(#crb-mod)" data-da="M172,740L114,740L114,412L92,412" d="M172,740L122,740Q114,740 114,732L114,420Q114,412 106,412L92,412"/><path class="d-fl cr-fl cr-mod d-l-acento" data-de="vite" data-a="resto" marker-end="url(#crb-mod)" data-da="M44,405.5L20,405.5L20,279.5L42,279.5" d="M44,405.5L28,405.5Q20,405.5 20,397.5L20,287.5Q20,279.5 28,279.5L42,279.5"/><path class="d-fl cr-fl cr-mod d-l-acento" data-de="resto" data-a="app" marker-end="url(#crb-mod)" data-da="M44,266.5L20,266.5L20,60L42,60" d="M44,266.5L28,266.5Q20,266.5 20,258.5L20,68Q20,60 28,60L42,60"/><g data-nodo="app" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M44,40H90V84H44ZM29.5,84H104.5V101H29.5Z"/><use class="cr-ico" href="#cr-navegador" x="47" y="40" width="40" height="40"/><text class="d-nn cr-nom" x="67" y="97" text-anchor="middle">Aplicación</text></g><g class="cr-plega cr-abre" data-pliega="app" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Aplicación"><rect class="cr-toque" x="81" y="60" width="28" height="28"/><circle class="cr-mas" cx="95" cy="74" r="6.5"/><path class="cr-mas-s" d="M91.5,74H98.5M95,70.5V77.5"/></g><g data-nodo="kit" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M263,40H309V84H263ZM218.5,84H353.5V101H218.5Z"/><use class="cr-ico" href="#cr-terminal" x="266" y="40" width="40" height="40"/><text class="d-nn cr-nom" x="286" y="97" text-anchor="middle">Kit de comentarios</text></g><g class="cr-plega cr-abre" data-pliega="kit" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Kit de comentarios"><rect class="cr-toque" x="300" y="60" width="28" height="28"/><circle class="cr-mas" cx="314" cy="74" r="6.5"/><path class="cr-mas-s" d="M310.5,74H317.5M314,70.5V77.5"/></g><g class="cr-rotulo" data-pliega="nav" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Navegador"><rect class="cr-toque" x="8" y="5" width="180" height="29"/><use class="cr-ico" href="#cr-navegador" x="12" y="13" width="14" height="14"/><text class="cr-rot" x="32" y="24">NAVEGADOR · tu pestaña</text><circle class="cr-menos" cx="173" cy="20" r="6"/><path class="cr-menos-s" d="M170,20H176"/></g><g data-nodo="resto" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M44,253H90V297H44ZM37,297H97V314H37Z"/><use class="cr-ico" href="#cr-servidor" x="47" y="253" width="40" height="40"/><text class="d-nn cr-nom" x="67" y="310" text-anchor="middle">Lo demás</text></g><g class="cr-plega cr-abre" data-pliega="resto" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Lo demás"><rect class="cr-toque" x="81" y="273" width="28" height="28"/><circle class="cr-mas" cx="95" cy="287" r="6.5"/><path class="cr-mas-s" d="M91.5,287H98.5M95,283.5V290.5"/></g><g data-nodo="coment" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M157,253H203V297H157ZM138.75,297H221.25V314H138.75Z"/><use class="cr-ico" href="#cr-correo" x="160" y="253" width="40" height="40"/><text class="d-nn cr-nom" x="180" y="310" text-anchor="middle">Comentarios</text></g><g class="cr-plega cr-abre" data-pliega="coment" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Comentarios"><rect class="cr-toque" x="194" y="273" width="28" height="28"/><circle class="cr-mas" cx="208" cy="287" r="6.5"/><path class="cr-mas-s" d="M204.5,287H211.5M208,283.5V290.5"/></g><g data-nodo="avisos" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M310,253H356V297H310ZM310.5,297H355.5V314H310.5Z"/><use class="cr-ico" href="#cr-api" x="313" y="253" width="40" height="40"/><text class="d-nn cr-nom" x="333" y="310" text-anchor="middle">Avisos</text></g><g class="cr-plega cr-abre" data-pliega="avisos" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Avisos"><rect class="cr-toque" x="347" y="273" width="28" height="28"/><circle class="cr-mas" cx="361" cy="287" r="6.5"/><path class="cr-mas-s" d="M357.5,287H364.5M361,283.5V290.5"/></g><g class="cr-rotulo" data-pliega="proxy" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar sf_proxy"><rect class="cr-toque" x="184" y="174" width="99" height="53"/><use class="cr-ico" href="#cr-proxy" x="188" y="182" width="14" height="14"/><text class="cr-rot" x="208" y="193">SF_PROXY</text><text class="cr-rot" x="189" y="207">reparte según el</text><text class="cr-rot" x="189" y="219">tipo de petición</text><circle class="cr-menos" cx="268" cy="189" r="6"/><path class="cr-menos-s" d="M265,189H271"/></g><g data-nodo="mod" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M253,422H299V466H253ZM231,466H321V483H231Z"/><use class="cr-ico" href="#cr-servicio" x="256" y="422" width="40" height="40"/><text class="d-nn cr-nom" x="276" y="479" text-anchor="middle">Mod de la SF</text></g><g class="cr-plega cr-abre" data-pliega="mod" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Mod de la SF"><rect class="cr-toque" x="290" y="442" width="28" height="28"/><circle class="cr-mas" cx="304" cy="456" r="6.5"/><path class="cr-mas-s" d="M300.5,456H307.5M304,452.5V459.5"/></g><g data-nodo="claude" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M253,539H299V583H253ZM253.5,583H298.5V600H253.5Z"/><use class="cr-ico" href="#cr-terminal" x="256" y="539" width="40" height="40"/><text class="d-nn cr-nom" x="276" y="596" text-anchor="middle">Claude</text></g><g class="cr-plega cr-abre" data-pliega="claude" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Claude"><rect class="cr-toque" x="290" y="559" width="28" height="28"/><circle class="cr-mas" cx="304" cy="573" r="6.5"/><path class="cr-mas-s" d="M300.5,573H307.5M304,569.5V576.5"/></g><g class="cr-rotulo" data-pliega="cc" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Claude Code"><rect class="cr-toque" x="192" y="387" width="116" height="29"/><use class="cr-ico" href="#cr-equipo" x="196" y="395" width="14" height="14"/><text class="cr-rot" x="216" y="406">CLAUDE CODE</text><circle class="cr-menos" cx="293" cy="402" r="6"/><path class="cr-menos-s" d="M290,402H296"/></g><g data-nodo="vite" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M44,392H90V436H44ZM52,436H82V453H52Z"/><use class="cr-ico" href="#cr-servidor" x="47" y="392" width="40" height="40"/><text class="d-nn cr-nom" x="67" y="449" text-anchor="middle">Vite</text></g><g class="cr-plega cr-abre" data-pliega="vite" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Vite"><rect class="cr-toque" x="81" y="412" width="28" height="28"/><circle class="cr-mas" cx="95" cy="426" r="6.5"/><path class="cr-mas-s" d="M91.5,426H98.5M95,422.5V429.5"/></g><g data-nodo="api" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M40,744H86V788H40ZM51.75,788H74.25V805H51.75Z"/><use class="cr-ico" href="#cr-api" x="43" y="744" width="40" height="40"/><text class="d-nn cr-nom" x="63" y="801" text-anchor="middle">API</text></g><g class="cr-plega cr-abre" data-pliega="api" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar API"><rect class="cr-toque" x="77" y="764" width="28" height="28"/><circle class="cr-mas" cx="91" cy="778" r="6.5"/><path class="cr-mas-s" d="M87.5,778H94.5M91,774.5V781.5"/></g><g data-nodo="bd" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M40,837H86V881H40ZM36.75,881H89.25V915.5H36.75Z"/><use class="cr-ico" href="#cr-bd" x="43" y="837" width="40" height="40"/><text class="d-nn cr-nom" x="63" y="894" text-anchor="middle">Base de</text><text class="d-nn cr-nom" x="63" y="911.5" text-anchor="middle">datos</text></g><g class="cr-plega cr-abre" data-pliega="bd" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Base de datos"><rect class="cr-toque" x="77" y="857" width="28" height="28"/><circle class="cr-mas" cx="91" cy="871" r="6.5"/><path class="cr-mas-s" d="M87.5,871H94.5M91,867.5V874.5"/></g><g class="cr-rotulo" data-pliega="inst" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Instalación de prueba"><rect class="cr-toque" x="24" y="673" width="78" height="65"/><text class="cr-rot" x="29" y="692">INSTALACIÓN</text><text class="cr-rot" x="29" y="706">DE PRUEBA</text><text class="cr-rot" x="29" y="718">cambia al</text><text class="cr-rot" x="29" y="730">publicar</text><circle class="cr-menos" cx="92" cy="702" r="6"/><path class="cr-menos-s" d="M89,702H95"/></g><g data-nodo="codigo" class="d-nodo cr-plegado" ><path class="d-caja d-toque" d="M172,720H218V764H172ZM172.5,764H217.5V781H172.5Z"/><use class="cr-ico" href="#cr-almacen" x="175" y="720" width="40" height="40"/><text class="d-nn cr-nom" x="195" y="777" text-anchor="middle">Código</text></g><g class="cr-plega cr-abre" data-pliega="codigo" tabindex="0" role="button" aria-expanded="false" aria-label="Desplegar Código"><rect class="cr-toque" x="209" y="740" width="28" height="28"/><circle class="cr-mas" cx="223" cy="754" r="6.5"/><path class="cr-mas-s" d="M219.5,754H226.5M223,750.5V757.5"/></g><g class="cr-rotulo" data-pliega="proy" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Proyecto"><rect class="cr-toque" x="130" y="673" width="99" height="41"/><use class="cr-ico" href="#cr-almacen" x="134" y="681" width="14" height="14"/><text class="cr-rot" x="154" y="692">PROYECTO</text><text class="cr-rot" x="135" y="706">la rama de tu tarea</text><circle class="cr-menos" cx="214" cy="688" r="6"/><path class="cr-menos-s" d="M211,688H217"/></g><g class="d-et cr-et" data-de="app" data-a="resto"><text class="cr-tx" x="123" y="145">El resto</text></g><g class="d-et cr-et" data-de="app" data-a="resto"><text class="cr-tx" x="123" y="240">si no</text></g><g class="d-et cr-et" data-de="resto" data-a="vite"><text class="cr-tx" x="123" y="358">El resto</text></g><g class="d-et cr-et" data-de="vite" data-a="api"><text class="cr-tx" x="23" y="644">/api</text></g><g class="d-et cr-et" data-de="kit" data-a="coment"><text class="cr-n d-b-segundo" x="189" y="145">1</text><text class="cr-tx d-b-segundo" x="201" y="145">Comentario</text></g><g class="d-et cr-et" data-de="kit" data-a="coment"><text class="cr-tx d-b-segundo" x="189" y="240">si comentas</text></g><g class="d-et cr-et" data-de="coment" data-a="mod"><text class="cr-n d-b-segundo" x="189" y="358">2</text><text class="cr-tx d-b-segundo" x="201" y="358">Comentario</text></g><g class="d-et cr-et" data-de="mod" data-a="claude"><text class="cr-n d-b-segundo" x="189" y="511">3</text><text class="cr-tx d-b-segundo" x="201" y="511">Al chat</text></g><g class="d-et cr-et cr-izq" data-de="claude" data-a="mod"><text class="cr-n d-b-segundo" x="315" y="511">4</text><text class="cr-tx d-b-segundo" x="327" y="511">Contesta</text></g><g class="d-et cr-et cr-izq" data-de="mod" data-a="avisos"><text class="cr-n d-b-segundo" x="331.5" y="358">5</text><text class="cr-tx d-b-segundo" x="343.5" y="358">Aviso</text></g><g class="d-et cr-et" data-de="kit" data-a="avisos"><text class="cr-n d-b-segundo" x="295" y="145">6</text><text class="cr-tx d-b-segundo" x="307" y="145">¿Avisos?</text></g><g class="d-et cr-et" data-de="kit" data-a="avisos"><text class="cr-tx d-b-segundo" x="295" y="240">si pregunta</text></g><g class="d-et cr-et" data-de="claude" data-a="codigo"><text class="cr-n d-b-acento" x="285" y="644">A</text><text class="cr-tx d-b-acento" x="297" y="644">Edita</text></g><g class="d-et cr-et" data-de="codigo" data-a="vite"><text class="cr-n d-b-acento" x="123" y="644">B</text><text class="cr-tx d-b-acento" x="135" y="644">Vite lo ve</text></g><g class="d-et cr-et" data-de="vite" data-a="resto"><text class="cr-n d-b-acento" x="29" y="358">C</text><text class="cr-tx d-b-acento" x="41" y="358">Recarga</text></g><g class="d-et cr-et" data-de="resto" data-a="app"><text class="cr-n d-b-acento" x="29" y="145">D</text><text class="cr-tx d-b-acento" x="41" y="145">Cambia</text></g></svg></div>
<div class="d-pie"><span>COMENTAR UNA APLICACIÓN WEB EN MARCHA</span><span>COMUNICACIONES <span class="d-recuento">· 11 NODOS · 15 FLECHAS</span></span></div>
<div class="d-fichas" hidden><div data-ficha="app" data-nombre="Aplicación"><p>Tu frontal React, servido por Vite a través de sf_proxy. No habla con el kit por red: comparten pestaña, pero van por separado. Cuando llega la recarga en caliente, cambia el componente sin recargar la página ni perder el estado.</p></div><div data-ficha="kit" data-nombre="Kit de comentarios"><p>El programa que sf_proxy mete en la página. Solo lee la página y solo habla con sf_proxy: le envía el comentario y le pregunta por los avisos cada 3 s (10 s con la pestaña oculta).</p><p class="cr-tec"><strong>Tecnología:</strong> JavaScript, sin librerías. Corre en el navegador, dentro de la página de tu aplicación.</p></div><div data-ficha="proxy" data-nombre="sf_proxy"><p>Proceso propio, delante del servidor de desarrollo. Todo lo que sale del navegador entra por él y sale por uno de tres caminos, según la petición. Nunca empieza una comunicación hacia el kit.</p><p class="cr-tec"><strong>Tecnología:</strong> Python (3.9 o posterior), solo con lo que trae de serie. Corre en tu equipo, como un programa aparte.</p></div><div data-ficha="resto" data-nombre="Lo demás"><p>Páginas, código, imágenes, llamadas a <code>/api</code> sin la cabecera del kit y el websocket de la recarga. sf_proxy lo pasa a Vite; el websocket lo copia en los dos sentidos, sin leerlo.</p><p class="cr-tec"><strong>Formato:</strong> HTTP, cada cosa en el suyo y sin cambiarla. Solo a las páginas HTML les añade el kit de comentarios.</p></div><div data-ficha="coment" data-nombre="Comentarios"><p>Las peticiones <code>POST /api/comentarios</code> con la cabecera <code>X-SF-Token</code>, que es lo que las distingue de las de la aplicación. sf_proxy las pasa al mod con una línea JSON por su salida.</p><p class="cr-tec"><strong>Formato:</strong> JSON por HTTP del kit a sf_proxy, con el texto, la pantalla y el elemento que señalaste.</p></div><div data-ficha="avisos" data-nombre="Avisos"><p>Lo que contesta Claude. El mod lo deja en sf_proxy (<code>/_mod/</code>) y sf_proxy lo guarda hasta que el kit lo pregunta con <code>GET /sf/estado</code>.</p><p class="cr-tec"><strong>Formato:</strong> JSON por HTTP, tanto al dejarlo el mod como al recogerlo el kit.</p></div><div data-ficha="vite" data-nombre="Vite"><p>El servidor de desarrollo del frontal. Arranca del código de tu tarea, lo vigila y, cuando cambia, manda la recarga por el websocket. Lleva <code>/api</code> a la API que diga su configuración (<code>server.proxy</code>).</p></div><div data-ficha="mod" data-nombre="Mod de la SF"><p>La parte de la SF dentro de Claude Code. Arranca sf_proxy, lee sus líneas JSON, pone el comentario en el chat y le deja los avisos.</p><p class="cr-tec"><strong>Tecnología:</strong> TypeScript, sin librerías: solo lo que Claude Code ofrece a sus extensiones. Corre dentro de Claude Code.</p></div><div data-ficha="claude" data-nombre="Claude"><p>Recibe el comentario en el chat, cambia el código y contesta con la herramienta <code>abrir_pagina</code>.</p></div><div data-ficha="api" data-nombre="API"><p>El back-end de la aplicación. Aquí es el de una instalación aparte; en otro proyecto puede arrancar en este equipo, de la misma carpeta que Vite, y entonces no hay mezcla.</p></div><div data-ficha="codigo" data-nombre="Código"><p>El código del frontal, en la rama de tu tarea. Claude lo edita y cada retoque se ve al momento.</p></div><div data-ficha="bd" data-nombre="Base de datos"><p>La que usa la API. Lo que guardas al probar se queda en ella.</p></div></div>
<script>
(function (raizJs) {
  "use strict";
  // Las piezas y las flechas de la figura. Cada flecha baja o sube por su carril (G, R, C, P, V, I, A), siempre vertical.
  var DENTRO = { app: "nav", kit: "nav", resto: "proxy", coment: "proxy", avisos: "proxy", mod: "cc", claude: "cc", api: "inst", bd: "inst", codigo: "proy" };
  var NOMBRE = { nav: "Navegador", proxy: "sf_proxy", cc: "Claude Code", inst: "Instalación de prueba", proy: "Proyecto", app: "Aplicación", kit: "Kit de comentarios", resto: "Lo demás",
    coment: "Comentarios", avisos: "Avisos", vite: "Vite", mod: "Mod de la SF", claude: "Claude", api: "API", bd: "Base de datos", codigo: "Código" };
  var ICONO = { nav: "navegador", proxy: "proxy", cc: "equipo", inst: "servidor", proy: "almacen", app: "navegador", kit: "terminal", resto: "servidor", coment: "correo",
    avisos: "api", vite: "servidor", mod: "servicio", claude: "terminal", api: "api", bd: "bd", codigo: "almacen" };
  // id, arriba, abajo, sentido, flujo, carril, banda, [discontinua]
  var FLECHAS = [
    ["f1", "app", "resto", 1, "fon", "R", 1], ["f3", "resto", "vite", 1, "fon", "R", 2], ["f4", "vite", "api", 1, "fon", "I", 3], ["f5", "api", "bd", 1, "fon", "D", 0],
    ["m1", "kit", "coment", 1, "men", "C", 1], ["m2", "coment", "mod", 1, "men", "C", 2], ["m3", "mod", "claude", 1, "men", "C", "c"],
    ["m4", "mod", "claude", 0, "men", "V", "c"], ["m5", "avisos", "mod", 0, "men", "V", 2], ["m6", "kit", "avisos", 0, "men", "V", 1], ["q1", "kit", "avisos", 1, "men", "P", 1, 1],
    ["A", "claude", "codigo", 1, "mod", "A", 3], ["B", "vite", "codigo", 0, "mod", "R", 3], ["C", "resto", "vite", 0, "mod", "G", 2], ["D", "app", "resto", 0, "mod", "G", 1]];
  var ANCHO = { p: "cra", W: 860, clase: "ancho solo-ancho", IC: 40,
    L: { G: 44, R: 170, C: 500, P: 648, V: 816, I: 30, A: 648, D: 80 }, LC: { G: 360, R: 486, C: 514, V: 640 }, marco: [4, 856], cc: [440, 856], inst: [4, 156], proy: [184, 856], nom: { inst: ["Instalación", "de prueba"] },
    caja: { app: [24, 278], kit: [460, 836], resto: [24, 278], coment: [303, 557], avisos: [582, 836], vite: [24, 278], mod: [460, 836], claude: [460, 836], api: [16, 144], bd: [16, 144], codigo: [204, 836] },
    eje: { nav: 500, proxy: 500, cc: 648, inst: 80, proy: 409, app: 107, kit: 648, resto: 107, coment: 500, avisos: 732, vite: 107, mod: 648, claude: 648, api: 80, bd: 80, codigo: 409 },
    sub: { app: ["cambia sola, sin recargar"], kit: ["donde escribes y ves la respuesta"], resto: ["va a Vite", "páginas, código, imágenes, /api"], coment: ["van a Claude Code", "POST /api/comentarios"],
      avisos: ["se guardan para el kit", "GET /sf/estado"], vite: ["servidor de desarrollo"], mod: ["une sf_proxy con el chat"], claude: ["lee, cambia el código y contesta"], api: ["el back-end"], bd: ["tus datos de prueba"], codigo: ["el frontal: lo que ves en el navegador"] },
    rot: { nav: ["NAVEGADOR", "la pestaña de tu aplicación", 20], proxy: ["SF_PROXY", "reparte según el tipo de petición", 184], cc: ["CLAUDE CODE", "el programa", 514], inst: ["INSTALACIÓN", "", 44, "DE PRUEBA", "cambia al publicar"], proy: ["PROYECTO", "la rama de tu tarea, en el disco", 198] },
    si: { f1: "si es cualquier otra cosa", m1: "si es un comentario", q1: "si pregunta por avisos" },
    et: { D: ["D", "r", "La pantalla", "cambia sola"], f1: ["", "r", "Pide todo lo demás:", "páginas, código, /api"], m1: ["1", "r", "Envía tu comentario", "con X-SF-Token"], q1: ["6", "r", "Pregunta cada 3 s", "y recoge el aviso"],
      f3: ["", "r", "Lo pasa tal cual"], C: ["C", "r", "La recarga,", "por websocket"], m2: ["2", "r", "Pasa el comentario", "una línea JSON"], m5: ["5", "l", "Deja el aviso", "HTTP /_mod/"],
      m3: ["3", "r", "Llega al chat"], m4: ["4", "l", "Contesta", "abrir_pagina"], A: ["A", "r", "Edita el código"], B: ["B", "r", "Vite lo vigila", "y ve el cambio"], f4: ["", "r", "/api"],
      junta: ["1", "r", "Envía tu comentario", "y pregunta por avisos"], vuelta: ["6", "l", "Recoge el aviso"], juntaC: ["1", "r", "Tu comentario", "y preguntas"], restoC: ["", "l", "Pide lo demás"],
      f3p: ["", "r", "si es otra cosa:", "páginas, código, /api"], m2p: ["2", "r", "si es un comentario:", "una línea JSON"], m5p: ["5", "l", "Deja el aviso", "y él lo guarda"] } };
  var ESTRECHO = { p: "crb", W: 400, clase: "vertical solo-estrecho", IC: 40,
    L: { G: 20, R: 114, C: 180, P: 286, V: 380, I: 14, A: 276, D: 63 }, LC: { G: 92, R: 170, C: 198, V: 300 }, marco: [2, 398], cc: [146, 398], inst: [2, 104], proy: [124, 398], nom: { inst: ["Instalación", "de prueba"], bd: ["Base de", "datos"] }, menos: { inst: [92, 30] }, sinIcono: { inst: 1 },
    caja: { app: [8, 126], kit: [160, 392], resto: [8, 126], coment: [141, 259], avisos: [274, 392], vite: [8, 126], mod: [160, 392], claude: [160, 392], api: [8, 98], bd: [8, 98], codigo: [134, 392] },
    eje: { nav: 184, proxy: 184, cc: 276, inst: 63, proy: 195, app: 67, kit: 286, resto: 67, coment: 180, avisos: 333, vite: 67, mod: 276, claude: 276, api: 63, bd: 63, codigo: 195 },
    sub: { app: ["cambia sola"], kit: ["donde escribes"], resto: ["va a Vite", "páginas, /api…"], coment: ["van a Claude Code", "lo que escribes"], avisos: ["esperan al kit", "lo que contesta"],
      vite: ["servidor"], mod: ["une sf_proxy con el chat"], claude: ["cambia el código y contesta"], api: ["el back-end"], bd: [], codigo: ["de tu aplicación: el frontal"] },
    rot: { nav: ["NAVEGADOR", "tu pestaña", 12], proxy: ["SF_PROXY", "", 188, "reparte según el", "tipo de petición"], cc: ["CLAUDE CODE", "", 196], inst: ["INSTALACIÓN", "", 28, "DE PRUEBA", "cambia al", "publicar"], proy: ["PROYECTO", "", 134, "la rama de tu tarea"] },
    si: { f1: "si no", m1: "si comentas", q1: "si pregunta" },
    et: { D: ["D", "r", "Cambia"], f1: ["", "r", "El resto"], m1: ["1", "r", "Comentario"], q1: ["6", "r", "¿Avisos?"], f3: ["", "r", "El resto"],
      C: ["C", "r", "Recarga"], m2: ["2", "r", "Comentario"], m5: ["5", "l", "Aviso"], m3: ["3", "r", "Al chat"], m4: ["4", "l", "Contesta"], A: ["A", "r", "Edita"], B: ["B", "r", "Vite lo ve"], f4: ["", "r", "/api"],
      junta: ["1", "r", "Comentario", "y pregunta"], vuelta: ["6", "l", "Aviso"], juntaC: ["1", "r", "Comentario", "y pregunta"], restoC: ["", "l", "El resto"], f3p: ["", "r", "si no"], m2p: ["2", "r", "si comentas"], m5p: ["5", "l", "Aviso"] } };
  var T = "sf_proxy recibe todo lo que sale del navegador y lo reparte según el tipo de petición";
  var DES = "Mensajes: el kit envía el comentario a sf_proxy, que lo pasa al mod y este a Claude; Claude contesta por el mod, sf_proxy guarda el aviso y el kit lo recoge al preguntar. Modificaciones: Claude edita el código del proyecto, Vite lo ve y manda la recarga por el websocket, a través de sf_proxy, hasta la aplicación. Todo lo demás que pide la aplicación pasa por sf_proxy a Vite, y Vite lleva /api a la API, que guarda en la base de datos. El código es el de la rama de la tarea, en el disco; la API y la base de datos son las de la instalación de prueba.";
  // los colores de las líneas y de su letra, con las clases del motor, para que sigan la herramienta «Diagramas»
  var LINEA = { men: " d-l-segundo", mod: " d-l-acento", fon: "" }, LETRA = { men: " d-b-segundo", mod: " d-b-acento", fon: "" };
  var H = 48, HC = 62, PAD = 12, CAB = 32, BANDA = 58;
  // lo que entra una caja de extremos redondos (croqueta) en la vertical x, para que la flecha toque su curva
  function borde(x, a, b, r) { var d = Math.min(r, Math.max(0, x < a + r ? a + r - x : x - b + r)); return r - Math.sqrt(r * r - d * d); }
  function dibuja(k, pl, croq) {
    var o = { m: [], f: [], c: [], e: [] }, g = {}, ban = {}, IC = k.IC, ancho = k.W > 500;
    var es = function (id) { return pl.indexOf(id) >= 0; };
    var rep = function (id) { return DENTRO[id] && es(DENTRO[id]) ? DENTRO[id] : id; };
    var wN = function (t) { return t.length * 7.5; };
    function lineas(id) { return (k.nom && k.nom[id]) || [NOMBRE[id]]; }
    function boton(id, cx, cy, mas) {   // el «−» de una caja o de un rótulo y el «+» de lo plegado, los del motor
      var s = mas ? '<circle class="cr-mas" cx="' + cx + '" cy="' + cy + '" r="6.5"/><path class="cr-mas-s" d="M' + (cx - 3.5) + "," + cy + "H" + (cx + 3.5) + "M" + cx + "," + (cy - 3.5) + "V" + (cy + 3.5) + '"/>'
        : '<circle class="cr-menos" cx="' + cx + '" cy="' + cy + '" r="6"/><path class="cr-menos-s" d="M' + (cx - 3) + "," + cy + "H" + (cx + 3) + '"/>';
      return s;
    }
    function control(id, plegada) { var t = (plegada ? "Desplegar " : "Plegar ") + NOMBRE[id]; return 'data-pliega="' + id + '" tabindex="0" role="button" aria-expanded="' + !plegada + '" aria-label="' + t + '"'; }
    function usa(ic, x, y, w) { return '<use class="cr-ico" href="#cr-' + ic + '" x="' + x + '" y="' + y + '" width="' + w + '" height="' + w + '"/>'; }
    function chip(id, y) {
      var cx = k.eje[id], x0 = cx - IC / 2, ny = y + IC + 17, nom = lineas(id), bot = ny + 4 + 17.5 * (nom.length - 1), nw = Math.max.apply(null, nom.map(wN)) / 2;
      var r = function (a, b, c, d) { return "M" + a + "," + b + "H" + c + "V" + d + "H" + a + "Z"; };
      g[id] = { chip: 1, cx: cx, top: y, bot: bot, nw: nw, lados: { i: [], d: [] } };
      // una caja plegada abre su ficha, como abierta, y se despliega con su «+»; sf_proxy, que es una carpeta, también tiene ficha; las demás se despliegan enteras
      var mx = cx + IC / 2 + 8, my = y + IC - 6, mas = boton(id, mx, my, true), suya = DENTRO[id] || id === "vite" || id === "proxy";
      o.c.push('<g data-nodo="' + id + '" class="d-nodo cr-plegado" ' + (suya ? "" : control(id, true)) + '><path class="d-caja d-toque" d="' + r(x0 - 3, y, x0 + IC + 3, y + IC + 4) + r(cx - nw, y + IC + 4, cx + nw, bot) + '"/>' +
        usa(ICONO[id], x0, y, IC) + (suya ? "" : mas) + '' + nom.map(function (t, i) { return '<text class="d-nn cr-nom" x="' + cx + '" y="' + (ny + 17.5 * i) + '" text-anchor="middle">' + t + "</text>"; }).join("") + "</g>" +
        (suya ? '<g class="cr-plega cr-abre" ' + control(id, true) + '><rect class="cr-toque" x="' + (mx - 14) + '" y="' + (my - 14) + '" width="28" height="28"/>' + mas + "</g>" : ""));
      return bot;
    }
    function caja(id, y, h) {
      var c = k.caja[id], x = c[0], w = c[1] - x, sub = k.sub[id], nom = lineas(id), n = nom[0];
      var rx = croq ? Math.min(h, w) / 2 : 6; g[id] = { x: x, x2: c[1], top: y, bot: y + h, rx: croq ? rx : 0 };
      var conIc = w >= 190, ti = 24, an = Math.max(Math.max.apply(null, nom.map(wN)), sub.reduce(function (m, s) { return Math.max(m, s.length * 5.1); }, 0));
      var dx = conIc || w < 70 ? 0 : -6, xt = conIc ? x + (w - an - ti - 10) / 2 + ti + 10 : w < 70 ? x + w / 2 - 8 : x + w / 2 + dx, a = conIc ? "start" : "middle";
      var yt = y + (h - 10.5 - 14 * sub.length - 17.5 * (nom.length - 1)) / 2 + 10.5, bx = c[1] - (conIc ? 14 : 11), by = y + (conIc ? 14 : 11); if (croq) { bx = c[1] - rx * .293; by = y + rx * .293; }
      o.c.push('<g data-nodo="' + id + '" class="d-nodo"><rect class="d-caja" x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="' + rx + '"/>' +
        (conIc ? usa(ICONO[id], Math.round(xt - ti - 10), y + h / 2 - ti / 2, ti) : "") + '' + nom.map(function (t, i) { return '<text class="d-nn cr-nom" x="' + xt.toFixed(1) + '" y="' + (yt + 17.5 * i).toFixed(1) + '" text-anchor="' + a + '">' + t + "</text>"; }).join("") +
        sub.map(function (s, i) { return '<text class="' + (/^(POST|GET) /.test(s) ? "d-sb cr-mono" : "d-sb cr-sub") + '" x="' + (xt - (a === "middle" ? dx : 0)).toFixed(1) + '" y="' + (yt + 14.5 * (i + 1)).toFixed(1) + '" text-anchor="' + a + '">' + s + "</text>"; }).join("") + "</g>" +
        '<g class="cr-plega" ' + control(id, false) + '><rect class="cr-toque" x="' + (bx - 14.5) + '" y="' + (by - 14.5) + '" width="29" height="29"/>' + boton(id, bx, by, false) + "</g>");
      return y + h;
    }
    function fila(ids, y, h) {   // una fila de piezas, unas en caja y otras en su icono, centradas entre sí
      var de2 = ids.some(function (id) { return es(id) && lineas(id).length > 1; }) ? 18 : 0, alto = ids.some(es) ? Math.max(h, IC + 27 + de2) : h;
      ids.forEach(function (id) { if (es(id)) chip(id, y + 4 + (alto - IC - 27 - de2) / 2); else caja(id, y + (alto - h) / 2, h); });
      return y + alto;
    }
    function marco(id, x, y, y2) {
      o.m.push('<path class="cr-marco" d="M' + (x[0] + 8) + "," + y + "H" + (x[1] - 8) + "q8,0 8,8V" + (y2 - 8) + "q0,8 -8,8H" + (x[0] + 8) + "q-8,0 -8,-8V" + (y + 8) + 'q0,-8 8,-8Z"/>');
      var r = k.rot[id]; if (!r) return;
      var w = (r[0].length + (r[1] ? r[1].length + 3 : 0)) * 5.75, mb = (k.menos && k.menos[id]) || [Math.round(r[2] + 34 + w), 16], at = 29 + 12 * (r.length - 3), bx = Math.min(x[1] - 2, Math.max(mb[0] + 14.5, r[2] + w + 48));
      o.c.push('<g class="cr-rotulo" ' + control(id, false) + '><rect class="cr-toque" x="' + (r[2] - 4) + '" y="' + (y + 1) + '" width="' + (bx - r[2] + 4).toFixed(0) + '" height="' + at + '"/>' + (k.sinIcono && k.sinIcono[id] ? "" : usa(ICONO[id], r[2], y + 9, 14)) +
        '<text class="cr-rot" x="' + (r[2] + (k.sinIcono && k.sinIcono[id] ? 1 : 20)) + '" y="' + (y + 20) + '">' + r[0] + (r[1] ? " · " + r[1] : "") + "</text>" + r.slice(3).map(function (t, i) { return '<text class="cr-rot" x="' + (r[2] + 1) + '" y="' + (y + 34 + i * 12) + '">' + t + "</text>"; }).join("") + boton(id, mb[0], y + mb[1], false) + "</g>");
    }
    // --- filas, de arriba abajo
    var y = 4, y0, h;
    if (es("nav")) y = chip("nav", y + 6); else { y0 = y; y = fila(["app", "kit"], y + CAB, H) + PAD; marco("nav", k.marco, y0, y); }
    ban[1] = [y, y += BANDA];
    if (es("proxy")) y = chip("proxy", y + 6);
    else { y0 = y; y += CAB + (ancho ? 0 : 22); ban.b = [y, y += 22]; y = fila(["resto", "coment", "avisos"], y, HC) + PAD; marco("proxy", k.marco, y0, y); }
    ban[2] = [y, y += BANDA];
    y0 = y; h = CAB + H;
    if (es("cc")) y = chip("cc", y0 + 6);
    else { y = fila(["mod"], y0 + CAB, H); ban.c = [y, y += 50]; y = fila(["claude"], y, H) + PAD; marco("cc", k.cc, y0, y); }
    if (es("vite")) chip("vite", y0 + 6); else caja("vite", y0, es("cc") ? IC + 27 : h);
    if (es("cc") && es("vite")) y = Math.max(y, g.vite.bot);
    if (es("cc") && !es("vite")) y = Math.max(y, g.vite.bot);
    ban[3] = [y, y += BANDA];
var y3 = y, yi, yp;
    if (es("inst")) yi = chip("inst", y3 + 6);
    else { yi = fila(["api"], y3 + CAB + 12 * (k.rot.inst.length - 3), H); yi = fila(["bd"], yi + 26, H) + PAD; marco("inst", k.inst, y3, yi); }
    if (es("proy")) yp = chip("proy", y3 + 6); else { yp = fila(["codigo"], y3 + CAB + 12 * (k.rot.proy.length - 3), H) + PAD; marco("proy", k.proy, y3, yp); }
    y = Math.max(yi, yp);
    var alto = y + 6;
    // --- flechas entre lo que se ve; lo plegado junta las del mismo flujo y sentido entre las mismas dos piezas
    var vistas = [], ya = {}, carril = es("nav") && es("proxy") ? k.LC : null;
    FLECHAS.forEach(function (f) {
      var a = rep(f[1]), b = rep(f[2]); if (a === b) return;
      var junta = es("proxy"), cl = a + ">" + b + f[3] + f[4];
      if (junta && ya[cl]) { ya[cl].junta = true; return; }
      var v = { id: f[0], a: a, b: b, baja: f[3], c: f[4], x: (f[6] === 1 && carril ? carril : k.L)[f[5]], banda: f[6], disc: f[7] }; ya[cl] = v; vistas.push(v);
    });
    function pide(v, id, arriba) {   // el extremo de una flecha: recto en una caja, o en el icono si lo tiene de frente; si no, por su lado
      var n = g[id], d = v.x - n.cx, e = { n: n, x: v.x };
      if (!n.chip && v.x < n.x) { e.lado = -1; e.px = n.x; e.y = (n.top + n.bot) / 2; }   // pasa por fuera de la caja: entra por su lado
      else if (!n.chip) { var c = n.rx ? borde(v.x, n.x, n.x2, n.rx) : 0; e.y = arriba ? n.bot - c : n.top + c; }
      else if (Math.abs(d) <= (arriba ? Math.max(IC / 2 - 4, n.nw) : IC / 2 - 4)) e.y = arriba ? n.bot + 2 : n.top;
      else { e.lado = d < 0 ? -1 : 1; e.dist = Math.abs(d); e.desde = arriba ? "abajo" : "arriba"; n.lados[d < 0 ? "i" : "d"].push(e); }
      return e;
    }
    vistas.forEach(function (v) { v.ea = pide(v, v.a, true); v.eb = pide(v, v.b, false); });
    Object.keys(g).forEach(function (id) {
      if (!g[id].chip) return;
      ["i", "d"].forEach(function (l) {
        var q = g[id].lados[l], orden = function (e) { return e.desde === "arriba" ? e.dist : 1e4 - e.dist; };
        q.sort(function (a, b) { return orden(a) - orden(b); });
        q.forEach(function (e, i) { e.y = g[id].top + IC / 2 + (l === "d" ? i - q.length + 1 : i - (q.length - 1) / 2) * 13; e.px = g[id].cx + e.lado * (IC / 2 + 3); });
      });
    });
    vistas.forEach(function (v) {
      var p = [];
      if (v.ea.lado) p.push([v.ea.px, v.ea.y]); p.push([v.x, v.ea.y]); p.push([v.x, v.eb.y]); if (v.eb.lado) p.push([v.eb.px, v.eb.y]);
      if (!v.baja) p.reverse();
      var u = p[p.length - 1], w = p[p.length - 2], s = function (n) { return n > 0 ? 1 : n < 0 ? -1 : 0; };
      p[p.length - 1] = [u[0] - 2 * s(u[0] - w[0]), u[1] - 2 * s(u[1] - w[1])];
      var d = "M" + p[0], recto = "M" + p.join("L");
      for (var i = 1; i < p.length; i++) {
        var a = p[i - 1], b = p[i], c = p[i + 1];
        if (!c) { d += "L" + b; break; }
        d += "L" + [b[0] - 8 * s(b[0] - a[0]), b[1] - 8 * s(b[1] - a[1])] + "Q" + b + " " + [b[0] + 8 * s(c[0] - b[0]), b[1] + 8 * s(c[1] - b[1])];
      }
      var de = v.baja ? v.a : v.b, al = v.baja ? v.b : v.a, dat = 'data-de="' + de + '" data-a="' + al + '"';
      o.f.push('<path class="d-fl cr-fl cr-' + v.c + LINEA[v.c] + (v.disc ? " d-discontinua" : "") + '" ' + dat + ' marker-end="url(#' + k.p + "-" + v.c + ')" data-da="' + recto + '" d="' + d + '"/>');
      // su etiqueta, en la banda libre entre las dos filas
      var t = v.id, junta = es("proxy");
      if (v.id === "m1" && junta) t = carril ? "juntaC" : "junta";
      if (v.id === "m6") { if (!junta) return; t = "vuelta"; }
      if (carril && v.id === "f1") t = "restoC";
      if (es("proxy") && k.et[v.id + "p"]) t = v.id + "p";
      var q = k.et[t]; if (!q) return;
      var lado = carril && v.id === "D" ? "l" : carril && v.id === "m6" ? "r" : q[1], li = q.slice(2), b2 = ban[v.banda];
      var num = q[0] ? 12 : 0, an = Math.max.apply(null, li.map(function (s) { return s.length * 5.5; })), x = lado === "r" ? v.x + 9 : v.x - 9 - num - an;
      var ym = (b2[0] + b2[1]) / 2 - (li.length - 1) * 6 + 1, tx = function (cl, x, y, t) { return '<text class="' + cl + '" x="' + x + '" y="' + y + '">' + t + "</text>"; };
var si = '<g class="d-et cr-et" ' + dat + ">", et = lado === "l" ? si.replace("cr-et", "cr-et cr-izq") : si, co = "cr-tx" + LETRA[v.c];
      o.e.push(et + (num ? tx("cr-n" + LETRA[v.c], x, ym, q[0]) : "") + li.map(function (s, i) { return tx(co, x + num, ym + i * 12, s); }).join("") + "</g>" +
        (ban.b && k.si[v.id] ? si + tx(co, v.x + 9, (ban.b[0] + ban.b[1]) / 2 + 2, k.si[v.id]) + "</g>" : ""));
    });
    var m = ["men", "mod", "fon"].map(function (q) { return '<marker id="' + k.p + "-" + q + '" class="cr-p-' + q + '" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" viewBox="0 0 10 10" refX="9" refY="5" orient="auto-start-reverse"><path class="d-punta d-pl" d="M0,0L10,5L0,10z"/><path class="d-punta d-pa" d="M0,0L10,5L0,10L0,7.6L5.5,5L0,2.4z"/></marker>'; }).join("");
    return '<svg class="' + k.clase + '" viewBox="0 0 ' + k.W + " " + alto + '" role="group" aria-labelledby="' + k.p + "-t " + k.p + '-d"><title id="' + k.p + '-t">' + T + '</title><desc id="' + k.p + '-d">' + DES + "</desc><defs>" + m + "</defs>" + o.m.join("") + o.f.join("") + o.c.join("") + o.e.join("") + "</svg>";
  }
  function todo(pl, croq) { return dibuja(ANCHO, pl, croq) + "\n" + dibuja(ESTRECHO, pl, croq); }
  // de partida, plegado lo que no es carpeta y la carpeta con un solo elemento; menos Proyecto, cuyo rótulo dice de dónde sale el código
  var INICIO = Object.keys(NOMBRE).filter(function (id) { return Object.keys(DENTRO).filter(function (x) { return DENTRO[x] === id; }).length < 2 && id !== "proy"; });
  if (typeof module !== "undefined") { module.exports = { todo: todo, INICIO: INICIO }; return; }
  // --- en la página: plegar y desplegar
  var fig = document.querySelector("#ciclo-retoque figure"), lienzo = fig && fig.querySelector(".cr-lienzo"); if (!lienzo) return;
  var estado = function () { return (fig.dataset.plegadas || "").split(" ").filter(Boolean); };
  var notas = document.querySelector("#ciclo-retoque .cr-notas");
  function anota() {   // cada nota, a la altura de la etiqueta que explica, sin pisar la de encima
    if (!notas || !notas.getClientRects().length) return;
    notas.classList.add("cr-puestas");
    var svg = [].slice.call(lienzo.querySelectorAll("svg")).find(function (x) { return x.getBoundingClientRect().width; }); if (!svg) return;
    var y0 = notas.getBoundingClientRect().top, libre = 0;
    [].forEach.call(notas.children, function (n) {
      var t = [].slice.call(svg.querySelectorAll(".cr-et text")).find(function (x) { return x.textContent === n.dataset.de; }); n.hidden = !t; if (!t) return;
      var y = Math.max(libre, t.getBoundingClientRect().top - y0 - 3); n.style.top = y.toFixed(1) + "px"; libre = y + n.offsetHeight + 10;
    });
  }
  function pon(pl, foco, pulsado) {
    var hud = fig.querySelector(".d-hud:not([hidden]) .d-cerrar"); if (hud) hud.click();
    var y = pulsado && pulsado.getBoundingClientRect().top;
    fig.dataset.plegadas = pl.join(" "); lienzo.innerHTML = todo(pl, fig.dataset.dForma === "croqueta");
    if (fig._alDibujar) fig._alDibujar(lienzo);
    anota();
    if (!foco) return;
    var n = [].slice.call(lienzo.querySelectorAll('[data-pliega="' + foco + '"]')).find(function (x) { return x.getBoundingClientRect().width; }); if (!n) return;
    n.focus({ preventScroll: true }); window.scrollBy({ top: n.getBoundingClientRect().top - y, behavior: "instant" });
  }
  var caja = function (id) { return INICIO.indexOf(id) >= 0; };   // lo que no es carpeta
  function cambia(b) {
    var id = b.dataset.pliega, pl = estado(), abre = pl.indexOf(id) >= 0;
    if (abre && caja(id) && fig.dataset.dCajas === "acordeon") pl = pl.concat(INICIO.filter(function (x) { return pl.indexOf(x) < 0; }));   // una sola desplegada
    pon(abre ? pl.filter(function (x) { return x !== id; }) : pl.concat(id), id, b);
  }
  // los ajustes de la herramienta «Diagramas» que cambian el dibujo: plegado y forma; y los de las notas, que las recolocan
  var cajas = fig.dataset.dCajas, forma = fig.dataset.dForma;
  new MutationObserver(function () {
    var c = fig.dataset.dCajas, f = fig.dataset.dForma;
    if (c !== cajas) { cajas = c; forma = f; pon(c === "desplegadas" ? [] : INICIO); }
    else if (f !== forma) { forma = f; pon(estado()); }
    else anota();
  }).observe(fig, { attributes: true, attributeFilter: ["class", "data-d-cajas", "data-d-forma", "data-d-recuadro", "data-d-tamano-nota", "data-d-lugar-nota", "data-d-cabecera-nota", "data-d-fondo-nota"] });
  // la copia que guarda el documento, como la dejó su autor
  (window.alCopiarDocumento = window.alCopiarDocumento || []).push(function (c) {
    var f = c.querySelector("#ciclo-retoque figure"); if (!f) return;
    f.dataset.plegadas = INICIO.join(" "); f.querySelector(".cr-lienzo").innerHTML = todo(INICIO);
    [].forEach.call(c.querySelectorAll("#ciclo-retoque .cr-notas li"), function (n) { n.hidden = false; n.style.removeProperty("top"); });
    c.querySelector("#ciclo-retoque .cr-notas").classList.remove("cr-puestas");
  });
  fig.addEventListener("click", function (e) {
    var b = e.target.closest("[data-pliega]");
    if (b) { e.stopPropagation(); cambia(b); }
  }, true);
  fig.addEventListener("keydown", function (e) {
    var b = e.target.closest("[data-pliega]"); if (!b || (e.key !== "Enter" && e.key !== " ")) return;
    e.preventDefault(); e.stopPropagation(); cambia(b);
  }, true);
  anota(); window.addEventListener("load", anota);
  if (window.ResizeObserver) { var ro = new ResizeObserver(anota); ro.observe(lienzo); ro.observe(fig); }
})();
</script>
</figure>
</div>

</div>

## La propuesta | El sf_proxy de hoy, delante del servidor de desarrollo | Propuesta {#propuesta}

sf_proxy sigue siendo el de hoy y solo aprende a **reenviar a una aplicación**: sirve su servidor de desarrollo en la **raíz de su propio puerto** y le mete el kit. Reenvía todo cambiando lo mínimo; lo suyo va en `/__sf/`, `/p/`, `/sf/` y `/_mod/`, y en `/api/` solo cuando la petición lleva su cabecera `X-SF-Token`, que es lo que distingue una llamada del kit de una de la aplicación.

**Por qué la raíz y no un prefijo (`/a/<token>/`).** El `index.html` de Vite pide `/@vite/client` y `/src/main.tsx`, y el router y `/api` usan rutas absolutas desde la raíz: con un prefijo habría que reescribir HTML y JavaScript, o cambiar `base` en Vite y `basename` en React Router, que cambia el proyecto. En la raíz de un puerto propio todo eso funciona sin tocar nada. Lo que cuesta es que **cada sf_proxy sirve una aplicación a la vez**.

| Qué | Cómo lo resuelve sf_proxy |
| --- | --- |
| Rutas de la SPA | Pasan tal cual al servidor de desarrollo, que devuelve su `index.html` en cualquier ruta; recargar en `/pacientes/12` funciona. |
| Llamadas a `/api` | Pasan igual a Vite, que las manda a la API (en ReHuse, `server.proxy` de Vite), salvo las que llevan `X-SF-Token`, que son del kit. |
| Websocket de la recarga | Con la cabecera `Upgrade`, sf_proxy abre la conexión con Vite y pasa los bytes en los dos sentidos, sin leerlos. Es la pieza mayor: unas 40 líneas con la biblioteca estándar. |
| Hacia la aplicación | Solo destinos de la propia máquina (`localhost`, `127.0.0.1`, `::1`), también los puertos que VirtualBox reenvía o publica un contenedor; con un certificado propio se acepta sin verificarlo. Hacia el navegador, `http://127.0.0.1`. |
| Cabeceras | `Host` pasa al de la aplicación; `Location` de una redirección vuelve al puerto de sf_proxy; el HTML se pide sin comprimir para poder añadirle el kit. |
| Inicio de sesión y cookies | Los de la aplicación, en el origen `http://127.0.0.1:<puerto>`. El puerto de la sesión ya se guarda y se repite, así que la sesión de la aplicación sigue en la próxima apertura. Por comprobar en la prueba piloto: si el navegador rechazara una cookie `Secure` en `http://127.0.0.1`, habría que quitarle esa marca. |
| El kit | Un `<script src="/__sf/kit.js">` en el HTML, que lleva dentro `window.SF` con el token; al ser del propio origen, lo admite una CSP `'self'`. |

**Docker o una máquina virtual en el mismo equipo** no cambian nada para sf_proxy: el destino es un puerto de `localhost`, publicado o reenviado. Lo que sí importa es que el servidor de desarrollo vea los cambios del código que edita Claude; el caso de VirtualBox, en su sección.

### Cómo se mete el kit en la aplicación

El proxy es lo único que no toca el proyecto, pero es la pieza más compleja. Las alternativas se valoraron así:

::: tarjetas 3

### Proxy inverso de sf_proxy {color=turquesa icono=rama pregunta=p1 opcion=A}

Sirve a cualquier frontal sin cambiar nada del proyecto. Lleva más código: websockets, reescritura de cabeceras y una CSP que respetar.

### Plugin de Vite de la SF {color=naranja icono=codigo pregunta=p1 opcion=B}

Una línea en `vite.config` del proyecto mete el kit y marca cada elemento con su archivo. Es la recarga de Vite sin intermediarios, pero cambia el proyecto, solo vale para Vite, y la página tendría que hablar con sf_proxy desde otro origen, que hoy lo prohíbe a propósito.

### Extensión del navegador {color=frambuesa icono=documento pregunta=p1 opcion=C}

Comenta cualquier página sin proxy ni cambios, y la CSP no la para. Pero hay que instalarla y mantenerla en cada navegador, y no ve el código fuente. Un marcador con script (bookmarklet) lo bloquea la CSP de ReHuse.

:::

::: preguntas 1 plegables

### 1 · Cómo se mete el kit de comentarios en la aplicación {recomendada=A estado=decidida elegida=A} {: #p1}

Para comentar una pantalla de la aplicación, el kit de comentarios de la SF tiene que estar dentro de la página. Hoy sf_proxy solo sirve archivos HTML de la SF, nunca una aplicación en marcha. Hay que elegir por dónde entra el kit.

Opción A
:   sf_proxy hace de proxy inverso y mete el kit al servir la página. El proyecto no cambia.

Opción B
:   Un plugin de Vite de la SF que el proyecto añade a su configuración, solo en desarrollo, y que mete el kit y marca los elementos con su archivo.

Opción C
:   Una extensión del navegador de la SF que mete el kit en cualquier página.

Recomendación
:   **A.** No toca el proyecto, sirve también con Docker y aprovecha la conexión de sf_proxy; el plugin puede venir después solo para el archivo y la línea (ver la pregunta siguiente).

Decisión
:   **A**, con un matiz del propietario: un mismo puerto para todas las aplicaciones, con enrutamiento en sf_proxy (517), que la versión mínima aplaza (537).

:::

### Cómo funcionan sf_proxy, el mod y el kit {#minimo}

Qué hace cada pieza, desde que Claude abre la aplicación hasta que enseña su respuesta en la página.

::: tarjetas 3 plegables

### sf_proxy {color=turquesa icono=codigo}

- **Sirve una aplicación de tu equipo** en la raíz de su puerto. Al abrir otra, la anterior deja de valer; si se abre la misma, su pestaña sigue funcionando.
- **Mete el kit al principio de cada página**, con `<script src="/__sf/kit.js">`, para que esté listo antes que la aplicación.
- **Se hace pasar por la dirección de la aplicación**: le manda su propio `Host` y, si ella redirige a otra página, la lleva de vuelta a sf_proxy, sin salir de él.
- **Si la aplicación no responde**, lo dice en la pantalla y pregunta si su servidor de desarrollo está en marcha.
- **Solo escucha en tu equipo** (`127.0.0.1`) y solo acepta comentarios que traigan el token de la página.

### El mod {color=naranja icono=rama}

- **Abre la aplicación.** Claude le da la dirección de su servidor de desarrollo con `abrir_pagina` (`url`). El mod enciende sf_proxy si está apagado, registra la aplicación con el nombre del proyecto y abre el navegador. Si ya está abierta, no abre otra pestaña.
- **Entrega el comentario en el chat** como un mensaje tuyo, que empieza por «Desde la aplicación «ReHuse web»…», con su dirección.
- **Lleva la respuesta a la página.** Claude contesta con la misma herramienta: un texto corto y si el comentario está en curso o resuelto.

### El kit {color=verde icono=documento}

- **La ventanita**: un botón y un panel dentro de la página, aislados de los estilos de la aplicación (en un shadow DOM). Los dos se mueven arrastrando, el panel cambia de tamaño por su esquina, y recuerdan su sitio.
- **Señalar**: con Ctrl+Mayús+clic o el botón «Señalar». Resalta el elemento bajo el ratón; Alt+↑ sube al contenedor, Alt+↓ vuelve y Esc sale. Mientras señalas, la aplicación no recibe los clics. Lo que recoge del elemento está en [Qué elemento se comenta](#elemento).
- **La lista de comentarios**: cada uno con su estado (Sin enviar, Enviado, En curso o Resuelto) y la respuesta de Claude. Al pulsarlo, te lleva a su elemento.
- **No se pierde lo escrito**: el borrador se guarda en el navegador y, si se corta la conexión, el comentario sale solo al volver.

:::

::: preguntas 1 plegables

### 18 · Dónde está la interfaz de comentarios en la versión mínima {recomendada=A estado=decidida elegida=A} {: #p18}

Sin la isla de escritorio, que queda para más adelante, hace falta algún sitio donde escribir el comentario y ver su estado. Hoy los comentarios de un documento viven en su columna de herramientas, que una aplicación no tiene.

Opción A
:   Una ventanita propia del kit dentro de la página, en un shadow DOM, hasta que llegue la isla, que la sustituirá.

Opción B
:   Esperar a la isla de escritorio: sin ventana en la página no hay versión mínima.

Recomendación
:   **A.** Es lo único que cabe en una versión mínima y reaprovecha el envío del kit actual; B retrasa la prueba piloto hasta construir la isla.

Decisión
:   **A**: una ventanita del kit dentro de la página, en un shadow DOM, hasta que llegue la isla (567).

:::

### Lo que no se puede en la versión mínima {#limites}

- **Una aplicación por sf_proxy**, es decir, por sesión. Dos proyectos son dos sesiones y dos puertos; sus cookies de `127.0.0.1` se mezclan, porque las cookies no distinguen puertos.
- **Rutas reservadas**: la aplicación no puede usar `/p/`, `/sf/`, `/_mod/` ni `/__sf/`, ni mandar `X-SF-Token` en `/api/`.
- **«Resuelto» no es automático**: sf_proxy no lee los mensajes del websocket, así que no ve cuándo Vite aplica el cambio; lo marca Claude con su aviso al acabar.
- **Por sf_proxy se entra para anotar, no para usar la aplicación entera**: cada envío llega hasta 64 KB y las respuestas pasan enteras, sin eventos en directo (SSE). Para subir archivos grandes o recibir esos eventos, abre la aplicación por su propia dirección.
- **El puerto fija el origen**: si el puerto de la sesión cambia, la sesión de la aplicación y su almacenamiento se pierden.
- **Con `server.hmr.clientPort`** distinto, el websocket va directo y no pasa por sf_proxy; la recarga sigue funcionando.
- **El túnel y las cookies `Secure` no están probados aquí**: son lo primero que mira la prueba piloto.

## Con la aplicación en VirtualBox | El caso del propietario: Windows Home y Docker en una máquina virtual | VirtualBox {#virtualbox}

**La red no es problema; el código, sí.** Con los reenvíos de la tarjeta NAT de VirtualBox, lo que corre en la máquina virtual se ve en Windows como un puerto de `localhost`, y sf_proxy lo trata igual que una aplicación de Windows. Lo que decide si la recarga en caliente funciona es dónde corre Vite respecto a la carpeta en que Claude edita: Claude edita en Windows (`…\rehuse`), y hoy la máquina virtual tiene su propia copia.

::: tarjetas 2 plegables

### Red: NAT con reenvíos, o solo-anfitrión {color=turquesa icono=rama}

Con la **NAT y sus reenvíos**, como ReHuse (443 y 80 de Windows a la máquina), sf_proxy llama a `https://localhost` y VirtualBox lo pasa a la máquina virtual: para sf_proxy es un destino local. Un Vite dentro de la máquina pediría un reenvío más (`127.0.0.1:5173` a su 5173) y que Vite escuche en todas sus direcciones (`server.host`). Con un **adaptador solo-anfitrión**, la máquina tiene su propia dirección privada (`192.168.56.x`): sf_proxy tendría que aceptarla como destino, y se rompe la regla de «solo la propia máquina». Se recomienda la NAT con reenvíos en `127.0.0.1`, que es lo que ReHuse ya usa.

### Certificados y nombres {color=turquesa icono=check}

`https://localhost` llega por el reenvío al nginx de la máquina virtual, con su certificado propio. sf_proxy lo acepta sin verificarlo, porque el destino es local, y manda `Host: localhost` para que nginx reconozca su sitio. El navegador solo ve `http://127.0.0.1:<puerto>` de sf_proxy: ningún aviso de certificado. Si Vite corre en Windows y manda `/api` a `https://localhost`, lo mismo: `server.proxy` con `secure: false` y `changeOrigin`.

### Recarga en caliente y carpetas compartidas {color=aviso icono=aviso}

Si Vite corre en la máquina virtual (o en un contenedor de ella) sobre una **carpeta compartida de VirtualBox** (`vboxsf`) con el código de Windows, los cambios que hace Claude en Windows **no generan avisos de archivo** dentro de la máquina: Vite no se entera sin sondeo (`server.watch.usePolling`, o `CHOKIDAR_USEPOLLING=true` en el contenedor), que tarda algo y gasta CPU. Además, `node_modules` tiene que quedarse fuera de la carpeta compartida, que es lenta y no lleva bien los enlaces simbólicos. El websocket de la recarga pasaría por sf_proxy y por el reenvío del 5173.

### Dónde están el código y la rama {color=naranja icono=carpeta}

Si **Vite corre en Windows**, la carpeta que sirve es la misma en que edita Claude: una sola copia, una sola rama, avisos de archivo nativos. Si la máquina virtual monta la carpeta de Windows, también es una sola copia, con el sondeo de arriba. Si la máquina virtual tiene **su propia copia** (como hoy ReHuse), cada cambio de Claude habría que copiarlo a ella (`scp` o `rsync`) para que Vite lo vea, y la rama vive en dos sitios.

:::

| Dónde corre Vite | Código que ve | Avisos de cambio | Websocket de la recarga | Lo que pide |
| --- | --- | --- | --- | --- |
| En Windows, `/api` hacia la máquina virtual | El de Claude | Nativos | Local, por sf_proxy | Node en Windows (hay Node 24) y `npm install` del frontal |
| En la máquina virtual, con carpeta compartida | El de Claude | Sondeo | Por sf_proxy y el reenvío del 5173 | Carpeta compartida, reenvío y `usePolling` |
| En la máquina virtual, con su copia | Una copia | Nativos | Por sf_proxy y el reenvío del 5173 | Copiar cada cambio a la máquina |

::: preguntas 1 plegables

### 7 · Dónde corre el servidor de desarrollo, con la aplicación en VirtualBox {recomendada=A estado=decidida elegida=B} {: #p7}

En el equipo del propietario, Windows Home, la aplicación corre en contenedores Docker dentro de una máquina virtual de VirtualBox, con su propia copia del código. Claude edita en la carpeta de Windows. Para ver cada cambio al momento, el servidor de desarrollo del frontal (Vite) tiene que ver esa carpeta.

Opción A
:   Vite corre en Windows, en la carpeta del proyecto, y manda `/api` a la API de la máquina virtual por `https://localhost`. La máquina virtual sigue con la API, la base de datos y el nginx.

Opción B
:   Vite corre en la máquina virtual (o en un contenedor de ella) sobre la carpeta de Windows compartida, con sondeo de archivos y un reenvío más para su puerto.

Opción C
:   Vite corre en la máquina virtual con su propia copia, y cada cambio de Claude se copia a ella al guardarlo.

Recomendación
:   **A.** Es la recarga más rápida y la más simple: una sola copia del código, avisos de cambio nativos y nada que montar en la máquina virtual; el frontal en Windows es solo para desarrollar, la máquina virtual sigue siendo la de pruebas.

Decisión
:   **B**: Vite corre en la máquina virtual, o en un contenedor de ella, sobre la carpeta del proyecto en Windows (535). Pide sondeo de archivos, un reenvío más para su puerto y `node_modules` fuera de la carpeta compartida; recomendación y tareas, ajustadas abajo.

:::

## Recomendación para el caso de VirtualBox | Vite y la API en la máquina virtual, sobre el código de Windows | Recomendación {#recomendacion-virtualbox}

**Para el equipo del propietario, todo sigue en la máquina virtual, también Vite en desarrollo**, que ve el código de Windows por una carpeta compartida de VirtualBox (535). Junta las decisiones de dónde corre Vite ([pregunta 7](#p7)), quién lo arranca ([pregunta 5](#p5)) y en qué carpeta se hacen los retoques ([pregunta 3](#p3)); la red, los certificados y las carpetas compartidas están en [Con la aplicación en VirtualBox](#virtualbox).

::: tarjetas 3

### Dónde corre Vite {color=turquesa icono=carpeta}

En la máquina virtual (o un contenedor de ella), con `npm run dev` sobre la carpeta de Windows compartida (`vboxsf`), la misma en que edita Claude y en la que está activa la rama de retoques. Escucha en todas sus direcciones (`server.host`), con sondeo de archivos (`usePolling`), y un reenvío más de la NAT, `127.0.0.1:5173` a su 5173, lo trae a Windows; sf_proxy se pone delante de ese puerto. `node_modules` se queda fuera de la carpeta compartida.

### Por dónde va /api {color=naranja icono=rama}

La web llama a `/api` en su propio origen, como siempre. sf_proxy lo pasa a Vite, y Vite, con un `server.proxy` solo de desarrollo, a la API dentro de la propia máquina virtual. El back-end, la base de datos y el nginx no cambian ni se reconstruyen.

### Quién lo arranca {color=verde icono=check}

El script de administración de ReHuse, como hoy: con Vite en la máquina virtual, la SF solo lo envuelve y, si no responde, dice cómo arrancarlo (533). sf_proxy ya está encendido en la sesión como hijo del mod.

:::

**Por qué así.** Deja todo el entorno donde ya está, sin Node ni `npm install` en Windows. Lo que cuesta es que los cambios que hace Claude en Windows no generan avisos de archivo dentro de la máquina virtual, así que Vite necesita sondeo, que tarda algo y gasta CPU, y el websocket de la recarga pasa por sf_proxy y por el reenvío del 5173. **Lo que no se prueba así** es el frontal compilado que sirve nginx: eso sigue siendo cosa de la máquina virtual de pruebas, como hoy.

## Qué elemento se comenta | Para que Claude lo encuentre en el código | Elemento {#elemento}

El comentario lleva **varias pistas a la vez**, de la más estable a la más precisa, porque ninguna sola basta: un selector por posición cambia con cualquier retoque, y un texto se repite. Con todas, Claude va al archivo y comprueba con el texto.

::: tarjetas 2

### Lo que se ve {color=turquesa icono=lupa}

- La pantalla: la ruta (`/pacientes/12`) y el título.
- El elemento: su etiqueta y su papel accesible (botón, campo, título), su nombre accesible o la etiqueta de su campo, y su texto.
- El texto cercano y el título más próximo, como en los documentos.
- Su tamaño en pantalla y el ancho de la ventana, para «más pequeño».

### Lo que dice el código {color=naranja icono=codigo}

- Los atributos estables, si los hay: `id`, `data-testid`, `name`, `aria-label`.
- Un selector CSS corto, con el atributo estable más cercano como ancla.
- **La cadena de componentes React** (`PacientesPagina › FormularioPaciente › BotonGuardar`), sacada del nodo interno de React del elemento.
- **El archivo de cada componente**, de su pila de creación en desarrollo (`src/pages/Pacientes.tsx`), y su línea solo si el kit sabe la del archivo original: React 18 la da; con React 19 la busca en el mapa de fuentes de Vite y la comprueba. Si no la sabe, manda el archivo sin línea.

:::

El mensaje que llega al chat sigue la forma del de un documento: «Comentario desde la aplicación «ReHuse web», pantalla `/pacientes/12`, en «botón: Guardar» (`BotonGuardar` en `src/components/BotonGuardar.tsx`, dentro de `FormularioPaciente`)», el texto del propietario, el texto cercano y la referencia del comentario para contestar en la página. Para señalar bien en una aplicación, donde un botón son tres `div` anidados, el kit tiene un **modo señalar**, que se activa con Ctrl+Mayús+clic o con el botón de su ventanita: al pasar el ratón resalta el elemento, como el inspector del navegador, y Alt+↑ sube al contenedor.

::: preguntas 1 plegables

### 2 · Cómo se encuentran el componente y su archivo {recomendada=A estado=decidida elegida=A} {: #p2}

Para que Claude cambie lo que el propietario señala, el comentario debe decir en qué archivo está. React 19, el de ReHuse, ya no guarda el archivo y la línea de cada elemento; solo la pila de llamadas de quien lo creó, que en desarrollo nombra el archivo.

Opción A
:   Del árbol de React en desarrollo, sin tocar el proyecto: la cadena de componentes y el archivo de su pila, junto al selector y el texto.

Opción B
:   Además, un plugin de Vite de la SF que marca cada elemento con su archivo, línea y columna exactos; el proyecto lo añade a su configuración de desarrollo.

Opción C
:   Solo el selector, el texto y la ruta; Claude busca en el código.

Recomendación
:   **A.** Basta para encontrar el componente en un proyecto normal sin cambiarlo; si en la práctica falla, el plugin de B se añade como tarea aparte.

Decisión
:   **A**: el componente y su archivo se sacan del árbol de React en desarrollo, sin tocar el proyecto (529).

:::

## Ver el cambio al momento | La recarga en caliente y el estado del comentario | En caliente {#en-caliente}

**Con Vite y React Fast Refresh, la página no se recarga**: al guardar Claude un componente, Vite manda por el websocket el módulo nuevo y React cambia solo ese componente, conservando su estado, la ruta y la sesión. La ventanita del kit no es un módulo de Vite, así que la actualización no la toca: lo escrito, la lista y los estados siguen donde estaban.

**A veces Vite recarga la página entera**: al cambiar un archivo que no es un componente (un módulo que exporta otras cosas, la configuración, un CSS global en algunos casos). Entonces se pierde el estado de React, pero no la ruta, que está en la dirección, ni la sesión, que vuelve con la cookie de refresco. Los comentarios y lo que se estaba escribiendo están guardados en el navegador, y el kit vuelve con la página.

**«Resuelto» lo marca Claude.** En un documento, el comentario pasa a «Resuelto» cuando la página aplica la versión nueva de su archivo; en una aplicación sf_proxy no lee los mensajes del websocket, así que no lo ve. En la versión mínima, Claude contesta «En curso» al empezar y «Resuelto» al acabar, con su aviso de siempre. Que sf_proxy lea los mensajes `update` y `full-reload` de Vite y lo resuelva solo es una mejora para más adelante, junto a «Que cada cambio de una página diga a qué comentario responde» (529) y «Que sf_proxy lleve el estado de cada comentario» (530).

> [!aviso]
> Si el proyecto fija otro puerto para el websocket de Vite (`server.hmr.clientPort`, habitual en Docker), la recarga sigue funcionando, pero va directa y sf_proxy no pasa por ella.

### Dónde y quién hace el cambio

**El servidor de desarrollo solo ve la carpeta en la que corre.** Si el cambio se hace en un worktree aparte, como las tareas de código de la SF, la pantalla no cambia hasta que se fusiona. Para ver el cambio al momento, el código que edita Claude y el que sirve Vite tienen que ser el mismo.

::: preguntas 2 plegables

### 3 · En qué rama y carpeta se hacen los retoques {recomendada=A estado=decidida elegida=A} {: #p3}

En la SF, cada cambio de código va en la rama de su tarea, a menudo en un worktree aparte. Pero el servidor de desarrollo solo ve la carpeta en la que corre: si el cambio va a otra, la pantalla no cambia hasta fusionarlo. Con Vite sobre la carpeta compartida (la recomendación de la pregunta sobre VirtualBox), esa carpeta es la del proyecto en Windows, la misma que ve la máquina virtual.

Opción A
:   Una tarea de retoques de interfaz por sesión, con su rama activa en la carpeta del proyecto donde corre el servidor de desarrollo; cada comentario es un paso, y se cierra como cualquier tarea.

Opción B
:   Un worktree por comentario, cada uno con su propio servidor de desarrollo y su puerto, y la pantalla abierta pasa al nuevo.

Opción C
:   Los retoques van directos a develop, sin tarea ni rama.

Recomendación
:   **A.** Es la única que da el cambio al momento sin un servidor por comentario, y mantiene la rama, el historial y el cierre de la SF.

Decisión
:   **A**, con un matiz del propietario: todos los retoques de interfaz en una sola tarea; más adelante se verá cómo plantear modificaciones que impliquen también el backend (531).

### 4 · Quién aplica cada retoque {recomendada=A estado=decidida elegida=B} {: #p4}

Hoy el agente principal no cambia código: lo delega en un subagente por tarea, que tarda en arrancar y leer. Para un «esto más pequeño», esa espera rompe la sensación de cambio al momento.

Opción A
:   El principal aplica en el momento los retoques pequeños (un archivo, estilo o texto, sin lógica) y delega en un subagente lo demás.

Opción B
:   Siempre un subagente, como hoy; la pantalla se pone al día cuando acaba.

Recomendación
:   **A.** El objetivo es ver el cambio al momento; el límite de lo pequeño se escribe en la orquestación y lo demás sigue el camino de siempre.

Decisión
:   **B**: siempre un subagente, y la pantalla se pone al día cuando acaba (532). El propietario preguntó si el proxy podría hablar directamente con el subagente; se contesta justo debajo y queda como [pregunta 17](#p17).

### 17 · Si sf_proxy puede hablar directamente con el subagente {recomendada=A estado=decidida elegida=A} {: #p17}

El propietario preguntó si el proxy podría hablar directamente con el subagente que aplica los retoques, sin pasar por el chat. **Hoy, en Claude Code, un subagente recibe su encargo del agente principal y le devuelve su resultado al acabar; mientras trabaja, solo le puede escribir el principal, con `SendMessage`, dentro de su misma sesión.** Ni sf_proxy ni la isla pueden escribirle: lo que llega desde la aplicación entra como mensaje del propietario al principal, que decide. Lo que un subagente sí puede es ejecutar órdenes, así que podría ser él quien consulte a sf_proxy (por ejemplo, una orden que espere el próximo comentario) en lugar de recibirlo.

Opción A
:   Todo pasa por el principal: recibe el comentario, lanza un subagente por retoque o, si uno sigue vivo, le escribe con `SendMessage` para que reaproveche lo que ya leyó.

Opción B
:   Un subagente de retoques que se queda en espera y consulta a sf_proxy por los comentarios nuevos y los aplica sin pasar por el principal.

Recomendación
:   **A.** Es lo decidido en la pregunta 4 sin piezas nuevas; B ata un subagente a una espera larga, sin que el principal vea ni pueda parar lo que cambia, y habría que probar si Claude Code lo sostiene. Se puede revisar con la prueba piloto delante.

Decisión
:   **A**: todo pasa por el principal (536). Matiz del propietario: B se valorará en una fase siguiente, para más inmediatez, porque el subagente ya tendría el contexto una vez creado; es la tarea «Que sf_proxy hable directamente con el subagente de retoques» (554).

:::

## Entrar en la aplicación | La misma aplicación, por la dirección de sf_proxy | Entrar {#abrir}

**La aplicación sigue donde está**: en la máquina virtual, con su servidor de desarrollo. No hay que abrirla desde Claude: lo único que cambia es **por qué dirección se entra**, la de sf_proxy, `http://127.0.0.1:<puerto>/`, que es la que mete el kit. Claude la abre con la herramienta del mod (`abrir_pagina` con `url` = la de Vite, por ejemplo `http://localhost:5173`), que registra la aplicación en sf_proxy y abre el navegador. sf_proxy repite el mismo puerto cada vez, así que la dirección también se puede guardar en marcadores mientras sf_proxy esté encendido.

**Sin enlace ni clave.** La dirección entra directa a la aplicación: el token del kit va dentro de la página, no en la dirección. Anotar las aplicaciones de un proyecto en `.sf/proyecto.json` (nombre, dirección y cómo se arranca) y abrirlas por su nombre queda para más adelante.

::: preguntas 2 plegables

### 5 · Quién arranca el servidor de desarrollo {recomendada=B estado=decidida elegida=B} {: #p5}

Para el ciclo en caliente tiene que estar en marcha el servidor de desarrollo del frontal (`npm run dev`). Hoy en ReHuse no lo hay: su web es la compilada, en la máquina virtual. Con Vite en Windows, arrancarlo es una orden en la carpeta del frontal; dentro de la máquina virtual, pasa por su script de administración.

Opción A
:   Lo arranca el propietario, o el script de su proyecto; la SF solo lo envuelve y, si no responde, dice cómo arrancarlo.

Opción B
:   La SF lo lanza con la orden anotada en el proyecto (en Windows, `npm run dev` en la carpeta del frontal), como hijo de la sesión, y lo para al cerrarla. Si corre en la máquina virtual, solo lo envuelve, como en A.

Recomendación
:   **B.** Con Vite en Windows es una orden local que muere con la sesión, sin procesos huérfanos, y entrar en la aplicación queda en un solo paso; si se eligiera Vite en la máquina virtual, A.

Decisión
:   **B**: la SF lo lanza con la orden anotada en el proyecto (533). Con Vite en la máquina virtual (pregunta 7), la SF solo lo envuelve, como dice esta opción para ese caso: lo arranca el script de administración de ReHuse.

:::

## Después | Extensiones que quedan fuera por ahora | Después {#despues}

Se mencionan para no cerrarles la puerta. **Aplicaciones sin servidor de desarrollo** (la web compilada de ReHuse en nginx): el mismo proxy sirve para comentar, y la pantalla se recarga entera cuando la versión compilada cambia; ver el cambio pide reconstruir, que tarda minutos. **Otros frameworks** (Vue, Svelte): el proxy y la recarga de Vite valen igual; solo cambia cómo se encuentra el componente. **El plugin de Vite** para el archivo y la línea exactos, si la pila de React no basta.

## Más adelante | Lo que queda para la isla del equipo | Más adelante {#mas-adelante}

**Un solo proxy y un solo puerto para todos los proyectos** (517), con **un subdominio de `localhost` por aplicación** (534, `rehuse.localhost:<puerto>`), y la **isla de escritorio** (516, 518, 519) con sf_proxy dentro y el mod como cliente (530, 538), el registro de aplicaciones en `.sf/proyecto.json` y su arranque por la SF (533) y que los documentos usen la misma isla. No se diseña aquí: la isla es de su tarea (551) y el proxy único, de la 555. Al llegar, sustituyen la ventanita del kit y el puerto por sesión.

::: preguntas 1 plegables

### 10 · Cómo distingue sf_proxy cada aplicación en el puerto único {recomendada=A estado=decidida elegida=A} {: #p10}

sf_proxy atenderá todas las aplicaciones por un solo puerto (decidido) y tiene que saber a cuál va cada petición. Una aplicación React con Vite espera vivir en la raíz de su dirección, llamar a `/api` en la raíz y tener sus propias cookies y su propio almacenamiento.

Opción A
:   Un subdominio de `localhost` por aplicación (`rehuse.localhost:<puerto>`): cada aplicación en la raíz y con su propio origen, sin tocar el proyecto ni el archivo `hosts`.

Opción B
:   Un prefijo de ruta (`/app/rehuse/…`): pide cambiar la base de Vite y de React Router en el proyecto, y `/api` y las cookies con ruta dejan de casar.

Opción C
:   Una cookie que elige la aplicación, con todas en la raíz de `127.0.0.1`: una sola aplicación a la vez, y todas comparten almacenamiento y cookies.

Recomendación
:   **A.** Es la única que no cambia el proyecto ni rompe nada de la SPA, y separa de verdad cada aplicación de las demás y de los documentos.

Decisión
:   **A**: un subdominio de `localhost` por aplicación (534), aplazado por la 537. El propietario preguntó si complica la instalación y si seguirá entrando como siempre; respuesta: **no se instala nada, porque Chrome y Edge resuelven cualquier `*.localhost` a `127.0.0.1` por sí mismos, sin tocar el archivo `hosts` (Firefox no se ha comprobado aquí), y la aplicación sigue respondiendo en su dirección de siempre (`https://localhost`) sin el proxy, que es solo una puerta más.** Pegas reales: la sesión no se comparte entre `localhost` y `rehuse.localhost` (son orígenes distintos: se entra una vez por cada dirección); el certificado propio de ReHuse no afecta, porque el navegador solo ve `http://rehuse.localhost:<puerto>` de sf_proxy; y lo que no es un navegador (un script de Python o `curl` del sistema) puede no resolver `*.localhost`: en una prueba aquí, el resolvedor de Windows no lo resuelve, así que esas herramientas usan `127.0.0.1` y la cabecera `Host`.

:::


::: preguntas 1 plegables

### 8 · Dónde vive la isla del kit {recomendada=A estado=decidida elegida=D} {: #p8}

La interfaz del kit de comentarios será una isla dinámica: una píldora que solo se abre al comentar, al cambiar el estado de un comentario o con un aviso.

Opción A
:   Dentro de la página, en una capa propia que mete sf_proxy.

Opción B
:   Una ventana Picture-in-Picture que abre la propia página.

Opción C
:   El panel lateral de una extensión del navegador.

Opción D
:   Una aplicación de escritorio aparte.

Recomendación
:   **A.** Salía sola con la aplicación, sin instalar nada.

Decisión
:   **D**, una aplicación de escritorio (516).

:::


::: preguntas 1 plegables

### 16 · Cómo se llega de sf_proxy de hoy a la isla {recomendada=A estado=decidida elegida=B} {: #p16}

Hoy sf_proxy es un hijo del mod, uno por sesión. La isla de escritorio lo llevará dentro y vivirá aparte de las sesiones, lo que cambia cómo arranca y cómo habla con el mod. La prueba piloto con ReHuse necesita ya la isla y el modo aplicación de sf_proxy.

Opción A
:   En dos etapas: primero la isla de la sesión (sf_proxy y la ventana en un programa que el mod lanza como hoy), con la que se hace la prueba piloto; después, la isla del equipo, independiente de las sesiones.

Opción B
:   Directamente la isla del equipo, con el registro de sesiones y el mod como cliente, antes de la prueba piloto.

Recomendación
:   **A.** Llega antes a la prueba piloto con menos piezas nuevas a la vez, y la segunda etapa solo cambia cómo nace y con quién habla el programa, no lo que hace.

Decisión
:   **B**: directamente la isla del equipo, con el registro de sesiones y el mod como cliente (530); la 537 lo corrige en parte: la primera versión usa el sf_proxy de hoy. Choca con la recomendación de la pregunta 13 del informe de «Diseñar la isla dinámica de la SF» (551), que proponía la isla de la sesión para la primera versión; ese informe no se toca aquí y su tarea tendrá que ajustarlo.

:::


### Preguntas que pasan a la tarea de la isla

Estas preguntas son del diseño de la isla y pasan a «Diseñar la isla dinámica de la SF» (551), que las retoma con el resto de su diseño.

::: preguntas 2 plegables

### 9 · Con qué se hace la isla de escritorio {recomendada=A estado=separada destino=tarea_551} {: #p9}

La isla del kit de comentarios es una aplicación de escritorio: una ventanita en forma de píldora, siempre encima, con icono en la bandeja. La SF no tiene hoy ninguna ventana propia; solo exige Python en el equipo, y sf_proxy, que irá dentro de la isla, ya es Python.

Opción A
:   pywebview, en Python, con sf_proxy en el mismo programa: la interfaz en HTML y el navegador del sistema; se instala con `pip`, sin compilar ni firmar.

Opción B
:   Tauri: un ejecutable nativo pequeño por sistema, que viaja con el plugin; pide compilar en Rust y firmarlo para que Windows no avise.

Opción C
:   Electron: lo más completo, pero más de cien megas y el mismo problema de distribuir y firmar.

Recomendación
:   **A.** Usa lo que la SF ya exige (Python), no hay nada que compilar ni firmar, y, con sf_proxy dentro, es un solo programa de Python; si se queda corta, la interfaz en HTML pasa a Tauri sin rehacerla.

### 11 · Si hay un atajo de teclado para señalar desde cualquier sitio {recomendada=B estado=separada destino=tarea_551} {: #p11}

Para comentar un elemento, primero se señala en la página. Se puede empezar desde la página con Ctrl+Mayús+clic o pulsando «Señalar» en la isla. Un atajo del sistema funcionaría aunque el foco estuviera en otra ventana, como el editor o el chat.

Opción A
:   Un atajo global del sistema (por ejemplo, Ctrl+Mayús+Espacio) que pone en modo comentar la última pestaña de la aplicación que se usó.

Opción B
:   Sin atajo global: Ctrl+Mayús+clic en la página y el botón de la isla.

Recomendación
:   **B.** Para empezar, sin atajos globales que choquen con otros programas ni permisos del sistema; el atajo se añade si se echa en falta en la prueba piloto.

### 12 · Cómo se ven varias sesiones en la isla {recomendada=A estado=separada destino=tarea_551} {: #p12}

La isla, con sf_proxy dentro, es una para todo el equipo y atiende a todas las sesiones de Claude abiertas, de uno o varios proyectos. Con dos sesiones a la vez (por ejemplo, ReHuse y la SF), hay que decidir si se ven juntas o por separado.

Opción A
:   Una sola píldora, con lo de todas las sesiones agrupado por proyecto, y el proyecto que se está mirando primero.

Opción B
:   Una píldora por sesión, con el nombre de su proyecto, en el mismo programa.

Recomendación
:   **A.** Una sola cosa en la pantalla, y cada envío sigue yendo a la sesión que toca; B llena la pantalla de píldoras con varias sesiones abiertas.

### 13 · Qué hace la isla con las tareas de la SF {recomendada=A estado=separada destino=tarea_551} {: #p13}

La isla seguirá todo lo pedido y su estado, y podrá tener más funciones de la SF. El panel de la SF, dentro de Claude Code, ya enseña la cola y la cambia con sus botones (activar rama, probar, cerrar…).

Opción A
:   La isla solo enseña y avisa: lo pedido, su estado y, si pasa a una tarea, su número y su estado; cambiar una tarea sigue siendo del panel y del chat.

Opción B
:   La isla también gobierna tareas: botones para probar, cerrar o reabrir, como el panel.

Recomendación
:   **A.** Una sola puerta para cambiar la cola evita dos interfaces que se contradigan; si en la práctica hace falta, se añade un botón concreto como función nueva.

### 14 · Quién arranca la isla {recomendada=A estado=separada destino=tarea_551} {: #p14}

La isla, con sf_proxy dentro, deja de ser hija de una sesión de Claude: es un programa del escritorio que tiene que estar en marcha cuando una sesión abre una página o una aplicación.

Opción A
:   La arranca el mod cuando una sesión la necesita y no está, como un proceso aparte que sobrevive a la sesión; se cierra desde la bandeja, o sola si se queda un rato sin sesiones.

Opción B
:   Arranca al iniciar Windows y se queda siempre en la bandeja.

Opción C
:   La arranca el propietario a mano; sin ella, no hay páginas conectadas.

Recomendación
:   **A.** Está cuando hace falta, sin instalar nada en el inicio de Windows y sin acordarse de abrirla; B se puede añadir como opción.

### 15 · Qué pasa si la isla no puede abrir su ventana {recomendada=A estado=separada destino=tarea_551} {: #p15}

La isla lleva sf_proxy dentro, y sin sf_proxy no se pueden abrir páginas conectadas ni aplicaciones. Su ventana depende de un componente del sistema (o de un paquete) que puede faltar.

Opción A
:   El mismo programa arranca sin ventana: sf_proxy sigue sirviendo y enrutando, y lo de la isla se hace como hoy en las páginas (sus herramientas de comentarios y respuestas).

Opción B
:   Queda el sf_proxy de hoy como reserva, hijo de cada sesión, cuando la isla no arranca.

Recomendación
:   **A.** Un solo programa y un solo camino de código; mantener dos sf_proxy obligaría a probar y arreglar los dos.


:::

## Separar | Lo que es de otras tareas | Separar {#separar}

::: tarjetas 2

### A las tareas del kit y sf_proxy ya en cola {: #a-tareas-529-530}

Qué comentario resuelve cada cambio y el estado de cada comentario en sf_proxy ya son de «Que cada cambio de una página diga a qué comentario responde» (529) y «Que sf_proxy lleve el estado de cada comentario» (530). Este diseño no las repite: las tareas de abajo las usan cuando estén.

### A la tarea de la isla {: #a-tarea-551}

El diseño de la isla pasa a «Diseñar la isla dinámica de la SF» (551), con sus preguntas: [con qué se hace](#p9), [el atajo para señalar](#p11), [varias sesiones](#p12), [qué hace con las tareas](#p13), [quién la arranca](#p14) y [sin ventana](#p15). El diagrama de los estados de la píldora (`diagramas/isla-estados.diagrama`) queda como punto de partida para ella.

### Esperar a la corrección de sf_proxy en curso {: #a-tarea-548}

«Que sf_proxy funcione en las páginas de ReHuse» (548) está en curso en su rama y toca el mismo archivo. La tarea del modo aplicación empieza cuando esa se cierre, para no pisarse.

:::

## Tareas | Las que salen, en orden hacia la prueba piloto con ReHuse | Tareas {#tareas}

| Orden | Tarea | Tipo | Qué hace |
| --- | --- | --- | --- |
| 1 | Preparar ReHuse para desarrollar con Vite en la máquina virtual | implementar | En el proyecto ReHuse, en paralelo a las de la SF: Vite en la máquina virtual (o un contenedor de ella) sobre la carpeta compartida de Windows, con `server.host`, `usePolling`, `node_modules` fuera de la carpeta compartida, `server.proxy` a la API de la propia máquina, el reenvío del 5173 y su arranque en el script de administración; comprobar que abre y se entra con un usuario, y que un cambio en Windows se ve. Es una tarea del proyecto ReHuse. |
| 2 | Que sf_proxy reenvíe una aplicación en marcha y le meta el kit | implementar | Lo de [Cómo funcionan sf_proxy, el mod y el kit](#minimo): registrar una aplicación, reenviar con el túnel del websocket, `Host` y `Location`, el `<script src="/__sf/kit.js">` en el HTML, los avisos y el estado por dirección, y `url` en `abrir_pagina`. Con pruebas contra un Vite de prueba. Empieza cuando se cierre la 548. |
| 3 | Que el kit comente una aplicación React | implementar | La ventanita propia del kit y el modo señalar, con las pistas del elemento (ruta, accesibilidad, atributos, selector, texto cercano, componente React y su archivo) y la numeración y el borrador de `comentarios.js` en un shadow DOM, dentro de la página (decisión 567). |
| 4 | Prueba piloto con ReHuse | probar | En el equipo del propietario, con las tres anteriores: abrir el frontal de ReHuse desde Claude, entrar, comprobar el túnel del websocket de Vite, el reenvío del 5173 y la cookie de refresco en `http://127.0.0.1`, y hacer retoques de punta a punta (comentario, cambio, pantalla al día, «Resuelto» por Claude). Lo que falle vuelve a la tarea que toca. |
| 5 | Las reglas de los retoques en caliente | documentar | En la orquestación y el flujo de tareas, la tarea de retoques con su rama activa y que siempre aplica un subagente (decisión 532), y en «Cómo funciona…» el uso, con lo aprendido en la prueba piloto. |
| 554 (creada) | Que sf_proxy hable directamente con el subagente de retoques | investigar | Fase siguiente a la prueba piloto: valorar que un subagente de retoques consulte a sf_proxy por los comentarios nuevos, para más inmediatez, porque ya tiene el contexto una vez creado (opción B de la pregunta 17). |

## Anexo | Decisiones tomadas | Decisiones {#decidido}

| Nº | Decisión | Qué fija aquí |
| --- | --- | --- |
| 516 | La isla dinámica del kit de comentarios en caliente es una aplicación de escritorio | La interfaz del kit va en una ventana de escritorio, fuera de la página; en la página queda solo el puntero ([pregunta 8](#p8)). |
| 517 | sf_proxy mete el kit de comentarios como proxy inverso de la aplicación, con un solo puerto y enrutamiento | sf_proxy reenvía cada aplicación sin cambiar el proyecto, todas por su puerto, y reconoce a cuál va cada petición ([pregunta 1](#p1), y cómo, [pregunta 10](#p10)). **Aplazada por la 537**: la versión mínima usa el puerto de cada sesión; el puerto único queda para más adelante. |
| 518 | La isla de escritorio es el canal entre el propietario y Claude, y el monitor de los cambios | Lo que va y viene entre el propietario y Claude fuera del chat pasa por la isla, que sigue el estado de todo lo pedido; es su primera función de varias. |
| 529 | El componente y su archivo se sacan del árbol de React en desarrollo | Sin tocar el proyecto: la cadena de componentes y el archivo de su pila ([pregunta 2](#p2)). |
| 530 | De sf_proxy de hoy se pasa directamente a la isla del equipo | Sin isla por sesión: la isla del equipo, con el registro de sesiones y el mod como cliente ([pregunta 16](#p16)). **Corregida en parte por la 537**: la isla del equipo queda para más adelante; ahora, el sf_proxy de hoy, uno por sesión. |
| 531 | Los retoques de interfaz van en una tarea por sesión, con su rama activa | Todos los retoques de interfaz en una sola tarea; los que impliquen backend se verán más adelante ([pregunta 3](#p3)). |
| 532 | Cada retoque de interfaz lo aplica un subagente | Siempre un subagente; la pantalla se pone al día al acabar ([pregunta 4](#p4)). |
| 533 | La SF arranca el servidor de desarrollo con la orden del proyecto | La SF lanza `npm run dev` con la orden anotada y lo para al cerrar la sesión ([pregunta 5](#p5)). |
| 534 | Un subdominio de `localhost` por aplicación | Cada aplicación en `<aplicación>.localhost:<puerto>`, con su origen, sin tocar el proyecto ni `hosts` ([pregunta 10](#p10)). **Aplazada por la 537.** |
| 535 | Vite corre en la máquina virtual sobre la carpeta del proyecto | Con la aplicación en VirtualBox, el servidor de desarrollo va en la máquina virtual (o un contenedor de ella), con sondeo y un reenvío más ([pregunta 7](#p7)). |
| 536 | Los retoques de interfaz pasan por el agente principal | Todo comentario llega al principal, que lanza un subagente o le escribe con `SendMessage`; la comunicación directa del proxy con el subagente se valorará después, en la tarea 554 ([pregunta 17](#p17)). |
| 519 | sf_proxy pasará a ser parte de la isla de escritorio | sf_proxy vive en la isla y no en cada sesión; el mod se registra en ella como cliente ([Más adelante](#mas-adelante)). |
| 537 | Comentar una aplicación en marcha empieza con el sf_proxy de hoy y cambios mínimos | Versión mínima: el sf_proxy de hoy, uno por sesión, con lo mínimo para reenviar a la aplicación y meterle el kit. Corrige en parte la 530 y aplaza la 517 y la 534; el proxy único, los subdominios y la isla pasan a [Más adelante](#mas-adelante). |
| 567 | Una ventanita del kit dentro de la página, en un shadow DOM, hasta que llegue la isla | La interfaz de comentarios de la versión mínima vive en la página, sin chocar con los estilos de la aplicación; la isla la sustituirá más adelante ([pregunta 18](#p18)). |
