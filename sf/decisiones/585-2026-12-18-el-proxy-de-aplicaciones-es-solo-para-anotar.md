# El proxy de aplicaciones es solo para anotar

sf_proxy se pone delante de una aplicación en marcha solo para anotarla: señalar, comentar y ver el retoque. No tiene que servir para usar la aplicación entera.

Por eso quedan fuera de la tarea 566 dos límites encontrados en la prueba del proxy (559): los envíos de la aplicación de más de 64 KB y los eventos en directo (SSE). Para usar la aplicación con ellos, se abre en su propia dirección, sin el proxy.
