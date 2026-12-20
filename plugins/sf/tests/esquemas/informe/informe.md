---
antetitulo: Software Factory · Informe de resultado · Diciembre 2026
lema: Comentar tu aplicación mientras funciona, // tareas con menos fricción y diagramas que se entienden.
subtitulo: Lo nuevo en la SF 2.2.0, por áreas de mejora, con lo que ya traía la 2.1.0 marcado.
version: Versión 1.10 · 20/12/2026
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

- **Comentar tu aplicación**: saber de dónde sale la pantalla y a qué API va, y un panel de comentarios que se mueve.
- **Comentar documentos**, con cada comentario a la vista y los cambios del documento que se ven al regenerarlo, sin esperar a develop.
- **Gestión de tareas**: aparcar una tarea a medias y retomarla, foco automático y avisos al publicar.
- **Diagramas que se entienden**, con tres tipos nuevos de esquema: red, infraestructura y sistemas de información.
- **Trabajar con Claude**: el modelo adecuado para cada subagente (2.1.0), ahora a la vista, y respuestas sin espera.
- **Documentos y decisiones**: catálogos de decisiones desde el panel, figuras que se imprimen mejor y aviso de documentos sin actualizar.

## Comentar tu aplicación mientras funciona | Señalas, escribes y se cambia | Aplicación {#aplicacion}

Con tu aplicación funcionando en tu equipo, la abres desde Claude, señalas lo que quieres cambiar y escribes qué. Claude lo cambia y la pantalla se pone al día sola, sin recargar y sin perder la sesión (2.1.0).

- Abrir tu aplicación con el botón **Comentar** puesto (o Ctrl+Mayús+clic) y señalar cualquier elemento (2.1.0).
- Cada comentario llega a Claude con la pantalla y el elemento (2.1.0).
- Una línea al pie del panel dice de qué tarea es la pantalla y a qué API va, y avisa antes de que guardes datos si la API está en otra máquina.
- El panel de comentarios se mueve y cambia de tamaño.

### Qué se puede comentar y qué se ve cambiar

| Tu aplicación | Se puede comentar | Se ve cambiar en vivo | Probado |
|---|---|---|---|
| Pantalla (front) con Vite y React (2.1.0) | Sí | Sí | Sí: Vite 5.4, React 18 y 19, en Windows |
| Pantalla con Vite y otro framework (Vue, Svelte…) | Sí, pero Claude no recibe el componente ni su archivo | Debería | No |
| Aplicación compilada, sin servidor de desarrollo | Debería | No: hay que reconstruirla | No |
| API y datos (back) | No aplica: no es una pantalla | No: son los de la API a la que apunta tu configuración | Sí |

> **Ten en cuenta**
>
> - Solo se ven al instante los cambios en el frontend.
>
> - Funciona con la sesión de Claude Code y la aplicación en el mismo equipo.
>
> - Para subir archivos de más de 64 KB, usa la dirección de siempre de tu aplicación.

## Comentar documentos | Cada comentario dice cómo va y el cambio se ve antes | Documentos comentados {#comentar}

Comentar un documento abierto desde Claude ya existía; ahora se ve mejor qué pasa con cada comentario, y el cambio llega antes.

- Cada comentario dice en qué va: **Anotado**, **En curso** (2.1.0) y **Resuelto** (2.1.0), con lo que Claude calcula que tardará y qué está haciendo.
- Al recargar la página, cada comentario sale como iba.
- Cada cambio dice a qué comentario responde.
- No pierdes lo que escribías al abrir otro comentario justo después de enviar uno.

### Los retoques, en una sola tarea

Lo que pides comentando **un documento o tu aplicación** se junta en **una sola tarea**: cada comentario es un paso suyo. Claude no la cierra ni la parte: la cierras tú cuando quieras, y el siguiente retoque abre otra.

### Ver el cambio antes

| | Antes | Ahora |
|---|---|---|
| Documento abierto desde la carpeta de una tarea o desde su rama | La página no se ponía al día cuando el documento se regeneraba en otra carpeta de trabajo | La página sigue al archivo que se regenera, en la misma pestaña y sin perder lo que escribías: 1,1 segundos de mediana en las pruebas, 1,4 como máximo |
| Cerrar la tarea | Había que volver a abrir la página | La página pasa sola a la versión de develop y sigue conectada |
| Un cambio pedido en un comentario | Se comprobaba antes de enseñártelo | Se regenera primero y se comprueba después: ves el cambio antes |

No hemos medido cuánto tarda el subagente en hacer el cambio: eso sigue igual.

> **Ten en cuenta**
>
> Para contestar un comentario, abre el documento desde Claude (o con `/sf_abrir`): desde el disco solo se lee.

## Gestión de tareas | Menos fricción en el día a día | Tareas {#tareas}

::: tarjetas 2 plegables
### Aparcar y retomar

Una tarea a medias vuelve a **Pendientes** con un clic y conserva su trabajo. El panel marca «rama guardada», y al ponerla otra vez en curso sigues donde lo dejaste.

### Lo que un subagente pregunta, escrito

Si un subagente necesita preguntarte algo, la pregunta queda escrita en su tarea y no solo en el chat.

### Foco automático

Si no hay foco y nombras una tarea por su número («la 550»), el foco pasa a ella antes de que Claude conteste.

### Documentación al día

Cuando una tarea cambia algo que un documento compartido debe reflejar, la SF lo anota al terminarla. RELEASE avisa de lo que falta antes de publicar.
:::

