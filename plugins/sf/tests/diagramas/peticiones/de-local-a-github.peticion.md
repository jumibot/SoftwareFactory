# Petición: de las ramas locales a GitHub (versión 2)

El propietario pidió, con sus palabras: «lo que quiero es un nuevo gráfico que explique cómo pasan los cambios de las ramas locales a las remotas». Después decidió que los disparadores no iban aquí, sino en «Quién mueve cada cambio». Ahora dice: «Qué sube a GitHub y cuándo tiene un gráfico que no explica cuándo...». El cuándo tiene que verse en el dibujo, no solo en las fichas.

La versión anterior queda en `_trabajo\de-local-a-github-v1.peticion.md` y `_trabajo\de-local-a-github-v1.diagrama`.

## Qué cambia respecto a la versión 1

- **El cuándo, en el dibujo.** Cada momento en que algo sube es una entrada de fuera, con su nombre: AL CERRAR, AL PEDIRLO y CON RELEASE. Llegan a la revisión, que es por donde empieza toda subida.
- **No es «quién mueve cada cambio».** Aquí no se cuenta quién hace qué a lo largo de una tarea: solo el momento que hace subir algo. Quién lo origina va junto a la bolita, en pequeño.
- **Qué sube en cada momento**, en las salidas de la revisión: con cualquiera de los tres, `develop`; solo con RELEASE, además `main` y el tag.
- **La carpeta cerrada ya dice el cuándo**: el carril entre «En el equipo» y «En GitHub» lo nombra.
- **Lo que sube una sola vez** (al incorporar el proyecto y al cambiar su configuración), en una nota a la vista.

## Objetivo

Que el propietario y quien desarrolle con la SF entiendan, en la sección «Qué sube a GitHub y cuándo», qué ramas viven solo en el equipo y cuáles llegan a GitHub, **en qué momento sube cada una** y dónde se para. Así saben qué ve GitHub en cada momento y qué hacer si algo no sube.

## Concepto

Lo que fluye son los commits, del equipo a GitHub. Las ramas de una tarea (`feature/NN-nombre` y `sub-NN`) no salen nunca del equipo: su trabajo llega a `develop` por el squash. Algo sube solo en tres momentos: al cerrar una tarea, al pedirlo (la etiqueta «develop ↑N» del panel o una orden de Claude) y con RELEASE. Los tres suben `develop`; solo RELEASE sube además `main` y el tag. Antes de subir se revisa lo que sale y, si algo no debe salir, no sube. Fuera del día a día, al incorporar el proyecto suben `develop` y `main` una vez. Nada baja de GitHub: la SF no hace `pull`.

## Qué es del sistema y qué es exterior

- **Del sistema** (cajas y carpetas): las ramas locales (`feature/NN-nombre` y `sub-NN`, `develop`, `main`), la revisión de lo que sale y las ramas remotas en GitHub (`develop` y `main`, con los tags). Las remotas son cajas porque el concepto es el paso de unas a otras.
- **Exterior**: los momentos que hacen subir algo (entradas) y quien usa lo que está en GitHub (salidas).

## Qué dispara cada subida

- **Al cerrar**: el propietario pulsa Cerrar o A observación en el panel (o da el OK en el chat y Claude lanza `cola.py cerrar`). El cierre hace el squash y sube `develop`.
- **Al pedirlo**: el propietario pulsa dos veces la etiqueta «develop ↑N» del panel, o Claude lanza `cola.py subir` o `cola.py decision --push`. Sube `develop` con lo que esperaba: los commits directos, un revert o un cierre que no subió.
- **Con RELEASE**: el propietario pulsa RELEASE y elige la versión. Lleva `main` hasta `develop`, le pone el tag y sube los tres.
- **Una vez**: al incorporar el proyecto, Claude sube `develop` y `main` (`git push -u`); al cambiar la configuración, `develop`.

## Puntos clave

- Las ramas de la tarea y la auxiliar son locales: nunca se suben. | tarea
- El trabajo de una tarea llega a GitHub por `develop`, tras el squash. | tarea > devl
- Algo sube solo en tres momentos: al cerrar una tarea, al pedirlo y con RELEASE. | rev
- Antes de subir se revisa lo que sale; si hay algo que no debe salir, no sube. | rev > parar
- Los tres momentos suben `develop`. | rev > devr
- `main` y el tag solo suben con RELEASE. | rev > mainl > mainr
- Nada baja de GitHub: la SF no hace `pull`. | devr

## Actores

- El propietario: pulsa Cerrar, la etiqueta «develop ↑N» y RELEASE en el panel.
- Claude (el principal): lanza `cola.py subir` o `cola.py decision --push`, y sube al incorporar o configurar.
- El panel y `cola.py`: hacen la revisión y los `git push`.
- GitHub: guarda las ramas remotas.

## Glosario

- rama local | la que solo está en el equipo
- rama remota | la copia de una rama en GitHub, en el remoto del proyecto
- remoto | el repositorio del proyecto en GitHub (`origin`, si la configuración no dice otro)
- push | subir los commits de una rama local a su remota
- revisión de lo que sale | busca secretos, datos personales y archivos internos en los commits que van a subir
- develop ↑N | la etiqueta del panel con los commits de `develop` sin subir
- RELEASE | botón del panel que publica una versión
- tag | la marca `vX.Y.Z` de una versión publicada

## Exterior

Entradas (el cuándo), todas a «¿Sale algo que no debe?»:
- AL CERRAR: el propietario (persona), con Cerrar o A observación.
- AL PEDIRLO: el propietario con «develop ↑N», o Claude con `cola.py subir` (persona).
- CON RELEASE: el propietario (persona), con RELEASE.

Salidas:
- Los proyectos instalan la SF desde `main` en GitHub (en otro proyecto, `main` es lo publicado de ese proyecto). Sale de «Recibir main y el tag» (sistema).
- Quien abre el repositorio en GitHub ve `develop` en cuanto sube: si es público, cualquiera. Sale de «Recibir develop en GitHub» (persona).

## Dudas

- La subida de la incorporación y la de la configuración no pasan por la revisión (es un `git push` de Claude, según sus skills) y solo pasan una vez. No las dibujo como entradas a la revisión, porque sería falso; van en una nota a la vista y en la ficha.
- «Al cerrar» llega a la revisión y no a las ramas de la tarea, aunque el cierre empiece por el squash. Lo hago así porque la pregunta es cuándo sube algo, y el squash ya está en la flecha «SQUASH AL CERRAR». Puede leerse como si Cerrar no hiciera el squash; la flecha y su ficha lo dicen.
- La revisión al subir `develop` solo corre con el remoto público; RELEASE la pasa siempre y, con el privado, enseña lo encontrado y pregunta. En el dibujo es una sola decisión; el matiz va a la ficha.
- Si al cerrar no sube, la tarea se cierra igual y la subida queda pendiente en «develop ↑N»: es justo el «al pedirlo». Va a la ficha de «Esperar sin subir».
- Las tres entradas van a la misma caja. No sé si el generador las pone juntas sin que se crucen; si no, es un fallo de la skill y lo diré.
