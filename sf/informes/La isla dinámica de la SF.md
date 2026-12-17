---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Una píldora arriba en el centro de la pantalla; // por ella hablas con Claude, ves tus proyectos y sigues cada cambio.
subtitulo: Cómo se construye la isla de escritorio de la SF, con sf_proxy dentro, hasta la prueba piloto con ReHuse.
version: Versión 1.9 · 17/12/2026
estado: Propuesta · Tarea 551
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de diseño
pie: Informe de la tarea «Diseñar la isla dinámica de la SF» (551). Parte de las decisiones sobre la isla y sf_proxy (515 a 520), del código de sf_proxy (tools/sf_proxy.py), del mod (hooks/proxy.ts, avisos.ts, subagentes.ts, panel.tsx), del kit de los documentos, de la documentación de pywebview y de la de la línea de estado de Claude Code, y del repositorio de referencia dynamic-island (alexddios), leído como inspiración. Espera la decisión del propietario de la Software Factory.
---
# La isla dinámica de la SF

> **Alcance**
> El diseño de la isla entera y el camino para construirla. El caso principal es el del propietario: **Windows Home**, con las aplicaciones en contenedores Docker dentro de una máquina virtual de VirtualBox; macOS queda abierto. Cómo se comenta una aplicación React en marcha (el puntero en la página, el componente y su archivo, la recarga en caliente) es del informe «Comentar una aplicación web en marcha»: aquí se usa, no se repite.

## La idea | Un sitio fijo para hablar con Claude y ver todos tus proyectos | La idea {#idea}

**La isla es la aplicación de escritorio de la SF que convierte cada artefacto que genera la SF en un sitio desde el que hablar con su sesión de Claude**: un documento, un informe, una página de decisión o una aplicación en marcha. Desde él comentas un punto, contestas sus preguntas o pides un cambio, y ves la respuesta y el estado sin volver al terminal. Es además una píldora siempre encima, arriba en el centro de la pantalla, desde la que sigues cada cambio que pides en todos tus proyectos y gobiernas sus colas. Lleva dentro sf_proxy, el servidor que sirve esos artefactos.