> **Ten en cuenta**
>
> - «A Pendientes» solo aparca la tarea si su subagente no tiene trabajo suelto, para que no se pierda nada. Pídele a Claude que lo recoja y vuelve a pulsar.
>
> - El foco automático entiende «la 550», «tarea 550», «T550» y «#550».
>
> - «A Pendientes» solo se ha probado con un repositorio de prueba, no en una sesión real.

## Diagramas que se entienden | Más tipos, más claros | Diagramas {#diagramas}

- **Tres tipos nuevos de esquema:** de **red** (por dónde entra cada petición), de **infraestructura** (qué corre dónde) y de **sistemas de información** (qué datos van de uno a otro), con vistas en pestañas, de la técnica a la más sencilla.
- **Cajas que se pliegan** a su icono con un clic; las flechas se trazan de nuevo solas.
- **Flechas y rótulos más limpios:** las flechas esquivan las cajas y los rótulos dicen qué se hace, con verbo y objeto.
- **Se piensan antes de dibujarse:** Claude parte de lo que el diagrama debe contar, y lo comprueba al acabar.
- Buscar o comentar dentro de un diagrama señala el texto sin borrarlo.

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

> **Ten en cuenta**
>
> - Un diagrama ya hecho se dibuja con el motor nuevo cuando regeneras su documento.
>
> - Los esquemas se han probado con los ejemplos de la SF, no con uno de decenas de piezas. Si uno se queda grande, pide a Claude que lo parta en vistas.

## Trabajar con Claude | Cada subagente, con el modelo adecuado | Modelos {#claude}

> **El modelo adecuado para cada subagente (2.1.0)**
> Antes, un subagente sin modelo heredaba el de la conversación, el más caro. Ahora la SF **no deja crear uno sin elegir modelo**, ni un «fork», que no lo admite, y Claude repite la petición eligiendo uno. Sonnet para pruebas y documentos, Opus para diseño y fallos difíciles, Haiku para búsquedas.

- **El modelo, a la vista:** el chat dice «Tarea 12 (Sonnet): …» al crearlo.
- **No esperas a Claude:** contesta primero y anota después; si escribes en la vista de un subagente, se atiende como tuyo.
- **Lo que pides al comentar un documento se empieza al momento**, sin esperar a otra tarea larga.

## Documentos y decisiones | Más fáciles de encontrar y de imprimir | Documentos {#documentos}

- En el panel, el tema **Decisiones** enlaza los catálogos de **vigentes** y **deprecadas**.
- Una figura alta se **imprime llenando la página**, sin separarse de su título.
- La SF **avisa de los documentos cuyo HTML no está al día** y los regenera con una orden.

## Al actualizar | Qué hacer y qué cambia | Actualizar {#actualizar}

::: tarjetas 2 plegables
### Qué hacer

- Pulsa ACTUALIZAR en el panel y reinicia Claude Code si lo pide.
- Para comentar tu aplicación, ábrela con Claude por su dirección con `localhost`, como `http://localhost:5173` (2.1.0).
- Antes de guardar datos desde tu aplicación, mira la línea del pie del panel: te dice a qué API van, y puede ser la de producción.

### Qué cambia

- Los documentos con diagramas los dibujan con el motor nuevo la próxima vez que se regeneran.
:::

## Anexo | Detalles menores | Anexo {#anexo}

Retoques y arreglos que no cambian lo que haces. Lo marcado «(2.1.0)» ya venía de la 2.1.0.

::: tarjetas 1 plegables
### Aplicación en marcha

- Atajos de teclado del kit: Alt+↑ y Alt+↓ cambian de contenedor y Esc cancela (2.1.0); con el teclado, las flechas cambian el tamaño del panel y Mayús+flechas lo mueven.
- Escape y Tab ya no estropean un diálogo abierto de tu aplicación.
- Un comentario de otra pantalla lo dice, en vez de señalar otro elemento.
- El mensaje de un comentario lleva el nombre del proyecto y su dirección (2.1.0).
- Las pistas de React 19 dan la línea correcta, o no la dan (2.1.0).
- Un aviso sin estado no resuelve un comentario en curso, y «Actualizar» no deja la pestaña sin conexión (2.1.0).
- Una petición demasiado grande recibe siempre su error.

### Documentos comentados

- Cada sesión guarda y borra solo sus páginas: un `/clear` no cierra las de otra (2.1.0).
- Una página abierta desde una copia llega al archivo que se regenera, sin perder lo escrito.
- Si el documento deja de existir, la página lo dice y sigue conectada.

### Gestión de tareas

- Recoger a un subagente es una sola orden: trae su trabajo, anota el informe y marca los pasos.
- Se pueden añadir varios pasos de golpe.
- Un documento nuevo de una tarea no necesita rama.
- Cada decisión dice dónde está aplicada.
- Un subagente puede comparar con develop sin cambiar sus archivos.

### Diagramas

- Un subagente que solo ve el dibujo en texto lo explica en dos frases; si no coincide, se rehacen los rótulos.
- Una caja suelta puede ir junto a su vecina, fuera de la carpeta.
- Una flecha que baja a la fila siguiente no cruza la caja del medio.
- «Por defecto» devuelve cada figura a como la dejó su autor.
- Un estado con espacios sale entero en las secuencias.
- La figura vertical sale centrada sobre su pie.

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
