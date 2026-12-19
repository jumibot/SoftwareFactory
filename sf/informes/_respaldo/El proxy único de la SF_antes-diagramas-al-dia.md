---
antetitulo: Software Factory · Informe de diseño · Diciembre 2026
lema: Un solo sf_proxy para todo el equipo, // en un solo puerto.
subtitulo: Cómo será el sf_proxy del futuro: un proceso para todas las sesiones y proyectos, que sirve los documentos, reenvía las aplicaciones y atiende a la isla y a SF desktop.
version: Versión 1.5 · 18/12/2026
estado: Decidido · Tarea 555
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de diseño
pie: Informe de la tarea «Diseñar el proxy único de la SF: un solo proxy y un solo puerto para todos los proyectos» (555). Parte del código de sf_proxy (tools/sf_proxy.py) y del mod (hooks/proxy.ts, register.tsx), del diseño con puerto único de las versiones 1.6 a 2.0 del informe «Comentar una aplicación web en marcha» y del informe «La isla dinámica de la SF». Espera la decisión del propietario de la Software Factory.
---
# El proxy único de la SF

> **Alcance**
> Solo para desarrollo en el equipo y su LAN: **no se diseña protección**. Primer caso: Windows Home con la aplicación en VirtualBox, en NAT; el piloto es ReHuse, con datos ficticios. La versión mínima de hoy (un sf_proxy por sesión que ya reenvía a la aplicación) es de la tarea 549; la isla y SF desktop se diseñan en sus tareas, y aquí solo cuenta lo que piden al proxy.

## Resumen | Un proceso, un puerto, todos los clientes | Resumen {#resumen}

Se propone **un solo sf_proxy por equipo**, en un **puerto fijo**, en su propio proceso, que no nace ni muere con las sesiones de Claude Code. Es la capa del medio de la SF: debajo, las sesiones, cada una con su mod; encima, sus clientes, que **solo hablan con las sesiones a través de él**: la isla dinámica y SF desktop en el escritorio, y las páginas en el navegador.

Mira la dirección de cada petición: `127.0.0.1:<puerto>/p/<token>/` son los documentos de la SF, como hoy, y `<aplicación>.localhost:<puerto>` es cada aplicación en marcha, reenviada a su servidor de desarrollo con su HMR, sus rutas, `/api` y sus cookies. Lo que llega para Claude se apunta en un **registro en disco** que sabe **de qué proyecto es cada cosa** y lo entrega a la sesión de ese proyecto, que es una como mucho; y **el mod de cada sesión pasa de padre a cliente**: se registra, manda sus datos y recoge lo suyo.

![](diagramas/proxy-unico-piezas.diagrama)

