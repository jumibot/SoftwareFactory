# Por qué de cada regla

El porqué de las reglas que la skill y su referencia, [desarrollo-de-proyectos.md](desarrollo-de-proyectos.md), citan por el número de una decisión de la SF, en su orden. Cada entrada cita la decisión con su título y su número entre paréntesis.

## Qué pertenece a cada proyecto consumidor

- **Las reglas las entrega el mod, también en la propia SF** («En la SF, las reglas y sf:orquestacion las entrega el mod, como en los demás proyectos», 298; «La SF se lleva como los demás proyectos: .sf/proyecto.json, documentos en sf/ y sin excepciones», 299): así la SF se prueba exactamente como la reciben los demás proyectos, y no hay reglas que digan una cosa en los proyectos y otra en la SF. Además, una sesión con la SF apagada no sigue leyendo reglas de la SF en el `CLAUDE.md` sin saber que está apagada.

## Tareas y cola

- **El foco solo lo mueve el propietario** («Con un foco fijado y sin resolver no se cambia de tarea sin instrucción expresa del propietario», 337): Claude puso en curso otra tarea y movió a ella el foco mientras el propietario probaba una, y le sacó de la prueba que tenía a medias. Cada cambio de tarea no pedido rompe su hilo.
- **El foco y las esperas, guardados en la cola** («El foco y las esperas guardados en la cola…», 382): tras `/clear` o al compactar, el principal podía perder cuál era el foco; quien prueba una tarea en observación sigue hablando de ella; y una espera escrita solo como texto no la ve el mod, que volvería a pedir el subagente de la tarea que espera.
- **«Esperar al propietario: …»** («Una tarea que espera al propietario lleva el paso «Esperar al propietario: …»», 368): con el paso, el panel la pinta en rojo y el propietario ve de un vistazo qué le toca.
- **Los estados, con el nombre del panel** («Los estados de las tareas se nombran con el lenguaje de la SF», 204): el propietario ve las tareas en las secciones del panel; los nombres de la cola (`en-cola`, `en-observacion`) u otros ajenos describen mal lo que pasa.
- **Una tarea de código tampoco crea documentos** («Una tarea de código tampoco crea documentos», 369): una documental solo toca su documento, y una de código, el código y lo que va con él; crear un documento cuenta igual que cambiarlo.

## Ramas y subagentes

- **Una sola orden para comprobar** («Una orden del plugin comprueba cualquier proyecto: selecciona en una ronda, ejecuta en otra y resume», 430): el gasto al testear está en cuántas veces se lanzan las comprobaciones y en cuántos turnos, no en lo que dicen; una llamada por vuelta, con pocas líneas de salida, gasta menos que órdenes sueltas repetidas.
- **Lo declarado, solo lo que la detección no sabe** («La SF declara sus tests igual que un proyecto regular», 467): declararlo todo a mano lo dejaría fijo, sin ponerse al día solo con lo que la orden ve lanzar; y la SF se lleva igual que los demás proyectos.
- **Lo visto, en `sf/` y versionado** («Lo que la orden de comprobar ha visto lanzar se guarda en sf/, versionado en develop», 457): en la carpeta de un worktree se perdía al cerrar la tarea y fuera de git no lo compartían las máquinas; un commit por vuelta llenaría `develop` de commits sin interés.
- **Una sola sesión con la SF por proyecto** («Una sola sesión con la SF por proyecto», 193): una segunda sesión en el mismo proyecto recibía los avisos de subagentes de la primera y llegó a poner en curso una tarea y lanzar su subagente. Las dos comparten copia de trabajo, rama activa, cola y worktrees. El latido de cada minuto dice cuál la lleva; unos tres minutos sin latido la dan por cerrada.
- **Apagada, sin panel** («Sin la SF activa no hay panel: se avisa al apagarla porque ya hay latido en el proyecto», 296): un panel en versión apagada confunde, porque parece que la SF sigue. Basta con avisar una vez, al apagarla.
- **Apagada, Claude Code sin más** («Una sesión con la SF apagada, y /sf_forzar_inactiva, dejan Claude Code sin más», 297): una SF a medias, con reglas y bloqueos pero sin tareas ni panel, confunde. Apagada quiere decir apagada: ni el control de un proyecto por sesión, ni la regla del prompt de sistema, ni el contexto de la SF.
- **Apagada, el mod no entrega nada** (298): la sesión apagada es Claude Code sin más, también en la propia SF.

## Estructura documental común

- **Un solo formato, regla y porqué** («Las decisiones, en un solo formato: regla y porqué», 388): había tres formatos descritos y ninguno era el que se usaba; queda el que ya se escribe, corto y con el porqué aparte.
- **Vigentes y deprecadas, en dos catálogos** («Vigentes y deprecadas, en dos catálogos distintos con un punto de entrada común», 389): lo eligió el propietario, para tener separadas las que se aplican de las superadas, accesibles las dos desde un punto común.
- **La fecha, la del registro** («La fecha del nombre de archivo de una decisión es la de su registro», 390): es la que pone `cola.py decision`; el código y el texto no coincidían.
