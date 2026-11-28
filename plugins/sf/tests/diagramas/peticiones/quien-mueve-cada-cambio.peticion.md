# Petición: quién mueve cada cambio

El propietario pide un tercer gráfico, con una sola idea: «qué impulsos lo mueven todo». Quién dispara cada cambio y qué pasa después: el propietario con los botones del panel, el agente principal, el subagente y la SF o su mod.

## Objetivo

Que el propietario y quien desarrolle con la SF vean, en la sección «Quién hace qué» del documento, quién da cada impulso a lo largo de una tarea y quién reacciona: qué pulsa el propietario, qué hace solo el panel, qué hace el principal y qué hace el subagente. Así sabe qué le toca y qué ocurre sin él.

## Concepto

Todo lo mueve el propietario, con tres botones del panel a lo largo de una tarea (Poner en curso, Activar rama y Cerrar) y uno más para publicar (RELEASE). El panel cambia el estado de la tarea y hace git él solo, sin Claude; cuando hace falta Claude, avisa al principal. El principal crea la rama, encarga el trabajo al subagente y le pide al propietario que pruebe. El subagente trabaja y devuelve su informe.

## Puntos clave

- Los impulsos los da el propietario con los botones del panel. | prop > mod
- El panel hace git solo y avisa al principal cuando hace falta Claude. | mod > princ
- El principal encarga el trabajo al subagente, que devuelve su informe. | princ > sub
- Al principal le toca pedir al propietario que pruebe; el OK es Cerrar. | princ > prop
- Publicar es un impulso aparte: RELEASE, del propietario. | prop > mod

## La SF o su mod

Elijo el mod, que es el panel de la SF (`plugins/sf/hooks/`), y no «la SF» entera. El mod es la pieza que recibe cada clic del propietario, cambia el estado de la tarea con `cola.py` y hace git sin Claude (Activar rama, Cerrar, RELEASE, la subida de `develop`), y es quien avisa al principal con sus mensajes. «La SF» incluye también las skills que sigue Claude: en un gráfico de quién actúa, mezclaría al mod con el principal.

## Actores

- El propietario (persona): pulsa los botones del panel y prueba.
- El panel (el mod): cambia el estado de la tarea, hace git y avisa al principal.
- El principal (Claude, el agente que habla con el propietario): crea la rama, lanza y detiene el subagente, trae sus commits y propone probar.
- El subagente de la tarea: hace el trabajo y sus commits en su rama auxiliar.

## Glosario

- panel | la parte de la SF que se ve en Claude Code, con los botones; es el mod de la SF
- principal | el agente que habla con el propietario y lleva la cola
- subagente | el agente que hace el trabajo de una tarea, en su worktree
- Poner en curso | botón del panel: la tarea pasa de en cola a en curso
- Activar rama | botón del panel: integra `develop` en la rama de la tarea y la activa para probar
- Cerrar | botón del panel: el OK del propietario; hace el squash en `develop` y lo sube
- RELEASE | botón del panel que publica una versión
- aviso | el mensaje que el panel deja a Claude para que actúe

## Exterior

Lo del sistema son los cuatro actores: el concepto es justo quién mueve qué entre ellos, también el propietario, que da los impulsos.

Exterior:
- GitHub (sistema): recibe la subida de `develop` al cerrar y la de `main` y el tag con RELEASE. Es una salida desde el panel; no da impulsos.

No hay entradas: ningún impulso viene de fuera de los cuatro actores.

## Dudas

- El propietario también puede dar cada impulso en el chat («ciérrala», «ponla en curso»), y entonces lo ejecuta el principal con `cola.py`. El dibujo enseña el camino con botones; el chat va al texto.
- Tras Poner en curso, es el principal quien crea la rama y lanza el subagente; el panel solo se lo pide. Lo saco de `estados.md` (03 y 10) y de la orquestación.
- Tras Cerrar, el panel no detiene al subagente: el aviso del mensaje siguiente pide al principal que lo detenga (`estados.md`, 18).
- Con cuatro actores, la skill dibuja la secuencia en horizontal a 960 y en vertical como lista de pasos.
