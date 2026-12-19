# Una tarea en curso con trabajo en su rama puede volver a PENDIENTES sin perderlo

Una tarea en curso con trabajo en su rama puede volver a PENDIENTES. Conserva la rama con todos sus commits y, al ponerla otra vez en curso, sigue en esa misma rama.

El trabajo del subagente que aún no está en la rama de la tarea no se pierde: si lo hay, la vuelta a PENDIENTES se niega hasta traerlo.

Cambia la 170, que prohibía devolver a la cola una tarea con rama.

Porqué: el propietario lo acepta el 2026-12-19, en la tarea 541. Quiere poder aparcar una tarea a medias, como la del vibe design, sin cerrarla, descartarla ni perder lo hecho.
