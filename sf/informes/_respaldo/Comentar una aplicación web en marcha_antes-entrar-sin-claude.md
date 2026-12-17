---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Señalas un elemento de tu aplicación y escribes qué cambiar; // Claude lo cambia y la pantalla se pone al día sola, sin recargar.
subtitulo: Cómo puede sf_proxy envolver el frontal React de un proyecto en desarrollo, en la misma máquina, para comentarlo como un documento y ver el cambio al momento.
version: Versión 1.4 · 17/12/2026
estado: Propuesta · Tarea 549
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de diseño
pie: Informe de la tarea «Comentar la interfaz de una aplicación web en marcha con sf_proxy» (549). Parte del código de sf_proxy (tools/sf_proxy.py), del mod (hooks/proxy.ts) y del kit de comentarios (kit_documentos/comentarios.js) de la SF, del frontal, el nginx y los scripts de la máquina virtual de ReHuse, y de Vite 5.4 y React 18 instalados en otro proyecto del equipo. Espera la decisión del propietario de la Software Factory.
---
# Comentar una aplicación web en marcha

> **Alcance**
> Solo para el desarrollo y en local, en el equipo donde corre Claude. **El caso principal es el del propietario**: Windows Home, con los contenedores Docker de la aplicación dentro de una máquina virtual de VirtualBox en ese equipo, a la que se llega por los reenvíos de puertos de su tarjeta NAT (así está montado ReHuse). **La primera prueba piloto será ReHuse**, en ese equipo. También vale con la aplicación directamente en Windows o en Docker del propio Windows. Primero, frontales React con Vite y React Fast Refresh; otros frameworks y las aplicaciones sin servidor de desarrollo quedan para después. Nada de producción, servidores remotos ni acceso desde otras máquinas.

## Resumen | Un retoque de interfaz en caliente, de punta a punta | Resumen {#resumen}

Se propone que **sf_proxy se ponga delante del servidor de desarrollo del frontal** (Vite, con `npm run dev`; no el back-end), en un solo puerto para todas las aplicaciones, que enruta cada petición a la suya, y que le meta al servirla el kit de comentarios. El propietario abre la aplicación desde Claude, entra con su usuario como siempre, señala un elemento y escribe «esto más pequeño» en la isla, una ventanita de escritorio siempre encima. El comentario llega al chat como los de un documento, con la pantalla (la ruta), el elemento, su texto, el componente React y su archivo. Claude cambia el código, Vite manda la actualización por su websocket, que pasa por sf_proxy, y **React Fast Refresh cambia el componente sin recargar la página ni perder el estado ni la sesión**. sf_proxy ve pasar esa actualización y el comentario pasa solo a «Resuelto».

Se apoya en lo que ya hay: sf_proxy sirve páginas con un token, recoge sus peticiones y las pasa al chat por el mod; el kit sabe enviar un comentario con su sitio, guardarlo sin conexión y enseñar la respuesta de Claude. Lo nuevo es el **modo aplicación** de sf_proxy (reenviar en vez de servir un archivo, websockets incluidos), el enrutamiento de varias aplicaciones por un solo puerto, la **isla de escritorio**, que es el canal de ida y vuelta con Claude y el monitor de todo lo pedido y su estado, con lo mínimo dentro de la página (el puntero que señala el elemento), y la forma de encontrar el componente en el árbol de React. Al ser solo local, no hacen falta certificados válidos ni acceso desde fuera.

