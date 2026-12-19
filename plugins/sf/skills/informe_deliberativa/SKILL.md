---
name: informe_deliberativa
user-invocable: false
description: Crea o pone al día el informe de una tarea deliberativa de la Software Factory (investigar, deliberar, diseñar) — con la estructura fija de resumen, el análisis con cada pregunta junto a lo que pregunta, lo decidido, las separaciones propuestas y las tareas que salen — y con las preguntas como fichas con opciones, recomendación destacada y estado (abierta, por aplicar, decidida, separada; las decididas y separadas ya aplicadas no salen), reunidas en «Preguntas» de la barra, al día con cada respuesta del propietario. Cada vuelta sube la versión, respalda la anterior en _respaldo/ y regenera el HTML. Úsala cuando una tarea deliberativa escriba o actualice su informe, cuando haya que registrar en él una respuesta, una decisión o una separación, o al pasar un informe antiguo a este formato. Usa el generador y los recursos comunes de crear_documentos.
---

# Informe de una deliberativa

Una tarea deliberativa (investigar, deliberar o diseñar; «Siete tipos de tarea en tres familias», 223) da **un informe y las tareas que salgan de él** («Una tarea deliberativa da un informe y las tareas que salgan», 218). Sus dilemas viven en el informe, al día con cada respuesta del propietario, y no en la cola ni en otro archivo. Lo que es de otra tarea se propone separar; al cerrar, lo que siga abierto sale a su tarea («En una deliberativa, lo que es de otra tarea se propone separar», 221). Una deliberativa no prueba nada y solo cambia su informe: lo que haya que aplicar lo hacen las tareas que crea.

Esta skill dice qué lleva el informe, cómo se escriben sus preguntas y cómo es cada vuelta. El generador, los recursos, los temas y la comprobación son los de `crear_documentos`, que se lee junto a esta. Es la skill del agente de la familia deliberativa, cuando exista («Agentes del plugin por familia de tarea, solo si la especialización aporta», 282); mientras tanto, la carga el subagente de la tarea. El porqué de cada regla, en [references/porque.md](references/porque.md); se lee solo si hace falta.

**El lector es el propietario, que tiene que decidir.** El informe le ahorra trabajo: cada pregunta está junto a lo que pregunta, todas se reúnen en «Preguntas» de la barra, cada pregunta se responde con una letra y la recomendación se distingue de un vistazo. Comunicar bien es un objetivo de la SF (decisión 231).

## Dónde va

- En un proyecto incorporado a la SF, en `sf/informes/` («Los documentos de la SF van en la carpeta sf/», 203).
- En la propia SF, igual, en `sf/informes/` («Todos los informes de las tareas de la SF se mudan a sf/informes/», 346).

El nombre del archivo es el tema, no el número de la tarea: `Tipos de tarea.md` y su `.html`. Las versiones sustituidas van a `_respaldo/`, en la misma carpeta.

**Modelo:** el informe `sf/informes/Tipos de tarea.md` de la SF (tarea 274). Si está en el equipo, se lee como ejemplo; su contenido no se copia. La plantilla vacía está en `assets/plantilla-informe.md`.

## Estructura

En la prosa, **alguna negrita para lo importante** (una cifra clave, la conclusión, la condición que cambia algo): como mucho una o dos por párrafo y no en todos (`crear_documentos`, 489).

Las secciones van siempre en este orden, con estos `{#id}`, para que el propietario sepa dónde mirar y las tareas puedan enlazarlas. La primera versión ya lleva sus recursos (`crear_documentos`, «Desde la primera versión»): el esquema del proceso o del conjunto, las tarjetas y el análisis largo partido.

1. **Resumen** `{#resumen}`. La conclusión en dos o tres párrafos cortos: qué se propone, en qué se apoya y cuántas preguntas quedan. Si un esquema aclara el conjunto, va aquí. Las preguntas no se enumeran aquí: las reúne «Preguntas» de la barra, con su estado y el salto a cada una.
2. **El análisis**, en una o varias secciones propias: lo que se estudió y lo que se propone, con su porqué. Primero lo que se propone o se concluye, aunque se derive del resto; después, la valoración que lo sostiene y sus límites. Aquí van las tarjetas, los esquemas y las tablas del tema, y **cada pregunta, junto a lo que pregunta** (decisión 480): en la sección o tras el apartado que la plantea, no al final (ver «Las preguntas»).
3. **Decidido** `{#decidido}`. Una tabla con las decisiones del propietario que fija esta tarea: `Nº | Decisión | Qué fija aquí`. Cada decisión está registrada en su archivo de decisiones antes de aparecer aquí.
4. **Separar** `{#separar}`. Las separaciones propuestas: una tarjeta por separación (`{: #a-<destino>}`), con qué se lleva (las preguntas, con enlace a cada una) y adónde (una tarea nueva, un paso de una tarea existente o `/sf_split`). Si hay que elegir cómo separar, también es una pregunta.
5. **Tareas** `{#tareas}`. Las tareas que salen: `Tarea | Tipo | Qué hace`. Las que ya existen, con su número.

