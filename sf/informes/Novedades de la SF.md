---
antetitulo: Software Factory · Informe de resultado · Diciembre 2026
lema: Comentar tu aplicación mientras funciona, // tareas con menos fricción y diagramas que se entienden.
subtitulo: Lo nuevo en la SF 2.2.0, por áreas de mejora, con lo que ya traía la 2.1.0 marcado.
version: Versión 1.13 · 20/12/2026
estado: Para valorar
tarea: 594
tarea-tipo: documentar
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de resultado
pie: Informe de la tarea «Escribir el informe de lo nuevo en la SF desde la 2.1.0 incluida, por áreas de mejora» (594). Parte de lo publicado en la 2.1.0 y de lo que se añade en la 2.2.0, contrastado con el plugin, sus skills y las decisiones. Lo que solo es diseño o propuesta (SF desktop, la isla dinámica, el proxy único, la infografía para compartir) no se cuenta, porque aún no llega al usuario.
---
# Novedades de la SF

## Resumen | Lo que trae la 2.2.0 | Resumen {#resumen}

Lo que no lleva marca es nuevo de la **2.2.0**; lo que lleva «(2.1.0)» ya venía de la 2.1.0.

La 2.1.0 trajo dos cosas: **comentar tu aplicación web mientras funciona** (2.1.0) y **crear siempre cada subagente con el modelo que le toca** (2.1.0). La 2.2.0 las completa y añade mucho más:

- **Comentar tu aplicación**: el pie del panel de comentarios dice de qué rama sale el frontend y a qué API va, y el panel se mueve y cambia de tamaño.
- **Comentar documentos**: cada comentario muestra su estado, y la página se actualiza cuando regeneras el documento en la rama de la tarea, sin esperar a develop.
- **Gestión de tareas**: devolver a Pendientes una tarea en curso conservando su rama, foco automático y avisos al publicar.
- **Diagramas que se entienden**, con tres tipos nuevos de esquema: red, infraestructura y sistemas de información.
- **Trabajar con Claude**: el modelo adecuado para cada subagente (2.1.0), ahora a la vista, y respuestas sin espera.
- **Documentos y decisiones**: catálogos de decisiones desde el panel, figuras que se imprimen mejor y aviso de documentos sin actualizar.

## Comentar tu aplicación mientras funciona | Señalas, escribes y se cambia | Aplicación {#aplicacion}

Con el servidor de desarrollo (Vite) en marcha en tu equipo, Claude abre tu aplicación con el kit de comentarios. Señalas un elemento, escribes qué cambiar y Claude cambia el código; el HMR de Vite actualiza el componente sin recargar la página ni perder la sesión (2.1.0).

- Abrir tu aplicación con el botón **Comentar** puesto (o Ctrl+Mayús+clic) y señalar cualquier elemento (2.1.0).
- Cada comentario llega a Claude con la ruta, el elemento, su texto y, en React, el componente y su archivo (2.1.0).
- El pie del panel de comentarios dice de qué carpeta, rama y tarea es el frontend (donde corre Vite) y a qué dirección va la API (el `server.proxy` de Vite), y avisa al abrir si la API no está en `localhost`.
- El panel de comentarios se mueve y cambia de tamaño.

### Qué se puede comentar y qué se ve cambiar

| Tu aplicación | Se puede comentar | Se actualiza en vivo (HMR) | Probado |
|---|---|---|---|
| Frontend con Vite y React (2.1.0) | Sí | Sí | Sí: Vite 5.4, React 18 y 19, en Windows |
| Frontend con Vite y otro framework (Vue, Svelte…) | Sí, pero Claude no recibe el componente ni su archivo | Debería | No |
| Aplicación compilada (build), sin servidor de desarrollo | Debería | No: hay que volver a hacer el build | No |
| Backend (API y datos) | No aplica: no es una interfaz | No: es la API a la que apunta el `server.proxy` de Vite | Sí |

> - Solo se ven al instante los cambios en el frontend; los demás se anotan como tareas y siguen el curso normal.
>
> - Funciona con la sesión de Claude Code y la aplicación en el mismo equipo.
>
> - Para subir archivos de más de 64 KB, usa la dirección de siempre de tu aplicación.

## Comentar documentos | Cada comentario dice cómo va y el cambio se ve antes | Documentos comentados {#comentar}

Comentar un documento abierto desde Claude ya existía; ahora cada comentario muestra su estado y el cambio llega antes a la página.

