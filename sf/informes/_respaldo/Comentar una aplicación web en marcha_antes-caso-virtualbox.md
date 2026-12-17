---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Señalas un elemento de tu aplicación y escribes qué cambiar; // Claude lo cambia y la pantalla se pone al día sola, sin recargar.
subtitulo: Cómo puede sf_proxy envolver el frontal React de un proyecto en desarrollo, en la misma máquina, para comentarlo como un documento y ver el cambio al momento.
version: Versión 1.0 · 17/12/2026
estado: Propuesta · Tarea 549
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de diseño
pie: Informe de la tarea «Comentar la interfaz de una aplicación web en marcha con sf_proxy» (549). Parte del código de sf_proxy (tools/sf_proxy.py), del mod (hooks/proxy.ts) y del kit de comentarios (kit_documentos/comentarios.js) de la SF, del frontal y el nginx de ReHuse, y de Vite 5.4 y React 18 instalados en otro proyecto del equipo. Espera la decisión del propietario de la Software Factory.
---
# Comentar una aplicación web en marcha

> **Alcance**
> Solo para el desarrollo y en local: la aplicación corre en la misma máquina que Claude, directamente o en contenedores Docker de esa máquina. Primero, frontales React con Vite y React Fast Refresh; otros frameworks y las aplicaciones sin servidor de desarrollo quedan para después. Nada de producción, servidores remotos ni acceso desde otras máquinas.

## Resumen | Un retoque de interfaz en caliente, de punta a punta | Resumen {#resumen}

Se propone que **sf_proxy se ponga delante del servidor de desarrollo de la aplicación** (Vite, en la máquina o en un contenedor), en un puerto suyo para cada aplicación, y que le meta al servirla el kit de comentarios. El propietario abre la aplicación desde Claude, entra con su usuario como siempre, señala un elemento con Ctrl+Mayús+clic y escribe «esto más pequeño». El comentario llega al chat como los de un documento, con la pantalla (la ruta), el elemento, su texto, el componente React y su archivo. Claude cambia el código, Vite manda la actualización por su websocket, que pasa por sf_proxy, y **React Fast Refresh cambia el componente sin recargar la página ni perder el estado ni la sesión**. sf_proxy ve pasar esa actualización y el comentario pasa solo a «Resuelto».

Se apoya en lo que ya hay: sf_proxy sirve páginas con un token, recoge sus peticiones y las pasa al chat por el mod; el kit sabe enviar un comentario con su sitio, guardarlo sin conexión y enseñar la respuesta de Claude. Lo nuevo es el **modo aplicación** de sf_proxy (reenviar en vez de servir un archivo, websockets incluidos), una versión del kit para aplicaciones y la forma de encontrar el componente en el árbol de React. Al ser solo local, no hacen falta certificados válidos ni acceso desde fuera.

Quedan **seis preguntas abiertas**, cada una junto a lo que pregunta, y salen **cinco tareas**. La que más condiciona es dónde se hace el cambio: el servidor de desarrollo tiene que ver la carpeta en que Claude edita.

![](diagramas/ciclo-retoque.diagrama)

## Lo que hay hoy | sf_proxy, el kit y una aplicación real, comprobados | Lo que hay {#lo-que-hay}

**sf_proxy solo sabe servir archivos `.html` de la SF**, y está pensado para eso. Se comprobó en su código (`tools/sf_proxy.py` y `hooks/proxy.ts`): cada página se registra con un token y se sirve en `http://127.0.0.1:<puerto>/p/<token>/<ruta>`, con `window.SF` en un script en línea; sus peticiones van a `/api/…` y su estado a `/sf/estado`, y rechaza todo lo demás. No reenvía nada a otro servidor ni sabe de websockets. Una aplicación no cabe así: sus rutas empiezan en `/`, sus llamadas van a su propio `/api` y su recarga en caliente es un websocket.

::: tarjetas 2 plegables

### sf_proxy: un servidor de páginas con token {color=turquesa icono=codigo}

Python estándar, un hilo por petición, solo en `127.0.0.1`. Comprueba `Host`, `Origin` y `Sec-Fetch-Site`, numera las peticiones y limita el ritmo. Cada página se reconoce por la fecha y el tamaño de su archivo (`version`), y la página que pregunta por `/sf/estado` ve cuándo cambia. La herramienta del mod `mcp__sf__abrir_pagina` la registra y abre el navegador; con `aviso`, le manda un texto.

### El kit de comentarios, hecho para documentos {color=turquesa icono=documento}

