---
antetitulo: Software Factory · Guía de arranque · Noviembre 2026
lema: De un Mac sin nada a tu primera tarea hecha, // en unos cinco minutos.
subtitulo: Qué instalar, qué escribir y qué esperar en cada paso, para probar la SF por primera vez en macOS.
version: Versión 1.3 · 29/11/2026
estado: Para la prueba con un colega en Mac · SF 2.0.5
destino: usuario
herramientas: recomendadas
pie: Guía para quien prueba la Software Factory por primera vez en un Mac. Contrastada con el plugin sf 2.0.5 publicado en jumibot/SoftwareFactory. Tus notas en este documento nos sirven: guárdalo con «Guardar» y envíanoslo.
---
# Primeros pasos con la SF en un Mac

> **Antes de empezar**
> La SF es un plugin para Claude Code: añade un panel, una cola de tareas y una forma de trabajar por ramas. No cambia nada de tu proyecto sin tu OK. Esta guía es para probarla en una carpeta vacía; si algo no sale como dice, apúntalo con una nota y sigue.

## Resumen | Seis pasos, dos de ellos una sola vez | Resumen {#resumen}

Necesitas cuatro cosas en el Mac, dos órdenes en la terminal y tres frases en el chat de Claude Code. Lo demás lo hace Claude, que te pregunta con menús y no aplica nada sin tu OK.

![](diagramas/arranque-mac.diagrama)

**5** minutos
{: .metrica}

**2** órdenes en la terminal
{: .metrica}

**3** frases en el chat
{: .metrica}

## Antes | Qué tiene que tener el Mac | Antes {#antes}

Son cuatro requisitos, y casi todos se resuelven con dos instalaciones: las herramientas de línea de órdenes de Apple (traen git y Python 3.9) y Homebrew para `gh`. Python no hay que prepararlo: en el Mac se llama `python3`, y la SF lo encuentra sola.

| Necesitas | Cómo se mira en la terminal | Si falta |
| --- | --- | --- |
| Claude Code, con tu sesión iniciada | `claude --version` | `curl -fsSL https://claude.ai/install.sh \| bash`, y al abrir `claude`, inicia sesión |
| git, con tu nombre y tu correo | `git --version` y `git config user.email` | `xcode-select --install`; el nombre y el correo te los pide Claude más tarde |
| Python 3.9 o posterior | `python3 --version` | Viene con lo anterior; si no, `brew install python` |
| `gh`, con tu cuenta de GitHub | `gh auth status` | `brew install gh` y después `gh auth login` |

Al hacer `gh auth login`, elige GitHub.com y HTTPS, y contesta que sí a usar tus credenciales de GitHub para git: así Claude puede subir tus cambios sin pedirte contraseña. La SF trabaja siempre con un repositorio en GitHub: si tu proyecto no lo tiene, lo crea como privado en tu cuenta.

Para comprobarlo todo de una vez:

```bash
claude --version; git --version; python3 --version; gh auth status
```

#### Si no tienes Homebrew

`gh` también se instala con el paquete de https://cli.github.com/. Homebrew se instala con la orden de https://brew.sh/.

#### Los documentos HTML de la SF

No hacen falta para esta prueba. Si más adelante pides un documento, Claude te dirá que instales `markdown` (`python3 -m pip install --user markdown Pillow`).

## Instalar | Dos órdenes, una sola vez por equipo | Instalar {#instalar}

En la terminal, estas dos órdenes, por este orden. La primera añade el catálogo de la SF a Claude Code y la segunda instala el plugin `sf` para tu usuario, con sus tres dependencias.

```bash
claude plugin marketplace add jumibot/SoftwareFactory
claude plugin install sf@softwarefactory --scope user
```

Tardan unos segundos cada una. Después, abre Claude Code en cualquier carpeta (`claude`) y escribe:

> comprueba la instalación de la SF

Claude mira el catálogo, el plugin y sus dependencias, la versión y los requisitos. Te dice en pocas líneas qué está bien y, si falta algo, te propone arreglarlo con un menú: «Arreglarlo» o «Dejarlo así». Si ha instalado o actualizado algo, te pedirá salir con `/exit` y volver a abrir Claude Code.

> [!aviso]
> No instales las dependencias a mano, ni antes ni después: `sf` las trae solas. Si la segunda orden falla, repítela; si sigue fallando, pide la comprobación y deja que Claude lo arregle.

#### Si ya la instalaste antes

Pide igualmente «comprueba la instalación de la SF»: si tu versión es vieja, Claude te propone actualizarla. A mano, sería `claude plugin marketplace update softwarefactory` y después `claude plugin update sf@softwarefactory`.

## Abrir | Tu carpeta, a pantalla completa | Abrir {#abrir}

Para la prueba, una carpeta vacía es lo más sencillo: la SF la prepara entera, con git, sus ramas y un repositorio privado en tu GitHub.

```bash
mkdir ~/prueba-sf && cd ~/prueba-sf && claude
```

Dentro de Claude Code, escribe `/tui fullscreen`. El panel de la SF sale a la derecha, con una bienvenida: el logo, una frase y la orden para empezar, «incorpora este proyecto a la SF». Sin pantalla completa la SF funciona igual, pero el panel queda reducido a una caja sobre el prompt.

Si escribes otra cosa antes de incorporar, Claude te preguntará primero si quieres incorporar la carpeta: «Sí, incorporarlo», «Ahora no» o «No, y no vuelvas a preguntar en esta carpeta».

