---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Señalas un elemento de tu aplicación y escribes qué cambiar; // Claude lo cambia y la pantalla se pone al día sola, sin recargar.
subtitulo: Cómo puede sf_proxy envolver el frontal React de un proyecto en desarrollo, en la misma máquina, para comentarlo como un documento y ver el cambio al momento.
version: Versión 1.9 · 18/12/2026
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

Se propone que **sf_proxy se ponga delante del servidor de desarrollo del frontal** (Vite, con `npm run dev`; no el back-end), en un solo puerto para todas las aplicaciones, que enruta cada petición a la suya, y que le meta al servirla el kit de comentarios. La aplicación sigue corriendo donde siempre; **lo único que cambia es la dirección por la que se entra**, la de sf_proxy (`rehuse.localhost:<puerto>`), que se guarda en marcadores o se abre desde la isla, sin pasar por Claude. El propietario entra con su usuario como siempre, señala un elemento y escribe «esto más pequeño» en la isla, una ventanita de escritorio siempre encima. El comentario llega al chat como los de un documento, con la pantalla (la ruta), el elemento, su texto, el componente React y su archivo. Claude cambia el código, Vite manda la actualización por su websocket, que pasa por sf_proxy, y **React Fast Refresh cambia el componente sin recargar la página ni perder el estado ni la sesión**. sf_proxy ve pasar esa actualización y el comentario pasa solo a «Resuelto».

Lo nuevo es el **modo aplicación** de sf_proxy (reenviar en vez de servir un archivo, websockets incluidos), el enrutamiento de varias aplicaciones por un solo puerto, la **isla de escritorio**, que es el canal de ida y vuelta con Claude y el monitor de todo lo pedido y su estado, con lo mínimo dentro de la página (el puntero que señala el elemento), y la forma de encontrar el componente en el árbol de React. Al ser solo local, no hacen falta certificados válidos ni acceso desde fuera.

