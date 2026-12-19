---
antetitulo: Software Factory · Documento explicativo · Noviembre 2026
lema: Una rama por tarea, un commit por tarea // y nada se cierra ni se publica sin el OK.
subtitulo: Ramas, commits y versiones en un proyecto que se lleva con la SF.
version: Versión 1 · 29/11/2026
estado: Borrador · Documento explicativo
tipo: Documento explicativo
destino: proyecto
herramientas: recomendadas
pie: Explica cómo lleva git la SF, para su propietario y para quien desarrolla un proyecto con ella.
---
# Cómo maneja el repositorio la Software Factory

## Resumen | En pocas palabras {#resumen}

La SF lleva el repositorio siempre de la misma forma, en la propia SF y en cada proyecto. Hay dos ramas fijas: `develop`, donde se junta lo terminado, y `main`, con lo publicado. Cada tarea se hace en su propia rama, que sale de `develop`. Los commits los hace siempre Claude. El propietario prueba y da el OK.

Una tarea entra en `develop` cuando el propietario la cierra, y entra como un solo commit. Publicar es otra cosa y va aparte: cuando el propietario pulsa RELEASE, `develop` pasa a `main` con un tag de versión.

![](diagramas/camino-de-un-cambio.diagrama)

El trabajo lo hace el subagente de la tarea, en una rama auxiliar que sale de la rama de la tarea. Cuando termina, el principal (el agente que habla con el propietario) revisa el cambio y trae sus commits. El propietario pulsa Activar rama en el panel: la rama recibe lo último de `develop` y queda lista para probar. Si hay que corregir, el subagente sigue trabajando. Con el OK, Cerrar junta la tarea en un solo commit en `develop`, lo sube a GitHub y borra la rama.

Así, `develop` crece de tarea en tarea, con un commit por cada una. Cada commit se puede deshacer entero, con un solo `git revert`. Y `main` solo cambia al publicar.

**1** commit en `develop` por cada tarea cerrada
{: .metrica}

## Ramas | Qué ramas hay y para qué sirve cada una {#ramas}

Hay cuatro clases de ramas. Dos son fijas y viven siempre: `main` y `develop`. Las otras dos son de una tarea: nacen al empezarla y se borran al cerrarla. El modelo es fijo: la SF no ofrece otro, y un proyecto que no lo acepta no se incorpora.

Al incorporar un proyecto, la SF crea `develop` y `main` si faltan, y exige un remoto en GitHub. Si el proyecto ya publicaba en `master`, el propietario elige: publicar en `master` o crear una `main` aparte. Lo elegido queda en `.sf/proyecto.json`, en el campo `rama_main`. Este documento la llama `main`.

::: tarjetas 2 plegables

### main {color=verde icono=rama}

Para qué
:   Lo publicado. Es lo que instalan y usan los demás: en la SF, la versión del plugin que instalan los proyectos.

Quién la mueve
:   Solo RELEASE. Avanza hasta `develop` sin commit de mezcla y recibe el tag de la versión.

Nunca
:   Se trabaja en ella ni se cierra una tarea en ella.

### develop {color=turquesa icono=rama}

Para qué
:   Donde se junta lo terminado. Es la rama de partida de toda tarea.

Quién la mueve
:   El cierre de cada tarea, con un commit por tarea. También unos pocos commits directos: decisiones, propuestas, documentos nuevos y la configuración.

Se sube
:   A GitHub al cerrar cada tarea, con la revisión de lo que sale.

### Rama de la tarea {color=naranja icono=rama}

Nombre
:   `feature/NN-nombre`, con el número de la tarea.

Para qué
:   Juntar el trabajo de una sola tarea y probarlo. Una rama es de una sola tarea.

Vida
:   Claude la crea desde `develop` al poner la tarea en curso, y avisa sin pedir permiso. Se borra al cerrar la tarea.

### Rama auxiliar {color=frambuesa icono=rama}

Nombre
:   `sub-NN`, con el número de la tarea.

Para qué
:   El trabajo del subagente, en su propio worktree (una carpeta de trabajo aparte del mismo repositorio). Así no toca la rama de la tarea, que queda libre para probar.

Vida
:   Sale de la rama de la tarea. Se quita, con su worktree, al cerrar la tarea.

