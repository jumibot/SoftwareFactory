# Petición: cómo entra una tarea en develop

El propietario pide, con sus palabras: «Cómo entra una tarea en develop se merece un gráfico». Es para la sección «Cómo entra una tarea en develop» del documento: los pasos, lo que puede pasar al cerrar, «En observación», qué cambia según el tipo de tarea y cómo se revierte.

## Qué cuenta y qué no

El camino entero de un cambio (rama, subagente, traer, probar, OK) ya lo dibuja «El camino de un cambio», en el resumen. Repetirlo aquí no aporta. Este gráfico se queda con el momento que solo cuenta esta sección: **el cierre**. Qué hace el cierre, en orden; dónde se para sin tocar `develop`; cuándo la tarea sale cerrada y cuándo queda en observación; y cómo se deshace después. Los seis pasos de antes quedan en la lista del texto.

Los tipos de tarea no se dibujan: las deliberativas y los documentos nuevos no tienen rama ni squash, así que no pasan por este camino. Ya los explican las tarjetas de la sección. Van a la ficha de la primera caja.

## Objetivo

Que el propietario y quien desarrolle con la SF entiendan, en la sección «Cómo entra una tarea en develop», qué pasa al dar el OK a una tarea: que entra en `develop` en un solo commit, que el cierre se para sin tocar nada si algo no está en orden, que un fallo al subir no impide cerrar, y que la tarea en observación ya está en `develop` y se deshace con un revert. Así sabe en qué estado queda la tarea en cada caso y qué hacer.

## Concepto

Lo que fluye es la tarea en el momento del cierre. El propietario pulsa Cerrar o A observación (o da el OK en el chat). `cola.py` comprueba que los commits del subagente están traídos y hace el squash: todos los commits de la rama, en uno solo en `develop`. Si falta algo o el squash choca, lo deja todo como estaba y la tarea sigue en curso. Si entra, sube `develop` a GitHub (si no sube, queda pendiente), borra la rama y recoge el subagente. Con Cerrar, la tarea sale cerrada; con A observación, queda en observación: si va bien se cierra, y si va mal se revierte con un `git revert` en `develop`.

## Puntos clave

- Antes de tocar nada, comprueba que los commits del subagente están traídos; si no, se niega. | traido > parar
- Si el squash choca con `develop`, lo deshace y la tarea sigue en curso. | choca > parar
- La tarea entra en `develop` en un solo commit. | commit
- `develop` sube a GitHub; si no sube, la tarea se cierra igual y la subida queda pendiente. | subir
- A observación hace lo mismo en el repositorio; la tarea sigue en la cola, en observación. | obs > observar
- Si va mal, se revierte: un `git revert` del commit de la tarea en `develop`. | observar > revertir

## Qué es del sistema y qué es exterior

- **Del sistema** (cajas): lo que hace el cierre con git (`cola.py cerrar` o `cola.py a-observacion`, que lanza el panel o el principal) y lo que le pasa a la tarea después: en observación, cerrada o revertida.
- **Exterior**: el propietario, que da el OK; Claude (el principal), que recibe el caso cuando el cierre se para y lo arregla; y GitHub, que recibe `develop`.

## Qué dispara cada paso

- **El cierre**: el propietario, con dos clics en Cerrar o en A observación del panel, o con el OK en el chat («ciérrala»); en el chat, lo lanza el principal con `cola.py cerrar N` o `cola.py a-observacion N`. Desde ahí, todo lo demás lo hace `cola.py` sin pararse a preguntar.
- **Lo que hace el cierre** (comprobar, squash, commit, subir, borrar la rama y recoger el subagente): `cola.py`, sin Claude, en el mismo clic.
- **Cuando se para**: el panel pasa el caso al principal; Claude trae los commits o resuelve el choque y vuelve a cerrar.
- **La subida pendiente**: el propietario pulsa dos veces «develop ↑N» en el panel, o Claude lanza `cola.py subir`.
- **En observación**: el propietario, con Cerrar si va bien o Revertir si va mal (dos clics: [eliminar] o [a Pendientes]), o lo dice en el chat.

## Actores

- El propietario (persona): da el OK con Cerrar o A observación, y luego Cerrar o Revertir en observación.
- `cola.py` (por el panel o por el principal): hace todo el cierre con git.
- Claude, el principal: lanza el cierre si el OK llega por el chat y arregla lo que lo para.

## Glosario

- squash | juntar todos los commits de la rama de la tarea en uno solo, en `develop`
- rama auxiliar | `sub-NN`, la del subagente; sus commits se traen a la rama de la tarea antes de cerrar
- traer | llevar los commits de la auxiliar a la rama de la tarea (`git merge --ff-only`)
- choque | el squash no se puede hacer porque `develop` cambió lo mismo que la tarea
- Cerrar | botón del panel: el OK del propietario; la tarea sale de la cola
- A observación | botón del panel: el mismo cierre, pero la tarea sigue en la cola, en observación
- develop ↑N | etiqueta del panel con los commits de `develop` sin subir
- revertir | deshacer el commit de la tarea con un `git revert` en `develop`, sin subirlo

## Exterior

Entradas:
- El OK del propietario (persona): pulsa Cerrar o A observación. Llega a la primera comprobación, «¿Están traídos los commits?».

Salidas:
- Al principal (Claude, sistema), desde «Dejar la tarea en curso»: el caso, con la rama y los archivos que chocan, para que lo arregle y repita.
- A GitHub (sistema), desde «Subir develop a GitHub»: el push de `develop`.

## Dudas

- Cerrar o A observación lo elige el propietario al pulsar, antes de que empiece el cierre. En el repositorio, los dos hacen lo mismo; solo cambia dónde queda la tarea. Lo dibujo como una decisión al final del cierre, con la pregunta «¿Pidió verla funcionando?», porque es ahí donde los caminos se separan. Puede leerse como si se decidiera al final; el detalle de la caja lo aclara.
- Si la rama no trae cambios, no hay commit: se borra la rama y la tarea se cierra (A observación también la cierra, sin observación). Es un caso raro; va a una nota y a la ficha, no a una caja, para no pasar de nueve.
- La revisión de lo que sale (solo con el repositorio público) y un fallo del push acaban igual: no sube, la tarea se cierra y la subida queda pendiente. En el dibujo, una sola caja con su detalle; los dos casos, en la ficha.
- Revertir también se puede desde Cerradas (una tarea cerrada con su commit en `develop`), no solo desde En observación. El dibujo lo enseña desde observación, que es su camino natural; lo de Cerradas va a una nota, como «desde cualquier estado».
- Tras Cerrar, el panel no para al subagente: se lo pide al principal en el mensaje siguiente. No cambia el repositorio (la rama auxiliar y su worktree ya se quitaron); va a la ficha.
- Un worktree con cambios sin guardar, o una auxiliar con commits que no entraron en `develop`, no se borra al recoger: el cierre avisa. Va a la ficha.