Para el caso del propietario, con la aplicación en VirtualBox, la propuesta concreta está en [Recomendación para el caso de VirtualBox](#recomendacion-virtualbox). La isla se diseña en su tarea, «Diseñar la isla dinámica de la SF» (551); aquí, lo que toca a comentar ([La isla de escritorio](#isla)).

Hay **diez preguntas decididas** (el proxy inverso con un solo puerto; la isla como aplicación de escritorio y canal con Claude; el componente sacado del árbol de React; una tarea de retoques de interfaz por sesión; siempre un subagente; la SF lanza el servidor de desarrollo; de sf_proxy directamente a la isla del equipo; un subdominio por aplicación; Vite en la máquina virtual sobre el código de Windows; y todo retoque pasa por el principal), **seis pasan a la tarea de la isla** y **no queda ninguna abierta**. Salen **siete tareas**, más una aparte para llevar la isla a los documentos de la SF y la ya creada 554 para valorar la comunicación directa con el subagente.

**El servidor de desarrollo es solo el del frontal.** El back-end no cambia: las llamadas de la web a `/api` pasan tal cual por sf_proxy y por Vite hasta la API que ya corre en la máquina virtual, con su base de datos y su nginx.

**La primera prueba piloto es ReHuse**, en el equipo del propietario: las tareas que salen están ordenadas para llegar cuanto antes a un retoque de punta a punta en su frontal.

![](diagramas/ciclo-retoque.diagrama)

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
| El kit | En el HTML de la página, como `<script src="/__sf/kit.js">`, que la CSP `'self'` admite. |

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
:   **A**: un subdominio de `localhost` por aplicación (534). El propietario preguntó si complica la instalación y si seguirá entrando como siempre; respuesta: **no se instala nada, porque Chrome y Edge resuelven cualquier `*.localhost` a `127.0.0.1` por sí mismos, sin tocar el archivo `hosts` (Firefox no se ha comprobado aquí), y la aplicación sigue respondiendo en su dirección de siempre (`https://localhost`) sin el proxy, que es solo una puerta más.** Pegas reales: la sesión no se comparte entre `localhost` y `rehuse.localhost` (son orígenes distintos: se entra una vez por cada dirección); el certificado propio de ReHuse no afecta, porque el navegador solo ve `http://rehuse.localhost:<puerto>` de sf_proxy; y lo que no es un navegador (un script de Python o `curl` del sistema) puede no resolver `*.localhost`: en una prueba aquí, el resolvedor de Windows no lo resuelve, así que esas herramientas usan `127.0.0.1` y la cabecera `Host`.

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

El script de administración de ReHuse, como hoy: con Vite en la máquina virtual, la SF solo lo envuelve y, si no responde, dice cómo arrancarlo (533). La isla, con sf_proxy dentro, la abre el mod si no está.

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

El mensaje que llega al chat sigue la forma del de un documento: «Comentario desde la aplicación «ReHuse web», pantalla `/pacientes/12`, en «botón: Guardar» (`BotonGuardar` en `src/components/BotonGuardar.tsx`, dentro de `FormularioPaciente`)», el texto del propietario, el texto cercano y la referencia del comentario para contestar en la página. Para señalar bien en una aplicación, donde un botón son tres `div` anidados, el puntero tiene un **modo comentar**, que se activa desde la isla o con Ctrl+Mayús+clic: al pasar el ratón resalta el elemento, como el inspector del navegador, y Alt+↑ sube al contenedor.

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

**El diseño de la isla tiene su propia tarea**, «Diseñar la isla dinámica de la SF» (551): sus estados y gestos, posición y pantallas, varias sesiones, arranque y parada, accesibilidad, tecnología, el monitor y sus otras funciones de la SF. Aquí queda solo lo que toca a comentar una aplicación: qué se queda en la página, cómo viaja un comentario y cómo se llega a la prueba piloto.

**Para comentar, la isla es la ventanilla**: el comentario se escribe en ella y vuelve a ella la respuesta de Claude, con su estado (pedido, en curso, resuelto, confirmado o reabierto). «Resuelto» llega cuando sf_proxy ve pasar la recarga en caliente, es decir, cuando el cambio ya se ve. Cada cosa va al chat de la sesión que abrió la aplicación que se comenta.

### Lo que queda en la página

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

El puntero y la ventana de la isla **hablan con sf_proxy**, en el propio equipo: la isla, que lo lleva dentro; el puntero, directamente. El puntero manda a sf_proxy el elemento elegido y sf_proxy se lo pasa a la isla, que se expande con su sitio; la isla manda el comentario y sf_proxy lo lleva al mod y al chat. Al revés, la isla pide el modo comentar o ir a un elemento, y sf_proxy se lo dice al puntero de esa aplicación. Para que sea al momento, sf_proxy abre a cada una un **canal de eventos** (`text/event-stream`, de la biblioteca estándar de Python), por el que llegan también los estados y los avisos. Como la recarga en caliente no toca la isla, lo escrito no se pierde; tras una recarga entera de la página, el puntero vuelve con ella y se reconecta.

### sf_proxy dentro de la isla, y el camino a la prueba piloto {: #proxy-en-la-isla}

**sf_proxy pasa a ser parte de la isla** (decisión «sf_proxy pasará a ser parte de la isla de escritorio», 519): el servidor que sirve las páginas y las aplicaciones, enruta por un solo puerto, guarda tokens y estado y lleva lo que llega a Claude vive en el mismo programa que la ventana. Hoy es un hijo del mod que nace y muere con cada sesión de Claude Code (`hooks/proxy.ts`); en la isla deja de depender de la vida de una sesión y **el mod pasa de padre a cliente**.

**La transición, sin romper los documentos.** Los documentos se siguen sirviendo igual (`127.0.0.1:<puerto>/p/<token>/…`, con su token y su estado), y sus páginas no notan si sf_proxy es hijo del mod o vive en la isla. Lo que cambia es el mod: en vez de lanzar sf_proxy y leer sus líneas, se registra en la isla y le pregunta; la instantánea de páginas que hoy guarda el mod para recuperarlas tras un `/reload-plugins` la guarda la isla en el disco, porque ella no se recarga. Se hace **directamente la isla del equipo**, sin pasar por una isla por sesión (530): un solo programa con sf_proxy (con el modo aplicación) y la ventana, independiente de las sesiones, con el registro de sesiones y el mod como cliente. Es la isla que se prueba en ReHuse. Aparte de la pregunta de abajo, el resto del diseño de la isla es de su tarea.

Se hace **directamente la isla del equipo**, sin pasar por una isla por sesión (530): un solo programa con sf_proxy (con el modo aplicación) y la ventana, independiente de las sesiones, con el registro de sesiones y el mod como cliente. Es la isla que se prueba en ReHuse.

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
:   **B**: directamente la isla del equipo, con el registro de sesiones y el mod como cliente (530). Choca con la recomendación de la pregunta 13 del informe de «Diseñar la isla dinámica de la SF» (551), que proponía la isla de la sesión para la primera versión; ese informe no se toca aquí y su tarea tendrá que ajustarlo.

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

## Ver el cambio al momento | La recarga en caliente y el estado del comentario | En caliente {#en-caliente}

**Con Vite y React Fast Refresh, la página no se recarga**: al guardar Claude un componente, Vite manda por el websocket el módulo nuevo y React cambia solo ese componente, conservando su estado, la ruta y la sesión. La isla está fuera del navegador y el puntero no es un módulo de Vite, así que la actualización no los toca: lo escrito, la lista y los estados siguen donde estaban.

**A veces Vite recarga la página entera**: al cambiar un archivo que no es un componente (un módulo que exporta otras cosas, la configuración, un CSS global en algunos casos). Entonces se pierde el estado de React, pero no la ruta, que está en la dirección, ni la sesión, que vuelve con la cookie de refresco. Los comentarios y lo que se estaba escribiendo están en la isla, que no se recarga; el puntero vuelve con la página.

**«Resuelto» cuando el cambio ya se ve.** Hoy un comentario pasa a «Resuelto» cuando la página aplica la versión nueva de su archivo. En una aplicación, sf_proxy cuenta como versión nueva cada mensaje `update` o `full-reload` de Vite que pasa por el websocket, y se lo dice a la isla por su canal de eventos: la isla pasa a «Resuelto» lo que estaba «En curso» desde antes de esa versión, y el puntero hace un destello en el elemento comentado si sigue en la pantalla. Así se ve el resultado junto al comentario. Decir a qué comentario responde cada cambio es de la tarea «Que cada cambio de una página diga a qué comentario responde» (529), y guardar el estado de cada comentario en sf_proxy, de «Que sf_proxy lleve el estado de cada comentario» (530): este diseño las aprovecha cuando estén.

> [!aviso]
> Si el proyecto fija otro puerto para el websocket de Vite (`server.hmr.clientPort`, habitual en Docker), la recarga sigue funcionando, pero va directa y sf_proxy no la ve: el comentario solo pasa a «Resuelto» con el aviso de Claude. El modo aplicación lo detecta y lo dice al abrir.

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

**La aplicación sigue donde está**: en la máquina virtual, con su servidor de desarrollo. No hay que abrirla desde Claude: lo único que cambia es **por qué dirección se entra**, la de sf_proxy, que es la que mete el kit. Con el puerto único y un subdominio por aplicación ([pregunta 10](#p10)), esa dirección es fija, `http://rehuse.localhost:<puerto>/`, y se puede guardar en los marcadores del navegador; la isla también la abre con un clic, y Claude con la herramienta del mod cuando hace falta. Para que la dirección no cambie, sf_proxy (en la isla) usa siempre el mismo puerto.

**Sin enlace ni clave.** La dirección fija entra directa: sin token ni cookie de la SF, desde el marcador, la isla o Claude.

Las aplicaciones de un proyecto se anotan en `.sf/proyecto.json` con su nombre, la dirección de su servidor de desarrollo y, si se quiere, cómo se arranca: así la isla las lista y Claude las abre por su nombre («ReHuse web»).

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

## Decidido | Lo que ya ha decidido el propietario | Decidido {#decidido}

| Nº | Decisión | Qué fija aquí |
| --- | --- | --- |
| 516 | La isla dinámica del kit de comentarios en caliente es una aplicación de escritorio | La interfaz del kit va en una ventana de escritorio, fuera de la página; en la página queda solo el puntero ([pregunta 8](#p8)). |
| 517 | sf_proxy mete el kit de comentarios como proxy inverso de la aplicación, con un solo puerto y enrutamiento | sf_proxy reenvía cada aplicación sin cambiar el proyecto, todas por su puerto, y reconoce a cuál va cada petición ([pregunta 1](#p1), y cómo, [pregunta 10](#p10)). |
| 518 | La isla de escritorio es el canal entre el propietario y Claude, y el monitor de los cambios | Lo que va y viene entre el propietario y Claude fuera del chat pasa por la isla, que sigue el estado de todo lo pedido; es su primera función de varias. |
| 529 | El componente y su archivo se sacan del árbol de React en desarrollo | Sin tocar el proyecto: la cadena de componentes y el archivo de su pila ([pregunta 2](#p2)). |
| 530 | De sf_proxy de hoy se pasa directamente a la isla del equipo | Sin isla por sesión: la isla del equipo, con el registro de sesiones y el mod como cliente ([pregunta 16](#p16)). |
| 531 | Los retoques de interfaz van en una tarea por sesión, con su rama activa | Todos los retoques de interfaz en una sola tarea; los que impliquen backend se verán más adelante ([pregunta 3](#p3)). |
| 532 | Cada retoque de interfaz lo aplica un subagente | Siempre un subagente; la pantalla se pone al día al acabar ([pregunta 4](#p4)). |
| 533 | La SF arranca el servidor de desarrollo con la orden del proyecto | La SF lanza `npm run dev` con la orden anotada y lo para al cerrar la sesión ([pregunta 5](#p5)). |
| 534 | Un subdominio de `localhost` por aplicación | Cada aplicación en `<aplicación>.localhost:<puerto>`, con su origen, sin tocar el proyecto ni `hosts` ([pregunta 10](#p10)). |
| 535 | Vite corre en la máquina virtual sobre la carpeta del proyecto | Con la aplicación en VirtualBox, el servidor de desarrollo va en la máquina virtual (o un contenedor de ella), con sondeo y un reenvío más ([pregunta 7](#p7)). |
| 536 | Los retoques de interfaz pasan por el agente principal | Todo comentario llega al principal, que lanza un subagente o le escribe con `SendMessage`; la comunicación directa del proxy con el subagente se valorará después, en la tarea 554 ([pregunta 17](#p17)). |
| 519 | sf_proxy pasará a ser parte de la isla de escritorio | sf_proxy vive en la isla y no en cada sesión; el mod se registra en ella como cliente ([sf_proxy dentro de la isla](#proxy-en-la-isla)). |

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
| 2 | Que sf_proxy envuelva el servidor de desarrollo de una aplicación | implementar | El modo aplicación: todas por su puerto, enrutadas como se decida (pregunta 10), reenvío con websockets, cabeceras reescritas, el kit en el HTML, rutas bajo `/__sf/`, una versión nueva por cada actualización de Vite y los canales de eventos del puntero y la isla. Con pruebas contra un Vite de prueba y, al acabar, contra el frontal de ReHuse. |
| 3 | Que el puntero señale un elemento de una aplicación React | implementar | Lo mínimo del kit que mete sf_proxy en la página: el modo comentar con resaltado, Alt+↑ y Ctrl+Mayús+clic, las pistas del elemento (ruta, accesibilidad, atributos, selector, texto cercano, componente React y su archivo) y el destello al resolverse; partir `comentarios.js` en un núcleo común y la descripción del sitio de un documento o de una aplicación. |
| 4 | Crear la isla del equipo | implementar | Con el diseño de «Diseñar la isla dinámica de la SF» (551): un solo programa con sf_proxy y la ventana, independiente de las sesiones, con el registro de sesiones, el mod como cliente que pregunta y espera, varias sesiones y proyectos (cada sesión guarda y borra solo lo suyo) y la instantánea de páginas en el disco de la isla, sin romper los documentos abiertos; para la prueba piloto, al menos escribir y enviar un comentario, su estado y la respuesta de Claude, y abrir la entrada de cada aplicación. |
| 5 | Entrar en una aplicación por sf_proxy | implementar | Las aplicaciones en `.sf/proyecto.json` (nombre, dirección del servidor de desarrollo, orden y carpeta para arrancarlo), la dirección fija de cada una, la entrada (desde la isla, `/sf_abrir` o la herramienta del mod) y el mensaje del comentario en el chat; si Vite corre en Windows, el mod lanza `npm run dev` y lo para al cerrar la sesión; con Vite en la máquina virtual, solo lo envuelve. |
| 6 | Prueba piloto del ciclo en caliente con ReHuse | probar | En el equipo del propietario, con las cinco anteriores: abrir el frontal de ReHuse desde Claude, entrar, comprobar la cookie de refresco en `http://127.0.0.1` y el websocket de Vite a través de sf_proxy y el reenvío del 5173, y hacer retoques de punta a punta (comentario, cambio, pantalla al día, «Resuelto»). Lo que falle vuelve a la tarea que toca. |
| 7 | Las reglas de los retoques en caliente | documentar | En la orquestación y el flujo de tareas, la tarea de retoques con su rama activa y que siempre aplica un subagente (decisión 532), y en «Cómo funciona…» el uso, con lo aprendido en la prueba piloto. |
| Aparte | Que los documentos de la SF usen la misma isla | implementar | Después de la prueba piloto: los comentarios y las respuestas de los documentos, en la isla de escritorio en lugar de la columna de herramientas, con el puntero en el documento; es un cambio del kit actual de los documentos. |
| 554 (creada) | Que sf_proxy hable directamente con el subagente de retoques | investigar | Fase siguiente a la prueba piloto: valorar que un subagente de retoques consulte a sf_proxy por los comentarios nuevos, para más inmediatez, porque ya tiene el contexto una vez creado (opción B de la pregunta 17). |