Ni la isla ni SF desktop se construyen hasta que exista la **versión 1** de este proxy, así que esa versión enruta también lo que piden los dos: la isla, el pulso, la suscripción, los cambios y la bandeja; SF desktop, las sesiones abiertas, sus acciones con su resultado y los avisos de cambio de la cola. **No queda ninguna pregunta abierta**: el propietario contestó las ocho. La [planificación](#tareas) ordena **ocho tareas** hasta la versión 1, con lo que se comprueba primero.

## La versión 1 | Lo que la isla y SF desktop necesitan para arrancar | Versión 1 {#v1}

**La versión 1 es la que deja empezar a la isla y a SF desktop**: todo lo que piden al proxy y todo lo que hoy hace el de cada sesión, en un solo proceso. Lo demás espera a que algo lo pida.

::: columnas

#### Entra en la versión 1

- Un proceso por equipo, en un puerto fijo, con su arranque y su parada ([proceso](#proceso)).
- El registro por proyecto, con su sesión viva, sus páginas y sus aplicaciones, en disco.
- El mod como cliente: se registra, manda sus datos y recoge lo suyo.
- Los documentos, con las rutas de hoy.
- Las aplicaciones por subdominio, con el reenvío de la versión mínima.
- Las rutas de los clientes del equipo: estado, eventos, enviar, cambios, activar un proyecto y el uso de la suscripción, para la isla; las acciones con su resultado y el aviso de cambio de la cola, para SF desktop.
- El paso desde el proxy de hoy, con corte limpio, y la actualización en marcha.

|||

#### Después

- Hablar directamente con un subagente de retoques (tarea 554).
- Abrir el proxy a otros equipos de la LAN: `*.localhost` solo funciona en el propio equipo y pediría otros nombres.
- Protecciones y mejores medidas de seguridad al abrirlo a otros equipos: quién puede conectarse, cifrado y límites. La versión 1 no lleva ninguna, porque es solo para desarrollo en el propio equipo.

:::

**Lo mínimo para que la isla arranque son cinco cosas**; sin cualquiera de ellas, una de sus funcionalidades se queda sin datos o sin salida.

::: tarjetas 3 plegables

### El estado al abrirse {color=turquesa icono=lupa}

Qué es
:   Una sola petición que devuelve todo: proyectos con sesión, su pulso, su foco, los cambios abiertos, la bandeja y la suscripción.

Para qué
:   El monitor de los proyectos activos y el pulso, nada más abrirse o tras reconectar.

Por qué no basta con menos
:   Los eventos solo traen lo que cambia: sin el estado entero, la isla no sabe qué había antes de conectarse.

### Los eventos {color=turquesa icono=aviso}

Qué es
:   Un canal abierto por el que el proxy avisa de cada cambio en el momento.

Para qué
:   Que el pulso, el foco, «Cambios» y la bandeja se muevan solos, sin recargar.

Por qué no basta con menos
:   Preguntar el estado cada pocos segundos daría retraso y trabajo de más; la isla es un monitor y tiene que ir al día.

### Enviar a un proyecto {color=naranja icono=dialogo}

Qué es
:   Lo que el propietario escribe en la isla, o su respuesta a la bandeja, llevado a la sesión de un proyecto.

Para qué
:   La bandeja de ida y vuelta, activar un proyecto y confirmar o reabrir un cambio.

Por qué no basta con menos
:   Sin ello la isla solo mira: no hay canal entre el propietario y Claude fuera del chat (518).

### Los datos de cada sesión {color=verde icono=codigo}

Qué es
:   Lo que cada mod manda en cada cambio: turno, tareas en curso, subagentes, listas para probar y foco.

Para qué
:   El monitor, el pulso y el foco de cada proyecto.

Por qué no basta con menos
:   Solo la sesión sabe sus turnos y sus subagentes; el proxy no los puede leer del disco.

### El uso de la suscripción {color=verde icono=check}

Qué es
:   El último uso de 5 horas y 7 días, que deja el envoltorio de la línea de estado (523).

Para qué
:   Las cifras de la suscripción en el pulso (542).

Por qué no basta con menos
:   Es la única fuente documentada de esos datos, y la isla no tiene otra forma de verlos.

:::

**SF desktop pide además tres cosas**, porque lleva la gestión y no solo mira. Lanzar SF desktop lo hace la isla en el propio equipo, sin pasar por el proxy.

::: tarjetas 3

### Qué proyectos tienen sesión {color=turquesa icono=carpeta}

Qué es
:   El mismo estado y los mismos eventos de la isla.

Para qué
:   Saber en qué proyectos se pueden pulsar acciones; en los demás, solo mira (543).

Por qué no basta con menos
:   Sin sesión viva la acción se rechaza: hay que saberlo antes de ofrecerla.

### Una acción y su resultado {color=naranja icono=rama}

Qué es
:   Llevar una acción a la sesión de un proyecto, que la ejecuta como su panel, y traer su resultado.

Para qué
:   Toda la gestión de la cola y del panel desde fuera de las sesiones.

Por qué no basta con menos
:   Solo la sesión escribe su cola; sin el resultado, SF desktop no sabe si la acción salió bien.

### El aviso de cambio de la cola {color=verde icono=aviso}

Qué es
:   La sesión avisa por el proxy cuando cambia la cola de su proyecto.

Para qué
:   Que SF desktop vuelva a leerla del disco y se vea al día.

Por qué no basta con menos
:   Leer las colas de todos los proyectos sin parar costaría mucho; el aviso dice cuándo hace falta.

:::

## Un proceso para el equipo | Quién lo arranca, cuándo muere y dónde vive | Proceso {#proceso}

**Un solo proceso, el suyo, atiende todos los proyectos**; la isla, SF desktop y los mods son sus clientes. No depende de ninguna sesión: al cerrar una, sus páginas quedan sin destinatario, pero el proxy sigue sirviendo las de las demás. Deja en la carpeta de datos de la SF del equipo un **archivo de estado** con su puerto, su versión, su número de proceso y la clave de los clientes; así lo encuentra cada mod sin lanzarlo y sabe si es de su versión.

**Lo arranca quien lo necesita**: el mod, si no responde, y cuando exista la isla, también ella al iniciar Windows. **Solo se para con una orden**, nunca al cerrar una sesión. Lanzarlo desde el mod pide que **sobreviva al mod**: hoy el hijo muere con el módulo. Se hace con un lanzador que arranca el proxy desligado y acaba enseguida; que Claude Code lo permita en Windows se comprueba lo primero, en la tarea del proceso.

::: preguntas 2

### 1 · Si el proxy vive en su propio proceso o dentro del programa de la isla {recomendada=A estado=decidida elegida=A} {: #p1}

Se decidió que sf_proxy sería parte de la isla, en el mismo programa (519). Después, que la isla no se construye hasta que el proxy único tenga su versión 1 (539), y que la SF son tres capas, con sf_proxy en medio y la isla y SF desktop como clientes (541). Falta fijar si esa capa es un proceso aparte o va dentro del programa de la isla.

Opción A
:   Aparte: el proxy es su propio proceso, y la isla, SF desktop y los mods son sus clientes. Cambia la decisión 519.

Opción B
:   Dentro de la isla: cuando llegue, la isla carga el código del proxy en su programa, y sin ventana sigue sirviendo (528).

Recomendación
:   **A.** Un fallo o una actualización de la ventana no desconecta ninguna página, y los tres clientes hablan igual con él.

Decisión
:   **A**: su propio proceso (549, que sustituye a la 519).

### 2 · Quién arranca el proxy y cuándo se para {recomendada=A estado=decidida elegida=A} {: #p2}

Hoy cada sesión lanza su sf_proxy al abrir la primera página y lo para al cerrarse o con `/clear`. El proxy único no es de ninguna sesión. La isla arrancará con Windows (524), pero hasta que exista no hay quien lo levante solo.

Opción A
:   Lo arranca el mod que lo necesita si no responde, y cuando exista la isla, también ella al iniciar Windows. Solo se para con una orden; nunca al cerrar una sesión.

Opción B
:   Igual que A, pero se para solo tras 30 minutos sin sesiones ni páginas abiertas.

Opción C
:   Un acceso en el inicio de Windows desde ya, sin arranque desde el mod.

Recomendación
:   **A.** Siempre está cuando hace falta, sin instalar nada hasta que llegue la isla; pararlo no ahorra casi nada y obliga a reconectar.

Decisión
:   **A** (550).

:::

## Sesiones, proyectos y mensajes | El registro y cómo llega cada cosa a su sesión | Registro {#registro}

**El registro es la memoria del proxy**, en disco: un reinicio no pierde nada. **Se organiza por proyecto**, porque lo importante es el proyecto y no la sesión: un proyecto solo admite una sesión bajo la SF, así que tiene **como mucho una sesión viva**. De cada proyecto guarda su carpeta, su sesión viva con sus datos (turno, tareas en curso, subagentes, listas para probar y foco), sus páginas abiertas, sus aplicaciones (nombre y dirección de su servidor de desarrollo), lo que su sesión aún no ha recogido y cada cambio con su estado; y, del equipo, el último uso de la suscripción.

Un **documento** es del proyecto de la sesión que lo abrió, por su token. Una **aplicación** no lleva token: su dirección es fija, se guarda en marcadores y es de su proyecto. Todo lo que llega va a **la sesión del proyecto** por su mod, y de ahí al principal, nunca a un subagente (536). Si la sesión cambia, lo que estaba en camino pasa a la nueva. **Si el proyecto no tiene sesión viva, el proxy no acepta lo que llega para él** (comentarios, respuestas, acciones) ni guarda nada para después: las páginas del proyecto, documentos y aplicaciones, ponen su botón de enviar en rojo y dicen que no hay sesión; cuando vuelve una, el botón vuelve solo a su estado normal, con la reconexión. Cómo se conecta cada sesión, en [Los clientes](#clientes). La isla se entera de cada paso por sus eventos.

![](diagramas/proxy-unico-mensaje.diagrama)

::: preguntas 3

### 3 · A qué sesión va un comentario hecho en una aplicación {recomendada=A estado=decidida elegida=A} {: #p3}

Una aplicación se abre por su dirección fija (`rehuse.localhost:<puerto>`), sin pasar por Claude, y puede haber varias sesiones abiertas en su proyecto. Los retoques de interfaz van en una tarea por sesión con su rama activa (531).

Opción A
:   A su sesión dueña: la última que la abrió o empezó una tarea de retoques en ese proyecto. Si no hay ninguna viva, el comentario espera y la página y la isla lo dicen.

Opción B
:   A todas las sesiones de su proyecto.

Opción C
:   El propietario elige la sesión en la isla cada vez.

Recomendación
:   **A.** Va a la sesión que tiene la rama activa, sin duplicar el trabajo ni pedir nada al propietario.

Decisión
:   **A**: a la sesión de su proyecto (551).

### 4 · Cómo recibe el mod lo de su sesión {recomendada=A estado=decidida elegida=A} {: #p4}

Hoy el mod lee lo que llega de las páginas en la salida de su hijo, línea a línea. Con el proxy aparte, el mod tiene que pedírselo, y solo sabe hacer peticiones HTTP.

Opción A
:   Una espera larga: el mod pide «lo mío desde el número N» y el proxy contesta en cuanto hay algo, o a los 25 segundos vacío; el mod vuelve a pedir.

Opción B
:   Un canal de eventos abierto todo el tiempo, si el `fetch` del mod sabe leer una respuesta que no acaba.

Opción C
:   Un buzón en disco por sesión, que el mod lee en su latido.

Recomendación
:   **A.** Funciona con cualquier `fetch`, entrega al momento y, con el número, no se pierde ni se repite nada tras un corte.

Decisión
:   **A**: la espera larga numerada (552).

### 7 · Qué pasa con lo que llega para una sesión que no está {recomendada=A estado=decidida elegida=C} {: #p7}

Hoy, si la sesión se cierra, su sf_proxy muere y la página queda sin conexión. Con el proxy único la página sigue conectada aunque su sesión no esté, por ejemplo tras cerrar Claude o durante un `/reload-plugins`.

Opción A
:   Espera en el registro hasta 7 días por si la sesión vuelve (al reanudarla); la página y la isla dicen «sin sesión: se entrega al volver». Con `/clear` se borra, como hoy (515).

Opción B
:   Se rechaza: la página dice que no hay sesión.

Opción C
:   Pasa a otra sesión viva del mismo proyecto.

Recomendación
:   **A.** No se pierde nada de lo escrito y no salta a una sesión que no sabe de qué va.

Decisión
:   **C**, con un matiz del propietario: lo importante es el proyecto, no la sesión, y un proyecto solo admite una sesión bajo la SF. Lo que llega va a la sesión viva del proyecto (553); el registro y el enrutado se organizan por proyecto.

:::

## Enrutado | Qué pide cada cliente y por dónde va | Enrutado {#enrutado}

**El proxy decide por la cabecera `Host` y después por la ruta.** `127.0.0.1:<puerto>` o `localhost:<puerto>` llevan a lo de la SF; `<aplicación>.localhost:<puerto>` lleva a esa aplicación, y todo lo suyo se reenvía salvo `/__sf/`. Un subdominio desconocido da una página con las aplicaciones registradas. El nombre de una aplicación es único en el equipo; si otro proyecto repite uno, su registro se rechaza y lo dice. Cada familia de rutas tiene su prefijo, y las de los clientes del equipo (`/_equipo/`) son las mismas para la isla y para SF desktop.

| Petición | Quién la envía | A quién va | Ruta y canal | Cuándo |
| --- | --- | --- | --- | --- |
| Servir un documento | Navegador | Proxy | `GET /p/<token>/…`, HTTP | v1 |
| Respuestas y comentarios de un documento | Página | Sesión de su proyecto | `POST /api/…`, HTTP | v1 |
| Estado, acuses y avisos de un documento | Página | Proxy | `GET /sf/estado`, HTTP cada pocos segundos | v1 |
| La aplicación: páginas, `/api`, cookies | Navegador | Su servidor de desarrollo | Todo bajo `<app>.localhost`, HTTP | v1 |
| HMR de Vite | Navegador | Su servidor de desarrollo | El mismo, websocket de paso | v1 |
| El kit y los comentarios de la aplicación | Puntero | Sesión de su proyecto | `/__sf/kit.js` y `POST /__sf/comentario`, HTTP | v1 |
| Estados para el puntero | Proxy | Puntero | `GET /__sf/eventos`, eventos | v1 |
| Registrarse y despedirse | Mod | Proxy | `POST /_mod/sesion`, HTTP | v1 |
| Abrir una página, acusar, avisar | Mod | Proxy | `/_mod/registrar`, `/_mod/acuse`, `/_mod/aviso`, HTTP, como hoy | v1 |
| Lo de su sesión | Proxy | Mod | `GET /_mod/eventos?desde=N`, espera larga numerada | v1 |
| Datos de la sesión: turno, tareas, subagentes, foco | Mod | Clientes del equipo | `POST /_mod/datos` en cada cambio, HTTP | v1 |
| Uso de la suscripción: 5 horas y 7 días | Envoltorio de la línea de estado | Clientes del equipo | `POST /_equipo/uso` en cada refresco, HTTP | v1 |
| El pulso y el estado de todo al abrirse | Isla | Proxy | `GET /_equipo/estado`, HTTP | v1 |
| Cada cambio: pulso, foco, suscripción, cambios y su estado, bandeja | Proxy | Isla | `GET /_equipo/eventos`, eventos | v1 |
| Escribir a un proyecto o contestar la bandeja | Isla | Sesión del proyecto | `POST /_equipo/enviar`, HTTP | v1 |
| Confirmar o reabrir un cambio | Isla | Proxy y sesión | `POST /_equipo/cambio`, HTTP | v1 |
| Activar un proyecto | Isla | Proxy | `POST /_equipo/activar`, HTTP; traer su terminal al frente lo hace la isla | v1 |
| Quién eres y qué versión | Mod y clientes | Proxy | `GET /sf/quien`, HTTP | v1 |
| Parar o reiniciar | Mod y clientes | Proxy | `POST /_mod/parar`, HTTP | v1 |
| Qué proyectos tienen sesión abierta | SF desktop | Proxy | `GET /_equipo/estado` y sus eventos, los mismos de la isla | v1 |
| Llevar una acción a una sesión | SF desktop | Sesión del proyecto | `POST /_equipo/accion`, entregada al mod en su espera, como lo demás | v1 |
| El resultado de la acción | Mod | SF desktop | `POST /_mod/resultado`, y al cliente por `/_equipo/eventos` | v1 |
| La cola de un proyecto ha cambiado | Mod | SF desktop | `POST /_mod/datos` con el aviso, y al cliente por `/_equipo/eventos`; SF desktop la vuelve a leer del disco | v1 |

Los eventos son `text/event-stream`, de la biblioteca estándar de Python: van en un solo sentido, y lo que va al revés es una petición. El envoltorio de la línea de estado es el de la decisión 523: deja el último uso al proxy y encadena la línea de estado que ya hubiera. Sin sesión viva en el proyecto, las peticiones para él (`/api/…`, `/__sf/comentario`, `/_equipo/enviar`, `/_equipo/accion`) se rechazan, y la página lo sabe por su consulta de estado o sus eventos.
{: .nota}

## El puerto fijo | Una dirección que no cambia | Puerto {#puerto}

**El puerto es fijo porque forma parte de la dirección de cada aplicación.** Un ejemplo, con datos ficticios: guardas en marcadores `http://rehuse.localhost:7700/ejercicios` y entras en ReHuse con tu usuario.

| | Hoy, en el 7700 | Mañana, si el proxy arrancara en el 7701 |
| --- | --- | --- |
| El marcador | Lleva a la pantalla de ejercicios | Apunta al 7700, donde ya no escucha nadie: no lleva a ningún sitio |
| Tu sesión en ReHuse | Sigue iniciada | Para el navegador, `:7701` es otro sitio: lo que la aplicación guardó para el 7700 no vale y hay que volver a entrar |

Por eso el proxy usa siempre el mismo puerto, un número fijo de la SF que se puede cambiar en la configuración del equipo, y **si está ocupado, no arranca y lo dice** (554), en vez de tomar otro en silencio. Si el puerto lo tiene otro sf_proxy, el mod lo encuentra por su archivo de estado y `/sf/quien`, y lo usa. **Si lo tiene otro programa, el proxy no arranca** y el mod (y la isla, si está abierta) dice qué programa lo ocupa y cómo cambiar el puerto en la configuración; sin proxy, las páginas se leen desde el disco, sin comentarios.

::: preguntas 1

### 5 · Qué hace el proxy si su puerto fijo está ocupado por otro programa {recomendada=A estado=decidida elegida=A} {: #p5}

Hoy cada proyecto tiene su puerto, que elige el sistema la primera vez y se repite; si está ocupado, toma otro y las páginas abiertas no reconectan. Con un solo puerto para todo, perderlo afecta a todos los proyectos.

Opción A
:   No arranca: el mod y la isla dicen qué programa lo ocupa y cómo cambiar el puerto en la configuración. Sin proxy, las páginas se leen desde el disco, sin comentarios.

Opción B
:   Toma el siguiente libre y lo anuncia en su archivo de estado; los marcadores y las sesiones de las aplicaciones de ese día no valen.

Recomendación
:   **A.** Es raro, y un puerto que cambia rompe en silencio los marcadores y las cookies; mejor decirlo una vez y fijarlo.

Decisión
:   **A** (554).

:::

## Reconexión y transición | Las páginas reconectan solas | Transición {#transicion}

**Las páginas reconectan solas si el proxy vuelve en el mismo puerto con sus tokens**: el kit ya reintenta cada 5 segundos. Con el registro en disco y el puerto fijo, eso cubre casi todo.

::: tarjetas 2 plegables

### Se reinicia el proxy {color=turquesa icono=rama}

Por un fallo, una actualización o un reinicio del equipo. Vuelve con el registro, en el mismo puerto; las páginas y, si están abiertas, la isla y SF desktop reconectan, y cada mod recoge lo que le faltaba.

### Se recarga, se cierra o cambia la sesión {color=naranja icono=dialogo}

Un `/reload-plugins` no toca el proxy, y el mod recoge después lo que le faltaba. Al cerrar Claude, las páginas siguen conectadas, pero con el botón de enviar en rojo hasta que vuelva una sesión del proyecto.

### Un /clear {color=frambuesa icono=aviso}

Borra las páginas de esa sesión, como hoy (515); sus tokens dejan de valer.

### Se actualiza el plugin {color=verde icono=codigo}

El mod compara su versión con la del proxy (`/sf/quien`); si la del proxy es más vieja, le pide reiniciarse: guarda el registro, sale y el lanzador arranca el nuevo en el mismo puerto. Las páginas reconectan solas.

:::

**Del de hoy al único, con corte limpio.** Las páginas abiertas con el sf_proxy de hoy, cada una en el puerto de su proyecto, dicen «sin conexión» al pasar al proxy único y se vuelven a abrir una vez; no se mantienen los puertos de hoy.

::: preguntas 2

### 6 · Qué pasa con las páginas abiertas con el sf_proxy de hoy {recomendada=A estado=decidida elegida=B} {: #p6}

Hoy cada proyecto usa su propio puerto, y las páginas abiertas, también las de la versión mínima de comentar una aplicación, solo reconectan en ese puerto. El proxy único escucha en otro.

Opción A
:   Durante 7 días el proxy único escucha también en los puertos de hoy de cada proyecto, con los tokens que le entregan los mods; después los suelta.

Opción B
:   Corte limpio: esas páginas dicen «sin conexión» y se vuelven a abrir una vez.

Recomendación
:   **A.** Nada se rompe al actualizar, y escuchar en unos puertos más es poco código que se quita después.

Decisión
:   **B**: corte limpio (555).

### 8 · Cómo se actualiza el proxy que ya está en marcha {recomendada=A estado=decidida elegida=A} {: #p8}

El proxy ya no muere con las sesiones, así que al actualizar el plugin sigue corriendo con el código viejo. Las sesiones nuevas traen el mod nuevo.

Opción A
:   El mod compara su versión con la del proxy (`/sf/quien`); si es más vieja, le pide reiniciarse: guarda el registro, sale y el lanzador arranca el nuevo en el mismo puerto.

Opción B
:   Sigue el viejo hasta que el propietario lo reinicie o reinicie el equipo.

Recomendación
:   **A.** Las páginas no lo notan, porque reconectan solas, y nunca convive un mod nuevo con un proxy viejo.

Decisión
:   **A** (556).

:::

## Tolerancia a fallos | Cada pieza repara sola lo que ve | Fallos {#fallos}

**Las comunicaciones de la SF se reparan solas** (562): cada pieza vigila lo que puede ver y lo arregla sin que el usuario lo note. **Solo se le dice lo que no se puede arreglar solo**: el puerto ocupado por otro programa, la aplicación cuyo servidor de desarrollo no responde y el proyecto sin sesión viva.

| Defecto | Quién lo ve | Cómo lo ve | Cómo se repara | ¿Lo ve el usuario? |
| --- | --- | --- | --- | --- |
| Una sesión desaparece sin darse de baja | Proxy | No renueva su espera larga en 60 segundos, o su proceso de Claude Code ya no existe | La da de baja; sus páginas pasan al botón en rojo hasta que vuelva una sesión del proyecto | Solo el botón en rojo |
| El proxy cae o no responde | Mod | Falla una petición o se corta la espera | Lo vuelve a arrancar y se registra de nuevo; el registro en disco lo trae todo | No |
| Un mod pierde mensajes, por un corte o un `/reload-plugins` | Mod | El número de lo último recibido | Pide desde ese número y recibe lo que faltaba, sin repetir nada | No |
| Una página pierde la conexión | Página | Falla su consulta | Reconecta cada 5 segundos, con lo elegido intacto | Solo el indicador, mientras dura |
| La isla o SF desktop pierden la conexión | Ese cliente | Se corta su canal de eventos | Reconectan y piden el estado entero | No |
| El registro en disco está dañado | Proxy, al arrancar | No lo puede leer | Lo aparta y lo rehace con los mods vivos, que se registran de nuevo con sus páginas | No |
| El proxy es de una versión más vieja que el mod | Mod | `/sf/quien` | Le pide reiniciarse en el mismo puerto (556) | No |
| El servidor de desarrollo de una aplicación no responde | Proxy | Falla el reenvío | Página de espera con el aviso, que reintenta sola y carga la aplicación al volver | Sí: puede hacer falta arrancarlo |
| Otro programa ocupa el puerto fijo | Proxy, al arrancar | No puede escuchar | No arranca y dice qué programa es y cómo cambiar el puerto (554) | Sí |

## Los clientes | Las sesiones, la isla y SF desktop | Clientes {#clientes}

**El proxy funciona solo con los mods de las sesiones**: sirve los documentos y las aplicaciones y lleva los mensajes a cada proyecto, esté o no abierta la isla o SF desktop. Esos dos son **clientes opcionales**, que se conectan cuando están abiertos.

**Al abrir una sesión de Claude Code, su mod se conecta al proxy**, sin que nadie lo pida:

1. busca el proxy por su archivo de estado y, si no responde, lo arranca;
2. se registra con su proyecto, y si el proyecto ya tenía otra sesión, la sustituye, porque la SF solo está activa en una;
3. abre su espera larga numerada: pide «lo mío desde el número N» y el proxy contesta en cuanto hay algo, o a los 25 segundos vacío; tras un corte no se pierde ni se repite nada.

Desde ese momento manda sus datos en cada cambio y recibe lo de su proyecto. **Al acabar la sesión, se da de baja**; si no llega a hacerlo, el proxy ve que ya no existe y la da de baja él ([Tolerancia a fallos](#fallos)). Desde entonces, y hasta que se abra otra sesión del proyecto, el proxy no acepta lo que llega para él y sus páginas ponen el botón de enviar en rojo.

**Para la isla y SF desktop, el proxy es la única puerta a las sesiones** (541). Al abrirse, la isla le pide el estado, escucha sus eventos (el pulso, la suscripción, los cambios y la bandeja) y le manda lo que escribe el propietario; no guarda nada que el proxy ya tenga. SF desktop, la gestión multiproyecto, usa las mismas rutas de `/_equipo/` para saber qué proyectos tienen sesión, y además lleva acciones a cada sesión y recibe su resultado y los avisos de cambio de la cola; la cola la lee del disco, sin el proxy. Lanzar SF desktop lo hace la isla en el propio equipo.

## Planificación | Las tareas hasta la versión 1, y lo que arranca después | Planificación {#tareas}

**El camino es corto y tiene dos tramos en paralelo.** Primero se comprueba lo que condiciona todo; después, el proceso del proxy; tras él, el mod y las aplicaciones a la vez; tras el mod, las rutas de los clientes y el paso al proxy único a la vez. La prueba con dos sesiones y ReHuse cierra la versión 1: ese es el **hito**, y desde él arrancan la isla (539) y SF desktop (548), sin esperarse una a otra.

> [!aviso]
> **Lo primero, porque condiciona todo:** comprobar que en Windows un proceso lanzado desde el mod sigue vivo cuando el mod muere (un `/reload-plugins`, cerrar la sesión). Si no sobrevive, el proxy no puede arrancarlo el mod y hay que buscar otro arranque antes de seguir.

![](diagramas/proxy-unico-plan.diagrama)

| Orden | Tarea | Tipo y tamaño | Depende de | Entrega | Cómo se prueba |
| --- | --- | --- | --- | --- | --- |
| 0 | Comprobar que el proceso lanzado desde el mod sobrevive al mod | investigar · pequeña | Nada | Cómo arrancar el proxy desligado en Windows, o por qué no se puede | Lanzarlo desde un mod de prueba, recargar el mod y cerrar la sesión: el proceso sigue |
| Antes | La versión mínima de comentar una aplicación (549) | implementar | Su propia tarea | El reenvío a la aplicación, con HMR, `/api` y cookies, sobre el sf_proxy de cada sesión | La suya, con ReHuse |
| 1 | El proceso del proxy único | implementar · grande | 0 | Puerto fijo, lanzador desligado, archivo de estado, `/sf/quien`, registro por proyecto en disco, documentos con las rutas de hoy, parada por orden y aviso si el puerto está ocupado | Pruebas del servidor: arrancar, servir un documento, reiniciar sin perder el registro, puerto ocupado |
| 2 | El mod como cliente del proxy único | implementar · mediana | 1 | Conectarse al abrir la sesión, espera larga numerada, datos de la sesión, abrir páginas y avisar, baja al acabar, rechazo sin sesión y botón en rojo | Dos sesiones de prueba: registro, sustitución, `/reload-plugins` sin perder mensajes, botón en rojo al cerrar |
| 3 | Las aplicaciones por subdominio | implementar · mediana | 1 y la versión mínima | El reenvío de la versión mínima, enrutado por `Host`, con cada aplicación en su proyecto y los eventos del puntero | Un Vite de prueba por su subdominio: HMR, una ruta de la SPA recargada, `/api` y una cookie |
| 4 | Las rutas de los clientes del equipo | implementar · mediana | 2 | Estado, eventos, enviar, cambios, activar, suscripción, acciones con su resultado y aviso de cambio de la cola | Un cliente de prueba sin ventana que hace de isla y de SF desktop |
| 5 | Paso al proxy único y actualización en marcha | implementar · pequeña | 2 | Fin del sf_proxy de cada sesión, con corte limpio, y reinicio por versión | Actualizar el plugin con páginas abiertas: dicen «sin conexión» y se reabren; un proxy viejo se reinicia solo |
| 6 | Probar el proxy único con dos sesiones y ReHuse | probar · mediana | 3, 4 y 5 | La versión 1 lista: **el hito** | Dos proyectos a la vez, ReHuse con un retoque de punta a punta y cada fallo de [la tabla](#fallos), sin que el usuario repare nada |
| 7 | Contar el proxy único en los documentos de la SF | documentar · pequeña | 6 | La especificación, «Cómo funciona la SF», `crear_documentos` y el arranque, con las tres capas | Revisión del propietario |
| Después | Construir la isla | implementar | 6 (539) | La de su tarea | La de su tarea |
| Después | Construir SF desktop | implementar | 6, sin esperar a la isla (548) | La de su tarea | La de su tarea |

Ejecutar en el mod cada acción que llega de SF desktop es de la tarea que sale de su informe.

## Anexo | Decisiones tomadas | Decidido {#decidido}

| Nº | Decisión | Qué fija aquí |
| --- | --- | --- |
| 515 | Cada sesión guarda y borra solo sus páginas de sf_proxy | Las páginas son de su sesión; `/clear` borra solo las suyas |
| 517 | sf_proxy mete el kit de comentarios como proxy inverso de la aplicación, con un solo puerto y enrutamiento | El puerto único y el reenvío |
| 523 | La isla saca el uso de la suscripción de un envoltorio de la línea de estado | Quién manda el uso al proxy |
| 524 | La isla arranca siempre al iniciar Windows | Uno de los arranques del proxy |
| 528 | Sin ventana, la isla sigue funcionando con sf_proxy | Un fallo de la ventana no desconecta las páginas |
| 530 | De sf_proxy de hoy se pasa directamente a la isla del equipo | El registro de sesiones y el mod como cliente |
| 534 | Cada aplicación tiene su subdominio de localhost en el puerto único | El enrutado por `Host` |
| 535 | Con la aplicación en VirtualBox, Vite corre en la máquina virtual | El destino del reenvío, por la red NAT |
| 536 | Los retoques desde una aplicación en marcha pasan por el principal | Todo comentario va al mod de su sesión |
| 537 | Comentar una aplicación en marcha empieza con el sf_proxy de hoy y cambios mínimos | Este diseño es el del futuro |
| 538 | La primera versión de la isla es la isla del equipo | Un solo cliente isla para todas las sesiones |
| 539 | La isla se construye cuando el proxy único tenga su primera versión | El contenido de la versión 1 |
| 540 | La isla da el pulso y lanza la SF multiproyecto, una aplicación de escritorio aparte | SF desktop, otro cliente, después |
| 541 | Las piezas de la SF: Claude Code, sf_proxy, la isla y SF desktop | Las tres capas; los clientes, solo por el proxy |
| 542 | La isla enseña el uso de la suscripción desde la primera versión | La ruta del uso, en la versión 1 |
| 543 | SF desktop solo mira los proyectos sin sesión abierta | Ninguna acción de SF desktop se guarda para después |
| 549 | El proxy único es su propio proceso | Un proceso aparte, con la isla, SF desktop y los mods como clientes; sustituye a la 519 ([pregunta 1](#p1)) |
| 550 | El proxy lo arranca quien lo necesita y solo se para con una orden | El mod si no responde, la isla al iniciar Windows; nunca al cerrar una sesión ([pregunta 2](#p2)) |
| 551 | Un comentario hecho en una aplicación va a la sesión de su proyecto | La aplicación es de su proyecto ([pregunta 3](#p3)) |
| 552 | El mod recibe lo de su sesión con una espera larga numerada | El canal del proxy al mod ([pregunta 4](#p4)) |
| 553 | Lo que llega para un proyecto va a su sesión viva, porque un proyecto solo admite una sesión bajo la SF | El registro y el enrutado, por proyecto ([pregunta 7](#p7)); corregida en parte por la 563 |
| 554 | Si su puerto fijo está ocupado, el proxy no arranca y lo dice | Sin puerto alternativo ([pregunta 5](#p5)) |
| 555 | Del sf_proxy de hoy al proxy único, con corte limpio | Las páginas de hoy se reabren una vez ([pregunta 6](#p6)) |
| 556 | El mod actualiza el proxy en marcha si su versión es más vieja | El reinicio por versión ([pregunta 8](#p8)) |
| 562 | Las comunicaciones de la SF toleran fallos y se reparan solas | Cada defecto, quién lo ve y cómo se repara ([Tolerancia a fallos](#fallos)) |
| 563 | Sin sesión viva en el proyecto, el proxy no acepta lo que llega y la página lo enseña en rojo | Nada se guarda para después; botón de enviar en rojo |
