# En las anotaciones en caliente, cada cambio de API o backend va en su propia tarea

Al comentar una aplicación en marcha, los cambios de frontend siguen acumulándose en una sola tarea de retoques, que cierra el desarrollador, y se ven al instante.

Cada cambio que sea de API o de backend (también si toca a la vez la pantalla) se anota en su propia tarea y sigue el curso normal: su rama, su prueba y su cierre. No va en la tarea de retoques.

Precisa la decisión 589 (los retoques en caliente se acumulan en una sola tarea), que queda para el frontend, y la 599: la rama que se publica en la instalación de prueba es la de esa tarea propia, no la de los retoques.

Porqué: 2026-12-20, SoftwareFactory, al revisar el informe de novedades de la 2.2.0. Un cambio de backend no se ve al instante y necesita su prueba; en la misma tarea, retendría los retoques de frontend que ya están listos.
