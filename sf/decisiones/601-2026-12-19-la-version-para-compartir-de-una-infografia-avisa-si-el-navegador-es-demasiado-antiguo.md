# La versión para compartir de una infografía avisa si el navegador es demasiado antiguo

La versión para compartir de una infografía (la que hace `empaquetar_autonomo.py`) enseña un mensaje si el navegador no puede arrancar el modelo por ser demasiado antiguo, como Safari anterior a 16.4, y pide actualizarlo. No incrusta el respaldo `es-module-shims`.

La infografía normal sigue con su respaldo.

Porqué: el propietario lo decide el 2026-12-19, en la tarea 546. Sin el aviso, quien tenga un navegador antiguo no ve el modelo ni sabe por qué. Incrustar el respaldo haría pesar más el archivo, y no hay un Safari tan antiguo con el que comprobar que funciona.
