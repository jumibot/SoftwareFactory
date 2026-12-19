---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Señalas un elemento de tu aplicación y escribes qué cambiar; // Claude lo cambia y la pantalla se pone al día sola, sin recargar.
subtitulo: Cómo puede el sf_proxy de hoy envolver, con cambios mínimos, el frontal React de un proyecto en desarrollo, en la misma máquina, para comentarlo como un documento y ver el cambio al momento.
version: Versión 2.7 · 19/12/2026
estado: Propuesta · Tarea 549
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de diseño
pie: Informe de la tarea «Comentar la interfaz de una aplicación web en marcha con sf_proxy» (549). Parte del código de sf_proxy (tools/sf_proxy.py), del mod (hooks/proxy.ts) y del kit de comentarios (kit_documentos/comentarios.js) de la SF, del frontal, el nginx y los scripts de la máquina virtual de ReHuse, y de Vite 5.4 y React 18 instalados en otro proyecto del equipo. Espera la decisión del propietario de la Software Factory.
---
# Comentar una aplicación web en marcha

> **Alcance**
> Solo para el desarrollo y en local, en el equipo donde corre Claude. **El caso principal es el del propietario**: Windows Home, con los contenedores Docker de la aplicación dentro de una máquina virtual de VirtualBox en ese equipo, a la que se llega por los reenvíos de puertos de su tarjeta NAT (así está montado ReHuse). **La primera prueba piloto será ReHuse**, en ese equipo. También vale con la aplicación directamente en Windows o en Docker del propio Windows. Primero, frontales React con Vite y React Fast Refresh; otros frameworks y las aplicaciones sin servidor de desarrollo quedan para después. Nada de producción, servidores remotos ni acceso desde otras máquinas. **Solo para desarrollo local; la aplicación no se expone fuera de la LAN, así que no se diseña protección.**

## Resumen | Un retoque de interfaz en caliente, de punta a punta | Resumen {#resumen}

Se propone la **versión mínima**: el sf_proxy de hoy, **uno por sesión, hijo del mod y con el puerto de su proyecto**, se pone delante del servidor de desarrollo del frontal (Vite, con `npm run dev`; no el back-end) y le mete al servirla el kit de comentarios (decisión «Comentar una aplicación en marcha empieza con el sf_proxy de hoy y cambios mínimos», 537). La aplicación sigue corriendo donde siempre; **lo único que cambia es la dirección por la que se entra**, `http://127.0.0.1:<puerto de sf_proxy>/`, que Claude abre con su herramienta. El propietario entra con su usuario como siempre, señala un elemento y escribe «esto más pequeño» en una ventanita del kit dentro de la página. El comentario llega al chat como los de un documento, con la pantalla (la ruta), el elemento, su texto, el componente React y su archivo. Claude cambia el código, Vite manda la actualización por su websocket, que pasa por sf_proxy, y **React Fast Refresh cambia el componente sin recargar la página ni perder el estado ni la sesión**.

