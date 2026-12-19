# Los retoques en caliente se acumulan en una sola tarea hasta que el desarrollador la cierra

Los retoques que se piden comentando una aplicación en marcha se acumulan en una sola tarea, cada uno como un paso con la referencia de su comentario. La tarea sigue abierta hasta que el desarrollador la cierra, cuando quiera; Claude no la cierra ni la parte por su cuenta.

Con la tarea ya cerrada, el siguiente retoque crea una nueva, que acumula los que vengan después.

Precisa la decisión 531 (una tarea de retoques por sesión): lo que marca el final de la tarea es que el desarrollador la cierre, no el fin de la sesión.

Porqué: 2026-12-19, SoftwareFactory, piloto con ReHuse (tarea 559). Los retoques son muchos y pequeños, llegan seguidos y se prueban juntos; una tarea para cada uno llenaría la cola y frenaría el ir y venir.