Anexos, al final y solo si hacen falta: fuentes (`::: fuentes`), datos completos, texto propuesto para un documento que cambiará otra tarea.

Si el análisis no deja nada por separar o crear, esas secciones se quitan; las demás no cambian de orden. Ya no hay sección «Por decidir»: las preguntas van en el análisis. Un informe anterior que la tenga se deja como está hasta su próxima vuelta, en la que sus preguntas se llevan junto a lo que preguntan.

**Cabecera:** `antetitulo` con «Proyecto · Informe de <análisis, diseño o investigación> · <mes año>», `lema`, `subtitulo` con lo que el informe responde, `version` (arriba a la derecha, decisión 486), `estado` («Propuesta · Tarea N», «Decidido · Tarea N»…), `portada: oscura`, `destino: proyecto`, `herramientas`, `menu: secciones` (el propietario salta entre secciones), `tipo` («Informe de análisis», «Informe de diseño», «Informe de investigación») y `pie` con la tarea, de qué parte el informe y quién decide.

**Portada en tres líneas:** la portada lleva como mucho tres líneas de texto bajo el título; si hace falta decir más antes de empezar, va en un recuadro introductorio (`> **Etiqueta**` entre el `# Nombre` y la primera `##`), no en la portada.

El informe lleva el número de su tarea sobre el título de la portada («Tarea N»): el generador lo toma del campo opcional `tarea` o, si no está, del «Tarea N» del `estado`; sin ninguno, no pinta nada.

## Las preguntas

**Cada pregunta va en su sitio** (decisión 480): un bloque `::: preguntas` justo después de lo que pregunta (el apartado del análisis, el esquema o las opciones que compara), no al final del informe. Dos preguntas sobre lo mismo van en el mismo bloque. «Preguntas» de la barra las reúne todas en el orden del documento, con su estado y el salto a cada una: no hace falta una sección que las junte.

**Cuando se ven las opciones** (dos esquemas, dos textos, unas tarjetas que comparan), cada una se elige en su sitio, con el recurso «Se elige en su sitio» de `crear_documentos`: el apartado o la tarjeta de cada opción lleva `data-pregunta="pN" data-opcion="A"` (o `pregunta=pN opcion=A` en una tarjeta), y la ficha de la pregunta, con su contexto y su recomendación, va justo después.

Cada pregunta es una tarjeta de `::: preguntas`, el recurso «pregunta con opciones» de `crear_documentos`:

```markdown
::: preguntas 2 plegables

### 1 · Cómo se cumple «solo su documento» {recomendada=A} {: #p1}

Una tarea de documentos solo debería cambiar su documento. Hoy nada lo vigila: un paso de esa tarea puede tocar cualquier archivo, y entra en `develop` al cerrarla sin que nadie lo vea.

Opción A
:   La tarea declara su documento con una orden, y `cerrar` se niega si la rama toca otros archivos.

Opción B
:   Solo la regla, escrita en la orquestación.

Recomendación
:   **A.** Se cumple con un comando, no con la memoria del principal.

:::
```

