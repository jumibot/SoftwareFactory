---
antetitulo: Software Factory · Informe de investigación · Noviembre 2026
lema: Comentas y la página se queda muda minutos; // que cuente en qué va, cuánto falta, y que el cambio llegue antes.
subtitulo: Qué pasa hoy entre enviar un comentario desde una página y verla cambiada, dónde se espera a ciegas y qué mejorar en el kit, el mod, la orquestación y las skills.
version: Versión 1.5 · 19/12/2026
estado: Seis decididas · Tarea 516
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de investigación
pie: Informe de la tarea «Mejorar la atención en tiempo real a los documentos interactivos» (516). Parte del código de hooks/proxy.ts, register.tsx, avisos.ts, documentos.ts y cola.ts del mod, de tools/sf_proxy.py, del kit (comentarios.js, respuestas.js, actualizar.js), de las skills crear_documentos, informe_deliberativa y orquestación, de las decisiones sobre las páginas conectadas y de dos medidas hechas aquí. Decididas las seis preguntas por el propietario de la Software Factory (decisiones 503 a 507 y 510); las tareas que salen de ellas están en el apartado Tareas.
---
# Atención en tiempo real a las páginas

## Resumen | Lo que falla y lo que se propone | Resumen {#resumen}

Hoy, entre enviar un comentario y ver la página cambiada pasan **de uno a diez minutos**, y la página solo dice «Claude está con ello…» al principio. Peor: en cuanto el principal contesta con su aviso corto y acaba su turno, la página da el comentario por «Resuelto» y dice «Claude ha terminado», cuando el subagente aún no ha empezado. Lo lento no es regenerar (menos de un segundo) sino **arrancar el subagente y lo que hace antes de regenerar**.

**0,6 s**
regenerar el HTML de un informe
{: .metrica}

**≈ 1 min**
comprobar_documento.py con diagramas
{: .metrica}

**1–10 min**
del comentario a la página cambiada
{: .metrica}

