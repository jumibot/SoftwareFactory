---
version: 29-11-2026 · sf 2.0.1
destino: proyecto
herramientas: recomendadas
---
# SoftwareFactory: guía de desarrollo y mejora de la fábrica de software

Guía para quien desarrolla la SF. Presentación pública: [README](README.md), [castellano](README.es.md) y [web](https://jumibot.github.io/SoftwareFactory/).

> **Qué es**
> La SF es un método y unas herramientas sobre Claude Code para que una sola persona lleve varios proyectos a la vez.
>
> Su objetivo no es producir más, sino pedir menos atención.
>
> Los documentos distinguen acuerdos, propuestas y pendientes.
>
> Para leer esta guía en local con el estilo de la SF, abre [DESARROLLO.html](DESARROLLO.html): sus enlaces llevan a las versiones html.
>
> **Estado:** en desarrollo. La SF se distribuye como el plugin `sf`, cuya versión publicada es la del último tag `vX.Y.Z` (y la `version` de [`plugin.json`](plugins/sf/.claude-plugin/plugin.json) en `main`); JKanban tiene MCP, pero aún no está instalado en la SF; varias propuestas esperan aprobación.

## Qué te aporta la SF

- **Varias tareas a la vez.** Cada petición es una tarea con su ayudante de Claude y su rama, y todas avanzan en paralelo.
- **Todo a la vista.** Un panel en vivo muestra qué está en curso, qué espera y qué puedes probar.
- **Sin perder el control.** Antes de publicar se revisa que no se cuele ningún dato privado.
- **Documentos claros.** Informes y guías con el mismo estilo, listos para leer y compartir.

## Instalar

Requisitos: Claude Code, git, `gh` con la sesión iniciada (`gh auth login`) y Python 3.9 o posterior. Funciona en Windows, macOS y Linux.

Una sola vez por equipo:

```bash
claude plugin marketplace add jumibot/SoftwareFactory
claude plugin install sf@softwarefactory --scope user
```

Instalar `sf` trae solas sus tres dependencias (`gsap-skills`, `threejs-skills` y `oklch-skill`): no las instales a mano. Después:

1. **Comprueba la instalación.** Abre Claude Code y pídele: «Comprueba la instalación de la SF: el catálogo softwarefactory, el plugin sf@softwarefactory y sus dependencias, con `claude plugin list`, y arregla lo que falte con mi OK». Claude lo mira todo, te dice qué falta y lo arregla si le das el OK.
2. **Empieza.** Abre Claude Code en una carpeta vacía o en tu proyecto. Claude te preguntará si quieres incorporarlo a la SF; dile que sí. Pon la pantalla completa (`/tui fullscreen`) para ver el panel de la SF a la derecha.

Más detalle, en [el README del plugin](plugins/sf/README.md#instalación).

La SF tiene licencia MIT ([LICENSE](LICENSE)); lo que toma de terceros y sus licencias, en [`plugins/sf/LICENCIAS-DE-TERCEROS.md`](plugins/sf/LICENCIAS-DE-TERCEROS.md).

## Vamos a empezar

- **Si eres el propietario:** las proyecciones de caso de uso (en el [índice](docs/indice-de-la-documentacion.md)) cuentan la SF ya funcionando, tal como la imaginamos, a través de un caso concreto. [Cómo funciona la Software Factory](docs/como-funciona-la-software-factory.md) describe los componentes de la SF y lo que ve quien la usa. Después, la metodología y la especificación.
- **Si desarrollas la SF:** [Cómo se desarrolla la Software Factory](docs/como-se-desarrolla-la-software-factory.md) dice dónde se escribe, qué hay en el repositorio y cómo se prueba y se publica un cambio.
- **Si eres Claude Code:** empieza por [CLAUDE.md](CLAUDE.md), que tiene las instrucciones de entrada y de colaboración.
- **Cambios en la SF:** cada tarea, en su rama `feature/NN-nombre` desde `develop`; probada, entra en `develop` por squash y push. Publicar es pasar `develop` a `main` con el tag `vX.Y.Z` ([metodología, 2](plugins/sf/skills/metodologia/references/desarrollo-de-proyectos.md)).
- **Mejoras:** se registran en [propuestas](sf/propuestas.md) con su origen, aunque surjan en otro proyecto, y se aplican solo con aprobación del propietario. Al decidirse, pasan a [decisiones](sf/decisiones/README.md).
- **Información que falta:** se pide; no se inventan requisitos ni decisiones.

## Documentación

Qué documentos hay, qué es cada uno y cuándo abrirlo está en el [Índice de la documentación](docs/indice-de-la-documentacion.md): las proyecciones de caso de uso, el mapa de las piezas, la metodología y la especificación, las quince skills del plugin, y las decisiones, las propuestas y los informes, estos tres últimos en `sf/`. La licencia MIT está en [LICENSE](LICENSE); lo que la SF toma de terceros, en [`plugins/sf/LICENCIAS-DE-TERCEROS.md`](plugins/sf/LICENCIAS-DE-TERCEROS.md).

Las skills externas no viajan en el plugin: son dependencias de `sf` y se instalan con él (decisiones 175 y 176).

- `oklch-skill`: color en OKLCH, paletas y contraste. Viene de [jakubkrehel/oklch-skill](https://github.com/jakubkrehel/oklch-skill), fijada al commit `0e81f04`. La usa `crear_documentos` para crear las series de colores de los temas; se invoca como `oklch-skill:oklch-skill`.
- `gsap-skills`: animación web, de las skills oficiales de GreenSock ([greensock/gsap-skills](https://github.com/greensock/gsap-skills)), fijada al commit `aed9cfd`. La usa `infografia_tecnica` con cinco de sus skills: core, timeline, plugins, utils y performance.
- `threejs-skills`: 3D en la web, de [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills), fijada al commit `0e18186`. La usa `infografia_tecnica` con diez de sus skills: fundamentals, geometry, materials, lighting, textures, animation, interaction, shaders, postprocessing y performance.

`crear_documentos` necesita además `dataviz` para validar las series de colores; no es un plugin y la trae el entorno. Si no está, la skill dice qué hacer.

## Pendiente

Lo más inmediato:
- Aprobar o ajustar las propuestas de mejora del 26 de octubre.
- Decidir cómo se instala JKanban dentro de la SF y construir su MCP a medida.
- Migrar lo que dependa de claude.ai/design antes de que cierre, el 14 de diciembre de 2026.
- Probar `diseno_interfaz` y `definicion_tecnica` en un proyecto real.

El estado completo está en [propuestas](sf/propuestas.md), [decisiones](sf/decisiones/README.md) y la sección de próximos pasos de la [especificación](docs/specs/funcional/software-factory.md).

## Trucos

Órdenes que se lanzan directamente, sin pedírselas a Claude, para ir más rápido y gastar menos tokens. Ninguna cambia la cola: en la SF solo la escribe Claude.

### Documentos

- Generar el HTML de una visión o de un informe. El script encuentra solo la identidad de `docs/identidad/`; el `.html` no se edita a mano.

  ```bash
  python -I -X utf8 plugins/sf/skills/documento_vision/scripts/doc_to_html.py docs/specs/vision/hombre-orquesta.md
  python -I -X utf8 plugins/sf/skills/informe_deliberativa/scripts/informe_to_html.py "sf/informes/<informe>.md"
  ```
- Comprobar un documento generado en escritorio y móvil, en claro y oscuro: desbordes, errores de JS, contraste, enlaces rotos e impresión en A4.

  ```bash
  python -I -X utf8 plugins/sf/skills/crear_documentos/scripts/comprobar_documento.py docs/<documento>.html
  ```
- Respaldar un documento antes de sustituirlo por una versión nueva, en `_respaldo/` y sin tocar git:

  ```bash
  python -I -X utf8 plugins/sf/skills/crear_documentos/scripts/respaldar.py docs/<documento>.md <motivo>
  ```
- Leer las notas que alguien dejó en una copia guardada de un documento, por sección:

  ```bash
  python -I -X utf8 plugins/sf/tools/kit_documentos/extraer_notas.py <copia>.html
  ```
- Regenerar DESARROLLO.html cada vez que cambie esta guía:

  ```bash
  python -I -X utf8 scripts/readme_a_html.py
  ```
- Regenerar el listado de informes del [índice de la documentación](docs/indice-de-la-documentacion.md) al añadir o renombrar un informe, y comprobar que sus enlaces existen:

  ```bash
  python -I -X utf8 scripts/indice_documentacion.py
  python -I -X utf8 scripts/indice_documentacion.py --comprobar
  ```
- Regenerar el índice de decisiones (README, vigentes y deprecadas) tras añadir o editar una decisión a mano:

  ```bash
  python -I -X utf8 plugins/sf/tools/indice_decisiones.py sf/decisiones
  ```

### Diagramas

- Generar un diagrama suelto desde sus datos, para verlo antes de meterlo en un documento:

  ```bash
  python -I -X utf8 plugins/sf/skills/diagramas/scripts/generar_diagrama.py <datos>.diagrama -o <salida>.html
  ```
- Comprobar los diagramas de una página a 375 y 1440 px: solapes, desbordes, letra mínima, contraste y fichas con teclado.

  ```bash
  python -I -X utf8 plugins/sf/skills/diagramas/scripts/comprobar_diagramas.py <página>.html --oscuro
  ```

### Comprobar

- Comprobar lo que has cambiado con una sola orden, que elige los tests que tocan y salta los que ya pasaron:

  ```bash
  python -I -X utf8 plugins/sf/tools/comprobar.py
  ```
- Lanzar todos los tests de Python del plugin, cuando quieras la vuelta completa:

  ```bash
  python -I -X utf8 -m pytest plugins/sf/tests
  ```
- Validar el plugin con las herramientas de Claude Code:

  ```bash
  claude plugin test plugins/sf
  claude plugin validate plugins/sf
  ```
- Ver la configuración de un proyecto con sus problemas, sin escribir nada:

  ```bash
  python -I -X utf8 plugins/sf/tools/configuracion.py ver
  ```

### Cola y publicación

- Ver la cola, la lista y una tarea, sin tocarla:

  ```bash
  python -I -X utf8 plugins/sf/tools/cola.py lista
  python -I -X utf8 plugins/sf/tools/cola.py ver <N>
  ```
- Revisar antes de publicar que no se cuelen secretos, datos personales o archivos internos. Solo lee; sale con 3 si encuentra algo:

  ```bash
  python -I -X utf8 plugins/sf/tools/revision_publica.py
  ```

### La web

- Regenerar los pantallazos de la página y del README (`site/img/`) cada vez que cambien sus textos o el panel:

  ```bash
  python -I -X utf8 scripts/capturas_web.py
  ```
- Poner en la web el estilo de la SF (colores, letra y logos de `docs/identidad/estilo.json`) cada vez que cambie, y después regenerar los pantallazos; una prueba avisa si la web se queda atrás:

  ```bash
  python -I -X utf8 scripts/estilo_web.py
  ```