:::

### Por qué dos ramas por tarea

Cada rama tiene su dueño. La rama de la tarea es la que se prueba y se cierra: Activar rama la pone en la carpeta del proyecto, con `develop` dentro, y Cerrar la lleva a `develop` como un solo commit. La auxiliar es la del subagente, que trabaja en ella desde su propio worktree.

Con una sola no basta, porque git no deja tener la misma rama abierta en dos carpetas a la vez. Si el subagente trabajara en la rama de la tarea, esa rama estaría ocupada en su worktree. Activar rama no podría ponerla en la carpeta del proyecto, y Cerrar no podría hacer el squash. Pasó: un cierre falló porque el worktree del subagente tenía abierta la propia rama de la tarea. Con la auxiliar, la rama de la tarea queda libre. Así se prueba y se cierra con el subagente aún puesto.

Eso importa porque el subagente sigue vivo hasta el cierre. Si la prueba pide ajustes, los hace él, sin parar ni volver a lanzar nada, y el principal queda libre.

La separación da además un filtro. El trabajo del subagente solo pasa a la rama de la tarea cuando el principal lo revisa y lo trae (`cola.py recoger N`, que solo admite `--ff-only`): la rama solo avanza, sin commit de mezcla. Activar rama no se hace si la auxiliar tiene commits sin traer, y Cerrar tampoco: no se prueba ni se cierra sin ellos. Al cerrar, la auxiliar y su worktree se borran. Si queda en ellos algo sin guardar o sin llevar a `develop`, no se borran, y el cierre avisa.

### Una rama activa por carpeta

En la carpeta principal del proyecto solo hay una rama activa a la vez. Es la que se prueba. Antes de cambiarla, Claude hace un commit de guardado en la que deja. Los subagentes no cambian la rama de esa carpeta: trabajan en su worktree.

#### Las tareas sin rama

Las tareas deliberativas (investigar, deliberar y diseñar) no tienen rama, ni worktree, ni rama auxiliar. Su subagente lee en la carpeta del proyecto y solo escribe su documento, que va directo a `develop` en cada vuelta. Lo mismo pasa con un documento nuevo de una tarea documental. Lo demás que haya que cambiar va a otra tarea, con su rama.

## Commits | Cómo y cuándo se hacen los commits {#cuando-commits}

Todos los commits los hace Claude: el propietario no tiene que hacer ninguno. Los commits de trabajo en la rama de una tarea no piden permiso. Lo que llega a `develop` por una tarea, sí: el OK del propietario al cerrarla.

Hay cinco momentos en que se hace un commit. Cada uno tiene su rama.

| Commit | Rama | Quién | Cuándo |
| --- | --- | --- | --- |
| De trabajo | `sub-NN` | El subagente | Mientras hace la tarea |
| De guardado | La rama activa | El principal o el subagente | Antes de cambiar de rama o de que pare un subagente |
| De cierre (squash) | `develop` | `cola.py`, al pulsar Cerrar o con el OK en el chat | Al cerrar la tarea |
| Directo, sin tarea | `develop` | `cola.py` o el principal | Al registrar una decisión, mover una propuesta, guardar una vuelta de un documento nuevo, incorporar o configurar el proyecto |
| De versión | `develop` | RELEASE | Al publicar, si el proyecto tiene manifiesto con versión |

Los commits de trabajo nunca llegan tal cual a `develop`. Al cerrar, todos se juntan en uno. Los commits directos en `develop` existen para que lo que no es de ninguna tarea no choque con sus ramas: una decisión, por ejemplo, se guarda en `develop` aunque la rama activa sea otra, sin cambiarla.

### Qué dispara cada commit

El gráfico pone cada commit en la rama donde cae, con lo que lo dispara a su lado: quién y en qué momento.

![](diagramas/commits.diagrama)

En las ramas de la tarea, el subagente hace sus commits mientras trabaja, sin pedir nada. Cuando termina, el principal los trae a la rama de la tarea: la rama avanza, pero no hay commit nuevo. Activar rama sí deja uno, el merge que mete en la rama lo último de `develop`.