`comentarios.js` abre la ventana con Ctrl+Mayús+clic, guarda lo no enviado en el navegador y lo reenvía al reconectar, y enseña la respuesta de Claude junto a cada comentario («En curso», «Resuelto»). Pero **describe el sitio con la estructura de un documento**: sección, tarjeta, diagrama, párrafo. Su lista va en la columna de herramientas del documento, que una aplicación no tiene, y su estilo entraría en conflicto con el de la aplicación.

### ReHuse, el primer caso real {color=aviso icono=aviso}

Su web en `https://localhost` es **el frontal ya compilado**, servido por nginx en Docker con un certificado propio: no tiene recarga en caliente, y ver un cambio pide reconstruir la imagen. Su nginx pone una CSP estricta (`script-src 'self'`), así que un script en línea metido en la página no correría. Su sesión es un token en la memoria de la web y una cookie de refresco `HttpOnly`, `Secure`, `SameSite=Strict` con ruta `/api/auth/refresh`. Su frontal es React 19 con Vite y React Router, y llama a `/api` en su propio origen. Para el ciclo en caliente hace falta su `npm run dev`.

### Vite y React, lo que dan {color=info icono=lupa}

Comprobado en Vite 5.4 instalado en otro proyecto del equipo: su cliente abre el websocket de la recarga en el **mismo host y puerto que la página** (salvo que el proyecto fije otro), con un token propio en la dirección, y el servidor acepta solo los `Host` de localhost o de su lista. React cuelga de cada elemento de la página su nodo interno (`__reactFiber$…`), con el componente que lo pinta y sus padres. **React 19 ya no guarda el archivo y la línea de cada elemento** (`_debugSource`, que React 18 sí tiene); guarda la pila de llamadas de quien lo creó (`_debugStack`), que en desarrollo nombra el archivo del componente.

:::

## La propuesta | sf_proxy delante del servidor de desarrollo | Propuesta {#propuesta}

Para una aplicación, sf_proxy abre **un puerto propio** y reenvía todo a su servidor de desarrollo, cambiando solo lo necesario; lo suyo va bajo `/__sf/`, que ninguna aplicación usa. Así la aplicación vive en la raíz de su origen, como espera React Router, y su `/api` no choca con el de la SF.

| Qué | Cómo lo resuelve sf_proxy |
| --- | --- |
| Rutas de la SPA | Todas pasan tal cual al servidor de desarrollo, que devuelve su `index.html` en cualquier ruta; recargar en `/pacientes/12` funciona. |
| Llamadas a `/api` | Pasan igual; el servidor de desarrollo las manda a la API (en ReHuse, `server.proxy` de Vite hacia el nginx o el contenedor de la API). |
| Websocket de la recarga | Se reconoce la cabecera `Upgrade`, se abre la conexión con el servidor de desarrollo y se pasan los bytes en los dos sentidos. Los mensajes de Vite hacia la página (`update`, `full-reload`) se leen al pasar: cada uno cuenta como versión nueva. |
| HTTPS y certificado propio | Hacia la aplicación, solo destinos de la propia máquina (`localhost`, `127.0.0.1`, `::1`, o el puerto publicado de un contenedor), y con un certificado propio se acepta sin verificarlo: solo es local. Hacia el navegador, `http://127.0.0.1`, que el navegador ya trata como seguro. |
| Cabeceras | `Host` y `Origin` pasan a los de la aplicación (Vite y la API los aceptan); `Location` de una redirección vuelve al puerto de sf_proxy; se quita `Strict-Transport-Security`; la CSP, si la hay, admite el script del kit. |
| Inicio de sesión y cookies | Los de la aplicación, en el origen de sf_proxy: el propietario entra una vez. El puerto de cada aplicación se guarda y se repite, para que la sesión siga en la próxima apertura. Si el navegador rechazara una cookie `Secure` en `http://127.0.0.1`, sf_proxy le quitaría esa marca. |
| El kit | En el HTML de la página, como `<script src="/__sf/kit.js">`, que la CSP `'self'` admite. El token de la SF va en una cookie de `/__sf/` que pone la dirección de entrada (`/__sf/entrar?t=…`), no en la página: los scripts de la aplicación no lo ven. |

**Docker en la misma máquina** no cambia nada para sf_proxy: el destino es el puerto publicado en `localhost`. Lo que sí pide es que el servidor de desarrollo vea los cambios: el código del frontal montado como volumen y, si el código está en un disco de Windows y el contenedor en Linux (WSL 2 o Docker Desktop), **Vite con sondeo de archivos** (`server.watch.usePolling`), porque los avisos de cambio no cruzan de un sistema a otro.

### Cómo se mete el kit en la aplicación

