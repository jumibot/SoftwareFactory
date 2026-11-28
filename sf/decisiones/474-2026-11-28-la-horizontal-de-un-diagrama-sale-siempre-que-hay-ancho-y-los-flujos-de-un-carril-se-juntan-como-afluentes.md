# La horizontal de un diagrama sale siempre que hay ancho, y los flujos de un carril se juntan como afluentes

Regla: con ancho (desde 800 px) el diagrama sale en horizontal salvo que no quepa, y lo que la hace caer se arregla en el generador: en la horizontal de arquitectura ninguna flecha pasa por debajo de una caja (rodea por el carril); la horizontal de arquitectura puede crecer hasta unos 1100 px; la horizontal deja de ser todo o nada por figura (si una vista no cabe, solo esa usa la vertical); el comprobador avisa cuando un diagrama fuerza la vertical. Los flujos de un mismo carril entre carpetas comparten su canal hasta el puerto del carril, como afluentes; fuera de eso, dos flechas nunca comparten tramo.

Porqué: casi todos los diagramas salían verticales con mucho ancho libre (norma del propietario, 28/11/2026, tarea 483).