- Cada comentario muestra su estado: **Anotado**, **En curso** (2.1.0) y **Resuelto** (2.1.0), con el tiempo que Claude estima y lo que hace el subagente.
- Al recargar la página, cada comentario conserva su estado.
- Cada versión nueva de la página indica a qué comentario responde.
- Abrir otro comentario justo después de enviar uno ya no borra el texto que escribías.

### Los retoques, en una sola tarea

Lo que pides comentando **un documento o tu aplicación** se acumula en **una sola tarea**: cada comentario es un paso. Claude no la cierra ni la divide: la cierras tú, y el siguiente retoque abre otra.

### Ver el cambio antes

| | Antes | Ahora |
|---|---|---|
| Documento abierto desde el worktree de una tarea o desde su rama | La página no se actualizaba si el documento se regeneraba en otro worktree | La página abierta pasa a servir el archivo que se regenera, en la misma pestaña y sin perder lo que escribías: 1,1 s de mediana en las pruebas, 1,4 s como máximo |
| Cerrar la tarea | Había que volver a abrir la página | Al hacer el squash a develop, la página pasa sola al documento de develop y sigue conectada |
| Un cambio pedido en un comentario | Se comprobaba antes de enseñártelo | Se regenera primero y se comprueba después: ves el cambio antes |

> Para contestar un comentario, abre el documento desde Claude (o con `/sf_abrir`): desde el disco solo se lee.

## Gestión de tareas | Menos fricción en el día a día | Tareas {#tareas}

::: tarjetas 2 plegables
### Aparcar y retomar

**«A Pendientes»** devuelve una tarea en curso a Pendientes con un clic. Su rama `feature/NN-…` se conserva con sus commits y el panel la marca «rama guardada»; al ponerla de nuevo en curso, sigue en esa rama.

### Lo que un subagente pregunta, escrito

Si el subagente necesita una respuesta tuya, la pregunta queda como paso «Esperar al propietario: …» de su tarea, y no solo en el chat.

### Foco automático

Si no hay foco, la primera tarea que nombras por su número («la 550») pasa a ser el foco antes de que Claude conteste.

### Documentación al día

Si una tarea toca un documento compartido, al entrar en develop la SF añade el paso «Reflejar…» a la tarea «Actualizar …» de ese documento. RELEASE avisa de las «Actualizar…» con pasos pendientes.
:::

- «A Pendientes» se bloquea si el worktree del subagente tiene cambios sin commit o su rama auxiliar `sub-NN` tiene commits sin integrar en la rama de la tarea. Pídele a Claude que los integre y vuelve a pulsar.

- El foco automático entiende «la 550», «tarea 550», «T550» y «#550».

## Diagramas que se entienden | Más tipos, más claros | Diagramas {#diagramas}

- **Tres tipos nuevos de esquema:** de **red** (por dónde entra cada petición), de **infraestructura** (qué corre dónde: servidores, contenedores, imágenes, volúmenes) y de **sistemas de información** (qué datos van de un sistema a otro), con vistas en pestañas, de la técnica a la más sencilla.
- **Cajas que se pliegan** a su icono con un clic; al plegar o desplegar se recolocan y las flechas se vuelven a trazar.
- **Flechas y rótulos más limpios:** las flechas esquivan las cajas y cada rótulo lleva un verbo y su objeto.
- **Se definen antes de dibujarse:** Claude fija los objetivos del diagrama a partir del contexto y, al acabar, un subagente lo describe solo desde su texto para comprobar que se entiende.
- Buscar un texto o comentarlo dentro de un diagrama lo señala con un rectángulo, sin borrarlo.

### Ejemplos

Tres esquemas pequeños, con datos inventados: pulsa una caja para ver su ficha y pliega lo que quieras.

::: columnas
**Red, vista sencilla.** Qué pasa desde que pides la página hasta que tu pedido queda guardado.

![](diagramas/novedades-red.diagrama)

|||

**Infraestructura.** Qué corre en el servidor y dónde quedan los datos.

![](diagramas/novedades-infraestructura.diagrama)

|||

**Sistemas de información.** Qué sistemas intervienen en un pedido.

![](diagramas/novedades-sistemas.diagrama)
:::

> Un diagrama de un documento ya generado se dibuja con el motor nuevo cuando regeneras ese documento.

## Trabajar con Claude | Cada subagente, con el modelo adecuado | Modelos {#claude}

> **El modelo adecuado para cada subagente (2.1.0)**
> Antes, un subagente creado sin `model` heredaba el modelo del agente principal, el más caro. Ahora la SF **deniega crear un subagente sin `model`**, y también un «fork», que no lo admite; Claude repite la llamada eligiendo uno. Sonnet para pruebas y documentos, Opus para diseño y fallos de causa desconocida, Haiku para búsquedas.