**Lo que añade a lo de hoy.** Hoy un documento abierto por sf_proxy solo habla con la sesión que lo abrió, y solo mientras esa sesión vive: si se cierra, o se hace `/clear`, la página se queda sin nadie al otro lado. Con la isla, **cada artefacto sabe a qué proyecto y a qué sesión pertenece, y la isla enruta** lo que envía: a su sesión si vive, a otra del mismo proyecto si no, o abriendo una nueva. Cómo se conecta cada sesión, adónde va lo enviado sin sesión y si la isla abre sesiones son las tres preguntas que quedan abiertas ([la conexión](#p1), [lo enviado sin sesión](#p7) y [abrir y retomar](#p11)).

**El problema que resuelve es la dispersión.** Hoy cada proyecto vive en su terminal, con su sesión de Claude, su panel y sus páginas abiertas en el navegador. Con varios a la vez, saber cuál te está esperando, qué pediste y si ya está hecho obliga a ir de ventana en ventana, y un comentario puede quedarse sin respuesta sin que lo notes. La isla junta todo eso en **un solo sitio que no se mueve y no estorba**: pequeña mientras no pasa nada, y abierta solo cuando la necesitas.

#### Un día con la isla

- Enciendes el equipo y la isla ya está arriba: en gris, sin sesiones, con el uso de la suscripción de la semana.
- Abres ReHuse y la SF: aparecen dos puntos de color, uno por sesión.
- Abres el informe de diseño que dejó la SF ayer; su sesión de entonces ya no existe. Contestas dos de sus preguntas y comentas un párrafo: la isla lo lleva a la sesión de la SF que tienes abierta, y la respuesta de Claude aparece junto al párrafo.
- En el frontal de ReHuse señalas un botón y escribes «más pequeño» en la isla; llega al chat de ReHuse, pasa a «En curso» y, cuando la pantalla cambia sola, a «Resuelto».
- Mientras, la SF acaba una tarea: la isla crece un momento con «lista para probar», y desde ella la activas sin buscar su terminal.
- A media tarde, la barra de energía de cinco horas va en rojo: decides dejar lo pesado para después del reinicio, que la isla te dice a qué hora es.

**Se distingue del panel** en que el panel vive dentro de una sesión de Claude Code y ve su proyecto, mientras que la isla vive fuera, en el escritorio, y ve todos a la vez. Los dos lanzan las mismas acciones de la cola y conviven; la isla añade el canal con Claude, el monitor de cambios, las páginas y el uso.

<p class="idea-clave" style="margin:1.2em 0;text-align:center"><span style="display:inline-block;background:#ede4fb;color:#4b1d8f;border:1px solid #7b2cbf;border-radius:999px;padding:.45em 1.1em;font-weight:600;line-height:1.4">La idea clave · Un solo sitio, fuera de las sesiones, para hablar con Claude desde todo lo que genera la SF y ver todos tus proyectos</span></p>

<p style="font-size:.9em;color:var(--texto-suave)">El chip se escribe en HTML: el kit de los documentos aún no tiene un chip con color libre; se propone en las tareas («Un chip de color libre en el kit de los documentos»).</p>

## Cómo se verá y cómo se sentirá | Una píldora quieta que crece cuando hace falta | Aspecto {#aspecto}

**La isla se siente como parte del escritorio, no como otra ventana**: una píldora negra arriba en el centro, quieta y pequeña mientras no pasa nada, que crece hacia abajo con un muelle cuando algo llega y vuelve sola. Lleva el HUD táctico decidido (decisión 522): filetes finos con chaflán, cifras monoespaciadas, el color de cada proyecto como un neón fino y la suscripción como barras de energía. Nunca roba el foco: lo que llega se ve, y lo coges cuando quieres. Las dos pantallas son maquetas propias: ReHuse sale en su pantalla «Ejercicios», reproducida desde su código (colores, menú, cabecera y fichas), con nombres de ejercicios de su catálogo, un usuario ficticio y sin sus logos ni fotos.

::: columnas
<figure class="maqueta vertical" role="img" aria-label="Escritorio de 1920 × 1080 a escala con ReHuse abierta en Ejercicios y la isla en reposo arriba en el centro, de 240 × 36 px; debajo, la píldora a tamaño real" style="margin:0">
<div style="container-type:inline-size;border:4px solid #2a2f35;border-radius:8px">
<div aria-hidden="true" data-escala="pantalla" style="--u:calc(100cqw / 1920);position:relative;aspect-ratio:16/9;overflow:hidden;background:linear-gradient(160deg,#1c2b3a,#0e1720)">
<div style="position:absolute;left:calc(var(--u)*260);top:calc(var(--u)*90);width:calc(var(--u)*1400);height:calc(var(--u)*860);background:#fff;border-radius:calc(var(--u)*8);overflow:hidden;box-shadow:0 calc(var(--u)*8) calc(var(--u)*30) rgba(0,0,0,.5);font-family:Assistant,system-ui,sans-serif;color:rgb(31,41,55)">
<div style="height:calc(var(--u)*32);background:#e9ecef;display:flex;align-items:center;padding:0 calc(var(--u)*12);font-size:calc(var(--u)*12);color:#33414b">ReHuse · https://localhost/ejercicios</div>
<div style="display:flex;height:calc(var(--u)*828)">
<div style="width:calc(var(--u)*320);flex:none;background:linear-gradient(rgb(0,97,91),rgb(146,216,212));color:#fff"><div style="text-align:center;padding:calc(var(--u)*16) 0"><div style="font-size:calc(var(--u)*48);line-height:1">●</div><div style="font-size:calc(var(--u)*20)">Ana Ruiz</div><div style="font-size:calc(var(--u)*14);opacity:.85">Fisioterapeuta</div></div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(0,97,91);color:#fff">Historias clínicas</div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(0,97,91);color:#fff">Datos de pacientes</div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(0,97,91);color:#fff">Plantillas</div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(215,238,235);color:rgb(0,97,91)">Ejercicios</div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(0,97,91);color:#fff">Etiquetas</div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(0,97,91);color:#fff">Categorías de etiquetas</div></div>
<div style="flex:1;position:relative;overflow:hidden">
<div style="position:absolute;right:calc(var(--u)*-250);bottom:calc(var(--u)*-250);width:calc(var(--u)*600);height:calc(var(--u)*600);border-radius:50%;background:rgb(215,238,235)"></div>
<div style="height:calc(var(--u)*80);background:rgb(0,114,107);color:#fff;display:flex;align-items:center;justify-content:center;font-size:calc(var(--u)*30);font-weight:700">Ejercicios</div>
<div style="position:relative;padding:calc(var(--u)*8) calc(var(--u)*24)">
<div style="display:flex;justify-content:flex-end;align-items:center;gap:calc(var(--u)*8);height:calc(var(--u)*60);font-size:calc(var(--u)*14);color:rgb(0,97,91)"><span>☐ Ver archivados</span><span style="display:inline-flex;align-items:center;height:calc(var(--u)*44);padding:0 calc(var(--u)*24);background:rgb(0,114,107);color:#fff;font-weight:700;font-size:calc(var(--u)*16);border-radius:calc(var(--u)*6)">+ Añadir ejercicio</span></div>
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:calc(var(--u)*24);font-size:calc(var(--u)*14);color:rgb(75,85,99)"><span style="display:flex;align-items:center;gap:calc(var(--u)*8)">Columnas <span style="display:inline-flex;align-items:center;justify-content:center;width:calc(var(--u)*44);height:calc(var(--u)*44);border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*6);font-weight:700;color:rgb(0,97,91)">1</span><span style="display:inline-flex;align-items:center;justify-content:center;width:calc(var(--u)*44);height:calc(var(--u)*44);border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*6);font-weight:700;color:rgb(0,97,91)">2</span><span style="display:inline-flex;align-items:center;justify-content:center;width:calc(var(--u)*44);height:calc(var(--u)*44);border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*6);font-weight:700;background:rgb(215,238,235);color:rgb(0,97,91)">3</span></span><span style="color:rgb(0,97,91)">128 ejercicios</span></div>
<div style="display:flex;gap:calc(var(--u)*24)"><div style="flex:1;min-width:0;border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*12);background:#fff;overflow:hidden"><div style="display:flex;justify-content:space-between;align-items:center;min-height:calc(var(--u)*56);padding:0 calc(var(--u)*12);font-size:calc(var(--u)*16);font-weight:700;text-transform:uppercase;color:rgb(31,41,55)"><span>Abducción de hombros</span><span style="color:rgb(75,85,99)">⋮</span></div><div style="height:calc(var(--u)*170);background:linear-gradient(135deg,#e6f3f1,#c9e4e0)"></div></div><div style="flex:1;min-width:0;border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*12);background:#fff;overflow:hidden"><div style="display:flex;justify-content:space-between;align-items:center;min-height:calc(var(--u)*56);padding:0 calc(var(--u)*12);font-size:calc(var(--u)*16);font-weight:700;text-transform:uppercase;color:rgb(31,41,55)"><span>Abrazo del oso con goma elástica</span><span style="color:rgb(75,85,99)">⋮</span></div><div style="height:calc(var(--u)*170);background:linear-gradient(135deg,#e6f3f1,#c9e4e0)"></div></div><div style="flex:1;min-width:0;border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*12);background:#fff;overflow:hidden"><div style="display:flex;justify-content:space-between;align-items:center;min-height:calc(var(--u)*56);padding:0 calc(var(--u)*12);font-size:calc(var(--u)*16);font-weight:700;text-transform:uppercase;color:rgb(31,41,55)"><span>Activación aductores</span><span style="color:rgb(75,85,99)">⋮</span></div><div style="height:calc(var(--u)*170);background:linear-gradient(135deg,#e6f3f1,#c9e4e0)"></div></div></div>
</div></div></div></div>
<div data-escala="isla" style="position:absolute;top:calc(var(--u)*8);left:50%;transform:translateX(-50%);width:calc(var(--u)*240);height:calc(var(--u)*36);box-sizing:border-box;background:#000;border:calc(var(--u)*1) solid #2bd4c8;border-radius:calc(var(--u)*18);padding:calc(var(--u)*6) calc(var(--u)*14)"><div style="display:flex;justify-content:space-between;align-items:center;height:100%;font-family:ui-monospace,Consolas,monospace;font-size:calc(var(--u)*12);color:#e6edf3"><span style="color:#2bd4c8">● ReHuse</span><span><span style="color:#f5b041">●</span> <span style="color:#7ee787">●</span></span><span style="letter-spacing:calc(var(--u)*1);color:#7ee787">▮▮▮▮▯</span></div></div>
<div style="position:absolute;left:0;right:0;bottom:0;height:calc(var(--u)*48);background:#202020;display:flex;align-items:center;justify-content:center;gap:calc(var(--u)*10)"><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:#3c8dde;border-radius:calc(var(--u)*3)"></span><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:#666;border-radius:calc(var(--u)*3)"></span><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:rgb(0,114,107);border-radius:calc(var(--u)*3)"></span></div>
</div></div>
<p style="margin:.6em 0 .2em;font-size:.85em;color:var(--texto-suave)">Ampliación, a tamaño real (240 × 36 px):</p>
<div style="width:240px;max-width:100%;height:36px;box-sizing:border-box;background:#000;border:1px solid #2bd4c8;border-radius:18px;padding:6px 14px;box-shadow:0 0 6px rgba(43,212,200,.45)"><div style="display:flex;justify-content:space-between;align-items:center;height:100%;font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#e6edf3"><span style="color:#2bd4c8">● ReHuse</span><span><span style="color:#f5b041">●</span> <span style="color:#7ee787">●</span></span><span style="letter-spacing:1px;color:#7ee787">▮▮▮▮▯</span></div></div>
<figcaption>En reposo: la píldora arriba en el centro, con el led de Claude y el proyecto actual (ReHuse, la ventana de delante), un punto por sesión y la energía de la suscripción. No tapa nada ni toma el foco.</figcaption>
</figure>
|||
<figure class="maqueta vertical" role="img" aria-label="El mismo escritorio con la isla crecida a una franja de 440 × 86 px con un aviso: SoftwareFactory, tarea 551 lista para probar, con Activar; debajo, la franja a tamaño real" style="margin:0">
<div style="container-type:inline-size;border:4px solid #2a2f35;border-radius:8px">
<div aria-hidden="true" data-escala="pantalla" style="--u:calc(100cqw / 1920);position:relative;aspect-ratio:16/9;overflow:hidden;background:linear-gradient(160deg,#1c2b3a,#0e1720)">
<div style="position:absolute;left:calc(var(--u)*260);top:calc(var(--u)*90);width:calc(var(--u)*1400);height:calc(var(--u)*860);background:#fff;border-radius:calc(var(--u)*8);overflow:hidden;box-shadow:0 calc(var(--u)*8) calc(var(--u)*30) rgba(0,0,0,.5);font-family:Assistant,system-ui,sans-serif;color:rgb(31,41,55)">
<div style="height:calc(var(--u)*32);background:#e9ecef;display:flex;align-items:center;padding:0 calc(var(--u)*12);font-size:calc(var(--u)*12);color:#33414b">ReHuse · https://localhost/ejercicios</div>
<div style="display:flex;height:calc(var(--u)*828)">
<div style="width:calc(var(--u)*320);flex:none;background:linear-gradient(rgb(0,97,91),rgb(146,216,212));color:#fff"><div style="text-align:center;padding:calc(var(--u)*16) 0"><div style="font-size:calc(var(--u)*48);line-height:1">●</div><div style="font-size:calc(var(--u)*20)">Ana Ruiz</div><div style="font-size:calc(var(--u)*14);opacity:.85">Fisioterapeuta</div></div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(0,97,91);color:#fff">Historias clínicas</div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(0,97,91);color:#fff">Datos de pacientes</div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(0,97,91);color:#fff">Plantillas</div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(215,238,235);color:rgb(0,97,91)">Ejercicios</div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(0,97,91);color:#fff">Etiquetas</div><div style="height:calc(var(--u)*48);display:flex;align-items:center;justify-content:center;border-bottom:calc(var(--u)*1) solid rgba(255,255,255,.3);font-size:calc(var(--u)*16);background:rgb(0,97,91);color:#fff">Categorías de etiquetas</div></div>
<div style="flex:1;position:relative;overflow:hidden">
<div style="position:absolute;right:calc(var(--u)*-250);bottom:calc(var(--u)*-250);width:calc(var(--u)*600);height:calc(var(--u)*600);border-radius:50%;background:rgb(215,238,235)"></div>
<div style="height:calc(var(--u)*80);background:rgb(0,114,107);color:#fff;display:flex;align-items:center;justify-content:center;font-size:calc(var(--u)*30);font-weight:700">Ejercicios</div>
<div style="position:relative;padding:calc(var(--u)*8) calc(var(--u)*24)">
<div style="display:flex;justify-content:flex-end;align-items:center;gap:calc(var(--u)*8);height:calc(var(--u)*60);font-size:calc(var(--u)*14);color:rgb(0,97,91)"><span>☐ Ver archivados</span><span style="display:inline-flex;align-items:center;height:calc(var(--u)*44);padding:0 calc(var(--u)*24);background:rgb(0,114,107);color:#fff;font-weight:700;font-size:calc(var(--u)*16);border-radius:calc(var(--u)*6)">+ Añadir ejercicio</span></div>
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:calc(var(--u)*24);font-size:calc(var(--u)*14);color:rgb(75,85,99)"><span style="display:flex;align-items:center;gap:calc(var(--u)*8)">Columnas <span style="display:inline-flex;align-items:center;justify-content:center;width:calc(var(--u)*44);height:calc(var(--u)*44);border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*6);font-weight:700;color:rgb(0,97,91)">1</span><span style="display:inline-flex;align-items:center;justify-content:center;width:calc(var(--u)*44);height:calc(var(--u)*44);border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*6);font-weight:700;color:rgb(0,97,91)">2</span><span style="display:inline-flex;align-items:center;justify-content:center;width:calc(var(--u)*44);height:calc(var(--u)*44);border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*6);font-weight:700;background:rgb(215,238,235);color:rgb(0,97,91)">3</span></span><span style="color:rgb(0,97,91)">128 ejercicios</span></div>
<div style="display:flex;gap:calc(var(--u)*24)"><div style="flex:1;min-width:0;border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*12);background:#fff;overflow:hidden"><div style="display:flex;justify-content:space-between;align-items:center;min-height:calc(var(--u)*56);padding:0 calc(var(--u)*12);font-size:calc(var(--u)*16);font-weight:700;text-transform:uppercase;color:rgb(31,41,55)"><span>Abducción de hombros</span><span style="color:rgb(75,85,99)">⋮</span></div><div style="height:calc(var(--u)*170);background:linear-gradient(135deg,#e6f3f1,#c9e4e0)"></div></div><div style="flex:1;min-width:0;border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*12);background:#fff;overflow:hidden"><div style="display:flex;justify-content:space-between;align-items:center;min-height:calc(var(--u)*56);padding:0 calc(var(--u)*12);font-size:calc(var(--u)*16);font-weight:700;text-transform:uppercase;color:rgb(31,41,55)"><span>Abrazo del oso con goma elástica</span><span style="color:rgb(75,85,99)">⋮</span></div><div style="height:calc(var(--u)*170);background:linear-gradient(135deg,#e6f3f1,#c9e4e0)"></div></div><div style="flex:1;min-width:0;border:calc(var(--u)*1) solid rgb(0,114,107);border-radius:calc(var(--u)*12);background:#fff;overflow:hidden"><div style="display:flex;justify-content:space-between;align-items:center;min-height:calc(var(--u)*56);padding:0 calc(var(--u)*12);font-size:calc(var(--u)*16);font-weight:700;text-transform:uppercase;color:rgb(31,41,55)"><span>Activación aductores</span><span style="color:rgb(75,85,99)">⋮</span></div><div style="height:calc(var(--u)*170);background:linear-gradient(135deg,#e6f3f1,#c9e4e0)"></div></div></div>
</div></div></div></div>
<div data-escala="isla" style="position:absolute;top:calc(var(--u)*8);left:50%;transform:translateX(-50%);width:calc(var(--u)*440);height:calc(var(--u)*86);box-sizing:border-box;background:#000;border:calc(var(--u)*1) solid #7ee787;border-radius:calc(var(--u)*18);padding:calc(var(--u)*6) calc(var(--u)*14)"><div style="display:flex;justify-content:space-between;align-items:center;height:calc(var(--u)*22);font-family:ui-monospace,Consolas,monospace;font-size:calc(var(--u)*12);color:#e6edf3"><span style="color:#2bd4c8">● ReHuse</span><span><span style="color:#f5b041">●</span> <span style="color:#7ee787">●</span></span><span style="letter-spacing:calc(var(--u)*1);color:#7ee787">▮▮▮▮▯</span></div><div style="border-top:1px solid #30404d;margin-top:calc(var(--u)*6);padding-top:calc(var(--u)*8);display:flex;justify-content:space-between;align-items:center;gap:calc(var(--u)*8);font-family:ui-monospace,Consolas,monospace;font-size:calc(var(--u)*12);color:#e6edf3;white-space:nowrap"><span><span style="color:#7ee787">▌</span>SoftwareFactory · 551 lista para probar</span><span style="border:1px solid #7ee787;color:#7ee787;padding:calc(var(--u)*2) calc(var(--u)*8)">ACTIVAR</span></div></div>
<div style="position:absolute;left:0;right:0;bottom:0;height:calc(var(--u)*48);background:#202020;display:flex;align-items:center;justify-content:center;gap:calc(var(--u)*10)"><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:#3c8dde;border-radius:calc(var(--u)*3)"></span><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:#666;border-radius:calc(var(--u)*3)"></span><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:rgb(0,114,107);border-radius:calc(var(--u)*3)"></span></div>
</div></div>
<p style="margin:.6em 0 .2em;font-size:.85em;color:var(--texto-suave)">Ampliación, a tamaño real (440 × 86 px):</p>
<div style="width:440px;max-width:100%;height:86px;box-sizing:border-box;background:#000;border:1px solid #7ee787;border-radius:18px;padding:6px 14px;box-shadow:0 0 8px rgba(126,231,135,.5)"><div style="display:flex;justify-content:space-between;align-items:center;height:22px;font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#e6edf3"><span style="color:#2bd4c8">● ReHuse</span><span><span style="color:#f5b041">●</span> <span style="color:#7ee787">●</span></span><span style="letter-spacing:1px;color:#7ee787">▮▮▮▮▯</span></div><div style="border-top:1px solid #30404d;margin-top:6px;padding-top:8px;display:flex;justify-content:space-between;align-items:center;gap:8px;font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#e6edf3;white-space:nowrap"><span><span style="color:#7ee787">▌</span>SoftwareFactory · 551 lista para probar</span><span style="border:1px solid #7ee787;color:#7ee787;padding:2px 8px">ACTIVAR</span></div></div>
<figcaption>Con un aviso: crece hacia abajo con un muelle, enseña lo que llega con el color de su proyecto y vuelve sola a los pocos segundos, sin robar el foco.</figcaption>
</figure>
:::

**Las dos pantallas están a escala real**: un monitor de 1920 × 1080 px a escala 100 %, reducido entero con el mismo factor (el ancho de la columna entre 1920: 0,31 en el escritorio de este informe y 0,18 en un móvil de 390 px; medido en la página, la isla sale a 240,0 × 36,0 y 440,0 × 86,0 px de la pantalla de referencia). Dentro, la píldora en reposo mide 240 × 36 px, la franja de aviso 440 × 86 px, la barra de tareas 48 px de alto y la ventana de ReHuse 1400 × 860 px, con su menú de 320 px y su cabecera de 80 px, como en su código. A esa escala la isla apenas se lee, que es lo que se busca: ocupa una octava parte del ancho y no tapa nada; por eso cada pantalla lleva debajo su ampliación a tamaño real. En el móvil, las dos columnas se apilan.

