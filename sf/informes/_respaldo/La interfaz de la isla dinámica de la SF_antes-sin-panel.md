---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Una píldora arriba en el centro que crece cuando hace falta; // abierta, el pulso de tus proyectos y su panel.
subtitulo: La interfaz de la primera versión de la isla dinámica de la SF.
version: Versión 1.0 · 17/12/2026
estado: Propuesta · Tarea 553
tarea: 553
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de diseño
pie: Informe de la tarea «Diseñar la interfaz de la isla dinámica de la SF» (553). Parte de la sección «La interfaz» del informe «La isla dinámica de la SF» en su versión 1.9, de las decisiones sobre la isla y del panel de la SF. Datos de ejemplo ficticios. Espera la decisión del propietario de la Software Factory.
---
# La interfaz de la isla dinámica de la SF

> **Alcance**
> Solo lo que ves y tocas en la primera versión: la píldora, los avisos, la isla abierta con el monitor, el panel y la bandeja, sus estados, los gestos y el atajo. Lo que la isla hace por dentro está en «La isla dinámica de la SF». Proyectos, tareas y textos de las maquetas son inventados.

> [!aviso]
> Este diseño sigue el encargo del propietario: la primera versión ve todos los proyectos activos, deja activar uno, lleva el panel y tiene el atajo global. «La isla dinámica de la SF» tiene abiertas preguntas que podrían dejar parte de esto fuera; si así se decide, se quita aquí su apartado y lo demás no cambia.


## Resumen | La isla, de un vistazo | Resumen {#resumen}

**La isla tiene cinco formas y todas cuelgan de la píldora.** En reposo es una píldora de 240 × 36 px arriba en el centro, siempre encima y sin tomar nunca el foco. Cuando llega algo de Claude crece un momento en un aviso y vuelve sola. Un clic o el atajo global la abren hacia abajo, en un panel de 960 × 520 px que empieza siempre por **el monitor**: el pulso en una fila de cifras y una línea por proyecto activo. Desde ahí se pasa al **panel de la SF**, con las tareas de cada proyecto y sus acciones, y a la **bandeja**, con lo que te espera.

**Activar un proyecto es un clic en su línea del monitor**: pasa a ser el actual, su terminal viene al frente y la isla vuelve a la píldora con su nombre. La estética es un HUD táctico con algo de juego: fondo casi negro, filetes finos con chaflán, cifras monoespaciadas, el color de cada proyecto como un neón fino, la suscripción como barras de energía y un brillo cuando Claude acaba.

Quedan **cuatro preguntas abiertas**, cada una junto a lo que pregunta: qué hace activar un proyecto, qué acciones del panel lleva la isla, si la bandeja junta lo que te espera y lo que está en marcha, y adónde lleva el atajo global.

![](diagramas/isla-interfaz-estados.diagrama)

## Recorridos | Cuatro momentos de un día con varios proyectos | Recorridos {#recorridos}

**Lía**, la protagonista ficticia, trabaja a la vez en tres proyectos con Claude: **Atlas**, **Brújula** y **Faro**. Los cuatro recorridos cubren todo lo que hace la primera versión; cada uno dice su momento clave y qué ve Lía si algo falla.

::: tarjetas 2 plegables

### Ver el pulso y activar un proyecto {color=turquesa icono=lupa}

1. La píldora está en ámbar: dice «2 ▲».
2. Lía la pulsa y se abre en el monitor.
3. Ve que Faro la espera desde hace 12 minutos.
4. Pulsa la línea de Faro.

Momento clave
:   La terminal de Faro viene al frente y la píldora ya dice «FARO»: dos clics desde que lo vio.

Si falla
:   Si la terminal no se puede traer, Faro pasa igual a ser el actual y un aviso dice «No he podido traer la terminal de Faro: está en la barra de tareas».

### Contestar a Claude desde un aviso {color=naranja icono=dialogo}

1. Mientras Lía escribe en otro sitio, la píldora crece: «ATLAS · PREGUNTA DE CLAUDE».
2. Pulsa «Contestar» y la isla se abre en la bandeja, con el campo listo.
3. Escribe y pulsa `Ctrl+Intro`.

Momento clave
:   La pregunta pasa a «En marcha · enviado» sin haber buscado la terminal de Atlas.

Si falla
:   Si no llega, la línea dice «No entregado» con «Reintentar», y lo escrito sigue ahí.

### Poner en curso una tarea desde el panel {color=verde icono=check}

1. Lía abre la isla y pulsa «Panel».
2. Elige Brújula en las pestañas de proyecto.
3. En «Pendientes», pulsa «Poner en curso» en la tarea 31.

Momento clave
:   La fila dice «Enviado a su sesión» y, al poco, la tarea sube a «En curso» con su subagente.

Si falla
:   Si la tarea había cambiado entretanto, no se hace nada y la fila dice «La tarea 31 ya no está pendiente»; el panel se pone al día.

### Llegar sin el ratón {color=info icono=codigo}