El proxy es lo único que no toca el proyecto, pero es la pieza más compleja. Las alternativas se valoraron así:

::: tarjetas 3

### Proxy inverso de sf_proxy {color=turquesa icono=rama pregunta=p1 opcion=A}

Sirve a cualquier frontal sin cambiar nada del proyecto, y conserva la seguridad de hoy (token, solo local, numeración). Lleva más código: websockets, reescritura de cabeceras y una CSP que respetar.

### Plugin de Vite de la SF {color=naranja icono=codigo pregunta=p1 opcion=B}

Una línea en `vite.config` del proyecto mete el kit y marca cada elemento con su archivo. Es la recarga de Vite sin intermediarios, pero cambia el proyecto, solo vale para Vite, y la página tendría que hablar con sf_proxy desde otro origen, que hoy lo prohíbe a propósito.

### Extensión del navegador {color=frambuesa icono=documento pregunta=p1 opcion=C}

Comenta cualquier página sin proxy ni cambios, y la CSP no la para. Pero hay que instalarla y mantenerla en cada navegador, y no ve el código fuente. Un marcador con script (bookmarklet) lo bloquea la CSP de ReHuse.

:::

::: preguntas 1 plegables

### 1 · Cómo se mete el kit de comentarios en la aplicación {recomendada=A} {: #p1}

Para comentar una pantalla de la aplicación, el kit de comentarios de la SF tiene que estar dentro de la página. Hoy sf_proxy solo sirve archivos HTML de la SF, nunca una aplicación en marcha. Hay que elegir por dónde entra el kit.

Opción A
:   sf_proxy hace de proxy inverso, en un puerto por aplicación, y mete el kit al servir la página. El proyecto no cambia.

Opción B
:   Un plugin de Vite de la SF que el proyecto añade a su configuración, solo en desarrollo, y que mete el kit y marca los elementos con su archivo.

Opción C
:   Una extensión del navegador de la SF que mete el kit en cualquier página.

Recomendación
:   **A.** No toca el proyecto, sirve también con Docker y aprovecha la conexión y la seguridad de sf_proxy; el plugin puede venir después solo para el archivo y la línea (ver la pregunta siguiente).

:::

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

El mensaje que llega al chat sigue la forma del de un documento: «Comentario desde la aplicación «ReHuse web», pantalla `/pacientes/12`, en «botón: Guardar» (`BotonGuardar` en `src/components/BotonGuardar.tsx`, dentro de `FormularioPaciente`)», el texto del propietario, el texto cercano y la referencia del comentario para contestar en la página. Para señalar bien en una aplicación, donde un botón son tres `div` anidados, el kit añade un **modo comentar**: al pasar el ratón resalta el elemento, como el inspector del navegador, y Alt+↑ sube al contenedor.

::: preguntas 1 plegables

### 2 · Cómo se encuentran el componente y su archivo {recomendada=A} {: #p2}

Para que Claude cambie lo que el propietario señala, el comentario debe decir en qué archivo está. React 19, el de ReHuse, ya no guarda el archivo y la línea de cada elemento; solo la pila de llamadas de quien lo creó, que en desarrollo nombra el archivo.

Opción A
:   Del árbol de React en desarrollo, sin tocar el proyecto: la cadena de componentes y el archivo de su pila, junto al selector y el texto.

Opción B
:   Además, un plugin de Vite de la SF que marca cada elemento con su archivo, línea y columna exactos; el proyecto lo añade a su configuración de desarrollo.

Opción C
:   Solo el selector, el texto y la ruta; Claude busca en el código.

Recomendación
:   **A.** Basta para encontrar el componente en un proyecto normal sin cambiarlo; si en la práctica falla, el plugin de B se añade como tarea aparte.

:::

## Ver el cambio al momento | La recarga en caliente y el estado del comentario | En caliente {#en-caliente}

**Con Vite y React Fast Refresh, la página no se recarga**: al guardar Claude un componente, Vite manda por el websocket el módulo nuevo y React cambia solo ese componente, conservando su estado, la ruta y la sesión. El kit no es un módulo de Vite, así que la actualización no lo toca: la ventana de comentar, la lista y lo escrito siguen donde estaban.

**A veces Vite recarga la página entera**: al cambiar un archivo que no es un componente (un módulo que exporta otras cosas, la configuración, un CSS global en algunos casos). Entonces se pierde el estado de React, pero no la ruta, que está en la dirección, ni la sesión, que vuelve con la cookie de refresco. El kit guarda sus comentarios en el navegador con la clave de la aplicación (no de la ruta), y el texto que se estaba escribiendo, en la sesión de la pestaña: tras la recarga, todo vuelve.