Lo nuevo es poco y está en [Qué cambia en sf_proxy y en el mod](#minimo): en sf_proxy, un destino de tipo aplicación (reenviar en vez de servir un archivo, websockets incluidos) y el kit en su HTML; en el mod, que `abrir_pagina` acepte la dirección de una aplicación; y en el kit, la ventanita propia y la forma de encontrar el componente en el árbol de React. Lo que la versión mínima no puede, en [Lo que no se puede](#limites). Un solo proxy y un solo puerto para todos los proyectos, los subdominios por aplicación y la isla de escritorio quedan para [Más adelante](#mas-adelante).

Para el caso del propietario, con la aplicación en VirtualBox, la propuesta concreta está en [Recomendación para el caso de VirtualBox](#recomendacion-virtualbox). **No queda ninguna pregunta abierta.** Salen **cinco tareas**, más la 554 ya creada.

**El servidor de desarrollo es solo el del frontal.** El back-end no cambia: las llamadas de la web a `/api` pasan tal cual por sf_proxy y por Vite hasta la API que ya corre en la máquina virtual, con su base de datos y su nginx.

**La primera prueba piloto es ReHuse**, en el equipo del propietario: las tareas están ordenadas para llegar cuanto antes a un retoque de punta a punta en su frontal.

El esquema es el mapa de las comunicaciones. **sf_proxy recibe todo lo que sale del navegador y lo reparte según el tipo de petición:** los comentarios del kit van a Claude Code; las preguntas del kit por los avisos las contesta él con lo que tiene guardado; y todo lo demás de la aplicación (páginas, código, imágenes, `/api`, websocket) sigue a Vite, que lleva `/api` a la API. Por ahí pasan dos caminos:

- **Mensajes.** El kit envía tu comentario a sf_proxy (`POST /api/comentarios`, con `X-SF-Token`), que lo pasa al mod con una línea JSON, y el mod lo pone en el chat de Claude. Claude contesta con `abrir_pagina`, el mod deja el aviso en sf_proxy y el kit lo recoge al preguntar (`GET /sf/estado`, cada 3 s, o cada 10 s con la pestaña oculta). sf_proxy nunca empieza una comunicación hacia el kit.
- **Modificaciones.** Claude edita el código, Vite lo vigila y manda la recarga en caliente por su websocket, que sf_proxy copia sin pasarlo por el kit, y la aplicación cambia en la pantalla.

En la misma pestaña, la aplicación y el kit de comentarios no se hablan por red: **el kit solo habla con sf_proxy**.

<div id="ciclo-retoque" markdown="1">

<figure class="diagrama" data-diagrama>
<style>
#ciclo-retoque { --men: var(--segundo, #2f5597); --mod: var(--primario-linea, #ac8900); --fon: var(--texto-tenue, #666e83); --mo: ui-monospace, Consolas, monospace; }
#ciclo-retoque svg.ancho { max-width: 836px; }
#ciclo-retoque svg.vertical { max-width: 440px; }
#ciclo-retoque .cr-titulo { margin: 0 0 .5rem; font: 650 1.15rem/1.3 var(--fuente-texto, sans-serif); color: var(--texto); }
#ciclo-retoque .cr-leyenda { display: flex; flex-wrap: wrap; gap: .3rem 1.4rem; margin: 0 0 .8rem; padding: 0; list-style: none; font-size: .875rem; line-height: 1.4; color: var(--texto); }
#ciclo-retoque .cr-leyenda li { display: flex; align-items: center; gap: .5rem; margin: 0; }
#ciclo-retoque .cr-leyenda li::before { content: ""; flex: none; width: 26px; border-top: 3px solid var(--c); }
#ciclo-retoque .cr-leyenda li.cr-l-fon { color: var(--texto-suave); }
#ciclo-retoque .cr-leyenda li.cr-l-fon::before { border-top-width: 1.5px; }
#ciclo-retoque .d-barra, #ciclo-retoque .cr-botones { display: inline-flex; flex-wrap: wrap; gap: 8px; margin: 0 8px 12px 0; vertical-align: top; }
#ciclo-retoque .cr-botones button, #ciclo-retoque .d-barra .d-rec { font: inherit; font-size: .8rem; min-height: 32px; padding: 4px 12px; border: 1px solid var(--borde-campo, var(--borde)); border-radius: 6px; background: var(--superficie, var(--pagina)); color: var(--texto); cursor: pointer; }
#ciclo-retoque .cr-botones button:hover, #ciclo-retoque .d-barra .d-rec:hover { border-color: var(--primario-linea, var(--primario)); }
#ciclo-retoque .cr-botones button:focus-visible { outline: 3px solid var(--primario-linea, var(--primario)); outline-offset: 1px; }
#ciclo-retoque .cr-ico { color: var(--texto-suave); }
#ciclo-retoque .cr-marco { fill: none; stroke: color-mix(in srgb, var(--texto-tenue) 75%, var(--borde)); stroke-width: 1; }
#ciclo-retoque .cr-marco.cr-px-m { fill: var(--fondo-medio); stroke: var(--tinta-oscura); stroke-width: 2; }
#ciclo-retoque .d-caja { fill: var(--superficie); stroke: var(--texto-suave); stroke-width: 1.2; }
#ciclo-retoque .d-caja.d-toque, #ciclo-retoque .cr-toque { fill: transparent; stroke: none !important; pointer-events: all; }
#ciclo-retoque .cr-barra .d-caja, #ciclo-retoque .cr-px-f { fill: var(--tinta-oscura); stroke: var(--tinta-oscura); }
#ciclo-retoque .cr-barra text, #ciclo-retoque .cr-barra .cr-ico, #ciclo-retoque .cr-px .cr-ico { fill: var(--pagina); color: var(--pagina); }
#ciclo-retoque .cr-c-men .d-caja { stroke: var(--men); stroke-width: 2; }
#ciclo-retoque .cr-c-men .cr-ico { color: var(--men); }
#ciclo-retoque .cr-c-men .cr-dest { fill: var(--men); }
#ciclo-retoque .cr-c-fon .d-caja { stroke: var(--fon); stroke-width: 1.6; }
#ciclo-retoque .cr-nom { font-size: 14px; font-weight: 650; fill: var(--texto); }
#ciclo-retoque .cr-sub { font-size: 10.5px; fill: var(--texto-suave); }
#ciclo-retoque .cr-dest { fill: var(--texto); font-weight: 650; }
#ciclo-retoque .cr-mono { font-family: var(--mo); font-size: 10px; fill: var(--texto-suave); }
#ciclo-retoque .cr-rot { font-family: var(--mo); font-size: 9.5px; font-weight: 600; fill: color-mix(in srgb, var(--texto-tenue) 55%, var(--texto)); }
#ciclo-retoque .cr-fl { fill: none; stroke-width: 2.2; }
#ciclo-retoque .cr-fl.cr-men { stroke: var(--men); }
#ciclo-retoque .cr-fl.cr-mod { stroke: var(--mod); }
#ciclo-retoque .cr-fl.cr-fon { stroke: var(--fon); stroke-width: 1.1; }
#ciclo-retoque .cr-fl.cr-disc { stroke-width: 1.6; stroke-dasharray: 5 4; }
#ciclo-retoque .cr-p-men path { fill: var(--men); }
#ciclo-retoque .cr-p-mod path { fill: var(--mod); }
#ciclo-retoque .cr-p-fon path { fill: var(--fon); }
#ciclo-retoque .cr-tx { font-family: var(--mo); font-size: 9.5px; font-weight: 600; fill: var(--texto); }
#ciclo-retoque .cr-tx2, #ciclo-retoque .cr-t-fon .cr-tx { font-weight: 400; fill: var(--texto-suave); }
#ciclo-retoque .cr-n { font-size: 9.5px; font-weight: 700; }
#ciclo-retoque .cr-t-men .cr-num { fill: var(--men); }
#ciclo-retoque .cr-t-men .cr-n { fill: var(--pagina); }
#ciclo-retoque .cr-t-mod .cr-num { fill: var(--mod); }
#ciclo-retoque .cr-t-mod .cr-n { fill: var(--sobre-primario, #1a1a1a); }
#ciclo-retoque .cr-pl-c { fill: var(--pagina); stroke: var(--texto-suave); stroke-width: 1.1; }
#ciclo-retoque .cr-pl-s { fill: none; stroke: var(--texto-suave); stroke-width: 1.3; }
#ciclo-retoque [data-pliega] { cursor: pointer; outline: none; }
#ciclo-retoque [data-pliega]:is(:hover, :focus-visible) .cr-pl-c { stroke: var(--primario-linea, var(--primario)); stroke-width: 2.2; }
#ciclo-retoque [data-pliega]:focus-visible .cr-pl-c { fill: var(--primario); }
#ciclo-retoque .cr-plegado:focus-visible .cr-nom, #ciclo-retoque .cr-rotulo:focus-visible text { fill: var(--primario-texto, var(--primario)); text-decoration: underline; }
#ciclo-retoque .d-recorriendo [data-pliega], #ciclo-retoque .d-recorriendo .cr-botones { opacity: .35; cursor: default; }
#ciclo-retoque figcaption { text-align: left; max-width: 46rem; margin-inline: auto; }
@media print { #ciclo-retoque svg.ancho { display: block !important; } #ciclo-retoque svg.vertical, #ciclo-retoque .cr-botones, #ciclo-retoque .cr-plega, #ciclo-retoque .cr-rotulo :is(.cr-pl-c, .cr-pl-s) { display: none !important; } }
</style>
<svg aria-hidden="true" focusable="false" style="position:absolute;width:0;height:0"><defs><symbol id="cr-navegador" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18"/><path d="M6 6.5h.01M8.6 6.5h.01" stroke-width="2"/></g></symbol><symbol id="cr-terminal" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9.5l3 2.5-3 2.5M12.5 15h4.5"/></g></symbol><symbol id="cr-proxy" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="8" y="4.5" width="8" height="15" rx="1.5"/><path d="M2 8.5h8.5a1.5 1.5 0 0 1 1.5 1.5v4a1.5 1.5 0 0 0 1.5 1.5H21.5M19 13l2.5 2.5L19 18"/></g></symbol><symbol id="cr-equipo" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M8 20h8M12 16v4"/></g></symbol><symbol id="cr-servidor" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="3" width="16" height="8" rx="1.5"/><rect x="4" y="13" width="16" height="8" rx="1.5"/><path d="M7.5 7h.01M7.5 17h.01" stroke-width="2"/><path d="M11 7h6M11 17h6"/></g></symbol><symbol id="cr-almacen" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2.5" width="16" height="19" rx="2"/><circle cx="12" cy="10" r="5"/><circle cx="12" cy="10" r="1"/><path d="M16.5 17.5l-3.6-6.6"/><path d="M7.2 18.5h.01" stroke-width="2"/></g></symbol><symbol id="cr-api" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M7 4H6a2 2 0 0 0-2 2v3.6c0 1.1-.7 2-1.6 2.4.9.4 1.6 1.3 1.6 2.4V18a2 2 0 0 0 2 2h1"/><path d="M17 4h1a2 2 0 0 1 2 2v3.6c0 1.1.7 2 1.6 2.4-.9.4-1.6 1.3-1.6 2.4V18a2 2 0 0 1-2 2h-1"/><path d="M10.3 8V6M13.7 8V6"/><rect x="9" y="8" width="6" height="5" rx="1.2"/><path d="M12 13v4.5"/></g></symbol><symbol id="cr-servicio" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M9.5 10l-2 2 2 2M14.5 10l2 2-2 2M12.8 9.3l-1.6 5.4"/></g></symbol><symbol id="cr-correo" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5l8.5 6 8.5-6"/></g></symbol></defs></svg>
<div class="d-cabecera"><p class="cr-titulo">sf_proxy reparte todo lo que sale del navegador</p>
<ul class="cr-leyenda"><li style="--c:var(--men)"><span><strong>Mensajes</strong>: tu comentario y la respuesta</span></li><li style="--c:var(--mod)"><span><strong>Modificaciones</strong>: del código a la pantalla</span></li><li class="cr-l-fon" style="--c:var(--fon)"><span>Lo demás que pide la aplicación</span></li></ul></div>
<div class="cr-botones"><button type="button" data-todo="plegar">Plegar todo</button><button type="button" data-todo="desplegar">Desplegar todo</button></div>
<div class="cr-lienzo"><svg class="ancho solo-ancho" viewBox="0 0 760 738" role="group" aria-labelledby="cra-t cra-d"><title id="cra-t">sf_proxy recibe todo lo que sale del navegador y lo reparte según el tipo de petición</title><desc id="cra-d">Mensajes: el kit envía el comentario a sf_proxy, que lo pasa al mod y este a Claude; Claude contesta por el mod, sf_proxy guarda el aviso y el kit lo recoge al preguntar. Modificaciones: Claude edita el código del proyecto, Vite lo ve y manda la recarga por el websocket, a través de sf_proxy, hasta la aplicación. Todo lo demás que pide la aplicación pasa por sf_proxy a Vite, y Vite lleva /api a la API.</desc><defs><marker id="cra-men" class="cr-p-men" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" viewBox="0 0 10 10" refX="7.73" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker><marker id="cra-mod" class="cr-p-mod" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" viewBox="0 0 10 10" refX="7.73" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker><marker id="cra-fon" class="cr-p-fon" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" viewBox="0 0 10 10" refX="7.22" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker></defs><path class="cr-marco" d="M12,4H748q8,0 8,8V88q0,8 -8,8H12q-8,0 -8,-8V12q0,-8 8,-8Z"/><path class="cr-marco cr-px-m" d="M12,154H748q8,0 8,8V326q0,8 -8,8H12q-8,0 -8,-8V162q0,-8 8,-8Z"/><path class="cr-marco" d="M348,392H748q8,0 8,8V574q0,8 -8,8H348q-8,0 -8,-8V400q0,-8 8,-8Z"/><path class="cr-marco" d="M12,640H748q8,0 8,8V724q0,8 -8,8H12q-8,0 -8,-8V648q0,-8 8,-8Z"/><path class="cr-fl cr-fon" data-de="app" data-a="proxy" marker-end="url(#cra-fon)" d="M188,84L188,165.5"/><path class="cr-fl cr-fon" data-de="proxy" data-a="resto" marker-end="url(#cra-fon)" d="M188,220L188,257.5"/><path class="cr-fl cr-fon" data-de="resto" data-a="vite" marker-end="url(#cra-fon)" d="M188,322L188,389.5"/><path class="cr-fl cr-fon" data-de="vite" data-a="api" marker-end="url(#cra-fon)" d="M62,472L62,669.5"/><path class="cr-fl cr-men" data-de="kit" data-a="proxy" marker-end="url(#cra-men)" d="M380,84L380,165.5"/><path class="cr-fl cr-men" data-de="proxy" data-a="coment" marker-end="url(#cra-men)" d="M380,220L380,257.5"/><path class="cr-fl cr-men" data-de="coment" data-a="mod" marker-end="url(#cra-men)" d="M380,322L380,421.5"/><path class="cr-fl cr-men" data-de="mod" data-a="claude" marker-end="url(#cra-men)" d="M380,472L380,519.5"/><path class="cr-fl cr-men" data-de="claude" data-a="mod" marker-end="url(#cra-men)" d="M716,522L716,474.5"/><path class="cr-fl cr-men" data-de="mod" data-a="avisos" marker-end="url(#cra-men)" d="M716,424L716,324.5"/><path class="cr-fl cr-men" data-de="avisos" data-a="kit" marker-end="url(#cra-men)" d="M716,260L716,86.5"/><path class="cr-fl cr-men cr-disc" data-de="kit" data-a="proxy" marker-end="url(#cra-men)" d="M572,84L572,165.5"/><path class="cr-fl cr-men cr-disc" data-de="proxy" data-a="avisos" marker-end="url(#cra-men)" d="M572,220L572,257.5"/><path class="cr-fl cr-mod" data-de="claude" data-a="codigo" marker-end="url(#cra-mod)" d="M548,570L548,669.5"/><path class="cr-fl cr-mod" data-de="codigo" data-a="vite" marker-end="url(#cra-mod)" d="M188,672L188,474.5"/><path class="cr-fl cr-mod" data-de="vite" data-a="resto" marker-end="url(#cra-mod)" d="M44,392L44,324.5"/><path class="cr-fl cr-mod" data-de="resto" data-a="app" marker-end="url(#cra-mod)" d="M44,260L44,86.5"/><g data-nodo="app" class=""><rect class="d-caja" x="24" y="36" width="204" height="48" rx="6"/><use class="cr-ico" href="#cr-navegador" x="45" y="48" width="24" height="24"/><text class="cr-nom" x="79.3" y="58.3" text-anchor="start">Aplicación</text><text class="cr-sub" x="79.3" y="72.8" text-anchor="start">cambia sola, sin recargar</text></g><g class="cr-plega" data-pliega="app" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Aplicación"><rect class="cr-toque" x="199.5" y="35.5" width="29" height="29"/><circle class="cr-pl-c" cx="214" cy="50" r="7"/><path class="cr-pl-s" d="M210.5,50h7"/></g><g data-nodo="kit" class=""><rect class="d-caja" x="360" y="36" width="376" height="48" rx="6"/><use class="cr-ico" href="#cr-terminal" x="447" y="48" width="24" height="24"/><text class="cr-nom" x="480.9" y="58.3" text-anchor="start">Kit de comentarios</text><text class="cr-sub" x="480.9" y="72.8" text-anchor="start">donde escribes y ves la respuesta</text></g><g class="cr-plega" data-pliega="kit" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Kit de comentarios"><rect class="cr-toque" x="707.5" y="35.5" width="29" height="29"/><circle class="cr-pl-c" cx="722" cy="50" r="7"/><path class="cr-pl-s" d="M718.5,50h7"/></g><g class="cr-rotulo" data-pliega="nav" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Navegador"><rect class="cr-toque" x="16" y="5" width="276" height="29"/><use class="cr-ico" href="#cr-navegador" x="20" y="13" width="14" height="14"/><text class="cr-rot" x="40" y="24">NAVEGADOR · la pestaña de tu aplicación</text><circle class="cr-pl-c" cx="278" cy="20" r="7"/><path class="cr-pl-s" d="M274.5,20h7"/></g><g data-nodo="proxy" class="cr-barra"><rect class="d-caja" x="72" y="168" width="616" height="52" rx="6"/><use class="cr-ico" href="#cr-proxy" x="166" y="179" width="30" height="30"/><text class="cr-nom" x="206.2" y="192.3" text-anchor="start">sf_proxy</text><text class="cr-sub" x="206.2" y="206.8" text-anchor="start">recibe todo lo que sale del navegador y lo reparte según el tipo de petición</text></g><g class="cr-plega" data-pliega="proxy" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar sf_proxy"><rect class="cr-toque" x="659.5" y="167.5" width="29" height="29"/><circle class="cr-pl-c" cx="674" cy="182" r="7"/><path class="cr-pl-s" d="M670.5,182h7"/></g><g data-nodo="resto" class="cr-c-fon"><rect class="d-caja" x="24" y="260" width="204" height="62" rx="6"/><use class="cr-ico" href="#cr-servidor" x="30" y="279" width="24" height="24"/><text class="cr-nom" x="64.0" y="282.3" text-anchor="start">Lo demás</text><text class="cr-sub cr-dest" x="64.0" y="296.8" text-anchor="start">→ a Vite</text><text class="cr-sub" x="64.0" y="311.3" text-anchor="start">páginas, código, imágenes, /api</text></g><g class="cr-plega" data-pliega="resto" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Lo demás"><rect class="cr-toque" x="199.5" y="259.5" width="29" height="29"/><circle class="cr-pl-c" cx="214" cy="274" r="7"/><path class="cr-pl-s" d="M210.5,274h7"/></g><g data-nodo="coment" class="cr-c-men"><rect class="d-caja" x="278" y="260" width="204" height="62" rx="6"/><use class="cr-ico" href="#cr-correo" x="309" y="279" width="24" height="24"/><text class="cr-nom" x="343.4" y="282.3" text-anchor="start">Comentarios</text><text class="cr-sub cr-dest" x="343.4" y="296.8" text-anchor="start">→ a Claude Code</text><text class="cr-mono" x="343.4" y="311.3" text-anchor="start">POST /api/comentarios</text></g><g class="cr-plega" data-pliega="coment" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Comentarios"><rect class="cr-toque" x="453.5" y="259.5" width="29" height="29"/><circle class="cr-pl-c" cx="468" cy="274" r="7"/><path class="cr-pl-s" d="M464.5,274h7"/></g><g data-nodo="avisos" class="cr-c-men"><rect class="d-caja" x="532" y="260" width="204" height="62" rx="6"/><use class="cr-ico" href="#cr-api" x="556" y="279" width="24" height="24"/><text class="cr-nom" x="589.8" y="282.3" text-anchor="start">Avisos</text><text class="cr-sub cr-dest" x="589.8" y="296.8" text-anchor="start">→ se guardan para el kit</text><text class="cr-mono" x="589.8" y="311.3" text-anchor="start">GET /sf/estado</text></g><g class="cr-plega" data-pliega="avisos" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Avisos"><rect class="cr-toque" x="707.5" y="259.5" width="29" height="29"/><circle class="cr-pl-c" cx="722" cy="274" r="7"/><path class="cr-pl-s" d="M718.5,274h7"/></g><g data-nodo="mod" class=""><rect class="d-caja" x="360" y="424" width="376" height="48" rx="6"/><use class="cr-ico" href="#cr-servicio" x="470" y="436" width="24" height="24"/><text class="cr-nom" x="503.8" y="446.3" text-anchor="start">Mod de la SF</text><text class="cr-sub" x="503.8" y="460.8" text-anchor="start">une sf_proxy con el chat</text></g><g class="cr-plega" data-pliega="mod" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Mod de la SF"><rect class="cr-toque" x="707.5" y="423.5" width="29" height="29"/><circle class="cr-pl-c" cx="722" cy="438" r="7"/><path class="cr-pl-s" d="M718.5,438h7"/></g><g data-nodo="claude" class=""><rect class="d-caja" x="360" y="522" width="376" height="48" rx="6"/><use class="cr-ico" href="#cr-terminal" x="449" y="534" width="24" height="24"/><text class="cr-nom" x="483.4" y="544.3" text-anchor="start">Claude</text><text class="cr-sub" x="483.4" y="558.8" text-anchor="start">lee, cambia el código y contesta</text></g><g class="cr-plega" data-pliega="claude" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Claude"><rect class="cr-toque" x="707.5" y="521.5" width="29" height="29"/><circle class="cr-pl-c" cx="722" cy="536" r="7"/><path class="cr-pl-s" d="M718.5,536h7"/></g><g class="cr-rotulo" data-pliega="cc" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Claude Code"><rect class="cr-toque" x="392" y="393" width="196" height="29"/><use class="cr-ico" href="#cr-equipo" x="396" y="401" width="14" height="14"/><text class="cr-rot" x="416" y="412">CLAUDE CODE · el programa</text><circle class="cr-pl-c" cx="574" cy="408" r="7"/><path class="cr-pl-s" d="M570.5,408h7"/></g><g data-nodo="vite" class=""><rect class="d-caja" x="24" y="392" width="204" height="80" rx="6"/><use class="cr-ico" href="#cr-servidor" x="53" y="420" width="24" height="24"/><text class="cr-nom" x="86.9" y="430.3" text-anchor="start">Vite</text><text class="cr-sub" x="86.9" y="444.8" text-anchor="start">servidor de desarrollo</text></g><g class="cr-plega" data-pliega="vite" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Vite"><rect class="cr-toque" x="199.5" y="391.5" width="29" height="29"/><circle class="cr-pl-c" cx="214" cy="406" r="7"/><path class="cr-pl-s" d="M210.5,406h7"/></g><g data-nodo="api" class=""><rect class="d-caja" x="16" y="672" width="92" height="48" rx="6"/><text class="cr-nom" x="56.0" y="694.3" text-anchor="middle">API</text><text class="cr-sub" x="62.0" y="708.8" text-anchor="middle">el back-end</text></g><g class="cr-plega" data-pliega="api" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar API"><rect class="cr-toque" x="82.5" y="668.5" width="29" height="29"/><circle class="cr-pl-c" cx="97" cy="683" r="7"/><path class="cr-pl-s" d="M93.5,683h7"/></g><g data-nodo="codigo" class=""><rect class="d-caja" x="140" y="672" width="596" height="48" rx="6"/><use class="cr-ico" href="#cr-almacen" x="324" y="684" width="24" height="24"/><text class="cr-nom" x="358.1" y="694.3" text-anchor="start">Código</text><text class="cr-sub" x="358.1" y="708.8" text-anchor="start">el frontal: lo que ves en el navegador</text></g><g class="cr-plega" data-pliega="codigo" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Código"><rect class="cr-toque" x="707.5" y="671.5" width="29" height="29"/><circle class="cr-pl-c" cx="722" cy="686" r="7"/><path class="cr-pl-s" d="M718.5,686h7"/></g><g class="cr-rotulo" data-pliega="proy" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Proyecto"><rect class="cr-toque" x="200" y="641" width="340" height="29"/><use class="cr-ico" href="#cr-almacen" x="204" y="649" width="14" height="14"/><text class="cr-rot" x="224" y="660">PROYECTO · el código de tu aplicación, en el disco</text><circle class="cr-pl-c" cx="526" cy="656" r="7"/><path class="cr-pl-s" d="M522.5,656h7"/></g><g class="cr-et cr-t-fon" data-de="app" data-a="proxy"><text class="cr-tx" x="197" y="120">Pide todo lo demás:</text><text class="cr-tx cr-tx2" x="197" y="132">páginas, código, /api</text></g><g class="cr-et cr-t-fon" data-de="proxy" data-a="resto"><text class="cr-tx" x="197" y="241">si es cualquier otra cosa</text></g><g class="cr-et cr-t-fon" data-de="resto" data-a="vite"><text class="cr-tx" x="197" y="364">Lo pasa tal cual</text></g><g class="cr-et cr-t-fon" data-de="vite" data-a="api"><text class="cr-tx" x="71" y="612">/api</text></g><g class="cr-et cr-t-men" data-de="kit" data-a="proxy"><circle class="cr-num" cx="396" cy="116.8" r="7.5"/><text class="cr-n" x="396" y="120" text-anchor="middle">1</text><text class="cr-tx" x="407" y="120">Envía tu comentario</text><text class="cr-tx cr-tx2" x="407" y="132">con X-SF-Token</text></g><g class="cr-et cr-t-men" data-de="proxy" data-a="coment"><text class="cr-tx" x="389" y="241">si es un comentario</text></g><g class="cr-et cr-t-men" data-de="coment" data-a="mod"><circle class="cr-num" cx="396" cy="354.8" r="7.5"/><text class="cr-n" x="396" y="358" text-anchor="middle">2</text><text class="cr-tx" x="407" y="358">Pasa el comentario</text><text class="cr-tx cr-tx2" x="407" y="370">una línea JSON</text></g><g class="cr-et cr-t-men" data-de="mod" data-a="claude"><circle class="cr-num" cx="396" cy="494.8" r="7.5"/><text class="cr-n" x="396" y="498" text-anchor="middle">3</text><text class="cr-tx" x="407" y="498">Llega al chat</text></g><g class="cr-et cr-t-men" data-de="claude" data-a="mod"><circle class="cr-num" cx="630" cy="488.8" r="7.5"/><text class="cr-n" x="630" y="492" text-anchor="middle">4</text><text class="cr-tx" x="641" y="492">Contesta</text><text class="cr-tx cr-tx2" x="641" y="504">abrir_pagina</text></g><g class="cr-et cr-t-men" data-de="mod" data-a="avisos"><circle class="cr-num" cx="624.5" cy="354.8" r="7.5"/><text class="cr-n" x="624.5" y="358" text-anchor="middle">5</text><text class="cr-tx" x="635.5" y="358">Deja el aviso</text><text class="cr-tx cr-tx2" x="635.5" y="370">HTTP /_mod/</text></g><g class="cr-et cr-t-men" data-de="kit" data-a="proxy"><circle class="cr-num" cx="588" cy="116.8" r="7.5"/><text class="cr-n" x="588" y="120" text-anchor="middle">6</text><text class="cr-tx" x="599" y="120">Pregunta cada 3 s</text><text class="cr-tx cr-tx2" x="599" y="132">y recoge el aviso</text></g><g class="cr-et cr-t-men" data-de="proxy" data-a="avisos"><text class="cr-tx" x="581" y="241">si pregunta por avisos</text></g><g class="cr-et cr-t-mod" data-de="claude" data-a="codigo"><circle class="cr-num" cx="564" cy="608.8" r="7.5"/><text class="cr-n" x="564" y="612" text-anchor="middle">A</text><text class="cr-tx" x="575" y="612">Edita el código</text></g><g class="cr-et cr-t-mod" data-de="codigo" data-a="vite"><circle class="cr-num" cx="204" cy="602.8" r="7.5"/><text class="cr-n" x="204" y="606" text-anchor="middle">B</text><text class="cr-tx" x="215" y="606">Vite lo vigila</text><text class="cr-tx cr-tx2" x="215" y="618">y ve el cambio</text></g><g class="cr-et cr-t-mod" data-de="vite" data-a="resto"><circle class="cr-num" cx="60" cy="354.8" r="7.5"/><text class="cr-n" x="60" y="358" text-anchor="middle">C</text><text class="cr-tx" x="71" y="358">Manda la recarga</text><text class="cr-tx cr-tx2" x="71" y="370">por websocket</text></g><g class="cr-et cr-t-mod" data-de="resto" data-a="app"><circle class="cr-num" cx="60" cy="116.8" r="7.5"/><text class="cr-n" x="60" y="120" text-anchor="middle">D</text><text class="cr-tx" x="71" y="120">La pantalla</text><text class="cr-tx cr-tx2" x="71" y="132">cambia sola</text></g></svg>
<svg class="vertical solo-estrecho" viewBox="0 0 400 748" role="group" aria-labelledby="crb-t crb-d"><title id="crb-t">sf_proxy recibe todo lo que sale del navegador y lo reparte según el tipo de petición</title><desc id="crb-d">Mensajes: el kit envía el comentario a sf_proxy, que lo pasa al mod y este a Claude; Claude contesta por el mod, sf_proxy guarda el aviso y el kit lo recoge al preguntar. Modificaciones: Claude edita el código del proyecto, Vite lo ve y manda la recarga por el websocket, a través de sf_proxy, hasta la aplicación. Todo lo demás que pide la aplicación pasa por sf_proxy a Vite, y Vite lleva /api a la API.</desc><defs><marker id="crb-men" class="cr-p-men" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" viewBox="0 0 10 10" refX="7.73" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker><marker id="crb-mod" class="cr-p-mod" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" viewBox="0 0 10 10" refX="7.73" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker><marker id="crb-fon" class="cr-p-fon" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" viewBox="0 0 10 10" refX="7.22" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker></defs><path class="cr-marco" d="M10,4H390q8,0 8,8V88q0,8 -8,8H10q-8,0 -8,-8V12q0,-8 8,-8Z"/><path class="cr-marco cr-px-m" d="M10,154H390q8,0 8,8V336q0,8 -8,8H10q-8,0 -8,-8V162q0,-8 8,-8Z"/><path class="cr-marco" d="M154,402H390q8,0 8,8V584q0,8 -8,8H154q-8,0 -8,-8V410q0,-8 8,-8Z"/><path class="cr-marco" d="M10,650H390q8,0 8,8V734q0,8 -8,8H10q-8,0 -8,-8V658q0,-8 8,-8Z"/><path class="cr-fl cr-fon" data-de="app" data-a="proxy" marker-end="url(#crb-fon)" d="M114,84L114,165.5"/><path class="cr-fl cr-fon" data-de="proxy" data-a="resto" marker-end="url(#crb-fon)" d="M114,230L114,267.5"/><path class="cr-fl cr-fon" data-de="resto" data-a="vite" marker-end="url(#crb-fon)" d="M114,332L114,399.5"/><path class="cr-fl cr-fon" data-de="vite" data-a="api" marker-end="url(#crb-fon)" d="M28,482L28,679.5"/><path class="cr-fl cr-men" data-de="kit" data-a="proxy" marker-end="url(#crb-men)" d="M180,84L180,165.5"/><path class="cr-fl cr-men" data-de="proxy" data-a="coment" marker-end="url(#crb-men)" d="M180,230L180,267.5"/><path class="cr-fl cr-men" data-de="coment" data-a="mod" marker-end="url(#crb-men)" d="M180,332L180,431.5"/><path class="cr-fl cr-men" data-de="mod" data-a="claude" marker-end="url(#crb-men)" d="M180,482L180,529.5"/><path class="cr-fl cr-men" data-de="claude" data-a="mod" marker-end="url(#crb-men)" d="M380,532L380,484.5"/><path class="cr-fl cr-men" data-de="mod" data-a="avisos" marker-end="url(#crb-men)" d="M380,434L380,334.5"/><path class="cr-fl cr-men" data-de="avisos" data-a="kit" marker-end="url(#crb-men)" d="M380,270L380,86.5"/><path class="cr-fl cr-men cr-disc" data-de="kit" data-a="proxy" marker-end="url(#crb-men)" d="M286,84L286,165.5"/><path class="cr-fl cr-men cr-disc" data-de="proxy" data-a="avisos" marker-end="url(#crb-men)" d="M286,230L286,267.5"/><path class="cr-fl cr-mod" data-de="claude" data-a="codigo" marker-end="url(#crb-mod)" d="M276,580L276,679.5"/><path class="cr-fl cr-mod" data-de="codigo" data-a="vite" marker-end="url(#crb-mod)" d="M114,682L114,484.5"/><path class="cr-fl cr-mod" data-de="vite" data-a="resto" marker-end="url(#crb-mod)" d="M20,402L20,334.5"/><path class="cr-fl cr-mod" data-de="resto" data-a="app" marker-end="url(#crb-mod)" d="M20,270L20,86.5"/><g data-nodo="app" class=""><rect class="d-caja" x="8" y="36" width="118" height="48" rx="6"/><text class="cr-nom" x="61.0" y="58.3" text-anchor="middle">Aplicación</text><text class="cr-sub" x="67.0" y="72.8" text-anchor="middle">cambia sola</text></g><g class="cr-plega" data-pliega="app" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Aplicación"><rect class="cr-toque" x="100.5" y="32.5" width="29" height="29"/><circle class="cr-pl-c" cx="115" cy="47" r="7"/><path class="cr-pl-s" d="M111.5,47h7"/></g><g data-nodo="kit" class=""><rect class="d-caja" x="160" y="36" width="232" height="48" rx="6"/><use class="cr-ico" href="#cr-terminal" x="192" y="48" width="24" height="24"/><text class="cr-nom" x="225.5" y="58.3" text-anchor="start">Kit de comentarios</text><text class="cr-sub" x="225.5" y="72.8" text-anchor="start">donde escribes</text></g><g class="cr-plega" data-pliega="kit" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Kit de comentarios"><rect class="cr-toque" x="363.5" y="35.5" width="29" height="29"/><circle class="cr-pl-c" cx="378" cy="50" r="7"/><path class="cr-pl-s" d="M374.5,50h7"/></g><g class="cr-rotulo" data-pliega="nav" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Navegador"><rect class="cr-toque" x="8" y="5" width="179" height="29"/><use class="cr-ico" href="#cr-navegador" x="12" y="13" width="14" height="14"/><text class="cr-rot" x="32" y="24">NAVEGADOR · tu pestaña</text><circle class="cr-pl-c" cx="173" cy="20" r="7"/><path class="cr-pl-s" d="M169.5,20h7"/></g><g data-nodo="proxy" class="cr-barra"><rect class="d-caja" x="34" y="168" width="332" height="62" rx="6"/><use class="cr-ico" href="#cr-proxy" x="86" y="187" width="24" height="24"/><text class="cr-nom" x="120.1" y="190.3" text-anchor="start">sf_proxy</text><text class="cr-sub" x="120.1" y="204.8" text-anchor="start">recibe todo lo que sale del navegador</text><text class="cr-sub" x="120.1" y="219.3" text-anchor="start">y lo reparte según el tipo de petición</text></g><g class="cr-plega" data-pliega="proxy" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar sf_proxy"><rect class="cr-toque" x="337.5" y="167.5" width="29" height="29"/><circle class="cr-pl-c" cx="352" cy="182" r="7"/><path class="cr-pl-s" d="M348.5,182h7"/></g><g data-nodo="resto" class="cr-c-fon"><rect class="d-caja" x="8" y="270" width="118" height="62" rx="6"/><text class="cr-nom" x="61.0" y="292.3" text-anchor="middle">Lo demás</text><text class="cr-sub cr-dest" x="67.0" y="306.8" text-anchor="middle">→ a Vite</text><text class="cr-sub" x="67.0" y="321.3" text-anchor="middle">páginas, /api…</text></g><g class="cr-plega" data-pliega="resto" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Lo demás"><rect class="cr-toque" x="100.5" y="266.5" width="29" height="29"/><circle class="cr-pl-c" cx="115" cy="281" r="7"/><path class="cr-pl-s" d="M111.5,281h7"/></g><g data-nodo="coment" class="cr-c-men"><rect class="d-caja" x="141" y="270" width="118" height="62" rx="6"/><text class="cr-nom" x="194.0" y="292.3" text-anchor="middle">Comentarios</text><text class="cr-sub cr-dest" x="200.0" y="306.8" text-anchor="middle">→ a Claude Code</text><text class="cr-sub" x="200.0" y="321.3" text-anchor="middle">lo que escribes</text></g><g class="cr-plega" data-pliega="coment" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Comentarios"><rect class="cr-toque" x="233.5" y="266.5" width="29" height="29"/><circle class="cr-pl-c" cx="248" cy="281" r="7"/><path class="cr-pl-s" d="M244.5,281h7"/></g><g data-nodo="avisos" class="cr-c-men"><rect class="d-caja" x="274" y="270" width="118" height="62" rx="6"/><text class="cr-nom" x="327.0" y="292.3" text-anchor="middle">Avisos</text><text class="cr-sub cr-dest" x="333.0" y="306.8" text-anchor="middle">→ esperan al kit</text><text class="cr-sub" x="333.0" y="321.3" text-anchor="middle">lo que contesta</text></g><g class="cr-plega" data-pliega="avisos" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Avisos"><rect class="cr-toque" x="366.5" y="266.5" width="29" height="29"/><circle class="cr-pl-c" cx="381" cy="281" r="7"/><path class="cr-pl-s" d="M377.5,281h7"/></g><g data-nodo="mod" class=""><rect class="d-caja" x="160" y="434" width="232" height="48" rx="6"/><use class="cr-ico" href="#cr-servicio" x="198" y="446" width="24" height="24"/><text class="cr-nom" x="231.8" y="456.3" text-anchor="start">Mod de la SF</text><text class="cr-sub" x="231.8" y="470.8" text-anchor="start">une sf_proxy con el chat</text></g><g class="cr-plega" data-pliega="mod" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Mod de la SF"><rect class="cr-toque" x="363.5" y="433.5" width="29" height="29"/><circle class="cr-pl-c" cx="378" cy="448" r="7"/><path class="cr-pl-s" d="M374.5,448h7"/></g><g data-nodo="claude" class=""><rect class="d-caja" x="160" y="532" width="232" height="48" rx="6"/><use class="cr-ico" href="#cr-terminal" x="190" y="544" width="24" height="24"/><text class="cr-nom" x="224.2" y="554.3" text-anchor="start">Claude</text><text class="cr-sub" x="224.2" y="568.8" text-anchor="start">cambia el código y contesta</text></g><g class="cr-plega" data-pliega="claude" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Claude"><rect class="cr-toque" x="363.5" y="531.5" width="29" height="29"/><circle class="cr-pl-c" cx="378" cy="546" r="7"/><path class="cr-pl-s" d="M374.5,546h7"/></g><g class="cr-rotulo" data-pliega="cc" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Claude Code"><rect class="cr-toque" x="192" y="403" width="115" height="29"/><use class="cr-ico" href="#cr-equipo" x="196" y="411" width="14" height="14"/><text class="cr-rot" x="216" y="422">CLAUDE CODE</text><circle class="cr-pl-c" cx="293" cy="418" r="7"/><path class="cr-pl-s" d="M289.5,418h7"/></g><g data-nodo="vite" class=""><rect class="d-caja" x="8" y="402" width="118" height="80" rx="6"/><text class="cr-nom" x="61.0" y="440.3" text-anchor="middle">Vite</text><text class="cr-sub" x="67.0" y="454.8" text-anchor="middle">servidor</text></g><g class="cr-plega" data-pliega="vite" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Vite"><rect class="cr-toque" x="100.5" y="398.5" width="29" height="29"/><circle class="cr-pl-c" cx="115" cy="413" r="7"/><path class="cr-pl-s" d="M111.5,413h7"/></g><g data-nodo="api" class=""><rect class="d-caja" x="8" y="682" width="60" height="48" rx="6"/><text class="cr-nom" x="30.0" y="711.3" text-anchor="middle">API</text></g><g class="cr-plega" data-pliega="api" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar API"><rect class="cr-toque" x="42.5" y="678.5" width="29" height="29"/><circle class="cr-pl-c" cx="57" cy="693" r="7"/><path class="cr-pl-s" d="M53.5,693h7"/></g><g data-nodo="codigo" class=""><rect class="d-caja" x="80" y="682" width="312" height="48" rx="6"/><use class="cr-ico" href="#cr-almacen" x="148" y="694" width="24" height="24"/><text class="cr-nom" x="181.6" y="704.3" text-anchor="start">Código</text><text class="cr-sub" x="181.6" y="718.8" text-anchor="start">de tu aplicación: el frontal</text></g><g class="cr-plega" data-pliega="codigo" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Código"><rect class="cr-toque" x="363.5" y="681.5" width="29" height="29"/><circle class="cr-pl-c" cx="378" cy="696" r="7"/><path class="cr-pl-s" d="M374.5,696h7"/></g><g class="cr-rotulo" data-pliega="proy" tabindex="0" role="button" aria-expanded="true" aria-label="Plegar Proyecto"><rect class="cr-toque" x="120" y="651" width="150" height="29"/><use class="cr-ico" href="#cr-almacen" x="124" y="659" width="14" height="14"/><text class="cr-rot" x="144" y="670">PROYECTO · código</text><circle class="cr-pl-c" cx="256" cy="666" r="7"/><path class="cr-pl-s" d="M252.5,666h7"/></g><g class="cr-et cr-t-fon" data-de="app" data-a="proxy"><text class="cr-tx" x="123" y="126">El resto</text></g><g class="cr-et cr-t-fon" data-de="proxy" data-a="resto"><text class="cr-tx" x="123" y="251">el resto</text></g><g class="cr-et cr-t-fon" data-de="resto" data-a="vite"><text class="cr-tx" x="123" y="374">El resto</text></g><g class="cr-et cr-t-fon" data-de="vite" data-a="api"><text class="cr-tx" x="37" y="622">/api</text></g><g class="cr-et cr-t-men" data-de="kit" data-a="proxy"><circle class="cr-num" cx="196" cy="122.8" r="7.5"/><text class="cr-n" x="196" y="126" text-anchor="middle">1</text><text class="cr-tx" x="207" y="126">Comentario</text></g><g class="cr-et cr-t-men" data-de="proxy" data-a="coment"><text class="cr-tx" x="189" y="251">comentario</text></g><g class="cr-et cr-t-men" data-de="coment" data-a="mod"><circle class="cr-num" cx="196" cy="370.8" r="7.5"/><text class="cr-n" x="196" y="374" text-anchor="middle">2</text><text class="cr-tx" x="207" y="374">Comentario</text></g><g class="cr-et cr-t-men" data-de="mod" data-a="claude"><circle class="cr-num" cx="196" cy="504.8" r="7.5"/><text class="cr-n" x="196" y="508" text-anchor="middle">3</text><text class="cr-tx" x="207" y="508">Al chat</text></g><g class="cr-et cr-t-men" data-de="claude" data-a="mod"><circle class="cr-num" cx="316" cy="504.8" r="7.5"/><text class="cr-n" x="316" y="508" text-anchor="middle">4</text><text class="cr-tx" x="327" y="508">Contesta</text></g><g class="cr-et cr-t-men" data-de="mod" data-a="avisos"><circle class="cr-num" cx="332.5" cy="370.8" r="7.5"/><text class="cr-n" x="332.5" y="374" text-anchor="middle">5</text><text class="cr-tx" x="343.5" y="374">Aviso</text></g><g class="cr-et cr-t-men" data-de="kit" data-a="proxy"><circle class="cr-num" cx="302" cy="122.8" r="7.5"/><text class="cr-n" x="302" y="126" text-anchor="middle">6</text><text class="cr-tx" x="313" y="126">¿Avisos?</text></g><g class="cr-et cr-t-men" data-de="proxy" data-a="avisos"><text class="cr-tx" x="295" y="251">¿avisos?</text></g><g class="cr-et cr-t-mod" data-de="claude" data-a="codigo"><circle class="cr-num" cx="292" cy="618.8" r="7.5"/><text class="cr-n" x="292" y="622" text-anchor="middle">A</text><text class="cr-tx" x="303" y="622">Edita</text></g><g class="cr-et cr-t-mod" data-de="codigo" data-a="vite"><circle class="cr-num" cx="130" cy="618.8" r="7.5"/><text class="cr-n" x="130" y="622" text-anchor="middle">B</text><text class="cr-tx" x="141" y="622">Vite lo ve</text></g><g class="cr-et cr-t-mod" data-de="vite" data-a="resto"><circle class="cr-num" cx="36" cy="370.8" r="7.5"/><text class="cr-n" x="36" y="374" text-anchor="middle">C</text><text class="cr-tx" x="47" y="374">Recarga</text></g><g class="cr-et cr-t-mod" data-de="resto" data-a="app"><circle class="cr-num" cx="36" cy="122.8" r="7.5"/><text class="cr-n" x="36" y="126" text-anchor="middle">D</text><text class="cr-tx" x="47" y="126">Cambia</text></g></svg></div>
<figcaption>Comentas la aplicación y la ves cambiar sin hacer nada. Pulsa una pieza para ver qué hace, su «−» o el nombre de una carpeta para plegarla, o recorre los dos caminos paso a paso.</figcaption>
<div class="d-fichas" hidden><div data-ficha="app" data-nombre="Aplicación"><p>Tu frontal React, servido por Vite a través de sf_proxy. No habla con el kit por red: comparten pestaña, pero van por separado. Cuando llega la recarga en caliente, cambia el componente sin recargar la página ni perder el estado.</p></div><div data-ficha="kit" data-nombre="Kit de comentarios"><p>El programa que sf_proxy mete en la página. Solo lee la página y solo habla con sf_proxy: le envía el comentario y le pregunta por los avisos cada 3 s (10 s con la pestaña oculta).</p></div><div data-ficha="proxy" data-nombre="sf_proxy"><p>Proceso propio, delante del servidor de desarrollo. Todo lo que sale del navegador entra por él y sale por uno de tres caminos, según la petición. Nunca empieza una comunicación hacia el kit.</p></div><div data-ficha="resto" data-nombre="Lo demás"><p>Páginas, código, imágenes, llamadas a <code>/api</code> sin la cabecera del kit y el websocket de la recarga. sf_proxy lo pasa a Vite; el websocket lo copia en los dos sentidos, sin leerlo.</p></div><div data-ficha="coment" data-nombre="Comentarios"><p>Las peticiones <code>POST /api/comentarios</code> con la cabecera <code>X-SF-Token</code>, que es lo que las distingue de las de la aplicación. sf_proxy las pasa al mod con una línea JSON por su salida.</p></div><div data-ficha="avisos" data-nombre="Avisos"><p>Lo que contesta Claude. El mod lo deja en sf_proxy (<code>/_mod/</code>) y sf_proxy lo guarda hasta que el kit lo pregunta con <code>GET /sf/estado</code>.</p></div><div data-ficha="vite" data-nombre="Vite"><p>El servidor de desarrollo del frontal. Sirve lo que pide la aplicación, lleva <code>/api</code> a la API y vigila el código: cuando cambia, manda la recarga en caliente por el websocket.</p></div><div data-ficha="mod" data-nombre="Mod de la SF"><p>La parte de la SF dentro de Claude Code. Arranca sf_proxy, lee sus líneas JSON, pone el comentario en el chat y le deja los avisos.</p></div><div data-ficha="claude" data-nombre="Claude"><p>Recibe el comentario en el chat, cambia el código y contesta con la herramienta <code>abrir_pagina</code>.</p></div><div data-ficha="api" data-nombre="API"><p>El back-end de la aplicación, que no cambia. Recibe de Vite las llamadas a <code>/api</code>.</p></div><div data-ficha="codigo" data-nombre="Código"><p>El código del frontal, en el disco: la parte de la aplicación que ves en el navegador. Claude lo edita y Vite lo vigila.</p></div></div>
<div class="d-pasos" hidden><div data-paso-de="kit" data-paso-a="proxy">Mensajes, 1: escribes el comentario y el kit lo envía a sf_proxy.</div><div data-paso-de="proxy" data-paso-a="coment">El reparto: por su tipo de petición, sf_proxy sabe que es un comentario y no algo de la aplicación.</div><div data-paso-de="coment" data-paso-a="mod">Mensajes, 2: sf_proxy lo pasa al mod con una línea JSON.</div><div data-paso-de="mod" data-paso-a="claude">Mensajes, 3: el comentario llega al chat de Claude.</div><div data-paso-de="claude" data-paso-a="codigo">Modificaciones, A: Claude edita el código del frontal.</div><div data-paso-de="codigo" data-paso-a="vite">Modificaciones, B: Vite vigila el código y ve el cambio.</div><div data-paso-de="vite" data-paso-a="resto">Modificaciones, C: Vite manda la recarga por el websocket, que pasa por sf_proxy.</div><div data-paso-de="resto" data-paso-a="app">Modificaciones, D: la aplicación cambia sola, sin recargar la página.</div><div data-paso-de="claude" data-paso-a="mod">Mensajes, 4: Claude contesta con abrir_pagina.</div><div data-paso-de="mod" data-paso-a="avisos">Mensajes, 5: el mod deja el aviso en sf_proxy, que lo guarda.</div><div data-paso-de="avisos" data-paso-a="kit">Mensajes, 6: el kit pregunta cada 3 s y, si hay aviso, lo recoge y lo enseña.</div></div>
<script>
(function (raizJs) {
  "use strict";
  // Las piezas y las flechas de la figura. Cada flecha baja o sube por su carril (G, R, C, P, V, I, A), siempre vertical.
  var DENTRO = { app: "nav", kit: "nav", resto: "proxy", coment: "proxy", avisos: "proxy", mod: "cc", claude: "cc", api: "proy", codigo: "proy" };
  var PLEGABLES = ["nav", "proxy", "cc", "proy", "app", "kit", "resto", "coment", "avisos", "vite", "mod", "claude", "api", "codigo"];
  var NOMBRE = { nav: "Navegador", proxy: "sf_proxy", cc: "Claude Code", proy: "Proyecto", app: "Aplicación", kit: "Kit de comentarios", resto: "Lo demás",
    coment: "Comentarios", avisos: "Avisos", vite: "Vite", mod: "Mod de la SF", claude: "Claude", api: "API", codigo: "Código" };
  var ICONO = { nav: "navegador", proxy: "proxy", cc: "equipo", proy: "almacen", app: "navegador", kit: "terminal", resto: "servidor", coment: "correo",
    avisos: "api", vite: "servidor", mod: "servicio", claude: "terminal", api: "api", codigo: "almacen" };
  // id, arriba, abajo, sentido, flujo, carril, banda, [discontinua]
  var FLECHAS = [
    ["f1", "app", "proxy", 1, "fon", "R", 1], ["f2", "proxy", "resto", 1, "fon", "R", "b"], ["f3", "resto", "vite", 1, "fon", "R", 2], ["f4", "vite", "api", 1, "fon", "I", 3],
    ["m1", "kit", "proxy", 1, "men", "C", 1], ["m1b", "proxy", "coment", 1, "men", "C", "b"], ["m2", "coment", "mod", 1, "men", "C", 2], ["m3", "mod", "claude", 1, "men", "C", "c"],
    ["m4", "mod", "claude", 0, "men", "V", "c"], ["m5", "avisos", "mod", 0, "men", "V", 2], ["m6", "kit", "avisos", 0, "men", "V", 1],
    ["q1", "kit", "proxy", 1, "men", "P", 1, 1], ["q2", "proxy", "avisos", 1, "men", "P", "b", 1],
    ["A", "claude", "codigo", 1, "mod", "A", 3], ["B", "vite", "codigo", 0, "mod", "R", 3], ["C", "resto", "vite", 0, "mod", "G", 2], ["D", "app", "resto", 0, "mod", "G", 1]];
  var ANCHO = { p: "cra", W: 760, clase: "ancho solo-ancho", max: 836, IC: 44,
    L: { G: 44, R: 188, C: 380, P: 572, V: 716, I: 62, A: 548 }, LC: { G: 240, R: 366, C: 394, V: 520 }, marco: [4, 756], cc: [340, 756],
    caja: { app: [24, 228], kit: [360, 736], barra: [72, 688], resto: [24, 228], coment: [278, 482], avisos: [532, 736], vite: [24, 228], mod: [360, 736], claude: [360, 736], api: [16, 108], codigo: [140, 736] },
    eje: { nav: 380, proxy: 380, cc: 548, proy: 380, app: 116, kit: 572, resto: 116, coment: 380, avisos: 644, vite: 116, mod: 548, claude: 548, api: 62, codigo: 368 },
    sub: { app: ["cambia sola, sin recargar"], kit: ["donde escribes y ves la respuesta"], barra: ["recibe todo lo que sale del navegador y lo reparte según el tipo de petición"],
      resto: ["→ a Vite", "páginas, código, imágenes, /api"], coment: ["→ a Claude Code", "POST /api/comentarios"], avisos: ["→ se guardan para el kit", "GET /sf/estado"],
      vite: ["servidor de desarrollo"], mod: ["une sf_proxy con el chat"], claude: ["lee, cambia el código y contesta"], api: ["el back-end"], codigo: ["el frontal: lo que ves en el navegador"], proxy: ["reparte según el tipo de petición"] },
    rot: { nav: ["NAVEGADOR", "la pestaña de tu aplicación", 20], cc: ["CLAUDE CODE", "el programa", 396], proy: ["PROYECTO", "el código de tu aplicación, en el disco", 204] },
    et: { D: ["D", "r", "La pantalla", "cambia sola"], f1: ["", "r", "Pide todo lo demás:", "páginas, código, /api"], m1: ["1", "r", "Envía tu comentario", "con X-SF-Token"], q1: ["6", "r", "Pregunta cada 3 s", "y recoge el aviso"],
      f2: ["", "r", "si es cualquier otra cosa"], m1b: ["", "r", "si es un comentario"], q2: ["", "r", "si pregunta por avisos"], f3: ["", "r", "Lo pasa tal cual"], C: ["C", "r", "Manda la recarga", "por websocket"],
      m2: ["2", "r", "Pasa el comentario", "una línea JSON"], m5: ["5", "l", "Deja el aviso", "HTTP /_mod/"], m3: ["3", "r", "Llega al chat"], m4: ["4", "l", "Contesta", "abrir_pagina"],
      A: ["A", "r", "Edita el código"], B: ["B", "r", "Vite lo vigila", "y ve el cambio"], f4: ["", "r", "/api"],
      junta: ["1", "r", "Envía tu comentario", "y pregunta por avisos"], vuelta: ["6", "l", "Recoge el aviso"], juntaC: ["1", "r", "Tu comentario", "y preguntas"], restoC: ["", "l", "Pide lo demás"],
      f3p: ["", "r", "si es otra cosa:", "páginas, código, /api"], m2p: ["2", "r", "si es un comentario:", "una línea JSON"], m5p: ["5", "l", "Deja el aviso", "y él lo guarda"] } };
  var ESTRECHO = { p: "crb", W: 400, clase: "vertical solo-estrecho", max: 440, IC: 40,
    L: { G: 20, R: 114, C: 180, P: 286, V: 380, I: 28, A: 276 }, LC: { G: 104, R: 186, C: 214, V: 316 }, marco: [2, 398], cc: [146, 398],
    caja: { app: [8, 126], kit: [160, 392], barra: [34, 366], resto: [8, 126], coment: [141, 259], avisos: [274, 392], vite: [8, 126], mod: [160, 392], claude: [160, 392], api: [8, 68], codigo: [80, 392] },
    eje: { nav: 200, proxy: 200, cc: 276, proy: 200, app: 67, kit: 286, resto: 67, coment: 180, avisos: 333, vite: 67, mod: 276, claude: 276, api: 32, codigo: 195 },
    sub: { app: ["cambia sola"], kit: ["donde escribes"], barra: ["recibe todo lo que sale del navegador", "y lo reparte según el tipo de petición"], resto: ["→ a Vite", "páginas, /api…"], coment: ["→ a Claude Code", "lo que escribes"],
      avisos: ["→ esperan al kit", "lo que contesta"], vite: ["servidor"], mod: ["une sf_proxy con el chat"], claude: ["cambia el código y contesta"], api: [], codigo: ["de tu aplicación: el frontal"], proxy: ["reparte según", "el tipo de petición"] },
    rot: { nav: ["NAVEGADOR", "tu pestaña", 12], cc: ["CLAUDE CODE", "", 196], proy: ["PROYECTO", "código", 124] },
    et: { D: ["D", "r", "Cambia"], f1: ["", "r", "El resto"], m1: ["1", "r", "Comentario"], q1: ["6", "r", "¿Avisos?"], f2: ["", "r", "el resto"], m1b: ["", "r", "comentario"], q2: ["", "r", "¿avisos?"], f3: ["", "r", "El resto"],
      C: ["C", "r", "Recarga"], m2: ["2", "r", "Comentario"], m5: ["5", "l", "Aviso"], m3: ["3", "r", "Al chat"], m4: ["4", "l", "Contesta"], A: ["A", "r", "Edita"], B: ["B", "r", "Vite lo ve"], f4: ["", "r", "/api"],
      junta: ["1", "r", "Comentario", "y pregunta"], vuelta: ["6", "l", "Aviso"], juntaC: ["1", "r", "Comentario", "y pregunta"], restoC: ["", "l", "El resto"], f3p: ["", "r", "El resto"], m2p: ["2", "r", "Comentario"], m5p: ["5", "l", "Aviso"] } };
  var T = "sf_proxy recibe todo lo que sale del navegador y lo reparte según el tipo de petición";
  var DES = "Mensajes: el kit envía el comentario a sf_proxy, que lo pasa al mod y este a Claude; Claude contesta por el mod, sf_proxy guarda el aviso y el kit lo recoge al preguntar. Modificaciones: Claude edita el código del proyecto, Vite lo ve y manda la recarga por el websocket, a través de sf_proxy, hasta la aplicación. Todo lo demás que pide la aplicación pasa por sf_proxy a Vite, y Vite lleva /api a la API.";
  var H = 48, HC = 62, PAD = 12, CAB = 32, BANDA = 58;
  function dibuja(k, pl) {
    var o = { m: [], f: [], c: [], e: [] }, g = {}, ban = {}, IC = k.IC, ancho = k.W > 500;
    var es = function (id) { return pl.indexOf(id) >= 0; };
    var rep = function (id) { return DENTRO[id] && es(DENTRO[id]) ? DENTRO[id] : id; };
    var wN = function (t) { return t.length * 7.5; };
    function boton(id, cx, cy, mas) {   // el circulito de plegar, el del motor; el de lo plegado va dentro de su pieza
      var s = '<circle class="cr-pl-c" cx="' + cx + '" cy="' + cy + '" r="7"/><path class="cr-pl-s" d="M' + (cx - 3.5) + ',' + cy + 'h7' + (mas ? 'M' + cx + ',' + (cy - 3.5) + 'v7' : '') + '"/>';
      return mas ? s : '<g class="cr-plega" ' + control(id, false) + '><rect class="cr-toque" x="' + (cx - 14.5) + '" y="' + (cy - 14.5) + '" width="29" height="29"/>' + s + "</g>";
    }
    function control(id, plegada) { var t = (plegada ? "Desplegar " : "Plegar ") + NOMBRE[id]; return 'data-pliega="' + id + '" tabindex="0" role="button" aria-expanded="' + !plegada + '" aria-label="' + t + '"'; }
    function usa(ic, x, y, w) { return '<use class="cr-ico" href="#cr-' + ic + '" x="' + x + '" y="' + y + '" width="' + w + '" height="' + w + '"/>'; }
    function chip(id, y) {
      var cx = k.eje[id], sub = id === "proxy" ? k.sub.proxy : [], ic = id === "proxy" ? IC + 8 : IC, x0 = cx - ic / 2, ny = y + ic + 14, bot = ny + 4 + sub.length * 13;
      var nw = Math.max(wN(NOMBRE[id]), sub.reduce(function (m, s) { return Math.max(m, s.length * 5.1); }, 0)) / 2;
      var r = function (a, b, c, d) { return "M" + a + "," + b + "H" + c + "V" + d + "H" + a + "Z"; };
      g[id] = { chip: 1, cx: cx, ic: ic, top: y, bot: bot, nw: nw, lados: { i: [], d: [] } };
      o.c.push('<g data-nodo="' + id + '" class="cr-plegado' + (id === "proxy" ? " cr-px" : "") + '" ' + control(id, true) + '><path class="d-caja d-toque" d="' + r(x0, y, x0 + ic, y + ic + 2) + r(cx - nw, y + ic + 2, cx + nw, bot) + '"/>' +
        (id === "proxy" ? '<rect class="cr-px-f" x="' + x0 + '" y="' + y + '" width="' + ic + '" height="' + ic + '" rx="8"/>' + usa(ICONO[id], x0 + 8, y + 8, ic - 16) : usa(ICONO[id], x0, y, ic)) +
        boton(id, cx + ic / 2 + 6, y - 1, true) + '<text class="cr-nom" x="' + cx + '" y="' + ny + '" text-anchor="middle">' + NOMBRE[id] + "</text>" +
        sub.map(function (s, i) { return '<text class="cr-sub" x="' + cx + '" y="' + (ny + 13 * (i + 1)) + '" text-anchor="middle">' + s + "</text>"; }).join("") + "</g>");
      return bot;
    }
    function caja(id, y, h, clave) {
      var c = k.caja[clave || id], x = c[0], w = c[1] - x, sub = k.sub[clave || id], n = NOMBRE[id], barra = clave === "barra";
      g[id] = { x: x, x2: c[1], top: y, bot: y + h };
      var conIc = w >= 190, ti = barra && ancho ? 30 : 24, an = Math.max(wN(n), sub.reduce(function (m, s) { return Math.max(m, s.length * 5.1); }, 0));
      var dx = conIc ? 0 : w < 70 ? 0 : -6, xt = conIc ? x + (w - an - ti - 10) / 2 + ti + 10 : x + w / 2 + dx, a = conIc ? "start" : "middle";
      if (w < 70) xt = x + w / 2 - 8;
      var yt = y + (h - 10.5 - 14 * sub.length) / 2 + 10.5;
      var mono = /^(POST|GET) /;
      o.c.push('<g data-nodo="' + id + '" class="' + (barra ? "cr-barra" : { coment: "cr-c-men", avisos: "cr-c-men", resto: "cr-c-fon" }[id] || "") + '"><rect class="d-caja" x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="6"/>' +
        (conIc ? usa(ICONO[id], Math.round(xt - ti - 10), y + h / 2 - ti / 2, ti) : "") + '<text class="cr-nom" x="' + xt.toFixed(1) + '" y="' + yt.toFixed(1) + '" text-anchor="' + a + '">' + n + "</text>" +
        sub.map(function (s, i) { return '<text class="' + (mono.test(s) ? "cr-mono" : "cr-sub" + (s[0] === "→" ? " cr-dest" : "")) + '" x="' + (xt - (a === "middle" ? dx : 0)).toFixed(1) + '" y="' + (yt + 14.5 * (i + 1)).toFixed(1) + '" text-anchor="' + a + '">' + s + "</text>"; }).join("") + "</g>" +
        boton(id, c[1] - (conIc ? 14 : 11), y + (conIc ? 14 : 11), false));
      return y + h;
    }
    function fila(ids, y, h) {   // una fila de piezas, unas en caja y otras en su icono, centradas entre sí
      var alto = ids.some(es) ? Math.max(h, IC + 24) : h;
      ids.forEach(function (id) { if (es(id)) chip(id, y + 6 + (alto - IC - 24) / 2); else caja(id, y + (alto - h) / 2, h); });
      return y + alto;
    }
    function marco(id, x, y, y2) {
      o.m.push('<path class="cr-marco' + (id === "proxy" ? " cr-px-m" : "") + '" d="M' + (x[0] + 8) + "," + y + "H" + (x[1] - 8) + "q8,0 8,8V" + (y2 - 8) + "q0,8 -8,8H" + (x[0] + 8) + "q-8,0 -8,-8V" + (y + 8) + 'q0,-8 8,-8Z"/>');
      var r = k.rot[id]; if (!r) return;
      var w = (r[0].length + (r[1] ? r[1].length + 3 : 0)) * 5.75;
      o.c.push('<g class="cr-rotulo" ' + control(id, false) + '><rect class="cr-toque" x="' + (r[2] - 4) + '" y="' + (y + 1) + '" width="' + (w + 52).toFixed(0) + '" height="29"/>' + usa(ICONO[id], r[2], y + 9, 14) +
        '<text class="cr-rot" x="' + (r[2] + 20) + '" y="' + (y + 20) + '">' + r[0] + (r[1] ? " · " + r[1] : "") + "</text>" + boton(id, Math.round(r[2] + 34 + w), y + 16, true).replace(/M([\d.]+),[\d.]+v7/, "") + "</g>");
    }
    // --- filas, de arriba abajo
    var y = 4, y0, h;
    if (es("nav")) y = chip("nav", y + 6); else { y0 = y; y = fila(["app", "kit"], y + CAB, H) + PAD; marco("nav", k.marco, y0, y); }
    ban[1] = [y, y += BANDA];
    if (es("proxy")) y = chip("proxy", y + 6);
    else { y0 = y; y = caja("proxy", y + 14, ancho ? 52 : 62, "barra"); ban.b = [y, y += 40]; y = fila(["resto", "coment", "avisos"], y, HC) + PAD; marco("proxy", k.marco, y0, y); }
    ban[2] = [y, y += BANDA];
    y0 = y; h = CAB + H;
    if (es("cc")) y = chip("cc", y0 + 6);
    else { y = fila(["mod"], y0 + CAB, H); ban.c = [y, y += 50]; y = fila(["claude"], y, H) + PAD; marco("cc", k.cc, y0, y); }
    if (es("vite")) chip("vite", y0 + 6); else caja("vite", y0, es("cc") ? IC + 24 : h);
    if (es("cc") && es("vite")) y = Math.max(y, g.vite.bot);
    if (es("cc") && !es("vite")) y = Math.max(y, g.vite.bot);
    ban[3] = [y, y += BANDA];
    if (es("proy")) y = chip("proy", y + 6); else { y0 = y; y = fila(["api", "codigo"], y + CAB, H) + PAD; marco("proy", k.marco, y0, y); }
    var alto = y + 6;
    // --- flechas entre lo que se ve; lo plegado junta las del mismo flujo y sentido entre las mismas dos piezas
    var vistas = [], ya = {}, carril = es("nav") && es("proxy") ? k.LC : null;
    FLECHAS.forEach(function (f) {
      var a = rep(f[1]), b = rep(f[2]); if (a === b) return;
      var junta = es("nav") || es("proxy"), cl = a + ">" + b + f[3] + f[4];
      if (junta && ya[cl]) { ya[cl].junta = true; return; }
      var v = { id: f[0], a: a, b: b, baja: f[3], c: f[4], x: (f[6] === 1 && carril ? carril : k.L)[f[5]], banda: f[6], disc: f[7] }; ya[cl] = v; vistas.push(v);
    });
    function pide(v, id, arriba) {   // el extremo de una flecha: recto en una caja, o en el icono si lo tiene de frente; si no, por su lado
      var n = g[id], d = v.x - n.cx, e = { n: n, x: v.x };
      if (!n.chip) e.y = arriba ? n.bot : n.top;
      else if (Math.abs(d) <= (arriba ? Math.max(n.ic / 2 - 4, n.nw) : n.ic / 2 - 2)) e.y = arriba ? n.bot + 2 : n.top;
      else { e.lado = d < 0 ? -1 : 1; e.dist = Math.abs(d); e.desde = arriba ? "abajo" : "arriba"; n.lados[d < 0 ? "i" : "d"].push(e); }
      return e;
    }
    vistas.forEach(function (v) { v.ea = pide(v, v.a, true); v.eb = pide(v, v.b, false); });
    Object.keys(g).forEach(function (id) {
      if (!g[id].chip) return;
      ["i", "d"].forEach(function (l) {
        var q = g[id].lados[l], orden = function (e) { return e.desde === "arriba" ? e.dist : 1e4 - e.dist; };
        q.sort(function (a, b) { return orden(a) - orden(b); });
        q.forEach(function (e, i) { e.y = g[id].top + g[id].ic / 2 + (i - (q.length - 1) / 2) * 13; e.px = g[id].cx + e.lado * g[id].ic / 2; });
      });
    });
    vistas.forEach(function (v) {
      var p = [];
      if (v.ea.lado) p.push([v.ea.px, v.ea.y]); p.push([v.x, v.ea.y]); p.push([v.x, v.eb.y]); if (v.eb.lado) p.push([v.eb.px, v.eb.y]);
      if (!v.baja) p.reverse();
      var u = p[p.length - 1], w = p[p.length - 2], s = function (n) { return n > 0 ? 1 : n < 0 ? -1 : 0; };
      p[p.length - 1] = [u[0] - 2.5 * s(u[0] - w[0]), u[1] - 2.5 * s(u[1] - w[1])];
      var d = "M" + p[0];
      for (var i = 1; i < p.length; i++) {
        var a = p[i - 1], b = p[i], c = p[i + 1];
        if (!c) { d += "L" + b; break; }
        d += "L" + [b[0] - 8 * s(b[0] - a[0]), b[1] - 8 * s(b[1] - a[1])] + "Q" + b + " " + [b[0] + 8 * s(c[0] - b[0]), b[1] + 8 * s(c[1] - b[1])];
      }
      var de = v.baja ? v.a : v.b, al = v.baja ? v.b : v.a, dat = 'data-de="' + de + '" data-a="' + al + '"';
      o.f.push('<path class="cr-fl cr-' + v.c + (v.disc ? " cr-disc" : "") + '" ' + dat + ' marker-end="url(#' + k.p + "-" + v.c + ')" d="' + d + '"/>');
      // su etiqueta, en la banda libre entre las dos filas
      var t = v.id, junta = es("nav") || es("proxy");
      if (v.id === "m1" && junta) t = carril ? "juntaC" : "junta";
      if (v.id === "m6") { if (!junta) return; t = "vuelta"; }
      if (carril && v.id === "f1") t = "restoC";
      if (es("proxy") && k.et[v.id + "p"]) t = v.id + "p";
      var q = k.et[t], lado = carril && v.id === "D" ? "l" : carril && v.id === "m6" ? "r" : q[1], li = q.slice(2), b2 = ban[v.banda];
      var num = q[0] ? 18 : 0, an = Math.max.apply(null, li.map(function (s) { return s.length * 5.5; })), x = lado === "r" ? v.x + 9 : v.x - 9 - num - an;
      var ym = (b2[0] + b2[1]) / 2 - (li.length - 1) * 6 + 1;
      o.e.push('<g class="cr-et cr-t-' + v.c + '" ' + dat + ">" + (num ? '<circle class="cr-num" cx="' + (x + 7) + '" cy="' + (ym - 3.2) + '" r="7.5"/><text class="cr-n" x="' + (x + 7) + '" y="' + ym + '" text-anchor="middle">' + q[0] + "</text>" : "") +
        li.map(function (s, i) { return '<text class="cr-tx' + (i ? " cr-tx2" : "") + '" x="' + (x + num) + '" y="' + (ym + i * 12) + '">' + s + "</text>"; }).join("") + "</g>");
    });
    var m = [["men", 11], ["mod", 11], ["fon", 9]].map(function (q) { return '<marker id="' + k.p + "-" + q[0] + '" class="cr-p-' + q[0] + '" markerUnits="userSpaceOnUse" markerWidth="' + q[1] + '" markerHeight="' + q[1] + '" viewBox="0 0 10 10" refX="' + (10 - 25 / q[1]).toFixed(2) + '" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker>'; }).join("");
    return '<svg class="' + k.clase + '" viewBox="0 0 ' + k.W + " " + alto + '" role="group" aria-labelledby="' + k.p + "-t " + k.p + '-d"><title id="' + k.p + '-t">' + T + '</title><desc id="' + k.p + '-d">' + DES + "</desc><defs>" + m + "</defs>" + o.m.join("") + o.f.join("") + o.c.join("") + o.e.join("") + "</svg>";
  }
  function todo(pl) { return dibuja(ANCHO, pl) + "\n" + dibuja(ESTRECHO, pl); }
  if (typeof module !== "undefined") { module.exports = { todo: todo, PLEGABLES: PLEGABLES }; return; }
  // --- en la página: plegar y desplegar
  var fig = document.querySelector("#ciclo-retoque figure"), lienzo = fig && fig.querySelector(".cr-lienzo"); if (!lienzo) return;
  var antes = null;
  var estado = function () { return (fig.dataset.plegadas || "").split(" ").filter(Boolean); };
  function pon(pl, foco, pulsado) {
    var hud = fig.querySelector(".d-hud:not([hidden]) .d-cerrar"); if (hud && !fig.classList.contains("d-recorriendo")) hud.click();
    var y = pulsado && pulsado.getBoundingClientRect().top;
    fig.dataset.plegadas = pl.join(" "); lienzo.innerHTML = todo(pl);
    if (fig._alDibujar) fig._alDibujar(lienzo);
    lienzo.querySelectorAll(".cr-plegado").forEach(function (n) { n.setAttribute("aria-expanded", "false"); n.removeAttribute("aria-controls"); n.setAttribute("aria-label", "Desplegar " + NOMBRE[n.dataset.pliega]); });
    if (!foco) return;
    var n = [].slice.call(lienzo.querySelectorAll('[data-pliega="' + foco + '"]')).find(function (x) { return x.getBoundingClientRect().width; }); if (!n) return;
    n.focus({ preventScroll: true }); window.scrollBy({ top: n.getBoundingClientRect().top - y, behavior: "instant" });
  }
  function cambia(b) { var id = b.dataset.pliega, pl = estado(); if (fig.classList.contains("d-recorriendo")) return; pon(pl.indexOf(id) >= 0 ? pl.filter(function (x) { return x !== id; }) : pl.concat(id), id, b); }
  fig.addEventListener("click", function (e) {
    var b = e.target.closest("[data-pliega]"), t = e.target.closest("[data-todo]");
    if (b) { e.stopPropagation(); cambia(b); }
    else if (t) { e.stopPropagation(); pon(t.dataset.todo === "plegar" ? PLEGABLES : []); }
    else if (e.target.closest(".d-rec") && !fig.classList.contains("d-recorriendo") && estado().length) { antes = estado(); pon([]); }   // el recorrido, con todo a la vista
  }, true);
  fig.addEventListener("keydown", function (e) {
    var b = e.target.closest("[data-pliega]"); if (!b || (e.key !== "Enter" && e.key !== " ")) return;
    e.preventDefault(); e.stopPropagation(); cambia(b);
  }, true);
  new MutationObserver(function () { if (antes && !fig.classList.contains("d-recorriendo")) { var a = antes; antes = null; pon(a); } }).observe(fig, { attributes: true, attributeFilter: ["class"] });
  var papel = null;
  window.addEventListener("beforeprint", function () { if (estado().length) { papel = estado(); pon([]); } });
  window.addEventListener("afterprint", function () { if (papel) { pon(papel); papel = null; } });
  if (estado().length) pon(estado());   // una copia guardada con algo plegado
})();
</script>
</figure>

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

### Qué cambia en sf_proxy y en el mod {#minimo}

Leído el código (`tools/sf_proxy.py`, 742 líneas; `hooks/proxy.ts`, 466), esto es lo que cambia, y nada más.

::: tarjetas 3 plegables

### En sf_proxy {color=turquesa icono=codigo}

- **Registrar una aplicación**: `registrar` acepta `{"aplicacion": "http://localhost:5173", "nombre": …}` en lugar de `archivo`. Crea una página sin archivo (`Pagina` con su `destino`), con su token; solo vale una, la última. Devuelve `http://127.0.0.1:<puerto>/`. Su token, su puerto y sus avisos van en la instantánea de siempre.
- **Reenviar**: en `atender`, con una aplicación activa, lo que no es de sf_proxy se reenvía con `http.client` (cuerpo hasta 64 KB, respuesta entera); el HTML pasa por una variante de `con_sf` que añade el `<script src="/__sf/kit.js">`.
- **El túnel del websocket**: al ver `Upgrade`, abre un socket con Vite y copia los bytes en los dos sentidos, en dos hilos.
- **Dos rutas nuevas**: `/__sf/kit.js` (el kit de aplicación con `window.SF`) y los avisos y el estado de una aplicación por su dirección, sin `version`.
- **No cambian**: el token, la numeración y el ritmo de las peticiones del kit, `/api/comentarios`, los acuses, el puerto guardado ni la línea que le llega al mod.

### En el mod {color=naranja icono=rama}

- `abrir_pagina` admite `url` (la de Vite) en lugar de `ruta`: `abrirPagina` llama a `registrar` con `aplicacion` y abre `http://127.0.0.1:<puerto>/`; `ESPEC_PAGINA` ya no pide `ruta` obligatoria, sino una de las dos.
- `avisarPaginaAbierta` manda `aplicacion` en vez de `archivo`, para que Claude conteste a un comentario («En curso», «Resuelto») como en un documento.
- **No cambian**: cómo se enciende sf_proxy, el puerto de la sesión, la instantánea, la entrega de cada petición al chat ni sus acuses: el comentario llega como «Desde la página «ReHuse web»…».

### En el kit {color=verde icono=documento}

- Una pieza nueva para aplicaciones: una **ventanita propia dentro de la página** (en un shadow DOM, para que no choque con los estilos de la aplicación), con el botón de comentar, la lista de comentarios, su estado y la respuesta de Claude.
- El **modo señalar** (Ctrl+Mayús+clic, resaltado y Alt+↑) y la descripción del elemento de [Qué elemento se comenta](#elemento).
- Se reaprovecha de `comentarios.js` el envío con numeración, el borrador en el navegador y el reintento al reconectar.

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
- **Cuerpos de hasta 64 KB** en las peticiones y respuestas enteras en memoria: sin subidas grandes ni transmisión continua.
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
- **El archivo de cada componente**, de su pila de creación en desarrollo (`src/pages/Pacientes.tsx`); la línea, si sale, como aproximada.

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
| 2 | Que sf_proxy reenvíe una aplicación en marcha y le meta el kit | implementar | Lo de [Qué cambia en sf_proxy y en el mod](#minimo): registrar una aplicación, reenviar con el túnel del websocket, `Host` y `Location`, el `<script src="/__sf/kit.js">` en el HTML, los avisos y el estado por dirección, y `url` en `abrir_pagina`. Con pruebas contra un Vite de prueba. Empieza cuando se cierre la 548. |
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
