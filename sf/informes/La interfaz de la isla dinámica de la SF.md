---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Una píldora arriba en el centro que crece cuando hace falta; // abierta, cómo va el trabajo y si todo funciona.
subtitulo: La interfaz de la primera versión de la isla dinámica de la SF.
version: Versión 1.4 · 18/12/2026
estado: Decidido · Tarea 553
tarea: 553
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de diseño
pie: Informe de la tarea «Diseñar la interfaz de la isla dinámica de la SF» (553). Parte del informe «La isla dinámica de la SF» (versión 2.3), del informe «SF desktop» (versión 1.6) y de las decisiones sobre la isla y SF desktop. Datos de ejemplo ficticios. Espera la decisión del propietario de la Software Factory.
---
# La interfaz de la isla dinámica de la SF

> **Alcance**
> La isla monitoriza y lanza otras herramientas (578). Solo lo que ves y tocas en la primera versión: la píldora, los avisos, la isla abierta con el monitor, sus estados y los gestos. Lo que la isla hace por dentro está en «La isla dinámica de la SF»; la gestión de las tareas, en «SF desktop». Proyectos, tareas y textos de las maquetas son inventados.

> [!aviso]
> Esta versión recoge las decisiones posteriores a la primera: la isla es una para todo el equipo (538), da el pulso y lanza SF desktop (540), enseña la suscripción (542) y se construye cuando el proxy único tenga su primera versión (539). Cada elemento que monitoriza lleva su semáforo (581). No lleva bandeja (575), canal para comentar y contestar (577) ni atajo de teclado (576); es un sitio donde se mira, no donde se trabaja (578). La gestión de las tareas, antes el panel de la isla, es de SF desktop (540 y 547), y la isla no la lleva.


## Resumen | La isla, de un vistazo | Resumen {#resumen}

**La isla da una visión general del avance del trabajo y de que todo funciona bien, y lanza otras herramientas** (decisión 578): monitoriza, y no es un sitio donde se trabaja. Tiene tres formas, y todas cuelgan de la píldora. En reposo es una píldora de 240 × 36 px arriba en el centro, siempre encima y sin tomar nunca el foco. Cuando algo pide tu atención crece un momento en un aviso y vuelve sola. Un clic la abre hacia abajo, en un panel de 960 × 520 px que es **el monitor**: el pulso en una fila de cifras y una línea por proyecto.

