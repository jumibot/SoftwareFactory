# Leer de un tirón

Reglas de lectura para los diagramas de flujo, sacadas de un flujo hecho a mano que se lee con fluidez (el de audio de LupDub, informe de la tarea 398). Valen sobre todo para proceso, estados, flujo de datos y arquitectura con un camino.

**Criterio rector**: ¿lo entenderá de forma fluida un lector nuevo, organizado así? Lo que fluye no es una flecha sino un concepto (una señal, un estado, una petición, un dato); seguir el flujo es contar su vida de principio a fin sin perderse. Las medidas sirven a esa pregunta, no la sustituyen.

## Preguntas de cada ronda

Claude las contesta en una o dos frases cada una, mirando la captura; el atasco decide el cambio siguiente.

1. ¿Qué concepto fluye?
2. ¿Se entiende su recorrido con fluidez, de principio a fin? ¿Dónde se atasca un lector nuevo?
3. ¿Van las áreas funcionales una tras otra, con sus conexiones claras?
4. ¿Qué hay que destacar?
5. ¿Qué información no aporta?
6. ¿Queda oculto algo clave?
7. ¿Es un enredo o se sigue con facilidad?
8. ¿Qué dinamismo ayuda a la idea clave?
9. ¿Quedan cruces que evitar?

Con la captura final, las de los objetivos: ¿se ve primero lo que dice `primero:`? ¿Se sigue cada flujo de principio a fin por su color y sus números? ¿Se ve dónde se reparte y qué condición lleva a cada camino, sin leer el texto? ¿Lo de fondo se queda atrás?

## Reglas, en el mismo orden

Cada una con su medida; las que salen al generar, como aviso o como error, entre comillas angulares.