## Incorporar | Unos menús y tu OK | Incorporar {#incorporar}

Pulsa la orden de la bienvenida o escribe «incorpora este proyecto a la SF». Claude va paso a paso, y el panel enseña la lista de pasos con lo que vas contestando. Cada menú trae primero la opción recomendada: en la prueba, basta con aceptarla, salvo en la metodología.

::: tarjetas 2 plegables

### Plugin y caso {color=turquesa icono=check}

Qué hace
:   Mira que tu SF esté al día y deduce que es un proyecto nuevo, porque la carpeta está vacía.

Qué contestas
:   «Prepararlo para la SF». Si hay una versión nueva, acepta actualizar: Claude la carga y sigue solo.

### Repositorio {color=turquesa icono=rama}

Qué hace
:   Te cuenta cómo lleva la SF el repositorio: `main` con lo publicado, `develop` con lo terminado, una rama por tarea, y los commits los hace Claude.

Qué contestas
:   «Sí, trabajemos así» y, para GitHub, «Sí, privado». Si git aún no tiene tu nombre y tu correo, te los pide aquí.

### Identidad {color=naranja icono=documento}

Qué hace
:   Propone el nombre y una línea de descripción, y pregunta si sigues la metodología de la SF.

Qué contestas
:   El nombre que quieras. En la metodología, para esta prueba, «No, solo tareas y ramas»: con ella, el proyecto empieza por escribir su visión antes del código.

### Convenciones {color=naranja icono=dialogo}

Qué hace
:   Idioma, forma de los commits, kanban y la firma de Claude en los commits.

Qué contestas
:   Lo recomendado: español, sin kanban y con la firma de Claude.

:::

Después, Claude te enseña en el chat lo que va a crear, cambiar y subir a GitHub, y pregunta «¿Aplico estos cambios?». Con «Sí, aplícalos», crea el repositorio privado, las ramas y la ficha del proyecto (`.sf/proyecto.json`), hace el commit y lo sube. El panel pasa a enseñar el nombre del proyecto y sus secciones de tareas, todas a cero. El informe final acaba con una sugerencia para tu primera tarea. Al abrir una sesión en un proyecto ya incorporado, y tras `/clear`, el arranque acaba con el logo grande de la SF, en sus colores, y «Ya puedes empezar.»: hasta que lo ves, Claude puede estar preparando cosas.

## Primera tarea | Pídela con tus palabras | Primera tarea {#primera-tarea}

Escribe, por ejemplo:

> añade un README que explique el proyecto

Esto es lo que pasa, en orden:

1. Claude la anota en la cola como tarea, con su número y sus pasos, y la pone en curso: la ves en el panel.
2. Le crea su rama y lanza un subagente que la hace en segundo plano. Mientras, puedes seguir hablando con Claude.
3. Cuando el subagente termina, Claude te resume qué ha hecho y la tarea queda lista para probar (▶️ en el panel).
4. En el panel, «Activar rama» pone tu carpeta en la rama de la tarea para que mires el README.
5. Si te vale, «Cerrar», y confirma con el segundo clic. La tarea entra en `develop` como un solo commit y se sube a GitHub (🔒 cerrada).

> **Lo que no hace sin ti**
> Cerrar una tarea, descartarla o publicar una versión. Crear la tarea, su rama y sus commits sí los hace solo: es lo que aceptaste en el menú del repositorio.

## Si algo falla | Qué hacer en cada caso | Si algo falla {#si-falla}

Casi todo se resuelve pidiendo a Claude «comprueba la instalación de la SF». Lo demás:

| Lo que ves | Qué hacer |
| --- | --- |
| `claude plugin install` da «not found in marketplace» | Falta el catálogo: lanza antes la primera orden de «Instalar». |
| `/plugin` dice que `sf` está «failed to load» | Pide la comprobación: suele faltar una dependencia y Claude la instala. |
| No sale el panel ni la bienvenida | Escribe `/tui fullscreen`; si sigue sin salir, `/exit`, vuelve a abrir `claude` y pide la comprobación. |
| Al instalar sale un diálogo de Apple para las herramientas de desarrollo | Acéptalo: es lo que trae git y `python3`. Al terminar, vuelve a abrir la terminal. |
| La incorporación pide usuario y contraseña de GitHub al subir | Lanza `gh auth setup-git` y dile a Claude que siga. |
| Tras incorporar, Claude no habla de tareas ni de la cola | Escribe `/clear`: entrega las reglas de la SF. |
| Se queda a medias | El panel la deja «En pausa»: pulsa «Continuar incorporación a la SF». |

## Tus notas | Qué nos interesa saber | Tus notas {#notas}

La prueba sirve para ver dónde se atasca alguien que empieza. Mientras la haces, apunta con las notas de este documento (o en un papel):

- cuánto tardas desde la primera orden hasta cerrar tu primera tarea;
- cada vez que no sabes qué hacer o qué contestar, y en qué paso;
- cada texto de Claude o del panel que no entiendes;
- lo que esperabas y no pasó, o pasó distinto de como lo cuenta esta guía.

Al terminar, pulsa «Guardar» y envíanos el archivo. Si quieres, borra después el repositorio de prueba desde su página de GitHub («Settings», al final) o con `gh repo delete`, que antes pide `gh auth refresh -s delete_repo`.