Se propone que **la tarjeta del comentario cuente sus estados** (recibido, en cola, en ello, cambiando, regenerando, comprobando, hecho) con un reloj; que el mod deduzca lo que hace el subagente de sus propias herramientas, sin depender de que nadie se acuerde; que el aviso diga cuánto tardará; que los cambios pequeños vayan a un encargo rápido; que se regenere antes de comprobar; y que la página abierta desde una copia del panel se ponga al día igual. El propietario ha decidido las seis preguntas (decisiones 503 a 507 y 510), todas con la opción recomendada, también la [pregunta 1](#p1): el mod deduce lo que hace el subagente. No queda ninguna abierta. Falta aplicarlo: [las tareas](#tareas) lo recogen, pieza por pieza. [Ver lo decidido](#decidido){: .salto}

## El camino | Del comentario a la página cambiada, tramo a tramo | Camino {#camino}

El camino tiene siete tramos y cuatro actores: la página (el kit), el mod con sf_proxy, el agente principal y el subagente de la tarea del documento. Los tramos con borde discontinuo son los que el propietario **espera sin que la página le diga nada cierto**.

<figure class="vertical">
<svg viewBox="0 0 560 560" width="100%" role="img" aria-label="Los siete tramos del camino de un comentario: enviar, esperar al principal, encargar, arrancar el subagente, cambiar el documento, regenerar y comprobar, y ponerse al día la página; esperar al principal, arrancar el subagente y cambiar el documento se esperan a ciegas" style="font-family:var(--fuente-texto);display:block">
<rect x="10" y="10" width="400" height="62" rx="8" fill="var(--fondo)" stroke="var(--texto)" stroke-width="1.5"/>
<text x="24" y="36" font-size="18" font-weight="600" fill="var(--texto)">1 · Envías el comentario</text>
<text x="24" y="60" font-size="15" fill="var(--texto-suave)">Ves: «Enviado» y «Claude está con ello…»</text>
<text x="424" y="46" font-size="15" font-weight="600" fill="var(--texto)">&lt; 1 s</text>
<path d="M210 72 V 88" stroke="var(--texto-suave)" stroke-width="1.5" fill="none"/>
<rect x="10" y="88" width="400" height="62" rx="8" fill="none" stroke="var(--texto-suave)" stroke-dasharray="6 5" stroke-width="1.5"/>
<text x="24" y="114" font-size="18" font-weight="600" fill="var(--texto-suave)">2 · Espera al principal</text>
<text x="24" y="138" font-size="15" fill="var(--texto-suave)">Si está en otro turno; ves lo mismo</text>
<text x="424" y="124" font-size="15" font-weight="600" fill="var(--texto-suave)">0 s a minutos</text>
<path d="M210 150 V 166" stroke="var(--texto-suave)" stroke-width="1.5" fill="none"/>
<rect x="10" y="166" width="400" height="62" rx="8" fill="var(--fondo)" stroke="var(--texto)" stroke-width="1.5"/>
<text x="24" y="192" font-size="18" font-weight="600" fill="var(--texto)">3 · El principal encarga</text>
<text x="24" y="216" font-size="15" fill="var(--texto-suave)">Ves: «Resuelto» y «Claude ha terminado»</text>
<text x="424" y="202" font-size="15" font-weight="600" fill="var(--texto)">20–60 s</text>
<path d="M210 228 V 244" stroke="var(--texto-suave)" stroke-width="1.5" fill="none"/>
<rect x="10" y="244" width="400" height="62" rx="8" fill="none" stroke="var(--texto-suave)" stroke-dasharray="6 5" stroke-width="1.5"/>
<text x="24" y="270" font-size="18" font-weight="600" fill="var(--texto-suave)">4 · Arranca el subagente</text>
<text x="24" y="294" font-size="15" fill="var(--texto-suave)">Vivo, segundos; nuevo, lee sus skills</text>
<text x="424" y="280" font-size="15" font-weight="600" fill="var(--texto-suave)">5 s a 3 min</text>
<path d="M210 306 V 322" stroke="var(--texto-suave)" stroke-width="1.5" fill="none"/>
<rect x="10" y="322" width="400" height="62" rx="8" fill="none" stroke="var(--texto-suave)" stroke-dasharray="6 5" stroke-width="1.5"/>
<text x="24" y="348" font-size="18" font-weight="600" fill="var(--texto-suave)">5 · Respalda y cambia el .md</text>
<text x="24" y="372" font-size="15" fill="var(--texto-suave)">Ves: nada nuevo</text>
<text x="424" y="358" font-size="15" font-weight="600" fill="var(--texto-suave)">0,5–2 min</text>
<path d="M210 384 V 400" stroke="var(--texto-suave)" stroke-width="1.5" fill="none"/>
<rect x="10" y="400" width="400" height="62" rx="8" fill="var(--fondo)" stroke="var(--texto)" stroke-width="1.5"/>
<text x="24" y="426" font-size="18" font-weight="600" fill="var(--texto)">6 · Regenera y comprueba</text>
<text x="24" y="450" font-size="15" fill="var(--texto-suave)">0,6 s y, después, ≈ 1 min de comprobar</text>
<text x="424" y="436" font-size="15" font-weight="600" fill="var(--texto)">≈ 1 min</text>
<path d="M210 462 V 478" stroke="var(--texto-suave)" stroke-width="1.5" fill="none"/>
<rect x="10" y="478" width="400" height="62" rx="8" fill="var(--fondo)" stroke="var(--texto)" stroke-width="1.5"/>
<text x="24" y="504" font-size="18" font-weight="600" fill="var(--texto)">7 · La página se pone al día</text>
<text x="24" y="528" font-size="15" fill="var(--texto-suave)">Ves: lo cambiado, destacado</text>
<text x="424" y="514" font-size="15" font-weight="600" fill="var(--texto)">≤ 4 s</text>
</svg>
<figcaption>Los tramos 2, 4 y 5 se esperan a ciegas; el 3 dice «terminado» antes de tiempo.</figcaption>
</figure>

### Cada tramo, en el código

| Tramo | Quién actúa | Qué ve el propietario | Cuánto |
| --- | --- | --- | --- |
| 1 · Enviar | comentarios.js manda a sf_proxy; el mod lo pasa al chat como mensaje del propietario | La tarjeta, «Enviado»; la cabecera, «Claude está con ello…» desde ya, aunque nadie lo haya leído | < 1 s |
| 2 · Esperar al principal | El motor de Claude Code: si el principal está en un turno, el mensaje espera | Lo mismo. A los 3 min sin aviso, «Sin respuesta todavía» | 0 s a minutos |
| 3 · Encargar | Al empezar el turno, el mod manda «Claude está con lo que enviaste» (la tarjeta no lo enseña). El principal anota, encarga y manda su aviso corto; al acabar el turno, el mod manda «Claude ha acabado…» | El aviso cierra «en ello»: la tarjeta pasa a «Resuelto», y la cabecera, a «Claude ha respondido» y luego «Claude ha terminado» | 20–60 s |
| 4 · Arrancar el subagente | Vivo y parado, sigue con el mensaje; vivo y ocupado, al acabar su paso; sin él, se lanza y lee crear_documentos, la skill del tipo y el documento | Nada nuevo | 5 s a 3 min |
| 5 · Cambiar | Respalda, edita el .md y sube la versión | Nada nuevo | 0,5–2 min |
| 6 · Regenerar y comprobar | El generador; después, comprobar_documento.py, que necesita el HTML | Si la página mira ese archivo, ya cambia aquí | 0,6 s + ≈ 1 min |
| 7 · Ponerse al día | actualizar.js pregunta a sf_proxy cada 4 s; si cambió la versión, baja la nueva y sustituye las secciones | Lo cambiado destella 5 s. Si el comentario tiene más de 10 min, en vez de aplicarse sale «Actualizar / Más tarde» | ≤ 4 s |

Las cifras de regenerar y comprobar se han medido aquí, con «Tipos de tarea» (0,6 s y 56 s). Las del principal y el subagente son estimaciones por cuántas herramientas usan: cada llamada tarda unos segundos, y leer las skills de documentos, un par de minutos. En el mejor caso, con el principal libre y el subagente vivo, son unos 2 min; lo normal, de 3 a 6; con el principal ocupado o un subagente nuevo, más de 10.

## Lo que falla | Nueve puntos flojos, confirmados en el código | Fallos {#fallos}

Los seis puntos observados en la sesión se confirman, con matices, y salen tres más que no se veían: el «terminado» falso, la ventana de diez minutos y la puesta al día que se confunde con la pedida.

::: tarjetas 2 plegables

### 1 · Minutos con solo «Claude está con ello» {color=frambuesa icono=aviso} {: #f1}

Confirmado. El kit solo tiene tres estados en la tarjeta (sin enviar, enviado, resuelto) y uno en la cabecera. **El subagente no puede mandar avisos**: la herramienta de páginas es solo del principal (decisión «La herramienta que abre páginas conectadas… solo para el principal», 456). Entre el aviso del principal y la regeneración, la página no sabe nada.

### 2 · «Terminado» antes de empezar {color=frambuesa icono=aviso} {: #f2}

Nuevo. El aviso corto del principal («se lo paso al subagente») marca la tarjeta como «Resuelto». Al acabar su turno, el mod manda «Claude ha acabado con lo que enviaste» y la cabecera dice «Claude ha terminado». **Ninguno de los dos sabe que el trabajo sigue en el subagente.**

### 3 · Avisos sin cuándo {color=naranja icono=dialogo} {: #f3}

Confirmado. La herramienta solo lleva texto libre, y la orquestación pide «un aviso corto» sin estimación. **La página no cuenta el tiempo que lleva esperando.**

### 4 · Subagente no vivo {color=naranja icono=rama} {: #f4}

Confirmado. Tras `/clear`, al reabrir la sesión o si la tarea no tenía subagente, hay que lanzarlo con su encargo, y lee crear_documentos (más de 400 líneas), la skill del tipo y el documento antes de tocar nada: **de 1 a 3 min para un cambio de una frase**.

### 5 · El principal ocupado {color=naranja icono=dialogo} {: #f5}

Confirmado en parte. El mensaje entra en el chat al momento, pero el principal lo lee al acabar su turno o, según el motor, entre dos herramientas. En el segundo caso no empieza turno nuevo, y la página no recibe ni el «está con ello» ni el «ha acabado» del mod (a confirmar con una prueba). Nada dice en la página «Claude está con otra cosa».

### 6 · Comprobar antes de regenerar {color=turquesa icono=check} {: #f6}

Matizado. En las skills, regenerar va antes de comprobar (comprobar_documento.py lee el HTML), y regenerar tarda menos de un segundo. El retraso sale de lo que el subagente hace antes: leer, respaldar, varios cambios seguidos, la orden de comprobar del proyecto o arreglar avisos, y en una tarea con worktree, de que regenera en otra copia (punto 7).

### 7 · Página de otra copia {color=turquesa icono=carpeta} {: #f7}

Confirmado, y más amplio. sf_proxy vigila el archivo exacto que se abrió. Abrir y Activar rama del panel abren una copia temporal; un subagente con worktree regenera en el suyo; y la carpeta del proyecto puede estar en la rama de otra tarea (hoy lo está). En esos casos **la página no cambia nunca**. Además, el aviso del principal se busca por la ruta del proyecto, no por la de la copia: no llega (a confirmar con una prueba).

Resuelto: `sf_proxy` lleva la página al archivo que se regenera, en la misma pestaña, dirección y token, y el aviso de Claude vale con la ruta del documento en cualquier carpeta de trabajo del repositorio (decisión 507). Al cerrar la tarea, la página sigue el documento hasta `develop`; si el documento deja de existir, lo dice y sigue conectada.

### 8 · La ventana de diez minutos {color=turquesa icono=documento} {: #f8}

Nuevo. La página se pone al día sola si el comentario se envió hace menos de 10 min; si el cambio tarda más, sale el aviso «Actualizar / Más tarde» y, si el propietario no mira, **se queda con la versión vieja**.

### 9 · Un cambio ajeno se confunde con el pedido {color=frambuesa icono=documento} {: #f9}

Nuevo, visto en el uso. Si el documento cambia por otra causa (una puesta al día parcial de otro cambio, otra vuelta de la tarea), la página lo toma como la respuesta al comentario que espera, y el propietario cree que se ha hecho lo que pidió. Nada en la página dice a qué comentario responde cada versión nueva.

:::

## Mejoras | Lo que se propone, punto por punto | Mejoras {#mejoras}

Cada punto lleva sus opciones con pros y contras, la recomendada y, si hace falta decidir, su pregunta. Los fallos sin dilema (el «terminado» falso, la ventana de diez minutos y el aviso que no llega a la copia) se arreglan sin preguntar, en las tareas del final.

### Estados en la tarjeta del comentario {: #m-estados}

La tarjeta pasa de tres estados a siete, con un reloj desde el envío: **sin enviar**, **recibido** (en el chat), **en cola** (el principal está con otra cosa), **en ello** (el principal lo ha leído y encargado), **cambiando el documento**, **regenerando o comprobando** y **hecho** (la página ya tiene lo cambiado, o Claude ha contestado sin cambio). «Resuelto» solo llega con «hecho». El kit lo pinta; lo que hace falta es quién empuja cada estado.

**Cada cambio dice a qué comentario responde.** Sin pregunta, porque corrige el [punto 9](#f9): cada comentario lleva un identificador, y el subagente anota con el del comentario el cambio que registra; sf_proxy lo guarda por comentario. La página solo da «hecho» a un comentario cuando la versión nueva lo cita; una puesta al día que no cita ninguno (parcial o de otro cambio) se enseña como «otra puesta al día», sin cerrar nada y con lo que cambió.

| Quién empuja | Pros | Contras |
| --- | --- | --- |
| El mod, deduciéndolo de las herramientas del subagente (edita el .md, lanza el generador o la comprobación) | Automático, sin depender de la memoria de nadie; no toca la regla de que solo el principal abre páginas | Hay que saber qué subagente trabaja en qué documento; el mod lo sabe por la ruta que edita |
| El subagente, con una herramienta de estado propia | Puede decir lo que el mod no ve («leyendo», «preguntando») | Cambia la regla «solo el principal»; depende de que se acuerde |
| El subagente, escribiendo un archivo de estado que vigila sf_proxy | Sin herramienta nueva | Lo mismo de acordarse, y un archivo más que limpiar |

::: preguntas 1

### 1 · Quién cuenta a la página lo que hace el subagente {recomendada=A estado=decidida elegida=A} {: #p1}

Hoy el subagente no puede hablar con la página: la herramienta de páginas es solo del principal, y la página no sabe nada entre el aviso del principal y la regeneración, que pueden ser minutos.

Opción A
:   El mod lo deduce: cuando un subagente edita el .md de una página abierta, lanza su generador o su comprobación, la tarjeta pasa a «cambiando», «regenerando» o «comprobando».

Opción B
:   Una herramienta de estado para los subagentes, que solo cambia el estado de la tarjeta (amplía la regla de que solo el principal usa la de páginas).

Opción C
:   El subagente escribe un archivo de estado junto al documento, y sf_proxy lo lee.

Recomendación
:   **A.** No depende de que nadie se acuerde y no cambia quién habla con la página.

Decisión
:   **A** El mod lo deduce de las herramientas del subagente (decisión 510).

:::

### Un aviso que diga cuándo {: #m-estimacion}

El principal sabe el tamaño del cambio al encargarlo. Basta con que **su aviso lleve una estimación en rango** («unos 2 min», «5–10 min») y la página la ponga junto al reloj. Si se pasa, la tarjeta lo dice sin alarma («tarda más de lo previsto»).

::: preguntas 1

### 2 · Qué estimación lleva el aviso de Claude {recomendada=A estado=decidida elegida=A} {: #p2}

Hoy el aviso de Claude en la página es un texto libre, sin tiempo, y la página no cuenta lo que se lleva esperando.

Opción A
:   El principal da un rango por el tamaño del cambio (pequeño, unos 2 min; una sección, unos 5; varias, 10 o más), y la tarjeta enseña el reloj y avisa si se pasa.

Opción B
:   Sin estimación: solo el reloj en la tarjeta.

Opción C
:   Una estimación aprendida de los tiempos que sf_proxy ya registra, por tipo de documento y tamaño.

Recomendación
:   **A.** Da una expectativa desde el primer minuto; la C puede venir después, con datos.


Decisión
:   **A** El principal da un rango por el tamaño del cambio, y la tarjeta enseña el reloj y avisa si se pasa (decisión 503).
:::

### Un encargo rápido para los cambios pequeños {: #m-rapido}

Un cambio de una frase no necesita que un subagente nuevo lea todas las skills de documentos. Si el subagente de la tarea está vivo y parado, se le pasa a él, como hoy. Si no lo está, o está con otra cosa, **un subagente rápido con un encargo mínimo**: el .md, el cambio, respaldar, regenerar y una comprobación corta; la completa la hace después el de la tarea.

| Opción | Pros | Contras |
| --- | --- | --- |
| Subagente rápido, con un modelo rápido y el encargo mínimo | Del comentario al cambio, en 1–2 min | Dos agentes pueden tocar el mismo .md: el de la tarea lo sabe en su siguiente paso |
| El principal aplica él mismo el cambio de una frase | Lo más rápido | Rompe la regla de que el principal no edita; bloquea la conversación |
| Como hoy, siempre el de la tarea | Un solo dueño del documento | El arranque en frío se queda |

::: preguntas 1

### 3 · Quién aplica un cambio pequeño pedido desde la página {recomendada=A estado=decidida elegida=A} {: #p3}

Cuando el subagente de la tarea no está vivo, hoy se lanza uno nuevo que lee crear_documentos, la skill del tipo y el documento: de 1 a 3 min antes de cambiar una frase.

Opción A
:   Si el de la tarea no está vivo y parado, un subagente rápido con un encargo mínimo aplica el cambio y regenera; el de la tarea comprueba después.

Opción B
:   El principal aplica él mismo los cambios de una frase.

Opción C
:   Como hoy: siempre el subagente de la tarea.

Recomendación
:   **A.** Recorta el arranque sin que el principal edite.


Decisión
:   **A** Un subagente rápido con encargo mínimo si el de la tarea no está vivo y parado; el de la tarea comprueba después (decisión 504).
:::

### Atender las páginas primero {: #m-primero}

El propietario comenta con la página delante (decisión «Lo que pide un comentario de una página se resuelve en el momento», 478). Si el principal está a mitad de otra cosa, lo justo es que **delegue el comentario en cuanto lo vea**, entre dos herramientas, y siga después. La página lo cuenta: «en cola: Claude está con otra cosa» mientras no lo haya visto.

::: preguntas 1

### 4 · Qué hace el principal con un comentario que llega mientras trabaja {recomendada=A estado=decidida elegida=A} {: #p4}

Hoy el comentario espera a que el principal acabe lo que hace, y la página dice «Claude está con ello» aunque nadie lo haya leído.

Opción A
:   Las páginas primero: en cuanto lo ve, lo encarga y avisa, y sigue con lo suyo; la página dice «en cola» hasta entonces.

Opción B
:   Como hoy, al acabar lo que hace, pero con la página diciendo «en cola» mientras tanto.

Recomendación
:   **A.** El comentario pierde su contexto si espera; encargarlo cuesta segundos.


Decisión
:   **A** Las páginas primero: en cuanto lo ve, lo encarga y avisa, y sigue con lo suyo (decisión 505).
:::

### Regenerar antes, comprobar después {: #m-regenerar}

En la página, el cambio se ve cuando el HTML cambia. La regla de cada vuelta puede decirlo así: **tras el primer cambio del .md, regenerar ya**; después, comprobar con la tarjeta en «comprobando»; si la comprobación obliga a arreglar algo, se regenera otra vez y la página se pone al día de nuevo.

::: preguntas 1

### 5 · Cuándo ve el propietario un cambio pedido desde la página {recomendada=A estado=decidida elegida=A} {: #p5}

Hoy el subagente hace todo su trabajo (leer, respaldar, varios cambios, comprobar) y la página cambia cuando él regenera, a veces al final.

Opción A
:   Regenerar en cuanto el .md tiene el cambio, y comprobar después; si hay que arreglar, una segunda puesta al día.

Opción B
:   Comprobar antes de que la página lo vea: el subagente genera aparte y solo regenera el HTML cuando la comprobación pasa.

Recomendación
:   **A.** Lo que se comprueba es el aspecto, y el propietario prefiere ver el cambio ya; un fallo se arregla en la siguiente puesta al día.


Decisión
:   **A** Regenerar en cuanto el .md tiene el cambio y comprobar después; si hay que arreglar, otra puesta al día (decisión 506).
:::

### La página abierta desde otra copia {: #m-copia}

Lo mínimo, sin preguntar: que el aviso de Claude se busque por el nombre de la página (su ruta en el proyecto) y no por la ruta del archivo abierto, y que una página que no se pondrá al día lo diga («Esta es una copia de la rama…; ábrela desde Claude para verla cambiar»). Lo deseable: que el mod, cuando un subagente regenera ese documento en su worktree o en la carpeta del proyecto, le diga a sf_proxy que la página sirve ahora ese archivo, y la página se recarga en su sitio.

::: preguntas 1

### 6 · Qué pasa con una página abierta desde una copia que nadie regenera {recomendada=A estado=decidida elegida=A} {: #p6}

Abrir y Activar rama del panel abren una copia temporal, y el subagente de una tarea con worktree regenera en el suyo: la página abierta no cambia nunca y el aviso de Claude no le llega.

Opción A
:   El mod lleva la página al archivo que se regenera: al ver regenerar ese documento, cambia lo que sirve sf_proxy y la página se pone al día.

Opción B
:   Claude abre siempre la página desde la carpeta donde trabaja el subagente de su tarea, y el panel, desde la copia de trabajo cuando la rama está activa.

Opción C
:   Solo avisar en la página de que es una copia y no se pondrá al día.

Recomendación
:   **A.** Funciona venga de donde venga la página; la C va de todos modos, como red.


Decisión
:   **A** El mod lleva la página al archivo que se regenera; el aviso de «es una copia» sigue como red (decisión 507).
:::

## Decidido | Las seis respuestas del propietario | Decidido {#decidido}

| Nº | Decisión | Qué fija aquí |
| --- | --- | --- |
| 510 | El mod deduce lo que hace el subagente para contárselo a la página | [Pregunta 1](#p1): «cambiando», «regenerando» y «comprobando» salen de sus herramientas; sin herramienta nueva para subagentes |
| 503 | El aviso de Claude a una página lleva un rango de tiempo según el tamaño del cambio | [Pregunta 2](#p2): la estimación la da el principal; el kit enseña el reloj y avisa si se pasa |
| 504 | Un cambio pequeño lo aplica un subagente rápido si el de la tarea no está libre | [Pregunta 3](#p3): encargo mínimo; el de la tarea comprueba después |
| 505 | Las páginas primero: un comentario que llega mientras Claude trabaja se encarga y se avisa en el momento | [Pregunta 4](#p4): el principal lo delega entre dos herramientas y sigue |
| 506 | Un cambio pedido desde una página se regenera en cuanto está en el documento, y se comprueba después | [Pregunta 5](#p5): regenerar primero; arreglos en una segunda puesta al día |
| 507 | El mod lleva una página abierta al archivo que se regenera | [Pregunta 6](#p6): cambiar lo que sirve sf_proxy; el aviso de copia, como red |

## Por pieza | Qué cambia en cada parte de la SF | Por pieza {#piezas}

| Pieza | Qué cambia |
| --- | --- |
| Kit (comentarios.js, actualizar.js) | El comentario al que responde cada cambio; los siete estados y el reloj en la tarjeta; «Resuelto» solo con «hecho»; el aviso del principal no cierra el trabajo; ponerse al día sola mientras haya un comentario sin hecho, sin la ventana de 10 min; el aviso de copia que no se pondrá al día |
| sf_proxy y mod (sf_proxy.py, proxy.ts, register.tsx) | Estado por comentario, no solo avisos; «en cola» mientras el principal no lo ve; deducir «cambiando», «regenerando» y «comprobando» de las herramientas del subagente; no mandar «ha acabado» al acabar el turno del principal si hay un subagente con el encargo; avisos por nombre de página; llevar la página al archivo regenerado |
| Herramienta abrir_pagina | Un campo de estado (recibido, en ello, hecho) y otro de estimación junto al aviso |
| Orquestación | Las páginas primero; el aviso dice en qué va y cuánto tardará, y no es «hecho»; el encargo rápido para cambios pequeños; «hecho» lo da la regeneración o la respuesta final |
| Skills (crear_documentos, informe_deliberativa) | En cada vuelta pedida desde una página: regenerar antes de comprobar; el encargo mínimo del cambio rápido |

## Separar | Lo que toca a otra tarea | Separar {#separar}

Las tres primeras decisiones tocan la orquestación y coinciden con el que ya prepara la tarea «Que lo que pide un comentario de una página se resuelva en el momento» (502), en cola: el mismo punto de los mensajes desde una página. Conviene hacerlo de una vez.

::: tarjetas 1

### 1 · A la tarea de resolver los comentarios en el momento {: #a-502}

Se lleva
:   Las decisiones de las preguntas [2](#p2), [3](#p3) y [4](#p4) (503, 504 y 505), como pasos de esa tarea, que ya puede aplicarlas.

:::

## Tareas | Las tareas que salen | Tareas {#tareas}

| Tarea | Tipo | Pieza | Qué hace |
| --- | --- | --- | --- |
| Que la tarjeta de un comentario cuente en qué va | implementar | kit | Los siete estados con reloj, la estimación de la decisión 503 y el aviso de «tarda más de lo previsto»; «Resuelto» solo con «hecho»; ponerse al día mientras haya un comentario pendiente, sin la ventana de 10 min; el aviso de copia que no se pondrá al día. |
| Que cada cambio diga a qué comentario responde | corregir | kit y sf_proxy | Identificador por comentario; «hecho» solo cuando la versión nueva lo cita; una puesta al día ajena se enseña como tal, sin cerrar nada ([punto 9](#f9)). |
| Que sf_proxy lleve el estado de cada comentario | implementar | sf_proxy | Estado por comentario, no solo avisos; «en cola» mientras el principal no lo ve; estimación y estado en el campo de la herramienta abrir_pagina; avisos por nombre de página. |
| Que el mod cuente a la página lo que hace el subagente | implementar | mod | Decisión 510 ([pregunta 1](#p1)): deducir «cambiando», «regenerando» y «comprobando»; no mandar «ha acabado» al acabar el turno del principal si un subagente tiene el encargo. |
| Que la página abierta desde una copia llegue al archivo que se regenera | implementar | mod y sf_proxy | Decisión 507: al ver regenerar el documento en otro sitio, cambiar lo que sirve sf_proxy y recargar la página; el aviso de copia, como red. |
| Que lo que pide un comentario de una página se resuelva en el momento (502) | implementar | orquestacion | Ya existe; añade las decisiones 503 (estimación en el aviso), 504 (encargo rápido) y 505 (las páginas primero), y que el aviso no es «hecho». |
| Que cada vuelta pedida desde una página regenere antes de comprobar | corregir | orquestacion y skills (crear_documentos, informe_deliberativa) | Decisión 506, más el encargo mínimo del cambio rápido (504) y anotar el comentario al que responde cada cambio. |
| Actualizar Cómo funciona la Software Factory (463) | documentar | docs | Ya existe; añade el paso «Reflejar» con el texto del anexo, cuando estén hechas las anteriores. |

## Anexo | Texto propuesto para «Cómo funciona la Software Factory» | Anexo {#anexo}

Para «Documentos del proyecto», como tarjeta nueva, una vez hechas las tareas del kit, el mod y la copia (lo escribe su tarea «Actualizar…», con el OK del propietario):

> **Páginas que contestan en el momento**
> Un comentario o unas respuestas enviados desde una página abierta por sf_proxy llegan al chat como mensaje tuyo. La tarjeta del comentario cuenta en qué va, con un reloj: recibido, en cola si Claude está con otra cosa, en ello (con lo que Claude calcula que tardará), cambiando el documento, regenerando o comprobando, y hecho. Los pasos del subagente los deduce el mod de lo que hace, sin que nadie tenga que avisar. La página se pone al día sola en cuanto el documento se regenera, también si la abriste desde el panel, y destaca lo cambiado.