- **El modelo, a la vista:** la descripción del subagente pasa a «Tarea 12 (Sonnet): …» al crearlo.
- **No esperas a Claude:** el agente principal contesta primero y anota después; si escribes en la vista de un subagente, lo atiende como mensaje tuyo.
- **Un comentario sobre un documento se encarga de inmediato** a un subagente, sin esperar a otra tarea larga.

## Documentos y decisiones | Más fáciles de encontrar y de imprimir | Documentos {#documentos}

- En el panel, el tema **Decisiones** enlaza los catálogos de decisiones **vigentes** y **deprecadas**.
- Una figura alta se **imprime en A4 llenando la página**, sin separarse de su título.
- La SF **avisa de los HTML que no corresponden a su `.md`** y los regenera con una orden.

## Al actualizar | Qué hacer y qué cambia | Actualizar {#actualizar}

::: tarjetas 2 plegables
### Qué hacer

- Pulsa ACTUALIZAR en el panel y reinicia Claude Code si lo pide.
- Para comentar tu aplicación, pide a Claude que la abra con la dirección de Vite en `localhost`, como `http://localhost:5173` (2.1.0).
- Antes de guardar datos desde tu aplicación, mira el pie del panel de comentarios: dice a qué API van, y puede ser la de producción.

### Qué cambia

- Un documento con diagramas los dibuja con el motor nuevo la próxima vez que lo regeneras.
:::

## Anexo | Detalles menores | Anexo {#anexo}

Retoques y arreglos que no cambian lo que haces. Lo marcado «(2.1.0)» ya venía de la 2.1.0.

::: tarjetas 1 plegables
### Aplicación en marcha

- Atajos de teclado del kit: Alt+↑ y Alt+↓ cambian de contenedor y Esc cancela (2.1.0); con el teclado, las flechas cambian el tamaño del panel y Mayús+flechas lo mueven.
- Escape y Tab ya no estropean un diálogo abierto de tu aplicación.
- Un comentario de otra ruta de la aplicación lo dice, en vez de señalar otro elemento.
- El mensaje de un comentario lleva el nombre del proyecto y su dirección (2.1.0).
- Las pistas de React 19 dan la línea correcta, o no la dan (2.1.0).
- Un aviso sin estado no resuelve un comentario en curso, y «Actualizar» no deja la pestaña sin conexión (2.1.0).
- Una petición demasiado grande recibe siempre su error.

### Documentos comentados

- Cada sesión guarda y borra solo sus páginas: un `/clear` no cierra las de otra sesión (2.1.0).
- Una página abierta desde una copia pasa a servir el archivo que se regenera en otro worktree, sin perder lo escrito.
- Si el documento deja de existir, la página lo dice y sigue conectada.

### Gestión de tareas

- Recoger a un subagente es una sola orden: trae `sub-NN` a la rama de la tarea, anota el informe y marca los pasos.
- Se pueden añadir varios pasos con una sola orden.
- Un documento nuevo de una tarea no necesita rama: se trabaja en un worktree desprendido de develop.
- Cada decisión dice dónde está aplicada.
- Un subagente puede comparar con develop sin cambiar los archivos de su worktree.

### Diagramas

- Un subagente que solo ve el dibujo en texto lo explica en dos frases; si no coincide, se rehacen los rótulos.
- Una caja suelta puede ir junto a su vecina, fuera de la carpeta.
- Una flecha que baja a la fila siguiente no cruza la caja del medio.
- «Por defecto» devuelve cada figura a como la dejó su autor.
- Un estado con espacios sale entero en las secuencias.
- La figura vertical se centra sobre su pie.

### Documentos

- Las listas pegadas a la línea de encima se ven como listas.
- Un ejemplo de código con «## » no parte el documento en secciones.
- La portada pública dice para quién es la SF.
- Las búsquedas de Claude no entran en `_respaldo/`.
- Si un documento no se puede generar, se dice el motivo.
- El engranaje de la barra no se sale de la página sin menú.

### Comprobaciones

- Lo que agota su plazo sale como «Sin terminar», con la orden para lanzarlo solo, y no cuenta como comprobado.
- Comprobar cuenta todos los diagramas de un documento y no falla en la consola de Windows al escribir un símbolo.
- Un fallo al guardar lo ya visto no esconde el resumen ni cambia el resultado (2.1.0).
:::