| Regla | Qué pide | Medida |
|---|---|---|
| Qué fluye | Antes de colocar nada, nombrar el concepto que fluye; sus flechas, `flujo` en los datos, son las principales; control y acciones, secundarias, con otro trazo | Cada figura declara su flujo; ninguna secundaria con su estilo («flujo») |
| Objetivos detallados | La pregunta, qué se ve primero, cada flujo, el punto clave y lo de fondo, escritos antes de dibujar (594 y 595) | Con uno vacío no se genera; la lectura en frío los cuenta sin haberlos leído |
| Un color por flujo, y sus pasos | En los esquemas, cada flujo con su color, su nombre en la leyenda y sus pasos numerados | Pruebas del motor |
| El reparto, destacado | La pieza que reparte se distingue, sus ramas van lado a lado a la misma altura y cada condición, junto a su destino (598) | Pruebas del motor; en la captura |
| Hermanas, a la misma altura | Las piezas que hacen el mismo papel, en la misma fila aunque sean tres o más | Pruebas del motor |
| Columna vertebral | El recorrido del concepto en una columna, en el orden de la historia, de arriba abajo | Subidas, cero («sube»); codos del flujo, los menos (en la captura) |
| Áreas, las etapas del concepto | Las zonas son las etapas por las que pasa y se apilan en ese orden; se entiende una entera antes de la siguiente. Solo las etapas reales: una carpeta no se inventa para encajar | El orden de las zonas, el del camino; las flechas internas, dentro de su zona; cada carpeta, un módulo clave (el generador) |
| Quién hace qué | Cada caja, verbo y objeto con las palabras del lector (el glosario inspira, no obliga: 426); el detalle, la consecuencia o la cifra; el actor, donde cambia. Un bucle dice cuándo acaba; una rama que no vuelve, en qué acaba; la etiqueta de una flecha, lo que pasa o lo que viaja (el porqué, a la ficha); la discontinua, un solo sentido (decisiones 422 y 423) | Avisos del generador; la lectura en frío coincide con el concepto |
| Del concepto a la estructura | Cada condición, una decisión con su pregunta; el bucle, desde ella; lo que cuelga de un paso, a su lado (lo deduce el generador de las flechas) | Avisos del generador |
| Rehacer conserva el concepto | Rehacer o convertir un diagrama deja los mismos pasos, decisiones, flechas, bucles y etiquetas, por ids (el rótulo puede mejorar); si el generador no puede dibujar algo, se arregla el generador, no el contenido | Con `--antes`, ninguna diferencia (el generador) |
| Carpetas por niveles | Lo primero, las carpetas cerradas, en el orden de los flujos, con un carril por par y sentido; cada una se abre en su sitio, sola o con otras (SKILL.md, paso 1c). Cada zona, una sola carpeta. Al imprimir, abiertas | El comprobador abre y cierra una y prueba «Abrir todas» |
| Abrir sin mover | Abrir una carpeta no mueve las demás ni su pestaña (a la izquierda, como cerrada); cada flujo va por el lado de su carril y, si es el único, por donde iba | Carpetas o pestañas que se mueven y flujos por otro lado, cero (pruebas del generador) |
| Un flujo lineal, recto | Una cadena dentro de una carpeta (cada paso, una entrada y una salida dentro de él) va en una fila o una columna si cabe; el codo, solo si no cabe | Requiebros con sitio para ir recta, cero («hace requiebros») |
| Pesos repartidos | La vista cerrada, centrada a lo ancho y sin hueco arriba; las demás, a la misma escala y desde donde empieza ella; al cambiar de vista, lo pulsado se queda en su sitio de la pantalla | Filas con carpetas cerradas que cargan a un lado con sitio para repartirse, cero («desequilibrio»; el comprobador lo avisa). Vista cerrada descentrada o vistas con hueco arriba, cero («descentrado», «hueco arriba»: errores del comprobador) |
| Pocos puentes, en la frontera | Entre dos áreas, pocas conexiones, juntas en la frontera y con etiqueta | Dos como mucho entre las mismas, salvo un bus («salen flechas de N cajas») |
| La historia avanza con el scroll | Nada obliga a volver arriba salvo las vueltas, que se ven como vueltas | Flechas que suben sin ser vuelta, cero («sube») |
| Origen y destino a la vista | Una flecha se sigue sin perder su origen | Una pantalla o menos a 375 y a 1440, salvo vueltas («pantallas a 375») |
| Vueltas por fuera | La vuelta, por el carril más exterior, discontinua, una por carril | Ningún trazo entre su carril y el borde |
| Laterales por fuera | La flecha que sale por el lado de una caja hacia otra zona, o pasa junto a una que no es suya, sale de la zona por ese lado y baja o sube a 20 o más de su borde (decisión 591) | Pegadas al borde, o entre el borde y las cajas |
| Girar lejos de la punta | El último tramo, de 30 o más; el primero, de 18 o más. Un desvío de pocos píxeles se quita corriendo el punto de salida o de llegada | Escalones junto a la punta |
| Un punto por flecha | Cada flecha, su punto en la caja, a 12 o más del de otra. Solo lo comparten las de un mismo flujo que se reparte o se junta: un extremo común, la misma etiqueta y la misma línea | Una que entra y otra que sale por el mismo punto |
| El nombre de la zona, libre | El nombre guarda su sitio: las flechas pasan por su lado y el nombre no se acorta | Trazos sobre el nombre |
| Un foco | Lo nuevo o lo que cambia, con el acento; la cadena, con el color del camino | Un foco, dos como mucho |
| La idea, no todo el detalle | Primero, la versión más simple que transmite el objetivo: las cajas que pide el objetivo, no el concepto entero; una caja puede resumir varias cosas; códigos, cifras y detalles, a las fichas (387, criterio) | Aviso con más de ocho cajas y con un código o una cifra en un nombre o una etiqueta |
| Nada que no aporte | Cada etiqueta dice algo que la flecha no dice ya; el detalle, a la ficha | Etiquetas que repiten el destino, cero; detalle plegado en una línea |
| Lo clave, sin pulsar | El foco y los nombres del camino se ven con todo plegado | — |
| Cada entrada frente a su destino | Lo que alimenta un paso va en la columna de al lado, a su altura: flecha recta y corta | Sin codos, en la captura |
| Una, dos o más columnas | Se elige la que mejor se lee; una rama que cuelga de un paso del medio, al lado de ese paso y no al fondo, donde parece el final | Cajas lejos de su única unión, cero («queda lejos de») |
| Columnas por papel | Control, entradas, camino y acciones, cada uno en su columna; flechas solo entre vecinas | Tramos por una caja ajena, cero (el motor los evita; «salta N cajas») |
| Reparto en bus | Un origen con tres destinos o más: un tronco y ramas cortas | Ningún tramo compartido sin contar el bus, en la captura |
| ¿Enredo o se sigue? | Si para seguir una flecha hay que buscarla entre otras, es un enredo | La lectura de la captura |
| Acciones y previsto con su forma | Las acciones, fuera del camino, con su forma y flecha a lo que cambian (un nodo o, si son varios, la carpeta de su zona); lo previsto, discontinuo y atenuado | Clases `accion` y `previsto` |
| Ritmo compacto | Cajas del camino de un alto y un paso constantes; el blanco, entre áreas | — |
| Un dinamismo, al servicio de la idea | Uno principal, nunca decorativo, con teclado y quieto si se pide menos movimiento: recorrer el camino paso a paso y el resaltado | — |
| Y, al final, evitar cruces | Con lo anterior resuelto, quitar los cruces que queden; si uno no se puede evitar, un puente | Cruces, cero («cruces de flechas») |