En `develop` caen cuatro clases de commit, y tres las dispara un botón del propietario: Cerrar hace el squash de la tarea, Revertir hace el commit que la deshace y RELEASE hace el de la versión. La cuarta son los commits directos de lo que no es de ninguna tarea: una decisión que registra el principal o una propuesta que se mueve en el panel, las dos con `cola.py` y sin cambiar de rama. `main` no recibe commits propios: RELEASE la lleva hasta `develop` y le pone el tag. Y cambiar la cola no hace ningún commit, porque la cola no se versiona.

### El mensaje del commit

El título empieza por lo que cambia, en pocas palabras. Cada commit de una tarea lleva su número, para poder encontrarlo y revertirlo. Cómo se escribe depende del formato que elige el proyecto en `.sf/proyecto.json` (campo `commits`).

::: columnas

#### Formato libre

Es el de por defecto. El número va entre paréntesis al final del título. El cuerpo del commit de cierre lista los pasos hechos de la tarea.

```text
Añadir el filtro por fecha (92)

- Añadido el filtro en la lista
- Comprobado: 40 pruebas, sin fallos
```

|||

#### Conventional o propio

El título lleva el prefijo de su tipo de tarea y el número va al pie, en la línea `SF-Tarea`.

```text
feat: Añadir el filtro por fecha

- Añadido el filtro en la lista

SF-Tarea: 92
```

:::

El prefijo sale del tipo de la tarea: `feat` para implementar, `fix` para corregir y `docs` para documentar, especificar, investigar, deliberar y diseñar. Sin tipo, `chore`; antes de cerrar, Claude pregunta el tipo si falta o hay dudas.

#### La línea de coautoría

Si el proyecto tiene configurada una línea `Co-Authored-By` (campo `coautor`), va al final de los commits de cierre, de las decisiones y del de versión. Sin ella, los commits van sin esa línea. El encargo de cada subagente le dice cómo firmar los suyos.

## Integración | Cómo entra una tarea en develop {#integracion}

Una tarea entra en `develop` solo de una forma: al cerrarla, por squash. El squash junta todos los commits de la rama en uno solo. Antes, la tarea se prueba en su rama con lo último de `develop` dentro, para que el cierre no choque.

El recorrido completo tiene seis pasos:

1. El propietario pone la tarea en curso. Antes, Claude mira si choca con otra en curso por los archivos que tocan.
2. Con una sola orden, `cola.py en-curso N --rama nombre`, Claude crea la rama de la tarea desde `develop`, y la auxiliar del subagente desde ella, con su worktree.
3. El subagente trabaja en su worktree y hace sus commits en la auxiliar.
4. Cuando termina, el principal revisa el cambio y trae sus commits con `cola.py recoger N`: la rama de la tarea solo avanza (`--ff-only`), sin commit de mezcla.
5. El propietario pulsa Activar rama. El panel integra `develop` en la rama (un merge), la activa y adelanta la auxiliar. Ahora se prueba.
6. El propietario da el OK: pulsa Cerrar o lo dice en el chat. `cola.py` hace el squash en `develop`, sube `develop` a GitHub, borra la rama y quita el worktree y la auxiliar.

> [!aviso]
> Si la rama auxiliar tiene commits que no se han traído, el cierre se niega antes de hacer nada: el squash los perdería. Se traen y se vuelve a cerrar.

El cierre es el paso que decide si la tarea entra. El gráfico cuenta qué hace, dónde se para sin tocar `develop` y qué pasa después, con Cerrar o con A observación.

![](diagramas/entrar-en-develop.diagrama)

### Lo que puede pasar al cerrar

Choca el squash
:   Pasa si `develop` cambió lo mismo que la tarea. El cierre lo deshace, vuelve a la rama de antes y deja la tarea en curso. Claude resuelve el choque y repite.

La rama no trae cambios
:   Todo lo suyo ya estaba en `develop`, o no hizo nada. No hay commit: se borra la rama y la tarea se cierra.

Falla la subida a GitHub
:   La tarea se cierra igual y la subida queda pendiente. El panel muestra «develop ↑N», con los commits sin subir; pulsarlo dos veces sube `develop`.

La revisión encuentra algo
:   Con el repositorio público, si lo que sale tiene algo que no debe salir, no sube. Se corrige, o se da por bueno, y se sube después.

### En observación

