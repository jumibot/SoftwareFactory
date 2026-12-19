# Interacción

Lo que la SF añade a diagram-design: el diagrama se explora. Cada nodo tiene su ficha con lo que no cabe en el dibujo (botones, condiciones, ejemplos), y el lector la abre sin perder el dibujo. Código en `assets/diagramas.css` y `assets/diagramas.js`, sin dependencias; ejemplo en `assets/ejemplo-estados.html`.

## Marcado

| Pieza | Marcado |
|---|---|
| Figura | `<figure class="diagrama" data-diagrama>`; opcional `data-marca-on="<id de marker>"` para la punta de las flechas resaltadas, o `"auto"`: la de cada flecha con `-on` detrás (una por SVG, como hace el motor) |
| Nodo | `<g data-nodo="id">` con su caja principal en `class="d-caja"` (recibe el clic en todo su interior) |
| Flecha | `data-de="id"` y `data-a="id"` en su `<path>` o `<line>`, y en el `<text>` de su etiqueta |
| Fichas | `<div class="d-fichas" hidden>` al final de la figura, con un `<div data-ficha="id" data-nombre="Nombre">…</div>` por nodo, en el orden del dibujo |
| Recorrido | `<div class="d-pasos" hidden>` con un `<div data-paso-nodo="id">porqué</div>` o `<div data-paso-de="a" data-paso-a="b">porqué</div>` por paso, en el orden de la historia; la figura lleva `data-diagrama data-modo="recorrer"` |
| Forma | `class="vertical"` (400) o `class="ancho"` (960); las dos versiones con `solo-estrecho` y `solo-ancho`. El motor añade `data-cajas` y `data-forma` en cada `<svg>` (sus cuatro variantes) y la figura enseña la de `data-d-cajas` y `data-d-forma` |
| Combinación de carpetas | `<div class="d-vista" data-vista="cerrado">`, uno por combinación de abiertas (`b0`, `b0-2`… y `todo`), todos ocultos menos el que se ve. Uno con `data-pendiente` está sin dibujar |

Un nodo sin ficha no se pulsa. El texto de las fichas es la descripción larga del diagrama: lo que dice el dibujo está también ahí o en la prosa.

## Comportamiento

- **Pulsar un nodo** (clic, toque, Intro o Espacio): su ficha sale en el **HUD**: con la figura de 800 px o más, a la altura del nodo y fuera del dibujo si cabe, si no a su lado; con la figura más estrecha, a todo su ancho, bajo el nodo (o encima si no cabe). Volver a pulsarlo la cierra.
- **Resaltado**: el nodo, sus flechas de entrada y salida, sus etiquetas y los nodos del otro extremo; lo demás, al 28 %. Las flechas del recorrido, según el ajuste «Recorrido»: en el segundo color del tema (por defecto), en el acento o más gruesas con su color. Con el ratón al pasar, con el teclado al llegar con el tabulador, y fijo mientras su ficha está abierta.
- **Plegar una caja**: el circulito de su esquina (`<g class="d-plegar" data-plegar="id">`, que el script hace botón con `aria-expanded`) la pliega o la despliega; no abre la ficha. La caja cambia de alto en su sitio, centrada (`data-hd` y `data-hp` en su `<rect>`), y los extremos de sus flechas vuelven a su contorno; las demás no se mueven. Con «Máximo una desplegada», empiezan todas plegadas; abrir una pliega la anterior, y volver a pulsar la abierta la pliega.
- **Solo lo nuevo** (con nodos o flechas `nuevo`; las flechas de un nodo nuevo, también): botón «Solo lo nuevo» en la misma barra (`aria-pressed`): la figura lleva `d-solo-nuevo` y lo demás va a media luz.
- **Carpetas** (procesos y estados con zonas): pulsar una cerrada, o Intro o Espacio en ella, la abre en su sitio con las que ya estén abiertas; su nombre la cierra; «Carpetas cerradas» y «Abrir todas», en la barra. Con el teclado, el foco pasa al nombre de la abierta y, al cerrarla, a su carpeta. Al cargar se dibuja solo la combinación que se ve; las demás, la primera vez que se abren, o antes si hacen falta: al imprimir (todo abierto), al buscar, anotar o guardar con las herramientas del documento, en el recorrido y al ir a un comentario. El script les pone entonces lo mismo que a las del principio. Para eso el generador anota en la figura, en `data-motor-vistas`, lo que depende de todas las combinaciones; si no pudo abrir la página, no lo anota y se dibujan todas al cargar.
- **Carril con varios flujos** (decisión 437): su etiqueta se pulsa (subrayado de puntos; clic, toque, Intro o Espacio) y su ficha dice qué flujos lleva, de qué caja a qué caja. La ficha la compone el motor con las flechas de los datos.
- **Zonas que se pliegan** (los demás tipos con zonas y, en los de carpetas, las zonas de dentro de una): el nombre de cada zona es un botón (`d-zona-g`, `aria-expanded`, 30 de alto: 24 px o más a 375); pulsarlo, o Intro o Espacio en él, pone encima la tapa de la zona (`d-tapa`) con su nombre, en su sitio; pulsar la tapa la quita. La copia que guarda el documento sale sin tapas.
- **Recorrer** (con recorrido; sin él, el de las flechas `flujo`): el script pone sobre el dibujo el botón «▶ Recorrer paso a paso» (`aria-pressed`). Pulsado, el HUD enseña el paso: «Paso k de N», el nodo (o «Origen → Destino») y su porqué (sin texto, la ficha del nodo), con Anterior y Siguiente; junto al nodo del paso o, en una flecha, junto a su destino. → y ← avanzan y retroceden, Inicio y Fin van al primero y al último; pulsar un nodo con paso salta a él. El paso, entero; lo ya recorrido, a media luz (`d-visto`); lo demás, atenuado. Escape, ✕ o el botón (ya «Salir del recorrido») salen y devuelven el foco al botón. Sin movimiento con `prefers-reduced-motion`.
- **Escape** cierra el HUD y devuelve el foco al nodo. También cierran ✕ y pulsar fuera de la figura.
- **Sin JavaScript**: el dibujo entero, sin fichas. **Al imprimir**: sin HUD, ayuda ni atenuado. La figura se encoge para caber en una página A4; si así la letra quedara por debajo del mínimo (6,5 px), va en varias páginas, a su tamaño, cortada donde no pase por ninguna caja ni texto, y cada trozo dice qué parte es.
- **Copias** de las herramientas del documento: sin HUD ni resaltado (`window.alCopiarDocumento`), con todas las combinaciones de carpetas.

## Accesibilidad

- El script pone en cada nodo con ficha `tabindex="0"`, `role="button"`, `aria-expanded`, `aria-controls` y `aria-label` («Nombre: ver su ficha»), y pasa el `<svg role="img">` a `role="group"`, porque `img` esconde sus hijos al lector de pantalla.
- El HUD es una región con `aria-live="polite"` y su botón ✕ de 44 × 44.
- Lo que se pulsa mide 24 × 24 px o más en pantalla (el script de comprobación lo mide a 375).
- Foco visible: borde del primario en la caja; transiciones de 0,15 s que se apagan con `prefers-reduced-motion`.

## Más modos

`data-modo="<nombre>"` en la figura llama a `window.sfDiagramas.modos[<nombre>](figura)` si existe. El recorrido (`data-modo="recorrer"`) lo lleva el propio script.