**«Resuelto» cuando el cambio ya se ve.** Hoy un comentario pasa a «Resuelto» cuando la página aplica la versión nueva de su archivo. En una aplicación, sf_proxy cuenta como versión nueva cada mensaje `update` o `full-reload` de Vite que pasa por el websocket, y el kit, que pregunta por el estado cada pocos segundos, pasa a «Resuelto» lo que estaba «En curso» desde antes de esa versión, con una marca en el elemento comentado si sigue en la pantalla. Así se ve el resultado junto al comentario. Decir a qué comentario responde cada cambio es de la tarea «Que cada cambio de una página diga a qué comentario responde» (529), y guardar el estado de cada comentario en sf_proxy, de «Que sf_proxy lleve el estado de cada comentario» (530): este diseño las aprovecha cuando estén.

> [!aviso]
> Si el proyecto fija otro puerto para el websocket de Vite (`server.hmr.clientPort`, habitual en Docker), la recarga sigue funcionando, pero va directa y sf_proxy no la ve: el comentario solo pasa a «Resuelto» con el aviso de Claude. El modo aplicación lo detecta y lo dice al abrir.

### Dónde y quién hace el cambio

**El servidor de desarrollo solo ve la carpeta en la que corre.** Si el cambio se hace en un worktree aparte, como las tareas de código de la SF, la pantalla no cambia hasta que se fusiona. Para ver el cambio al momento, el código que edita Claude y el que sirve Vite tienen que ser el mismo.

::: preguntas 2 plegables

### 3 · En qué rama y carpeta se hacen los retoques {recomendada=A} {: #p3}

En la SF, cada cambio de código va en la rama de su tarea, a menudo en un worktree aparte. Pero el servidor de desarrollo solo ve la carpeta en la que corre: si el cambio va a otra, la pantalla no cambia hasta fusionarlo.

Opción A
:   Una tarea de retoques de interfaz por sesión, con su rama activa en la carpeta del proyecto donde corre el servidor de desarrollo; cada comentario es un paso, y se cierra como cualquier tarea.

Opción B
:   Un worktree por comentario, cada uno con su propio servidor de desarrollo y su puerto, y la pantalla abierta pasa al nuevo.

Opción C
:   Los retoques van directos a develop, sin tarea ni rama.

Recomendación
:   **A.** Es la única que da el cambio al momento sin un servidor por comentario, y mantiene la rama, el historial y el cierre de la SF.

### 4 · Quién aplica cada retoque {recomendada=A} {: #p4}

Hoy el agente principal no cambia código: lo delega en un subagente por tarea, que tarda en arrancar y leer. Para un «esto más pequeño», esa espera rompe la sensación de cambio al momento.

Opción A
:   El principal aplica en el momento los retoques pequeños (un archivo, estilo o texto, sin lógica) y delega en un subagente lo demás.

Opción B
:   Siempre un subagente, como hoy; la pantalla se pone al día cuando acaba.

Recomendación
:   **A.** El objetivo es ver el cambio al momento; el límite de lo pequeño se escribe en la orquestación y lo demás sigue el camino de siempre.

:::

## Abrir la aplicación | Cómo se lanza y cómo se abre desde Claude | Abrir {#abrir}

La aplicación se abre como un documento: Claude llama a la herramienta del mod con la dirección del servidor de desarrollo (`http://localhost:5173`), sf_proxy abre o reutiliza el puerto de esa aplicación y el navegador va a `http://127.0.0.1:<puerto>/__sf/entrar?t=…`, que deja la cookie de la SF y salta a la ruta pedida. Las aplicaciones de un proyecto se anotan en `.sf/proyecto.json` con su nombre, su dirección y, si se quiere, cómo se arranca, para abrirlas por su nombre («ReHuse web»).

::: preguntas 2 plegables

### 5 · Quién arranca el servidor de desarrollo {recomendada=A} {: #p5}

Para el ciclo en caliente tiene que estar en marcha el servidor de desarrollo del frontal (`npm run dev`, o su contenedor). Hoy en ReHuse no lo hay: su web es la compilada en nginx.

Opción A
:   Lo arranca el propietario, o el script de su proyecto; la SF solo lo envuelve y, si no responde, dice cómo arrancarlo.

Opción B
:   La SF lo lanza con la orden anotada en el proyecto, como hijo de la sesión, y lo para al cerrarla.

Recomendación
:   **A.** Cada proyecto lo arranca a su manera (Docker, WSL, variables); empezar sin lanzarlo evita procesos huérfanos, y B puede venir después si se echa en falta.

