---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Señalas un elemento de tu aplicación y escribes qué cambiar; // Claude lo cambia y la pantalla se pone al día sola, sin recargar.
subtitulo: Cómo puede el sf_proxy de hoy envolver, con cambios mínimos, el frontal React de un proyecto en desarrollo, en la misma máquina, para comentarlo como un documento y ver el cambio al momento.
version: Versión 2.6 · 19/12/2026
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
#ciclo-retoque { --men: var(--segundo, #2f5597); --mod: var(--primario-linea, #ac8900); --fon: var(--texto-tenue, #666e83); }
#ciclo-retoque svg.ancho { max-width: 1016px; }
#ciclo-retoque svg.vertical { max-width: 480px; }
#ciclo-retoque .cr-titulo { margin: 0 0 .5rem; font: 650 1.25rem/1.3 var(--fuente-texto, sans-serif); color: var(--texto); }
#ciclo-retoque .cr-leyenda { display: flex; flex-wrap: wrap; gap: .3rem 1.6rem; margin: 0 0 1rem; padding: 0; list-style: none; font-size: .95rem; line-height: 1.4; color: var(--texto); }
#ciclo-retoque .cr-leyenda li { display: flex; align-items: center; gap: .55rem; margin: 0; }
#ciclo-retoque .cr-leyenda li::before { content: ""; flex: none; width: 30px; border-top: 4px solid var(--c); }
#ciclo-retoque .cr-leyenda li.cr-l-fon { color: var(--texto-suave); }
#ciclo-retoque .cr-leyenda li.cr-l-fon::before { border-top-width: 2px; }
#ciclo-retoque .cr-ico { color: var(--texto-suave); }
#ciclo-retoque .cr-marco { fill: none; stroke: var(--texto-tenue); stroke-width: .9; }
#ciclo-retoque .cr-marco.cr-proxy { fill: var(--fondo-medio); stroke: var(--tinta-oscura); stroke-width: 2.4; }
#ciclo-retoque .d-caja { fill: var(--superficie); stroke: var(--texto-tenue); stroke-width: 1.2; }
#ciclo-retoque .cr-barra .d-caja { fill: var(--tinta-oscura); stroke: var(--tinta-oscura); }
#ciclo-retoque .cr-barra text, #ciclo-retoque .cr-barra .cr-ico { fill: var(--pagina); color: var(--pagina); }
#ciclo-retoque .cr-barra .cr-nom { font-weight: 700; }
#ciclo-retoque .cr-c-men .d-caja { stroke: var(--men); stroke-width: 2.4; }
#ciclo-retoque .cr-c-men .cr-ico { color: var(--men); }
#ciclo-retoque .cr-c-men .cr-dest { fill: var(--men); }
#ciclo-retoque .cr-c-fon .d-caja { stroke: var(--fon); stroke-width: 2; }
#ciclo-retoque .cr-nom { font-weight: 650; fill: var(--texto); }
#ciclo-retoque .cr-sub { fill: var(--texto-suave); }
#ciclo-retoque .cr-dest { fill: var(--texto); font-weight: 650; }
#ciclo-retoque .cr-mono { font-family: var(--mono, ui-monospace, Consolas, monospace); fill: var(--texto-suave); }
#ciclo-retoque .cr-rot { font-weight: 650; fill: var(--texto); }
#ciclo-retoque .cr-sua { font-weight: 400; fill: var(--texto-suave); }
#ciclo-retoque .cr-fl { fill: none; stroke-width: 3.2; }
#ciclo-retoque .cr-fl.cr-men { stroke: var(--men); }
#ciclo-retoque .cr-fl.cr-mod { stroke: var(--mod); }
#ciclo-retoque .cr-fl.cr-fon { stroke: var(--fon); stroke-width: 1.4; }
#ciclo-retoque .cr-fl.cr-disc { stroke-width: 2; stroke-dasharray: 6 5; }
#ciclo-retoque .cr-p-men path { fill: var(--men); } #ciclo-retoque .cr-p-mod path { fill: var(--mod); } #ciclo-retoque .cr-p-fon path { fill: var(--fon); }
#ciclo-retoque .cr-tx { font-weight: 600; fill: var(--texto); }
#ciclo-retoque .cr-tx2 { fill: var(--texto-suave); }
#ciclo-retoque .cr-t-fon .cr-tx { font-weight: 500; fill: var(--texto-suave); }
#ciclo-retoque .cr-n { font-weight: 700; }
#ciclo-retoque .cr-t-men .cr-num { fill: var(--men); } #ciclo-retoque .cr-t-men .cr-n { fill: var(--pagina); }
#ciclo-retoque .cr-t-mod .cr-num { fill: var(--mod); } #ciclo-retoque .cr-t-mod .cr-n { fill: var(--sobre-primario, #1a1a1a); }
#ciclo-retoque figcaption { text-align: left; max-width: 46rem; margin-inline: auto; }
@media print { #ciclo-retoque svg.ancho { display: block !important; } #ciclo-retoque svg.vertical { display: none !important; } }
</style>
<svg aria-hidden="true" focusable="false" style="position:absolute;width:0;height:0"><defs><symbol id="cr-navegador" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18"/><path d="M6 6.5h.01M8.6 6.5h.01" stroke-width="2"/></g></symbol><symbol id="cr-terminal" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9.5l3 2.5-3 2.5M12.5 15h4.5"/></g></symbol><symbol id="cr-proxy" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="8" y="4.5" width="8" height="15" rx="1.5"/><path d="M2 8.5h8.5a1.5 1.5 0 0 1 1.5 1.5v4a1.5 1.5 0 0 0 1.5 1.5H21.5M19 13l2.5 2.5L19 18"/></g></symbol><symbol id="cr-equipo" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M8 20h8M12 16v4"/></g></symbol><symbol id="cr-servidor" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="3" width="16" height="8" rx="1.5"/><rect x="4" y="13" width="16" height="8" rx="1.5"/><path d="M7.5 7h.01M7.5 17h.01" stroke-width="2"/><path d="M11 7h6M11 17h6"/></g></symbol><symbol id="cr-almacen" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2.5" width="16" height="19" rx="2"/><circle cx="12" cy="10" r="5"/><circle cx="12" cy="10" r="1"/><path d="M16.5 17.5l-3.6-6.6"/><path d="M7.2 18.5h.01" stroke-width="2"/></g></symbol><symbol id="cr-api" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M7 4H6a2 2 0 0 0-2 2v3.6c0 1.1-.7 2-1.6 2.4.9.4 1.6 1.3 1.6 2.4V18a2 2 0 0 0 2 2h1"/><path d="M17 4h1a2 2 0 0 1 2 2v3.6c0 1.1.7 2 1.6 2.4-.9.4-1.6 1.3-1.6 2.4V18a2 2 0 0 1-2 2h-1"/><path d="M10.3 8V6M13.7 8V6"/><rect x="9" y="8" width="6" height="5" rx="1.2"/><path d="M12 13v4.5"/></g></symbol><symbol id="cr-servicio" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M9.5 10l-2 2 2 2M14.5 10l2 2-2 2M12.8 9.3l-1.6 5.4"/></g></symbol><symbol id="cr-correo" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5l8.5 6 8.5-6"/></g></symbol></defs></svg>
<div class="d-cabecera"><p class="cr-titulo">sf_proxy reparte todo lo que sale del navegador</p>
<ul class="cr-leyenda"><li style="--c:var(--men)"><span><strong>Mensajes</strong>: tu comentario y la respuesta</span></li><li style="--c:var(--mod)"><span><strong>Modificaciones</strong>: del código a la pantalla</span></li><li class="cr-l-fon" style="--c:var(--fon)"><span>Lo demás que pide la aplicación</span></li></ul></div>
<svg class="ancho solo-ancho" viewBox="0 0 1016 804" role="img" aria-labelledby="cra-t cra-d"><title id="cra-t">sf_proxy recibe todo lo que sale del navegador y lo reparte según el tipo de petición</title><desc id="cra-d">Mensajes: el kit envía el comentario a sf_proxy, que lo pasa al mod y este a Claude; Claude contesta por el mod, sf_proxy guarda el aviso y el kit lo recoge al preguntar. Modificaciones: Claude edita el código, Vite lo ve y manda la recarga por el websocket, a través de sf_proxy, hasta la aplicación. Todo lo demás que pide la aplicación pasa por sf_proxy a Vite, y Vite lleva /api a la API.</desc><defs><marker id="cra-men" class="cr-p-men" markerUnits="userSpaceOnUse" markerWidth="15" markerHeight="15" viewBox="0 0 10 10" refX="8.00" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker><marker id="cra-mod" class="cr-p-mod" markerUnits="userSpaceOnUse" markerWidth="15" markerHeight="15" viewBox="0 0 10 10" refX="8.00" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker><marker id="cra-fon" class="cr-p-fon" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" viewBox="0 0 10 10" refX="7.27" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker></defs>
<path class="cr-marco " d="M18,8H998a10,10 0 0 1 10,10V118a10,10 0 0 1 -10,10H18a10,10 0 0 1 -10,-10V18a10,10 0 0 1 10,-10Z"/>
<use href="#cr-navegador" x="32" y="18" width="20" height="20" class="cr-ico"/>
<text class="cr-rot" x="59" y="33" font-size="14" text-anchor="start">Navegador<tspan class="cr-sua" dx="6">la pestaña de tu aplicación</tspan></text>
<path class="cr-marco cr-proxy" d="M18,208H998a10,10 0 0 1 10,10V450a10,10 0 0 1 -10,10H18a10,10 0 0 1 -10,-10V218a10,10 0 0 1 10,-10Z"/>
<path class="cr-marco " d="M470,536H998a10,10 0 0 1 10,10V786a10,10 0 0 1 -10,10H470a10,10 0 0 1 -10,-10V546a10,10 0 0 1 10,-10Z"/>
<use href="#cr-equipo" x="532" y="547" width="20" height="20" class="cr-ico"/>
<text class="cr-rot" x="559" y="562" font-size="14" text-anchor="start">Claude Code<tspan class="cr-sua" dx="6">el programa</tspan></text>
<path class="cr-marco " d="M18,682H326a10,10 0 0 1 10,10V786a10,10 0 0 1 -10,10H18a10,10 0 0 1 -10,-10V692a10,10 0 0 1 10,-10Z"/>
<text class="cr-rot" x="114" y="707" font-size="14" text-anchor="start">Proyecto</text>
<path class="cr-fl cr-fon" data-de="app" data-a="proxy" marker-end="url(#cra-fon)" d="M232,112V225"/>
<path class="cr-fl cr-fon" data-de="proxy" data-a="resto" marker-end="url(#cra-fon)" d="M232,304V353"/>
<path class="cr-fl cr-fon" data-de="resto" data-a="vite" marker-end="url(#cra-fon)" d="M232,440V533"/>
<path class="cr-fl cr-fon" data-de="vite" data-a="api" marker-end="url(#cra-fon)" d="M92,636V717"/>
<path class="cr-fl cr-men" data-de="kit" data-a="proxy" marker-end="url(#cra-men)" d="M508,112V225"/>
<path class="cr-fl cr-men" data-de="proxy" data-a="coment" marker-end="url(#cra-men)" d="M508,304V353"/>
<path class="cr-fl cr-men" data-de="coment" data-a="mod" marker-end="url(#cra-men)" d="M508,440V573"/>
<path class="cr-fl cr-men" data-de="mod" data-a="claude" marker-end="url(#cra-men)" d="M508,636V717"/>
<path class="cr-fl cr-men" data-de="claude" data-a="mod" marker-end="url(#cra-men)" d="M960,720V639"/>
<path class="cr-fl cr-men" data-de="mod" data-a="avisos" marker-end="url(#cra-men)" d="M960,576V443"/>
<path class="cr-fl cr-men" data-de="avisos" data-a="kit" marker-end="url(#cra-men)" d="M960,356V115"/>
<path class="cr-fl cr-men cr-disc" data-de="kit" data-a="proxy" marker-end="url(#cra-men)" d="M784,112V225"/>
<path class="cr-fl cr-men cr-disc" data-de="proxy" data-a="avisos" marker-end="url(#cra-men)" d="M784,304V353"/>
<path class="cr-fl cr-mod" data-de="claude" data-a="codigo" marker-end="url(#cra-mod)" d="M484,750H315"/>
<path class="cr-fl cr-mod" data-de="codigo" data-a="vite" marker-end="url(#cra-mod)" d="M232,720V639"/>
<path class="cr-fl cr-mod" data-de="vite" data-a="resto" marker-end="url(#cra-mod)" d="M56,536V443"/>
<path class="cr-fl cr-mod" data-de="resto" data-a="app" marker-end="url(#cra-mod)" d="M56,356V115"/>
<g data-nodo="app" class=""><rect class="d-caja" x="32" y="48" width="280" height="64" rx="8"/><use href="#cr-navegador" x="68" y="66" width="28" height="28" class="cr-ico"/><text class="cr-nom" x="108" y="76.2" font-size="18" text-anchor="start">Aplicación</text><text class="cr-sub" x="108" y="97.2" font-size="13.5" text-anchor="start">cambia sola, sin recargar</text></g>
<g data-nodo="kit" class=""><rect class="d-caja" x="484" y="48" width="500" height="64" rx="8"/><use href="#cr-terminal" x="603" y="66" width="28" height="28" class="cr-ico"/><text class="cr-nom" x="643" y="76.2" font-size="18" text-anchor="start">Kit de comentarios</text><text class="cr-sub" x="643" y="97.2" font-size="13.5" text-anchor="start">donde escribes y ves la respuesta</text></g>
<g data-nodo="proxy" class="cr-barra"><rect class="d-caja" x="88" y="228" width="840" height="76" rx="8"/><use href="#cr-proxy" x="154" y="244" width="44" height="44" class="cr-ico"/><text class="cr-nom" x="216" y="261.4" font-size="25" text-anchor="start">sf_proxy</text><text class="cr-sub" x="216" y="289.4" font-size="17" text-anchor="start">recibe todo lo que sale del navegador y lo reparte según el tipo de petición</text></g>
<g data-nodo="resto" class="cr-c-fon"><rect class="d-caja" x="32" y="356" width="280" height="84" rx="8"/><use href="#cr-servidor" x="78" y="384" width="28" height="28" class="cr-ico"/><text class="cr-nom" x="118" y="385.6" font-size="19" text-anchor="start">Lo demás</text><text class="cr-sub cr-dest" x="118" y="406.6" font-size="13.5" text-anchor="start">→ a Vite</text><text class="cr-sub" x="118" y="424.6" font-size="13.5" text-anchor="start">páginas, código, /api…</text></g>
<g data-nodo="coment" class="cr-c-men"><rect class="d-caja" x="368" y="356" width="280" height="84" rx="8"/><use href="#cr-correo" x="403" y="384" width="28" height="28" class="cr-ico"/><text class="cr-nom" x="443" y="385.6" font-size="19" text-anchor="start">Comentarios</text><text class="cr-sub cr-dest" x="443" y="406.6" font-size="13.5" text-anchor="start">→ a Claude Code</text><text class="cr-mono" x="443" y="424.6" font-size="12.5" text-anchor="start">POST /api/comentarios</text></g>
<g data-nodo="avisos" class="cr-c-men"><rect class="d-caja" x="704" y="356" width="280" height="84" rx="8"/><use href="#cr-api" x="719" y="384" width="28" height="28" class="cr-ico"/><text class="cr-nom" x="759" y="385.6" font-size="19" text-anchor="start">Avisos</text><text class="cr-sub cr-dest" x="759" y="406.6" font-size="13.5" text-anchor="start">→ esperan a que el kit pregunte</text><text class="cr-mono" x="759" y="424.6" font-size="12.5" text-anchor="start">GET /sf/estado</text></g>
<g data-nodo="vite" class=""><rect class="d-caja" x="32" y="536" width="280" height="100" rx="8"/><use href="#cr-servidor" x="78" y="572" width="28" height="28" class="cr-ico"/><text class="cr-nom" x="118" y="582.2" font-size="18" text-anchor="start">Vite</text><text class="cr-sub" x="118" y="603.2" font-size="13.5" text-anchor="start">servidor de desarrollo</text></g>
<g data-nodo="mod" class=""><rect class="d-caja" x="484" y="576" width="500" height="60" rx="8"/><use href="#cr-servicio" x="633" y="592" width="28" height="28" class="cr-ico"/><text class="cr-nom" x="673" y="602.2" font-size="18" text-anchor="start">Mod de la SF</text><text class="cr-sub" x="673" y="623.2" font-size="13.5" text-anchor="start">une sf_proxy con el chat</text></g>
<g data-nodo="claude" class=""><rect class="d-caja" x="484" y="720" width="500" height="60" rx="8"/><use href="#cr-terminal" x="606" y="736" width="28" height="28" class="cr-ico"/><text class="cr-nom" x="646" y="746.2" font-size="18" text-anchor="start">Claude</text><text class="cr-sub" x="646" y="767.2" font-size="13.5" text-anchor="start">lee, cambia el código y contesta</text></g>
<g data-nodo="api" class=""><rect class="d-caja" x="32" y="720" width="120" height="60" rx="8"/><text class="cr-nom" x="92" y="745.9" font-size="17" text-anchor="middle">API</text><text class="cr-sub" x="92" y="766.9" font-size="13.5" text-anchor="middle">el back-end</text></g>
<g data-nodo="codigo" class=""><rect class="d-caja" x="176" y="720" width="136" height="60" rx="8"/><text class="cr-nom" x="244" y="745.9" font-size="17" text-anchor="middle">Código</text><text class="cr-sub" x="244" y="766.9" font-size="13.5" text-anchor="middle">del frontal</text></g>
<g class="cr-et cr-t-fon" data-de="app" data-a="proxy"><text class="cr-tx" x="244" y="153" font-size="13.5">Pide todo lo demás:</text><text class="cr-tx2" x="244" y="170" font-size="13.0">páginas, código, imágenes, /api</text></g>
<g class="cr-et cr-t-mod" data-de="resto" data-a="app"><circle class="cr-num" cx="78" cy="148.5" r="10"/><text class="cr-n" x="78" y="153" font-size="12.5" text-anchor="middle">D</text><text class="cr-tx" x="94" y="153" font-size="13.5">La pantalla</text><text class="cr-tx2" x="94" y="170" font-size="13.0">cambia sola</text></g>
<g class="cr-et cr-t-men" data-de="kit" data-a="proxy"><circle class="cr-num" cx="530" cy="148.5" r="10"/><text class="cr-n" x="530" y="153" font-size="12.5" text-anchor="middle">1</text><text class="cr-tx" x="546" y="153" font-size="13.5">Envía tu comentario</text><text class="cr-mono" x="546" y="170" font-size="12.0">con X-SF-Token</text></g>
<g class="cr-et cr-t-men" data-de="avisos" data-a="kit"><circle class="cr-num" cx="806" cy="148.5" r="10"/><text class="cr-n" x="806" y="153" font-size="12.5" text-anchor="middle">6</text><text class="cr-tx" x="822" y="153" font-size="13.5">Pregunta cada 3 s</text><text class="cr-tx2" x="822" y="170" font-size="13.0">y recoge el aviso</text></g>
<g class="cr-et cr-t-fon" data-de="proxy" data-a="resto"><text class="cr-tx" x="244" y="334" font-size="14">si es cualquier otra cosa</text></g>
<g class="cr-et cr-t-men" data-de="proxy" data-a="coment"><text class="cr-tx" x="520" y="334" font-size="14">si es un comentario</text></g>
<g class="cr-et cr-t-men" data-de="proxy" data-a="avisos"><text class="cr-tx" x="796" y="334" font-size="14">si pregunta por avisos</text></g>
<g class="cr-et cr-t-fon" data-de="resto" data-a="vite"><text class="cr-tx" x="244" y="487" font-size="13.5">Lo pasa tal cual</text></g>
<g class="cr-et cr-t-mod" data-de="vite" data-a="resto"><circle class="cr-num" cx="78" cy="482.5" r="10"/><text class="cr-n" x="78" y="487" font-size="12.5" text-anchor="middle">C</text><text class="cr-tx" x="94" y="487" font-size="13.5">Manda la recarga</text><text class="cr-tx2" x="94" y="504" font-size="13.0">por websocket</text></g>
<g class="cr-et cr-t-men" data-de="coment" data-a="mod"><circle class="cr-num" cx="530" cy="482.5" r="10"/><text class="cr-n" x="530" y="487" font-size="12.5" text-anchor="middle">2</text><text class="cr-tx" x="546" y="487" font-size="13.5">Pasa el comentario</text><text class="cr-mono" x="546" y="504" font-size="12.0">una línea JSON</text></g>
<g class="cr-et cr-t-men" data-de="mod" data-a="avisos"><circle class="cr-num" cx="840" cy="482.5" r="10"/><text class="cr-n" x="840" y="487" font-size="12.5" text-anchor="middle">5</text><text class="cr-tx" x="856" y="487" font-size="13.5">Deja el aviso</text><text class="cr-mono" x="856" y="504" font-size="12.0">HTTP /_mod/</text></g>
<g class="cr-et cr-t-men" data-de="mod" data-a="claude"><circle class="cr-num" cx="530" cy="670.5" r="10"/><text class="cr-n" x="530" y="675" font-size="12.5" text-anchor="middle">3</text><text class="cr-tx" x="546" y="675" font-size="13.5">Llega al chat</text></g>
<g class="cr-et cr-t-men" data-de="claude" data-a="mod"><circle class="cr-num" cx="844" cy="670.5" r="10"/><text class="cr-n" x="844" y="675" font-size="12.5" text-anchor="middle">4</text><text class="cr-tx" x="860" y="675" font-size="13.5">Contesta</text><text class="cr-mono" x="860" y="692" font-size="12.0">abrir_pagina</text></g>
<g class="cr-et cr-t-fon" data-de="vite" data-a="api"><text class="cr-mono" x="104" y="663" font-size="12.5">/api</text></g>
<g class="cr-et cr-t-mod" data-de="codigo" data-a="vite"><circle class="cr-num" cx="254" cy="658.5" r="10"/><text class="cr-n" x="254" y="663" font-size="12.5" text-anchor="middle">B</text><text class="cr-tx" x="270" y="663" font-size="13.5">Ve el cambio</text></g>
<g class="cr-et cr-t-mod" data-de="claude" data-a="codigo"><circle class="cr-num" cx="368" cy="731.5" r="10"/><text class="cr-n" x="368" y="736" font-size="12.5" text-anchor="middle">A</text><text class="cr-tx" x="384" y="736" font-size="13.5">Edita</text></g>
</svg>
<svg class="vertical solo-estrecho" viewBox="0 0 400 904" role="img" aria-labelledby="crb-t crb-d"><title id="crb-t">sf_proxy recibe todo lo que sale del navegador y lo reparte según el tipo de petición</title><desc id="crb-d">Mensajes: el kit envía el comentario a sf_proxy, que lo pasa al mod y este a Claude; Claude contesta por el mod, sf_proxy guarda el aviso y el kit lo recoge al preguntar. Modificaciones: Claude edita el código, Vite lo ve y manda la recarga por el websocket, a través de sf_proxy, hasta la aplicación. Todo lo demás que pide la aplicación pasa por sf_proxy a Vite, y Vite lleva /api a la API.</desc><defs><marker id="crb-men" class="cr-p-men" markerUnits="userSpaceOnUse" markerWidth="13" markerHeight="13" viewBox="0 0 10 10" refX="7.69" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker><marker id="crb-mod" class="cr-p-mod" markerUnits="userSpaceOnUse" markerWidth="13" markerHeight="13" viewBox="0 0 10 10" refX="7.69" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker><marker id="crb-fon" class="cr-p-fon" markerUnits="userSpaceOnUse" markerWidth="10" markerHeight="10" viewBox="0 0 10 10" refX="7.00" refY="5" orient="auto"><path d="M0,0.5L10,5L0,9.5Z"/></marker></defs>
<path class="cr-marco " d="M12,4H388a10,10 0 0 1 10,10V98a10,10 0 0 1 -10,10H12a10,10 0 0 1 -10,-10V14a10,10 0 0 1 10,-10Z"/>
<text class="cr-rot" x="14" y="26" font-size="14" text-anchor="start">Navegador</text>
<path class="cr-marco cr-proxy" d="M12,180H388a10,10 0 0 1 10,10V414a10,10 0 0 1 -10,10H12a10,10 0 0 1 -10,-10V190a10,10 0 0 1 10,-10Z"/>
<path class="cr-marco " d="M158,496H388a10,10 0 0 1 10,10V724a10,10 0 0 1 -10,10H158a10,10 0 0 1 -10,-10V506a10,10 0 0 1 10,-10Z"/>
<text class="cr-rot" x="196" y="518" font-size="14" text-anchor="start">Claude Code</text>
<path class="cr-marco " d="M12,800H388a10,10 0 0 1 10,10V890a10,10 0 0 1 -10,10H12a10,10 0 0 1 -10,-10V810a10,10 0 0 1 10,-10Z"/>
<text class="cr-rot" x="126" y="824" font-size="14" text-anchor="start">Proyecto</text>
<path class="cr-fl cr-fon" data-de="app" data-a="proxy" marker-end="url(#crb-fon)" d="M114,96V193"/>
<path class="cr-fl cr-fon" data-de="proxy" data-a="resto" marker-end="url(#crb-fon)" d="M114,280V317"/>
<path class="cr-fl cr-fon" data-de="resto" data-a="vite" marker-end="url(#crb-fon)" d="M114,412V493"/>
<path class="cr-fl cr-fon" data-de="vite" data-a="api" marker-end="url(#crb-fon)" d="M40,588V833"/>
<path class="cr-fl cr-men" data-de="kit" data-a="proxy" marker-end="url(#crb-men)" d="M180,96V193"/>
<path class="cr-fl cr-men" data-de="proxy" data-a="coment" marker-end="url(#crb-men)" d="M180,280V317"/>
<path class="cr-fl cr-men" data-de="coment" data-a="mod" marker-end="url(#crb-men)" d="M180,412V527"/>
<path class="cr-fl cr-men" data-de="mod" data-a="claude" marker-end="url(#crb-men)" d="M180,588V663"/>
<path class="cr-fl cr-men" data-de="claude" data-a="mod" marker-end="url(#crb-men)" d="M372,666V591"/>
<path class="cr-fl cr-men" data-de="mod" data-a="avisos" marker-end="url(#crb-men)" d="M372,530V415"/>
<path class="cr-fl cr-men" data-de="avisos" data-a="kit" marker-end="url(#crb-men)" d="M372,320V99"/>
<path class="cr-fl cr-men cr-disc" data-de="kit" data-a="proxy" marker-end="url(#crb-men)" d="M298,96V193"/>
<path class="cr-fl cr-men cr-disc" data-de="proxy" data-a="avisos" marker-end="url(#crb-men)" d="M298,280V317"/>
<path class="cr-fl cr-mod" data-de="claude" data-a="codigo" marker-end="url(#crb-mod)" d="M276,722V833"/>
<path class="cr-fl cr-mod" data-de="codigo" data-a="vite" marker-end="url(#crb-mod)" d="M114,836V591"/>
<path class="cr-fl cr-mod" data-de="vite" data-a="resto" marker-end="url(#crb-mod)" d="M24,496V415"/>
<path class="cr-fl cr-mod" data-de="resto" data-a="app" marker-end="url(#crb-mod)" d="M24,320V99"/>
<g data-nodo="app" class=""><rect class="d-caja" x="12" y="40" width="116" height="56" rx="8"/><text class="cr-nom" x="70" y="64.1" font-size="15" text-anchor="middle">Aplicación</text><text class="cr-sub" x="70" y="83.1" font-size="12.5" text-anchor="middle">cambia sola</text></g>
<g data-nodo="kit" class=""><rect class="d-caja" x="160" y="40" width="228" height="56" rx="8"/><text class="cr-nom" x="274" y="64.1" font-size="15" text-anchor="middle">Kit de comentarios</text><text class="cr-sub" x="274" y="83.1" font-size="12.5" text-anchor="middle">donde escribes</text></g>
<g data-nodo="proxy" class="cr-barra"><rect class="d-caja" x="46" y="196" width="308" height="84" rx="8"/><text class="cr-nom" x="200" y="225.0" font-size="20" text-anchor="middle">sf_proxy</text><text class="cr-sub" x="200" y="247.0" font-size="14.5" text-anchor="middle">recibe todo lo del navegador y lo</text><text class="cr-sub" x="200" y="266.0" font-size="14.5" text-anchor="middle">reparte según el tipo de petición</text></g>
<g data-nodo="resto" class="cr-c-fon"><rect class="d-caja" x="12" y="320" width="116" height="92" rx="8"/><text class="cr-nom" x="70" y="346.1" font-size="15" text-anchor="middle">Lo demás</text><text class="cr-sub cr-dest" x="70" y="365.1" font-size="12.5" text-anchor="middle">→ a Vite</text><text class="cr-sub" x="70" y="381.1" font-size="12.5" text-anchor="middle">páginas, código,</text><text class="cr-sub" x="70" y="397.1" font-size="12.5" text-anchor="middle">imágenes, /api</text></g>
<g data-nodo="coment" class="cr-c-men"><rect class="d-caja" x="142" y="320" width="116" height="92" rx="8"/><text class="cr-nom" x="200" y="346.1" font-size="15" text-anchor="middle">Comentarios</text><text class="cr-sub cr-dest" x="200" y="365.1" font-size="12.5" text-anchor="middle">→ a Claude Code</text><text class="cr-sub" x="200" y="381.1" font-size="12.5" text-anchor="middle">lo que escribes</text><text class="cr-sub" x="200" y="397.1" font-size="12.5" text-anchor="middle">en el kit</text></g>
<g data-nodo="avisos" class="cr-c-men"><rect class="d-caja" x="272" y="320" width="116" height="92" rx="8"/><text class="cr-nom" x="330" y="346.1" font-size="15" text-anchor="middle">Avisos</text><text class="cr-sub cr-dest" x="330" y="365.1" font-size="12.5" text-anchor="middle">→ esperan al kit</text><text class="cr-sub" x="330" y="381.1" font-size="12.5" text-anchor="middle">lo que contesta</text><text class="cr-sub" x="330" y="397.1" font-size="12.5" text-anchor="middle">Claude</text></g>
<g data-nodo="vite" class=""><rect class="d-caja" x="12" y="496" width="116" height="92" rx="8"/><text class="cr-nom" x="70" y="530.1" font-size="15" text-anchor="middle">Vite</text><text class="cr-sub" x="70" y="549.1" font-size="12.5" text-anchor="middle">servidor de</text><text class="cr-sub" x="70" y="565.1" font-size="12.5" text-anchor="middle">desarrollo</text></g>
<g data-nodo="mod" class=""><rect class="d-caja" x="160" y="530" width="228" height="58" rx="8"/><text class="cr-nom" x="274" y="555.1" font-size="15" text-anchor="middle">Mod de la SF</text><text class="cr-sub" x="274" y="574.1" font-size="12.5" text-anchor="middle">une sf_proxy con el chat</text></g>
<g data-nodo="claude" class=""><rect class="d-caja" x="160" y="666" width="228" height="56" rx="8"/><text class="cr-nom" x="274" y="690.1" font-size="15" text-anchor="middle">Claude</text><text class="cr-sub" x="274" y="709.1" font-size="12.5" text-anchor="middle">cambia el código y contesta</text></g>
<g data-nodo="api" class=""><rect class="d-caja" x="12" y="836" width="58" height="52" rx="8"/><text class="cr-nom" x="41" y="867.6" font-size="15" text-anchor="middle">API</text></g>
<g data-nodo="codigo" class=""><rect class="d-caja" x="82" y="836" width="306" height="52" rx="8"/><text class="cr-nom" x="235" y="858.1" font-size="15" text-anchor="middle">Código</text><text class="cr-sub" x="235" y="877.1" font-size="12.5" text-anchor="middle">del frontal</text></g>
<g class="cr-et cr-t-mod" data-de="resto" data-a="app"><circle class="cr-num" cx="42" cy="135.5" r="9"/><text class="cr-n" x="42" y="140" font-size="11" text-anchor="middle">D</text><text class="cr-tx" x="57" y="140" font-size="12">Cambia</text></g>
<g class="cr-et cr-t-men" data-de="kit" data-a="proxy"><circle class="cr-num" cx="198" cy="135.5" r="9"/><text class="cr-n" x="198" y="140" font-size="11" text-anchor="middle">1</text><text class="cr-tx" x="213" y="140" font-size="12.5">Comentario</text></g>
<g class="cr-et cr-t-men" data-de="avisos" data-a="kit"><circle class="cr-num" cx="316" cy="135.5" r="9"/><text class="cr-n" x="316" y="140" font-size="11" text-anchor="middle">6</text><text class="cr-tx" x="331" y="140" font-size="12.5">Aviso</text></g>
<g class="cr-et cr-t-mod" data-de="vite" data-a="resto"><circle class="cr-num" cx="42" cy="455.5" r="9"/><text class="cr-n" x="42" y="460" font-size="11" text-anchor="middle">C</text><text class="cr-tx" x="57" y="460" font-size="12">Recarga</text></g>
<g class="cr-et cr-t-men" data-de="coment" data-a="mod"><circle class="cr-num" cx="198" cy="455.5" r="9"/><text class="cr-n" x="198" y="460" font-size="11" text-anchor="middle">2</text><text class="cr-tx" x="213" y="460" font-size="12.5">Comentario</text></g>
<g class="cr-et cr-t-men" data-de="mod" data-a="avisos"><circle class="cr-num" cx="314" cy="455.5" r="9"/><text class="cr-n" x="314" y="460" font-size="11" text-anchor="middle">5</text><text class="cr-tx" x="329" y="460" font-size="12.5">Aviso</text></g>
<g class="cr-et cr-t-men" data-de="mod" data-a="claude"><circle class="cr-num" cx="198" cy="626.5" r="9"/><text class="cr-n" x="198" y="631" font-size="11" text-anchor="middle">3</text><text class="cr-tx" x="213" y="631" font-size="12.5">Al chat</text></g>
<g class="cr-et cr-t-men" data-de="claude" data-a="mod"><circle class="cr-num" cx="294" cy="626.5" r="9"/><text class="cr-n" x="294" y="631" font-size="11" text-anchor="middle">4</text><text class="cr-tx" x="309" y="631" font-size="12.5">Contesta</text></g>
<g class="cr-et cr-t-mod" data-de="codigo" data-a="vite"><circle class="cr-num" cx="132" cy="765.5" r="9"/><text class="cr-n" x="132" y="770" font-size="11" text-anchor="middle">B</text><text class="cr-tx" x="147" y="770" font-size="12.5">Vite lo ve</text></g>
<g class="cr-et cr-t-mod" data-de="claude" data-a="codigo"><circle class="cr-num" cx="294" cy="765.5" r="9"/><text class="cr-n" x="294" y="770" font-size="11" text-anchor="middle">A</text><text class="cr-tx" x="309" y="770" font-size="12.5">Edita</text></g>
<g class="cr-et cr-t-fon" data-de="vite" data-a="api"><text class="cr-mono" x="48" y="692" font-size="11.0">/api</text></g>
</svg>
<figcaption>Comentas la aplicación y la ves cambiar sin hacer nada. Pulsa una pieza para ver qué hace, o recorre los dos caminos paso a paso.</figcaption>
<div class="d-fichas" hidden><div data-ficha="app" data-nombre="Aplicación"><p>Tu frontal React, servido por Vite a través de sf_proxy. No habla con el kit por red: comparten pestaña, pero van por separado. Cuando llega la recarga en caliente, cambia el componente sin recargar la página ni perder el estado.</p></div><div data-ficha="kit" data-nombre="Kit de comentarios"><p>El programa que sf_proxy mete en la página. Solo lee la página y solo habla con sf_proxy: le envía el comentario y le pregunta por los avisos cada 3 s (10 s con la pestaña oculta).</p></div><div data-ficha="proxy" data-nombre="sf_proxy"><p>Proceso propio, delante del servidor de desarrollo. Todo lo que sale del navegador entra por él y sale por uno de tres caminos, según la petición. Nunca empieza una comunicación hacia el kit.</p></div><div data-ficha="resto" data-nombre="Lo demás"><p>Páginas, código, imágenes, llamadas a <code>/api</code> sin la cabecera del kit y el websocket de la recarga. sf_proxy lo pasa a Vite; el websocket lo copia en los dos sentidos, sin leerlo.</p></div><div data-ficha="coment" data-nombre="Comentarios"><p>Las peticiones <code>POST /api/comentarios</code> con la cabecera <code>X-SF-Token</code>, que es lo que las distingue de las de la aplicación. sf_proxy las pasa al mod con una línea JSON por su salida.</p></div><div data-ficha="avisos" data-nombre="Avisos"><p>Lo que contesta Claude. El mod lo deja en sf_proxy (<code>/_mod/</code>) y sf_proxy lo guarda hasta que el kit lo pregunta con <code>GET /sf/estado</code>.</p></div><div data-ficha="vite" data-nombre="Vite"><p>El servidor de desarrollo del frontal. Sirve lo que pide la aplicación, lleva <code>/api</code> a la API y vigila el código: cuando cambia, manda la recarga en caliente por el websocket.</p></div><div data-ficha="mod" data-nombre="Mod de la SF"><p>La parte de la SF dentro de Claude Code. Arranca sf_proxy, lee sus líneas JSON, pone el comentario en el chat y le deja los avisos.</p></div><div data-ficha="claude" data-nombre="Claude"><p>Recibe el comentario en el chat, cambia el código y contesta con la herramienta <code>abrir_pagina</code>.</p></div><div data-ficha="api" data-nombre="API"><p>El back-end de la aplicación, que no cambia. Recibe de Vite las llamadas a <code>/api</code>.</p></div><div data-ficha="codigo" data-nombre="Código"><p>El código del frontal. Claude lo edita y Vite lo vigila.</p></div></div>
<div class="d-pasos" hidden><div data-paso-de="kit" data-paso-a="proxy">Mensajes, 1: escribes el comentario y el kit lo envía a sf_proxy.</div><div data-paso-de="proxy" data-paso-a="coment">El reparto: por su tipo de petición, sf_proxy sabe que es un comentario y no algo de la aplicación.</div><div data-paso-de="coment" data-paso-a="mod">Mensajes, 2: sf_proxy lo pasa al mod con una línea JSON.</div><div data-paso-de="mod" data-paso-a="claude">Mensajes, 3: el comentario llega al chat de Claude.</div><div data-paso-de="claude" data-paso-a="codigo">Modificaciones, A: Claude edita el código del frontal.</div><div data-paso-de="codigo" data-paso-a="vite">Modificaciones, B: Vite vigila el código y ve el cambio.</div><div data-paso-de="vite" data-paso-a="resto">Modificaciones, C: Vite manda la recarga por el websocket, que pasa por sf_proxy.</div><div data-paso-de="resto" data-paso-a="app">Modificaciones, D: la aplicación cambia sola, sin recargar la página.</div><div data-paso-de="claude" data-paso-a="mod">Mensajes, 4: Claude contesta con abrir_pagina.</div><div data-paso-de="mod" data-paso-a="avisos">Mensajes, 5: el mod deja el aviso en sf_proxy, que lo guarda.</div><div data-paso-de="avisos" data-paso-a="kit">Mensajes, 6: el kit pregunta cada 3 s y, si hay aviso, lo recoge y lo enseña.</div></div>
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
