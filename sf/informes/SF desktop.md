---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Todos tus proyectos en una ventana; // cada acción, en la sesión de su proyecto.
subtitulo: El planteamiento de SF desktop, la gestión multiproyecto de la SF fuera de las sesiones.
version: Versión 1.6 · 18/12/2026
estado: Decidido · Tarea 556
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de diseño
pie: Informe de la tarea «Diseñar SF desktop: la aplicación de escritorio que lleva la SF multiproyecto fuera de las sesiones» (556). Parte de las decisiones sobre la isla, el proxy único y las capas de la SF, del informe «La isla dinámica de la SF» y del panel de hoy (hooks del mod y «Cómo funciona el panel»). Recoge las respuestas del propietario de la Software Factory.
---
# SF desktop

> **Alcance**
> El planteamiento: la idea, la primera versión, la arquitectura, la tecnología y la planificación. La interfaz se diseña en otra tarea.

## La idea | La SF de todos los proyectos, en una ventana | La idea {#idea}

SF desktop es la aplicación de escritorio desde la que **gestionas todos tus proyectos de la SF a la vez**, tengan o no una sesión de Claude Code abierta: sus colas, sus tareas, sus propuestas y sus documentos, con las mismas acciones que el panel en los que tienen su sesión abierta. La abres desde la isla, que te da el pulso; en SF desktop decides y actúas.

El problema que resuelve es que hoy **la gestión vive dentro de cada sesión**. Para ver o mover una tarea hay que estar en el terminal de su proyecto, con su sesión abierta. Con varios proyectos, repasarlos todos obliga a ir de sesión en sesión, y un proyecto sin sesión no se ve.

Lo que no cambia: **cada acción se ejecuta en la sesión de su proyecto**, como hoy desde el panel. SF desktop es un frontal: no escribe ninguna cola ni habla con Claude directamente.

El objetivo final es **no usar directamente las sesiones de Claude Code** en los proyectos bajo la SF: se gestionan desde SF desktop, y las sesiones trabajan detrás.

## Qué hace la primera versión | Lo que verás, una funcionalidad por línea | Primera versión {#funcionalidades}

La primera versión hace **lo de esta lista, y nada más**. Cada funcionalidad es la del panel de hoy, llevada a todos los proyectos a la vez.

