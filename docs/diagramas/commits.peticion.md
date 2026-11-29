# Petición: cómo y cuándo se hacen los commits

El propietario pide un gráfico nuevo: «Cómo y cuándo se hacen los commits». Lo que le importa es ver qué dispara cada commit y en qué rama cae. Va en la sección «Commits | Cómo y cuándo se hacen los commits» del documento, después de la tabla de los cinco momentos.

## Objetivo

Que el propietario y quien desarrolle con la SF vean, en la sección «Cómo y cuándo se hacen los commits», cada clase de commit que hace la SF, qué lo dispara (un botón del propietario, una orden del principal o el trabajo del subagente) y en qué rama cae: `sub-NN`, la rama de la tarea, `develop` o `main`. Así sabe qué commits salen sin él, cuáles esperan su botón y por qué `develop` tiene, además de un commit por tarea, otros commits directos.

## Concepto

Todos los commits los hace Claude o el panel, nunca el propietario. Mientras dura una tarea, los commits caen en sus ramas: el subagente hace los suyos en `sub-NN`; el principal los trae a la rama de la tarea sin commit nuevo (`git merge --ff-only`), y Activar rama añade en ella un commit de merge con lo último de `develop`. En `develop` caen el squash de cada tarea al cerrarla, los commits directos de lo que no es de ninguna tarea (decisiones y propuestas, con `cola.py`, sin cambiar de rama), el revert de una tarea y el commit de la versión de RELEASE. `main` no recibe commits propios: RELEASE la avanza hasta `develop` y le pone el tag. La cola no se versiona: cambiarla no hace ningún commit.

## Comprobado en el código

- Commits de trabajo: el subagente, en su worktree y su rama auxiliar `sub-NN`, sin pedir OK (encargo de `cola.py encargo`; `flujo_tareas/references/estados.md`, 10; orquestación, 366).
- Traer: el principal, `git merge --ff-only sub-NN` en la rama de la tarea, o `git fetch . sub-NN:<rama>` sin activarla. Solo avanza la rama: no hay commit nuevo (`estados.md`, 10 y 18; mensaje de `cola.py` al negarse a cerrar).
- Activar rama: `cola.py probar` hace `git switch <rama>` y, si `develop` no está en ella, `git merge -q --no-edit develop`: un commit de merge en la rama de la tarea. Luego adelanta `sub-NN` con `--ff-only` (`o_probar` y `adelantar_auxiliares` de `cola.py`).
- Guardado: `git commit` del principal o del subagente en la rama de la tarea, antes de cambiar de rama o de que pare un subagente (`estados.md`, 12). No lo hace ninguna orden: es una regla.
- Cierre: Cerrar o A observación (panel, o el principal con `cola.py cerrar` tras el OK en el chat). `squash()` de `cola.py`: `git switch develop`, `git merge --squash <rama>`, `git commit` con los pasos hechos y el número, `git push` de `develop` y `git branch -D <rama>`. Sin cambios, no hay commit.
- Decisión: `cola.py decision`, lanzado por el principal; `commit_en_develop()` hace el commit «Decisión NNN: Título» en `develop`; con otra rama activa, sin cambiarla (índice aparte, `commit-tree` y `update-ref`). Sin subir salvo `--push`.
- Propuestas: «A propuesta» (en Pendientes) y «A Pendientes» (en Propuestas), botones del panel, con `cola.py a-propuesta` y `de-propuesta`: commit de `sf/propuestas.md` en `develop` con `commit_en_develop()`, igual que la decisión.
- Revertir: botón del panel (Cerradas o En observación), `cola.py revertir`: `git revert --no-edit` de los commits de la tarea, en `develop`, sin subir.
- RELEASE: el panel (`cola.ts`) escribe la versión en cada manifiesto y hace el commit «vX.Y.Z» en `develop`, solo si hay algún manifiesto que cambiar; luego `git fetch . develop:<main>` (sin commit), `git tag -a` y push.
- La cola: `.sf/peticiones.json`, `.sf/historial.jsonl` y `.sf/estado.json` están en `.gitignore`. Cambiar la cola no hace commit.
- En `git log develop`: los «Decisión NNN: …», los squash «… (NN)», los «vX.Y.Z» y commits directos de informes y del índice de decisiones con el número de su tarea («Informe … (474)», «Índice de decisiones regenerado… (401)»).

