# Las respuestas de una página llegan al chat y Claude las registra, y cada documento con preguntas es un front hecho a su medida

Regla: todo lo que manda una página por sf_proxy llega al chat como un mensaje del propietario, con el nombre de la página; Claude decide qué hacer, y las respuestas de un documento las registra directamente en él y en las decisiones, sin pedir otra vez el OK, salvo que un matiz deje algo dudoso. sf_proxy se enciende al abrir la primera página interactiva y sigue hasta cerrar la sesión. Se puede contestar en cualquier documento del generador que tenga preguntas abiertas, y se pueden mandar solo las elegidas.

Cada documento con preguntas se considera un front, y cada uno se crea según sus necesidades concretas. Cómo envía la información (todo a la vez, por partes) se define en cada front.

Opciones: un camino directo a scripts sin pasar por el chat, encender sf_proxy desde que empieza la sesión, repetir las respuestas y esperar el OK, obligar a contestar todas y limitarlo a los informes. Se descartan o aplazan.

Porqué: el propietario acepta las cinco recomendaciones del informe «Responder a un informe desde la página» y añade que cada documento interactivo es una interfaz propia (tarea 475).

Aplicada en: sf_proxy y el kit de respuestas (`tools/kit_documentos/respuestas.js`), `sf:crear_documentos` y `sf:orquestacion`, en la tarea 475 (4cd8a85).