1. Lía tiene el foco en su editor y pulsa `Ctrl+Alt+Espacio`.
2. La isla se abre donde dice el atajo ([pregunta 4](#p4)).
3. Con las flechas elige y con `Intro` actúa; `Esc` la devuelve a la píldora.

Momento clave
:   Contesta o activa sin tocar el ratón ni perder de vista su editor.

Si falla
:   Si otro programa ya usa la combinación, la isla lo dice al arrancar y ofrece cambiarla.

:::

**Pantallas.** Cada una tiene un recorrido que llega a ella, y cada recorrido acaba en una:

| Pantalla | Se llega desde | Para qué |
| --- | --- | --- |
| Píldora | Siempre a la vista | Saber de un vistazo si algo te espera |
| Aviso | Llega algo de Claude | Enterarte sin perder el foco |
| Monitor | Clic en la píldora o atajo | Ver el pulso y activar un proyecto |
| Panel de la SF | «Panel» en la isla abierta | Ver las tareas de un proyecto y hacerlas avanzar |
| Bandeja | Un aviso, «Te espera» o «Bandeja» | Contestar y confirmar lo que te espera |

La isla tiene un solo nivel: no abre ventanas encima de sí misma. Lo que hay que confirmar o escribir se hace en su línea.

## La píldora en reposo | Pequeña, quieta y siempre encima | Píldora {#reposo}

**La píldora te dice en un segundo si algo te espera.** Mide 240 × 36 px y vive arriba en el centro de la pantalla en la que trabajas, a 6 px del borde. Está siempre encima y nunca toma el foco: puedes seguir escribiendo debajo. Al pasar el ratón se ensancha unos píxeles, para que sepas que se puede pulsar.

::: columnas

<figure class="maqueta vertical" role="img" aria-label="Escritorio de 1920 × 1080 a escala, con una ventana abierta y la isla en reposo arriba en el centro; debajo, la píldora a tamaño real" style="margin:0">
<div class="mq-pant" aria-hidden="true"><div class="mq-esc">
<div class="mq-ven"><div class="mq-vent">Atlas · Informes</div><div class="mq-lat"></div><div class="mq-lin"></div><div class="mq-lin corta"></div><div class="mq-lin"></div><div class="mq-lin corta"></div></div>
<div class="mq-pos"><div class="i i-pil"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">2 ▲</span><span class="c-ver">▮▮▮▯▯</span></div></div>
<div class="mq-barra"></div>
</div></div>
<p class="mq-rot">Ampliación, a tamaño real (240 × 36 px):</p>
<div class="mq-amp" aria-hidden="true" style="width:min(240px,100%)"><div style="--u:calc(100cqw / 240)"><div class="i i-pil"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">2 ▲</span><span class="c-ver">▮▮▮▯▯</span></div></div></div>
<figcaption>En reposo, a escala real en una pantalla de 1920 × 1080: ocupa una octava parte del ancho y no tapa nada.</figcaption>
</figure>
|||
De izquierda a derecha, la píldora enseña cuatro cosas:

Proyecto actual
:   Su nombre en su color, con el led del turno de Claude: lleno mientras trabaja, ▲ si te espera.

Proyectos activos
:   Un punto por proyecto con Claude en marcha, cada uno en su color. Pasar el ratón por un punto dice su nombre y su turno.

Te espera
:   Cuántas cosas esperan tu respuesta en la bandeja. En ámbar si alguna lleva más de diez minutos.

Energía
:   Lo que queda de la ventana de 5 horas de la suscripción, en cinco segmentos. Pasar el ratón da el porcentaje y cuánto falta para que se reinicie.

El borde toma el color del proyecto actual, como un neón fino.

:::

**Sus estados se distinguen por la forma y la palabra, no solo por el color.** A tamaño real:

<div class="mq-fila-pil" aria-hidden="true" style="--u:1px">
<figure><div class="i i-pil"><span class="c-cian">◉ ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-gri">0</span><span class="c-ver">▮▮▮▮▯</span></div><figcaption>Claude trabajando y nada que te espere.</figcaption></figure>
<figure><div class="i i-pil" style="border-color:#f5b041;box-shadow:0 0 8px rgba(245,176,65,.5)"><span class="c-amb">▲ ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">2 ▲</span><span class="c-ver">▮▮▮▯▯</span></div><figcaption>Algo te espera hace más de diez minutos.</figcaption></figure>
<figure><div class="i i-pil i-brillo"><span class="c-ver">✓ ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-gri">0</span><span class="c-ver">▮▮▮▯▯</span></div><figcaption>Claude ha acabado: un brillo verde durante unos segundos.</figcaption></figure>
<figure><div class="i i-pil i-apag"><span>○ SF</span><span>SIN PROYECTOS ACTIVOS</span></div><figcaption>Ningún proyecto con Claude en marcha.</figcaption></figure>
<figure><div class="i i-pil"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-gri">0</span><span class="c-gri">5H ?</span></div><figcaption>Sin datos de la suscripción: la energía dice «?», y al pasar el ratón, por qué.</figcaption></figure>
</div>

## Los avisos | Crecen sin robar el foco y vuelven solos | Avisos {#avisos}

**Un aviso es la píldora que crece hacia abajo con un muelle** hasta una franja de 440 × 86 px: arriba sigue la píldora y debajo, lo que llega, con su acción. Vuelve sola a los 6 segundos; con el ratón encima, se queda. Si llegan varios, salen uno tras otro. Nunca toma el foco ni suena: lo coges cuando quieres, y lo que no cojas sigue en la bandeja.

::: columnas

<figure class="maqueta vertical" role="img" aria-label="El mismo escritorio con la isla crecida en un aviso de 440 × 86 px: Atlas, pregunta de Claude, con Contestar; debajo, el aviso a tamaño real" style="margin:0">
<div class="mq-pant" aria-hidden="true"><div class="mq-esc">
<div class="mq-ven"><div class="mq-vent">Atlas · Informes</div><div class="mq-lat"></div><div class="mq-lin"></div><div class="mq-lin corta"></div><div class="mq-lin"></div><div class="mq-lin corta"></div></div>
<div class="mq-pos"><div class="i i-avi" style="border-color:#f5b041;box-shadow:0 0 8px rgba(245,176,65,.5)"><div class="i-fil1"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">3 ▲</span><span class="c-ver">▮▮▮▯▯</span></div><div class="i-fil2"><span><span class="c-amb">▌</span>ATLAS · PREGUNTA DE CLAUDE</span><span class="i-bot c-amb">CONTESTAR</span></div></div></div>
<div class="mq-barra"></div>
</div></div>
<p class="mq-rot">Ampliación, a tamaño real (440 × 86 px):</p>
<div class="mq-amp" aria-hidden="true" style="width:min(440px,100%)"><div style="--u:calc(100cqw / 440)"><div class="i i-avi" style="border-color:#f5b041;box-shadow:0 0 8px rgba(245,176,65,.5)"><div class="i-fil1"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">3 ▲</span><span class="c-ver">▮▮▮▯▯</span></div><div class="i-fil2"><span><span class="c-amb">▌</span>ATLAS · PREGUNTA DE CLAUDE</span><span class="i-bot c-amb">CONTESTAR</span></div></div></div></div>
<figcaption>Un aviso de pregunta: el borde, en el color de lo que avisa; el botón hace la acción y pulsar el resto abre la isla en lo que avisa.</figcaption>
</figure>
|||
| Llega | Color | Botón | Pulsar el aviso |
| --- | --- | --- | --- |
| Pregunta de Claude | Ámbar | Contestar | Bandeja, con el campo listo |
| Claude acabó su turno y te espera | Ámbar | Ir | Activa el proyecto |
| Tarea lista para probar | Verde | Ver en el panel | Panel, en esa tarea |
| Cambio resuelto | Verde | Ver | Bandeja, en ese cambio |
| Acción del panel hecha | Verde | — | Panel, en esa tarea |
| No entregado o acción fallida | Rojo | Reintentar | Bandeja o panel, en su línea |

Si lo que avisa es de la tarea en la que estás en ese proyecto, el aviso la nombra: «ATLAS · 12 · LISTA PARA PROBAR».

:::

## La isla abierta: el monitor | El pulso y los proyectos activos | Monitor {#monitor}

**Abierta, la isla crece hacia abajo hasta 960 × 520 px y empieza siempre por el monitor.** La píldora pasa a ser su cabecera; a la izquierda, la navegación (Monitor, Panel y Bandeja); a la derecha, el contenido. Al abrirse toma el foco, porque lo has pedido; `Esc` o un clic fuera la devuelven a la píldora.

<figure class="maqueta" role="img" aria-label="Escritorio de 1920 × 1080 a escala con la isla abierta en el monitor; debajo, la isla abierta ampliada: el pulso con siete cifras y tres proyectos activos, Atlas el actual" style="margin:1.2em 0">
<div class="mq-pant" aria-hidden="true" style="max-width:620px;margin:0 auto"><div class="mq-esc">
<div class="mq-ven"><div class="mq-vent">Atlas · Informes</div><div class="mq-lat"></div><div class="mq-lin"></div><div class="mq-lin corta"></div><div class="mq-lin"></div><div class="mq-lin corta"></div></div>
<div class="mq-pos"><div class="i i-ab"><div class="i-cab"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">2 ▲</span><span class="c-ver">5H ▮▮▮▯▯</span></div><div class="i-cuerpo"><div class="i-nav"><div class="act">▸ MONITOR</div><div>PANEL</div><div>BANDEJA <span class="c-amb">2</span></div></div><div class="i-cont"><div class="i-rot">PULSO</div><div class="i-pulso"><div class="i-cifra"><span>5 HORAS · 62 %</span><b class="i-bar c-ver">▮▮▮▮▮▮▯▯▯▯</b><small>reinicia en 2 h 10 min</small></div><div class="i-cifra"><span>7 DÍAS · 31 %</span><b class="i-bar c-ver">▮▮▮▯▯▯▯▯▯▯</b><small>reinicia en 4 días</small></div><div class="i-cifra"><span>PROYECTOS</span><b class="">3</b></div><div class="i-cifra"><span>TAREAS</span><b class="">5</b></div><div class="i-cifra"><span>SUBAGENTES</span><b class="">2</b></div><div class="i-cifra alerta"><span>TE ESPERA</span><b class="c-amb">2</b><small>12 min</small></div><div class="i-cifra"><span>CAMBIOS</span><b class="">1</b></div></div><div class="i-rot">PROYECTOS ACTIVOS</div><div class="i-fila act"><span class="c-cian">▸●</span><span class="c-cian"><b>ATLAS</b><span class="i-etq">ACTUAL</span></span><span>12 · Exportar informes</span><span class="c-ver">◉ TRABAJANDO</span><span class="c-gri">2 TAREAS · 1 SUBAG. ⋯</span></div><div class="i-fila"><span class="c-viol">●</span><b class="c-viol">BRÚJULA</b><span>27 · Recordar contraseña</span><span class="c-ver">◉ TRABAJANDO</span><span class="c-gri">2 TAREAS · 1 SUBAG. ⋯</span></div><div class="i-fila"><span class="c-azul">●</span><b class="c-azul">FARO</b><span class="c-gri">sin foco</span><span class="c-amb">▲ TE ESPERA · 12 MIN</span><span class="c-gri">1 PARA PROBAR ⋯</span></div><div class="i-pie">CLIC O INTRO: ACTIVAR · ↑↓: ELEGIR · ⋯: SU PANEL · ESC: CERRAR</div></div></div></div></div>
<div class="mq-barra"></div>
</div></div>
<p class="mq-rot">Ampliación, a tamaño real (960 × 520 px) si la columna lo permite:</p>
<div class="mq-amp" aria-hidden="true" style="width:min(960px,100%)"><div style="--u:calc(100cqw / 960)">
<div class="i i-ab"><div class="i-cab"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">2 ▲</span><span class="c-ver">5H ▮▮▮▯▯</span></div><div class="i-cuerpo"><div class="i-nav"><div class="act">▸ MONITOR</div><div>PANEL</div><div>BANDEJA <span class="c-amb">2</span></div></div><div class="i-cont"><div class="i-rot">PULSO</div><div class="i-pulso"><div class="i-cifra"><span>5 HORAS · 62 %</span><b class="i-bar c-ver">▮▮▮▮▮▮▯▯▯▯</b><small>reinicia en 2 h 10 min</small></div><div class="i-cifra"><span>7 DÍAS · 31 %</span><b class="i-bar c-ver">▮▮▮▯▯▯▯▯▯▯</b><small>reinicia en 4 días</small></div><div class="i-cifra"><span>PROYECTOS</span><b class="">3</b></div><div class="i-cifra"><span>TAREAS</span><b class="">5</b></div><div class="i-cifra"><span>SUBAGENTES</span><b class="">2</b></div><div class="i-cifra alerta"><span>TE ESPERA</span><b class="c-amb">2</b><small>12 min</small></div><div class="i-cifra"><span>CAMBIOS</span><b class="">1</b></div></div><div class="i-rot">PROYECTOS ACTIVOS</div><div class="i-fila act"><span class="c-cian">▸●</span><span class="c-cian"><b>ATLAS</b><span class="i-etq">ACTUAL</span></span><span>12 · Exportar informes</span><span class="c-ver">◉ TRABAJANDO</span><span class="c-gri">2 TAREAS · 1 SUBAG. ⋯</span></div><div class="i-fila"><span class="c-viol">●</span><b class="c-viol">BRÚJULA</b><span>27 · Recordar contraseña</span><span class="c-ver">◉ TRABAJANDO</span><span class="c-gri">2 TAREAS · 1 SUBAG. ⋯</span></div><div class="i-fila"><span class="c-azul">●</span><b class="c-azul">FARO</b><span class="c-gri">sin foco</span><span class="c-amb">▲ TE ESPERA · 12 MIN</span><span class="c-gri">1 PARA PROBAR ⋯</span></div><div class="i-pie">CLIC O INTRO: ACTIVAR · ↑↓: ELEGIR · ⋯: SU PANEL · ESC: CERRAR</div></div></div></div>
</div></div>
<figcaption>El monitor: el pulso arriba y una línea por proyecto activo. Atlas es el actual; Faro te espera desde hace 12 minutos.</figcaption>
</figure>

### El pulso {: #pulso}

**Siete cifras en una fila, sin listas: lo que mide el conjunto.** Energía de 5 horas y de 7 días (con cuánto falta para reiniciarse), proyectos activos, tareas en curso, subagentes trabajando, lo que te espera y cambios sin resolver. Una cifra se pone en ámbar solo cuando pide atención: algo te espera desde hace más de diez minutos o la suscripción pasa del 80 %. Un clic en una cifra lleva a su sitio: «Te espera» y «Cambios», a la bandeja; «Tareas» y «Subagentes», al panel; las de energía dicen, si faltan datos, por qué.

### Las líneas de los proyectos {: #lineas}

**Una línea por proyecto con Claude en marcha**, el actual el primero y marcado: su punto y su nombre en su color, su foco (la tarea en la que estás en él, con número y título corto, o «sin foco»), su turno (trabajando, o te espera desde hace cuánto) y sus cifras. Un clic, o `Intro` con la línea elegida, la **activa**. El botón «⋯» de la línea lleva a su panel.

### Activar un proyecto {: #activar}

**Activar es decir «ahora voy a este».** El proyecto pasa a ser el actual: la píldora lleva su nombre y su color, su línea sube la primera, el panel se abre en él y sus avisos se destacan. Lo que no está claro es si además trae su terminal al frente, porque mover ventanas de otro programa no siempre lo permite Windows y puede sorprender.

::: preguntas 1 plegables

### 1 · Qué hace activar un proyecto {recomendada=A} {: #p1}

En el monitor, un clic en la línea de un proyecto lo activa. Puede cambiar solo lo que enseña la isla o, además, llevarte a su terminal de Claude Code. Hoy, para ir a un proyecto, buscas su terminal en la barra de tareas.

Opción A
:   Lo hace el actual en la isla, trae su terminal al frente y la isla vuelve a la píldora. Si la terminal no se puede traer, lo dice.

Opción B
:   Solo lo hace el actual en la isla, sin tocar ventanas; la isla sigue abierta.

Opción C
:   Solo trae su terminal al frente, como un selector de ventanas; la isla no cambia de proyecto actual.

Recomendación
:   **A.** Al elegir un proyecto en un monitor se espera ir a él; B te deja buscando la terminal y C no aprovecha que la isla sepa cuál es el actual.

:::

## El panel de la SF | Las tareas de cada proyecto, con sus acciones | Panel {#panel}

**El panel de la isla es el mismo panel de la SF, para todos los proyectos activos.** Arriba, una pestaña por proyecto en su color, el actual el primero. Debajo, sus tareas por grupos, como en el panel de Claude Code: «En curso», «Pendientes» y «En observación», cada tarea con su número, su título, su paso o su estado y sus botones. Los nombres de los grupos y de los botones son los del panel, para que no haya que aprender dos.

<figure class="maqueta" role="img" aria-label="Escritorio de 1920 × 1080 a escala con la isla abierta en el panel; debajo, ampliada: pestañas de Atlas, Brújula y Faro, y las tareas de Brújula por grupos con sus botones" style="margin:1.2em 0">
<div class="mq-pant" aria-hidden="true" style="max-width:620px;margin:0 auto"><div class="mq-esc">
<div class="mq-ven"><div class="mq-vent">Atlas · Informes</div><div class="mq-lat"></div><div class="mq-lin"></div><div class="mq-lin corta"></div><div class="mq-lin"></div><div class="mq-lin corta"></div></div>
<div class="mq-pos"><div class="i i-ab"><div class="i-cab"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">2 ▲</span><span class="c-ver">5H ▮▮▮▯▯</span></div><div class="i-cuerpo"><div class="i-nav"><div>MONITOR</div><div class="act">▸ PANEL</div><div>BANDEJA <span class="c-amb">2</span></div></div><div class="i-cont"><div><span class="i-tab"><span class="c-cian">●</span> ATLAS</span><span class="i-tab act"><span class="c-viol">●</span> BRÚJULA</span><span class="i-tab"><span class="c-azul">●</span> FARO</span></div><div class="i-rot">EN CURSO · 2</div><div><div class="i-tarea"><span class="c-gri">27</span><span>Recordar contraseña</span><span class="c-gri">PASO 2 DE 4 · 1 SUBAGENTE</span><span class="acc"><span class="i-bot c-cian">ACTIVAR RAMA</span></span></div><div class="i-tarea"><span class="c-gri">29</span><span>Exportar a hoja de cálculo</span><span class="c-ver">✓ LISTA PARA PROBAR</span><span class="acc"><span class="i-bot c-cian">ACTIVAR RAMA</span><span class="i-bot c-ver">CERRAR</span></span></div></div><div class="i-rot">PENDIENTES · 2</div><div><div class="i-tarea"><span class="c-gri">31</span><span>Avisos por correo</span><span class="c-amb">◌ ENVIADO A SU SESIÓN</span><span class="acc"></span></div><div class="i-tarea"><span class="c-gri">33</span><span>Icono del menú lateral</span><span class="c-gri">—</span><span class="acc"><span class="i-bot c-cian">PONER EN CURSO</span></span></div></div><div class="i-rot">EN OBSERVACIÓN · 1</div><div><div class="i-tarea"><span class="c-gri">22</span><span>Copias de cada noche</span><span class="c-gri">DESDE HACE 3 DÍAS</span><span class="acc"><span class="i-bot c-ver">CERRAR</span></span></div></div><div class="i-pie">CTRL+1 MONITOR · CTRL+2 PANEL · CTRL+3 BANDEJA · ESC: CERRAR</div></div></div></div></div>
<div class="mq-barra"></div>
</div></div>
<p class="mq-rot">Ampliación, a tamaño real (960 × 520 px) si la columna lo permite:</p>
<div class="mq-amp" aria-hidden="true" style="width:min(960px,100%)"><div style="--u:calc(100cqw / 960)">
<div class="i i-ab"><div class="i-cab"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">2 ▲</span><span class="c-ver">5H ▮▮▮▯▯</span></div><div class="i-cuerpo"><div class="i-nav"><div>MONITOR</div><div class="act">▸ PANEL</div><div>BANDEJA <span class="c-amb">2</span></div></div><div class="i-cont"><div><span class="i-tab"><span class="c-cian">●</span> ATLAS</span><span class="i-tab act"><span class="c-viol">●</span> BRÚJULA</span><span class="i-tab"><span class="c-azul">●</span> FARO</span></div><div class="i-rot">EN CURSO · 2</div><div><div class="i-tarea"><span class="c-gri">27</span><span>Recordar contraseña</span><span class="c-gri">PASO 2 DE 4 · 1 SUBAGENTE</span><span class="acc"><span class="i-bot c-cian">ACTIVAR RAMA</span></span></div><div class="i-tarea"><span class="c-gri">29</span><span>Exportar a hoja de cálculo</span><span class="c-ver">✓ LISTA PARA PROBAR</span><span class="acc"><span class="i-bot c-cian">ACTIVAR RAMA</span><span class="i-bot c-ver">CERRAR</span></span></div></div><div class="i-rot">PENDIENTES · 2</div><div><div class="i-tarea"><span class="c-gri">31</span><span>Avisos por correo</span><span class="c-amb">◌ ENVIADO A SU SESIÓN</span><span class="acc"></span></div><div class="i-tarea"><span class="c-gri">33</span><span>Icono del menú lateral</span><span class="c-gri">—</span><span class="acc"><span class="i-bot c-cian">PONER EN CURSO</span></span></div></div><div class="i-rot">EN OBSERVACIÓN · 1</div><div><div class="i-tarea"><span class="c-gri">22</span><span>Copias de cada noche</span><span class="c-gri">DESDE HACE 3 DÍAS</span><span class="acc"><span class="i-bot c-ver">CERRAR</span></span></div></div><div class="i-pie">CTRL+1 MONITOR · CTRL+2 PANEL · CTRL+3 BANDEJA · ESC: CERRAR</div></div></div></div>
</div></div>
<figcaption>El panel en Brújula: la tarea 31 acaba de enviarse a su sesión para ponerla en curso.</figcaption>
</figure>

**Cada acción se hace con un clic y se ve en su fila.** Mientras se hace, la fila dice «Enviado a su sesión»; al acabar, la tarea cambia de grupo y llega un aviso verde. Si la tarea había cambiado entretanto, no se hace nada y la fila lo dice. Lo que necesita a Claude (por ejemplo, poner en curso) se sigue también en la bandeja, en «En marcha».

::: preguntas 1 plegables

### 2 · Qué acciones del panel lleva la isla {recomendada=B} {: #p2}

El panel de la SF tiene botones para avanzar las tareas (poner en curso, activar la rama para probar, cerrar, pasar a observación) y otros que borran o reescriben (descartar, eliminar, revertir, redescribir, separar pasos), algunos con un segundo clic de confirmación. La isla puede llevarlos todos o solo los de avanzar.

Opción A
:   Todos los del panel, con sus mismas confirmaciones.

Opción B
:   Solo los de avanzar: poner en curso, activar rama, cerrar y a observación. Los que borran o reescriben se quedan en el panel de Claude Code.

Recomendación
:   **B.** En una ventana pequeña siempre a mano, un clic de más no debe poder borrar nada; lo que se usa a diario cabe en cuatro botones.

:::

## La bandeja | Lo que te espera y lo que está en marcha | Bandeja {#bandeja}

**La bandeja junta todo lo que va y viene entre tú y Claude.** Arriba, **«Te espera»**: preguntas de Claude, tareas listas para probar y cambios resueltos que falta confirmar, lo más antiguo primero. Debajo, **«En marcha»**: lo que has enviado y Claude aún no ha resuelto, con su estado (enviado, en curso). Cada cosa se contesta o se confirma en su línea: «Contestar» abre el campo debajo; «Confirmar» la quita; «Reabrir» la devuelve a Claude.

<figure class="maqueta" role="img" aria-label="Escritorio de 1920 × 1080 a escala con la isla abierta en la bandeja; debajo, ampliada: tres cosas que te esperan, una con el campo de respuesta abierto, y una en marcha" style="margin:1.2em 0">
<div class="mq-pant" aria-hidden="true" style="max-width:620px;margin:0 auto"><div class="mq-esc">
<div class="mq-ven"><div class="mq-vent">Atlas · Informes</div><div class="mq-lat"></div><div class="mq-lin"></div><div class="mq-lin corta"></div><div class="mq-lin"></div><div class="mq-lin corta"></div></div>
<div class="mq-pos"><div class="i i-ab"><div class="i-cab"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">3 ▲</span><span class="c-ver">5H ▮▮▮▯▯</span></div><div class="i-cuerpo"><div class="i-nav"><div>MONITOR</div><div>PANEL</div><div class="act">▸ BANDEJA <span class="c-amb">3</span></div></div><div class="i-cont"><div class="i-rot">TE ESPERA · 3</div><div class="i-ban" style="border-color:#f5b041"><span class="c-amb">▲</span><span><b class="c-cian">ATLAS</b> · PREGUNTA · 2 MIN · «¿Exporto también los informes archivados?»</span><span><span class="i-bot c-amb">CONTESTAR</span></span><div class="i-campo"><span class="t">Sí, pero en una hoja aparte▌</span><span class="i-bot c-cian">ENVIAR · CTRL+INTRO</span></div></div><div class="i-ban"><span class="c-ver">✓</span><span><b class="c-azul">FARO</b> · 21 · Filtro por fechas · LISTA PARA PROBAR</span><span><span class="i-bot c-ver">VER EN EL PANEL</span></span></div><div class="i-ban"><span class="c-ver">✓</span><span><b class="c-cian">ATLAS</b> · «el botón de exportar, más pequeño» · RESUELTO</span><span><span class="i-bot c-cian">VER</span><span class="i-bot c-ver">CONFIRMAR</span><span class="i-bot c-gri">REABRIR</span></span></div><div class="i-rot">EN MARCHA · 1</div><div class="i-ban"><span class="c-gri">◌</span><span><b class="c-viol">BRÚJULA</b> · «cambia el texto del aviso de bienvenida» · EN CURSO</span><span></span></div><div class="i-pie">↑↓: ELEGIR · INTRO: CONTESTAR O VER · CTRL+INTRO: ENVIAR · ESC: CERRAR</div></div></div></div></div>
<div class="mq-barra"></div>
</div></div>
<p class="mq-rot">Ampliación, a tamaño real (960 × 520 px) si la columna lo permite:</p>
<div class="mq-amp" aria-hidden="true" style="width:min(960px,100%)"><div style="--u:calc(100cqw / 960)">
<div class="i i-ab"><div class="i-cab"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">3 ▲</span><span class="c-ver">5H ▮▮▮▯▯</span></div><div class="i-cuerpo"><div class="i-nav"><div>MONITOR</div><div>PANEL</div><div class="act">▸ BANDEJA <span class="c-amb">3</span></div></div><div class="i-cont"><div class="i-rot">TE ESPERA · 3</div><div class="i-ban" style="border-color:#f5b041"><span class="c-amb">▲</span><span><b class="c-cian">ATLAS</b> · PREGUNTA · 2 MIN · «¿Exporto también los informes archivados?»</span><span><span class="i-bot c-amb">CONTESTAR</span></span><div class="i-campo"><span class="t">Sí, pero en una hoja aparte▌</span><span class="i-bot c-cian">ENVIAR · CTRL+INTRO</span></div></div><div class="i-ban"><span class="c-ver">✓</span><span><b class="c-azul">FARO</b> · 21 · Filtro por fechas · LISTA PARA PROBAR</span><span><span class="i-bot c-ver">VER EN EL PANEL</span></span></div><div class="i-ban"><span class="c-ver">✓</span><span><b class="c-cian">ATLAS</b> · «el botón de exportar, más pequeño» · RESUELTO</span><span><span class="i-bot c-cian">VER</span><span class="i-bot c-ver">CONFIRMAR</span><span class="i-bot c-gri">REABRIR</span></span></div><div class="i-rot">EN MARCHA · 1</div><div class="i-ban"><span class="c-gri">◌</span><span><b class="c-viol">BRÚJULA</b> · «cambia el texto del aviso de bienvenida» · EN CURSO</span><span></span></div><div class="i-pie">↑↓: ELEGIR · INTRO: CONTESTAR O VER · CTRL+INTRO: ENVIAR · ESC: CERRAR</div></div></div></div>
</div></div>
<figcaption>La bandeja, con la pregunta de Atlas abierta para contestar.</figcaption>
</figure>

::: preguntas 1 plegables

### 3 · Si la bandeja junta lo que te espera y lo que está en marcha {recomendada=A} {: #p3}

El planteamiento de la isla separaba dos vistas: «Bandeja», con lo que llega de Claude, y «Cambios», con lo que has pedido y aún no está resuelto o confirmado. Con las dos, la isla abierta tendría cuatro secciones; con una, tres.

Opción A
:   Una sola sección, «Bandeja», con «Te espera» arriba y «En marcha» debajo.

Opción B
:   Dos secciones, «Bandeja» y «Cambios», como en el planteamiento.

Recomendación
:   **A.** Todo lo que va y viene se mira en un sitio, y lo que te espera queda siempre arriba; la isla abierta se queda en tres secciones.

:::

## Los estados | Qué ves en cada caso | Estados {#estados}

**Cada pantalla tiene sus estados, y ninguno se dice solo con color**: llevan su icono o su palabra. «Sin permiso» no aplica: la isla es de quien usa el equipo y no tiene cuentas.

| Pantalla | Ideal | Vacío | Cargando | Parcial | Error |
| --- | --- | --- | --- | --- | --- |
| Píldora | Proyecto actual, puntos, lo que espera y energía | «SIN PROYECTOS ACTIVOS», en gris | Al arrancar, «SF» con el led parpadeando | Sin datos de la suscripción: «5H ?» | Un proyecto que deja de responder pierde su punto |
| Aviso | Lo que llega y su botón | No aplica: solo sale con algo | No aplica | No aplica | Rojo, con «Reintentar» |
| Monitor | Pulso y una línea por proyecto | «No hay proyectos con Claude en marcha» | Las cifras con «…» hasta tener datos | Una cifra sin dato dice «—» y, al pasar el ratón, por qué | La línea del proyecto que no responde, en gris, con «sin respuesta» |
| Panel | Tareas por grupos con sus botones | «Sin tareas en este proyecto» | «Leyendo las tareas…» | Un grupo vacío no sale | La fila dice qué falló; la tarea no cambia |
| Bandeja | «Te espera» y «En marcha» | «Nada te espera» | No aplica: se llena al llegar | No aplica | «No entregado», con «Reintentar» |

Además, los estados propios de Claude en cada proyecto, que se ven en el led de la píldora y en su línea del monitor:

::: tarjetas 3

### Trabajando {color=turquesa icono=codigo}

Led lleno en el color del proyecto; en el monitor, «trabajando». No avisa.

### Te espera {color=aviso icono=aviso}

Led ▲ ámbar; en el monitor, «te espera · 12 min». Un aviso al empezar a esperar.

### Ha acabado {color=correcto icono=check}

Un brillo verde en la píldora durante unos segundos y una lluvia breve de chispas; nada con «reducir movimiento».

:::

## Gestos y atajo global | Con el ratón o sin tocarlo | Gestos {#gestos}

**Cerrada, la isla no recibe teclas; abierta, se maneja entera con el teclado.** El atajo global es la única tecla que funciona con el foco en otra ventana.

| Gesto | Dónde | Qué hace |
| --- | --- | --- |
| Clic | Píldora | Abre la isla en el monitor |
| Pasar el ratón | Píldora | Se ensancha unos píxeles; sobre un punto, su proyecto y su turno; sobre la energía, el porcentaje |
| Pasar el ratón | Aviso | Se queda mientras el ratón esté encima |
| Clic | Aviso | El botón hace su acción; el resto abre la isla en lo que avisa |
| Clic derecho | Píldora | Menú: «Cambiar el atajo…» y «Salir de la isla» |
| `Ctrl+Alt+Espacio` | En cualquier ventana | Abre la isla ([pregunta 4](#p4)); con la isla abierta, la cierra |
| `Ctrl+1`, `Ctrl+2`, `Ctrl+3` | Isla abierta | Monitor, Panel y Bandeja |
| `↑` `↓` y `Intro` | Listas | Eligen una línea y hacen su acción principal |
| `Tab` | Isla abierta | Recorre los botones en orden de lectura |
| `Ctrl+Intro` | Campo de respuesta | Envía |
| `Esc` o clic fuera | Isla abierta | Vuelve a la píldora; con texto sin enviar, el primer `Esc` sale del campo y lo escrito queda como borrador |

**El atajo se cambia desde el menú de la píldora.** «Cambiar el atajo…» abre la isla en una línea que dice «Pulsa la nueva combinación»; `Esc` lo deja como estaba. Si otro programa ya la usa, lo dice y no la guarda.

::: preguntas 1 plegables

### 4 · Adónde lleva el atajo global {recomendada=A} {: #p4}

El atajo abre la isla desde cualquier ventana, con el foco listo para escribir. Escribir, en esta versión, es contestar lo que te espera; activar un proyecto se hace eligiendo su línea en el monitor.

Opción A
:   A la bandeja, con el campo de lo más antiguo que te espera listo para contestar; si nada te espera, al monitor con el proyecto actual elegido.

Opción B
:   Siempre al monitor, con el proyecto actual elegido, como el clic.

Recomendación
:   **A.** Lleva a lo que suele hacer falta al pulsarlo, contestar, y cumple lo de abrir con el foco listo para escribir; sin nada pendiente, se comporta como el clic.

:::

## Textos y accesibilidad | Corto, en tu idioma, y sin depender del color | Textos {#textos}

**Los textos son cortos y dicen qué pasa, no cómo funciona por dentro.** En la isla, los rótulos van en versalitas monoespaciadas, como un HUD; los mensajes, en frases.

| Sí | No |
| --- | --- |
| «No he podido traer la terminal de Faro: está en la barra de tareas» | «Error al enfocar la ventana» |
| «La tarea 31 ya no está pendiente» | «Conflicto de estado en la cola» |
| «Enviado a su sesión» | «Petición encolada» |
| «Nada te espera» | «Bandeja vacía (0 elementos)» |
| «Sin datos de la suscripción: Claude aún no ha contestado en esta sesión» | «rate_limits no disponible» |

**Accesibilidad.** Contraste de 4,5:1 en todo el texto y foco visible en todo lo que se pulsa, con controles de 24 px o más. Lo que llega no roba el foco y se anuncia al lector de pantalla. Con «reducir movimiento», ni muelle, ni brillo animado, ni chispas. La letra sigue el escalado de Windows, y la isla crece con ella.

## Criterios de aceptación | Cómo se sabe que está bien | Criterios {#criterios}

**Un criterio por recorrido y por cada estado que lo merece.** Alimentan las pruebas de la tarea que construya la isla.

| Criterio | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| La píldora no roba el foco | Lía escribe en su editor | Llega un aviso | El cursor sigue en el editor y el aviso vuelve solo a los 6 s |
| El aviso espera al ratón | Un aviso a la vista | Lía pone el ratón encima | Se queda hasta que lo quita |
| Abrir es ver el monitor | La isla en reposo | Lía la pulsa | Se abre en el monitor, con el pulso y una línea por proyecto activo |
| Activar lleva al proyecto | Faro en el monitor | Lía pulsa su línea | Faro es el actual y su terminal viene al frente ([pregunta 1](#p1)) |
| Contestar desde el aviso | Una pregunta de Atlas en un aviso | Lía pulsa «Contestar», escribe y pulsa `Ctrl+Intro` | La pregunta pasa a «En marcha · enviado» |
| Lo no entregado no se pierde | Una respuesta que no llega | Falla la entrega | La línea dice «No entregado», con «Reintentar», y conserva el texto |
| La acción se ve en su fila | Una tarea pendiente en el panel | Lía pulsa «Poner en curso» | La fila dice «Enviado a su sesión» y la tarea sube a «En curso» |
| La acción no pisa cambios | La tarea cambió entretanto | Lía pulsa su botón | No se hace nada y la fila lo dice |
| Sin proyectos | Ningún proyecto con Claude en marcha | Se mira la isla | La píldora dice «SIN PROYECTOS ACTIVOS» en gris |
| El atajo funciona desde fuera | El foco en otra ventana | Lía pulsa `Ctrl+Alt+Espacio` | La isla se abre donde dice el atajo ([pregunta 4](#p4)) |
| Esc no pierde lo escrito | Texto sin enviar en un campo | Lía pulsa `Esc` dos veces | La isla vuelve a la píldora y el texto sigue como borrador |

## Decidido | Lo que ya fija esta interfaz | Decidido {#decidido}

| Nº | Decisión | Qué fija aquí |
| --- | --- | --- |
| 516 | La isla dinámica del kit de comentarios en caliente es una aplicación de escritorio | Una ventana propia, fuera de las páginas |
| 518 | La isla de escritorio es el canal entre el propietario y Claude, y el monitor de los cambios | La bandeja y el pulso |
| 520 | La isla muestra los proyectos con Claude en marcha y la suscripción, con estética gamer, arriba en el centro | La píldora, el monitor y la energía |
| 522 | La isla de la SF lleva una estética de HUD táctico contenido | El aspecto, el brillo y las chispas |
| 523 | La isla saca el uso de la suscripción de un envoltorio de la línea de estado | El «?» y el porqué si faltan datos |
| 524 | La isla arranca siempre al iniciar Windows | El estado «sin proyectos activos» |
| 525 | La isla vive en la pantalla donde está el ratón o la ventana activa | Arriba en el centro de la pantalla en que trabajas |
| 526 | La isla es el frontal de la cola y del panel, y convive con el panel | El panel de la isla |
| 527 | La isla tiene un atajo de teclado global configurable | El atajo y su cambio desde el menú |

## Tareas | Las que salen de este informe | Tareas {#tareas}

| Tarea | Tipo | Qué hace |
| --- | --- | --- |
| Remitir a este diseño desde «La isla dinámica de la SF» | documentar | Que su apartado de la interfaz enlace a este informe, si su propia vuelta no lo hace ya. |
| Las maquetas, en las comprobaciones de la isla | diseñar | Añadir a «Comprobaciones para construir la isla» un paso: el prototipo de la ventana usa estas maquetas y mide la píldora, el aviso y la isla abierta a escala 100 % en 1920 × 1080. |

<style>
.mq-pant{container-type:inline-size;border:4px solid #2a2f35;border-radius:8px;overflow:hidden}
.mq-esc{--u:calc(100cqw / 1920);position:relative;aspect-ratio:16/9;overflow:hidden;background:linear-gradient(160deg,#1c2b3a,#0e1720)}
.mq-ven{position:absolute;left:calc(var(--u)*260);top:calc(var(--u)*90);width:calc(var(--u)*1400);height:calc(var(--u)*860);background:#eef1f4;border-radius:calc(var(--u)*8);overflow:hidden;box-shadow:0 calc(var(--u)*8) calc(var(--u)*30) rgba(0,0,0,.5)}
.mq-vent{height:calc(var(--u)*32);background:#d9dee3;color:#33414b;font-family:system-ui,sans-serif;font-size:calc(var(--u)*13);display:flex;align-items:center;padding:0 calc(var(--u)*12)}
.mq-lat{position:absolute;left:0;top:calc(var(--u)*32);bottom:0;width:calc(var(--u)*280);background:#dde3e8}
.mq-lin{height:calc(var(--u)*18);margin:calc(var(--u)*28) calc(var(--u)*60) 0 calc(var(--u)*340);background:#d3d9df;border-radius:calc(var(--u)*4)}
.mq-lin.corta{margin-right:calc(var(--u)*600)}
.mq-barra{position:absolute;left:0;right:0;bottom:0;height:calc(var(--u)*48);background:#202020}
.mq-pos{position:absolute;top:calc(var(--u)*6);left:50%;transform:translateX(-50%)}
.mq-amp{container-type:inline-size;margin:.6em auto 0;max-width:100%}
.mq-rot{margin:.6em 0 .2em;font-size:.85em;color:var(--texto-suave)}
.i{box-sizing:border-box;background:#05080b;color:#e6edf3;font-family:ui-monospace,Consolas,monospace;font-size:calc(var(--u)*12);line-height:1.3;border:calc(var(--u)*1) solid #2bd4c8;box-shadow:0 0 calc(var(--u)*8) rgba(43,212,200,.45);overflow:hidden}
.i *{box-sizing:border-box}
.i b{font-weight:700}
.i-pil{width:calc(var(--u)*240);height:calc(var(--u)*36);border-radius:calc(var(--u)*18);padding:0 calc(var(--u)*14);display:flex;align-items:center;justify-content:space-between;white-space:nowrap}
.i-avi{width:calc(var(--u)*440);height:calc(var(--u)*86);border-radius:calc(var(--u)*18);padding:0 calc(var(--u)*14)}
.i-avi .i-fil1{height:calc(var(--u)*34);display:flex;align-items:center;justify-content:space-between}
.i-avi .i-fil2{border-top:calc(var(--u)*1) solid #30404d;padding-top:calc(var(--u)*10);display:flex;justify-content:space-between;align-items:center;gap:calc(var(--u)*8);white-space:nowrap}
.i-ab{width:calc(var(--u)*960);height:calc(var(--u)*520);border-radius:calc(var(--u)*18);display:flex;flex-direction:column}
.i-cab{height:calc(var(--u)*36);flex:none;display:flex;align-items:center;justify-content:space-between;padding:0 calc(var(--u)*18);border-bottom:calc(var(--u)*1) solid #30404d;white-space:nowrap}
.i-cuerpo{flex:1;display:flex;min-height:0}
.i-nav{width:calc(var(--u)*150);flex:none;padding:calc(var(--u)*14) 0;border-right:calc(var(--u)*1) solid #30404d;letter-spacing:calc(var(--u)*1);color:#9fb3c2;font-size:calc(var(--u)*12)}
.i-nav div{padding:calc(var(--u)*7) calc(var(--u)*14);border-left:calc(var(--u)*2) solid transparent}
.i-nav .act{color:#2bd4c8;border-left-color:#2bd4c8;background:rgba(43,212,200,.08)}
.i-cont{flex:1;min-width:0;padding:calc(var(--u)*14) calc(var(--u)*16);display:flex;flex-direction:column;gap:calc(var(--u)*10)}
.i-rot{color:#9fb3c2;letter-spacing:calc(var(--u)*2);font-size:calc(var(--u)*11)}
.i-pulso{display:grid;grid-template-columns:2fr 2fr 1fr 1fr 1fr 1fr 1fr;gap:calc(var(--u)*8)}
.i-cifra{border:calc(var(--u)*1) solid #30404d;padding:calc(var(--u)*7) calc(var(--u)*9);clip-path:polygon(calc(var(--u)*8) 0,100% 0,100% calc(100% - calc(var(--u)*8)),calc(100% - calc(var(--u)*8)) 100%,0 100%,0 calc(var(--u)*8));background:#0b1117;white-space:nowrap}
.i-cifra span{display:block;color:#9fb3c2;font-size:calc(var(--u)*10);letter-spacing:calc(var(--u)*1)}
.i-cifra b.i-bar{font-size:calc(var(--u)*14);letter-spacing:calc(var(--u)*1)}
.i-cifra b{display:block;font-size:calc(var(--u)*19);font-weight:600;margin-top:calc(var(--u)*2)}
.i-cifra small{display:block;color:#9fb3c2;font-size:calc(var(--u)*10)}
.i-cifra.alerta{border-color:#f5b041}
.i-fila{display:grid;grid-template-columns:calc(var(--u)*22) calc(var(--u)*112) 1fr calc(var(--u)*190) calc(var(--u)*170);align-items:center;gap:calc(var(--u)*8);padding:calc(var(--u)*8) calc(var(--u)*10);border:calc(var(--u)*1) solid #30404d;white-space:nowrap;overflow:hidden}
.i-fila.act{border-color:#2bd4c8;background:rgba(43,212,200,.07)}
.i-tarea{display:grid;grid-template-columns:calc(var(--u)*34) 1fr calc(var(--u)*210) calc(var(--u)*230);align-items:center;gap:calc(var(--u)*8);padding:calc(var(--u)*6) calc(var(--u)*10);border-bottom:calc(var(--u)*1) solid #1e2a33;white-space:nowrap}
.i-tarea .acc{text-align:right}
.i-ban{display:grid;grid-template-columns:calc(var(--u)*22) 1fr auto;align-items:center;gap:calc(var(--u)*8);padding:calc(var(--u)*7) calc(var(--u)*10);border:calc(var(--u)*1) solid #30404d;white-space:nowrap}
.i-campo{grid-column:2 / 4;display:flex;gap:calc(var(--u)*8);align-items:center}
.i-campo span.t{flex:1;border:calc(var(--u)*1) solid #2bd4c8;padding:calc(var(--u)*5) calc(var(--u)*8);color:#e6edf3}
.i-bot{display:inline-block;border:calc(var(--u)*1) solid currentColor;padding:calc(var(--u)*2) calc(var(--u)*8);letter-spacing:calc(var(--u)*1);font-size:calc(var(--u)*11);margin-left:calc(var(--u)*6)}
.i-tab{display:inline-block;border:calc(var(--u)*1) solid #30404d;padding:calc(var(--u)*3) calc(var(--u)*12);margin-right:calc(var(--u)*6);letter-spacing:calc(var(--u)*1)}
.i-tab.act{border-color:#2bd4c8;color:#2bd4c8}
.i-etq{display:inline-block;border:calc(var(--u)*1) solid #2bd4c8;color:#2bd4c8;font-size:calc(var(--u)*10);padding:0 calc(var(--u)*5);letter-spacing:calc(var(--u)*1);margin-left:calc(var(--u)*6)}
.i-pie{margin-top:auto;color:#9fb3c2;font-size:calc(var(--u)*11);letter-spacing:calc(var(--u)*1)}
.c-cian{color:#2bd4c8}.c-viol{color:#c297ff}.c-azul{color:#79c0ff}.c-amb{color:#f5b041}.c-ver{color:#7ee787}.c-roj{color:#ff7b72}.c-gri{color:#9fb3c2}
.i-brillo{border-color:#7ee787;box-shadow:0 0 calc(var(--u)*18) rgba(126,231,135,.8)}
.i-apag{border-color:#56636e;box-shadow:none;color:#9fb3c2}
.mq-fila-pil{display:flex;flex-wrap:wrap;gap:14px 18px;margin:.4em 0 1em}
.mq-fila-pil figure{margin:0;width:240px;max-width:100%}
.mq-fila-pil figcaption{font-size:.85em;color:var(--texto-suave);margin-top:.3em}
</style>
