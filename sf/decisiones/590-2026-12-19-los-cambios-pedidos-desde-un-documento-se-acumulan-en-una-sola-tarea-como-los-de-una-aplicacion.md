# Los cambios pedidos desde un documento se acumulan en una sola tarea, como los de una aplicación

Los cambios que se piden comentando un documento abierto siguen la misma política de tareas que los retoques en caliente de una aplicación (589): se acumulan en una sola tarea, cada uno como un paso con la referencia de su comentario. Claude no abre una tarea por comentario, ni cierra ni parte esa tarea por su cuenta; sigue abierta hasta que el desarrollador la cierra, y con ella cerrada, el siguiente cambio crea una nueva.

Cada cambio se sigue resolviendo en el momento y lo aplica el subagente de esa tarea (478, 532).

En la SF, los cambios que lleguen del documento «Comentar una aplicación web en marcha» van a la tarea 568.

La regla viaja con el plugin: en la orquestación y en el flujo de tareas, para todos los proyectos.

Precisa la decisión 478, que abría una tarea nueva para cada cambio que no era de la tarea del documento, y extiende la 589 a los documentos.

Porqué: 2026-12-19, SoftwareFactory. Un comentario sobre el informe abrió una tarea propia (571) solo para cambiar una figura; con la aplicación ya se había decidido que eso llena la cola.