- **Una decisión por pregunta**, con un título que la nombra y un número por importancia (1 la más importante). El número y el ancla `{: #pN}` no cambian aunque la pregunta se decida o se separe: los pasos de las tareas la citan por ellos («Decidir … (pregunta 5) (informe «Tipos de tarea», tarea 274)»).
- **Se entiende sola.** El propietario lleva muchas tareas a la vez: la pregunta no da por sabido nada de la tarea, de otras preguntas ni de otras decisiones. Primero, de qué va, en palabras llanas: qué regla de la SF toca y cómo lo vive el propietario (el panel, la cola, un botón, un documento). Después, qué cambia y por qué hay que elegir. Dos o tres frases cortas.
- **Parte de lo que se ve hoy, comprobado.** La pregunta dice si lo que toca funciona hoy, dónde y cuándo lo ve el propietario (o que no lo ve, porque solo lo lee Claude), comprobado en el código, no supuesto. Separa lo que cambia o se depreca (la decisión antigua y por qué) de lo que sigue funcionando, y se adelanta a la duda obvia: «¿esto existe todavía?».
- **Sin números como sujeto.** Una decisión, una tarea o una propuesta se nombra por lo que dice, y su número va solo entre paréntesis detrás: «Las letras A y H del bloque de tareas del panel (053)», no «la 053». Igual en el título, las opciones y las tablas del informe.
- **Dos o tres opciones**, `Opción A`, `Opción B`…, cada una con lo que pasará si se elige, en una o dos frases. «Como hoy» es una opción cuando lo es de verdad.
- **Recomendación** con su porqué en una frase, y `recomendada=A` en el título para que se destaque. Toda pregunta abierta lleva recomendación; el generador avisa si falta.
- **Estado**, al día con cada respuesta:
  - `estado=abierta` (por defecto): se espera la respuesta;
  - `estado=decidida elegida=B`: con un campo `Decisión` que dice lo elegido, con sus matices, y el número de la decisión registrada. Ya aplicada en el informe: no sale (decisión 511);
  - `estado=separada destino=tarea_303`: se fue a otra tarea, que ya existe (el `_` se lee como espacio). Tampoco sale;
  - `estado=por-aplicar elegida=B` o `estado=por-aplicar destino=tarea_303`: decidida o separada, pero aún no aplicada en el informe. Sale con su marca («Decidida · B · por aplicar»), la elegida destacada y las demás en gris.
- Las preguntas que dependen de otra se dicen en su contexto, con enlace a la otra.

Cuando una pregunta se decide o se separa, la vuelta la aplica: el texto recoge lo elegido, la decisión pasa a la tabla de «Decidido» (o la separación a «Separar») y la pregunta queda `decidida` (o `separada`), sin tarjeta (decisión 511). Su `.md` la conserva, y su ancla `#pN` sigue valiendo para los enlaces. Solo si la aplicación no cabe en esa vuelta, queda `por-aplicar` hasta que se aplique. El resumen dice cuántas siguen abiertas.

## Cada vuelta

Cada respuesta del propietario, o cada avance del análisis que cambie el informe, es una vuelta:

1. **Respaldar** la versión que se va a sustituir: `python -I -X utf8 <skills>/crear_documentos/scripts/respaldar.py <informe>.md <motivo>` («Antes de sustituir un documento, se respalda en _respaldo/», 217).
2. **Escribir** los cambios: lo elegido en el texto y el estado de las preguntas respondidas (`decidida` o `separada` ya aplicadas, sin tarjeta), «Decidido», las separaciones y las tareas, y el resumen. **Subir la versión** en la cabecera (2.5 → 2.6; el primer número cuando cambia la estructura del informe) y poner al día el `estado`.
3. **Regenerar el HTML** en el mismo cambio («Cada cambio de un .md regenera su HTML», 220), con el kit actual aunque el cambio sea pequeño; si su maqueta no lo admite, se dice (488):

   ```bash
   python -I -X utf8 <skills>/informe_deliberativa/scripts/informe_to_html.py <informe>.md
   ```

4. **Llevarlo a `develop`** sin rama, porque es un documento nuevo («Los documentos nuevos van a develop en cada vuelta y se ofrecen en el navegador», 216), con la orden que lo hace cuando exista (216).
5. **Ofrecer abrir el HTML** en el navegador, con la versión nueva. Siempre con la herramienta del mod `mcp__sf__abrir_pagina`, nunca desde el disco, para que lleve comentarios, y respuestas si tiene preguntas abiertas (434, 476). Si las respuestas llegaron desde la página, no se abre otra vez: la página abierta ofrece sola la versión nueva.

## Comprobación

En un cambio pedido desde la página del informe, la comprobación va después de regenerar y llevar a `develop` (506): el propietario lo ve antes y el arreglo, si hace falta, llega en otra vuelta. En la primera versión o una vuelta grande, antes de enseñarlo.

La de `crear_documentos` («Comprobación») y, además:

- cada pregunta abierta tiene al menos dos opciones y una recomendada; ninguna decidida sin `elegida` ni separada sin `destino`;
- ninguna `por-aplicar` que la vuelta ya haya aplicado: pasa a `decidida` o `separada` (decisión 511);
- cada pregunta se entiende leída sola, sin nada de antes, y ningún número de decisión o de tarea hace de sujeto;
- cada pregunta está junto a lo que pregunta, no reunida al final;
- las cuentas del resumen (preguntas abiertas, separaciones, tareas) coinciden con el informe;
- cada enlace a una pregunta (`#pN`) o a una separación (`#a-…`) existe;
- la tabla de «Decidido» solo trae decisiones ya registradas.