### 6 · Con qué herramienta se abre la aplicación {recomendada=A} {: #p6}

Claude abre hoy las páginas conectadas con la herramienta del mod `mcp__sf__abrir_pagina`, con la ruta de un `.html`; con «aviso», manda un texto a la página abierta. Una aplicación se abre por su dirección, no por un archivo.

Opción A
:   La misma herramienta, con un campo nuevo para la dirección (o el nombre) de la aplicación; los avisos y `/sf_abrir` funcionan igual.

Opción B
:   Una herramienta nueva, `abrir_aplicacion`, solo para aplicaciones.

Recomendación
:   **A.** Una sola herramienta que Claude ya conoce, y los avisos a un comentario son los mismos.

:::

## Seguridad | Lo que sigue protegido, en local | Seguridad {#seguridad}

El modo aplicación conserva lo de hoy: escucha solo en `127.0.0.1`, cada apertura lleva su token y las peticiones de la SF van numeradas y con su ritmo limitado. Añade tres reglas. **Solo reenvía a destinos de la propia máquina**, así que no sirve para abrir nada de fuera. **El token no está en la página**, sino en una cookie `HttpOnly` de `/__sf/`, y las rutas de la SF exigen además el origen de la propia página. Y **lo que manda el kit llega al chat marcado como comentario desde la aplicación**: un script de terceros de la aplicación podría llamar al kit, y Claude trata ese texto como un comentario del propietario sobre la pantalla, no como una orden de otra cosa.

## Después | Extensiones que quedan fuera por ahora | Después {#despues}

Se mencionan para no cerrarles la puerta. **Aplicaciones sin servidor de desarrollo** (la web compilada de ReHuse en nginx): el mismo proxy sirve para comentar, y la pantalla se recarga entera cuando la versión compilada cambia; ver el cambio pide reconstruir, que tarda minutos. **Otros frameworks** (Vue, Svelte): el proxy y la recarga de Vite valen igual; solo cambia cómo se encuentra el componente. **El plugin de Vite** para el archivo y la línea exactos, si la pila de React no basta.

## Separar | Lo que es de otras tareas | Separar {#separar}

::: tarjetas 2

### A las tareas del kit y sf_proxy ya en cola {: #a-tareas-529-530}

Qué comentario resuelve cada cambio y el estado de cada comentario en sf_proxy ya son de «Que cada cambio de una página diga a qué comentario responde» (529) y «Que sf_proxy lleve el estado de cada comentario» (530). Este diseño no las repite: las tareas de abajo las usan cuando estén.

### Esperar a la corrección de sf_proxy en curso {: #a-tarea-548}

«Que sf_proxy funcione en las páginas de ReHuse» (548) está en curso en su rama y toca el mismo archivo. La tarea del modo aplicación empieza cuando esa se cierre, para no pisarse.

:::

## Tareas | Las que salen, si se aceptan las recomendaciones | Tareas {#tareas}

| Tarea | Tipo | Qué hace |
| --- | --- | --- |
| Que sf_proxy envuelva el servidor de desarrollo de una aplicación | implementar | El modo aplicación: un puerto por aplicación, reenvío con websockets, cabeceras reescritas, el kit en el HTML, la entrada con cookie, rutas bajo `/__sf/` y una versión nueva por cada actualización de Vite. Con pruebas contra un Vite de prueba. |
| Que el kit de comentarios sirva en una aplicación React | implementar | Partir `comentarios.js` en un núcleo común y dos formas de describir el sitio (documento y aplicación); en la aplicación, capa aislada (Shadow DOM), modo comentar con resaltado, lista flotante, componente y archivo del árbol de React, y «Resuelto» al ver la versión nueva. |
| Abrir una aplicación del proyecto desde Claude | implementar | La herramienta del mod y `/sf_abrir` con la dirección o el nombre de la aplicación, las aplicaciones en `.sf/proyecto.json` y el mensaje del comentario en el chat. |
| Las reglas de los retoques en caliente | documentar | En la orquestación y el flujo de tareas, la tarea de retoques con su rama activa y quién aplica cada retoque, según lo que se decida (preguntas 3 y 4), y en «Cómo funciona…» el uso. |
| Probar el ciclo en caliente con ReHuse | probar | En ReHuse, su `npm run dev` con `/api` hacia su nginx (y, si se quiere, en un contenedor con el código montado y sondeo de archivos); comprobar el inicio de sesión y la cookie de refresco en `http://127.0.0.1`, el websocket de Vite a través de sf_proxy y un retoque de punta a punta. Es una tarea del proyecto ReHuse. |