Algunas tareas solo se pueden juzgar funcionando, después de cerrarlas. Para ellas, el botón A observación hace lo mismo que Cerrar en el repositorio: squash en `develop` y rama borrada. La tarea sigue en la cola, en observación. Si va bien, se cierra del todo; si va mal, se revierte.

### Según el tipo de tarea

::: tarjetas 3

### Código

Implementar y corregir. Rama, worktree del subagente, prueba con Activar rama y squash al cerrar. Pueden pasar por observación.

### Documentos

Especificar y documentar. Un documento nuevo no tiene rama: cada vuelta va a `develop`. Cambiar documentos que ya existen sí tiene rama y squash.

### Deliberativas

Investigar, deliberar y diseñar. Sin rama: su informe va a `develop` en cada vuelta. Se cierran sin squash ni observación.

:::

#### Deshacer una tarea ya cerrada

Revertir, en una tarea en observación o cerrada, crea en `develop` un `git revert` de su commit, sin subirlo. Como cada tarea es un solo commit, se deshace entera. La tarea vuelve a la cola o se elimina, según se elija. Si la tarea ya estaba publicada en `main`, el arreglo llega en la versión siguiente.

## Publicar | Cómo se publica una versión {#publicar}

Publicar es llevar `develop` a `main` y marcarlo con un tag `vX.Y.Z`. Lo hace el botón RELEASE del panel, solo cuando el propietario lo pide. Lo hace con git, sin Claude, y se para sin tocar nada si algo no está en orden.

![](diagramas/publicar-una-version.diagrama)

El primer clic en RELEASE lee la última versión publicada, que es la del último tag, y ofrece las tres siguientes: un arreglo (patch), una mejora (minor) o un cambio grande (major). Si no hay ninguna publicada, ofrece la primera: 0.1.0 o 1.0.0. Elegida una, un segundo clic la confirma.

Antes de tocar nada, el panel comprueba el repositorio: que existen `develop` y `main`, que la rama activa es `develop` y no tiene cambios sin commit, que `main` no tiene commits que falten en `develop` y que el tag no existe. Después revisa lo que sale. Si algo falla, no publica y dice cómo arreglarlo.

Si todo está en orden, escribe la versión nueva en cada manifiesto del proyecto (en la SF, el `plugin.json` del plugin) y hace el commit «vX.Y.Z» en `develop`. Luego lleva `main` hasta `develop` sin commit de mezcla, le pone el tag y sube `develop`, `main` y el tag a GitHub. Si la subida falla, lo local queda hecho y RELEASE dice la orden para repetirla.

> **La versión, solo al publicar**
> El número de versión no se toca nunca en la rama de una tarea. Lo sube RELEASE, en su propio commit. La versión publicada es la del último tag.

### La revisión de lo que sale

La revisión mira cada commit nuevo desde la última versión: su mensaje, las líneas que añade y los archivos que toca. Busca secretos (claves, tokens, contraseñas), datos personales (correos, el usuario del equipo, rutas de carpetas personales) y archivos internos que no deben salir (la cola y el estado local de la SF, los ajustes locales de Claude Code, `.env`).

Lo que encuentra se trata según dónde esté:

Ya publicado
:   Estaba en la última versión. No cuenta.

Ya subido a GitHub
:   Está en `develop` del remoto, pero no publicado. Se enseña y se pide permiso: volver a pulsar en diez minutos lo da.

Nuevo
:   Aún no ha salido del equipo. Con el repositorio público, bloquea. Con el privado, se enseña y se pregunta.

Lo que sí puede salir se anota en `.sf/publicable.txt`, una entrada por línea. La misma revisión corre al subir `develop` al cerrar cada tarea, pero allí solo con el repositorio público.

#### Qué instalan los proyectos

La SF es la fuente, no una instalación. Los proyectos instalan el plugin publicado en GitHub, que es lo que hay en `main`, y nunca la carpeta de trabajo del repositorio. Tras publicar, el botón ACTUALIZAR del panel ofrece pasar lo instalado a la versión nueva.

## GitHub | Qué sube a GitHub y cuándo {#github}

Solo dos ramas llegan a GitHub: `develop` y `main`, con sus tags. Las ramas de una tarea viven solo en el equipo. Y nada baja de GitHub: la SF sube, pero no hace nunca `pull`.