Para el caso del propietario, con la aplicación en VirtualBox, la propuesta concreta está en [Recomendación para el caso de VirtualBox](#recomendacion-virtualbox); la isla, en detalle, en [La isla de escritorio](#isla).

Hay **dos preguntas decididas** (el proxy inverso, con un solo puerto, y la isla como aplicación de escritorio, que además es el canal con Claude y el monitor de los cambios, con sf_proxy dentro) y quedan **catorce abiertas**, cada una junto a lo que pregunta. Salen **ocho tareas**, más una aparte para llevar la isla a los documentos de la SF. Las que más condicionan son dónde corre el servidor de desarrollo y dónde se hace el cambio: el servidor tiene que ver la carpeta en que Claude edita.

**El servidor de desarrollo es solo el del frontal.** El back-end no cambia: las llamadas de la web a `/api` pasan tal cual por sf_proxy y por Vite hasta la API que ya corre en la máquina virtual, con su base de datos y su nginx.

**La primera prueba piloto es ReHuse**, en el equipo del propietario: las tareas que salen están ordenadas para llegar cuanto antes a un retoque de punta a punta en su frontal.

![](diagramas/ciclo-retoque.diagrama)

## Lo que hay hoy | sf_proxy, el kit y una aplicación real, comprobados | Lo que hay {#lo-que-hay}

**sf_proxy solo sabe servir archivos `.html` de la SF**, y está pensado para eso. Se comprobó en su código (`tools/sf_proxy.py` y `hooks/proxy.ts`): cada página se registra con un token y se sirve en `http://127.0.0.1:<puerto>/p/<token>/<ruta>`, con `window.SF` en un script en línea; sus peticiones van a `/api/…` y su estado a `/sf/estado`, y rechaza todo lo demás. No reenvía nada a otro servidor ni sabe de websockets. Una aplicación no cabe así: sus rutas empiezan en `/`, sus llamadas van a su propio `/api` y su recarga en caliente es un websocket.

::: tarjetas 2 plegables

### sf_proxy: un servidor de páginas con token {color=turquesa icono=codigo}

Python estándar, un hilo por petición, solo en `127.0.0.1`. Comprueba `Host`, `Origin` y `Sec-Fetch-Site`, numera las peticiones y limita el ritmo. Cada página se reconoce por la fecha y el tamaño de su archivo (`version`), y la página que pregunta por `/sf/estado` ve cuándo cambia. La herramienta del mod `mcp__sf__abrir_pagina` la registra y abre el navegador; con `aviso`, le manda un texto.

### El kit de comentarios, hecho para documentos {color=turquesa icono=documento}

`comentarios.js` abre la ventana con Ctrl+Mayús+clic, guarda lo no enviado en el navegador y lo reenvía al reconectar, y enseña la respuesta de Claude junto a cada comentario («En curso», «Resuelto»). Pero **describe el sitio con la estructura de un documento**: sección, tarjeta, diagrama, párrafo. Su lista va en la columna de herramientas del documento, que una aplicación no tiene, y su estilo entraría en conflicto con el de la aplicación.

### ReHuse, el primer caso real {color=aviso icono=aviso}

Su web en `https://localhost` es **el frontal ya compilado**, servido por nginx en Docker **dentro de una máquina virtual de VirtualBox**, con un certificado propio. La máquina solo tiene una tarjeta NAT, que reenvía los puertos 443 y 80 de Windows a los suyos; su código es una copia propia (`~/rehuse`), que el script de administración pone al día desde Windows. La web compilada no tiene recarga en caliente, y ver un cambio pide reconstruir la imagen. Su nginx pone una CSP estricta (`script-src 'self'`), así que un script en línea metido en la página no correría. Su sesión es un token en la memoria de la web y una cookie de refresco `HttpOnly`, `Secure`, `SameSite=Strict` con ruta `/api/auth/refresh`. Su frontal es React 19 con Vite y React Router, y llama a `/api` en su propio origen. Para el ciclo en caliente hace falta su `npm run dev`.

### Vite y React, lo que dan {color=info icono=lupa}

Comprobado en Vite 5.4 instalado en otro proyecto del equipo: su cliente abre el websocket de la recarga en el **mismo host y puerto que la página** (salvo que el proyecto fije otro), con un token propio en la dirección, y el servidor acepta solo los `Host` de localhost o de su lista. React cuelga de cada elemento de la página su nodo interno (`__reactFiber$…`), con el componente que lo pinta y sus padres. **React 19 ya no guarda el archivo y la línea de cada elemento** (`_debugSource`, que React 18 sí tiene); guarda la pila de llamadas de quien lo creó (`_debugStack`), que en desarrollo nombra el archivo del componente.

:::

## La propuesta | sf_proxy delante del servidor de desarrollo | Propuesta {#propuesta}

sf_proxy atiende **todas las aplicaciones por un solo puerto**, el suyo de siempre, y enruta cada petición al servidor de desarrollo de su aplicación (decisión «sf_proxy mete el kit de comentarios como proxy inverso de la aplicación, con un solo puerto y enrutamiento», 517). Reenvía todo, cambiando solo lo necesario; lo suyo va bajo `/__sf/`, que ninguna aplicación usa. Cómo reconoce a qué aplicación va cada petición se ve en [Un solo puerto para todas](#un-puerto).

| Qué | Cómo lo resuelve sf_proxy |
| --- | --- |
| Rutas de la SPA | Todas pasan tal cual al servidor de desarrollo, que devuelve su `index.html` en cualquier ruta; recargar en `/pacientes/12` funciona. |
| Llamadas a `/api` | Pasan igual; el servidor de desarrollo las manda a la API (en ReHuse, `server.proxy` de Vite hacia el nginx o el contenedor de la API). |
| Websocket de la recarga | Se reconoce la cabecera `Upgrade`, se abre la conexión con el servidor de desarrollo y se pasan los bytes en los dos sentidos. Los mensajes de Vite hacia la página (`update`, `full-reload`) se leen al pasar: cada uno cuenta como versión nueva. |
| HTTPS y certificado propio | Hacia la aplicación, solo destinos de la propia máquina (`localhost`, `127.0.0.1`, `::1`), que incluyen los puertos que VirtualBox reenvía a su máquina virtual y los publicados por un contenedor; y con un certificado propio se acepta sin verificarlo: solo es local. Hacia el navegador, `http://127.0.0.1`, que el navegador ya trata como seguro. |
| Cabeceras | `Host` y `Origin` pasan a los de la aplicación (Vite y la API los aceptan); `Location` de una redirección vuelve al puerto de sf_proxy; se quita `Strict-Transport-Security`; la CSP, si la hay, admite el script del kit. |
| Inicio de sesión y cookies | Los de la aplicación, en su origen dentro de sf_proxy: el propietario entra una vez. El puerto de sf_proxy se guarda y se repite, para que la sesión siga en la próxima apertura. Si el navegador rechazara una cookie `Secure` en `http://127.0.0.1`, sf_proxy le quitaría esa marca. |
| El kit | En el HTML de la página, como `<script src="/__sf/kit.js">`, que la CSP `'self'` admite. El token de la SF va en una cookie de `/__sf/` que pone la dirección de entrada (`/__sf/entrar?t=…`), no en la página: los scripts de la aplicación no lo ven. |

**Docker o una máquina virtual en el mismo equipo** no cambian nada para sf_proxy: el destino es un puerto de `localhost`, publicado o reenviado. Lo que sí importa es que el servidor de desarrollo vea los cambios del código que edita Claude; el caso de VirtualBox, en su sección.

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

### 1 · Cómo se mete el kit de comentarios en la aplicación {recomendada=A estado=decidida elegida=A} {: #p1}

Para comentar una pantalla de la aplicación, el kit de comentarios de la SF tiene que estar dentro de la página. Hoy sf_proxy solo sirve archivos HTML de la SF, nunca una aplicación en marcha. Hay que elegir por dónde entra el kit.

Opción A
:   sf_proxy hace de proxy inverso y mete el kit al servir la página. El proyecto no cambia.

Opción B
:   Un plugin de Vite de la SF que el proyecto añade a su configuración, solo en desarrollo, y que mete el kit y marca los elementos con su archivo.

Opción C
:   Una extensión del navegador de la SF que mete el kit en cualquier página.

Recomendación
:   **A.** No toca el proyecto, sirve también con Docker y aprovecha la conexión y la seguridad de sf_proxy; el plugin puede venir después solo para el archivo y la línea (ver la pregunta siguiente).

Decisión
:   **A**, con un matiz del propietario: un mismo puerto para todas las aplicaciones, con enrutamiento en sf_proxy (517).

:::

### Un solo puerto para todas {: #un-puerto}

**Con un solo puerto, sf_proxy tiene que saber a qué aplicación va cada petición**, y eso tiene consecuencias en una SPA de React con Vite. Hay tres formas de distinguirla; lo que rompe cada una:

| | Subdominio (rehuse.localhost) | Prefijo (/app/rehuse/…) | Cookie o sesión |
| --- | --- | --- | --- |
| Cómo se reconoce | Por la cabecera `Host` | Por el principio de la ruta | Por una cookie que elige la aplicación |
| Base de las rutas | La raíz, como hoy | Pide `base` en Vite y `basename` en React Router: cambia el proyecto | La raíz, como hoy |
| `/api` en la raíz | Funciona | Se sale del prefijo: sf_proxy tendría que adivinar de qué aplicación es | Funciona |
| Websocket de la recarga | Funciona: Vite usa el host de la página | Pide la `base` de Vite | Funciona |
| Cookies con `Path` (la de refresco de ReHuse) | Funcionan | La ruta deja de casar | Funcionan |
| Aislamiento entre aplicaciones y con los documentos | **Un origen por aplicación**: almacenamiento, cookies y service workers separados | Un origen compartido: se mezclan | Un origen compartido, y una sola aplicación a la vez en el navegador |

Los subdominios de `localhost` van a `127.0.0.1` sin tocar el archivo `hosts` en Chrome y Edge, y el navegador los trata como un contexto seguro, como `localhost`. sf_proxy solo tiene que aceptar `<aplicación>.localhost:<puerto>` además de `127.0.0.1:<puerto>` en su control de `Host`; los documentos de la SF siguen en `127.0.0.1`. Las cookies no distinguen puertos, así que el diseño anterior, un puerto por aplicación en `127.0.0.1`, también las habría mezclado: el subdominio lo arregla.

::: preguntas 1 plegables

### 10 · Cómo distingue sf_proxy cada aplicación en el puerto único {recomendada=A} {: #p10}

sf_proxy atenderá todas las aplicaciones por un solo puerto (decidido) y tiene que saber a cuál va cada petición. Una aplicación React con Vite espera vivir en la raíz de su dirección, llamar a `/api` en la raíz y tener sus propias cookies y su propio almacenamiento.

Opción A
:   Un subdominio de `localhost` por aplicación (`rehuse.localhost:<puerto>`): cada aplicación en la raíz y con su propio origen, sin tocar el proyecto ni el archivo `hosts`.

Opción B
:   Un prefijo de ruta (`/app/rehuse/…`): pide cambiar la base de Vite y de React Router en el proyecto, y `/api` y las cookies con ruta dejan de casar.

Opción C
:   Una cookie que elige la aplicación, con todas en la raíz de `127.0.0.1`: una sola aplicación a la vez, y todas comparten almacenamiento y cookies.

Recomendación
:   **A.** Es la única que no cambia el proyecto ni rompe nada de la SPA, y separa de verdad cada aplicación de las demás y de los documentos.

:::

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

### 7 · Dónde corre el servidor de desarrollo, con la aplicación en VirtualBox {recomendada=A} {: #p7}

En el equipo del propietario, Windows Home, la aplicación corre en contenedores Docker dentro de una máquina virtual de VirtualBox, con su propia copia del código. Claude edita en la carpeta de Windows. Para ver cada cambio al momento, el servidor de desarrollo del frontal (Vite) tiene que ver esa carpeta.

Opción A
:   Vite corre en Windows, en la carpeta del proyecto, y manda `/api` a la API de la máquina virtual por `https://localhost`. La máquina virtual sigue con la API, la base de datos y el nginx.

Opción B
:   Vite corre en la máquina virtual (o en un contenedor de ella) sobre la carpeta de Windows compartida, con sondeo de archivos y un reenvío más para su puerto.

Opción C
:   Vite corre en la máquina virtual con su propia copia, y cada cambio de Claude se copia a ella al guardarlo.

Recomendación
:   **A.** Es la recarga más rápida y la más simple: una sola copia del código, avisos de cambio nativos y nada que montar en la máquina virtual; el frontal en Windows es solo para desarrollar, la máquina virtual sigue siendo la de pruebas.

:::

## Recomendación para el caso de VirtualBox | Vite en Windows, la API en la máquina virtual | Recomendación {#recomendacion-virtualbox}

**Para el equipo del propietario se recomienda partir la aplicación en dos sitios**: el frontal, en desarrollo, en Windows; todo lo demás, donde ya está, en la máquina virtual. Junta las recomendaciones de dónde corre Vite ([pregunta 7](#p7)), quién lo arranca ([pregunta 5](#p5)) y en qué carpeta se hacen los retoques ([pregunta 3](#p3)); la red, los certificados y las carpetas compartidas están en [Con la aplicación en VirtualBox](#virtualbox).

::: tarjetas 3

### Dónde corre Vite {color=turquesa icono=carpeta}

En Windows, con `npm run dev` en la carpeta del frontal del proyecto (en ReHuse, `ReHuse/frontend`), la misma en que edita Claude y en la que está activa la rama de retoques. Escucha solo en `localhost`; sf_proxy se pone delante.

### Por dónde va /api {color=naranja icono=rama}

La web llama a `/api` en su propio origen, como siempre. sf_proxy lo pasa a Vite, y Vite, con un `server.proxy` solo de desarrollo, a `https://localhost`: el reenvío del 443 de VirtualBox lo lleva al nginx de la máquina virtual, que lo da a la API. El back-end, la base de datos y el nginx no cambian ni se reconstruyen.

### Quién lo arranca {color=verde icono=check}

La SF, al abrir la aplicación desde Claude: el mod lanza `npm run dev` como hijo de la sesión, con la orden y la carpeta anotadas en el proyecto, y los para al cerrarla; la isla, con sf_proxy dentro, la abre el mod si no está. La máquina virtual la sigue arrancando el script de administración de ReHuse, como hoy.

:::

**Por qué así.** Es el único reparto en que la recarga en caliente funciona sin piezas añadidas: una sola copia del código, la que edita Claude; avisos de cambio nativos de Windows, sin sondeo; el websocket de Vite sin reenvíos de VirtualBox. Lo que cuesta es tener Node en Windows (ya está, Node 24) y un `npm install` del frontal. **Lo que no se prueba así** es el frontal compilado que sirve nginx: eso sigue siendo cosa de la máquina virtual de pruebas, como hoy.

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

El mensaje que llega al chat sigue la forma del de un documento: «Comentario desde la aplicación «ReHuse web», pantalla `/pacientes/12`, en «botón: Guardar» (`BotonGuardar` en `src/components/BotonGuardar.tsx`, dentro de `FormularioPaciente`)», el texto del propietario, el texto cercano y la referencia del comentario para contestar en la página. Para señalar bien en una aplicación, donde un botón son tres `div` anidados, el puntero tiene un **modo comentar**, que se activa desde la isla o con Ctrl+Mayús+clic: al pasar el ratón resalta el elemento, como el inspector del navegador, y Alt+↑ sube al contenedor.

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

## La isla de escritorio | El canal con Claude y el monitor de los cambios | Isla {#isla}

**La isla es una aplicación de escritorio** (decisión «La isla dinámica del kit de comentarios en caliente es una aplicación de escritorio», 516): una ventana pequeña, sin marco y **siempre encima**, en forma de píldora, que no tapa ni empuja la aplicación ni el documento porque no está en ellos. Se expande cuando hace falta y vuelve a encogerse sola. **Es el canal entre el propietario y Claude, de ida y de vuelta, y el monitor de todo lo pedido y su estado** (decisión «La isla de escritorio es el canal entre el propietario y Claude, y el monitor de los cambios», 518); comentar la aplicación es su primera función, y tendrá otras de la SF. En la página solo queda **el puntero**, lo mínimo para señalar un elemento.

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

### El canal de ida y vuelta

**Todo lo que el propietario manda a Claude desde fuera del chat, y todo lo que Claude le devuelve, pasa por la isla.** Hoy eso está repartido: los comentarios y las respuestas, en las herramientas de cada página; los avisos de Claude, en la barra de la página que los recibe (el «aviso» de `abrir_pagina`); el resto, en el chat.

::: columnas

#### Del propietario a Claude

- Los comentarios sobre un elemento de una aplicación o de un documento.
- Las respuestas a las preguntas de un informe (las elige en la página; la isla las envía y sigue su estado).
- Encargos cortos, escritos en la isla, sin abrir el chat.

|||

#### De Claude al propietario

- Los avisos y las respuestas a cada comentario.
- Las preguntas que Claude necesita que conteste.
- Los estados: «En curso», «Resuelto» y la lista de cambios de una versión nueva.

:::

**Cómo habla con Claude.** Igual que hoy las páginas: la isla manda a sf_proxy, sf_proxy al mod y el mod pone el mensaje en el chat como mensaje del propietario, con su procedencia («desde la isla, sobre la aplicación «ReHuse web», pantalla `/pacientes/12`»). Lo que vuelve sale de Claude con la herramienta del mod (el «aviso», con su referencia) y llega a la isla por sf_proxy. Cada cosa **va al chat de la sesión a la que pertenece**: la de la página o la aplicación que se comenta; con varias sesiones abiertas, la isla lo sabe porque cada sesión se registra en ella con sus páginas (ver [sf_proxy dentro de la isla](#proxy-en-la-isla)).

**Lo que cambia en las páginas y en el chat.** Con la isla en marcha, los avisos dejan de pintarse en la barra de la página y van a la isla, junto al comentario o la pregunta a que responden; la página conserva lo que solo ella puede hacer (elegir en una pregunta, el resaltado). Sin isla (si no se puede lanzar), todo sigue como hoy. El chat no cambia: sigue siendo donde Claude trabaja y donde llega cada mensaje; la isla es la ventanilla para lo que se pide y se sigue sin estar en él. Llevar los documentos a la isla es la tarea aparte del final.

### El monitor de los cambios

**La isla lista todo lo pedido**, de todas las aplicaciones y documentos de la sesión, con su estado de resolución. Es la lista que se abre al pulsar la píldora:

| Estado | Qué quiere decir | De dónde sale |
| --- | --- | --- |
| Pedido | Enviado; en el chat o esperando turno | El acuse de sf_proxy (en el chat, en el prompt, no entregado) |
| En curso | Claude lo está haciendo, o lo ha pasado a una tarea | El aviso de Claude con estado en curso; la tarea, de la cola |
| Resuelto | El cambio ya se ve o ya está en el documento | La recarga en caliente o la versión nueva, que ve sf_proxy |
| Confirmado | El propietario lo ha visto y le vale | Un clic suyo en la isla |
| Reabierto | No le vale: vuelve a Claude con un texto | Un clic suyo y su texto, que va al chat como mensaje nuevo |

Se filtra por aplicación o documento, por pantalla y por estado («lo que falta por confirmar» es el filtro por defecto), y cada fila lleva a su elemento (la isla se lo pide al puntero de su pestaña). Lo que se lleva a una tarea muestra su número y su estado de la cola. El estado de cada comentario lo guarda sf_proxy («Que sf_proxy lleve el estado de cada comentario», 530), así que la lista sobrevive a recargar la página o la isla; qué cambio responde a qué comentario sale de «Que cada cambio de una página diga a qué comentario responde» (529).

### Abierta a otras funciones de la SF

La isla se hace como **un marco con funciones**: la píldora, la lista, el canal con sf_proxy y el mod, y cada función como una pieza que se registra (qué enseña en la píldora, qué pestaña añade en la vista expandida, qué mensajes manda y recibe). La primera es comentar y seguir los cambios; otras posibles, sin diseñar aquí, son lo que espera al propietario (preguntas abiertas, pruebas pendientes), el estado de la tarea en curso o la prueba de una tarea con sus pasos.

**Sin pisar el panel de la SF.** El panel vive dentro de Claude Code y es la vista de la cola: todas las tareas, sus pasos, propuestas, ramas y los botones que las cambian. La isla vive en el escritorio, encima de la aplicación o el documento que se está mirando, y es la de lo que el propietario pide y sigue mientras mira. La regla que se propone: **la isla enseña y avisa, el panel gobierna la cola**; la isla puede llevar a una tarea, pero no cambia su estado.

::: preguntas 1 plegables

### 13 · Qué hace la isla con las tareas de la SF {recomendada=A} {: #p13}

La isla seguirá todo lo pedido y su estado, y podrá tener más funciones de la SF. El panel de la SF, dentro de Claude Code, ya enseña la cola y la cambia con sus botones (activar rama, probar, cerrar…).

Opción A
:   La isla solo enseña y avisa: lo pedido, su estado y, si pasa a una tarea, su número y su estado; cambiar una tarea sigue siendo del panel y del chat.

Opción B
:   La isla también gobierna tareas: botones para probar, cerrar o reabrir, como el panel.

Recomendación
:   **A.** Una sola puerta para cambiar la cola evita dos interfaces que se contradigan; si en la práctica hace falta, se añade un botón concreto como función nueva.

:::

### Estados de la píldora

La píldora tiene **siete estados**. En reposo es pequeña y solo enseña la conexión y cuántas cosas hay abiertas; cada uno de los demás la expande con lo suyo, y todos vuelven al reposo. **«Resuelto» llega con la recarga en caliente**, no con la respuesta de Claude: es cuando el cambio ya se ve en la pantalla.

![](diagramas/isla-estados.diagrama)

| Estado | Qué se ve | Cómo se sale |
| --- | --- | --- |
| Reposo | Píldora pequeña: led de conexión y número de cosas abiertas | Señalar, pulsarla (lista), un aviso o perder la conexión |
| Señalando | «Elige un elemento · Esc cancela»; en la página, el puntero resalta lo que hay bajo el ratón | Clic en un elemento (Comentando) o Esc (Reposo) |
| Comentando | Expandida: el sitio («botón: Guardar · BotonGuardar · /pacientes/12»), el campo de texto y Enviar | Ctrl+Intro (En curso) o Esc (Reposo, con borrador) |
| En curso | «Claude está con ello» y, cuando contesta, lo que va a hacer | La recarga en caliente (Resuelto) o una respuesta sin cambio (Reposo) |
| Resuelto | «Ya se ve», con el destello en el elemento y «Me vale» o «Reabrir» | Sola, a los 4 segundos (queda por confirmar en la lista) |
| Aviso | Un texto corto de Claude o de la conexión, encima de lo que hubiera | Solo, a los 6 segundos, o al pulsarlo |
| Desconectada | Led rojo; lo escrito se guarda | Al reconectar, envía lo guardado y vuelve al reposo |

### Gestos y atajos

::: tarjetas 2 plegables

### Señalar {color=turquesa icono=lupa}

Pulsar «Señalar» en la isla, o Ctrl+Mayús+clic directamente en la página. Con el modo comentar, el elemento bajo el ratón se resalta; Alt+↑ sube al contenedor y Alt+↓ vuelve; clic lo elige.

### Escribir y enviar {color=turquesa icono=dialogo}

Al elegir el elemento, la isla se expande y toma el foco para escribir. Ctrl+Intro envía; Esc cierra y deja el texto como borrador de ese elemento.

### Ver la lista {color=naranja icono=documento}

Pulsar la píldora en reposo abre el monitor, con sus filtros; Esc o pulsar fuera lo cierra.

### Ir al elemento {color=naranja icono=rama}

En la lista, pulsar una fila lleva a su pantalla en la pestaña de la aplicación (la isla se lo pide al puntero) y destaca el elemento si sigue ahí.

:::

::: preguntas 1 plegables

### 11 · Si hay un atajo de teclado para señalar desde cualquier sitio {recomendada=B} {: #p11}

Para comentar un elemento, primero se señala en la página. Se puede empezar desde la página con Ctrl+Mayús+clic o pulsando «Señalar» en la isla. Un atajo del sistema funcionaría aunque el foco estuviera en otra ventana, como el editor o el chat.

Opción A
:   Un atajo global del sistema (por ejemplo, Ctrl+Mayús+Espacio) que pone en modo comentar la última pestaña de la aplicación que se usó.

Opción B
:   Sin atajo global: Ctrl+Mayús+clic en la página y el botón de la isla.

Recomendación
:   **B.** Para empezar, sin atajos globales que choquen con otros programas ni permisos del sistema; el atajo se añade si se echa en falta en la prueba piloto.

:::

### Posición, tamaño y varias pantallas

La píldora mide unos 180 × 36 píxeles en reposo y, expandida, unos 360 × 220 para escribir (el monitor, hasta la mitad del alto de la pantalla). **Se arrastra** a cualquier borde o esquina y se queda donde se suelta, con un imán a los bordes; al expandirse crece hacia el centro de la pantalla para no salirse. Recuerda su sitio y su pantalla entre sesiones; si esa pantalla ya no está (un portátil sin su monitor), vuelve a la principal. Sigue la escala de cada pantalla, para verse igual en un monitor de alta densidad.

### Varias aplicaciones, documentos y sesiones

La isla lista lo de todas las aplicaciones (y, cuando se lleven, documentos) abiertas, agrupado por proyecto, aplicación y pantalla. Cada comentario sabe de qué aplicación es por la pestaña en que se señaló, y de qué sesión, por quién abrió esa aplicación. Con sf_proxy dentro de la isla, la isla es una para todo el equipo (ver [sf_proxy dentro de la isla](#proxy-en-la-isla)); lo que queda por elegir es cómo se ven varias sesiones en ella.

::: preguntas 1 plegables

### 12 · Cómo se ven varias sesiones en la isla {recomendada=A} {: #p12}

La isla, con sf_proxy dentro, es una para todo el equipo y atiende a todas las sesiones de Claude abiertas, de uno o varios proyectos. Con dos sesiones a la vez (por ejemplo, ReHuse y la SF), hay que decidir si se ven juntas o por separado.

Opción A
:   Una sola píldora, con lo de todas las sesiones agrupado por proyecto, y el proyecto que se está mirando primero.

Opción B
:   Una píldora por sesión, con el nombre de su proyecto, en el mismo programa.

Recomendación
:   **A.** Una sola cosa en la pantalla, y cada envío sigue yendo a la sesión que toca; B llena la pantalla de píldoras con varias sesiones abiertas.

:::

### Lo que queda en la página y cómo se conecta

**Señalar un elemento sigue pidiendo algo dentro de la página**: solo la página sabe qué hay bajo el ratón y puede leer el árbol de React. Se reduce al **puntero**, un script pequeño que mete sf_proxy, sin más interfaz que el resaltado:

::: columnas

#### En la página: el puntero

- El modo comentar: resaltar, Alt+↑ y Alt+↓, clic para elegir, y Ctrl+Mayús+clic.
- Recoger las pistas del elemento: ruta, papel y nombre accesible, atributos, selector, texto cercano, componente React y su archivo.
- El destello en el elemento cuando su comentario se resuelve, e ir a él desde la lista.
- Nada más: no guarda comentarios ni enseña textos.

|||

#### En la isla

- Escribir el comentario y enviarlo.
- El monitor de lo pedido, con su estado y su pantalla.
- Las respuestas, las preguntas y los avisos de Claude.
- Lo no enviado, guardado hasta reconectar.

:::

El puntero y la ventana de la isla **hablan con sf_proxy**, en el propio equipo: la isla, que lo lleva dentro; el puntero, con la cookie de la SF de su aplicación. El puntero manda a sf_proxy el elemento elegido y sf_proxy se lo pasa a la isla, que se expande con su sitio; la isla manda el comentario y sf_proxy lo lleva al mod y al chat. Al revés, la isla pide el modo comentar o ir a un elemento, y sf_proxy se lo dice al puntero de esa aplicación. Para que sea al momento, sf_proxy abre a cada una un **canal de eventos** (`text/event-stream`, de la biblioteca estándar de Python), por el que llegan también los estados y los avisos. Como la recarga en caliente no toca la isla, lo escrito no se pierde; tras una recarga entera de la página, el puntero vuelve con ella y se reconecta.

### sf_proxy dentro de la isla {: #proxy-en-la-isla}

**sf_proxy pasa a ser parte de la isla** (decisión «sf_proxy pasará a ser parte de la isla de escritorio», 519): el servidor que sirve las páginas y las aplicaciones, enruta por un solo puerto, guarda tokens y estado y lleva lo que llega a Claude vive en el mismo programa que la ventana. Hoy es un hijo del mod que nace y muere con cada sesión de Claude Code (`hooks/proxy.ts`); en la isla deja de depender de la vida de una sesión y **el mod pasa de padre a cliente**.

::: tarjetas 2 plegables

### Cómo se registra cada sesión {color=turquesa icono=dialogo}

La isla deja en la carpeta del usuario (`~/.claude/sf/isla.json`) su puerto y una clave de registro, que solo puede leer ese usuario. Al empezar, cada sesión de Claude la lee y se da de alta (`/_mod/sesion`, con su id y su proyecto); la isla le da un token de sesión, y con él la sesión registra sus páginas y aplicaciones y manda avisos. Cada página es de la sesión que la abrió: lo que llega de ella va solo a esa sesión.

### Cómo le llegan los mensajes al mod {color=turquesa icono=rama}

El mod no puede escuchar, solo pedir. Hoy lee las líneas de su hijo; con la isla, **pregunta y espera** (`/_mod/eventos`, una petición larga que la isla contesta en cuanto hay algo, o a los 25 segundos vacía), y lo que recibe lo pone en el chat como hoy, con su acuse. Esa misma consulta es el latido: una sesión que deja de preguntar unos minutos se da por cerrada.

### Varias sesiones y proyectos {color=naranja icono=carpeta}

Una isla para todo el equipo, con las sesiones que estén abiertas, de uno o varios proyectos. Cada sesión **guarda y borra solo lo suyo** (decisión «Cada sesión guarda y borra solo sus páginas de sf_proxy», 515): un `/clear` olvida sus páginas y no toca las de otra, y lo que una sesión deja sin cerrar se olvida a los 7 días. Lo que se escribe en la isla va a la sesión de lo que se comenta; un encargo suelto, a la sesión que se elija en la isla (la del proyecto que se está mirando, por omisión).

### Seguridad en local {color=frambuesa icono=aviso}

Igual que hoy: solo escucha en `127.0.0.1` (y los subdominios de `localhost`), tokens por página con sus peticiones numeradas, y nada de cabeceras CORS. Se añade la clave de registro, en un archivo que solo lee el usuario, y el token de cada sesión, que solo vale para sus páginas: una sesión no puede leer ni avisar a las de otra.

:::

::: preguntas 1 plegables

### 14 · Quién arranca la isla {recomendada=A} {: #p14}

La isla, con sf_proxy dentro, deja de ser hija de una sesión de Claude: es un programa del escritorio que tiene que estar en marcha cuando una sesión abre una página o una aplicación.

Opción A
:   La arranca el mod cuando una sesión la necesita y no está, como un proceso aparte que sobrevive a la sesión; se cierra desde la bandeja, o sola si se queda un rato sin sesiones.

Opción B
:   Arranca al iniciar Windows y se queda siempre en la bandeja.

Opción C
:   La arranca el propietario a mano; sin ella, no hay páginas conectadas.

Recomendación
:   **A.** Está cuando hace falta, sin instalar nada en el inicio de Windows y sin acordarse de abrirla; B se puede añadir como opción.

### 15 · Qué pasa si la isla no puede abrir su ventana {recomendada=A} {: #p15}

La isla lleva sf_proxy dentro, y sin sf_proxy no se pueden abrir páginas conectadas ni aplicaciones. Su ventana depende de un componente del sistema (o de un paquete) que puede faltar.

Opción A
:   El mismo programa arranca sin ventana: sf_proxy sigue sirviendo y enrutando, y lo de la isla se hace como hoy en las páginas (sus herramientas de comentarios y respuestas).

Opción B
:   Queda el sf_proxy de hoy como reserva, hijo de cada sesión, cuando la isla no arranca.

Recomendación
:   **A.** Un solo programa y un solo camino de código; mantener dos sf_proxy obligaría a probar y arreglar los dos.

:::

**La transición, sin romper los documentos.** Los documentos se siguen sirviendo igual (`127.0.0.1:<puerto>/p/<token>/…`, con su token y su estado), y sus páginas no notan si sf_proxy es hijo del mod o vive en la isla. Lo que cambia es el mod: en vez de lanzar sf_proxy y leer sus líneas, se registra en la isla y le pregunta; la instantánea de páginas que hoy guarda el mod para recuperarlas tras un `/reload-plugins` la guarda la isla en el disco, porque ella no se recarga. Para llegar cuanto antes a la prueba piloto con ReHuse, se propone **hacerlo en dos etapas**:

1. **La isla de la sesión**: un solo programa con sf_proxy (con el modo aplicación) y la ventana, que el mod lanza como hoy lanza sf_proxy, uno por sesión. Es la isla que se prueba en ReHuse.
2. **La isla del equipo**: el mismo programa, ya independiente de las sesiones, con el registro de sesiones, el mod como cliente y su arranque propio.

::: preguntas 1 plegables

### 16 · Cómo se llega de sf_proxy de hoy a la isla {recomendada=A} {: #p16}

Hoy sf_proxy es un hijo del mod, uno por sesión. La isla de escritorio lo llevará dentro y vivirá aparte de las sesiones, lo que cambia cómo arranca y cómo habla con el mod. La prueba piloto con ReHuse necesita ya la isla y el modo aplicación de sf_proxy.

Opción A
:   En dos etapas: primero la isla de la sesión (sf_proxy y la ventana en un programa que el mod lanza como hoy), con la que se hace la prueba piloto; después, la isla del equipo, independiente de las sesiones.

Opción B
:   Directamente la isla del equipo, con el registro de sesiones y el mod como cliente, antes de la prueba piloto.

Recomendación
:   **A.** Llega antes a la prueba piloto con menos piezas nuevas a la vez, y la segunda etapa solo cambia cómo nace y con quién habla el programa, no lo que hace.

:::

### Accesibilidad

Todo se usa con teclado: Tab recorre la isla, Intro y Espacio pulsan, Esc cierra y devuelve el foco a la ventana de antes. Cada control tiene su nombre para el lector de pantalla, y los cambios de estado se anuncian sin robar el foco (salvo al empezar a escribir). Los estados no dependen solo del color: cada uno lleva su palabra. Contraste de 4,5:1 en claro y en oscuro, que sigue el tema del sistema; con «reducir movimiento», sin animaciones al expandirse; controles de 24 píxeles como mínimo. El resaltado del puntero en la página tiene borde y contraste propios sobre cualquier fondo.

### La tecnología

El plugin y el mod de la SF no tienen hoy ninguna ventana de escritorio: el mod vive dentro de Claude Code y solo sabe lanzar procesos; lo único que la SF ya exige en el equipo es Python 3.9 o posterior. Las candidatas, para Windows Home sin cerrar la puerta a macOS:

::: tarjetas 2 plegables

### pywebview (Python) {color=turquesa icono=codigo pregunta=p9 opcion=A}

Una ventana de Python que pinta HTML con el navegador del sistema (WebView2 en Windows 11, que ya viene; WebKit en macOS). Ventana sin marco, siempre encima y arrastrable; la píldora se hace con HTML y CSS, con el estilo del kit. Pesa poco: un paquete de `pip` (más `pystray` para la bandeja), sin compilar ni firmar. Con sf_proxy dentro, es un solo programa de Python. En contra: depende de que esté instalado el paquete, y la transparencia de las esquinas es menos fina que en una aplicación nativa.

### Tauri {color=naranja icono=rama pregunta=p9 opcion=B}

Una aplicación nativa pequeña (unos megas) con la interfaz en HTML y WebView2, con ventana sin marco, transparente, siempre encima y bandeja del sistema de serie. En contra: se compila en Rust para cada sistema, hay que distribuir el ejecutable con el plugin y, sin firmar, Windows avisa al abrirlo (SmartScreen).

### Electron {color=frambuesa icono=documento pregunta=p9 opcion=C}

Lo más probado para ventanas así, con todo de serie y Node ya en el equipo. En contra: más de cien megas por una píldora, su propio navegador dentro, y el mismo problema de distribuir y firmar que Tauri.

### Tkinter y la app de Claude {color=info icono=lupa}

Tkinter viene con Python y hace una ventana sin marco y siempre encima, pero una píldora que se expande con buen aspecto es difícil, y no tiene bandeja. Una página de Claude instalada como aplicación de escritorio tiene bandeja y atajos, pero vive en claude.ai y tendría que hablar con sf_proxy desde fuera del equipo; no se ha valorado a fondo.

:::

::: preguntas 1 plegables

### 9 · Con qué se hace la isla de escritorio {recomendada=A} {: #p9}

La isla del kit de comentarios es una aplicación de escritorio: una ventanita en forma de píldora, siempre encima, con icono en la bandeja. La SF no tiene hoy ninguna ventana propia; solo exige Python en el equipo, y sf_proxy, que irá dentro de la isla, ya es Python.

Opción A
:   pywebview, en Python, con sf_proxy en el mismo programa: la interfaz en HTML y el navegador del sistema; se instala con `pip`, sin compilar ni firmar.

Opción B
:   Tauri: un ejecutable nativo pequeño por sistema, que viaja con el plugin; pide compilar en Rust y firmarlo para que Windows no avise.

Opción C
:   Electron: lo más completo, pero más de cien megas y el mismo problema de distribuir y firmar.

Recomendación
:   **A.** Usa lo que la SF ya exige (Python), no hay nada que compilar ni firmar, y, con sf_proxy dentro, es un solo programa de Python; si se queda corta, la interfaz en HTML pasa a Tauri sin rehacerla.

:::

## Ver el cambio al momento | La recarga en caliente y el estado del comentario | En caliente {#en-caliente}

**Con Vite y React Fast Refresh, la página no se recarga**: al guardar Claude un componente, Vite manda por el websocket el módulo nuevo y React cambia solo ese componente, conservando su estado, la ruta y la sesión. La isla está fuera del navegador y el puntero no es un módulo de Vite, así que la actualización no los toca: lo escrito, la lista y los estados siguen donde estaban.

**A veces Vite recarga la página entera**: al cambiar un archivo que no es un componente (un módulo que exporta otras cosas, la configuración, un CSS global en algunos casos). Entonces se pierde el estado de React, pero no la ruta, que está en la dirección, ni la sesión, que vuelve con la cookie de refresco. Los comentarios y lo que se estaba escribiendo están en la isla, que no se recarga; el puntero vuelve con la página.

**«Resuelto» cuando el cambio ya se ve.** Hoy un comentario pasa a «Resuelto» cuando la página aplica la versión nueva de su archivo. En una aplicación, sf_proxy cuenta como versión nueva cada mensaje `update` o `full-reload` de Vite que pasa por el websocket, y se lo dice a la isla por su canal de eventos: la isla pasa a «Resuelto» lo que estaba «En curso» desde antes de esa versión, y el puntero hace un destello en el elemento comentado si sigue en la pantalla. Así se ve el resultado junto al comentario. Decir a qué comentario responde cada cambio es de la tarea «Que cada cambio de una página diga a qué comentario responde» (529), y guardar el estado de cada comentario en sf_proxy, de «Que sf_proxy lleve el estado de cada comentario» (530): este diseño las aprovecha cuando estén.

> [!aviso]
> Si el proyecto fija otro puerto para el websocket de Vite (`server.hmr.clientPort`, habitual en Docker), la recarga sigue funcionando, pero va directa y sf_proxy no la ve: el comentario solo pasa a «Resuelto» con el aviso de Claude. El modo aplicación lo detecta y lo dice al abrir.

### Dónde y quién hace el cambio

**El servidor de desarrollo solo ve la carpeta en la que corre.** Si el cambio se hace en un worktree aparte, como las tareas de código de la SF, la pantalla no cambia hasta que se fusiona. Para ver el cambio al momento, el código que edita Claude y el que sirve Vite tienen que ser el mismo.

::: preguntas 2 plegables

### 3 · En qué rama y carpeta se hacen los retoques {recomendada=A} {: #p3}

En la SF, cada cambio de código va en la rama de su tarea, a menudo en un worktree aparte. Pero el servidor de desarrollo solo ve la carpeta en la que corre: si el cambio va a otra, la pantalla no cambia hasta fusionarlo. Con Vite en Windows (la recomendación de la pregunta sobre VirtualBox), esa carpeta es la del proyecto en Windows.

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

La aplicación se abre como un documento: Claude llama a la herramienta del mod con la dirección del servidor de desarrollo (`http://localhost:5173`), sf_proxy da de alta la aplicación en su puerto único y el navegador va a su entrada (con subdominio, `http://rehuse.localhost:<puerto>/__sf/entrar?t=…`), que deja la cookie de la SF y salta a la ruta pedida. Las aplicaciones de un proyecto se anotan en `.sf/proyecto.json` con su nombre, su dirección y, si se quiere, cómo se arranca, para abrirlas por su nombre («ReHuse web»).

::: preguntas 2 plegables

### 5 · Quién arranca el servidor de desarrollo {recomendada=B} {: #p5}

Para el ciclo en caliente tiene que estar en marcha el servidor de desarrollo del frontal (`npm run dev`). Hoy en ReHuse no lo hay: su web es la compilada, en la máquina virtual. Con Vite en Windows, arrancarlo es una orden en la carpeta del frontal; dentro de la máquina virtual, pasa por su script de administración.

Opción A
:   Lo arranca el propietario, o el script de su proyecto; la SF solo lo envuelve y, si no responde, dice cómo arrancarlo.

Opción B
:   La SF lo lanza con la orden anotada en el proyecto (en Windows, `npm run dev` en la carpeta del frontal), como hijo de la sesión, y lo para al cerrarla. Si corre en la máquina virtual, solo lo envuelve, como en A.

Recomendación
:   **B.** Con Vite en Windows es una orden local que muere con la sesión, sin procesos huérfanos, y abrir la aplicación desde Claude queda en un solo paso; si se eligiera Vite en la máquina virtual, A.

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

El modo aplicación conserva lo de hoy: escucha solo en `127.0.0.1`, cada apertura lleva su token y las peticiones de la SF van numeradas y con su ritmo limitado. Añade tres reglas. **Solo reenvía a destinos de la propia máquina**, así que no sirve para abrir nada de fuera. **El token no está en la página**, sino en una cookie `HttpOnly` de `/__sf/`, y las rutas de la SF exigen además el origen de la propia página; cada sesión de Claude habla con la isla con su propio token. Y **lo que llega al chat va marcado como comentario desde la aplicación**: el texto lo escribe el propietario en la isla, fuera de la página; un script de la aplicación solo podría fingir el elemento señalado, y Claude trata lo que llega como un comentario del propietario sobre la pantalla, no como una orden de otra cosa.

## Después | Extensiones que quedan fuera por ahora | Después {#despues}

Se mencionan para no cerrarles la puerta. **Aplicaciones sin servidor de desarrollo** (la web compilada de ReHuse en nginx): el mismo proxy sirve para comentar, y la pantalla se recarga entera cuando la versión compilada cambia; ver el cambio pide reconstruir, que tarda minutos. **Otros frameworks** (Vue, Svelte): el proxy y la recarga de Vite valen igual; solo cambia cómo se encuentra el componente. **El plugin de Vite** para el archivo y la línea exactos, si la pila de React no basta.

## Decidido | Lo que ya ha decidido el propietario | Decidido {#decidido}

| Nº | Decisión | Qué fija aquí |
| --- | --- | --- |
| 516 | La isla dinámica del kit de comentarios en caliente es una aplicación de escritorio | La interfaz del kit va en una ventana de escritorio, fuera de la página; en la página queda solo el puntero ([pregunta 8](#p8)). |
| 517 | sf_proxy mete el kit de comentarios como proxy inverso de la aplicación, con un solo puerto y enrutamiento | sf_proxy reenvía cada aplicación sin cambiar el proyecto, todas por su puerto, y reconoce a cuál va cada petición ([pregunta 1](#p1), y cómo, [pregunta 10](#p10)). |
| 518 | La isla de escritorio es el canal entre el propietario y Claude, y el monitor de los cambios | Lo que va y viene entre el propietario y Claude fuera del chat pasa por la isla, que sigue el estado de todo lo pedido; es su primera función de varias. |
| 519 | sf_proxy pasará a ser parte de la isla de escritorio | sf_proxy vive en la isla y no en cada sesión; el mod se registra en ella como cliente ([sf_proxy dentro de la isla](#proxy-en-la-isla)). |

## Separar | Lo que es de otras tareas | Separar {#separar}

::: tarjetas 2

### A las tareas del kit y sf_proxy ya en cola {: #a-tareas-529-530}

Qué comentario resuelve cada cambio y el estado de cada comentario en sf_proxy ya son de «Que cada cambio de una página diga a qué comentario responde» (529) y «Que sf_proxy lleve el estado de cada comentario» (530). Este diseño no las repite: las tareas de abajo las usan cuando estén.

### Esperar a la corrección de sf_proxy en curso {: #a-tarea-548}

«Que sf_proxy funcione en las páginas de ReHuse» (548) está en curso en su rama y toca el mismo archivo. La tarea del modo aplicación empieza cuando esa se cierre, para no pisarse.

:::

## Tareas | Las que salen, en orden hacia la prueba piloto con ReHuse | Tareas {#tareas}

| Orden | Tarea | Tipo | Qué hace |
| --- | --- | --- | --- |
| 1 | Preparar el frontal de ReHuse para desarrollar en Windows | implementar | En el proyecto ReHuse, en paralelo a las de la SF: `npm install` del frontal en Windows y, solo en desarrollo, `server.proxy` de Vite que manda `/api` a `https://localhost` (el nginx de la máquina virtual, por su reenvío) con `secure: false`; comprobar que `npm run dev` abre y se entra con un usuario. Es una tarea del proyecto ReHuse. |
| 2 | Que sf_proxy envuelva el servidor de desarrollo de una aplicación | implementar | El modo aplicación: todas por su puerto, enrutadas como se decida (pregunta 10), reenvío con websockets, cabeceras reescritas, el kit en el HTML, la entrada con cookie, rutas bajo `/__sf/`, una versión nueva por cada actualización de Vite y los canales de eventos del puntero y la isla. Con pruebas contra un Vite de prueba y, al acabar, contra el frontal de ReHuse. |
| 3 | Que el puntero señale un elemento de una aplicación React | implementar | Lo mínimo del kit que mete sf_proxy en la página: el modo comentar con resaltado, Alt+↑ y Ctrl+Mayús+clic, las pistas del elemento (ruta, accesibilidad, atributos, selector, texto cercano, componente React y su archivo) y el destello al resolverse; partir `comentarios.js` en un núcleo común y la descripción del sitio de un documento o de una aplicación. |
| 4 | Crear la isla de la sesión | implementar | Primera etapa de la isla: un solo programa con sf_proxy y la ventana, con la tecnología que se elija (pregunta 9), que el mod lanza como hoy lanza sf_proxy; ventana sin marco, siempre encima, píldora con sus estados, arrastrable, icono en la bandeja, atajos y accesibilidad; el canal de ida y vuelta y el monitor de lo pedido; un marco abierto a otras funciones de la SF, y sin ventana si no puede abrirla. En Windows, sin cerrar la puerta a macOS. |
| 5 | Abrir una aplicación del proyecto desde Claude | implementar | La herramienta del mod y `/sf_abrir` con la dirección o el nombre de la aplicación, las aplicaciones en `.sf/proyecto.json` (con la orden y la carpeta de su servidor de desarrollo) y el mensaje del comentario en el chat; si se elige que la SF lo arranque, el mod lanza `npm run dev` como hijo de la sesión y lo para al cerrarla. |
| 6 | Prueba piloto del ciclo en caliente con ReHuse | probar | En el equipo del propietario, con las cinco anteriores: abrir el frontal de ReHuse desde Claude, entrar, comprobar la cookie de refresco en `http://127.0.0.1` y el websocket de Vite a través de sf_proxy, y hacer retoques de punta a punta (comentario, cambio, pantalla al día, «Resuelto»). Lo que falle vuelve a la tarea que toca. |
| 7 | Que la isla sea una para todo el equipo | implementar | Segunda etapa: la isla, con sf_proxy dentro, independiente de las sesiones; el registro de sesiones con su token, el mod como cliente que pregunta y espera, varias sesiones y proyectos (cada sesión guarda y borra solo lo suyo), el arranque que se elija (pregunta 14) y la instantánea de páginas en el disco de la isla, sin romper los documentos abiertos. |
| 8 | Las reglas de los retoques en caliente | documentar | En la orquestación y el flujo de tareas, la tarea de retoques con su rama activa y quién aplica cada retoque, según lo que se decida (preguntas 3 y 4), y en «Cómo funciona…» el uso, con lo aprendido en la prueba piloto. |
| Aparte | Que los documentos de la SF usen la misma isla | implementar | Después de la prueba piloto: los comentarios y las respuestas de los documentos, en la isla de escritorio en lugar de la columna de herramientas, con el puntero en el documento; es un cambio del kit actual de los documentos. |