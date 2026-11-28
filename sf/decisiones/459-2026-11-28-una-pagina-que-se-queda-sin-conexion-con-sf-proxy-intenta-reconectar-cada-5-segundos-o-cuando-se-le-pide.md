# Una página que se queda sin conexión con sf_proxy intenta reconectar cada 5 segundos o cuando se le pide

Regla: si una página conectada pierde la conexión con sf_proxy (por ejemplo, porque recargar el plugin apagó el servidor), no se queda muda: lo dice en su barra de respuestas e intenta reconectar sola cada 5 segundos, y también cuando el propietario lo pide desde la página. Al reconectar, lo elegido y no enviado sigue ahí y se puede enviar.

Porqué: recargar el plugin apaga el servidor y la página abierta quedaba sin conexión, sin avisar, y lo que se enviara se perdía (norma del propietario, 28/11/2026, tarea 475).
