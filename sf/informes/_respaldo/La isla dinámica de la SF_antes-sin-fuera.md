---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Una píldora arriba en el centro de la pantalla; // por ella hablas con Claude desde lo que genera la SF y sigues cada cambio.
subtitulo: La primera versión de la isla de escritorio de la SF.
version: Versión 2.0 · 17/12/2026
estado: Propuesta · Tarea 551
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de diseño
pie: Informe de la tarea «Diseñar la isla dinámica de la SF» (551). Parte de las decisiones sobre la isla y sf_proxy (515 a 520), del código de sf_proxy (tools/sf_proxy.py), del mod (hooks/proxy.ts, avisos.ts, subagentes.ts, panel.tsx), del kit de los documentos, de la documentación de pywebview y de la de la línea de estado de Claude Code, y del repositorio de referencia dynamic-island (alexddios), leído como inspiración. Espera la decisión del propietario de la Software Factory.
---
# La isla dinámica de la SF

> **Alcance**
> Solo la primera versión de la isla. Lo que vendría después se nombra, sin diseño, en el anexo [Fuera de esta versión](#fuera); el caso, las condiciones y lo decidido, en el anexo [Lo decidido](#decidido).

## La idea | Hablar con Claude desde lo que genera la SF | La idea {#idea}

**La isla es la aplicación de escritorio de la SF que convierte cada artefacto que genera la SF en un sitio desde el que hablar con su sesión de Claude**: un documento, un informe, una página de decisión o una aplicación en marcha. Desde él comentas un punto, contestas sus preguntas o pides un cambio, y ves la respuesta y el estado sin volver al terminal. Es además una píldora siempre encima, arriba en el centro de la pantalla, que te da el pulso de tu sesión: lo que hace Claude, lo que te espera y cómo va cada cambio.

**Lo que añade a lo de hoy.** Hoy un documento habla con su sesión desde su columna de herramientas, y para saber si Claude ya lo hizo hay que mirar el chat; una aplicación en marcha no se puede comentar. Con la isla, **lo que envías desde cualquier artefacto de la sesión pasa por un solo sitio**, que lo lleva al chat y te enseña su estado hasta «Resuelto».

**El problema que resuelve es la dispersión.** Con una sesión trabajando, las páginas en el navegador, el chat en su terminal y la aplicación en otra ventana, saber qué pediste, si Claude está con ello y si ya está hecho obliga a ir de ventana en ventana, y un comentario puede quedarse sin respuesta sin que lo notes. La isla lo junta en **un sitio que no se mueve y no estorba**: pequeña mientras no pasa nada, y abierta solo cuando la necesitas.

**Se distingue del panel** en que el panel vive dentro de Claude Code y lleva la cola, mientras que la isla vive fuera, en el escritorio, encima de lo que estás mirando, y habla desde los artefactos. Conviven: la isla no toca la cola.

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
<figcaption>En reposo: arriba en el centro, con el led de Claude, su proyecto, lo que te espera y, si entra la suscripción, su energía. No tapa nada ni toma el foco.</figcaption>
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

**La primera versión de la isla hace lo de esta lista, y nada más.** Hablar con Claude desde cada artefacto no va en ella: es el pilar de [La idea](#idea). Lo que es transparente para ti, como servir los documentos y las aplicaciones, está en [la arquitectura](#arquitectura).

| Funcionalidad | Qué hace |
| --- | --- |
| [El monitor](#vista-rapida) | Lo que la isla enseña por defecto: el pulso y la línea de su proyecto, con su turno y su estado resumido |
| [El pulso](#pulso) | Unas pocas cifras de un vistazo: tareas en curso, subagentes trabajando, lo que te espera, cambios sin resolver y, si entra, la suscripción |
| [El foco](#foco) | La tarea en la que está el propietario, con su número y título corto, o nada si no hay |
| [Cambios](#canal) | Lo que falta por resolver o confirmar en la sesión, para darlo por bueno o reabrirlo |
| [Bandeja](#canal) | Lo que llega de Claude (preguntas, avisos, «listo para probar»), para contestarlo en su sitio |

> **La interfaz**
> Se diseña en la tarea «Diseñar la interfaz de la isla dinámica de la SF» (553), en su propio informe, a partir de las funcionalidades de esta lista.

## La arquitectura de la solución | La isla de la sesión: ventana, sf_proxy y monitor, hija del mod | Arquitectura {#arquitectura}

**La isla es un programa con tres piezas, hijo del mod de la SF en la sesión de Claude Code.** La **ventana** enseña las funcionalidades; su diseño es de la tarea 553. **sf_proxy** sirve en un solo puerto los documentos de la SF, conectados y comentables como hoy, y cada aplicación por su dirección, `<aplicación>.localhost:<puerto>`, con el puntero dentro. El **monitor** guarda el registro de lo que va y viene, con su estado, y los datos de la sesión, y de ahí saca el pulso. El mod lanza la isla con la sesión, y la isla muere con ella.

**Cómo se hablan.** Las páginas hablan con sf_proxy por su ruta y su token; el puntero de una aplicación, por un canal de eventos. sf_proxy lo pasa al monitor, que lo apunta y escribe una línea por cada cosa que va al chat. El mod lee esas líneas, como hoy las de sf_proxy, y las pone en el chat como mensaje del propietario. De vuelta, el mod manda a la isla, por la ruta de avisos de sf_proxy, los acuses, los estados que da Claude y los datos de la sesión, y el monitor los da a la ventana y a la página. Si entra la suscripción, un envoltorio de la línea de estado de Claude Code deja el último uso en un archivo que la isla lee.

**El flujo principal.** Comentas un elemento de una página. sf_proxy lo recoge; el monitor lo apunta como «enviado» y lo pasa al mod, que lo pone en el chat. Claude lo toma («en curso») y lo hace. Al cambiar la página, o cuando Claude lo da por hecho, el monitor lo marca «resuelto» en la página y en la ventana, y tú lo confirmas o lo reabres.

![](diagramas/isla-sf-piezas.diagrama)

#### Lo que se reutiliza

| Pieza de hoy | Qué hace | Qué pasa con ella |
| --- | --- | --- |
| `tools/sf_proxy.py` | Servidor de una sesión, hijo del mod, solo en `127.0.0.1`: sirve cada página con un token, numera sus peticiones y las pasa al mod por la salida estándar | Su código pasa a la isla casi entero; las rutas no cambian |
| `hooks/proxy.ts` | Lanza sf_proxy, pone cada petición en el chat como mensaje del propietario, acusa dónde quedó y avisa a la página al empezar y acabar el turno | Lanza la isla en vez de sf_proxy; el resto sigue igual |
| `hooks/subagentes.ts`, `foco.ts` | Saben qué subagentes viven o han acabado, el foco y los turnos | Son la fuente de los datos de la sesión |
| Kit de los documentos | Comentarios y respuestas en la columna de herramientas, con su estado | Sigue igual |
| Panel `/sf` | La cola de la sesión dentro de Claude Code | Sigue igual |

## El monitor y el canal | Lo que la isla sigue y enseña de la sesión | Monitor {#canal}

### El monitor {: #vista-rapida}

Lo que la isla enseña por defecto: el pulso y la línea de su proyecto, con su foco si lo hay, su turno (trabajando, o esperándote desde cuándo) y, en cifras con icono, tareas en curso, subagentes, lo que te espera y listas para probar.

### El pulso {: #pulso}

Unas pocas cifras, sin listas: tareas en curso, subagentes trabajando, cosas que te esperan (preguntas, la sesión esperándote, listas para probar) y cambios sin resolver o sin confirmar; si entra la suscripción, su uso en 5 horas y en 7 días.

### El foco {: #foco}

La tarea en la que está el propietario en la sesión: su número y un título corto («551 · Isla dinámica»), o nada. Lo guarda la cola (`cola.py foco`) y el mod ya lo lee. Si se quita, o se cierra su tarea, la isla deja de enseñarlo.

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


Claude habla a la isla con la herramienta del mod que ya conoce: `mcp__sf__abrir_pagina` se amplía con el estado de un cambio («en-curso» o «resuelto», como ya admite la ruta de avisos de sf_proxy) y con una pregunta para la Bandeja. El registro se guarda en la carpeta de datos de la isla, una línea por evento, y olvida lo confirmado a los 30 días. No escribe en el proyecto ni en su cola.

## Los datos de la sesión | De dónde sale cada dato | Datos {#proyectos}

**Ningún dato se inventa.** Los de la sesión se los manda su mod a la isla en cada cambio: ya lee la cola, ve los turnos y la lista de subagentes del motor.

| Dato | Fuente | Cuándo llega |
| --- | --- | --- |
| Turno: trabajando, o esperando al propietario desde cuándo | El mod (empieza y acaba cada turno) | En cada turno |
| Tareas en curso, su paso, listas para probar | La cola del proyecto, `.sf/peticiones.json`, que lee el mod | En cada cambio de la cola |
| Subagentes trabajando o terminados sin recoger | La lista de subagentes del motor, que ya usa el mod | Al lanzar o volver un subagente |
| Foco | La cola (`cola.py foco`), que lee el mod | Al cambiar o quitarse |
| Comentarios y respuestas de las páginas | sf_proxy, dentro de la isla | En el momento |
| Uso de la suscripción, si entra | La línea de estado de Claude Code | En cada refresco de la línea de estado |

### La suscripción {: #suscripcion}

Si entra ([pregunta 14](#p14)), sale de la línea de estado, la única vía documentada. Claude Code le pasa en cada refresco un JSON con `rate_limits.five_hour` y `rate_limits.seven_day`, cada uno con su porcentaje usado (`used_percentage`) y su hora de reinicio (`resets_at`), solo para suscriptores Pro, Max y Ultra y tras la primera respuesta de la sesión; cada ventana puede faltar por separado. No trae el plan. Un envoltorio recibe el JSON, deja el último uso a la isla y llama a la línea de estado que ya haya, que sigue igual. El uso es de la cuenta: vale el último valor, con su hora; si pasa el reinicio sin uno nuevo, la barra se vacía y lo dice. Si faltan datos, la isla dice por qué.

## sf_proxy dentro de la isla | Un puerto, por nombre, sin romper los documentos | sf_proxy {#sf-proxy}

**El servidor de sf_proxy pasa a la isla casi tal cual.** Las rutas de las páginas (`/p/<token>/…`, `/api/…`, `/sf/estado`) no cambian: los documentos de hoy funcionan sin tocarlos.

::: tarjetas 3

### Arranque {color=turquesa icono=codigo}

El mod lanza la isla como hoy lanza sf_proxy, y la isla muere con la sesión. Si el puerto fijo está ocupado, toma otro y se lo dice al mod. Si la ventana no abre, sigue sirviendo.

### Un solo puerto {color=naranja icono=lupa}

`127.0.0.1:<puerto>` sirve los documentos como hoy; cada aplicación entra por `<aplicación>.localhost:<puerto>`, con sus rutas desde `/`, su websocket de Vite y su propio origen.

### Seguridad local {color=verde icono=check}

Solo `127.0.0.1`, token por apertura, peticiones numeradas y ritmo limitado, `Host` y `Origin` comprobados, sin CORS. Solo reenvía a destinos de la propia máquina.

:::

## Choques con lo decidido | Decisiones que piden más que la primera versión | Choques {#choques}

**Cinco decisiones ya tomadas piden más que la primera versión.** Dos son de interfaz, seguir al propietario entre pantallas (525) y el atajo global (527), y sus preguntas pasan a la tarea 553. No se cambian aquí: para cada una, la pregunta es meterla en la primera versión o dejarla fuera, con recomendación. Lo que quede fuera se suma al anexo [Fuera de esta versión](#fuera).

::: preguntas 5 plegables

### 13 · Si la primera versión es la isla de la sesión o la del equipo {recomendada=A} {: #p13}

«La isla muestra los proyectos con Claude en marcha…» (520) pide ver todos los proyectos, y «La isla arranca siempre al iniciar Windows» (524), que viva aparte de las sesiones. Las dos son la isla del equipo, que necesita un enlace por sesión y un registro de sesiones.

Opción A
:   La isla de la sesión: la lanza el mod con cada sesión y enseña solo su proyecto. Ver todos los proyectos y arrancar con Windows quedan fuera.

Opción B
:   La isla del equipo desde el principio: todos los proyectos y arranque con Windows. Vuelven al diseño cómo se conecta cada sesión, adónde va lo enviado sin sesión, abrir sesiones y activar un proyecto.

Recomendación
:   **A.** Es lo que pide la prueba piloto, reutiliza el camino de hoy entre el mod y sf_proxy, y no obliga a resolver el enlace antes de probar lo básico.

### 14 · Si la primera versión enseña la suscripción {recomendada=A} {: #p14}

La 520 pide ver la suscripción, y «La isla saca el uso de la suscripción de un envoltorio de la línea de estado» (523) dice de dónde. No hace falta para comentar ReHuse.

Opción A
:   Sí: el envoltorio de la línea de estado, instalado con el OK del propietario, la energía de 5 horas en la píldora, las dos ventanas en el pulso y el porqué si faltan datos.

Opción B
:   Fuera de la primera versión.

Recomendación
:   **A.** Lo pidió el propietario desde el principio, es una pieza pequeña y aparte (un script y un ajuste) y no necesita la isla del equipo.

### 15 · Si la primera versión sigue al propietario entre pantallas {recomendada=A estado=separada destino=tarea_553} {: #p15}

«La isla vive en la pantalla donde está el ratón o la ventana activa» (525). Sin eso, la isla se queda en la pantalla principal.

Opción A
:   Sí: mira la pantalla del ratón y la de la ventana activa cada 300 ms y se mueve cuando cambian, nunca abierta.

Opción B
:   Fuera: en la pantalla principal.

Recomendación
:   **A.** Vive solo en la ventana, no depende de nada más y el propietario trabaja con varias pantallas; si las comprobaciones muestran que mover la ventana falla, se queda en la principal.

### 16 · Si la primera versión es frontal de la cola {recomendada=A} {: #p16}

«La isla es el frontal de la cola y del panel» (526): sus acciones se ejecutan en la sesión de cada proyecto.

Opción A
:   Fuera: la cola sigue en el panel, que está en la misma sesión.

Opción B
:   Dentro, solo para su sesión: las acciones del panel desde la isla, por el mismo camino que sus botones.

Recomendación
:   **A.** En la isla de una sesión, el panel ya hace lo mismo al lado; duplicarlo no aporta a la prueba piloto.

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

Seis pasos. El primero despeja lo que no se sabe; el último es la prueba piloto.

| Paso | Qué deja | De dónde |
| --- | --- | --- |
| 0 · Comprobaciones | Una ventana transparente, arriba en el centro y siempre encima en Windows Home con pywebview, a varias escalas y pantallas; la cookie de ReHuse en `rehuse.localhost` por `http://`; y, si entra la suscripción, el JSON de la línea de estado | Este informe |
| 1 · El modo aplicación de sf_proxy | Reenvío con websockets, enrutamiento por nombre y versión nueva con cada actualización de Vite | Informe de la aplicación en marcha |
| 2 · El puntero | Señalar el elemento de una aplicación React | Informe de la aplicación en marcha |
| 3 · La isla de la sesión | sf_proxy, el monitor y la ventana en un programa que lanza el mod | Informe de la aplicación en marcha, este diseño y el de la interfaz (553) |
| 4 · Entrar en una aplicación | La dirección fija de cada aplicación, desde la isla o desde Claude | Informe de la aplicación en marcha |
| 5 · Prueba piloto con ReHuse | Un retoque de punta a punta en su frontal React en marcha | Informe de la aplicación en marcha |

## Separar | Lo que es de otras tareas | Separar {#separar}

::: tarjetas 3

### A las tareas de la aplicación en marcha {: #a-informe-549}

«Crear la isla de la sesión», del informe «Comentar una aplicación web en marcha», se construye con este diseño. Cómo se comenta una aplicación React en marcha (el puntero, el componente y su archivo, la recarga en caliente) es de ese informe, igual que sus dos preguntas abiertas: cómo distingue sf_proxy cada aplicación en el puerto único y cómo se pasa de sf_proxy de hoy a la isla. «Que la isla sea una para todo el equipo» queda fuera de esta versión.

### A la interfaz {: #a-tarea-553}

«Diseñar la interfaz de la isla dinámica de la SF» (553) define la interfaz a partir de las funcionalidades de este informe, en su propio documento. Se le pasan las preguntas de seguir al propietario entre pantallas y del atajo global. Parte de la versión 1.9 de este informe, en su respaldo.

### El estado de los comentarios, ya en cola {: #a-tareas-529-530}

«Que cada cambio de una página diga a qué comentario responde» (529) y «Que sf_proxy lleve el estado de cada comentario» (530) son la base del monitor. Se propone hacerlas sobre el sf_proxy de la isla de la sesión, en cuanto exista, y no sobre el de hoy, para no hacerlas dos veces.

:::

## Tareas | Las que salen de este informe | Tareas {#tareas}

| Orden | Tarea | Tipo | Qué hace |
| --- | --- | --- | --- |
| 1 | Comprobaciones para construir la isla | investigar | Antes de «Crear la isla de la sesión»: un prototipo de la ventana con pywebview en Windows Home (transparente, arriba en el centro, siempre encima, sin tomar el foco, a varias escalas y pantallas), la cookie de ReHuse en `rehuse.localhost` y, si entra la suscripción, el JSON de la línea de estado. Con informe y una captura. |
| 2 | La isla en los documentos de la SF | documentar | Los textos del anexo en «Cómo funciona la Software Factory», «Cómo funciona el panel» y el arranque, al cerrarse «Crear la isla de la sesión». |
| 3 | Que el informe deliberativo admita esta estructura | implementar | En una rama, cambiar «Estructura» de la skill `sf:informe_deliberativa` y su plantilla con el texto del anexo. Este informe ya lo sigue, por instrucción del propietario. |
| 4 | Un chip de color libre en el kit de los documentos | implementar | En una rama, añadir a `sf:crear_documentos` un chip en línea o en párrafo propio con un color del tema o `#rrggbb` (por ejemplo `[texto]{: .chip color=malva}`), con su contraste en claro y oscuro, y pasar a él el chip de «La idea» de este informe. |

## Anexo | Texto propuesto para los documentos compartidos | Anexo {#anexo}

Se aplican al cerrarse «Crear la isla de la sesión», no antes: hasta entonces describen algo que no existe.

#### «Cómo funciona la Software Factory», en «Abrir, contestar y comentar»

> Todo documento que crea la SF se abre por **`sf_proxy`**, que vive en la **isla**, la aplicación de escritorio de la SF: una píldora arriba en el centro de la pantalla, por la que comentas, contestas y sigues el estado de lo que pides. Escucha solo en tu equipo y da a cada apertura un token nuevo. Lo que contestas o comentas va al chat de la sesión que abrió la página. La isla la lanza el mod con la sesión y muere con ella.

#### «Cómo funciona el panel», en la lista de piezas

> - para una página conectada, la isla de escritorio, con `sf_proxy` (`tools/sf_proxy.py`) dentro, que sirve la página con un token nuevo en cada apertura y pasa a Claude, como mensaje tuyo, lo que ella envía. Es de esa sesión y muere con ella.

#### «Arranque de Claude en la SF», en la tabla de piezas

> | `tools/isla/` | La isla de escritorio: la píldora, sf_proxy y el monitor de su sesión. |

#### Skill `sf:informe_deliberativa`, en «Estructura»

> 0. En un informe de diseño, el cuerpo empieza por tres secciones, antes de la arquitectura:
>    - **La idea** `{#idea}`: qué se diseña y para qué, el problema que resuelve y en qué se distingue de lo que ya hay.
>    - **Cómo se verá y cómo se sentirá** `{#aspecto}`, si tiene interfaz: maquetas propias a escala real, con una ampliación si no se lee, y lo que es experiencia y no función.
>    - **Qué hace la primera versión** `{#funcionalidades}`: solo lo que el usuario verá, una funcionalidad por línea con el enlace a su apartado; sin lo que le es transparente, ni detalles de implementación, ni decisiones.
>
>    Después va **la arquitectura de la solución** `{#arquitectura}`, en lugar del resumen: solo las piezas, cómo se hablan, qué vive dónde y el flujo principal. Cada apartado habla solo de lo suyo. La interfaz, si la hay, se diseña en otra tarea y su propio informe, a partir de la lista. El informe se ciñe a la primera versión.
>
>    Al final, como anexos: los textos propuestos; **lo decidido** `{#decidido}`, con el alcance, las condiciones, las decisiones y las cuentas de preguntas y tareas; **fuera de esta versión** `{#fuera}`, una línea por cosa y sin diseño; y las referencias.

## Anexo | Lo decidido | Decidido {#decidido}

#### Alcance y condiciones

- Solo la primera versión de la isla (norma del propietario, 17/12/2026); lo demás, en [Fuera de esta versión](#fuera).
- La prueba piloto es con ReHuse, en su frontal React en marcha.
- El caso es el del propietario: Windows Home, con las aplicaciones en contenedores Docker dentro de una máquina virtual de VirtualBox. macOS queda fuera de esta versión.
- Comentar una aplicación React en marcha es del informe «Comentar una aplicación web en marcha» ([Separar](#separar)).
- Quedan **tres preguntas abiertas**, las de [Choques con lo decidido](#choques); dos más pasan a la tarea 553. Salen **cuatro tareas**.

#### Las decisiones

| Nº | Decisión | Qué fija aquí |
| --- | --- | --- |
| 515 | Cada sesión guarda y borra solo sus páginas de sf_proxy | Las páginas y los cambios cuelgan de su sesión |
| 516 | La isla dinámica del kit de comentarios en caliente es una aplicación de escritorio | La isla es una ventana propia del escritorio |
| 517 | sf_proxy mete el kit de comentarios como proxy inverso de la aplicación, con un solo puerto y enrutamiento | Un puerto para todo; cómo se distingue cada aplicación sigue abierto en el informe de la aplicación en marcha |
| 518 | La isla de escritorio es el canal entre el propietario y Claude, y el monitor de los cambios | El monitor y el canal |
| 519 | sf_proxy pasará a ser parte de la isla de escritorio | sf_proxy vive en la isla |
| 520 | La isla muestra los proyectos con Claude en marcha y la suscripción, con estética gamer, arriba en el centro | Entran la estética y la posición; chocan ver todos los proyectos ([pregunta 13](#p13)) y la suscripción ([pregunta 14](#p14)) |
| 521 | La isla de la SF se construye con Python y pywebview | La tecnología, comparada abajo |
| 522 | La isla de la SF lleva una estética de HUD táctico contenido | La estética de las maquetas; su detalle, en la interfaz (553) |
| 523 | La isla saca el uso de la suscripción de un envoltorio de la línea de estado | De dónde sale el uso y el porqué si faltan datos, si entra ([pregunta 14](#p14)) |
| 524 | La isla arranca siempre al iniciar Windows | Choca: arrancar con Windows es de la isla del equipo ([pregunta 13](#p13)) |
| 525 | La isla vive en la pantalla donde está el ratón o la ventana activa | Choca; su pregunta pasa a la interfaz (553) |
| 526 | La isla es el frontal de la cola y del panel, y convive con el panel | Choca: [pregunta 16](#p16) |
| 527 | La isla tiene un atajo de teclado global configurable | Choca; su pregunta pasa a la interfaz (553) |
| 528 | Sin ventana, la isla sigue funcionando con sf_proxy | Sin ventana, la isla sigue sirviendo con sf_proxy; es funcionamiento, no una función de la lista |

#### La tecnología, comparada

La decisión 521 eligió Python con pywebview: en Windows usa el WebView2 de Windows 11, la ventana se hace en HTML como los documentos de la SF y el servidor es el código de sf_proxy. Su riesgo es la ventana transparente, que se comprueba antes de construir; si falla, la interfaz se lleva a Tauri sin rehacerla.

| | Python + pywebview | Python + PySide6 (QML) | Tauri 2 | Electron |
| --- | --- | --- | --- | --- |
| Tamaño e instalación | Paquetes de Python (`pip`), pequeños | Paquetes de Python, unos cientos de MB | Un ejecutable de unos 10 MB, que hay que compilar para cada sistema y publicar aparte | Un ejecutable de más de 100 MB, publicado aparte |
| sf_proxy | El mismo código, en el mismo proceso | El mismo código, en el mismo proceso | Reescrito en Rust o lanzado como proceso aparte | Reescrito en Node o lanzado aparte |
| Interfaz | HTML, CSS y JS, como los documentos de la SF | QML: animaciones con muelle de serie, pero otro lenguaje y nada del kit | HTML | HTML |
| Actualizar con el plugin | Viene con el plugin | Viene con el plugin | Descargar el binario de una versión publicada | Igual que Tauri |
| Firma y avisos del sistema | Sin avisos: corre con el Python del equipo | Sin avisos | Sin firmar, Windows y macOS avisan | Igual que Tauri |
| Ventana, bandeja, atajo | Ventana; bandeja y atajo con paquetes aparte | Ventana y bandeja de serie; atajo aparte | Todo incluido | Todo incluido |
| Memoria en marcha | Baja (WebView2) | Media | La más baja | Alta |

## Anexo | Fuera de esta versión | Fuera {#fuera}

Lo que se pensó para después y no entra en la primera versión, sin diseño. Si alguna pregunta de los choques deja algo fuera, se suma aquí.

- La isla del equipo: una para todas las sesiones, aparte de ellas, con un enlace por sesión y un registro de sesiones.
- Ver todos los proyectos con Claude en marcha: el monitor de todos, al pasar el ratón por la píldora, y sus fichas.
- Activar un proyecto: hacerlo el actual, traer su terminal y abrir sesión si falta.
- Llevar lo enviado desde un artefacto a otra sesión del proyecto cuando la suya ya no existe.
- Encargos escritos en la isla a cualquier proyecto.
- Abrir y retomar sesiones de Claude Code desde la isla.
- El panel de la SF dentro de la isla, con las acciones de la cola en la sesión de cada proyecto (decisión 526).
- Arrancar con Windows (decisión 524).
- Seguir al propietario entre pantallas (decisión 525) y plegarse ante una pantalla completa.
- El atajo global (decisión 527), atravesar clics y «No molestar».
- Las secciones Proyectos, Páginas, Uso y Ajustes de la vista abierta, y los ajustes (abrir al pasar el ratón, duración de los avisos, acento, confeti, terminal, proyectos ocultos).
- El confeti y la estética completa.
- Ver sesiones sin la SF leyendo los archivos internos de Claude Code.
- «Claude te espera», abrir cualquier documento o aplicación por su nombre, los documentos de la SF comentados desde la isla, un registro del día y avisos de versión nueva.
- Actualizar la isla con el plugin y probarla en macOS.
- Preguntas cerradas como fuera de alcance: cómo se conecta cada sesión a la isla (1), adónde va lo enviado si su sesión ya no está (7), si la isla abre y retoma sesiones (11) y qué hace activar un proyecto (12).
- Tareas que eran de esto: «La vista abierta completa de la isla», «La isla, frontal de la cola» y «Actualizar la isla con el plugin, y macOS».

## Anexo | La isla de referencia: lo que tomamos de dynamic-island | Referencia {#referencia}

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

**De su vista abierta**, que el propietario mandó en dos capturas (la pestaña de Claude y los ajustes), sirve la disposición: navegación por secciones a la izquierda, tarjetas a la derecha y una franja arriba con las píldoras de estado (la hora no: la da Windows). También sirven tal cual el **ritmo de uso** con dos barras, los **proyectos como fichas** (clic para continuar, clic derecho para una sesión nueva), «**Nueva sesión**» y «**Retomar la última**» y casi todos sus **ajustes**. No sirven la **actividad de 7 días** como mapa de 7 × 24 (el monitor aquí es solo el [pulso](#pulso)), la música, las notas, el calendario, las apps, el portapapeles ni el sistema, ni los tokens y mensajes de hoy, que saca de archivos internos de Claude Code. Su ritmo de uso dice «Claude Code no dice cuándo se reinicia»; la línea de estado sí lo da (`resets_at`). Su diseño es de la interfaz (tarea 553).

**Cambia poco de las recomendaciones.** La tecnología sigue en Python con una ventana web: QML encaja con su escritorio, pero en Windows sería PySide6, más pesado y sin reutilizar el HTML de la SF (ver [la tecnología, comparada](#decidido)). La estética recomendada gana su brillo de estado y el confeti, y la interfaz, el muelle, la franja de avisos y el plegado.
