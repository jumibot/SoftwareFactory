# Petición: el camino de un cambio

## Objetivo

Que el propietario de la SF y quien desarrolle un proyecto con ella vean, en la primera sección del documento «Cómo maneja el repositorio la Software Factory», por qué ramas pasa un cambio desde que la tarea se pone en curso hasta que se publica, quién mueve el trabajo de una a otra y dónde hace falta el OK del propietario.

## Concepto

Lo que fluye es el trabajo de una tarea. Nace en la rama de la tarea, que Claude crea desde `develop`; el subagente lo hace en su rama auxiliar y el principal lo trae a la de la tarea. Se prueba con `develop` integrado y, con el OK del propietario, entra en `develop` como un solo commit (squash) que se sube a GitHub. Más tarde, cuando el propietario lo pide, RELEASE pasa `develop` a `main` con un tag de versión.

## Puntos clave

- Cada tarea tiene su rama, que sale de `develop`. | crear
- El subagente hace sus commits en una rama auxiliar, no en la de la tarea; el principal los trae. | trab > traer
- Se prueba con lo último de `develop` dentro. | probar
- Sin el OK del propietario no entra nada en `develop`; si hay que corregir, vuelve al subagente. | probar > ok > trab
- Entra en `develop` como un solo commit, y `develop` se sube a GitHub. | ok > squash > subir
- Publicar es otro paso, más tarde y con el OK: `develop` pasa a `main` con su tag. | subir > rel

## Actores

- El subagente de la tarea: hace el trabajo y sus commits.
- El principal (Claude, el agente que habla con el propietario): crea la rama, trae los commits, cierra.
- El propietario: prueba y da el OK para cerrar y para publicar.
- El panel: Activar rama, Cerrar y RELEASE son sus botones.

## Glosario

- `develop` | la rama donde se junta lo terminado
- `main` | la rama con lo publicado, la que instalan los proyectos
- rama de la tarea | `feature/NN-nombre`, una por tarea, desde `develop`
- rama auxiliar | `sub-NN`, la del subagente, en su propio worktree
- squash | juntar todos los commits de la rama en uno solo al entrar en `develop`
- Activar rama | botón del panel que integra `develop` en la rama y la activa para probar
- RELEASE | botón del panel que publica una versión
- tag | la marca `vX.Y.Z` de cada versión publicada

## Exterior

- Salida: la subida de `develop` a GitHub, desde «Subir develop», hacia el remoto del proyecto en GitHub (sistema).
- Salida: la subida de `main` y del tag a GitHub, desde «Publicar una versión», hacia el mismo remoto (sistema).
- Entrada: el OK del propietario (persona) llega a la decisión; se dibuja como decisión, no como entrada exterior, porque es el punto que hay que ver.

## Dudas

- Las tareas deliberativas (investigar, deliberar, diseñar) no tienen rama: su documento va directo a `develop`. No caben en este dibujo; las cuenta el texto.
- El generador lee «exterior:» pero aún no lo dibuja: la subida a GitHub tiene que verse en la caja «Subir develop» y en su detalle.
- No está claro si en «Publicar una versión» la flecha desde «Subir develop» debe leerse como paso siguiente: no lo es (pasan muchas tareas por `develop` antes de publicar). Se marca discontinua y con etiqueta que lo dice.
