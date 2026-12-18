---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Una píldora arriba en el centro de la pantalla; // por ella hablas con Claude desde lo que genera la SF y sigues cada cambio.
subtitulo: La primera versión de la isla de escritorio de la SF.
version: Versión 2.2 · 18/12/2026
estado: Propuesta · Tarea 551
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de diseño
pie: Informe de la tarea «Diseñar la isla dinámica de la SF» (551). Parte de las decisiones sobre la isla y sf_proxy (515 a 520), del código de sf_proxy (tools/sf_proxy.py), del mod (hooks/proxy.ts, avisos.ts, subagentes.ts, panel.tsx), del kit de los documentos, de la documentación de pywebview y de la de la línea de estado de Claude Code, y del repositorio de referencia dynamic-island (alexddios), leído como inspiración. Espera la decisión del propietario de la Software Factory.
---
# La isla dinámica de la SF

> **Alcance**
> Solo la primera versión de la isla. **No queda ninguna pregunta abierta**: las de [Choques con lo decidido](#choques) están decididas o pasan a la interfaz (553). El caso, las condiciones y lo decidido, en el anexo [Lo decidido](#decidido).

## La idea | Hablar con Claude desde lo que genera la SF | La idea {#idea}

**La isla es la aplicación de escritorio de la SF que convierte cada artefacto que genera la SF en un sitio desde el que hablar con su sesión de Claude**: un documento, un informe, una página de decisión o una aplicación en marcha. Desde él comentas un punto, contestas sus preguntas o pides un cambio, y ves la respuesta y el estado sin volver al terminal. Es además una píldora siempre encima, arriba en el centro de la pantalla, que te da el pulso de todos tus proyectos con Claude en marcha: lo que hace cada sesión, lo que te espera y cómo va cada cambio.

**Lo que añade a lo de hoy.** Hoy un documento habla con su sesión desde su columna de herramientas, y para saber si Claude ya lo hizo hay que mirar el chat; una aplicación en marcha no se puede comentar. Con la isla, **lo que envías desde cualquier artefacto pasa por un solo sitio**, que lo lleva al chat y te enseña su estado hasta «Resuelto».

**El problema que resuelve es la dispersión.** Hoy cada proyecto vive en su terminal, con su sesión de Claude, su panel y sus páginas en el navegador. Con varios a la vez, saber cuál te está esperando, qué pediste y si ya está hecho obliga a ir de ventana en ventana, y un comentario puede quedarse sin respuesta sin que lo notes. La isla lo junta en **un sitio que no se mueve y no estorba**: pequeña mientras no pasa nada, y abierta solo cuando la necesitas.

**Se distingue del panel** en que el panel vive dentro de Claude Code y lleva la cola, mientras que la isla vive fuera, en el escritorio, encima de lo que estás mirando, ve el pulso de todos los proyectos a la vez y habla desde los artefactos. Conviven. La gestión completa, fuera de las sesiones, será de SF desktop, otra aplicación que la isla lanza.

<p class="idea-clave" style="margin:1.2em 0;text-align:center"><span style="display:inline-block;background:#ede4fb;color:#4b1d8f;border:1px solid #7b2cbf;border-radius:999px;padding:.45em 1.1em;font-weight:600;line-height:1.4">La idea clave · Hablar con Claude desde todo lo que genera la SF, y ver su pulso, sin volver al terminal</span></p>

<p style="font-size:.9em;color:var(--texto-suave)">El chip se escribe en HTML: el kit de los documentos aún no tiene un chip con color libre; se propone en las tareas («Un chip de color libre en el kit de los documentos»).</p>

## Cómo se verá y cómo se sentirá | Una píldora quieta que crece cuando hace falta | Aspecto {#aspecto}

**La isla se siente como parte del escritorio, no como otra ventana**: una píldora negra arriba en el centro, quieta y pequeña mientras no pasa nada, que crece hacia abajo con un muelle cuando algo llega y vuelve sola. Lleva un HUD táctico: filetes finos con chaflán, cifras monoespaciadas y el color del proyecto como un neón fino. Nunca roba el foco: lo que llega se ve, y lo coges cuando quieres. Las dos pantallas son maquetas propias: ReHuse sale en su pantalla «Ejercicios», reproducida desde su código (colores, menú, cabecera y fichas), con nombres de ejercicios de su catálogo, un usuario ficticio y sin sus logos ni fotos.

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
<div data-escala="isla" style="position:absolute;top:calc(var(--u)*8);left:50%;transform:translateX(-50%);width:calc(var(--u)*240);height:calc(var(--u)*36);box-sizing:border-box;background:#000;border:calc(var(--u)*1) solid #2bd4c8;border-radius:calc(var(--u)*18);padding:calc(var(--u)*6) calc(var(--u)*14)"><div style="display:flex;justify-content:space-between;align-items:center;height:100%;font-family:ui-monospace,Consolas,monospace;font-size:calc(var(--u)*12);color:#e6edf3"><span style="color:#2bd4c8">● ReHuse</span><span style="color:#f5b041">1 ▲</span><span style="letter-spacing:calc(var(--u)*1);color:#7ee787">▮▮▮▮▯</span></div></div>
<div style="position:absolute;left:0;right:0;bottom:0;height:calc(var(--u)*48);background:#202020;display:flex;align-items:center;justify-content:center;gap:calc(var(--u)*10)"><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:#3c8dde;border-radius:calc(var(--u)*3)"></span><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:#666;border-radius:calc(var(--u)*3)"></span><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:rgb(0,114,107);border-radius:calc(var(--u)*3)"></span></div>
</div></div>
<p style="margin:.6em 0 .2em;font-size:.85em;color:var(--texto-suave)">Ampliación, a tamaño real (240 × 36 px):</p>
<div style="width:240px;max-width:100%;height:36px;box-sizing:border-box;background:#000;border:1px solid #2bd4c8;border-radius:18px;padding:6px 14px;box-shadow:0 0 6px rgba(43,212,200,.45)"><div style="display:flex;justify-content:space-between;align-items:center;height:100%;font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#e6edf3"><span style="color:#2bd4c8">● ReHuse</span><span style="color:#f5b041">1 ▲</span><span style="letter-spacing:1px;color:#7ee787">▮▮▮▮▯</span></div></div>
<figcaption>En reposo: arriba en el centro, con el led de Claude, su proyecto, lo que te espera y la energía de la suscripción. No tapa nada ni toma el foco.</figcaption>
</figure>
|||
<figure class="maqueta vertical" role="img" aria-label="El mismo escritorio con la isla crecida a una franja de 440 × 86 px con un aviso: ReHuse, el cambio «más pequeño» resuelto, con Ver; debajo, la franja a tamaño real" style="margin:0">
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
<div data-escala="isla" style="position:absolute;top:calc(var(--u)*8);left:50%;transform:translateX(-50%);width:calc(var(--u)*440);height:calc(var(--u)*86);box-sizing:border-box;background:#000;border:calc(var(--u)*1) solid #7ee787;border-radius:calc(var(--u)*18);padding:calc(var(--u)*6) calc(var(--u)*14)"><div style="display:flex;justify-content:space-between;align-items:center;height:calc(var(--u)*22);font-family:ui-monospace,Consolas,monospace;font-size:calc(var(--u)*12);color:#e6edf3"><span style="color:#2bd4c8">● ReHuse</span><span style="color:#f5b041">1 ▲</span><span style="letter-spacing:calc(var(--u)*1);color:#7ee787">▮▮▮▮▯</span></div><div style="border-top:1px solid #30404d;margin-top:calc(var(--u)*6);padding-top:calc(var(--u)*8);display:flex;justify-content:space-between;align-items:center;gap:calc(var(--u)*8);font-family:ui-monospace,Consolas,monospace;font-size:calc(var(--u)*12);color:#e6edf3;white-space:nowrap"><span><span style="color:#7ee787">▌</span>ReHuse · «más pequeño» resuelto</span><span style="border:1px solid #7ee787;color:#7ee787;padding:calc(var(--u)*2) calc(var(--u)*8)">VER</span></div></div>
<div style="position:absolute;left:0;right:0;bottom:0;height:calc(var(--u)*48);background:#202020;display:flex;align-items:center;justify-content:center;gap:calc(var(--u)*10)"><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:#3c8dde;border-radius:calc(var(--u)*3)"></span><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:#666;border-radius:calc(var(--u)*3)"></span><span style="width:calc(var(--u)*24);height:calc(var(--u)*24);background:rgb(0,114,107);border-radius:calc(var(--u)*3)"></span></div>
</div></div>
<p style="margin:.6em 0 .2em;font-size:.85em;color:var(--texto-suave)">Ampliación, a tamaño real (440 × 86 px):</p>
<div style="width:440px;max-width:100%;height:86px;box-sizing:border-box;background:#000;border:1px solid #7ee787;border-radius:18px;padding:6px 14px;box-shadow:0 0 8px rgba(126,231,135,.5)"><div style="display:flex;justify-content:space-between;align-items:center;height:22px;font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#e6edf3"><span style="color:#2bd4c8">● ReHuse</span><span style="color:#f5b041">1 ▲</span><span style="letter-spacing:1px;color:#7ee787">▮▮▮▮▯</span></div><div style="border-top:1px solid #30404d;margin-top:6px;padding-top:8px;display:flex;justify-content:space-between;align-items:center;gap:8px;font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#e6edf3;white-space:nowrap"><span><span style="color:#7ee787">▌</span>ReHuse · «más pequeño» resuelto</span><span style="border:1px solid #7ee787;color:#7ee787;padding:2px 8px">VER</span></div></div>
<figcaption>Con un aviso: crece hacia abajo con un muelle, enseña lo que llega y vuelve sola a los pocos segundos, sin robar el foco.</figcaption>
</figure>
:::


**Las dos pantallas están a escala real**: un monitor de 1920 × 1080 px a escala 100 %, reducido entero con el mismo factor (el ancho de la columna entre 1920: 0,31 en el escritorio de este informe y 0,18 en un móvil de 390 px; medido en la página, la isla sale a 240,0 × 36,0 y 440,0 × 86,0 px de la pantalla de referencia). Dentro, la píldora en reposo mide 240 × 36 px, la franja de aviso 440 × 86 px, la barra de tareas 48 px de alto y la ventana de ReHuse 1400 × 860 px, con su menú de 320 px y su cabecera de 80 px, como en su código. A esa escala la isla apenas se lee, que es lo que se busca: ocupa una octava parte del ancho y no tapa nada; por eso cada pantalla lleva debajo su ampliación a tamaño real. En el móvil, las dos columnas se apilan.

#### Lo que se ve y se siente

No es lo que la isla hace, sino cómo se comporta. El detalle es de la interfaz, en la tarea 553.

| Experiencia | Cómo es |
| --- | --- |
| Píldora arriba en el centro | Siempre encima, sin tomar el foco |
| Avisos en franja | Crece hacia abajo con un muelle para enseñar lo que llega y vuelve sola |
| Abrir y cerrar | Se abre con un clic; `Esc` la vuelve a la píldora, nunca mientras escribes |
| Luz de «Claude ha acabado» | Un brillo del color del estado durante unos segundos |
| Estética HUD táctico | Neón del proyecto, brillo de estado y muelle |
| Accesibilidad | Teclado, contraste, lector de pantalla y movimiento reducido |

## Qué hace la primera versión | Lo que verás, una funcionalidad por línea | Funcionalidades {#funcionalidades}

**La primera versión de la isla hace lo de esta lista, y nada más.** La gestión (la cola, el panel y las acciones sobre las tareas) no está en la isla: es de SF desktop, que se diseña en la tarea «Diseñar SF desktop: la aplicación de escritorio que lleva la SF multiproyecto fuera de las sesiones» (556), con su informe «SF desktop». Hablar con Claude desde cada artefacto no va en ella: es el pilar de [La idea](#idea). Lo que es transparente para ti, como servir los documentos y las aplicaciones, está en [la arquitectura](#arquitectura).

| Funcionalidad | Qué hace |
| --- | --- |
| [El monitor de los proyectos activos](#vista-rapida) | Lo que la isla enseña por defecto: el pulso y una línea por proyecto con Claude en marcha, con su turno y su estado resumido |
| [Activar un proyecto](#activar) | Elegirlo en el monitor para que sea el actual: lo que escribes en la isla va a él, sus avisos se destacan y su terminal de Claude Code viene al frente |
| [El pulso](#pulso) | Unas pocas cifras de un vistazo: tareas en curso, subagentes trabajando, lo que te espera, cambios sin resolver y el uso de la suscripción en 5 horas y en 7 días |
| [Lanzar SF desktop](#arquitectura) | Abrir con un clic SF desktop, la aplicación de SF desktop, donde se gestionan los proyectos fuera de las sesiones |
| [El foco](#foco) | En la línea de cada proyecto, la tarea en la que está el propietario, con su número y título corto, o nada si no hay |
| [Cambios](#canal) | Lo que falta por resolver o confirmar, de todos los proyectos, para darlo por bueno o reabrirlo |
| [Bandeja](#canal) | Lo que llega de Claude (preguntas, avisos, «listo para probar»), para contestarlo en su sitio |

> **La interfaz**
> Se diseña en la tarea «Diseñar la interfaz de la isla dinámica de la SF» (553), en su propio informe, a partir de las funcionalidades de esta lista.

## La arquitectura de la solución | Tres capas: Claude Code, sf_proxy y los clientes de escritorio | Arquitectura {#arquitectura}

**Tres capas** (decisión 541): **Claude Code**, con las sesiones y el mod de la SF en cada una; **sf_proxy**, en medio; y los dos **clientes de escritorio**, la isla dinámica y SF desktop. Los clientes hablan con las sesiones solo a través de sf_proxy.

**La isla es un solo programa del escritorio para todas las sesiones**, que arranca con Windows y vive aparte de ellas. Tiene dos piezas propias: la **ventana**, que enseña las funcionalidades (su diseño es de la tarea 553), y el **monitor**, que guarda el registro de lo que va y viene, con su estado, y los datos de cada sesión, y de ahí saca el pulso.

**Depende del proxy único.** La isla usa sf_proxy para los documentos, las aplicaciones y las sesiones; se diseña en la tarea 555, «Diseñar el proxy único de la SF», en su propio informe, «El proxy único de la SF», y la isla no se construye hasta su primera versión (decisión 539).

**SF desktop**, la SF multiproyecto, es el otro cliente de escritorio, que la isla lanza; lleva la gestión fuera de las sesiones y se diseña en la tarea «Diseñar SF desktop: la aplicación de escritorio que lleva la SF multiproyecto fuera de las sesiones» (556), con su informe «SF desktop» (decisión 540).

**Cada sesión de Claude Code se conecta a sf_proxy por su mod**, y se desconecta al cerrarse; así sf_proxy sabe qué sesiones viven y de qué proyecto es cada una, y la isla lo sabe por él. Cómo se conectan es del diseño del proxy (555).

**Cómo se hablan.** Lo que se envía desde una página llega a sf_proxy, que lo lleva al mod de su sesión, y el mod lo pone en el chat como mensaje del propietario; la isla lo apunta en su monitor. De vuelta, el mod manda a sf_proxy los acuses, los estados que da Claude y los datos de la sesión (turno, tareas en curso, subagentes, foco), y sf_proxy los pasa a la isla y a la página. Activar un proyecto también va por sf_proxy: el mod trae su terminal al frente. Para la suscripción, un envoltorio de la línea de estado de Claude Code deja el último uso en un archivo que la isla lee.

**El flujo principal.** Comentas un elemento de una página. sf_proxy lo lleva al mod de su sesión, que lo pone en el chat, y la isla lo apunta como «enviado». Claude lo toma («en curso») y lo hace. Al cambiar la página, o cuando Claude lo da por hecho, la isla lo marca «resuelto» en la página y en la ventana, y tú lo confirmas o lo reabres. Si su sesión ya no está, se queda como no entregado, con «Reintentar».

![](diagramas/isla-sf-piezas.diagrama)

#### Lo que se reutiliza

| Pieza de hoy | Qué hace | Qué pasa con ella |
| --- | --- | --- |
| `hooks/proxy.ts` | Lanza sf_proxy, pone cada petición en el chat como mensaje del propietario, acusa dónde quedó y avisa a la página al empezar y acabar el turno | Conecta la sesión con sf_proxy; el resto sigue igual |
| `hooks/subagentes.ts`, `foco.ts` | Saben qué subagentes viven o han acabado, el foco y los turnos | Son la fuente de los datos de cada sesión |
| Kit de los documentos | Comentarios y respuestas en la columna de herramientas, con su estado | Sigue igual |
| Panel `/sf` | La cola de la sesión dentro de Claude Code | Sigue igual |

## El monitor y el canal | Lo que la isla sigue y enseña de cada sesión | Monitor {#canal}

### El monitor de los proyectos activos {: #vista-rapida}

Lo que la isla enseña por defecto: el pulso y una línea por proyecto con Claude en marcha, con su foco si lo hay, su turno (trabajando, o esperándote desde cuándo) y, en cifras con icono, tareas en curso, subagentes, lo que te espera y listas para probar.

### El pulso {: #pulso}

Unas pocas cifras, sin listas: tareas en curso, subagentes trabajando, cosas que te esperan (preguntas, sesiones esperándote, listas para probar) y cambios sin resolver o sin confirmar; y el uso de la suscripción en 5 horas y en 7 días.

### El foco {: #foco}

La tarea en la que está el propietario en cada sesión: su número y un título corto («551 · Isla dinámica»), o nada. Lo guarda la cola (`cola.py foco`) y el mod ya lo lee. Si se quita, o se cierra su tarea, la isla deja de enseñarlo.

### Activar un proyecto {: #activar}

Elegir un proyecto en el monitor lo hace el actual: lo que escribes en la isla va a él, sus avisos se destacan y su terminal de Claude Code viene al frente. Solo los proyectos con sesión viva.

### El canal

Todo lo que va del propietario a Claude, y de Claude al propietario, pasa por el monitor, que le da un número y su estado y lo guarda. Cada cambio se ve junto a su artefacto, en «Cambios» y, mientras está abierto, cuenta en el pulso.

::: tarjetas 3

### De ida {color=turquesa icono=dialogo}

Comentarios de un documento o de una aplicación (con su sitio), respuestas a las preguntas de un informe y respuestas a lo que pregunta Claude.

### De vuelta {color=naranja icono=aviso}

Acuses (en el chat, en el prompt, no entregado), «Claude está con ello», «En curso» con lo que va a hacer, «Resuelto», preguntas y avisos de Claude, y «listo para probar».

### El estado {color=verde icono=check}

Enviado → en el chat → en curso → resuelto → confirmado por el propietario; o reabierto, que vuelve al chat. Uno no entregado se queda a la vista con «Reintentar».

:::


Claude habla a la isla con la herramienta del mod que ya conoce: `mcp__sf__abrir_pagina` se amplía con el estado de un cambio («en-curso» o «resuelto») y con una pregunta para la Bandeja. El registro se guarda en la carpeta de datos de la isla, una línea por evento, y olvida lo confirmado a los 30 días. No escribe en el proyecto ni en su cola.

## Los datos de cada sesión | De dónde sale cada dato | Datos {#proyectos}

**Ningún dato se inventa.** Los de cada sesión se los manda su mod a la isla a través de sf_proxy, en cada cambio: ya lee la cola, ve los turnos y la lista de subagentes del motor.

| Dato | Fuente | Cuándo llega |
| --- | --- | --- |
| Turno: trabajando, o esperando al propietario desde cuándo | El mod (empieza y acaba cada turno) | En cada turno |
| Tareas en curso, su paso, listas para probar | La cola del proyecto, `.sf/peticiones.json`, que lee el mod | En cada cambio de la cola |
| Subagentes trabajando o terminados sin recoger | La lista de subagentes del motor, que ya usa el mod | Al lanzar o volver un subagente |
| Foco | La cola (`cola.py foco`), que lee el mod | Al cambiar o quitarse |
| Comentarios y respuestas de las páginas | sf_proxy | En el momento |
| Uso de la suscripción | La línea de estado de Claude Code | En cada refresco de la línea de estado |

### La suscripción {: #suscripcion}

Entra en la primera versión (decisión 542). Sale de la línea de estado, la única vía documentada. Claude Code le pasa en cada refresco un JSON con `rate_limits.five_hour` y `rate_limits.seven_day`, cada uno con su porcentaje usado (`used_percentage`) y su hora de reinicio (`resets_at`), solo para suscriptores Pro, Max y Ultra y tras la primera respuesta de la sesión; cada ventana puede faltar por separado. No trae el plan. Un envoltorio recibe el JSON, deja el último uso a la isla y llama a la línea de estado que ya haya, que sigue igual. El uso es de la cuenta: vale el último valor, con su hora; si pasa el reinicio sin uno nuevo, la barra se vacía y lo dice. Si faltan datos, la isla dice por qué.

## Choques con lo decidido | Decisiones que piden más que la primera versión | Choques {#choques}

**Algunas decisiones ya tomadas pedían más que la primera versión.** La de la isla del equipo ya está decidida (538). Las de pantallas (525) y atajo (527) son de interfaz y pasan a la tarea 553. La del frontal de la cola la resuelve SF desktop (540). La suscripción entra (542). No queda ninguna abierta.

::: preguntas 5 plegables

### 13 · Si la primera versión es la isla de la sesión o la del equipo {recomendada=A estado=decidida elegida=B} {: #p13}

«La isla muestra los proyectos con Claude en marcha…» (520) pide ver todos los proyectos, y «La isla arranca siempre al iniciar Windows» (524), que viva aparte de las sesiones. Las dos son la isla del equipo, que necesita un enlace por sesión y un registro de sesiones.

Opción A
:   La isla de la sesión: la lanza el mod con cada sesión y enseña solo su proyecto. Ver todos los proyectos y arrancar con Windows quedan fuera.

Opción B
:   La isla del equipo desde el principio: todos los proyectos y arranque con Windows. Vuelven al diseño cómo se conecta cada sesión, adónde va lo enviado sin sesión, abrir sesiones y activar un proyecto.

Recomendación
:   **A.** Es lo que pide la prueba piloto, reutiliza el camino de hoy entre el mod y sf_proxy, y no obliga a resolver el enlace antes de probar lo básico.

Decisión
:   **B**, la isla del equipo desde la primera versión (decisión 538).

### 14 · Si la primera versión enseña la suscripción {recomendada=A estado=decidida elegida=A} {: #p14}

La 520 pide ver la suscripción, y «La isla saca el uso de la suscripción de un envoltorio de la línea de estado» (523) dice de dónde. No hace falta para comentar ReHuse.

Opción A
:   Sí: el envoltorio de la línea de estado, instalado con el OK del propietario, la energía de 5 horas en la píldora, las dos ventanas en el pulso y el porqué si faltan datos.

Opción B
:   Fuera de la primera versión.

Recomendación
:   **A.** Lo pidió el propietario desde el principio, es una pieza pequeña y aparte (un script y un ajuste) y no necesita la isla del equipo.

Decisión
:   **A**, la suscripción en la isla desde la primera versión (decisión 542).

### 15 · Si la primera versión sigue al propietario entre pantallas {recomendada=A estado=separada destino=tarea_553} {: #p15}

«La isla vive en la pantalla donde está el ratón o la ventana activa» (525). Sin eso, la isla se queda en la pantalla principal.

Opción A
:   Sí: mira la pantalla del ratón y la de la ventana activa cada 300 ms y se mueve cuando cambian, nunca abierta.

Opción B
:   Fuera: en la pantalla principal.

Recomendación
:   **A.** Vive solo en la ventana, no depende de nada más y el propietario trabaja con varias pantallas; si las comprobaciones muestran que mover la ventana falla, se queda en la principal.

### 16 · Si la primera versión es frontal de la cola {recomendada=A estado=decidida elegida=A} {: #p16}

«La isla es el frontal de la cola y del panel» (526): sus acciones se ejecutan en la sesión de cada proyecto.

Opción A
:   Fuera: la cola sigue en el panel de cada sesión.

Opción B
:   Dentro: las acciones del panel desde la isla, ejecutadas en la sesión de cada proyecto por sf_proxy.

Recomendación
:   **A.** Cada sesión ya tiene su panel al lado; la primera versión se centra en ver los proyectos y hablar desde los artefactos, y la cola desde la isla puede venir después.

Decisión
:   **A**: la cola y el panel no van en la isla, sino en SF desktop, que la isla lanza (decisión 540); se diseña en la tarea 556.

### 17 · Si la primera versión tiene el atajo global {recomendada=A estado=separada destino=tarea_553} {: #p17}

«La isla tiene un atajo de teclado global configurable» (527), `Ctrl+Alt+Espacio`. La decisión ya lo dejaba para cuando llegara la vista de proyectos.

Opción A
:   Fuera: la isla se abre con un clic, y en la página se señala con `Ctrl+Mayús+clic`, como hoy.

Opción B
:   Dentro: el atajo, configurable.

Recomendación
:   **A.** Con una sola sesión basta el ratón, y el atajo necesita un paquete más y su configuración.

:::

## Construcción | Por pasos, hasta la prueba piloto con ReHuse | Construcción {#construccion}

Cinco pasos. El primero despeja lo que no se sabe; el último es la prueba piloto. **La isla no se empieza a construir hasta tener la primera versión del proxy único** (tarea 555, decisión 539).

| Paso | Qué deja | De dónde |
| --- | --- | --- |
| 0 · Comprobaciones | Una ventana transparente, arriba en el centro y siempre encima en Windows Home con pywebview, a varias escalas y pantallas; un proceso que arranca con Windows; y el JSON de la línea de estado | Este informe |
| 1 · El proxy único, primera versión | Lo que la isla usa para los documentos y las aplicaciones | Tarea 555 |
| 2 · El puntero | Señalar el elemento de una aplicación React | Informe de la aplicación en marcha |
| 3 · La isla del equipo | La ventana y el monitor en un programa que arranca con Windows y habla con las sesiones por sf_proxy | Este diseño y el de la interfaz (553) |
| 4 · Prueba piloto con ReHuse | Un retoque de punta a punta en su frontal React en marcha | Informe de la aplicación en marcha |

## Separar | Lo que es de otras tareas | Separar {#separar}

::: tarjetas 3

### A las tareas de la aplicación en marcha {: #a-informe-549}

«Crear la isla de la sesión» y «Que la isla sea una para todo el equipo», del informe «Comentar una aplicación web en marcha», se juntan en una: la primera versión ya es la isla del equipo (decisión 538), con este diseño. Cómo se comenta una aplicación React en marcha (el puntero, el componente y su archivo, la recarga en caliente) es de ese informe. El proxy se diseña en la tarea 555.

### A la interfaz {: #a-tarea-553}

«Diseñar la interfaz de la isla dinámica de la SF» (553) define la interfaz a partir de las funcionalidades de este informe, en su propio documento. Se le pasan las preguntas de seguir al propietario entre pantallas y del atajo global. Parte de la versión 1.9 de este informe, en su respaldo.

### El estado de los comentarios, ya en cola {: #a-tareas-529-530}

«Que cada cambio de una página diga a qué comentario responde» (529) y «Que sf_proxy lleve el estado de cada comentario» (530) son la base del monitor. Dónde se hacen lo decide el diseño del proxy (555).

:::

## Tareas | Las que salen de este informe | Tareas {#tareas}

| Orden | Tarea | Tipo | Qué hace |
| --- | --- | --- | --- |
| 1 | Comprobaciones para construir la isla | investigar | Antes de construir la isla: un prototipo de la ventana con pywebview en Windows Home (transparente, arriba en el centro, siempre encima, sin tomar el foco, a varias escalas y pantallas), un proceso que arranca con Windows, y el JSON de la línea de estado. Con informe y una captura. |
| 2 | La isla en los documentos de la SF | documentar | Los textos del anexo en «Cómo funciona la Software Factory», «Cómo funciona el panel» y el arranque, al construirse la isla. |
| 3 | Que el informe deliberativo admita esta estructura | implementar | En una rama, cambiar «Estructura» de la skill `sf:informe_deliberativa` y su plantilla con el texto del anexo. Este informe ya lo sigue, por instrucción del propietario. |
| 4 | Un chip de color libre en el kit de los documentos | implementar | En una rama, añadir a `sf:crear_documentos` un chip en línea o en párrafo propio con un color del tema o `#rrggbb` (por ejemplo `[texto]{: .chip color=malva}`), con su contraste en claro y oscuro, y pasar a él el chip de «La idea» de este informe. |

## Anexo | Texto propuesto para los documentos compartidos | Anexo {#anexo}

Se aplican al construirse la isla, no antes: hasta entonces describen algo que no existe.

#### «Cómo funciona la Software Factory», en «Abrir, contestar y comentar»

> Todo documento que crea la SF se abre por **`sf_proxy`** y se sigue desde la **isla**, la aplicación de escritorio de la SF: una píldora arriba en el centro de la pantalla, por la que comentas, contestas y sigues el estado de lo que pides. Lo que contestas o comentas va al chat de la sesión que abrió la página. La isla vive aparte de las sesiones y arranca con Windows; habla con cada sesión a través de sf_proxy.

#### «Cómo funciona el panel», en la lista de piezas

> - para una página conectada, la isla de escritorio, que usa `sf_proxy` para servir la página y pasa a Claude, como mensaje tuyo, lo que ella envía. La isla sigue viva aunque se cierre la sesión; habla con cada sesión a través de sf_proxy.

#### «Arranque de Claude en la SF», en la tabla de piezas

> | `tools/isla/` | La isla de escritorio: la píldora, sf_proxy y el monitor de las sesiones. |

#### Skill `sf:informe_deliberativa`, en «Estructura»

> 0. En un informe de diseño, el cuerpo empieza por tres secciones, antes de la arquitectura:
>    - **La idea** `{#idea}`: qué se diseña y para qué, el problema que resuelve y en qué se distingue de lo que ya hay.
>    - **Cómo se verá y cómo se sentirá** `{#aspecto}`, si tiene interfaz: maquetas propias a escala real, con una ampliación si no se lee, y lo que es experiencia y no función.
>    - **Qué hace la primera versión** `{#funcionalidades}`: solo lo que el usuario verá, una funcionalidad por línea con el enlace a su apartado; sin lo que le es transparente, ni detalles de implementación, ni decisiones.
>
>    Después va **la arquitectura de la solución** `{#arquitectura}`, en lugar del resumen: solo las piezas, cómo se hablan, qué vive dónde y el flujo principal. Cada apartado habla solo de lo suyo. La interfaz, si la hay, se diseña en otra tarea y su propio informe, a partir de la lista. El informe se ciñe a la primera versión.
>
>    Al final, como anexos: los textos propuestos; **lo decidido** `{#decidido}`, con el alcance, las condiciones, las decisiones y las cuentas de preguntas y tareas.

## Anexo | Lo decidido | Decidido {#decidido}

#### Alcance y condiciones

- Solo la primera versión de la isla (norma del propietario, 17/12/2026).
- La prueba piloto es con ReHuse, en su frontal React en marcha.
- El caso es el del propietario: Windows Home, con las aplicaciones en contenedores Docker dentro de una máquina virtual de VirtualBox. macOS queda fuera de esta versión.
- Comentar una aplicación React en marcha es del informe «Comentar una aplicación web en marcha» ([Separar](#separar)).
- La primera versión es la isla del equipo (decisión 538).
- La isla no se construye hasta la primera versión del proxy único (decisión 539).
- La isla ve el pulso de los proyectos y lanza SF desktop, que lleva la gestión (decisión 540, tarea 556).
- La suscripción entra en la primera versión (decisión 542).
- **No queda ninguna pregunta abierta**; dos pasan a la tarea 553. Salen **cuatro tareas**.

#### Las decisiones

| Nº | Decisión | Qué fija aquí |
| --- | --- | --- |
| 515 | Cada sesión guarda y borra solo sus páginas de sf_proxy | Las páginas y los cambios cuelgan de su sesión |
| 516 | La isla dinámica del kit de comentarios en caliente es una aplicación de escritorio | La isla es una ventana propia del escritorio |
| 517 | sf_proxy mete el kit de comentarios como proxy inverso de la aplicación, con un solo puerto y enrutamiento | El proxy, en la tarea 555 |
| 518 | La isla de escritorio es el canal entre el propietario y Claude, y el monitor de los cambios | El monitor y el canal |
| 519 | sf_proxy pasará a ser parte de la isla de escritorio | El proxy, en la tarea 555 |
| 520 | La isla muestra los proyectos con Claude en marcha y la suscripción, con estética gamer, arriba en el centro | Entra entera, con la suscripción (542) |
| 521 | La isla de la SF se construye con Python y pywebview | La tecnología, comparada abajo |
| 522 | La isla de la SF lleva una estética de HUD táctico contenido | La estética de las maquetas; su detalle, en la interfaz (553) |
| 523 | La isla saca el uso de la suscripción de un envoltorio de la línea de estado | De dónde sale el uso y el porqué si faltan datos |
| 524 | La isla arranca siempre al iniciar Windows | Arranca con Windows: es la isla del equipo (538) |
| 525 | La isla vive en la pantalla donde está el ratón o la ventana activa | Choca; su pregunta pasa a la interfaz (553) |
| 526 | La isla es el frontal de la cola y del panel, y convive con el panel | La cola y el panel, en SF desktop (540, tarea 556) |
| 527 | La isla tiene un atajo de teclado global configurable | Choca; su pregunta pasa a la interfaz (553) |
| 528 | Sin ventana, la isla sigue funcionando con sf_proxy | Sin ventana, la isla sigue sirviendo con sf_proxy; es funcionamiento, no una función de la lista |
| 538 | La primera versión de la isla es la isla del equipo | Un solo proceso para todas las sesiones |
| 539 | La isla se construye cuando el proxy único tenga su primera versión | La construcción espera a la tarea 555 |
| 540 | La isla ve el pulso de los proyectos y lanza SF desktop, funcional fuera de las sesiones | La gestión sale de la isla, a la tarea 556 |
| 541 | Las piezas son tres capas: Claude Code, sf_proxy y la isla dinámica o SF desktop | Los clientes hablan con las sesiones solo por sf_proxy |
| 542 | La suscripción, en la isla desde la primera versión | En el pulso y en la píldora |

#### La tecnología, comparada

La decisión 521 eligió Python con pywebview: en Windows usa el WebView2 de Windows 11, la ventana se hace en HTML como los documentos de la SF. Su riesgo es la ventana transparente, que se comprueba antes de construir; si falla, la interfaz se lleva a Tauri sin rehacerla.

| | Python + pywebview | Python + PySide6 (QML) | Tauri 2 | Electron |
| --- | --- | --- | --- | --- |
| Tamaño e instalación | Paquetes de Python (`pip`), pequeños | Paquetes de Python, unos cientos de MB | Un ejecutable de unos 10 MB, que hay que compilar para cada sistema y publicar aparte | Un ejecutable de más de 100 MB, publicado aparte |
| Interfaz | HTML, CSS y JS, como los documentos de la SF | QML: animaciones con muelle de serie, pero otro lenguaje y nada del kit | HTML | HTML |
| Actualizar con el plugin | Viene con el plugin | Viene con el plugin | Descargar el binario de una versión publicada | Igual que Tauri |
| Firma y avisos del sistema | Sin avisos: corre con el Python del equipo | Sin avisos | Sin firmar, Windows y macOS avisan | Igual que Tauri |
| Ventana, bandeja, atajo | Ventana; bandeja y atajo con paquetes aparte | Ventana y bandeja de serie; atajo aparte | Todo incluido | Todo incluido |
| Memoria en marcha | Baja (WebView2) | Media | La más baja | Alta |