| Funcionalidad | Qué hace |
| --- | --- |
| Los proyectos | Una línea por proyecto de su lista: su nombre, si su sesión está abierta y unas cifras (en curso, listas para probar, lo que te espera); se añaden o quitan a mano |
| Las tareas de un proyecto | En curso, Pendientes, En observación y Cerradas, con sus pasos, su prueba y su subagente, como en el panel |
| Las acciones de una tarea | Las del menú de una tarea del panel (Activar rama, Cerrar, A observación, Descartar, «?», Paso +…), con los mismos dos clics en las que cierran o destruyen |
| Las propuestas | Verlas y pasarlas a tarea |
| Los documentos | El árbol de documentos de cada proyecto, para abrirlos conectados |
| Las órdenes del proyecto | Las de la cabecera del panel: publicar una versión, actualizar el plugin, el modo prueba y TURBO |
| [Añadir proyecto nuevo a la SF](#anadir) | Pide la carpeta y hace que una sesión de Claude Code en ella la incorpore |

## El panel de cada sesión | Lo que se queda en Claude Code | Panel {#panel}

Con SF desktop, **el panel deja la gestión**: las tareas, las propuestas y los documentos pasan a SF desktop. Se queda con lo que es de la sesión y solo puede estar en ella: la caja sobre el prompt, lo que el mod dice a Claude (las reglas, lo cambiado, los avisos de subagentes), una sola sesión con la SF por proyecto y el control de un proyecto por sesión.

El panel no muestra ningún proyecto que no esté bajo la SF, **salvo para ofrecer incorporarlo**: en una carpeta fuera de la SF, solo ofrece incorporarla, como hoy. Incorporar se puede empezar también desde SF desktop ([Añadir un proyecto nuevo](#anadir)).

## La arquitectura | Un frontal, cliente de sf_proxy | Arquitectura {#arquitectura}

SF desktop es **un cliente de escritorio de sf_proxy**, como la isla. La SF queda en tres capas: las sesiones de Claude Code, cada una con su mod; sf_proxy, el proxy único que las une; y los dos clientes de escritorio, la isla y SF desktop. **SF desktop habla con las sesiones solo a través de sf_proxy.** sf_proxy se diseña aparte, en su propio informe.

![](diagramas/sf-desktop-piezas.diagrama)

### Cómo se hablan {: #hablan}

Una acción sale de SF desktop, va por sf_proxy a la sesión de su proyecto, y su mod **la ejecuta como si la hubieras pulsado en su panel**: las que son órdenes de la cola, con la cola; las que piden criterio, como encargo a Claude. El resultado vuelve por el mismo camino y SF desktop lo enseña.

SF desktop lee el estado de cada proyecto del disco, con la orden de la cola y **sin escribirla**; la sesión avisa por sf_proxy cuando cambia, y SF desktop la vuelve a leer.

### Sin sesión abierta {: #sin-sesion}

Un proyecto sin sesión **solo se mira**: su cola se lee del disco y se consulta, y sus botones se apagan. No se guarda ninguna acción para después.

### Qué proyectos enseña {: #proyectos}

SF desktop **guarda su lista de proyectos**: entra solo cada proyecto que abre una sesión con la SF, sigue en la lista aunque la sesión se cierre, y se añaden o quitan a mano.

### Añadir un proyecto nuevo {: #anadir}

«Añadir proyecto nuevo a la SF» pide la carpeta, **abre un terminal con Claude Code en ella** y su panel ofrece incorporarla, como hoy en una carpeta fuera de la SF. Si en algún sistema no sabe abrir el terminal, como en algún Linux, da la orden lista para copiar. Al acabar, el proyecto entra solo en la lista, porque ya abre sesión con la SF.

## La tecnología | Python y pywebview, en Windows, macOS y Linux | Tecnología {#tecnologia}

SF desktop se hace **con la misma tecnología que la isla y funciona en Windows, macOS y Linux**: Python con pywebview, una ventana con su interfaz en HTML, con el estilo de los documentos de la SF, que viaja en el plugin como código. Es una ventana normal, no transparente ni siempre encima, así que no pide las comprobaciones de la isla. No arranca con el sistema: se abre cuando hace falta. Comparte con la isla el paquete de Python y el camino a sf_proxy.

### En cada sistema {: #sistemas}

pywebview dibuja la ventana con el navegador del sistema. **La interfaz y el código son los mismos en los tres**; cambia lo que hay debajo y cómo se instala.

| | Windows | macOS | Linux |
| --- | --- | --- | --- |
| La ventana | WebView2, que trae Windows 11 | WKWebView, con PyObjC | WebKit2GTK 2.22 o posterior; Qt si GTK no está instalado |
| Lo que se instala | pywebview, con pip | pywebview y PyObjC, con pip | pywebview con pip, y los paquetes de GTK del sistema |
| Python | El que ya usa el mod: `python` o `py` | `python3`, como el mod | `python3`, como el mod |
| El acceso | En el menú Inicio | Una aplicación mínima en Aplicaciones | Un lanzador `.desktop` en el menú de aplicaciones |

Lo demás es **igual en los tres**:

- **Cómo la lanza la isla:** con el mismo Python, como proceso aparte.
- **Una sola instancia:** un bloqueo en la carpeta de datos de la SF del usuario. Si ya hay una abierta, la nueva le pide que pase al frente y se cierra.
- **Las rutas:** la cola de cada proyecto en su carpeta `.sf/`, leída con la orden de la cola; la lista de proyectos, en la carpeta de datos de la SF. Sin rutas propias de un sistema.
- **El acceso** se instala con el OK del propietario, como el de la isla.

### Limitaciones {: #limitaciones}

- **Linux pide paquetes del sistema** para GTK, que se instalan con el gestor de la distribución y permiso de administrador. La SF dice cuáles faltan y no los instala sola.
- **Traer la ventana al frente** puede no funcionar en Linux con Wayland, que no deja a una aplicación tomar el foco: la ventana avisa en su icono.
- **La primera versión de la isla se prueba en Windows** y deja fuera macOS. Donde no haya isla, SF desktop se abre desde su acceso.
- **Probarla en macOS y Linux** pide un equipo de cada uno, o una máquina virtual para Linux.

## Cuándo se construye | Detrás del proxy único | Construcción {#construccion}

SF desktop **se construye en cuanto el proxy único tenga su primera versión**, sin esperar a la isla: sin el proxy no llega a las sesiones, y la isla no le hace falta. La isla añade su botón para lanzarlo cuando exista. Esa primera versión del proxy tiene que cubrir lo que pide SF desktop ([Separar](#separar)).

## Separar | Lo que es de otras tareas | Separar {#separar}

::: tarjetas 1

### Al proxy único {: #a-tarea-555}

Lo que SF desktop necesita del proxy único, para que su primera versión lo cubra: saber qué sesiones hay abiertas y de qué proyecto; llevar una acción a una sesión y traer su resultado; y avisar cuando cambia la cola de un proyecto. Cómo lo hace es de «Diseñar el proxy único de la SF» (555).

:::

## Planificación | Las tareas, en orden y con su tamaño | Planificación {#tareas}

La planificación tiene **dos tramos**. El diseño de la interfaz empieza ya, en paralelo a la versión 1 del proxy único, que es de su propia tarea. Todo lo que toca sf_proxy espera a esa versión 1 (decisión 548) y va en serie: el mod, construir SF desktop, el panel y los documentos. **Construir SF desktop es la tarea grande** y la que espera a las dos ramas.

![](diagramas/sf-desktop-plan.diagrama)

| Orden | Tarea | Tipo y tamaño | Depende de | Entrega | Cómo se prueba |
| --- | --- | --- | --- | --- | --- |
| Antes | Terminar la versión 1 del proxy único (555) | implementar | Su propia tarea | Las sesiones abiertas y su proyecto, las acciones con su resultado y el aviso de cambio de la cola | La suya |
| 1 · ya, en paralelo al proxy | Diseñar la interfaz de SF desktop | diseñar · mediana | Este informe | Las pantallas, los estados, los textos y los bocetos, con sus criterios de aceptación, en su propio informe, con `sf:diseno_interfaz` | Revisión del propietario sobre los bocetos |
| 2 | Que el mod ejecute las acciones que llegan por sf_proxy | implementar · mediana | La versión 1 del proxy | El mod recibe cada acción de una tarea o del proyecto, la ejecuta como el panel y devuelve el resultado | Un cliente de prueba sin ventana manda cada acción a una sesión de prueba: la cola cambia como con el panel y el resultado vuelve |
| 3 | Construir SF desktop | implementar · grande | 1 y 2 | La primera versión de este informe en Windows, macOS y Linux, con su acceso, una sola instancia y «Añadir proyecto nuevo a la SF» | Dos proyectos, uno con sesión y otro sin ella: cada acción de punta a punta y los botones apagados sin sesión; y añadir una carpeta de prueba hasta verla en la lista: el terminal se abre con Claude Code en ella en Windows (Windows Terminal y la consola), en macOS (Terminal) y en Linux (el terminal por defecto), y, sin terminal que abrir, sale la orden para copiar. En los tres sistemas (en Linux, con GTK y con Qt) |
| 4 | Que el panel deje la gestión | implementar · pequeña | 3 | El panel solo con lo de la sesión; en una carpeta fuera de la SF, solo la oferta de incorporarla | Las pruebas del panel; en una sesión, las tareas, las propuestas y los documentos ya no salen en el panel y sí en SF desktop |
| 5 | SF desktop en los documentos de la SF | documentar · pequeña | 3 y 4 | «Cómo funciona la Software Factory», «Cómo funciona el panel» y el arranque | Revisión del propietario |

## Anexo | Decisiones tomadas | Decidido {#decidido}

| Nº | Decisión | Qué fija aquí |
| --- | --- | --- |
| 521 | La isla de la SF se construye con Python y pywebview | La misma tecnología para SF desktop |
| 526 | La isla es el frontal de la cola y del panel, y convive con el panel | Las acciones se ejecutan en la sesión de cada proyecto, y el panel convive |
| 538 | La primera versión de la isla es la isla del equipo | Un solo cliente para todas las sesiones, como SF desktop |
| 539 | La isla se construye cuando el proxy único tenga su primera versión | SF desktop espera también al proxy único |
| 540 | La isla da el pulso y lanza la SF multiproyecto, una aplicación de escritorio aparte | Crea SF desktop y le pasa el frontal de la cola y del panel |
| 541 | Las piezas de la SF: Claude Code, sf_proxy, la isla y SF desktop | Las tres capas y que SF desktop habla con las sesiones solo por sf_proxy |
| 543 | SF desktop solo mira los proyectos sin sesión abierta | [Sin sesión abierta](#sin-sesion) |
| 544 | SF desktop lee el estado del disco y la sesión le avisa de los cambios | [Cómo se hablan](#hablan) |
| 545 | SF desktop lleva su propia lista de proyectos | [Qué proyectos enseña](#proyectos) |
| 546 | SF desktop lleva también las órdenes que no son de una tarea | Las órdenes del proyecto, en la [primera versión](#funcionalidades), y el objetivo de [La idea](#idea) |
| 547 | Con SF desktop, el panel deja la gestión | [El panel de cada sesión](#panel) |
| 548 | SF desktop se construye tras el proxy único, sin esperar a la isla | [Cuándo se construye](#construccion) |
| 557 | SF desktop funciona en Windows, macOS y Linux | [La tecnología](#tecnologia), en los tres sistemas |
| 566 | En Linux, SF desktop dibuja su ventana con GTK, y con Qt si falta GTK | La ventana en Linux, en [En cada sistema](#sistemas) |
| 568 | Un proyecto nuevo se incorpora a la SF desde el panel o desde SF desktop | [Añadir un proyecto nuevo](#anadir) y la excepción del [panel](#panel); matiza la 547 |
| 573 | SF desktop abre solo la sesión que incorpora una carpeta nueva | Cómo se abre la sesión que incorpora, en [Añadir un proyecto nuevo](#anadir) |

No queda **ninguna pregunta abierta**; salen **cinco tareas**, en la [planificación](#tareas), y una separación.

::: preguntas 2 plegables

### 1 · Qué pasa con una acción en un proyecto sin sesión abierta {recomendada=A estado=decidida elegida=C} {: #p1}

Las acciones del panel las ejecuta hoy la sesión de su proyecto, y solo ella escribe su cola. SF desktop ve también los proyectos sin sesión. Hay que decidir qué hace un botón de una tarea de un proyecto cuyo Claude Code no está abierto.

Opción A
:   La acción queda pendiente, a la vista en SF desktop, y se entrega cuando se abra la sesión; un botón «Abrir sesión» abre Claude Code en la carpeta del proyecto.

Opción B
:   SF desktop ejecuta él mismo las acciones que son órdenes de la cola; solo esperan las que piden a Claude.

Opción C
:   Sin sesión, solo se mira: los botones se apagan.

Recomendación
:   **A.** Mantiene que cada acción se ejecute en la sesión de su proyecto y que la cola tenga un solo escritor, y no deja al propietario sin respuesta.

Decisión
:   **C**: sin sesión, solo se mira y los botones se apagan (decisión 543).

### 2 · De dónde lee SF desktop el estado de cada proyecto {recomendada=A estado=decidida elegida=A} {: #p2}

Cada proyecto guarda su cola en su carpeta, y la orden de la cola ya la da en JSON. El panel la lee hoy del disco. SF desktop tiene que verla también con la sesión cerrada.

Opción A
:   Del disco, con la orden de la cola de cada proyecto, solo para leer; la sesión avisa de los cambios por sf_proxy.

Opción B
:   Todo por sf_proxy, que la lee por él y se la da, haya sesión o no.

Recomendación
:   **A.** Funciona sin sesión y sin cargar a sf_proxy con más trabajo; la cola es la fuente y escribirla sigue siendo solo de su sesión.

Decisión
:   **A**: sin sesión, la cola solo se puede consultar (decisión 544).

### 3 · Cómo sabe SF desktop qué proyectos hay {recomendada=A estado=decidida elegida=A} {: #p3}

Un proyecto de la SF es una carpeta con su configuración de la SF. No hay hoy una lista de todos los proyectos del equipo: cada sesión solo conoce el suyo.

Opción A
:   Su propia lista: entra cada proyecto que abre una sesión, y se añaden o quitan a mano.

Opción B
:   Busca los proyectos de la SF en las carpetas que le indiques.

Recomendación
:   **A.** No recorre el disco y se llena sola con el uso; añadir a mano cubre el proyecto que aún no ha tenido sesión.

Decisión
:   **A** (decisión 545).

### 4 · Si la primera versión lleva las órdenes que no son de una tarea {recomendada=A estado=decidida elegida=B} {: #p4}

El panel tiene, además de las órdenes de cada tarea, botones en su cabecera: publicar una versión del proyecto, actualizar el plugin de la SF, el modo prueba y el modo rápido de Claude. Funcionan hoy, y solo desde la sesión de su proyecto.

Opción A
:   Fuera de la primera versión: siguen en el panel, y SF desktop se centra en las tareas.

Opción B
:   Dentro: SF desktop las lleva también, ejecutadas en la sesión de cada proyecto.

Recomendación
:   **A.** Son pocas, se usan desde la sesión en la que se trabaja y no hacen falta para repasar todos los proyectos.

Decisión
:   **B**: el objetivo final es no usar directamente las sesiones de Claude Code en los proyectos bajo la SF (decisión 546).

### 5 · Qué hace el panel cuando exista SF desktop {recomendada=A estado=decidida elegida=B} {: #p5}

Hoy el panel, dentro de Claude Code, enseña la cola del proyecto y lanza sus acciones. SF desktop hará lo mismo para todos los proyectos a la vez, desde fuera.

Opción A
:   El panel sigue entero en la primera versión; se revisa qué deja cuando SF desktop haya madurado.

Opción B
:   El panel deja la gestión (el bloque de tareas, las propuestas y los documentos) y se queda con lo de la sesión: la cabecera, las tareas en curso y la caja.

Recomendación
:   **A.** Mientras SF desktop madura, el panel es la vía que ya funciona; quitarle cosas antes es arriesgar el trabajo de cada día.

Decisión
:   **B**: el panel no muestra ningún proyecto que no esté bajo la SF (decisión 547).

### 6 · Si SF desktop espera a la isla {recomendada=A estado=decidida elegida=A} {: #p6}

La isla y SF desktop esperan los dos a la primera versión del proxy único. La isla lanza SF desktop, pero SF desktop no necesita la isla para funcionar.

Opción A
:   SF desktop se construye tras el proxy único, sin esperar a la isla; la isla añade su botón cuando exista.

Opción B
:   Después de la isla, para lanzarla desde ella desde el principio.

Recomendación
:   **A.** No depende de la isla, y así la gestión de todos los proyectos llega antes.

Decisión
:   **A** (decisión 548).


### 7 · Con qué dibuja la ventana en Linux {recomendada=A estado=decidida elegida=A} {: #p7}

En Linux, pywebview no elige solo: hay que decirle si dibuja la ventana con GTK o con Qt. En Windows y macOS no hay que elegir. Hoy la SF no tiene ninguna ventana propia en Linux.

Opción A
:   GTK, y Qt si GTK no está instalado.

Opción B
:   Solo Qt, instalado con pip: no pide paquetes del sistema, pero añade unos cientos de MB.

Recomendación
:   **A.** GTK y su WebKit vienen en la mayoría de los escritorios de Linux, y es lo más ligero; Qt cubre los que no lo traen.

Decisión
:   **A**: GTK, y Qt si GTK no está instalado (decisión 566).


### 8 · Cómo abre SF desktop la sesión que incorpora la carpeta {recomendada=A estado=decidida elegida=A} {: #p8}

Para incorporar una carpeta hace falta una sesión de Claude Code en ella: su panel ofrece la incorporación y la hace. SF desktop no habla con Claude directamente, y hoy ninguna pieza de la SF abre un terminal. Abrirlo cambia en cada sistema: Windows Terminal o la consola en Windows, la aplicación Terminal en macOS y el terminal por defecto en Linux, que varía con la distribución.

Opción A
:   SF desktop abre un terminal con Claude Code en esa carpeta; si no encuentra cómo, como en algún Linux, se lo pide al propietario con la orden lista para copiar.

Opción B
:   Siempre se lo pide al propietario: le enseña la carpeta y la orden, y espera a que la sesión aparezca.

Recomendación
:   **A.** Es un clic en los casos comunes, y el caso que falla sigue funcionando con la orden para copiar.

Decisión
:   **A** (decisión 573).

:::