![](diagramas/de-local-a-github.diagrama)

El trabajo de una tarea se hace en `feature/NN-nombre` y en `sub-NN`, que ninguna orden de la SF sube. Al cerrar, el squash lo lleva a `develop` local, y `develop` sube a GitHub en ese momento. También sube cuando el propietario pulsa la etiqueta «develop ↑N» del panel, o cuando Claude lanza `cola.py subir`. Los commits directos (decisiones, propuestas, documentos) y los revert esperan en `develop` local hasta la siguiente subida, salvo una decisión registrada con `--push`, que sube en el acto.

`main` y el tag solo suben con RELEASE, que sube a la vez `develop`, `main` y el tag. Antes de cualquier subida se revisa lo que sale. Si hay algo que no debe salir, no sube: se corrige o se da permiso, y se vuelve a pedir. Al incorporar un proyecto, `develop` y `main` se suben una vez.

Lo que está en GitHub lo ve quien abre el repositorio: si es público, cualquiera, en cuanto sube `develop`. En la SF, `main` es además lo que instalan los proyectos.

## Reparto | Quién hace qué {#reparto}

El propietario decide y lo demás se mueve solo: él da los impulsos con los botones del panel; el panel hace git sin Claude y avisa al principal cuando le toca. Ningún paso que cambia `develop` por una tarea, ni `main`, ocurre sin su OK.

![](diagramas/quien-mueve-cada-cambio.diagrama)

Poner en curso cambia el estado de la tarea y avisa al principal. El principal crea la rama y encarga el trabajo al subagente, que devuelve su informe. Entonces el principal le pide al propietario que pruebe. Activar rama y Cerrar los hace el panel solo: integrar `develop`, el squash, la subida y borrar la rama. Tras Cerrar, el panel avisa al principal para que pare al subagente. RELEASE es un impulso aparte, para publicar. Poner en curso, Activar rama y Cerrar se pueden pedir también en el chat: entonces los lanza el principal con `cola.py`. RELEASE, en cambio, solo se pulsa en el panel.

| Quién | Qué hace en el repositorio |
| --- | --- |
| Propietario | Pone tareas en curso, prueba con Activar rama, da el OK para cerrar y pulsa RELEASE para publicar |
| Principal | Crea las ramas, trae los commits del subagente, hace los commits de guardado y registra las decisiones en `develop` |
| Subagente | Hace el trabajo y sus commits en su rama auxiliar; nunca toca la rama de la tarea |
| Panel y `cola.py` | Integran `develop` al activar, hacen el squash al cerrar, suben `develop`, revisan lo que sale y publican con RELEASE |

### Qué dispara cada movimiento

Cada movimiento de un cambio tiene su disparador: un botón del panel, una orden y alguien que la da. Los botones del panel lanzan por dentro la misma orden de `cola.py` que puede lanzar el principal; RELEASE no tiene orden: lo hace el panel con git.

| Movimiento | Botón | Orden | Quién la da |
| --- | --- | --- | --- |
| Crear la rama de la tarea y la auxiliar | Poner en curso, que avisa al principal | `cola.py en-curso N --rama nombre`: la rama sin activar, la auxiliar con su worktree y el subagente anotado | El propietario pulsa; el principal las lanza |
| Commits de trabajo | — | `git commit`, en `sub-NN` | El subagente |
| Traer el trabajo a la rama de la tarea | — | `cola.py recoger N "informe"` (trae `sub-NN` con `--ff-only`) | El principal |
| Integrar `develop` y activar la rama | Activar rama | `cola.py probar N` | El propietario, o el principal si se lo pide |
| Squash en `develop`, subida y rama borrada | Cerrar o A observación | `cola.py cerrar N` o `cola.py a-observacion N` | El propietario: su clic o su OK en el chat |
| Deshacer una tarea cerrada | Revertir | `cola.py revertir N` | El propietario |
| Subir `develop` pendiente | La etiqueta «develop ↑N» | `cola.py subir` | El propietario o el principal |
| Registrar una decisión en `develop` | — | `cola.py decision "Título"` | El principal |
| Publicar una versión | RELEASE | Ninguna: git desde el panel | Solo el propietario |