La isla abierta y el comentario sobre una aplicación se detallan más abajo, en [La interfaz](#interfaz) y en [El canal y el pulso](#canal).

#### Lo que se ve y se siente

Esto no es lo que la isla hace, sino cómo se comporta: dónde está, cómo crece, cómo avisa y cómo se aparta.

| Experiencia | Cómo es | Cuándo |
| --- | --- | --- |
| [Píldora arriba en el centro](#interfaz) | Siempre encima, sin tomar el foco, con el led, las sesiones, lo que espera y la energía | Piloto |
| [Avisos en franja](#interfaz) | Crece hacia abajo con un muelle para enseñar lo que llega y vuelve sola | Piloto |
| [Seguir al propietario](#pantallas) | Pasa a la pantalla del ratón o de la ventana activa | Después |
| [Plegarse ante pantalla completa](#pantallas) | Se queda en una raya de 2 px si algo la tapa | Después |
| [Atajo global](#atajos) | Abre la isla desde cualquier ventana para escribir | Después |
| [Abrir y cerrar](#ajustes) | Se abre con un clic o al pasar el ratón; se cierra al salir el ratón tras unos segundos, nunca mientras escribes | Piloto con clic; después, a elegir |
| [El monitor al pasar el ratón](#vista-rapida) | Pasar el ratón por los puntos de sesión despliega el monitor en pequeño bajo la píldora, sin abrir la vista completa; se va al salir | Después |
| [Duración de los avisos](#ajustes) | Cuánto se queda la franja antes de volver, y si avisa | Después |
| [Luz de «Claude ha acabado»](#ajustes) | Un brillo del color del estado durante unos segundos | Piloto |
| [Atravesar clics y No molestar](#ajustes) | Deja pasar el ratón un rato; silencia avisos y confeti, y lo que llega espera en la Bandeja | Después |
| [Estética HUD táctico](#estetica) | Neón por proyecto, barras de energía, brillo de estado y confeti | Piloto lo básico; después, completa |
| [Acento y confeti](#ajustes) | El color de acento de la isla y el confeti al resolverse un cambio | Después |
| [Reloj](#ajustes) | 24 horas, con o sin segundos | Después |
| [Accesibilidad](#accesibilidad) | Teclado, contraste, lector de pantalla y movimiento reducido | Piloto |

## Qué hace la primera versión | La lista de funcionalidades, una por línea | Funcionalidades {#funcionalidades}

**La primera versión completa de la isla hace lo de esta lista**; cómo se ve y cómo se comporta mientras lo hace (dónde está, cómo crece y avisa, sus ajustes de experiencia) está en [Cómo se verá y cómo se sentirá](#aspecto). Va una funcionalidad por línea, con el enlace al apartado que la describe. «Piloto» es lo que lleva ya la isla de la sesión para la prueba piloto con ReHuse; «Después», lo que llega con la isla del equipo y las tareas siguientes. Cuando una funcionalidad depende de una pregunta abierta, se dice cuál. **Hablar con Claude desde cada artefacto no está en la lista**: es un pilar de [La idea](#idea) y se diseña en [El canal y el pulso](#canal), con su estado, confirmar o reabrir, y el enrutado de lo enviado sin sesión. Dos cosas de ese canal solo están en su apartado: los encargos escritos en la isla y la Bandeja con las preguntas de Claude. Lo que era gestión (proyectos y sesiones, frontal de la cola, cambios) se resume en **Panel de la SF**, y el uso de la suscripción queda repartido entre el pulso y el diagnóstico de la línea de estado.

### El monitor de los proyectos activos

| Funcionalidad | Qué hace | Cuándo |
| --- | --- | --- |
| [El monitor de los proyectos activos](#vista-rapida) | Lo que la isla enseña por defecto: el pulso y una línea por proyecto activo con su estado resumido; en pequeño al pasar el ratón, entero al abrirla | Piloto, su proyecto; todos, después · pregunta 1 |
| [El pulso](#pulso) | Seis cifras de un vistazo: suscripción de 5 h y 7 días (con su reinicio), proyectos con sesión viva, tareas en curso, subagentes trabajando, lo que te espera y cambios sin resolver | Piloto, lo de su sesión; de todas y la suscripción, después · pregunta 1 |
| [El foco de cada sesión](#foco) | En la línea de cada proyecto, la tarea en la que está el propietario, con su número y título corto, o nada si no hay | Piloto, el de su sesión; el de todas, después · pregunta 1 |
| [Activar un proyecto](#activar) | Elegirlo en el monitor para que sea el actual: lo enviado va a él, sus avisos se destacan y su terminal viene al frente; sin sesión, la abre | Después · preguntas 11 y 12 |

### Panel de la SF

La isla lleva dentro el panel de la SF, para todos los proyectos a la vez, con sus acciones ejecutadas en la sesión de cada proyecto (decisión 526). El detalle está en [La isla, frontal de la cola](#panel) y en [Proyectos y suscripción](#proyectos).

| Funcionalidad | Qué hace | Cuándo |
| --- | --- | --- |
| [Fichas de los proyectos](#proyectos) | Cada proyecto con sus sesiones, tareas, subagentes, lo que te espera y los cambios sin resolver; y los recientes sin sesión | Después · pregunta 1 |
| [Acciones de la cola](#panel) | Las del panel, con sus confirmaciones, en la sesión del proyecto; sin sesión, abre una y se la entrega | Después · preguntas 1, 7 y 11 |
| [Nueva sesión y retomar](#nueva-sesion) | Abrir o retomar una sesión de Claude Code en un terminal | Después · pregunta 11 |

### sf_proxy y páginas

| Funcionalidad | Qué hace | Cuándo |
| --- | --- | --- |
| [Documentos de la SF](#sf-proxy) | Los sirve, conectados y comentables, como hoy | Piloto |
| [Aplicaciones por su dirección](#sf-proxy) | Cada aplicación en `<aplicación>.localhost`, con el puntero dentro | Piloto |
| [Páginas abiertas](#vista-abierta) | Lista para reabrir, copiar la dirección o cerrar | Después |
| [Sin ventana](#sf-proxy) | Si falta la ventana, sigue sirviendo con sf_proxy | Piloto |

### Arranque y ajustes

| Funcionalidad | Qué hace | Cuándo |
| --- | --- | --- |
| [Arranque con Windows](#sf-proxy) | Está siempre, aunque no haya sesiones | Después |
| [Ajustes de funcionamiento](#ajustes) | El terminal para abrir sesiones, el puerto de sf_proxy y los proyectos ocultos | Después |
| [Diagnóstico de la línea de estado](#suscripcion) | Dice por qué faltan los datos de la suscripción y configura la línea de estado con tu OK | Después |

## La arquitectura de la solución | Una sola pieza del escritorio que sirve, enruta y sigue todo | Arquitectura {#arquitectura}

La isla es **un solo proceso del escritorio, en Python con una ventana web (pywebview)**, que **arranca con Windows** y está siempre presente, con tres partes: la **ventana**, una píldora anclada arriba en el centro de la pantalla que crece hacia abajo; **sf_proxy**, que pasa a vivir en ella con un solo puerto para los documentos y las aplicaciones; y el **monitor**, que guarda el registro de lo que va y viene entre el propietario y Claude, con su estado, sabe qué sesiones de Claude Code están vivas y en qué andan, y de todo eso da solo **el pulso**: unas pocas cifras de un vistazo.

Cada sesión de Claude se conecta a la isla por un **enlace**: un hijo pequeño del mod que le pasa las líneas, como hoy hace sf_proxy con el mod, y muere con la sesión. Por él van al chat los comentarios, las respuestas y los encargos, y vuelven los acuses, los avisos de Claude y los datos de la sesión (tareas en curso, subagentes, lo que espera al propietario). **El uso de la suscripción sale de la línea de estado de Claude Code**, la única fuente documentada que lo da, con un envoltorio que deja el último valor a la isla.

El camino a la **prueba piloto con ReHuse** sigue las dos etapas del informe «Comentar una aplicación web en marcha»: primero una isla por sesión, que el mod lanza como hoy lanza sf_proxy, y después la isla del equipo, con el enlace. Antes, una tarea corta de comprobaciones despeja lo que no se sabe aún (la píldora transparente en Windows Home, un proceso que sobreviva a la sesión, la cookie de ReHuse en un nombre `.localhost`). El propietario ha decidido ocho preguntas (tecnología, estética, uso, arranque, pantalla, panel, atajo y sin ventana): la más grande, que **la isla es también el frontal de la cola**, con acciones que se ejecutan en la sesión de cada proyecto ([La isla, frontal de la cola](#panel)). Quedan **cuatro preguntas abiertas**: cómo se conecta cada sesión, adónde va lo enviado sin sesión, si la isla abre sesiones y qué hace activar un proyecto; las tres primeras se tocan ahora, porque una acción de la cola sobre un proyecto sin sesión las necesita. Salen **siete tareas**, y este diseño alimenta otras dos que ya propone aquel informe. La isla de referencia que propuso el propietario, dynamic-island, confirma el camino de la suscripción y aporta la forma de moverse de la píldora ([Lo que tomamos de dynamic-island](#referencia)).

![](diagramas/isla-sf-piezas.diagrama)

## Punto de partida | Lo decidido y lo que hay hoy | Partida {#partida}

**Seis decisiones fijan el marco**, y el código de hoy da casi todas las piezas. La isla es una aplicación de escritorio, no una capa en la página (516); es el canal con Claude y el monitor de los cambios (518); sf_proxy pasa a vivir en ella (519) con un solo puerto y enrutamiento (517), sin que una sesión pise las páginas de otra (515); y muestra los proyectos con Claude en marcha y la suscripción, con estética gamer, arriba en el centro (520).

| Pieza de hoy | Qué hace | Qué pasa con ella |
| --- | --- | --- |
| `tools/sf_proxy.py` | Servidor de una sesión, hijo del mod, solo en `127.0.0.1`: sirve cada página con un token, numera sus peticiones y las pasa al mod por la salida estándar | Su código pasa a la isla casi entero; las rutas no cambian |
| `hooks/proxy.ts` | Lanza sf_proxy, pone cada petición en el chat como mensaje del propietario (`encargarAClaude`), acusa dónde quedó y avisa a la página al empezar y acabar el turno | Lanza el enlace en vez de sf_proxy; el resto sigue igual |
| `hooks/subagentes.ts`, `foco.ts` | Saben qué subagentes viven o han acabado, el foco y los turnos | Son la fuente de los datos de cada sesión |
| Kit de los documentos | Comentarios y respuestas en la columna de herramientas, con su estado | Sigue igual al principio; pasa a la isla después de la prueba piloto |
| Panel `/sf` | La cola de la sesión dentro de Claude Code | Se queda; la isla no lo sustituye |

**El informe «Comentar una aplicación web en marcha» (versión 1.5) ya diseñó la isla para comentar una aplicación**, y este diseño lo toma tal cual: en la página solo queda el **puntero**, que resalta y recoge el elemento; la isla escribe, envía y sigue el estado; los dos hablan con sf_proxy por un canal de eventos; «Resuelto» llega cuando sf_proxy ve pasar la recarga en caliente; cada aplicación entra por una dirección fija, `<aplicación>.localhost:<puerto>`; y se llega a la isla **en dos etapas**, primero la de la sesión y después la del equipo. Sus preguntas sobre la isla (la tecnología, el atajo, varias sesiones, las tareas, el arranque y qué pasa sin ventana) pasaron a esta tarea y se retoman aquí, cada una en su sitio. Dos siguen abiertas allí y no se repiten: cómo distingue sf_proxy cada aplicación en el puerto único y cómo se llega de sf_proxy de hoy a la isla.

## Lo que tomamos de dynamic-island | Una isla de referencia, como inspiración | Referencia {#referencia}

**dynamic-island** (repositorio `alexddios/dynamic-island` en GitHub) es una isla para el escritorio KDE Plasma en Linux, hecha con QML (Qt 6) y Python, anclada en el borde superior de la pantalla, con el estado y el uso de Claude Code, música, notas, calendario, portapapeles, avisos y sistema. Se leyó su README, su ventana (`island.qml`), su pestaña de Claude y su recogida de datos. **Es una inspiración, no una dependencia**: no se instala ni se copia nada, y además **no tiene licencia**, así que su código no se puede adaptar sin permiso de su autor; solo se toman ideas.

::: tarjetas 2

### Lo que sí {color=verde icono=check}

- **La forma de moverse**: el ancho y el alto cambian con un muelle (rebota un poco al crecer y al encoger), y al pasar el ratón la píldora se ensancha unos píxeles.
- **El aviso como franja**: lo que llega se enseña como una franja de unos 440 × 86 px, en cola y con una pausa entre uno y otro, sin abrir la isla.
- **Plegarse cuando algo la tapa**: si una ventana a pantalla completa ocupa su sitio, sube y deja 2 px; reaparece al acercar el ratón.
- **El teclado, solo abierta**: cerrada no recibe teclas; abierta, sí.
- **Los estados de Claude**: trabajando (con el tiempo que lleva), esperando (con lo que necesita) y hecho, con un brillo del color del estado y un confeti breve al acabar: el toque gamer.
- **La línea de estado, sin pisar la del usuario**: la configura fusionando el ajuste, no instala la suya si ya hay otra, y explica por qué no hay datos (sin línea de estado, otra distinta, nunca ha corrido, sin límites).

### Lo que no {color=error icono=aviso}

- **Su técnica de ventana**: usa una capa de Wayland propia de Plasma (layer-shell) y un script de KWin; no existe en Windows.
- **Leer archivos internos de Claude Code**: saca las sesiones vivas de `~/.claude/sessions/*.json` (con su estado «busy» o «waiting») y el consumo de las conversaciones guardadas. En este equipo esos archivos existen, pero no están documentados y pueden cambiar con cualquier versión: aquí, como mucho, un complemento para ver sesiones sin la SF.
- **Preguntar el uso con `claude -p /usage`** y leer su salida de texto cuando no hay línea de estado: no está documentado y depende del formato de la pantalla.
- **Música, notas, calendario, portapapeles y sistema**: no son de la SF.

:::

**De su vista abierta**, que el propietario mandó en dos capturas (la pestaña de Claude y los ajustes), sirve la disposición: navegación por secciones a la izquierda, tarjetas a la derecha y una franja arriba con la hora y las píldoras de estado. También sirven tal cual el **ritmo de uso** con dos barras, los **proyectos como fichas** (clic para continuar, clic derecho para una sesión nueva), «**Nueva sesión**» y «**Retomar la última**» y casi todos sus **ajustes**. No sirven la **actividad de 7 días** como mapa de 7 × 24 (el monitor aquí es solo el [pulso](#pulso)), la música, las notas, el calendario, las apps, el portapapeles ni el sistema, ni los tokens y mensajes de hoy, que saca de archivos internos de Claude Code. Su ritmo de uso dice «Claude Code no dice cuándo se reinicia»; la línea de estado sí lo da (`resets_at`). Se recoge en [La vista abierta](#interfaz).

**Cambia poco de las recomendaciones.** La tecnología sigue en Python con una ventana web: QML encaja con su escritorio, pero en Windows sería PySide6, más pesado y sin reutilizar el HTML de la SF (ver [la pregunta de la tecnología](#p2)). La estética recomendada gana su brillo de estado y el confeti, y la interfaz, el muelle, la franja de avisos y el plegado.

## La interfaz | Una píldora arriba en el centro que crece hacia abajo | Interfaz {#interfaz}

**En reposo es una píldora de unos 240 × 36 px, anclada arriba en el centro de su pantalla**, siempre encima y sin tomar el foco, como la Dynamic Island. Enseña de un vistazo un led de conexión, **un punto por sesión viva** en el color de su proyecto, cuántas cosas esperan al propietario y una barra de energía con lo que queda de la ventana de cinco horas de la suscripción: es **el pulso en mínimo**, y el resto sale al pasar el ratón (el [monitor](#vista-rapida)) o al abrirla. El nombre de la izquierda es el del **proyecto actual**. Solo crece cuando hace falta, y siempre hacia abajo, **con un muelle**: rebota un poco al crecer y al encoger, y al pasar el ratón se ensancha unos píxeles. Un aviso sale como una franja de unos 440 × 86 px, en cola si llegan varios. **Es una sola píldora para todas las sesiones**, agrupadas por proyecto, como pide la decisión «La isla muestra los proyectos con Claude en marcha y la suscripción…» (520); cada envío sigue yendo a la sesión que toca.

![](diagramas/isla-sf-estados.diagrama)

### La vista abierta {: #vista-abierta}

**Abierta, la isla crece hacia abajo hasta un panel ancho, de unos 960 × 520 px**, con la navegación por secciones a la izquierda y tarjetas a la derecha, como la vista abierta de dynamic-island; en pantallas de menos de 1280 px de ancho, la navegación pasa a iconos. Arriba, una franja con la hora y las píldoras de estado: cuántas sesiones viven, «No molestar» y la conexión de sf_proxy. Hay siete secciones, pensadas para la SF:

::: tarjetas 3 plegables

### Ahora {color=turquesa icono=lupa}

La portada y lo que se ve por defecto: **el [monitor de los proyectos activos](#vista-rapida)**. Arriba, el pulso en una fila de cifras; debajo, una línea por proyecto activo con su foco, y **lo que te espera** (preguntas de Claude, sesiones esperándote y desde cuándo, listas para probar). Un clic en un proyecto lo activa. Botones «Nueva sesión» y «Retomar la última».

### Proyectos {color=turquesa icono=carpeta}

Una ficha por proyecto con sesión viva, en su color: cada sesión con su turno (trabajando, o esperándote desde hace cuánto), las tareas en curso con su paso, los subagentes trabajando o terminados sin recoger, el foco y las listas para probar. Debajo, los proyectos recientes sin sesión: clic, retomar; clic derecho, sesión nueva.

### Cambios {color=verde icono=check}

Solo lo que **falta por resolver o por confirmar**, de todos los proyectos: cada cambio en una línea con su estado, su proyecto y su artefacto; un clic lo abre en su sitio, donde se confirma o se reabre. Lo confirmado se va. Sin filtros ni historial: el detalle de cada cambio vive junto a su artefacto.

### Bandeja {color=naranja icono=dialogo}

Lo que llega de Claude: preguntas, avisos, «listo para probar». Cada cosa se contesta en su sitio, y la respuesta va a la sesión de la que vino. Es la sección «Avisos» de dynamic-island, hecha canal.

### Páginas {color=frambuesa icono=documento}

Los documentos y las aplicaciones abiertos por sf_proxy, por proyecto y sesión, con su conexión: abrir otra vez, copiar la dirección o cerrar. Las aplicaciones del proyecto, con su dirección fija.

### Uso {color=info icono=codigo}

Las ventanas de 5 horas y 7 días, con su barra, su porcentaje y su reinicio (que sí da la línea de estado), y el modelo; si faltan datos, por qué, con «Configurar». Nada más: sin mapas de actividad.

### Ajustes {color=aviso icono=aviso}

Los de la isla y los de la SF, en la tabla de abajo.

:::

#### Nueva sesión y retomar {: #nueva-sesion}

dynamic-island abre y retoma sesiones desde la isla. En Windows también se puede: la isla abre un terminal (Windows Terminal, si está; si no, PowerShell) en la carpeta del proyecto con `claude` para una sesión nueva, `claude --continue` para retomar la última de esa carpeta o `claude --resume <id>` para una concreta. Son opciones documentadas de Claude Code. La isla conoce el id de cada sesión que ha visto por su enlace, así que «Retomar» no necesita leer archivos internos. Lo que no puede es abrir una sesión dentro de la aplicación de escritorio de Claude o de un editor.

::: preguntas 1 plegables

### 11 · Si la isla abre y retoma sesiones de Claude Code {recomendada=A} {: #p11}

En la sección «Ahora» y en las fichas de proyecto, la isla puede ofrecer «Nueva sesión» y «Retomar». Hoy, para abrir una sesión, el propietario abre un terminal en la carpeta del proyecto y escribe `claude`.

Opción A
:   La isla abre un terminal en la carpeta del proyecto con `claude`, `claude --continue` o `claude --resume <id>`; el terminal, configurable (Windows Terminal por defecto). También lo usa para una acción de la cola en un proyecto sin sesión.

Opción B
:   La isla solo copia la orden con la carpeta al portapapeles, para pegarla donde el propietario trabaje (terminal, editor).

Opción C
:   Sin estos botones: la isla solo enseña.

Recomendación
:   **A.** Un clic para seguir en un proyecto, con opciones documentadas, y con B como acción secundaria («Copiar la orden») para quien trabaje en un editor.

:::

#### Ajustes {: #ajustes}

Los de dynamic-island que tienen sentido aquí, y los propios de la SF. Se guardan en la carpeta de datos de la isla. Los de la experiencia (de abrir y cerrar a la pantalla y el atajo) cuentan en [Cómo se verá y cómo se sentirá](#aspecto); los de funcionamiento (de arrancar con Windows a los proyectos ocultos), en [Qué hace la primera versión](#funcionalidades).

| Ajuste | De dónde | Por defecto |
| --- | --- | --- |
| Abrir al hacer clic o al pasar el ratón | dynamic-island | Al hacer clic |
| Cerrar al salir el ratón, tras unos segundos | dynamic-island | 3 s; nunca mientras se escribe |
| Ancho en reposo | dynamic-island | 240 px |
| Avisos en la isla y su duración | dynamic-island | Sí, 6 s |
| Color de acento | dynamic-island | El del estilo de la SF; cada proyecto, el suyo |
| Confeti al resolverse un cambio | dynamic-island | Sí; nunca con «reducir movimiento» |
| Luz de «Claude ha acabado» y cuánto dura | dynamic-island | 9 s |
| Atravesar clics: un atajo que deja pasar el ratón a lo de debajo, y cuánto dura | dynamic-island | `Ctrl+Alt+I`, 30 s |
| No molestar: silencia avisos y confeti; lo que llega espera en la Bandeja | dynamic-island | No |
| Reloj de 24 horas y segundos | dynamic-island | 24 h, sin segundos |
| Pantalla en que vive | SF | La del ratón o la ventana activa |
| Atajo global para abrir la isla | SF | `Ctrl+Alt+Espacio` |
| Arrancar con Windows | SF | Sí, instalado con tu OK |
| Terminal para abrir sesiones | SF | Windows Terminal |
| Línea de estado: si está configurada y por qué faltan datos, con «Configurar» | SF | — |
| Puerto de sf_proxy | SF | El fijo |
| Proyectos ocultos | SF | Ninguno |

#### Gestos y atajos {: #atajos}

- **Atajo global** para abrir la isla con el foco en escribir: `Ctrl+Alt+Espacio` por defecto, configurable. `Esc` la vuelve a la píldora.
- **Dentro**: `Ctrl+1` a `Ctrl+7` cambian de sección; `Ctrl+Intro` envía; `Tab` recorre; las flechas mueven por las listas.
- **Ratón**: pulsar la píldora la abre; pasar por encima de un aviso lo retiene; clic derecho, su menú (ocultar, pantalla, ajustes, salir).
- **Atravesar clics**: `Ctrl+Alt+I` deja pasar el ratón a lo de debajo durante 30 s.
- **Señalar** en una aplicación o un documento: desde la isla o con `Ctrl+Mayús+clic` en la página, como hoy.

::: preguntas 1 plegables

### 9 · Si la isla tiene un atajo de teclado global {recomendada=A estado=decidida elegida=A} {: #p9}

Un atajo global funciona aunque el foco esté en otra ventana (el editor, el chat, el navegador). Para comentar un elemento, hoy se empieza en la página con Ctrl+Mayús+clic o con «Señalar» en la isla. Un atajo así puede chocar con el de otro programa.

Opción A
:   Un atajo global, configurable, que abre la isla con el foco en escribir (`Ctrl+Alt+Espacio` por defecto); no en la prueba piloto, sino en cuanto llegue la vista de proyectos.

Opción B
:   Sin atajo global: la píldora se pulsa con el ratón y en la página se usa Ctrl+Mayús+clic.

Recomendación
:   **A.** Con varias sesiones y proyectos, llegar a la isla sin el ratón es lo que la hace estar siempre a mano; al ser configurable, se cambia si choca, y la prueba piloto no lo necesita.

Decisión
:   **A**, un atajo global configurable (decisión 527).

:::

#### Accesibilidad {: #accesibilidad}

La ventana es una página web, así que hereda lo de los documentos de la SF: contraste de 4,5:1, foco visible, controles de 24 px o más y nombres accesibles. **Lo que llega no roba el foco** (el aviso crece sin activarse) y se anuncia con una región viva para el lector de pantalla. Con «reducir movimiento» del sistema, sin animaciones. La letra sigue el escalado de Windows. Nada se dice solo con color: el led y los estados llevan además su icono o su palabra.

### La estética, en alguna medida gamer {: #estetica}

**Lleva un HUD táctico contenido** (decisión 522): fondo casi negro translúcido, filetes finos con las esquinas en chaflán, las cifras en letra monoespaciada, el color de cada proyecto como un neón de un píxel con un brillo suave, la suscripción como **barras segmentadas de energía** (cinco horas y siete días) y los estados como insignias. Las animaciones son cortas (la píldora que crece con un muelle, un brillo suave del color del estado de Claude, un confeti breve al resolverse un cambio) y se apagan con «reducir movimiento». La maqueta enseña la píldora y la vista abierta en la sección «Ahora».

<figure class="maqueta" role="img" aria-label="Maqueta de la isla abierta con estilo HUD táctico: la píldora arriba y, debajo, el panel ancho con la navegación por secciones a la izquierda y la sección Ahora con lo que espera, las sesiones y el uso" style="margin:1.5em auto;max-width:860px;font-family:var(--fuente-texto)">
<div style="background:#0b0f14;border-radius:14px;padding:16px;color:#e6edf3">
<div style="margin:0 auto 14px;width:260px;max-width:100%;height:36px;border-radius:18px;background:#000;border:1px solid #2bd4c8;display:flex;align-items:center;justify-content:space-between;padding:0 14px;box-shadow:0 0 6px rgba(43,212,200,.45);font-family:ui-monospace,Consolas,monospace;font-size:14px;box-sizing:border-box">
<span style="color:#2bd4c8">● SF</span><span><span style="color:#f5b041">●</span> <span style="color:#7ee787">●</span> <span style="color:#79c0ff">●</span></span><span style="color:#f5b041">2 ▲</span><span style="letter-spacing:1px;color:#7ee787">▮▮▮▮▯</span>
</div>
<div style="border:1px solid #30404d;clip-path:polygon(12px 0,100% 0,100% calc(100% - 12px),calc(100% - 12px) 100%,0 100%,0 12px);background:#11181f;padding:12px 14px">
<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:10px">
<span style="font-family:ui-monospace,Consolas,monospace;font-size:22px;color:#e6edf3">16:05</span>
<span style="font-family:ui-monospace,Consolas,monospace;font-size:13px;color:#9fb3c2">3 SESIONES · NO MOLESTAR: NO · PROXY <span style="color:#7ee787">●</span></span>
</div>
<div style="display:flex;flex-wrap:wrap;gap:12px">
<div style="flex:0 0 150px;font-family:ui-monospace,Consolas,monospace;font-size:13px;letter-spacing:1px;color:#9fb3c2;line-height:2">
<div style="color:#2bd4c8;border-left:2px solid #2bd4c8;padding-left:8px">▸ AHORA</div><div style="padding-left:10px">PROYECTOS</div><div style="padding-left:10px">CAMBIOS</div><div style="padding-left:10px">BANDEJA <span style="color:#f5b041">2</span></div><div style="padding-left:10px">PÁGINAS</div><div style="padding-left:10px">USO</div><div style="padding-left:10px">AJUSTES</div>
</div>
<div style="flex:1 1 300px;display:flex;flex-wrap:wrap;gap:12px">
<div style="flex:1 1 260px;border:1px solid #30404d;padding:10px 12px">
<p style="margin:0 0 6px;font-family:ui-monospace,Consolas,monospace;font-size:13px;letter-spacing:2px;color:#9fb3c2">TE ESPERA</p>
<p style="margin:0;font-size:15px"><span style="color:#f5b041">▌</span><strong>ReHuse</strong> <span style="color:#c9d6df">· pregunta de Claude · 4 min</span></p>
<p style="margin:4px 0 0;font-size:15px"><span style="color:#7ee787">▌</span><strong>SoftwareFactory</strong> <span style="color:#c9d6df">· tarea 551 lista para probar</span></p>
<p style="margin:10px 0 0;font-size:14px"><span style="border:1px solid #2bd4c8;color:#2bd4c8;padding:2px 8px">＋ NUEVA SESIÓN</span> <span style="border:1px solid #30404d;color:#c9d6df;padding:2px 8px">↺ RETOMAR LA ÚLTIMA</span></p>
</div>
<div style="flex:1 1 220px;border:1px solid #30404d;padding:10px 12px;font-family:ui-monospace,Consolas,monospace;font-size:13px;color:#9fb3c2">
<p style="margin:0 0 6px;letter-spacing:2px">USO · OPUS</p>
<p style="margin:0">5 H <span style="color:#7ee787;letter-spacing:1px">▮▮▮▮▮▮▮▯▯▯</span> 68 %</p>
<p style="margin:2px 0 8px">reinicio 16:40</p>
<p style="margin:0">7 D <span style="color:#f5b041;letter-spacing:1px">▮▮▮▯▯▯▯▯▯▯</span> 31 %</p>
<p style="margin:2px 0 0">reinicio lunes 09:00</p>
</div>
<div style="flex:1 1 100%;border:1px solid #30404d;padding:10px 12px">
<p style="margin:0 0 6px;font-family:ui-monospace,Consolas,monospace;font-size:13px;letter-spacing:2px;color:#9fb3c2">SESIONES</p>
<p style="margin:0;font-size:14px;color:#c9d6df"><span style="color:#f5b041">●</span> ReHuse · esperándote · tarea 12, paso 3 de 5 · 1 subagente</p>
<p style="margin:2px 0 0;font-size:14px;color:#c9d6df"><span style="color:#7ee787">●</span> SoftwareFactory · trabajando 12 min · tarea 551 · 2 subagentes</p>
<p style="margin:2px 0 0;font-size:14px;color:#c9d6df"><span style="color:#79c0ff">●</span> SoftwareFactory · esperándote · tarea 550</p>
</div>
</div>
</div>
</div>
</div>
<figcaption>La dirección recomendada, el HUD táctico, con la disposición de la vista abierta de dynamic-island: la píldora y, debajo, la sección «Ahora». Maqueta propia, con datos inventados.</figcaption>
</figure>

::: preguntas 1 plegables

### 3 · Qué estética gamer lleva la isla {recomendada=A estado=decidida elegida=A} {: #p3}

La isla tendrá, según lo que pidió el propietario, una estética en alguna medida gamer. Es lo que verá todo el día arriba en el centro de la pantalla, junto a su trabajo, así que tiene que leerse de un vistazo sin cansar.

Opción A
:   HUD táctico contenido: fondo oscuro translúcido, esquinas en chaflán, neón de un píxel en el color de cada proyecto, cifras monoespaciadas y barras segmentadas de energía, con un brillo del color del estado y un confeti breve al resolver. Es la de la maqueta.

Opción B
:   Arcade: letra pixelada en las cifras, barras de vida en bloques de colores, insignias de logro al resolver un cambio y sonidos opcionales. Más juego, algo menos legible.

Opción C
:   Sobria con guiños: la Dynamic Island de Apple (negro liso, muy redondeada), con solo la barra de energía y un destello al resolver como toque gamer.

Recomendación
:   **A.** Da el aire gamer que se pidió sin perder legibilidad ni contraste, y sus colores por proyecto ayudan a distinguir sesiones de un vistazo.

Decisión
:   **A**, el HUD táctico contenido (decisión 522).

:::

### Posición y pantallas {: #pantallas}

**Anclada arriba en el centro de su pantalla**, con un margen de 6 px, sobre la barra de título de las ventanas maximizadas, que ahí solo tiene el título. Su zona transparente deja pasar los clics. Si una ventana a pantalla completa ocupa su sitio (un vídeo, una presentación, un juego), sube y se queda en una raya de 2 px que vuelve al acercar el ratón, como hace dynamic-island.

**Con varias pantallas, la isla va donde está el propietario** (decisión 525): arriba en el centro de la pantalla del ratón o de la ventana activa. Mira las dos cada 300 ms (en Windows, con las llamadas del sistema desde la biblioteca estándar de Python) y se mueve cuando el ratón lleva un segundo en otra pantalla o la ventana activa cambia de pantalla; manda la ventana activa si las dos no coinciden. **No se mueve mientras está abierta o se escribe en ella**: espera a volver a la píldora. El cambio es un fundido corto, sin animación con «reducir movimiento», y toma la escala de cada pantalla.

::: preguntas 1 plegables

### 6 · En qué pantalla vive la isla, con varias {recomendada=C estado=decidida elegida=B} {: #p6}

La isla va arriba en el centro de una pantalla. Con dos o más monitores, hay que decidir en cuál, y si se mueve sola.

Opción A
:   Siempre en la pantalla principal de Windows.

Opción B
:   En la pantalla donde está el ratón o la ventana activa: se mueve sola con el propietario.

Opción C
:   En la que elija el propietario desde su menú, recordada; la principal por defecto, y si esa pantalla se desconecta, vuelve a la principal.

Recomendación
:   **C.** Un sitio fijo y reconocible, que es lo que pide la isla, sin que salte de pantalla mientras se trabaja.

Decisión
:   **B**: la pantalla del ratón o de la ventana activa; se mueve sola (decisión 525).

:::

## Proyectos y suscripción | Qué se ve de cada sesión y de dónde sale | Proyectos {#proyectos}

**Ningún dato se inventa: cada uno sale de una fuente que ya existe.** Las sesiones vivas las descubre la isla porque cada una se conecta por su enlace; cuando la sesión se cierra, su enlace muere con ella y la conexión cae, así que la isla la quita en el acto, sin sondear procesos. Los datos de la sesión los manda el mod por el mismo enlace, en cada cambio, porque ya los tiene: lee la cola, ve los turnos y la lista de subagentes del motor.

| Dato | Fuente | Cuándo llega |
| --- | --- | --- |
| Sesiones vivas, su proyecto y su carpeta | El enlace de cada sesión al conectarse | Al arrancar la sesión o encenderse la SF en ella |
| Turno: trabajando, o esperando al propietario desde cuándo | El mod (empieza y acaba cada turno) | En cada turno |
| Tareas en curso, su paso, listas para probar, en observación | La cola del proyecto, `.sf/peticiones.json`, que lee el mod | En cada cambio de la cola |
| Subagentes trabajando o terminados sin recoger | La lista de subagentes del motor, que ya usa el mod | Al lanzar o volver un subagente |
| Foco: la tarea en la que está el propietario | La cola, que lo guarda (`cola.py foco`), y el mod, que ya lo lee para la línea del foco | Al cambiar o quitarse |
| Páginas abiertas y sus comentarios | sf_proxy, ya dentro de la isla | En el momento |
| Uso de la suscripción (5 h y 7 días, con su reinicio) | La línea de estado de Claude Code | En cada refresco de la línea de estado |

### El monitor de los proyectos activos {: #vista-rapida}

**Es lo que la isla enseña por defecto**: lo que resume la píldora en reposo y lo primero que se ve al abrirla («Ahora»). Arriba, el [pulso](#pulso); debajo, **una línea por proyecto activo** (con sesión viva), en su color: su nombre, **su foco si lo hay** («551 · Isla dinámica»), su turno (trabajando o esperándote desde cuándo) y, como cifras con su icono, tareas en curso, subagentes, lo que te espera y listas para probar. Debajo y atenuados, los recientes sin sesión. El proyecto actual va el primero y marcado.

La vista rápida que pedía el propietario y este monitor **son la misma cosa** en dos tamaños, y se unen: **al pasar el ratón** por los puntos de sesión de la píldora, tras medio segundo para no saltar al cruzarla, se despliega en pequeño (unos 440 px de ancho y 28 px por línea) y se va al salir; **al abrir la isla**, entero en «Ahora». Un clic en una línea **activa el proyecto**; el menú de la línea lleva a su ficha en «Proyectos». En la isla de la sesión, la del piloto, el monitor tiene una sola línea, la de su proyecto; el de todos llega con el enlace ([la conexión](#p1)).

### Activar un proyecto {: #activar}

**Activar un proyecto es hacerlo el actual**, desde su línea del monitor, con un clic o con las flechas e `Intro`. La propuesta junta tres efectos: la isla lo toma como **proyecto actual** (un encargo escrito en la isla va a él sin elegir, sus avisos se destacan y los de los demás esperan en la Bandeja si «No molestar» está puesto); **su terminal de Claude Code viene al frente**, con el foco en escribir; y, **si no tiene sesión viva, la abre** o retoma la última ([abrir y retomar](#p11)). La isla no roba el foco, salvo cuando el propietario activa un proyecto: entonces sí, porque lo pide. Traer al frente una ventana de otro proceso en Windows tiene límites (el sistema solo lo deja a quien tiene el foco, que en ese momento es la isla): va a las comprobaciones. Como «activar» tiene más de un sentido razonable, es una pregunta.

::: preguntas 1 plegables

### 12 · Qué hace activar un proyecto {recomendada=A} {: #p12}

Activar se pide desde el monitor. Puede cambiar solo lo que hace la isla, traer además la sesión al frente, o las dos cosas y abrir sesión si falta. No es activar la rama de una tarea, que es una acción de la cola.

Opción A
:   Proyecto actual de la isla, su terminal al frente y, sin sesión, abrirla o retomarla (según la pregunta 11).

Opción B
:   Solo proyecto actual de la isla: lo enviado va a él y sus avisos se destacan, sin tocar ventanas.

Opción C
:   Solo traer su terminal al frente, como un selector de ventanas; la isla no cambia de proyecto actual.

Recomendación
:   **A.** Es lo que se espera al elegir un proyecto en un monitor: ir a él y que la isla hable con él. B deja al propietario buscando la terminal, y C no aprovecha que la isla sepa a quién va cada cosa.

:::

### El foco de cada sesión {: #foco}

**El foco es la tarea en la que está el propietario en esa sesión**: el número y un título corto, «551 · Isla dinámica», o nada si no hay. Lo guarda la cola del proyecto (`cola.py foco`) y el mod ya lo lee para la línea del foco que da al empezar, tras `/clear` y tras compactar; por el enlace pasa a la isla sin fuente nueva. Se ve **en la ficha de la sesión**, en «Proyectos» y en «Ahora», junto a su turno; **en la píldora**, al pasar el ratón por el punto de la sesión (en reposo no cabe más que el punto); y **en los avisos de esa sesión**, que nombran la tarea por su número. Cuando cambia, la ficha lo pone al día sin aviso; cuando se quita, la línea desaparece; si la tarea del foco se cierra o se descarta, se queda sin foco, como en la cola. En la isla de la sesión, la del piloto, se ve el foco de su sesión; el de todas llega con el enlace ([la conexión](#p1)).

Si el comentario «el foco si lo hay» se refería al foco del teclado, ya está: la isla nunca lo roba ([Accesibilidad](#accesibilidad)).

Una sesión de un proyecto sin la SF, o con la SF apagada, no lleva el mod activo: no sale en la isla. Para verla, dynamic-island lee los archivos internos de sesión de Claude Code (`~/.claude/sessions/`), que existen también en Windows pero no están documentados: se deja para después, como complemento que se apaga solo si el formato cambia.

### La suscripción, sin inventar {: #suscripcion}

**La línea de estado es la única vía documentada que da los límites de la suscripción a otro programa.** Claude Code le pasa en cada refresco un JSON con `rate_limits.five_hour` y `rate_limits.seven_day`, cada uno con su porcentaje usado (`used_percentage`) y su hora de reinicio (`resets_at`), solo para suscriptores Pro, Max y Ultra y tras la primera respuesta de la sesión; cada ventana puede faltar por separado. La línea de estado de este equipo ya lee `seven_day`. Trae también el modelo, el contexto usado y el coste estimado de la sesión. **No trae el plan** (Pro o Max), y `/usage`, que enseña las barras del plan, no lo deja en ningún archivo ni salida que otro programa pueda leer: el plan no se enseña.

dynamic-island saca los límites de ese mismo sitio, lo que confirma la fuente. El uso es de la cuenta, no de la sesión: vale el último valor recibido de cualquier sesión, con su hora. Si pasa el reinicio sin un valor nuevo, la barra se vacía y lo dice («sin dato desde …»).

::: preguntas 1 plegables

### 4 · De dónde saca la isla el uso de la suscripción {recomendada=A estado=decidida elegida=A} {: #p4}

El propietario quiere ver en la isla lo que le queda de suscripción. Hoy solo la línea de estado de Claude Code recibe ese dato (el uso de las ventanas de cinco horas y siete días, y cuándo se reinician); la isla no lo tiene por sí misma. El plan contratado no lo da ninguna fuente.

Opción A
:   Un envoltorio de la SF para la línea de estado: recibe el JSON, deja el último uso a la isla y llama a la orden de línea de estado que ya haya, que sigue igual. Pide cambiar el ajuste `statusLine` de Claude Code, con el OK del propietario al instalar, y la isla dice por qué no hay datos si faltan (sin línea de estado, sin respuesta aún, sin límites en el plan).

Opción B
:   Solo lo que el mod pueda leer del motor, si lo expone; mientras no se compruebe, la isla no enseña la suscripción.

Opción C
:   No enseñar la suscripción, y dejar en la isla un acceso que recuerda escribir `/usage`.

Recomendación
:   **A.** Es la fuente documentada y fiable, conserva la línea de estado del propietario tal cual y da el dato en cada refresco.

Decisión
:   **A**, un envoltorio de la línea de estado (decisión 523).

:::

## El canal y el pulso | Todo lo que va y viene, con su estado, y el pulso de todo | Canal {#canal}

**Todo lo que va del propietario a Claude, y de Claude al propietario, pasa por el registro del monitor**, que le da un número, su proyecto, su sesión y su estado, y lo guarda. Así nada se pierde aunque una sesión se cierre. Pero el registro no se enseña como lista: **cada cambio se ve junto a su artefacto**, y del conjunto solo sale el pulso.

::: tarjetas 3

### De ida {color=turquesa icono=dialogo}

Comentarios de un documento o de una aplicación (con su sitio), respuestas a las preguntas de un informe, encargos escritos en la isla («en ReHuse, añade…») y respuestas a lo que pregunta Claude.

### De vuelta {color=naranja icono=aviso}

Acuses (en el chat, en el prompt, no entregado), «Claude está con ello», «En curso» con lo que va a hacer, «Resuelto», preguntas y avisos de Claude, y «listo para probar».

### El estado {color=verde icono=check}

Enviado → en el chat → en curso → resuelto → confirmado por el propietario; o reabierto, que vuelve al chat. Uno no entregado se queda a la vista con «Reintentar».

:::

**Claude habla a la isla con la herramienta del mod que ya conoce.** Hoy `mcp__sf__abrir_pagina` abre una página o le manda un aviso; se amplía con el estado de un cambio («en-curso» o «resuelto», como ya admite la ruta de avisos de sf_proxy) y con una pregunta para la bandeja. El mod lo pasa por el enlace. Que cada cambio diga a qué comentario responde y que sf_proxy lleve el estado de cada comentario ya son dos tareas en cola, «Que cada cambio de una página diga a qué comentario responde» (529) y «Que sf_proxy lleve el estado de cada comentario» (530): con la isla, ese estado vive en el monitor.

**El registro del monitor se guarda en la isla**, en su carpeta de datos del usuario, un archivo por proyecto con una línea por evento, y olvida lo confirmado a los 30 días. No escribe en los proyectos ni en su cola: la cola sigue siendo solo de `cola.py`.

### El pulso {: #pulso}

**El monitor es breve: da el pulso, no gestiona.** Son seis cifras, en una fila, sin listas: el uso de la suscripción en **5 horas** y en **7 días** (con su reinicio al pasar el ratón), cuántos **proyectos** tienen sesión viva, cuántas **tareas** están en curso, cuántos **subagentes** trabajan, cuántas cosas **te esperan** (preguntas, sesiones esperándote y listas para probar) y cuántos **cambios** faltan por resolver o confirmar. Cada cifra lleva su icono y toma el color de aviso solo cuando pide atención: la suscripción por encima del 80 %, algo esperándote más de diez minutos. Un clic en una cifra lleva a su sitio (la Bandeja, «Cambios», «Proyectos» o «Uso»). Las fuentes son las de [Proyectos y suscripción](#proyectos); el pulso no guarda nada propio.

Se ve en tres tamaños: en la **píldora en reposo**, lo mínimo (los puntos de sesión, lo que espera y la energía de cinco horas); en el [monitor](#vista-rapida) al pasar el ratón, la fila entera encima de las líneas de los proyectos; y en **«Ahora»**, arriba de la vista abierta.

**El criterio para lo que había en el monitor**: lo que mide el conjunto se queda en el pulso; lo que trata un cambio concreto pasa al canal, junto a su artefacto (su estado, confirmar o reabrir) o a la ficha de su proyecto; y lo que es historia o análisis sale de la primera versión. Por eso la lista de todos los cambios con filtros se queda en «Cambios» solo con lo pendiente, y el mapa de actividad de 7 días desaparece. La decisión «La isla de escritorio es el canal entre el propietario y Claude, y el monitor de los cambios» (518) se cumple igual: la isla sigue cada cambio en su registro; lo que cambia es cuánto enseña.

::: preguntas 2 plegables

### 1 · Cómo se conecta cada sesión de Claude a la isla {recomendada=A} {: #p1}

Solo el mod de cada sesión puede poner un mensaje en su chat. Hoy el mod lanza sf_proxy como hijo y lee sus líneas, y así seguirá en la isla de la sesión. La isla del equipo arranca con Windows (decisión 524) y es frontal de la cola (526): por esta conexión irán también las acciones de la cola y la cola de cada proyecto. En la isla del equipo, que vive aparte, cada sesión tiene que conectarse a ella para recibir lo que va a su chat y mandar sus avisos y sus datos.

Opción A
:   El mod lanza un enlace, un hijo pequeño en Python que se conecta a la isla, le manda los datos de la sesión y escribe una línea por cada cosa que va al chat, como hoy sf_proxy. Muere con la sesión, y la isla lo nota al momento.

Opción B
:   El mod pregunta a la isla con su petición web, sin hijo: cada pocos segundos, o dejando la pregunta abierta hasta que haya algo.

Recomendación
:   **A.** Reutiliza el camino de hoy y el de la isla de la sesión, entrega al momento y da gratis saber qué sesiones viven; B depende de cuánto aguanta una petición del mod abierta y necesita su propio latido.

### 7 · Adónde va lo enviado si su sesión ya no está {recomendada=B} {: #p7}

Un comentario, una respuesta o una acción de la cola van a una sesión de su proyecto: la que abrió la página, o la que tiene el proyecto. Pero esa sesión puede haberse cerrado (o hecho `/clear`) mientras la página seguía abierta, y la isla, que no muere con ella, aún lo recibe.

Opción A
:   Espera en la isla, a la vista, y se entrega a la próxima sesión que se abra en ese proyecto.

Opción B
:   Si hay otra sesión viva del mismo proyecto, a ella; si hay varias, la isla pregunta a cuál; si no hay ninguna, espera como en A.

Opción C
:   Se marca no entregado y el propietario lo reenvía a mano.

Recomendación
:   **B.** No se pierde nada ni se queda parado cuando hay otra sesión del proyecto, y solo se pregunta cuando hay dudas de verdad.

:::

## sf_proxy dentro de la isla | Un puerto, por nombre, sin romper los documentos | sf_proxy {#sf-proxy}

**El servidor de sf_proxy pasa a la isla casi tal cual**: las rutas de las páginas (`/p/<token>/…`, `/api/…`, `/sf/estado`) no cambian, así que los documentos de hoy funcionan sin tocarlos. Se llega en las **dos etapas** que propone el informe de la aplicación en marcha: primero la **isla de la sesión**, un programa con sf_proxy y la ventana que el mod lanza como hoy lanza sf_proxy y que le habla con las mismas líneas, con la que se hace la prueba piloto; después la **isla del equipo**, que vive aparte, en un puerto fijo, y a la que cada sesión se conecta por su enlace. En la primera etapa, con dos sesiones abiertas habría dos píldoras: basta para la prueba piloto, que usa una. Como la isla del equipo arrancará con Windows y existirá sin sesiones (decisión 524), la primera etapa es solo un andamio para llegar antes a la prueba piloto: no se instala en el inicio ni se publica como forma final. Si falta su ventana, el mismo programa sigue sin ella, con sf_proxy (decisión 528).

::: tarjetas 2 plegables

### Arranque {color=turquesa icono=codigo}

En la isla del equipo, una sola instancia: un archivo de bloqueo en su carpeta de datos con su puerto, su versión y una clave nueva en cada arranque, que solo el usuario puede leer. Si el puerto fijo está ocupado por otra cosa, la isla lo dice en la píldora y toma otro, que queda en ese archivo. Arranca siempre al iniciar Windows, con un acceso en el inicio que se instala con el OK del propietario (decisión 524); si se cerró, la levanta el mod al conectar una sesión. Sin ninguna sesión abierta, sigue sirviendo documentos y enseña los proyectos recientes.

### Registro de sesiones {color=turquesa icono=rama}

Cada enlace se presenta con la clave del archivo, el id de su sesión, la carpeta del proyecto y su color. Las páginas y los cambios cuelgan de «sesión y proyecto», como ya guarda el mod (515), y la instantánea de páginas que hoy guarda el mod pasa al disco de la isla. Al caer un enlace, sus páginas quedan sin sesión hasta que llegue otra del proyecto ([lo enviado sin sesión](#p7)).

### Enrutamiento con un solo puerto {color=naranja icono=lupa}

El que propone el informe de la aplicación en marcha, con su pregunta aún abierta allí: `127.0.0.1:<puerto>` sirve los documentos como hoy, y cada aplicación entra por `<aplicación>.localhost:<puerto>`, con sus rutas desde `/`, su websocket de Vite y su propio origen. Lo único que añade la isla es la lista de nombres registrados, que es también la de `Host` aceptados.

### Seguridad local {color=verde icono=check}

Lo de hoy: solo `127.0.0.1`, token por apertura, peticiones numeradas y ritmo limitado, `Host` y `Origin` comprobados, sin CORS. Las rutas del enlace piden la clave del archivo de bloqueo y ningún `Origin`. Solo reenvía a destinos de la propia máquina. La isla no abre nada hacia fuera del equipo.

:::

::: preguntas 2 plegables

### 5 · Cuándo arranca la isla del equipo {recomendada=A estado=decidida elegida=B} {: #p5}

La isla del equipo vive aparte de las sesiones de Claude, así que alguien tiene que lanzarla. Hoy sf_proxy lo lanza el mod con cada sesión y muere con ella. El informe de la aplicación en marcha recomendaba que la lanzara el mod; la decisión «La isla muestra los proyectos con Claude en marcha…» (520) pide además verla siempre, arriba en el centro.

Opción A
:   La lanza el mod cuando una sesión la necesita y no está, como proceso que sobrevive a la sesión, y se queda en la bandeja; arrancar con Windows es un ajuste que el propietario enciende si quiere.

Opción B
:   Arranca siempre al iniciar Windows (un acceso en el inicio, instalado con el OK del propietario), y el mod la lanza si se cerró.

Opción C
:   La arranca el propietario a mano.

Recomendación
:   **A.** Está en cuanto hay una sesión, sin tocar el inicio de Windows de entrada, y quien la quiera antes enciende el ajuste; queda por comprobar que un proceso lanzado por el mod sobreviva a la sesión.

Decisión
:   **B**: arranca siempre al iniciar Windows, con un acceso en el inicio instalado con el OK del propietario (decisión 524).

### 10 · Qué pasa si la isla no puede abrir su ventana {recomendada=A estado=decidida elegida=A} {: #p10}

La isla lleva sf_proxy dentro, y sin sf_proxy no hay páginas conectadas ni aplicaciones. Su ventana depende de un componente del sistema (WebView2 en Windows) o de un paquete de Python que puede faltar o fallar.

Opción A
:   El mismo programa arranca sin ventana: sf_proxy sigue sirviendo y enrutando, y lo de la isla se hace como hoy en las páginas, con sus herramientas de comentarios y respuestas; el mod avisa en el chat de qué falta.

Opción B
:   Queda el sf_proxy de hoy como reserva, hijo de cada sesión, cuando la isla no arranca.

Recomendación
:   **A.** Un solo programa y un solo camino de código, y nada se rompe: los documentos siguen contestándose como hoy.

Decisión
:   **A**: arranca sin ventana, con sf_proxy (decisión 528).

:::

## Tecnología | Python con una ventana web, abierta a Tauri | Tecnología {#tecnologia}

**Se construye con Python y pywebview** (decisión 521), que en Windows usa el WebView2 que trae Windows 11 y en macOS el WebKit del sistema. La ventana se hace en HTML, CSS y JavaScript, como los documentos de la SF, y el servidor es el código de sf_proxy, que ya es Python estándar. Según su documentación, pywebview crea ventanas sin marco, siempre encima, sin tomar el foco y transparentes (en Windows, con el motor WinForms y Edge), y da las pantallas con su posición y escala. Lo que no trae (el icono de la bandeja y el atajo global) sale de dos paquetes pequeños.

| | Python + pywebview | Python + PySide6 (QML) | Tauri 2 | Electron |
| --- | --- | --- | --- | --- |
| Tamaño e instalación | Paquetes de Python (`pip`), pequeños | Paquetes de Python, unos cientos de MB | Un ejecutable de unos 10 MB, que hay que compilar para cada sistema y publicar aparte | Un ejecutable de más de 100 MB, publicado aparte |
| sf_proxy | El mismo código, en el mismo proceso | El mismo código, en el mismo proceso | Reescrito en Rust o lanzado como proceso aparte | Reescrito en Node o lanzado aparte |
| Interfaz | HTML, CSS y JS, como los documentos de la SF | QML: animaciones con muelle de serie, pero otro lenguaje y nada del kit | HTML | HTML |
| Actualizar con el plugin | Viene con el plugin | Viene con el plugin | Descargar el binario de una versión publicada | Igual que Tauri |
| Firma y avisos del sistema | Sin avisos: corre con el Python del equipo | Sin avisos | Sin firmar, Windows y macOS avisan | Igual que Tauri |
| Ventana, bandeja, atajo | Ventana; bandeja y atajo con paquetes aparte | Ventana y bandeja de serie; atajo aparte | Todo incluido | Todo incluido |
| Memoria en marcha | Baja (WebView2) | Media | La más baja | Alta |

**PySide6 con QML es la técnica de dynamic-island llevada a Windows**: Qt hace bien las ventanas translúcidas siempre encima y sus animaciones con muelle salen de serie. Pero pesa mucho más, obliga a escribir la interfaz en otro lenguaje y no reutiliza nada del kit de los documentos; el muelle se consigue igual en la ventana web. **El riesgo de la recomendada es la ventana**: una píldora transparente, con esquinas redondeadas y siempre encima, en WebView2, hay que verla en Windows Home antes de construir. Si falla, la interfaz, que es HTML, se lleva a Tauri sin rehacerla, y sf_proxy corre como proceso aparte.

::: preguntas 1 plegables

### 2 · Con qué tecnología se construye la isla {recomendada=A estado=decidida elegida=A} {: #p2}

La isla es una aplicación de escritorio que tiene que instalarse y ponerse al día con el plugin de la SF, en Windows Home y después en macOS. Dentro lleva sf_proxy, que hoy es Python estándar.

Opción A
:   Python con pywebview: viaja como código en el plugin, reutiliza sf_proxy tal cual y no pide firmar ejecutables; la ventana transparente se comprueba antes en Windows Home.

Opción B
:   Tauri 2: la más ligera y pulida, con bandeja, atajos y autoarranque de serie, pero hay que compilarla, publicarla y firmarla para cada sistema, y sf_proxy va aparte.

Opción C
:   Electron: lo más conocido, pero pesado y con los mismos problemas de publicación que Tauri.

Opción D
:   Python con PySide6 y QML, como dynamic-island: viaja con el plugin y la ventana y las animaciones son las más finas, pero son cientos de MB de paquetes y la interfaz no es HTML.

Recomendación
:   **A.** Es la que se instala y se actualiza con el propio plugin con menos peso, reutiliza sf_proxy y el HTML de la SF, y llega antes a la prueba piloto; si la ventana de WebView2 no da la talla en las comprobaciones, D es la alternativa sin salir de Python, y B si hace falta lo más ligero.

Decisión
:   **A**, Python con pywebview (decisión 521).

:::

## La isla, frontal de la cola | Las acciones del panel, desde la isla, en la sesión de cada proyecto | Cola {#panel}

**La isla es un frontal de la cola de cada proyecto, como el panel** (decisión 526): enseña las tareas, sus pasos, subagentes y estados, y **lanza sus acciones**. Las acciones no las hace la isla: **se ejecutan en la sesión de Claude Code del proyecto**, con el mismo código que usa el panel, así que se cumple la regla de un proyecto por sesión. Panel e isla conviven: son dos frontales del mismo código.

**Cómo llega una acción.** La isla manda por el enlace de la sesión una orden con su nombre, la tarea y lo que la isla vio (estado y paso) para que la acción no se aplique a algo que ya ha cambiado. El mod la ejecuta con las mismas funciones que los botones del panel (las de `hooks/cola.ts`, que llaman a `cola.py`), con sus mismas comprobaciones y sus mismos encargos a Claude cuando los hay; devuelve a la isla el resultado y el aviso que el panel enseñaría.

::: tarjetas 2 plegables

### Acciones sin Claude {color=turquesa icono=codigo}

Las que el panel hace solo con `cola.py`: poner en curso o devolver a la cola, activar rama para probar, cerrar, a observación, cerrar o reobservar en observación, descartar, a propuesta, quitar un paso y limpiar cerradas. La isla las lanza con un clic y ve el resultado en el momento.

### Acciones con Claude {color=naranja icono=dialogo}

Las que acaban en un encargo al chat: poner en curso (Claude mira los choques y lanza el subagente), un cierre que choca, añadir pasos, redescribir, fusionar o separar. La isla las lanza igual; el encargo llega al chat de esa sesión y su estado sigue en «Cambios».

### Confirmaciones {color=aviso icono=aviso}

Las mismas que el panel: eliminar, descartar y revertir piden un segundo clic, y cualquier otro clic lo deja sin hacer. La isla no añade ni quita ninguna.

### Sin pisarse {color=verde icono=check}

`cola.py` bloquea la cola mientras escribe, y el mod ejecuta las órdenes de una en una, vengan del panel o de la isla. La orden lleva lo que la isla vio: si la tarea cambió entretanto, el mod no la aplica y la isla se pone al día. Tras cada cambio, el mod manda la cola nueva a la isla, y el panel se redibuja como hoy.

:::

**Si el proyecto no tiene sesión viva**, la acción no se ejecuta en la isla: la isla ofrece **abrir una sesión y hacerlo**. Abre la sesión del proyecto (o retoma la última) y deja la acción en espera; en cuanto el enlace de esa sesión se conecta, se la entrega, y si el propietario no quiere abrir nada, la deja en «Cambios» como pendiente. Así se apoya en [abrir y retomar sesiones](#p11) y en [lo enviado sin sesión](#p7). Con varias sesiones vivas del mismo proyecto, va a la que lo tenga en foco o, si no se sabe, la isla pregunta a cuál.

Otras funciones que podría llevar la isla, después de la prueba piloto: **«Claude te espera»** (un aviso cuando una sesión acaba su turno con una pregunta o lleva un rato esperando); **abrir** cualquier documento o aplicación de un proyecto por su nombre; los **documentos de la SF** comentados desde la isla en lugar de su columna; un **registro del día** (qué se pidió, qué se resolvió); y avisos de la **versión de la SF** y del latido.

::: preguntas 1 plegables

### 8 · Qué reparto entre el panel y la isla {recomendada=A estado=decidida elegida=A} {: #p8}

El panel `/sf` vive dentro de cada sesión de Claude Code y lleva su cola. La isla verá todas las sesiones a la vez. Hay que decidir si la isla solo enseña las tareas o también las cambia.

Opción A
:   El panel sigue con la cola y sus botones; la isla enseña tareas, subagentes y estados de todas las sesiones, pero no cambia la cola.

Opción B
:   La isla también lleva los botones de la cola (Probar, Cerrar…), por el enlace de su sesión.

Opción C
:   La isla sustituye al panel.

Recomendación
:   **A.** Un solo sitio que escribe la cola, el panel que ya funciona, y la isla centrada en ver y hablar; B puede venir después si se echa de menos.

Decisión
:   **A con un matiz**: la isla es un frontal de la cola y del panel; enseña y también lanza las acciones, que se ejecutan en la sesión de Claude Code de cada proyecto, y de momento convive con el panel (decisión 526).

:::

## Construcción | Por pasos, hasta la prueba piloto con ReHuse | Construcción {#construccion}

**La prueba piloto pide poco de la isla**: la isla de la sesión con sf_proxy y su modo aplicación, el puntero, la píldora arriba en el centro y lo justo del canal (escribir y enviar un comentario, su estado y la respuesta de Claude). Los proyectos, la suscripción y la estética completa llegan después, porque no hacen falta para comentar ReHuse. Antes, una tarea corta de comprobaciones despeja lo que no se sabe. Las tareas de la aplicación en marcha ya están propuestas en su informe; aquí se dice qué toman de este diseño.

| Paso | Qué deja | De dónde | Para la piloto |
| --- | --- | --- | --- |
| 0 · Comprobaciones | La píldora transparente, arriba en el centro y siempre encima en Windows Home con pywebview, a varias escalas y pantallas; un proceso lanzado por el mod que sobreviva a la sesión; la cookie de ReHuse en `rehuse.localhost` por `http://`; el JSON de la línea de estado en esta versión de Claude Code | Este informe | Sí |
| 1 · El modo aplicación de sf_proxy | Reenvío con websockets, enrutamiento por nombre y versión nueva con cada actualización de Vite | Informe de la aplicación en marcha | Sí |
| 2 · El puntero | Señalar el elemento de una aplicación React | Informe de la aplicación en marcha | Sí |
| 3 · La isla de la sesión | sf_proxy y la ventana en un programa que lanza el mod; la píldora arriba en el centro con sus estados, la bandeja y los cambios de su sesión | Informe de la aplicación en marcha, con este diseño | Sí |
| 4 · Entrar en una aplicación | La dirección fija de cada aplicación, desde la isla o desde Claude | Informe de la aplicación en marcha | Sí |
| 5 · Prueba piloto con ReHuse | Un retoque de punta a punta en su frontal React en marcha | Informe de la aplicación en marcha | Es la piloto |
| 6 · La isla del equipo | El enlace, el registro de sesiones, el arranque con Windows con el OK del propietario, seguir al ratón o a la ventana activa, lo enviado sin sesión y la herramienta del mod con estados y preguntas | Informe de la aplicación en marcha, con este diseño | Después |
| 6b · La isla, frontal de la cola | Las acciones de la cola por el enlace, con las mismas funciones y confirmaciones del panel, y «abrir una sesión y hacerlo» | Este informe | Después |
| 7 · La vista abierta completa | Las secciones Ahora, Proyectos, Uso y Ajustes, nueva sesión y retomar, el envoltorio de la línea de estado, el atajo y el estilo elegido | Este informe | Después |
| 8 · Actualizar con el plugin y macOS | La puesta al día de la isla al actualizar la SF y la prueba en un Mac | Este informe | Después |

## Decidido | Lo que ya está decidido | Decidido {#decidido}

| Nº | Decisión | Qué fija aquí |
| --- | --- | --- |
| 515 | Cada sesión guarda y borra solo sus páginas de sf_proxy | Las páginas y los cambios cuelgan de sesión y proyecto también en la isla |
| 516 | La isla dinámica del kit de comentarios en caliente es una aplicación de escritorio | La isla es una ventana propia del escritorio |
| 517 | sf_proxy mete el kit de comentarios como proxy inverso de la aplicación, con un solo puerto y enrutamiento | Un puerto para todo; cómo se distingue cada aplicación sigue abierto en el informe de la aplicación en marcha |
| 518 | La isla de escritorio es el canal entre el propietario y Claude, y el monitor de los cambios | El canal y el pulso |
| 519 | sf_proxy pasará a ser parte de la isla de escritorio | sf_proxy vive en la isla, con transición en dos pasos |
| 520 | La isla muestra los proyectos con Claude en marcha y la suscripción, con estética gamer, arriba en el centro | Las secciones Proyectos y Uso, la estética y la posición |
| 521 | La isla de la SF se construye con Python y pywebview | La tecnología |
| 522 | La isla de la SF lleva una estética de HUD táctico contenido | La estética y la maqueta |
| 523 | La isla saca el uso de la suscripción de un envoltorio de la línea de estado | La fuente del uso |
| 524 | La isla arranca siempre al iniciar Windows | La isla del equipo existe sin sesiones; la isla de la sesión queda como andamio para la prueba piloto |
| 525 | La isla vive en la pantalla donde está el ratón o la ventana activa | Sigue al propietario entre pantallas, sin moverse abierta |
| 526 | La isla es el frontal de la cola y del panel, y convive con el panel | Las acciones de la cola, ejecutadas en la sesión de cada proyecto |
| 527 | La isla tiene un atajo de teclado global configurable | `Ctrl+Alt+Espacio` por defecto |
| 528 | Sin ventana, la isla sigue funcionando con sf_proxy | El programa arranca sin ventana si falta |

## Separar | Lo que es de otras tareas | Separar {#separar}

::: tarjetas 2

### A las tareas de la aplicación en marcha {: #a-informe-549}

«Crear la isla de la sesión» y «Que la isla sea una para todo el equipo», que propone el informe «Comentar una aplicación web en marcha», se construyen con este diseño: la primera, con la interfaz (la píldora arriba en el centro, sus estados, la bandeja y los cambios) y la tecnología; la segunda, con el enlace, el registro de sesiones, el arranque con Windows (decisión 524), seguir al ratón o a la ventana activa (525) y lo enviado sin sesión. No se crean aquí otra vez.

### El estado de los comentarios, ya en cola {: #a-tareas-529-530}

«Que cada cambio de una página diga a qué comentario responde» (529) y «Que sf_proxy lleve el estado de cada comentario» (530) son la base del monitor. Se propone hacerlas sobre el sf_proxy de la isla de la sesión, en cuanto exista, y no sobre el de hoy, para no hacerlas dos veces.

:::

## Tareas | Las que salen de este informe | Tareas {#tareas}

| Orden | Tarea | Tipo | Qué hace |
| --- | --- | --- | --- |
| 1 | Comprobaciones para construir la isla | investigar | Antes de «Crear la isla de la sesión»: un prototipo de la píldora con pywebview en Windows Home (transparente, arriba en el centro, siempre encima, sin tomar el foco, a varias escalas y pantallas), si un proceso lanzado por el mod sobrevive a la sesión, la cookie de ReHuse en `rehuse.localhost` y el JSON de la línea de estado. Con informe y una captura. |
| 2 | La vista abierta completa de la isla | implementar | Tras la isla del equipo: las secciones Ahora, Proyectos, Uso y Ajustes con los datos que manda el mod, «Nueva sesión» y «Retomar», el envoltorio de la línea de estado (con el OK del propietario para cambiar su ajuste), el atajo global, atravesar clics, «No molestar» y la estética elegida. |
| 3 | La isla, frontal de la cola | implementar | Tras la isla del equipo: las acciones de la cola desde la isla, por el enlace, ejecutadas por el mod con las funciones del panel (`hooks/cola.ts`), con sus confirmaciones, la comprobación de lo que la isla vio y «abrir una sesión y hacerlo» cuando el proyecto no tiene sesión. Con pruebas de que panel e isla no se pisan. |
| 4 | Actualizar la isla con el plugin, y macOS | implementar | Que la isla se ponga al día al actualizar la SF (cerrarse y volver a abrirse con la versión nueva) y probarla en un Mac. |
| 5 | La isla en los documentos de la SF | documentar | Los textos del anexo en «Cómo funciona la Software Factory», «Cómo funciona el panel» (con la isla como segundo frontal de la cola) y el arranque, al cerrarse «Crear la isla de la sesión», y su puesta al día con la isla del equipo. |
| 6 | Que el informe deliberativo admita la idea antes del resumen | implementar | En una rama, cambiar «Estructura» de la skill `sf:informe_deliberativa` y su plantilla con el texto del anexo, para que un informe de diseño pueda abrir con «La idea», «Cómo se verá y cómo se sentirá» y «Qué hace la primera versión» y llamar a su resumen por lo que es; este informe ya lo hace, por instrucción del propietario. |
| 7 | Un chip de color libre en el kit de los documentos | implementar | En una rama, añadir a `sf:crear_documentos` un chip en línea o en párrafo propio con un color del tema o `#rrggbb` (por ejemplo `[texto]{: .chip color=malva}`), con su contraste en claro y oscuro, y pasar a él el chip de «La idea» de este informe. |

## Anexo | Texto propuesto para los documentos compartidos | Anexo {#anexo}

Se aplican al cerrarse «Crear la isla de la sesión», no antes: hasta entonces describen algo que no existe. Con la isla del equipo, la última frase de cada uno cambia como se indica.

#### «Cómo funciona la Software Factory», en «Abrir, contestar y comentar»

> Todo documento que crea la SF se abre por **`sf_proxy`**, que vive en la **isla**, la aplicación de escritorio de la SF: una píldora arriba en el centro de la pantalla, por la que comentas, contestas y sigues el estado de lo que pides. Escucha solo en tu equipo y da a cada apertura un token nuevo. Lo que contestas o comentas va al chat de la sesión que abrió la página. La isla la lanza el mod con la sesión y muere con ella.

Con la isla del equipo, la última frase pasa a ser: «La isla vive aparte de las sesiones; cada una se conecta a ella por un enlace del mod, y lo que enviaste sin sesión espera a la siguiente del proyecto».

#### «Cómo funciona el panel», en la lista de piezas

> - para una página conectada, la isla de escritorio, con `sf_proxy` (`tools/sf_proxy.py`) dentro, que sirve la página con un token nuevo en cada apertura y pasa a Claude, como mensaje tuyo, lo que ella envía. Es de esa sesión y muere con ella.

Con la isla del equipo: «La isla sigue viva aunque se cierre la sesión; cada sesión se conecta a ella por su enlace».

#### «Arranque de Claude en la SF», en la tabla de piezas

> | `tools/isla/` | La isla de escritorio: la píldora, sf_proxy y el monitor de cambios y sesiones. |

#### Skill `sf:informe_deliberativa`, en «Estructura»

> 0. Tres secciones opcionales antes del resumen, en un informe de diseño:
>    - **La idea** `{#idea}`: qué es lo que se diseña y para qué, el problema que resuelve al propietario, cómo se usa en un día normal y en qué se distingue de lo que ya hay. Sin la lista de funcionalidades.
>    - **Cómo se verá y cómo se sentirá** `{#aspecto}`, si tiene interfaz: maquetas propias de lo diseñado dentro de su pantalla, a escala real y con una ampliación si no se lee, en sus estados principales, y lo que es experiencia y no función (cómo se abre, avisa, se aparta y se ajusta), que no va en la lista de funcionalidades.
>    - **Qué hace la primera versión** `{#funcionalidades}`: la lista de lo que hace, una funcionalidad por línea con una frase y el enlace a su apartado, agrupada si ayuda, con cuándo llega cada una y la pregunta abierta de la que depende.
>
>    Cuando las lleva, el resumen puede titularse por lo que es («La arquitectura de la solución», «Cómo se plantea…») con su propio ancla; va después de ellas y lleva la conclusión y las cuentas de preguntas, separaciones y tareas.