## Puntos clave

- El subagente hace sus commits de trabajo en `sub-NN`, mientras trabaja. | trab
- El principal los trae a la rama de la tarea sin commit nuevo; Activar rama sí añade uno, el merge de `develop`. | traer > integ
- Una tarea cae en `develop` como un solo commit, al pulsar Cerrar. | integ > squash
- Lo que no es de una tarea (decisiones, propuestas, documentos sin rama) va a `develop` con su commit, sin cambiar de rama. | directo
- Revertir hace un commit en `develop` que deshace la tarea. | revert
- RELEASE hace el commit de la versión en `develop`; `main` solo avanza y recibe el tag. | version > main

## Actores

- El propietario (persona): pulsa Activar rama, Cerrar, Revertir, RELEASE y los botones de propuestas.
- El panel (el mod) con `cola.py`: hace los commits de esos botones, sin Claude.
- El principal (Claude): trae los commits del subagente, registra las decisiones con `cola.py decision` y hace los commits de guardado.
- El subagente: hace los commits de trabajo en su rama auxiliar.

## Glosario

- commit de trabajo | el que hace el subagente en su rama auxiliar mientras hace la tarea
- traer | llevar los commits del subagente a la rama de la tarea con `git merge --ff-only`: solo avanza la rama
- commit de merge | el que deja Activar rama al integrar `develop` en la rama de la tarea
- commit de guardado | el que se hace en la rama de la tarea antes de cambiar de rama o de que pare un subagente
- squash | juntar todos los commits de la rama en uno solo al entrar en `develop`
- commit directo | el que va a `develop` sin tarea ni rama: una decisión, una propuesta, un documento nuevo
- revert | un commit que deshace otro
- commit de versión | el «vX.Y.Z» de RELEASE, con la versión nueva en los manifiestos
- tag | la marca de versión que recibe `main` al publicar

## Exterior

Entradas (lo que dispara cada commit), cada una a la caja del commit que dispara:
- TRABAJA: el subagente, mientras hace la tarea, a «commits de trabajo».
- AL TERMINAR: el principal, cuando el subagente acaba, a «traer».
- ACTIVAR RAMA: el propietario (persona), a «integrar develop».
- ANTES DE CAMBIAR: el principal o el subagente, a «guardado».
- CERRAR: el propietario (persona), a «squash».
- DECISIÓN O PROPUESTA: el principal (`cola.py decision`) o el propietario (botones de propuestas), a «commit directo».
- REVERTIR: el propietario (persona), a «revert».
- RELEASE: el propietario (persona), a «versión».

Los actores no son el foco: el foco son los commits y las ramas. Por eso van como entradas, con quién las da junto a la bolita.

Salidas: ninguna en este gráfico. La subida a GitHub es de «Qué sube a GitHub y cuándo».

## Dudas

- Traer y llevar `main` hasta `develop` no son commits, pero mueven commits de una rama a otra. Los dejo como cajas con «sin commit nuevo», porque sin ellos no se ve cómo llegan los commits a la rama de la tarea y a `main`.
- El commit de guardado no lo hace ninguna orden: es una regla de `estados.md` (12). No sé si en la práctica se hace a menudo: con el subagente en `sub-NN`, la rama de la tarea casi no tiene cambios propios. Lo dibujo porque la tabla del documento lo nombra.
- El commit de un informe deliberativo o de un documento nuevo en `develop`: `informe_deliberativa` dice «con la orden que lo hace cuando exista» (216), y el encargo dice que, si `develop` no es la activa, el subagente lo deja sin commit. En `git log develop` hay commits así («Informe … (474)»), pero no he podido confirmar en el código quién los hace: el subagente, si `develop` es la activa, o el principal. Va en la misma caja que las decisiones, con el disparador «decisión o propuesta», y el detalle en la ficha.
- Incorporar y configurar el proyecto hacen commits directos en `develop` por Claude (según sus skills), una sola vez: a la ficha, no al dibujo.
- Con nueve cajas y ocho entradas puede quedar denso. Si el generador no lo coloca bien, es un fallo de la skill y lo diré.
