# Petición: cómo avanza el trabajo de una tarea

Diagrama de «Flujo de trabajo en un proyecto», en «Cómo funciona la Software Factory». Se rehízo en la tarea 523 porque fallaba la comprobación a 375 (las etiquetas ACTIVAR RAMA y CERRAR quedaban cada una junto a la flecha de la otra); cuenta lo mismo que antes: las mismas cajas, flechas y etiquetas.

## Objetivo

Que quien usa la SF vea por qué ramas avanza el trabajo de una tarea, qué botón lo mueve y qué llega al repositorio.

## Concepto

El trabajo de una tarea avanza por ramas locales: el subagente commitea en su rama `sub-NN`, Claude lo trae a la rama de la tarea, Activar rama le integra `develop` para probar y Cerrar la entra en `develop`. RELEASE pasa `develop` a `main`. Al repositorio solo suben `develop`, con Cerrar, y `main` con su tag, con RELEASE.

## Puntos clave

- El subagente trabaja en su rama y Claude lo trae a la de la tarea.
- Activar rama integra `develop` en la rama de la tarea para probar.
- Cerrar entra la tarea en `develop`.
- RELEASE pasa `develop` a `main`.
- Solo `develop` y `main` suben al repositorio.
- La rama de la tarea no llega al repositorio.

## Actores

- El subagente: trabaja en `sub-NN`.
- Claude (el principal): trae su trabajo a la rama de la tarea.
- El propietario: pulsa Activar rama, Cerrar y RELEASE en el panel.

## Glosario

- sub-NN | la rama auxiliar del subagente, en su worktree
- feature/NN | la rama de la tarea, solo en local
- develop | la rama de trabajo, donde se junta cada tarea cerrada
- main | lo publicado, con su tag
- Activar rama | el botón del panel que integra develop en la rama de la tarea y la activa
- Cerrar | el botón del panel que entra la tarea en develop por squash y lo sube
- RELEASE | el botón del panel que publica una versión

## Exterior

Nada: el repositorio es una pieza del dibujo.

## Dudas

Ninguna.