**Cada parte del monitor responde a una de las tres cosas.** El **avance** se ve en las tareas en curso, los subagentes, lo que te espera y el foco de cada proyecto. **Que todo funciona** se ve en las sesiones que responden, en el semáforo de cada elemento que se monitoriza: cada proyecto, sus subagentes y sf_proxy ([Los semáforos](#semaforos)). Y **lanza**: activar un proyecto sin sesión abre una sesión de Claude Code en su carpeta (574 y 579), y un botón abre SF desktop, donde se gestionan las tareas. La estética es un HUD táctico con algo de juego: fondo casi negro, filetes finos con chaflán, cifras monoespaciadas, el color de cada proyecto como un neón fino, la suscripción como barras de energía y un brillo cuando Claude acaba.

**Ni el panel de tareas ni la bandeja ni el canal ni el atajo están en la primera versión.** **No queda ninguna pregunta abierta.** Un proyecto con sesión abierta ya está activo (579): el monitor los muestra como activos o sin sesión, con su botón «Activar» en estos.

![](diagramas/isla-interfaz-estados.diagrama)

## Alcance | Qué lleva la primera versión | Alcance {#alcance}

**El alcance que pidió la tarea de la isla queda así: todos los proyectos y activar uno, sí; el panel, el atajo y la bandeja, no.** La isla es una para todo el equipo (538), así que el monitor ve todos los proyectos. El panel de tareas pasa a SF desktop (540 y 547); el atajo global y la bandeja quedan fuera (576 y 575).

| Se pidió | En la primera versión | Por qué |
| --- | --- | --- |
| Ver todos los proyectos | Sí: una línea por proyecto con sesión (activos) y un grupo «Sin sesión» con los demás, con su botón «Activar» | La isla es la del equipo (538) |
| Activar uno | Sí, solo los que no tienen sesión: abre una en su carpeta; con sesión, ya está activo | Retomar un proyecto sin buscar su carpeta (574, 579) |
| El panel de tareas | No: lo hace SF desktop; la isla lo abre con un clic | La gestión es de SF desktop (540, 547) |
| El atajo global | No: la isla no lleva atajo de teclado | Decisión 576 |
| La bandeja | No: fuera de momento | Decisión 575 |
| Comentar y contestar a Claude desde la isla | No: los comentarios siguen en cada documento | Decisión 577 |
| Ver que todo funciona | Sí: un semáforo por proyecto, por sus subagentes y por sf_proxy ([Los semáforos](#semaforos)) | Es la mitad de lo que la isla es (578 y 581) |
| El uso de la suscripción | Sí, en la píldora y en el pulso | Parte del pulso (542) |

La isla se construye cuando el proxy único tenga su primera versión (539); este informe es solo el diseño.

### Más adelante {: #mas-adelante}

La bandeja (lo que te espera y lo que está en marcha, con «Cambios») queda para más adelante (575).

## Recorridos | Cuatro momentos de un día con varios proyectos | Recorridos {#recorridos}

**Lía**, la protagonista ficticia, trabaja a la vez en tres proyectos con Claude: **Atlas**, **Brújula** y **Faro**. Los cuatro recorridos cubren lo que hace la primera versión; cada uno dice su momento clave y qué ve Lía si algo falla.

::: tarjetas 2 plegables

### Ver cómo va el trabajo {color=turquesa icono=lupa}

1. La píldora está en ámbar: dice «2 ▲».
2. Lía la pulsa y se abre en el monitor.
3. Ve que Faro la espera desde hace 12 minutos y que Atlas y Brújula trabajan.

Momento clave
:   Sabe de un vistazo qué sesión la espera y cuánto, y va a su terminal: Faro ya está activo, porque tiene su sesión abierta (579).

Si falla
:   Si una sesión deja de responder, su línea se pone en gris y dice «sin respuesta».

### Enterarte de que Claude te espera {color=naranja icono=aviso}

1. Mientras Lía escribe en otro sitio, la píldora crece: «ATLAS · TE ESPERA».
2. Pulsa el aviso.

Momento clave
:   La isla se abre en el monitor con la línea de Atlas elegida: ve de cuál se trata y desde cuándo, y va a su terminal.

Si falla
:   Si Claude ya ha seguido, el aviso vuelve solo a los 6 segundos y la píldora lo refleja.

### Retomar un proyecto parado {color=verde icono=carpeta}

1. Lía abre la isla y ve «Sin sesión» con Cometa, un proyecto que hoy no tiene Claude abierto.
2. Pulsa «Activar».

Momento clave
:   Se abre un terminal con Claude Code en la carpeta de Cometa, sin que Lía la busque.

Si falla
:   Si en su sistema no sabe abrir el terminal, la isla da la orden lista para copiar y dice dónde pegarla.

### Moverse con el teclado {color=info icono=codigo}

1. Lía abre la isla con un clic en la píldora.
2. Con las flechas elige un proyecto sin sesión y con `Intro` lo activa.
3. `Esc` la devuelve a la píldora.

Momento clave
:   Activa un proyecto sin sesión sin soltar el teclado, una vez abierta la isla.

Si falla
:   Si el proyecto no se puede activar, la línea lo dice y la isla sigue abierta.

:::

**Pantallas.** Cada una tiene un recorrido que llega a ella:

| Pantalla | Se llega desde | Para qué |
| --- | --- | --- |
| Píldora | Siempre a la vista | Saber de un vistazo cómo va el trabajo y si algo te espera |
| Aviso | Llega algo de Claude | Enterarte sin perder el foco |
| Monitor | Clic en la píldora | Ver el pulso, activar un proyecto sin sesión y abrir SF desktop |

La isla tiene un solo nivel: no abre ventanas encima de sí misma. Lo que hay que confirmar o escribir se hace en su línea. Lo que pide gestionar tareas lo hace SF desktop, en su ventana.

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
:   Cuántas sesiones esperan tu respuesta. En ámbar si alguna lleva más de diez minutos.

Energía
:   Lo que queda de la ventana de 5 horas de la suscripción, en cinco segmentos. Pasar el ratón da el porcentaje y cuánto falta para que se reinicie.

El borde toma el color del proyecto actual, como un neón fino.

:::

**Sus estados se distinguen por la forma y la palabra, no solo por el color.** A tamaño real:

<div class="mq-fila-pil" aria-hidden="true" style="--u:1px">
<figure><div class="i i-pil"><span class="c-cian">◉ ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-gri">0</span><span class="c-ver">▮▮▮▮▯</span></div><figcaption>Claude trabajando y nada que te espere.</figcaption></figure>
<figure><div class="i i-pil" style="border-color:#f5b041;box-shadow:0 0 8px rgba(245,176,65,.5)"><span class="c-amb">▲ ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">2 ▲</span><span class="c-ver">▮▮▮▯▯</span></div><figcaption>Algo te espera hace más de diez minutos.</figcaption></figure>
<figure><div class="i i-pil i-brillo"><span class="c-ver">✓ ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-gri">0</span><span class="c-ver">▮▮▮▯▯</span></div><figcaption>Claude ha acabado: un brillo verde durante unos segundos.</figcaption></figure>
<figure><div class="i i-pil" style="border-color:#ff7b72;box-shadow:0 0 8px rgba(255,123,114,.5)"><span class="c-roj">✕ SF_PROXY</span><span class="c-roj">SIN RESPUESTA</span></div><figcaption>sf_proxy no responde: la píldora, en rojo y con la palabra ([Los semáforos](#semaforos)).</figcaption></figure>
<figure><div class="i i-pil i-apag"><span>○ SF</span><span>SIN PROYECTOS ACTIVOS</span></div><figcaption>Ningún proyecto con Claude en marcha.</figcaption></figure>
<figure><div class="i i-pil"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-gri">0</span><span class="c-gri">5H ?</span></div><figcaption>Sin datos de la suscripción: la energía dice «?», y al pasar el ratón, por qué.</figcaption></figure>
</div>

## Los avisos | Crecen sin robar el foco y vuelven solos | Avisos {#avisos}

**Un aviso es la píldora que crece hacia abajo con un muelle** hasta una franja de 440 × 86 px: arriba sigue la píldora y debajo, lo que llega, con su acción. Vuelve sola a los 6 segundos; con el ratón encima, se queda. Si llegan varios, salen uno tras otro. Nunca toma el foco ni suena: lo coges cuando quieres, y lo que no cojas sigue en «Te espera», en el pulso.

::: columnas

<figure class="maqueta vertical" role="img" aria-label="El mismo escritorio con la isla crecida en un aviso de 440 × 86 px: Atlas te espera; debajo, el aviso a tamaño real" style="margin:0">
<div class="mq-pant" aria-hidden="true"><div class="mq-esc">
<div class="mq-ven"><div class="mq-vent">Atlas · Informes</div><div class="mq-lat"></div><div class="mq-lin"></div><div class="mq-lin corta"></div><div class="mq-lin"></div><div class="mq-lin corta"></div></div>
<div class="mq-pos"><div class="i i-avi" style="border-color:#f5b041;box-shadow:0 0 8px rgba(245,176,65,.5)"><div class="i-fil1"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">3 ▲</span><span class="c-ver">▮▮▮▯▯</span></div><div class="i-fil2"><span><span class="c-amb">▌</span>ATLAS · TE ESPERA</span></div></div></div>
<div class="mq-barra"></div>
</div></div>
<p class="mq-rot">Ampliación, a tamaño real (440 × 86 px):</p>
<div class="mq-amp" aria-hidden="true" style="width:min(440px,100%)"><div style="--u:calc(100cqw / 440)"><div class="i i-avi" style="border-color:#f5b041;box-shadow:0 0 8px rgba(245,176,65,.5)"><div class="i-fil1"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">3 ▲</span><span class="c-ver">▮▮▮▯▯</span></div><div class="i-fil2"><span><span class="c-amb">▌</span>ATLAS · TE ESPERA</span></div></div></div></div>
<figcaption>Un aviso de «te espera»: el borde, en el color de lo que avisa; el botón hace la acción y pulsar el resto abre la isla en el monitor.</figcaption>
</figure>
|||
| Llega | Color | Botón | Pulsar el aviso |
| --- | --- | --- | --- |
| Claude te espera (una pregunta o su turno acabado) | Ámbar | — | Abre el monitor, con su línea elegida |
| Tarea lista para probar | Verde | Abrir SF desktop | Abre SF desktop |
| Acción fallida (abrir una sesión o SF desktop) | Rojo | Reintentar | La misma acción |

Si lo que avisa es de la tarea en la que estás en ese proyecto, el aviso la nombra: «ATLAS · 12 · LISTA PARA PROBAR».

:::

## La isla abierta: el monitor | El pulso y los proyectos activos | Monitor {#monitor}

**Abierta, la isla crece hacia abajo hasta 960 × 520 px y empieza siempre por el monitor.** La píldora pasa a ser su cabecera; a la izquierda, la navegación (Monitor y, abajo, «SF desktop», que lo abre); a la derecha, el contenido. Al abrirse toma el foco, porque lo has pedido; `Esc` o un clic fuera la devuelven a la píldora.

<figure class="maqueta" role="img" aria-label="Escritorio de 1920 × 1080 a escala con la isla abierta en el monitor; debajo, la isla abierta ampliada: el pulso con seis cifras, tres proyectos activos, Atlas el actual, y uno sin sesión" style="margin:1.2em 0">
<div class="mq-pant" aria-hidden="true" style="max-width:620px;margin:0 auto"><div class="mq-esc">
<div class="mq-ven"><div class="mq-vent">Atlas · Informes</div><div class="mq-lat"></div><div class="mq-lin"></div><div class="mq-lin corta"></div><div class="mq-lin"></div><div class="mq-lin corta"></div></div>
<div class="mq-pos"><div class="i i-ab"><div class="i-cab"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">2 ▲</span><span class="c-ver">5H ▮▮▮▯▯</span></div><div class="i-cuerpo"><div class="i-nav"><div class="act">▸ MONITOR</div><div class="c-gri" style="margin-top:calc(var(--u)*14)">SF DESKTOP ↗</div></div><div class="i-cont"><div class="i-rot">PULSO</div><div class="i-pulso"><div class="i-cifra"><span>5 HORAS · 62 %</span><b class="i-bar c-ver">▮▮▮▮▮▮▯▯▯▯</b><small>reinicia en 2 h 10 min</small></div><div class="i-cifra"><span>7 DÍAS · 31 %</span><b class="i-bar c-ver">▮▮▮▯▯▯▯▯▯▯</b><small>reinicia en 4 días</small></div><div class="i-cifra"><span>PROYECTOS</span><b class="">3</b></div><div class="i-cifra"><span>TAREAS</span><b class="">5</b></div><div class="i-cifra"><span>SUBAGENTES</span><b class="">2</b></div><div class="i-cifra alerta"><span>TE ESPERA</span><b class="c-amb">2</b><small>12 min</small></div></div><div class="i-rot">PROYECTOS ACTIVOS</div><div class="i-fila act"><span class="c-cian">▸●</span><span class="c-cian"><b>ATLAS</b><span class="i-etq">ACTUAL</span></span><span>12 · Exportar informes</span><span class="c-ver">◉ TRABAJANDO</span><span class="c-gri">2 TAREAS · 1 SUBAG. <span class="c-ver">◉</span></span></div><div class="i-fila"><span class="c-viol">●</span><b class="c-viol">BRÚJULA</b><span>27 · Recordar contraseña</span><span class="c-ver">◉ TRABAJANDO</span><span class="c-gri">2 TAREAS · 1 SUBAG. <span class="c-ver">◉</span></span></div><div class="i-fila"><span class="c-azul">●</span><b class="c-azul">FARO</b><span class="c-gri">sin foco</span><span class="c-amb">▲ TE ESPERA · 12 MIN</span><span class="c-gri">1 PARA PROBAR</span></div><div class="i-rot">SERVICIOS</div><div><span class="c-ver">◉ SF_PROXY RESPONDE</span> · <span class="c-gri">○ SF DESKTOP CERRADO</span></div><div class="i-rot">SIN SESIÓN</div><div class="i-fila"><span class="c-gri">○</span><b class="c-gri">COMETA</b><span class="c-gri">sin foco</span><span class="c-gri">○ SIN SESIÓN</span><span class="c-gri">ACTIVAR</span></div><div class="i-pie">INTRO O CLIC EN «ACTIVAR»: ABRIR SESIÓN · ↑↓: ELEGIR · ESC: CERRAR</div></div></div></div></div>
<div class="mq-barra"></div>
</div></div>
<p class="mq-rot">Ampliación, a tamaño real (960 × 520 px) si la columna lo permite:</p>
<div class="mq-amp" aria-hidden="true" style="width:min(960px,100%)"><div style="--u:calc(100cqw / 960)">
<div class="i i-ab"><div class="i-cab"><span class="c-cian">● ATLAS</span><span><span class="c-cian">●</span> <span class="c-viol">●</span> <span class="c-azul">●</span></span><span class="c-amb">2 ▲</span><span class="c-ver">5H ▮▮▮▯▯</span></div><div class="i-cuerpo"><div class="i-nav"><div class="act">▸ MONITOR</div><div class="c-gri" style="margin-top:calc(var(--u)*14)">SF DESKTOP ↗</div></div><div class="i-cont"><div class="i-rot">PULSO</div><div class="i-pulso"><div class="i-cifra"><span>5 HORAS · 62 %</span><b class="i-bar c-ver">▮▮▮▮▮▮▯▯▯▯</b><small>reinicia en 2 h 10 min</small></div><div class="i-cifra"><span>7 DÍAS · 31 %</span><b class="i-bar c-ver">▮▮▮▯▯▯▯▯▯▯</b><small>reinicia en 4 días</small></div><div class="i-cifra"><span>PROYECTOS</span><b class="">3</b></div><div class="i-cifra"><span>TAREAS</span><b class="">5</b></div><div class="i-cifra"><span>SUBAGENTES</span><b class="">2</b></div><div class="i-cifra alerta"><span>TE ESPERA</span><b class="c-amb">2</b><small>12 min</small></div></div><div class="i-rot">PROYECTOS ACTIVOS</div><div class="i-fila act"><span class="c-cian">▸●</span><span class="c-cian"><b>ATLAS</b><span class="i-etq">ACTUAL</span></span><span>12 · Exportar informes</span><span class="c-ver">◉ TRABAJANDO</span><span class="c-gri">2 TAREAS · 1 SUBAG. <span class="c-ver">◉</span></span></div><div class="i-fila"><span class="c-viol">●</span><b class="c-viol">BRÚJULA</b><span>27 · Recordar contraseña</span><span class="c-ver">◉ TRABAJANDO</span><span class="c-gri">2 TAREAS · 1 SUBAG. <span class="c-ver">◉</span></span></div><div class="i-fila"><span class="c-azul">●</span><b class="c-azul">FARO</b><span class="c-gri">sin foco</span><span class="c-amb">▲ TE ESPERA · 12 MIN</span><span class="c-gri">1 PARA PROBAR</span></div><div class="i-rot">SERVICIOS</div><div><span class="c-ver">◉ SF_PROXY RESPONDE</span> · <span class="c-gri">○ SF DESKTOP CERRADO</span></div><div class="i-rot">SIN SESIÓN</div><div class="i-fila"><span class="c-gri">○</span><b class="c-gri">COMETA</b><span class="c-gri">sin foco</span><span class="c-gri">○ SIN SESIÓN</span><span class="c-gri">ACTIVAR</span></div><div class="i-pie">INTRO O CLIC EN «ACTIVAR»: ABRIR SESIÓN · ↑↓: ELEGIR · ESC: CERRAR</div></div></div></div>
</div></div>
<figcaption>El monitor: el pulso arriba y una línea por proyecto activo. Atlas es el actual; Faro te espera desde hace 12 minutos. Cometa no tiene sesión: su botón «Activar» abre una.</figcaption>
</figure>

### El pulso {: #pulso}

**Seis cifras en una fila, sin listas: el avance del conjunto.** Tareas en curso, subagentes trabajando y lo que te espera; y el contexto: energía de 5 horas y de 7 días (con cuánto falta para reiniciarse) y proyectos activos. Una cifra se pone en ámbar solo cuando pide atención: algo te espera desde hace más de diez minutos o la suscripción pasa del 80 %. Un clic en una cifra lleva a su sitio: «Te espera» elige la línea del proyecto que espera desde hace más; «Tareas» y «Subagentes», abren SF desktop, que es quien las gestiona; las de energía dicen, si faltan datos, por qué. El buen funcionamiento no es una cifra: lo dicen los [semáforos](#semaforos).

::: preguntas 1 plegables

### 6 · Qué enseña la isla del correcto funcionamiento {recomendada=A estado=decidida elegida=C} {: #p6}

La isla tiene que dar una visión de que todo funciona bien (578), además del avance. El pulso mide avance, y de lo que falla solo había una cosa: la línea de un proyecto que deja de responder se pone en gris. No decía nada de sf_proxy, el proxy que conecta las sesiones con la isla, ni de un subagente que acaba con error.

Opción A
:   Una cifra más en el pulso, «Fallos»: sesiones que no responden, subagentes que acaban con error y sf_proxy caído. En rojo si no es cero.

Opción B
:   Solo lo ya diseñado: una sesión sin respuesta se ve en su línea, en gris.

Opción C
:   Sin cifra: un indicador o semáforo visual en cada elemento cuyo pulso monitoriza, como cada proyecto o sf_proxy.

Recomendación
:   **A.** Es una cifra y un estado, no una función nueva.

Decisión
:   **C**, un semáforo por elemento monitorizado (decisión 581): así se ve de un vistazo qué falla y dónde, sin sumar fallos de cosas distintas.

:::

### Las líneas de los proyectos {: #lineas}

**Una línea por proyecto con Claude en marcha**, el actual el primero y marcado: su punto y su nombre en su color, su foco (la tarea en la que estás en él, con número y título corto, o «sin foco»), su turno (trabajando, o te espera desde hace cuánto) y sus cifras. Un proyecto con sesión ya está activo (579): su línea no lleva botón. Los proyectos sin sesión van debajo, en un grupo «Sin sesión», en gris, con su botón «Activar» (`Intro` con la línea elegida).

### Los semáforos {: #semaforos}

**Cada elemento cuyo pulso monitoriza la isla lleva su semáforo** (decisión 581): el de cada proyecto (su sesión y sus subagentes), el de sf_proxy y, si encaja, el de SF desktop. Los tres estados nunca se dicen solo con color: llevan su forma y su palabra. **Verde** es «◉ en orden», **ámbar** es «▲ pide atención» y **rojo** es «✕ no responde o ha fallado». En la píldora, el punto de cada proyecto conserva su color y cambia de forma según su semáforo; en el monitor, la línea lo dice con su símbolo y su palabra.

::: tarjetas 2 plegables

### La sesión de un proyecto {color=turquesa icono=codigo}

Verde
:   «◉ TRABAJANDO» o libre: la sesión responde.

Ámbar
:   «▲ TE ESPERA · 12 MIN»: la sesión responde y espera tu respuesta.

Rojo
:   «✕ SIN RESPUESTA»: la sesión no responde; su línea, en gris.

De dónde sale
:   El mod de la sesión, por sf_proxy: el turno ya llega; «sin respuesta» necesita una señal periódica del mod (pendiente de construcción).

### Los subagentes de un proyecto {color=naranja icono=rama}

Verde
:   «◉» trabajando, o terminados y recogidos.

Ámbar
:   «▲» terminados sin recoger.

Rojo
:   «✕» terminados con error.

De dónde sale
:   La lista de subagentes del motor, que el mod ya usa. El error de un subagente no se sabe si existe como dato: pendiente de construcción.

### sf_proxy {color=verde icono=documento}

Verde
:   «◉ SF_PROXY RESPONDE».

Ámbar
:   «▲ RECONECTANDO»: la isla perdió la conexión y vuelve a intentarlo.

Rojo
:   «✕ SIN RESPUESTA»: la píldora entera se pone roja y lo dice.

De dónde sale
:   De la conexión de la propia isla con sf_proxy; la medida de «reconectando» se define con el diseño del proxy (555), pendiente de construcción.

### SF desktop {color=info icono=lupa}

Verde
:   «◉» abierta y conectada a sf_proxy.

Ámbar
:   «▲» abierta sin conexión a sf_proxy.

Rojo
:   «✕» no se ha podido abrir: aviso rojo con «Reintentar».

De dónde sale
:   De que sf_proxy sepa qué clientes de escritorio tiene conectados; pendiente de construcción con el proxy (555). Cerrada no es un fallo: se muestra en gris como «○ CERRADO», con su botón para abrirla.

:::

**En la píldora**, el punto de cada proyecto es «●» en orden, «▲» si pide atención y «✕» si falla, y el borde de la píldora toma el peor estado de todos. **En el monitor**, cada proyecto lleva su semáforo en su línea y una franja «Servicios» enseña sf_proxy y SF desktop. Con «reducir movimiento», el ámbar y el rojo no parpadean.

### Activar un proyecto {: #activar}

**Un proyecto con sesión abierta ya está activo** (decisión 579), y «Activar» solo se ofrece en los que no la tienen. Activar abre una sesión de Claude Code en su carpeta (574), como SF desktop al incorporar una carpeta (573): un terminal con Claude Code o, si en algún sistema no sabe cómo, la orden lista para copiar. Por eso la isla no trae ningún terminal al frente. El proyecto pasa a la lista de activos al abrirse su sesión.

::: preguntas 2 plegables

### 1 · Qué hace activar un proyecto {recomendada=A estado=decidida elegida=D} {: #p1}

En el monitor, activar un proyecto es la acción con que se retoma. Antes, para ir a un proyecto, buscabas su terminal en la barra de tareas.

Opción A
:   Lo hace el actual en la isla, trae su terminal al frente y la isla vuelve a la píldora.

Opción B
:   Solo lo hace el actual en la isla, sin tocar ventanas.

Opción C
:   Solo trae su terminal al frente, como un selector de ventanas.

Opción D
:   Lo hace el actual y abre una sesión de Claude Code en su carpeta, con un terminal o, si no sabe, con la orden lista para copiar.

Recomendación
:   **A.** Al elegir un proyecto en un monitor se espera ir a él.

Decisión
:   **D**, como SF desktop al incorporar una carpeta (decisión 574): así se retoma un proyecto sin buscar su carpeta.

### 5 · Qué pasa al activar un proyecto que ya tiene sesión, y si se activan los parados {recomendada=A estado=decidida elegida=D} {: #p5}

Activar un proyecto abre una sesión de Claude Code en su carpeta (574). Falta decir qué pasa con uno que ya tiene su sesión abierta, y si el monitor deja activar también los que no la tienen.

Opción A
:   Si ya tiene sesión, trae su terminal al frente; si no, abre una nueva. El monitor enseña también los parados en un grupo «Sin sesión».

Opción B
:   Siempre abre una sesión nueva, también si ya hay una.

Opción C
:   Solo se activan los proyectos con sesión: trae su terminal.

Opción D
:   Un proyecto con sesión abierta ya está activo: «Activar» solo se ofrece en los que no la tienen, y abre una. El monitor los ve como activos o sin sesión.

Recomendación
:   **A.** Retomar un proyecto parado es lo que pidió la decisión, y con sesión abierta una segunda duplicaría trabajo.

Decisión
:   **D**: con sesión, ya está activo (decisión 579); no se trae ningún terminal al frente.

:::

## SF desktop | La gestión de las tareas no está en la isla | SF desktop {#desktop}

**Las tareas, las propuestas, los documentos y sus acciones los lleva SF desktop, no la isla** (540, 541 y 547). Lo que la isla no hace, lo hace SF desktop: ver las tareas de un proyecto, ponerlas en curso, activar su rama, cerrarlas, pasarlas a observación o descartarlas. Con ello, el panel de la isla y sus botones salen de este diseño, y con ellos la pregunta de cuáles llevar ([anexo](#anexo-preguntas)).

La isla da el pulso y abre SF desktop de tres maneras: con «SF desktop» al pie de su navegación, con una cifra de tareas o de subagentes del pulso y con el aviso de una tarea lista para probar. Si no se puede abrir, un aviso rojo dice «No he podido abrir SF desktop», con «Reintentar». Abrirlo ya en un proyecto o una tarea es de la interfaz de SF desktop.

## Los estados | Qué ves en cada caso | Estados {#estados}

**Cada pantalla tiene sus estados, y ninguno se dice solo con color**: llevan su icono o su palabra. «Sin permiso» no aplica: la isla es de quien usa el equipo y no tiene cuentas.

| Pantalla | Ideal | Vacío | Cargando | Parcial | Error |
| --- | --- | --- | --- | --- | --- |
| Píldora | Proyecto actual, puntos, lo que espera y energía | «SIN PROYECTOS ACTIVOS», en gris | Al arrancar, «SF» con el led parpadeando | Sin datos de la suscripción: «5H ?» | Un proyecto que deja de responder pierde su punto; si sf_proxy no responde, la píldora se pone roja y lo dice; el punto de un proyecto cambia de forma según su semáforo ([Los semáforos](#semaforos)) |
| Aviso | Lo que llega y su botón | No aplica: solo sale con algo | No aplica | No aplica | Rojo, con «Reintentar» |
| Monitor | Pulso y una línea por proyecto | «No hay proyectos con Claude en marcha» | Las cifras con «…» hasta tener datos | Una cifra sin dato dice «—» y, al pasar el ratón, por qué | La línea del proyecto que no responde, en gris, con «sin respuesta»; si no puede abrir un terminal, da la orden lista para copiar; cada elemento lleva su semáforo, con símbolo y palabra ([Los semáforos](#semaforos)) |

Además, los estados propios de Claude en cada proyecto, que se ven en el led de la píldora y en su línea del monitor:

::: tarjetas 3

### Trabajando {color=turquesa icono=codigo}

Led lleno en el color del proyecto; en el monitor, «trabajando». No avisa.

### Te espera {color=aviso icono=aviso}

Led ▲ ámbar; en el monitor, «te espera · 12 min». Un aviso al empezar a esperar.

### Ha acabado {color=correcto icono=check}

Un brillo verde en la píldora durante unos segundos y una lluvia breve de chispas; nada con «reducir movimiento».

:::

## Gestos | Con el ratón o con el teclado | Gestos {#gestos}

**Cerrada, la isla no recibe teclas; abierta, se maneja entera con el teclado.** No hay atajo global (576): se abre con un clic en la píldora.

| Gesto | Dónde | Qué hace |
| --- | --- | --- |
| Clic | Píldora | Abre la isla en el monitor |
| Pasar el ratón | Píldora | Se ensancha unos píxeles; sobre un punto, su proyecto y su turno; sobre la energía, el porcentaje |
| Pasar el ratón | Aviso | Se queda mientras el ratón esté encima |
| Clic | Aviso | El botón hace su acción; el resto abre la isla en el monitor |
| Clic derecho | Píldora | Menú: «Abrir SF desktop» y «Salir de la isla» |
| `↑` `↓` y `Intro` | Listas | Eligen una línea y hacen su acción principal |
| `Tab` | Isla abierta | Recorre los botones en orden de lectura |
| `Esc` o clic fuera | Isla abierta | Vuelve a la píldora |

## Textos y accesibilidad | Corto, en tu idioma, y sin depender del color | Textos {#textos}

**Los textos son cortos y dicen qué pasa, no cómo funciona por dentro.** En la isla, los rótulos van en versalitas monoespaciadas, como un HUD; los mensajes, en frases.

| Sí | No |
| --- | --- |
| «No he podido abrir un terminal: copia esta orden y pégala en uno» | «Error al lanzar el proceso» |
| «No he podido abrir SF desktop» | «Fallo de ejecución (código 1)» |
| «Sin datos de la suscripción: Claude aún no ha contestado en esta sesión» | «rate_limits no disponible» |

**Accesibilidad.** Contraste de 4,5:1 en todo el texto y foco visible en todo lo que se pulsa, con controles de 24 px o más. Lo que llega no roba el foco y se anuncia al lector de pantalla. Con «reducir movimiento», ni muelle, ni brillo animado, ni chispas. La letra sigue el escalado de Windows, y la isla crece con ella.

## Criterios de aceptación | Cómo se sabe que está bien | Criterios {#criterios}

**Un criterio por recorrido y por cada estado que lo merece.** Alimentan las pruebas de la tarea que construya la isla.

| Criterio | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| La píldora no roba el foco | Lía escribe en su editor | Llega un aviso | El cursor sigue en el editor y el aviso vuelve solo a los 6 s |
| El aviso espera al ratón | Un aviso a la vista | Lía pone el ratón encima | Se queda hasta que lo quita |
| Abrir es ver el monitor | La isla en reposo | Lía la pulsa | Se abre en el monitor, con el pulso y una línea por proyecto activo |
| Con sesión, ya está activo | Faro con su sesión abierta, en el monitor | Lía mira su línea | Faro sale como activo y no lleva botón «Activar» (579) |
| Retomar un proyecto parado | Cometa, sin sesión, en el monitor | Lía pulsa «Activar» | Se abre un terminal con Claude Code en su carpeta; si no puede, la isla da la orden lista para copiar (574) |
| Abrir SF desktop | La isla abierta | Lía pulsa «SF desktop» | Se abre SF desktop; si no puede, un aviso rojo con «Reintentar» |
| Un fallo se ve | Una sesión de Cometa deja de responder | Se mira la isla | Su punto en la píldora es «✕» y su línea dice «✕ SIN RESPUESTA», en gris |
| sf_proxy sin respuesta | sf_proxy deja de responder | Se mira la isla | La píldora se pone roja y dice «✕ SF_PROXY SIN RESPUESTA», con una palabra además del color |
| Sin proyectos | Ningún proyecto con Claude en marcha | Se mira la isla | La píldora dice «SIN PROYECTOS ACTIVOS» en gris |

## Decidido | Lo que ya fija esta interfaz | Decidido {#decidido}

| Nº | Decisión | Qué fija aquí |
| --- | --- | --- |
| 516 | La isla dinámica del kit de comentarios en caliente es una aplicación de escritorio | Una ventana propia, fuera de las páginas |
| 518 | La isla de escritorio es el canal entre el propietario y Claude, y el monitor de los cambios | El pulso (el canal queda fuera de momento, 575) |
| 520 | La isla muestra los proyectos con Claude en marcha y la suscripción, con estética gamer, arriba en el centro | La píldora, el monitor y la energía |
| 522 | La isla de la SF lleva una estética de HUD táctico contenido | El aspecto, el brillo y las chispas |
| 523 | La isla saca el uso de la suscripción de un envoltorio de la línea de estado | El «?» y el porqué si faltan datos |
| 524 | La isla arranca siempre al iniciar Windows | El estado «sin proyectos activos» |
| 525 | La isla vive en la pantalla donde está el ratón o la ventana activa | Arriba en el centro de la pantalla en que trabajas |
| 526 | La isla es el frontal de la cola y del panel, y convive con el panel | Matizada por la 540: el frontal de la cola y del panel es SF desktop; la isla lo abre |
| 538 | La primera versión de la isla es la isla del equipo | El monitor ve todos los proyectos |
| 539 | La isla se construye cuando el proxy único tenga su primera versión | Este informe es el diseño; la construcción espera |
| 540 | La isla da el pulso y lanza SF desktop, la aplicación de escritorio de la gestión | Sin panel de tareas; «SF desktop» abre la aplicación |
| 541 | Las piezas de la SF: Claude Code, sf_proxy, la isla y SF desktop | Los nombres: la isla y SF desktop son los dos clientes |
| 542 | La isla enseña el uso de la suscripción desde la primera versión | La energía de la píldora y las cifras de 5 horas y 7 días |
| 547 | Con SF desktop, el panel deja la gestión | Las tareas y sus acciones no están en la isla |
| 573 | SF desktop abre solo la sesión que incorpora una carpeta nueva | Cómo abre la sesión: terminal o la orden lista para copiar |
| 574 | Activar un proyecto desde la isla abre una sesión de Claude Code en él | Qué hace activar |
| 575 | La isla no lleva bandeja de momento | Sin bandeja ni «Cambios»; queda para más adelante |
| 576 | La isla no lleva atajo de teclado | Sin atajo global ni su cambio desde el menú |
| 577 | La isla no lleva el canal de comentarios | Sin contestar ni comentar desde la isla; los comentarios siguen en cada documento |
| 578 | La isla monitoriza el trabajo y lanza otras herramientas | La isla da el avance y el buen funcionamiento, y lanza SF desktop y las sesiones de Claude Code |
| 579 | Un proyecto con sesión abierta ya está activo | «Activar» solo se ofrece en los proyectos sin sesión y abre una |
| 581 | La isla enseña el funcionamiento con semáforos por elemento | Sin cifra «Fallos»: un semáforo por proyecto, subagentes, sf_proxy y SF desktop |

## Tareas | Las que salen de este informe | Tareas {#tareas}

| Tarea | Tipo | Qué hace |
| --- | --- | --- |
| Remitir a este diseño desde «La isla dinámica de la SF» | documentar | Que su apartado de la interfaz enlace a este informe, si su propia vuelta no lo hace ya. |
| Las maquetas, en las comprobaciones de la isla | diseñar | Añadir a «Comprobaciones para construir la isla» un paso: el prototipo de la ventana usa estas maquetas y mide la píldora, el aviso y la isla abierta a escala 100 % en 1920 × 1080. |
| Los datos de los semáforos | implementar | En la construcción de la isla: una señal periódica del mod para saber si su sesión responde, el error de un subagente, la medida de «reconectando» de sf_proxy y que sf_proxy sepa qué clientes de escritorio tiene conectados. |

## Anexo | Preguntas que se quitan | Preguntas quitadas {#anexo-preguntas}

**Qué acciones del panel lleva la isla (antes pregunta 2).** Ya no tiene sentido: el panel de tareas y todas sus acciones son de SF desktop (540 y 547), y la isla no lleva ninguna. Se quita.

**Qué hacía activar (antes pregunta 1).** Respondida por la decisión 574; está en [Activar un proyecto](#activar). Lo que pasa con un proyecto que ya tiene sesión lo respondió la decisión 579: ya está activo, y «Activar» solo se ofrece en los que no la tienen.

**Si la bandeja junta lo que te espera y lo que está en marcha (antes pregunta 3).** Respondida por la decisión 575: la isla no lleva bandeja de momento, ni «Te espera» y «En marcha» ni «Bandeja» y «Cambios». Pasa a [Más adelante](#mas-adelante).

**Adónde lleva el atajo global (antes pregunta 4).** Respondida por la decisión 576: la isla no lleva atajo de teclado. Se quita de toda la interfaz.

## Anexo | Texto propuesto para otro documento | Texto propuesto {#anexo-texto}

Para «La isla dinámica de la SF», ya puesta al día en su versión 2.6: la fila y el apartado «Activar un proyecto» según las decisiones 574 y 579, la frase de arquitectura y la ficha del mod en su diagrama, sin las filas «Bandeja» y «Cambios», y su definición según la 578.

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
.i-pulso{display:grid;grid-template-columns:2fr 2fr 1fr 1fr 1fr 1fr;gap:calc(var(--u)*8)}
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
