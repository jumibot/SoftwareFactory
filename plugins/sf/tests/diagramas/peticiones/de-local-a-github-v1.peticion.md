# Petición: de las ramas locales a GitHub

El propietario pide, con sus palabras: «lo que quiero es un nuevo gráfico que explique cómo pasan los cambios de las ramas locales a las remotas». Después decide que los disparadores no van aquí: tienen su propio gráfico, «Quién mueve cada cambio». La versión con disparadores queda en `_trabajo\local-github-con-disparadores.peticion.md`.

## Objetivo

Que el propietario y quien desarrolle con la SF entiendan, en una sección propia del documento («Qué sube a GitHub y cuándo»), qué ramas viven solo en el equipo y cuáles llegan a GitHub, cuándo sube cada una y dónde se para. Así saben qué ve GitHub en cada momento y qué hacer si algo no sube.

## Concepto

Lo que fluye son los commits, del equipo a GitHub. Las ramas de una tarea (`feature/NN-nombre` y `sub-NN`) no salen nunca del equipo: su trabajo llega a `develop` por el squash. `develop` sube a GitHub al cerrar cada tarea, o cuando se pide; `main` y el tag suben solo con RELEASE. Antes de subir, se revisa lo que sale y, si algo no debe salir, no sube. Nada baja de GitHub: la SF no hace `pull`.

## Qué es del sistema y qué es exterior

- **Del sistema** (cajas y carpetas): las ramas locales (`feature/NN-nombre`, `sub-NN`, `develop`, `main`), la revisión de lo que sale y las ramas remotas en GitHub (`develop` y `main`, con los tags). Las remotas son cajas y no exterior porque el concepto es justo el paso de unas a otras.
- **Exterior**: quien usa lo que está en GitHub, sin ser parte del paso de local a remoto: los proyectos que instalan la SF desde `main` y quien abre el repositorio y ve `develop`. Quien dispara cada subida no va aquí: es la idea del gráfico «Quién mueve cada cambio».

## Puntos clave

- Las ramas de la tarea y la auxiliar son locales: nunca se suben. | tarea
- El trabajo de una tarea llega a GitHub por `develop`, tras el squash. | tarea > devl
- Antes de subir se revisa lo que sale; si hay algo que no debe salir, no sube. | rev > parar
- `develop` sube al cerrar cada tarea o cuando se pide. | rev > devr
- `main` y el tag solo suben con RELEASE. | rev > mainl > mainr
- Nada baja de GitHub: la SF no hace `pull`. | devr

## Actores

- El propietario: pulsa Cerrar, la etiqueta «develop ↑N» y RELEASE en el panel.
- Claude (el principal): lanza `cola.py subir` o `cola.py decision --push`.
- El panel y `cola.py`: hacen la revisión y los `git push`.
- GitHub: guarda las ramas remotas.

## Glosario

- rama local | la que solo está en el equipo
- rama remota | la copia de una rama en GitHub, en el remoto del proyecto
- remoto | el repositorio del proyecto en GitHub (`origin`, si la configuración no dice otro)
- push | subir los commits de una rama local a su remota
- revisión de lo que sale | busca secretos, datos personales y archivos internos en los commits que van a subir
- develop ↑N | la etiqueta del panel con los commits de `develop` sin subir
- tag | la marca `vX.Y.Z` de una versión publicada

## Exterior

Salidas:
- Los proyectos instalan la SF desde `main` en GitHub (en la propia SF; en otro proyecto, `main` es lo publicado de ese proyecto). Sale de «Recibir main y el tag» (sistema).
- Quien abre el repositorio en GitHub ve `develop` en cuanto sube: si es público, cualquiera. Sale de «Recibir develop en GitHub» (persona).

No hay entradas: nada baja de GitHub, y los disparadores (Cerrar, «develop ↑N», `cola.py subir`, RELEASE) van al gráfico «Quién mueve cada cambio»; aquí, solo en las fichas.

## Dudas

- La revisión al subir `develop` solo corre con el remoto público; RELEASE la pasa siempre y, con el privado, enseña lo encontrado y pregunta. En el dibujo es una sola decisión; el matiz va a la ficha.
- Al incorporar un proyecto se suben una vez `develop` y `main` (`git push -u`), y al cambiar la configuración, `develop`. No son del día a día: van a la ficha.
- Los commits directos en `develop` (decisiones, propuestas, documentos) no suben solos: esperan al siguiente push. No se dibujan: van a la ficha de «develop local».
- El recuento «develop ↑N» se hace contra la referencia remota local, sin red: si otro sube desde otro equipo, el panel no lo ve hasta un `fetch`. No lo he visto en las fuentes como problema; lo dejo en la ficha.
- El generador lee «exterior:» pero aún no lo dibuja.
