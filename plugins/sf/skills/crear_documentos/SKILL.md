---
name: crear_documentos
user-invocable: false
description: Lo común para crear cualquier documento de la Software Factory — el generador .md → HTML, el catálogo de recursos con su sintaxis (portada, secciones plegables, recuadros, tarjetas con color, icono y plegado, columnas, fichas con buscador, preguntas con opciones, fuentes y referencias, esquemas SVG, bloques de código coloreados con botón de copiar), cuándo usar cada recurso y la norma de usarlos desde la primera versión, el estilo del proyecto (docs/identidad/estilo.json, con su contraste), los temas y la identidad del proyecto, las herramientas de lectura, el respaldo en _respaldo/, la impresión A4 y la comprobación en escritorio y móvil. Úsala junto a la skill del tipo de documento (documento_fundacional, informe_deliberativa, documento_vision…), y también para crear un tipo de documento nuevo, añadir o cambiar un recurso, un tema o la identidad de un proyecto, o generar, respaldar y comprobar el HTML de un documento.
---

# Crear documentos

Esta skill reúne lo común a todos los documentos de la SF. Encima van las **skills de cada tipo de documento**: cada una dice para quién es su documento, qué secciones lleva y con qué tono, cómo se crea (fases, diálogo con el autor, revisión) y qué recursos de este catálogo usa. Un recurso nuevo mejora todos los documentos a la vez, y crear un tipo de documento nuevo es escribir solo lo suyo («Una skill general de diseño de documentos, y skills de contenido encima», decisión 232).

Comunicar bien es un objetivo de la SF: la usabilidad de los documentos no es un adorno (decisión 231). El porqué de cada regla, en [references/porque.md](references/porque.md); se lee solo si hace falta.

## Tipos de documento

| Tipo | Skill | Generador | Recursos |
| --- | --- | --- | --- |
| Documento fundacional | `documento_fundacional` | `scripts/fundacional_to_html.py` de su skill | Su `perfil.json` |
| Informe de una tarea deliberativa | `informe_deliberativa` | `scripts/informe_to_html.py` de su skill | Su `perfil.json`, con las preguntas |
| Visión y documentos explicativos («Cómo funciona…») | `documento_vision` | `scripts/doc_to_html.py` de su skill | Su `perfil.json`: todo el catálogo, con las subsecciones plegables y las anclas de la maqueta antigua |
| Página de decisión (suelta, para que el propietario elija) | esta | `scripts/decision_to_html.py` | `assets/decision/perfil.json`: preguntas, tarjetas y columnas, con muestras de color y vistas |

Todos los tipos usan el **generador único** de esta skill, `scripts/documento_a_html.py`, con su **perfil**. La maqueta antigua de la visión (`carcasa.py` y `estilo_base.css`) se retiró: regenerar un documento hecho con ella ya lo migra («Cada documento se migra al generador único cuando se vuelve a tocar», 309). Sus opciones en comentarios antes del título (`<!-- destino: … -->`) siguen valiendo, con un aviso, hasta que `scripts/convertir_cabecera.py` las pasa a la cabecera.

### El perfil de un tipo de documento

Cada skill de tipo lleva un `perfil.json` en su carpeta:

```json
{"tipo": "Documento fundacional", "descripcion": "…", "recursos": ["tarjetas", "columnas", "fichas", "fuentes", "infografia"], "css": [], "js": []}
```

- `tipo`: el nombre por defecto del tipo (pie y título de la pestaña), si la cabecera del `.md` no da otro.
- `recursos`: los bloques del catálogo que usa (`tarjetas`, `columnas`, `fichas`, `preguntas`, `fuentes`, `infografia`). Así un tipo elige: un documento técnico puede usar recursos que uno para usuarios no usa. Si el `.md` usa uno que no está, el generador se detiene y lo dice. Sin `recursos`, todos. `infografia` va en todos: una infografía técnica se puede meter en cualquier documento que la necesite (decisión 330).
- `css` y `js`: recursos propios del tipo, con rutas relativas al perfil. Van después de los comunes y antes de los del proyecto, con su marca `data-kit` para que `actualizar_copia.py` los ponga al día.
- `subsecciones` (`no`, por defecto, o `plegables`): con `plegables`, cada `###` del cuerpo de una sección es una subsección plegable, abierta, y cada `####`, un detalle plegado (el que la opción de lectura `bocadillos` abre encima del texto). Su símbolo de plegar es un triángulo sólido en `primario-linea`, justo detrás del título (▸ plegado, ▾ abierto), y el título pasa al color del proyecto al pasar el ratón o con el foco, como el de las secciones (decisión 481). Los títulos dentro de tarjetas, recuadros o HTML propio no se pliegan.
- `anclas` (`con-tildes`, por defecto, o `sin-tildes`): con `sin-tildes`, el id de una sección o subsección sin `{#id}` se calcula como en la maqueta antigua de la visión (sin el número del principio, sin tildes, repetidos con `-1`, `-2`…), para que los enlaces a ella sigan valiendo al migrarla.

Su generador es un envoltorio de pocas líneas que llama a `documento_a_html.py` con `--perfil`; el del fundacional sirve de modelo.

### Crear un tipo nuevo

1. Una skill con su `SKILL.md`: para quién es, sus secciones, su tono, cómo se crea y qué recursos usa y por qué.
2. Su `perfil.json` y su envoltorio en `scripts/`.
3. Lo que necesite y sirva a otros tipos se añade a este catálogo, no a su skill. Lo que solo le sirve a él va en su `css` o `js`.
4. Una prueba en `plugins/sf/tests/` y un ejemplo generado.

## Catálogo de recursos

La sintaxis es la del `.md` que lee `documento_a_html.py` (Markdown con `attr_list`, `def_list`, `md_in_html`, tablas y bloques de código con ```` ``` ````). Cada recurso dice para qué sirve; «Cuándo usar cada recurso», más abajo, dice cuándo conviene.

### Cabecera de datos

Entre dos líneas `---`, al principio; todo es opcional:

- `antetitulo`: línea pequeña sobre el título. Con ella, el nombre es el titular y el lema va debajo; sin ella, el lema es el titular.
- `lema`: `//` fuerza el salto de línea; sin él, cada frase va en su línea.
- `subtitulo`, `pie`.
- `version`: el estado del documento, breve («29-11-2026 · sf 2.0.1» o «Versión 1.0 · 22/10/2026»); sale pequeño y tenue arriba a la derecha de la portada, sin ocupar líneas, enlazado a la sección «Historial» si la hay (o a la clave `historial`), y en el pie (decisión 486). Nunca un párrafo «Estado: …» en la portada: el generador avisa.
- `estado`: va al pie.
- `tarea` y `tarea-tipo` (opcionales): el número de la tarea sale en la portada como «Tarea 594»; con `tarea-tipo` (`deliberar`, `investigar`, `diseñar`, `especificar`, `implementar`, `corregir` o `documentar`, los de la cola), como «Tarea 594 · Documentar». Un tipo que no es uno de esos avisa y no sale; sin el campo, solo el número. El generador no lee la cola: el tipo se escribe en la cabecera.
- `tipo`: el tipo de documento; por defecto, el del perfil.
- `portada`: `oscura` para la portada sobre el color oscuro del tema; `compacta` para una cabecera breve, sin antetítulo ni tipo, con la raya pegada al título. **Es aspecto**, y el aspecto lo fija el estilo del proyecto (`portada.forma`, decisión 318): el generador avisa; sin `estilo.json` vale como siempre y con él se ignora. `scripts/convertir_cabecera.py` la quita al migrar el documento.
- `destino` y `herramientas`: ver «Herramientas y opciones de lectura». Sin ellos, el generador se detiene con las opciones.
- `menu` (si falta, el del estilo, `lectura.menu`): por defecto, el menú fijo lleva solo los botones («Buscar» en pantallas estrechas, «Plegar todo» e «Imprimir / PDF»). Con las herramientas del kit, «Plegar todo» e «Imprimir» van siempre como iconos en la barra de «Guardar» (imprimir no sale por debajo de 860 px); con la columna, el menú sin enlaces se oculta. `secciones` añade los enlaces a las secciones; `no` quita el menú.

```markdown
---
antetitulo: Proyecto · Documento fundacional · Octubre 2026
lema: Primera línea del lema, // segunda línea.
subtitulo: Qué es, en una línea.
version: Versión 1.0 · 22/10/2026
estado: Foco inicial · Documento de proyecto
portada: oscura
destino: proyecto
herramientas: recomendadas
pie: Texto del pie: qué distingue el documento y quién decide.
---
# Nombre del producto

> **Alcance**
> Aviso que se aplica a todo el documento (opcional).

## Etiqueta | Título | Menú {#id}

Primer párrafo: la entradilla, más grande.
```

### Portada, avisos y secciones

- **Portada sobria:** marca (logo y antetítulo), titular y lema; nada más, para que la cabecera sea baja. La versión y el estado van al pie.
- **Tres líneas como mucho** (norma para todo documento, decisión 482): la portada lleva como mucho tres líneas de texto bajo el título; si hace falta decir más antes de empezar, va en un recuadro introductorio (`> **Etiqueta**` entre el `# Nombre` y la primera `##`), no en la portada. El generador avisa de una entradilla de portada larga (más de un párrafo o de 60 palabras) y `comprobar_documento.py` da error si pasa de tres líneas en escritorio (en móvil, aviso).
- **Avisos de alcance global:** las citas `>` entre el `# Nombre` y la primera `##` van al principio, fuera de toda sección, como recuadro.
- **Relato antes de la primera sección:** un `.lector`, una `.libro`, una `.escena` o un `.caso` entre el `# Nombre` y la primera `##` (el prólogo de una novela) no es portada: va al principio del cuerpo, tras los avisos, y la portada se queda en una página del A4. El resto del texto de ese tramo sigue en la portada.
- **Secciones:** `## Etiqueta | Título | Menú {#id}`. La etiqueta sale como «01 / ETIQUETA» y el título es el `h2`; una sección sin etiqueta (`## Título`) sale con su número y su título, sin antetítulo repetido (306). El estilo puede cambiar la forma (`secciones.cabecera`). El texto de menú solo se usa con `menu: secciones`. El `{#id}` sirve para enlazar la sección. Cada sección es plegable (`assets/plegado.js`): por defecto solo la primera está abierta al cargar (`secciones.plegado`), un enlace interno abre la de destino y al imprimir se abre todo.
- **Bloques de código:** el código va entre dos líneas ```` ```lenguaje ```` y ```` ``` ````, siempre en su línea y separado del párrafo por una línea en blanco (también dentro de tarjetas y columnas). Sale en una caja (`<div class="codigo">`, `scripts/resaltar_codigo.py`) de fondo suave y con las esquinas del estilo (`pagina.esquinas`), con la sangría y los saltos tal cual, y una barra con el nombre del lenguaje y el botón **Copiar** (`assets/codigo.js`, solo si el documento tiene código; copia el texto sin el coloreado). La barra pliega y despliega su bloque, cada uno por separado (un botón con `aria-expanded`, con teclado): desplegado al cargar, plegado deja la barra con el número de líneas, y al imprimir siempre desplegado. Un bloque sin lenguaje recibe una barra mínima con el rótulo «Código» para plegarse igual, que no se imprime. Por dentro, cada ámbito de dos líneas o más se pliega por separado, como en un editor: una flecha en el margen de la línea que lo abre (botón con `aria-expanded`), y plegado se ve esa línea con «…» y la de cierre. Los ámbitos van por llaves y corchetes en JSON y los lenguajes de llaves (JavaScript y TypeScript, CSS, PowerShell, Rust, C, Java, Go…, y un lenguaje sin coloreado que las tenga), sin contar las de las cadenas y los comentarios; por sangría en Python, YAML, Bash y el bloque sin lenguaje (`scripts/resaltar_codigo.py`, `ambitos`). «Copiar» copia siempre el código entero; al imprimir y sin JavaScript, todo desplegado y sin flechas. Lleva la sintaxis coloreada sin dependencias: `json`, `bash` (también `sh`, `shell`, `console`, `powershell`, `ps1`), `python` (`py`), `javascript` (`js`, `ts`, `typescript`, `jsx`, `tsx`), `css` (`scss`), `html` (`xml`, `svg`), `sql` y `yaml` (`yml`). Un lenguaje que no está en la lista se ve con su nombre y sin colorear; sin lenguaje, o con `text`, sin nombre de lenguaje (se colorea como JSON si lo es). Una línea larga se desplaza dentro de la caja en el móvil, sin ensanchar la página; al imprimir, se parte en la hoja y los botones no salen. Los colores (`--sx-…`) tienen su versión aclarada en oscuro (350). La forma de la caja la fija el estilo, `pagina.codigo`: `bloque` (fondo suave y esquinas) o `linea` (entre dos líneas); la letra, `letra.codigo`. **Cuándo:** para lo que el lector copia o lee como código (órdenes, archivos de configuración, fragmentos, árboles de carpetas); un nombre de archivo o una orden corta dentro de la frase va entre comillas invertidas simples, y un bloque largo que no sostiene el argumento va en un `####` plegado o a un anexo.

### Párrafos

- El primer párrafo de una sección es la **entradilla**. `{: .texto}` debajo lo deja como texto normal.
- `{: .nota}` letra pequeña.
- `{: .lectura}` párrafo con un filete encima.
- `{: .formula}` fórmula en bloque.
- `{: .etiqueta-tarjeta}` etiqueta pequeña que sube encima del título de su tarjeta.
- `**9.343 €** 43 unidades` y `{: .metrica}` debajo: cifra grande con su pie; varias seguidas salen en fila, repartidas en el ancho (en el móvil, de a dos o una por fila; al imprimir, en fila).

### Recuadros

- `> **Etiqueta**` y el texto en la línea siguiente: recuadro con etiqueta.
- `> **Frase en negrita.** texto` en la misma línea: recuadro sin etiqueta. Se evita, porque el párrafo arranca en negrita: mejor con etiqueta.
- `> [!aviso]` en la primera línea: aviso, en el color de acento.
- `> [!decision]` en la primera línea: decisión, sobre fondo oscuro.
- `> texto` sin negrita: cita destacada.

### Campos

`Campo` y, debajo, `:   texto` (lista de definición) dan los campos de una tarjeta, una ficha o un apartado, con rótulo pequeño y filete. El texto empieza sin negrita.

### Bloques

Los bloques empiezan con `::: tipo` y acaban con `:::`, y se pueden anidar.

- **`::: tarjetas 3`** es una rejilla de 1, 2 o 3 columnas. Cada tarjeta empieza en un `###` (o en un `####`, si la primera lo usa).
- **Tarjetas plegables:** `::: tarjetas 3 plegables` hace cada tarjeta un `<details>` (con `tarjetas.plegado: todas`, como en la SF, lo son todas las de `::: tarjetas` sin decirlo): la cabecera con el título se ve siempre; se abren en pantallas anchas, se pliegan al cargar en el móvil y se abren al imprimir. Para tarjetas largas que en el móvil harían una columna interminable. Un bloque con dos o más tarjetas plegables (también preguntas y fichas) lleva delante el botón «Plegar las tarjetas / Desplegar las tarjetas» (`assets/plegado.js`), que no sale al imprimir ni en la copia guardada.
- **Tarjetas con color e icono:** `### Título {color=turquesa icono=codigo}` en el título de una tarjeta le da una cabecera con ese color de fondo y el icono (con `tarjetas.cabecera: sobria`, como en la SF, no hay banda de color: el color queda en el icono y en el borde de las de significado, y el mismo `.md` sale bien sin tocarlo; el color sigue sirviendo para distinguir familias o significados, no como adorno); con `{: #id}` detrás, su ancla. Colores: `turquesa`, `naranja`, `verde`, `frambuesa`, los de significado del estilo (`correcto`, `aviso`, `error`, `info`; por defecto, verde, naranja, frambuesa y turquesa) o `#rrggbb`. Iconos: `codigo`, `dialogo`, `documento`, `rama`, `carpeta`, `lupa`, `check`, `aviso`, y los propios del proyecto (ver «Identidad del proyecto»). Dentro, los campos llevan la marca del color, y un campo cuyo valor es una lista corta (`:   - uno` y `    - dos`) sale en chips.
- **`::: columnas`** son columnas separadas por una línea `|||`, por ejemplo dentro de una tarjeta.
- **Figura explicada:** `::: columnas figura` (o `::: columnas figura 40`, el ancho de la explicación, de 30 a 60 %; 45 por defecto), con la explicación, `|||` y la figura, para la figura que se explica por partes (marcas numeradas, leyenda): en pantalla ancha, la explicación a la izquierda y la figura a la derecha, en dos columnas del mismo alto; la figura nunca sale de la suya y queda centrada verticalmente en la parte visible de la lista (la columna dentro de la ventana, bajo la cabecera y el título de sección fijos; `assets/figura.js` la recoloca al desplazarse, y sin JavaScript va fija bajo el menú); por debajo de 860 px y al imprimir, apiladas, la figura primero (decisiones 491 y 520).
- **`::: fichas 2`** son tarjetas con buscador de texto y filtro por insignias (`assets/fichas.js`). Al buscar un texto, las fichas plegables que coinciden se abren.
- **`::: preguntas 2 plegables`** son preguntas con opciones, para lo que el lector tiene que decidir. Cada pregunta es una tarjeta con cabecera que empieza en su título, con sus opciones como campos (`Opción A` / `:   …`), el campo `Recomendación` y, si ya se decidió, el campo `Decisión`. En el título, entre llaves:
  - `recomendada=A`: la opción recomendada, que se destaca con un filete y la marca «Recomendada»;
  - `estado=abierta` (por defecto); `estado=por-aplicar elegida=B`, decidida pero aún sin aplicar en el documento (la elegida lleva su marca y las demás pasan a gris), o `estado=por-aplicar destino=tarea_303`, separada a otra tarea que aún no existe (el `_` se lee como espacio); `estado=decidida elegida=B` o `estado=separada destino=tarea_303`, ya aplicada. El estado sale como marca en la cabecera, sin los colores de la serie, que en el documento ya significan otra cosa;
  - `icono=…`, como en las tarjetas.

  **Solo se ven las abiertas y las por aplicar** (decisión 511): una decidida o separada ya está en el texto, en el historial de versiones y en `sf/decisiones/`, y su tarjeta no sale, ni en «Preguntas» de la barra. Queda su ancla (`#pN`), para los enlaces que la citan, y sus opciones en su sitio dejan de serlo. Al aplicar una respuesta en el texto, `por-aplicar` pasa a `decidida` (o `separada`) en la misma vuelta; en un documento sin fichas, la pregunta en su sitio o el punto pendiente ya aplicados se quitan del texto.

  El generador se detiene si la recomendada o la elegida no son una de las opciones, y avisa de una pregunta abierta sin recomendación. Con su `{: #pN}` detrás, cada pregunta se enlaza desde el resumen, las separaciones y los pasos de las tareas. Ejemplo y reglas de redacción, en `informe_deliberativa` («Las preguntas»).

  **Se contestan en la página** (decisiones 417 y 419): con alguna pregunta abierta, el generador pone el kit de respuestas (`tools/kit_documentos/respuestas.js`) y los datos del documento que lleva el mensaje (título, versión, huella del `.md` y la skill de su tipo). Cada pregunta abierta se elige con «Elegir A» o pulsando la opción, con un matiz opcional; lo elegido queda como borrador en el navegador. Abierta por `sf_proxy` (Claude la abre con la herramienta del mod `mcp__sf__abrir_pagina`, y el propietario con `/sf_abrir <ruta del .html>`), «Enviar todas» lo manda todo junto y llega al chat como mensaje del propietario («Respuestas al documento «…»»); la página pregunta cada pocos segundos y se pone al día en su sitio (acuses, avisos de Claude, las preguntas que la versión nueva ya no trae porque están decididas y aplicadas) y ofrece la versión nueva sin aplicarla sola. Desde el disco se lee igual, pero no se contesta (decisión 434): las fichas no llevan controles y la barra dice «Para contestar, ábrela desde Claude». Conectada, «Copiar las respuestas» deja el mismo texto para pegarlo en el chat. Nada de esto sale al imprimir ni en la copia guardada. La última línea del mensaje es lo que Claude ha de hacer: con la skill del tipo, «Regístralas en el documento…»; o lo que diga `al-responder:` en la cabecera.

  **Se elige en su sitio** (decisión 480): cada pregunta va junto a lo que pregunta, y cada opción se puede elegir en su propio ejemplo. Un bloque es una opción de una pregunta con `{: data-pregunta="p7" data-opcion="A"}` en su título `###` o `####`, con `pregunta=p7 opcion=A` entre las llaves de una tarjeta (`::: tarjetas`), o con esos atributos en un `<div>` (una vista). Lleva «Elegir esta» en su cabecera (o al pie), queda marcado al elegirlo, el matiz va junto a él, y lo elegido es lo mismo que en la ficha de la pregunta con ese id, si la hay (su título y su recomendación). Sin ficha, la pregunta sale igual en «Preguntas», con el nombre de `data-titulo` (`titulo=Qué_color` en una tarjeta) o el de su sección. «Preguntas» de la barra las reúne todas, en el orden del documento, con su estado y el salto a cada una.

  **Lo pendiente también se contesta.** Una sección cuya etiqueta o título empieza por «Pendiente», «Pendientes», «Por decidir» o «Lo que queda por decidir», y que no lleva `::: preguntas`, es de pendientes: cada punto suyo (cada `###` o, sin `###`, cada elemento de sus listas) sale en «Preguntas» de la barra y se contesta con texto libre («Contestar» junto al punto), en el mismo mensaje que las demás. Un punto que trae opciones se escribe como pregunta, con `::: preguntas`.
- **Página de decisión.** Cuando el propietario tiene que elegir algo que se entiende mejor viéndolo (tres colores, dos maquetas, unos textos), Claude prepara una página suelta desde `assets/decision/plantilla.md` y la genera con `scripts/decision_to_html.py`: una o varias preguntas `::: preguntas` con sus opciones, y en cada opción, si ayuda, una muestra de color (`<span class="muestra" style="--muestra:#1f7a7a"></span>`) o una vista de lo que propone (`<div class="vista">…</div>`). `al-responder:` dice qué hará Claude con lo elegido; con «Tarea N» en `estado:`, el mensaje la cita. Su perfil trae `destino: proyecto` y las herramientas recomendadas, sin escribirlos; toda página que se contesta lleva la barra con «Preguntas», también con `herramientas: ninguna` (entonces, solo esa; decisión 483). Se contesta igual que un informe: Claude la abre con `mcp__sf__abrir_pagina` (o el propietario, con `/sf_abrir <ruta del .html>`) y el propietario pulsa «Enviar a Claude»; desde el disco solo se lee.
- **`::: fuentes`** es la lista de fuentes: un párrafo por fuente con `{: #src-E1}` debajo.
- **`::: infografia infografias/equipo.html alto=640`** incrusta una infografía técnica (skill `infografia_tecnica`) en un marco a lo ancho de la columna; dentro del bloque va solo su pie, en Markdown, y detrás sale «Abrir aparte ↗». La ruta es relativa al documento; `alto`, de 360 a 1200 px (640; en pantallas bajas, como mucho el 85 % del alto). **Al imprimir en A4**, en lugar del marco sale su imagen fija (`<infografia>.png` junto a ella, de `imagen_fija.py` de esa skill) con el pie y la dirección de la página; si no la hay, el generador avisa y solo sale el pie. La infografía toma el mismo estilo del proyecto que el documento (decisión 315), y la admite cualquier tipo de documento (330).

### Enlaces

- `[[E1]](#src-E1 "Fuente, año"){: .ref}` es una referencia a una fuente.
- `[S2](#S2){: .insignia}` es una insignia: un código que lleva a su definición. El filtro de las fichas las usa: sin más, con su código y el título de su destino. Con `data-filtro`, la insignia da su propia etiqueta para el filtro, o varias separadas por `;` cuando lleva a más de un sitio: `[S2](#S2){: .insignia data-filtro="Conservación; Transporte"}` (la ficha sale al filtrar por cualquiera de ellas).
- `{: .salto}` es un enlace pequeño a otra parte.

Los títulos aceptan `{: #id}` (`### S2 · Conservación domiciliaria {: #S2}`).

### Esquemas

**El esquema lo hace quien entiende lo que dibuja**: decide qué destacar y qué omitir, y avisa o propone otra representación si el encargo no transmite la idea. Fija el objetivo (qué tiene que entender o decidir quien lo mira, en qué punto del documento) y lo transmitido va alineado con él.

Un SVG en el propio `.md`, dentro de `<figure class="vertical">` y con un `<figcaption>` breve en cursiva que diga qué hay que ver. Norma de la SF para todo documento, tenga el proyecto metodología o no: todo esquema es SVG inline, nunca ASCII ni mermaid. La guía común es `../metodologia/references/diagramas-svg.md`, que viaja en el plugin con la skill `metodologia` y se lee aunque el proyecto no la use: cuándo dibujar, forma vertical de 560 de ancho, estilo ligero, color con significado, accesibilidad y revisión. En el generador común:

**Antes de dibujar, el concepto y los puntos clave**: entender lo que se representa (qué es, para qué sirve, cómo funciona y qué relación hay entre sus partes), contrastándolo con el código, los documentos o la práctica, y poder explicarlo en dos o tres frases llanas, resolviendo o preguntando los huecos; después, la lista de lo que el esquema debe transmitir (pocos, una frase cada uno, comprobados en la fuente), con sus módulos clave (las piezas que deben aparecer) y sus interconexiones clave (qué se conecta con qué y qué pasa por cada conexión), sacados de cómo funciona de verdad lo que se dibuja (el código, los documentos o lo que Claude hace en la práctica) y no de suposiciones, y preguntando el dato que no se pueda verificar; si es para el propietario o cambia su planteamiento, se le enseña con la idea del dibujo antes de dibujar; al terminar, se comprueba el esquema contra la lista, punto por punto, diciendo dónde se ve cada uno, con todos los módulos y conexiones y ninguno de más sin motivo, y que transmite el concepto y sirve al objetivo, no solo las piezas (más en `diagramas`).

- títulos de 18 y detalle de 15 como mínimo;
- colores y letra del tema con `style`: `fill:var(--primario)`, `var(--oscuro)`, `var(--texto-suave)`, `var(--linea)`, `var(--fondo)`, y `style="font-family:var(--fuente-texto)"` en el `<svg>`. Sin fondo propio: en modo oscuro toma los colores oscuros de los roles (el blanco, `#fff` o `white`, pasa a `var(--superficie)`);
- lo que existe, con trazo continuo y el primario; lo previsto o futuro, con trazo discontinuo y gris;
- `role="img"` y `aria-label` (o `<title>`) con lo que dice el esquema;
- **nada que no esté también en el texto**: el buscador de las herramientas encuentra los rótulos de un SVG, pero no lo que solo dice una forma o un color. El esquema muestra lo que el texto ya dice.

Dentro de un bloque HTML del `.md` no se dejan líneas en blanco: el conversor de Markdown lo cortaría.

### Diagramas

**Varios diagramas pequeños del mismo asunto** van lado a lado en `::: columnas`, de altura parecida, cada uno con su título (`####`) y una frase encima y la figura debajo; en el móvil se apilan. Sin notas al pie que repitan lo que ya dice el dibujo.

Un diagrama de la skill `diagramas` se escribe como datos en su `.diagrama` y el `.md` lo nombra en una línea sola, con la forma de una imagen («El diagrama es un recurso del catálogo y el generador único llama al motor de la skill de diagramas», 314):

```markdown
![](diagramas/flujo.diagrama)
```

En cada generación, `documento_a_html.py` lo dibuja con el motor de la skill (`generar_diagrama.py --fragmento --tema ""`) y pone la figura en su sitio: si cambian los datos o el motor, el documento sale al día sin tocar el `.md`. La figura toma el estilo del documento («Los diagramas toman el estilo del documento», 307); su id es el nombre del archivo, y su título, descripción y pie salen de los datos (el texto entre corchetes no se usa). La ruta es relativa a la carpeta del `.md`; entre `<…>` admite espacios. Si falta el archivo o el motor da un error, el generador se detiene con la línea. Si una figura no se puede dibujar, el generador lo dice, con cuál y por qué, y no toca el documento de antes; sin navegador, genera y avisa de que quedan sin comprobar. Dentro de un bloque de código, la línea se deja como está. Cómo diseñar el diagrama (tipo, presupuesto, foco, fichas) y su formato de datos están en la skill `diagramas`; un fragmento pegado a mano se cambia por su referencia.

### Lector de libros

Para contar una historia como un libro (la opción novela de los documentos de visión, o cualquier documento que lo pida). El generador lo añade solo cuando el documento lleva `class="libro"` o `class="lector"`: estilo en `assets/lector.css` y script en `assets/lector.js`.

```html
<div class="lector" data-titulo="El verano de Marc · prólogo" data-al-abrir="historia" data-marca="/SF"
     data-invitacion="Pulsa el logo… para vivir, con…, qué cambia cuando…"
     style="--lector-marca:#25283a;--lector-marca-claro:#f5c400;--lector-marca-marco:#f5c400;--lector-marca-marco-claro:#f2f2f0">
<div class="libro">
<p class="libro-capitulo">Prólogo</p>
<p class="libro-titulo">Tres días para el jueves</p>
<p>Primer párrafo, con capitular…</p>
<p class="libro-ornamento"></p>
<p>…</p>
</div>
</div>
```

- **`.libro`**: una página de ebook: columna estrecha, letra serif de lectura, encabezado de capítulo (`.libro-capitulo`), título (`.libro-titulo`), capitular en el primer párrafo, sangría y separador (`.libro-ornamento`). Sola, se ve como una página en el documento.
- **`.lector`**: la página dentro de un lector electrónico que pagina (botones ‹ ›, zonas de toque, deslizar, flechas del teclado y «Página 1 de N»). **Conserva siempre el aspecto de ebook**: en móvil, a pantalla completa; en tableta y escritorio, el aparato de 6-7" a escala, con su marco, la pantalla de tinta en 3:4, centrado y con un fondo sobrio. Sin JS o al imprimir, el texto se ve seguido.
- **Tinta electrónica**: papel gris cálido y mate, tinta negra con algo de grano, sin sombras, degradados ni colores; en el modo oscuro de «Lectura» no se invierte. Al pasar página, un destello oscuro breve encima de la página nueva, que se pinta ya; sin él con movimiento reducido. **El paso es inmediato siempre**: nada de filtros ni sombras de texto que obliguen a repintar la página, y los efectos con Web Animations, sin forzar el diseño. Un ajuste en el marco (▣ / ❏) cambia el paso a **hoja de papel**, que gira desde el lomo; la elección se recuerda en el navegador.
- **La historia completa**: con un `.lector` y al menos dos partes narrativas (`.libro`, `.caso` y `.escena`, salvo las que estén dentro de `data-historia="no"`), aparece «Leer la historia completa». Abre un lector a pantalla completa con todas ellas seguidas, por capítulos, con su índice y la página de cada uno; se cierra con Esc o con ×, y al terminar, con «Ver el documento». Sale del mismo texto: nada se duplica en el `.md`.
- **`data-titulo`**: el rótulo del marco.
- **`data-marca`** (y, si se quiere, sus colores en `style`): la marca del proyecto en el marco y en la pantalla de entrada, como el logo de un aparato, en los colores del logo del proyecto (decisión 255). Lo que va antes de la primera letra o cifra (la barra de «/SF») sale en la variable `-claro` y el resto, en la otra. Sobre el papel de la pantalla de entrada, los del logo para fondo claro: `--lector-marca` y `--lector-marca-claro`; en el marco oscuro, los del logo para fondo oscuro (`identidad.logo-oscuro` del estilo): `--lector-marca-marco` y `--lector-marca-marco-claro`. Sin estos, el marco toma los del papel, que con un logo de letras oscuras no se leen. Con el estilo Áureo de la SF, los del ejemplo.
- **`data-al-abrir="historia"`**: el documento se abre en la historia completa, a pantalla completa y sin nada encima.
- **Pantalla de entrada** (con `data-al-abrir` y `data-marca`), como el encendido del lector. **Anuncia el tema del documento, no la marca**: arriba, el tema y su subtítulo (`data-tema` y `data-subtitulo`; por defecto, el título del documento partido por sus dos puntos); en medio, el logo en sus colores con un **latido** (un halo suave que respira lento, unos 2 s, siempre visible y que es también su señal de foco; fijo con movimiento reducido); debajo, la invitación (`data-invitacion`); y abajo, en letra pequeña, el **aviso de ficción** (`data-aviso`; por defecto, «Historia de ficción: personajes y escenas son imaginados.»; vacío, sin aviso). Pulsar el logo, o Intro o espacio sobre él, lleva a la página 1.

### Recursos narrativos y de la visión

Vienen de la maqueta de la visión y valen en cualquier documento («Todos los recursos de la visión pasan al catálogo común», 308); su estilo (`assets/narrativa.css`) solo entra si el documento los usa. Son HTML en el `.md`, sin líneas en blanco dentro: la **escena** (`.escena` con `.escena-etiqueta`, `.escena-contexto`, `.turno` y `.ponente`, `.turno sistema` y `.escena-pie`), el **caso conductor** (`.caso` con `.caso-etiqueta`) y el **expediente** (`p.expediente`), el **aviso de ficción** (`.aviso-ficcion`), la **ficha de datos** (`div.ficha` con `<dl>`, `dt.acordado` y `dt.evidencia`), la **comparativa** de versiones (`.comparativa`), las **preguntas frecuentes** (`dl.faq`) y el **ejemplo narrado** (`.ejemplo`). La sintaxis completa y cuándo usar cada uno, en `sf:documento_vision` («Componentes de texto»). Un gráfico SVG ancho (sin `class="vertical"`) se desplaza en el móvil con su aviso.

**Colores del `.md` al tema.** En los SVG y el HTML del `.md`, un color de rol escrito con el valor del tema `teal` o del tema `morado` (por ejemplo, `#00726b` o `#7b2cbf` para el primario) pasa a la variable del estilo o del tema del documento, con el rol de su uso: como color de texto (`color`, o `fill` de un `<text>`), el primario pasa a `primario-texto`, `oscuro` a `tinta-oscura` y `texto-tenue` a `texto-suave`; como trazo (`stroke`), el primario pasa a `primario-linea`. Así se lee con un primario claro y en oscuro. Lo que no se puede deducir (letra clara sobre una caja del primario, un color fijo que no es de rol) sigue tal cual: un esquema a mano que la comprobación suspende se rehace con la skill `diagramas`. El código y los diagramas del catálogo no se tocan.

### Componentes propios del proyecto

HTML en bruto dentro del `.md` (por ejemplo, una calculadora), con su CSS y su JS en la identidad del proyecto (`identidad.json`: `"css"` y `"js"`).

## Cuándo usar cada recurso

Estas reglas valen para cualquier documento que use el catálogo. La skill de cada tipo añade las suyas.

### Desde la primera versión

**Todo documento sale ya con sus recursos en la primera versión, sin esperar a que el propietario los pida: nada monótono** (decisión 231). Un primer borrador de prosa seguida, que se maqueta después, no se entrega. Al proponer el índice se dice qué recurso lleva cada sección, y al escribir se aplican estos criterios:

- **Esquema SVG del proceso** cuando el documento cuenta un proceso, un ciclo, un recorrido, unos estados o una estructura de tres partes o más que se relacionan: al menos uno, en la sección que da la visión de conjunto (el resumen o la primera). Vale para todo documento, **con o sin metodología** en el proyecto: la guía de diagramas viaja en el plugin (ver «Esquemas»).
- **Tarjetas** para tres o más elementos paralelos con la misma estructura; **con color e icono** cuando son de familias o tipos que conviene distinguir. Los bloques de tarjetas de un documento no son todos iguales: se combinan tarjetas con color, columnas, fichas, preguntas y métricas según el contenido.
- **Plegables para el móvil:** un bloque de cuatro tarjetas o más, o con tarjetas de más de unas 80 palabras, lleva `plegables`. El detalle que no sostiene el argumento de la sección va en `####`, plegado, o a un anexo.
- **Secciones largas, partidas:** una sección de más de unas 500 palabras, o con más de tres temas, se parte en secciones propias o en apartados `###` con el detalle plegado. Ninguna sección es un bloque de prosa de más de cinco párrafos seguidos sin un recurso que la corte (esquema, tarjetas, recuadro, tabla o métrica).
- **Recuadro** para la decisión propuesta y para el aviso que no puede pasar desapercibido; **métrica** para la cifra que sostiene el argumento; **tabla** para comparar en filas.
- **Variedad:** dos secciones seguidas no repiten el mismo recurso principal, y en un documento de cuatro secciones o más se usan al menos tres recursos distintos además de la prosa.

Son mínimos para la primera versión, no un adorno: cada recurso sigue justificándose por su contenido con las reglas de abajo. Si un criterio no aplica (un documento sin proceso no lleva esquema), se omite sin forzarlo.

### Reglas de cada recurso

- **Lectura por capas.** Lo más importante primero, y cada capa siguiente profundiza: quien solo lee la primera se lleva lo esencial. El orden es de importancia, no el de cómo se llegó a las conclusiones. Cada sección abre con su conclusión y deja el detalle a las tarjetas, los `####` plegados y los anexos.
- **Cada sección abre con prosa que argumenta**, antes de cualquier tarjeta: la conclusión, los hechos que la sostienen y lo que falta por saber. Una frase de presentación («Seis experiencias permiten…») no basta. Las tarjetas vienen después y aportan el detalle que se consulta, sin repetir el argumento.
- **Tarjetas** solo cuando están justificadas: elementos paralelos, con la misma estructura y que se consultan por separado, también cuando son pocos. Una tarjeta que no es del mismo tipo que las demás de su bloque sale del bloque. Una lista de viñetas corta la lectura igual que las tarjetas y se ve peor: no se cambian tarjetas por viñetas.
- **Color en las tarjetas** solo para elementos paralelos que conviene distinguir de un vistazo (familias, tipos, perfiles, o un aviso frente a un error), no para decorar ni como recurso habitual; en un proyecto con `tarjetas.cabecera: sobria` (la SF) el color no hace banda: va en el icono y, en las de significado, en el borde. **Mismo color, mismo significado** en todo el documento, en tarjetas y en esquemas: si el turquesa es el código en una tarjeta, es el código en el esquema. Los cuatro colores con nombre son la serie validada de la guía de diagramas (`diagramas-svg.md`, «Color, iconos y letra»), con el mismo valor allí y aquí.
- **Prosa** cuando el contenido se lee seguido: los pasos de un razonamiento, una gradación, respuestas o principios de una frase. Si las partes son largas, cada una lleva su subtítulo pequeño (`####`). **El párrafo empieza con el texto**, sin una etiqueta en negrita delante.
- **Apartado normal** (`###`) en lugar de una tarjeta única que solo enmarca prosa.
- **Recuadros** para lo que no puede pasar desapercibido (avisos) y para la decisión propuesta; nunca para lemas o principios de manifiesto.
- **Límites y precauciones, en un recuadro sin título al final de cada sección.** Cada límite o precaución se cuenta en la sección de lo que trata, no en una sección «Límites» aparte, y los de cada sección se reúnen al final de esa sección en una cita `>` sin título (sin línea en negrita; con `recuadros.sin-titulo: centrado`, como en la SF, sale como recuadro en cursiva y centrado). Dentro, en viñetas (sin viñeta si solo hay una) de una frase corta y llana; una segunda frase solo si dice qué hacer. Sin prefijos como «No funciona:» o «No probado:» ni rótulos como «Qué pasa». Ejemplo: `> - Funciona con la sesión de Claude Code y la aplicación en el mismo equipo.` **Justo antes o después de unas tarjetas no va el recuadro:** ahí los avisos van en viñetas normales, sin título y sin recuadro.
- **En positivo.** Se dice cómo funciona antes que lo que no se puede: «Funciona con la sesión de Claude Code y la aplicación en el mismo equipo», no «No puedes comentar una aplicación que está en otro equipo». Lo no probado se sigue diciendo, con claridad («Probado con un repositorio de prueba; falta verlo en una sesión real»).
- **Con los términos de quien lee.** A un desarrollador, los suyos y exactos (rama, commit, worktree, frontend, API), sin metáforas ni eufemismos; a quien no lo es, en palabras llanas, como dice la guía de cada tipo de documento. Ejemplo: «el worktree tiene cambios sin commit», no «queda trabajo suelto». La frase corta y llana de los límites es corta y directa, no una que cambie el término exacto por uno vago.
- **Tablas** solo para datos que se comparan en filas.
- **Lista de viñetas** para muchos elementos cortos, de una o dos frases, que no merecen tarjeta. Con moderación.
- **Ningún recurso se repite sección tras sección**, ni van dos bloques de tarjetas seguidos: se alternan prosa, tarjetas, listas y tablas según lo que pide cada contenido.
- **Sin avisos sobre cómo leer o cómo razonar** («Cómo leer los costes»): son reglas para quien escribe y se aplican en el texto.
- **Negrita con moderación, dentro de la frase**, nunca al abrir el párrafo.
- **Alguna negrita en la prosa para lo importante** (una cifra clave, la conclusión, la condición que cambia algo), para leer en diagonal: como mucho una o dos por párrafo y no en todos («En la prosa de los documentos, alguna negrita para lo importante, sin abusar», 489).
- **Campos repetidos, como lista de definición.** Una etiqueta que no se repite se integra en la frase. En un recuadro, la etiqueta va sola en su primera línea.
- **Tipografía.** Comillas «» o “”, nunca rectas; puntos suspensivos de un solo carácter (…); espacio duro (U+00A0) entre la cifra y su unidad (35 °C, 82 %, 9.343 €) y tras «≈». Nada en mayúsculas para enfatizar: las versalitas de los rótulos las pone la hoja de estilos. Los títulos no saltan niveles y, bajo un `###`, las tarjetas empiezan en `####`.
- **Sin códigos que el lector aún no conoce.** Un código interno (S1, P3…) solo se usa después de la sección que lo define.
- **Solo la última decisión** y **sin paja**: nada sobre el propio documento ni obviedades.

## Estilo del proyecto

El aspecto de los documentos es del proyecto, no de cada documento (decisiones 305 y 316 a 323): **`docs/identidad/estilo.json`** (o `doc/identidad/`), que el generador busca subiendo carpetas desde el `.md`, junto a `identidad.json`. Guarda todos los valores ya resueltos (el tema del que se partió queda solo como `origen`), un `nombre` opcional del estilo («Áureo»), una `version` que sube con cada vuelta de afinado, su `historial` (una línea por vuelta: `version`, `fecha`, `cambio`, `motivo`) y la versión anterior en `_respaldo/`. El pie de cada documento cita la versión del estilo con que se generó («estilo v3»). Lo escribe solo `sf:fijar_estilo`, con muestras y vueltas de afinado; aquí, lo que lee el generador (`scripts/estilo_proyecto.py`). Cuando el generador avisa de que el proyecto no tiene estilo, se ofrece en una línea fijarlo con esa skill.

**Cada parámetro que falta toma su valor por defecto, que es lo que el generador hacía sin él**: sin el parámetro, nada cambia. Un grupo, un parámetro o un valor desconocidos detienen el generador y enseñan los posibles. Los once grupos:

| Grupo | Parámetros (por defecto) |
| --- | --- |
| `identidad` | `producto` (el de `identidad.json` o el título), `logo` (ruta o lista de rutas; la primera va en la portada, a 40 px de alto, SVG o imagen; por defecto, el de `identidad.json`), `logo-oscuro` (otra ruta para la portada oscura y para la clara en el modo oscuro de «Lectura»; en la destacada, con `fondo` `primario`, va el que pega con el texto de la `cabecera` en cada modo, o `placa`: el mismo sobre una placa blanca; por defecto, el mismo), `enlace` (url del proyecto, bajo el subtítulo de la portada; por defecto, ninguno) |
| `colores` | Los roles del tema (solo `primario` es obligatorio; los demás se derivan), `sobre-primario` (el texto sobre el primario: blanco o la tinta del texto, el de más contraste), `cabecera` y `sobre-cabecera` (el fondo de la portada oscura con `fondo` `primario` y su texto: el primario con un 10 % de la tinta, oscurecido hasta luminancia 0,3 como mucho; en oscuro, la página oscura con un 35 % del primario; el texto, a 4,5:1; decisión 351), `primario-linea` (las líneas, bordes y marcas de los diagramas en el color del proyecto: el primario oscurecido, o aclarado en oscuro, lo justo para 3:1 sobre la página, las tarjetas y su fondo; decisión 335, 8) y `primario-texto` (el primario usado como texto: el propio primario), para un primario claro (319); `tinta-oscura` (la tinta fuerte de rótulos e insignias sobre fondo claro: por defecto, `oscuro`) y `superficie` (el fondo de tarjetas, tablas, menú y paneles: blanco), que en oscuro cambian (349); `colores-oscuro`, `serie` (un color por sección, en ciclo; por defecto, ninguna) y `significado` (`correcto`, `aviso`, `error`, `info`, para las tarjetas) |
| `letra` | `texto`, `titulos`, `escena`, `url` (las del tema `morado`), `codigo` (la monoespaciada del navegador), `tamano` (`16`, `17` o `18` px; 17), `escala` (`editorial` o `compacta`, la de la visión; editorial) |
| `portada` | `forma` (`clara`, `oscura` o `compacta`; clara), `fondo` de la oscura (`oscuro` o `primario`, que pinta el color `cabecera`; oscuro), `linea` bajo el titular en la clara (`si` o `no`; si) |
| `secciones` | `cabecera` (`numero-etiqueta`, `numero-titulo` o `titulo`; numero-etiqueta, y sin etiqueta, número y título), `etiqueta` (`tinte`: el rótulo en el color del primario; `solida`, `linea` o `ninguna`; tinte), `opacidad` con `solida` (de 0.2 a 0.5, rótulo oscuro; de 0.75 a 1, rótulo `sobre-primario`; 1), `marcador` de plegado (`flecha`, `circulo`, `cuadrado` o `ninguno`; flecha), `plegado` al cargar (`primera`, `todas` o `ninguna`; primera) |
| `pagina` | `ancho` (de 980 a 1400 px; 1240), `esquinas` (de 0 a 16 px; las de cada pieza), `codigo` (`bloque` o `linea`; bloque), `pie` (`claro` u `oscuro`; claro), `filetes` (`si` o `no`: los filetes que separan la portada clara, el menú y el pie; si) |
| `recuadros` | `filete` (`si` o `no`: la barra izquierda de los recuadros; sin ella, el recuadro va con su fondo tintado y las esquinas de la página; si) y `sin-titulo` (`cita`: la cita `>` sin título es una frase destacada con su línea a la izquierda; `centrado`: sale como recuadro, con su fondo, en cursiva y centrada, con las viñetas de punto pegado al texto; cita) |
| `tarjetas` | `color` (`variado`: cada tarjeta con el color que le da su `{color=…}`; `unico`: todas en un color del tema, salvo las de significado —`correcto`, `aviso`, `error`, `info`—, que lo conservan; variado) y `tono` con `unico` (el rol del tema: `primario-texto`, `segundo`, `acento` u `oscuro`; tiene que llevar texto blanco a 4,5:1, si no el generador se detiene; primario-texto), `cabecera` (`color`: la cabecera de las tarjetas con `{color=…}` lleva el color de fondo; `sobria`: ninguna tarjeta lleva banda de color: la cabecera en un gris muy claro y el cuerpo en blanco con su borde fino, y el color, solo en el icono o en un punto y en el borde de las de significado; las preguntas llevan el mismo gris y conservan la marca de su estado, y las fichas se tratan como las tarjetas; color) y `plegado` (`documento`: plegables solo las de `::: tarjetas N plegables`; `todas`: toda tarjeta con título de `::: tarjetas` se pliega, abiertas en pantalla ancha, plegadas en el móvil y abiertas al imprimir; las plegadas no estiran su alto al de su fila; documento) |
| `tablas` | `cabecera` (`oscura`: fondo oscuro con texto blanco; `suave`: un gris muy claro, el mismo de las cabeceras de las tarjetas `sobria`, con el texto suave del tema y una línea fina debajo; oscura) |
| `lectura` | `destino`, `herramientas` y `menu`: el valor de partida de cada documento, que puede cambiarlo en su cabecera (318) |
| `diagramas` | Los ajustes de la herramienta «Diagramas» (`forma`, `borde`, `fondo`, `grosor`, `punta`, `esquinas`, `recorrido`… con los valores del selector) y `tema` (`documento` o uno del catálogo), y `marco` (`si` por defecto; `no`, la figura sin su borde exterior, con el mismo aire arriba y abajo): el generador los pone en cada figura y el lector los sigue cambiando |
| `aparte` | `escenario` (`derivado`, oscuro y sacado del `oscuro`; o `claro`; derivado) y `hud` (`primario`, su tono vivo aclarado hasta 7:1 sobre el escenario; `acento`; o `#rrggbb`, que necesita 4,5:1; primario) de la infografía técnica, que no pasa por el generador: los escribe en ella `infografia_tecnica/scripts/estilo_infografia.py` |

```json
{
  "version": 2,
  "origen": "colorido",
  "historial": [{"version": 1, "fecha": "2026-11-10", "cambio": "estilo de partida", "motivo": "muestra B"},
                {"version": 2, "fecha": "2026-11-12", "cambio": "secciones.etiqueta: solida, opacidad 0.4", "motivo": "títulos más visibles"}],
  "identidad": {"producto": "SoftwareFactory", "logo": ["logo.svg"]},
  "colores": {"primario": "#e0a800", "sobre-primario": "#1f2937", "primario-texto": "#7a5a00"},
  "secciones": {"etiqueta": "solida", "opacidad": 0.4},
  "lectura": {"destino": "proyecto", "herramientas": "recomendadas"}
}
```

**Contraste** (decisión 320). Antes de generar, el generador comprueba cada color de texto sobre el fondo en que la maqueta lo pone (texto, enlaces y rótulos, botones, portada oscura, recuadros, cabecera sólida, serie, significado): **se detiene si un texto baja de 4,5:1** (3:1 el texto grande) y dice cuál, dónde y cuánto da; **el borde de los campos (`borde-campo`, derivado a 3:1) o una línea por debajo de 3:1 solo avisa**; el `borde` de las cajas queda fuera del aviso, suave a propósito (decisión 335, 9). `texto-tenue` es de líneas y zonas (diagramas), no de texto.

**Sin `estilo.json`** (decisión 323), el generador sale del paso con los valores por defecto de un tema: el de `--tema` (para muestras y pruebas) o el del catálogo más cercano al color de sesión del proyecto (`.sf/proyecto.json`); si no, `morado`. Avisa una vez, con que se fije con `fijar_estilo`, con lo que el tema tendrá que mejorar de contraste, y no se detiene. La cabecera del `.md` sigue valiendo para `portada` hasta que el proyecto tenga estilo.

**El aspecto no va en el `.md`** (decisión 318): `portada`, `tema` o `logo` en la cabecera dan un aviso, y al migrar un documento `python scripts/convertir_cabecera.py <doc>.md` los quita y pasa los comentarios de opciones de la visión (`<!-- destino: … -->`) a la cabecera `---`; con `--comprobar`, solo dice qué cambiaría. La lectura (`destino`, `herramientas`, `menu`) sigue en cada documento.

## Temas e identidad

### Identidad del proyecto

Cada proyecto guarda su identidad en `doc/identidad/` o `docs/identidad/`, con un `identidad.json` (y su `estilo.json`, ver «Estilo del proyecto») que el generador busca subiendo carpetas desde el `.md`. Las rutas son relativas a esa carpeta. Claves:

- `tema`: ya no se usa. El aspecto solo se ajusta en `estilo.json`; si un `identidad.json` aún lo trae, el generador avisa y no lo aplica.
- `logo`: imagen de la cabecera.
- `producto`: nombre del producto, para la cabecera y el pie.
- `tipo`: tipo de documento por defecto, para el pie.
- `css` y `js`: hojas y scripts (o listas) de los componentes propios del proyecto. Pueden usar las variables del tema.
- `reglas`: archivo Markdown con las reglas de redacción del dominio y la explicación de sus componentes. No lo usa el generador: lo lee quien redacta.
- `destino` y `herramientas`: los de todos los documentos del proyecto.
- `iconos`: iconos propios para las tarjetas y las preguntas (`{icono=…}`), que se suman a los de la skill: nombre → trazos SVG de una caja de 24 × 24 (`"<path d='…'/>"`) o ruta a un `.svg` de la carpeta, del que se toma lo de dentro del `<svg>`. Se dibujan con trazo de 2 en el color de la cabecera, como los de la skill.

```json
{"logo": "emblema.png", "producto": "Producto · Organización", "css": "componentes.css", "reglas": "reglas-vision.md",
 "iconos": {"cohete": "<path d='M12 2l4 8H8z'/>", "planta": "iconos/planta.svg"}}
```

### Temas, logo y CSS del proyecto

El código común está en `scripts/tema_identidad.py`: temas, identidad, herramientas, procedencia del pie y enlaces externos. Las referencias a la hoja de estilos (`estilo_base.css`, `.bloque-…`) son de la maqueta de la visión; en el generador común, las mismas variables del tema.

- **Temas visuales** (`assets/temas/<nombre>.json`). Los temas tienen nombres genéricos, por su color o su carácter (`morado`, `rojo`, `teal`, `colorido`, `pool`, `tinta`), no por la organización que los inspiró, para reutilizarlos en cualquier proyecto. Un tema define `nombre`, `descripcion`, `colores` y, si se quiere, `tipografias` (`texto`, `titulos`, `escena` y la `url` de Google Fonts, vacía si el tema usa las fuentes del sistema; por defecto, las del tema `morado`). Cada color es un rol que la hoja de estilos usa como variable CSS: `primario`, `oscuro`, `primario-vivo`, `fondo`, `borde`, `linea`, `fondo-medio`, `fondo-suave`, `tenue`, `pagina`, `texto`, `texto-suave`, `texto-tenue`, `acento`, `acento-fondo` y `acento-borde`; las tipografías, `--fuente-texto`, `--fuente-titulos` y `--fuente-escena`. Solo `primario` es obligatorio: los demás se derivan mezclándolo con blanco o negro (`DERIVADOS` en `scripts/tema_identidad.py`), y `texto` y `acento` toman por defecto los del tema `morado`. Para imitar una identidad con exactitud, se dan todos los roles.
  - **`colores-oscuro`** (opcional): los mismos roles para el modo oscuro, cada uno con su `#rrggbb`. Lo que el tema no da se deriva de la paleta clara con reglas fijas (decisión 348): página y fondos de la tinta del texto mezclada con negro, textos claros, y primario, acento y segundo aclarados lo justo para 4,5:1 sobre la página oscura, las superficies y su propio fondo tintado; `sobre-primario` sale del primario oscuro, como en claro. `oscuro` sigue siendo una superficie oscura (portada, decisiones, cabeceras de tabla, con texto blanco) y `tinta-oscura`, la tinta fuerte, pasa a clara (349). El generador escribe la paleta bajo `:root[data-theme="dark"]`, solo en pantalla: el modo oscuro de «Lectura» de los documentos pone ese atributo y la aplica, sin invertir la página (347), y la usan también los diagramas y los artifacts. Al imprimir, la clara.
  - **`serie`** (opcional): una lista de colores (`#rrggbb`). Cada bloque (H2) toma uno, en ciclo, con sus fondos y bordes derivados, y sus gráficos lo siguen. Los colores de una serie deben tener contraste suficiente sobre blanco (4,5:1 o más), porque se usan también como color de texto. **Para crear una serie**, seguir la skill `oklch-skill:oklch-skill`, dependencia de `sf` (todos los colores con la misma luminosidad OKLCH y el mismo porcentaje de su croma máximo), comprobar el contraste de cada color sobre blanco y sobre el fondo de su bloque, y pasar el orden por el validador de paletas de la skill `dataviz` (`validate_palette.js "<hex,…>" --mode light`) hasta que no dé fallos, añadiendo al final el primer color, porque la serie vuelve a empezar. `dataviz` es un **requisito del entorno**: no es un plugin, no viaja con la SF ni se instala con ella. Si no está en la sesión, decírselo al autor, comprobar el contraste de cada color con un cálculo propio y, entre colores vecinos (también del último al primero), que se distinguen con visión normal y con daltonismo rojo-verde, y anotar que la serie no pasó el validador. Con la misma luminosidad, rojos, naranjas, verdes y rosas solo se distinguen en el eje rojo-verde: para quien tiene daltonismo rojo-verde se separan intercalando colores fríos (azules, turquesas). Preguntar al autor si hay colores que no quiere.
  - **`estilo`** (opcional) cambia el aspecto: `cabecera` (`blanca`, `primario` u `oscuro`: franja de color con texto blanco), `etiqueta` del bloque (`tinte`, `solida` con texto blanco, o `linea` lateral), `marcador` (`circulo`, `cuadrado` o `ninguno`), `esquinas` (radio en píxeles; queda también en la variable `--esquinas` para el CSS del proyecto) y, con etiqueta `solida`, `opacidad`: de 0.75 a 1, título blanco (por debajo de 1, grande y en negrita, para el que WCAG pide 3:1); de 0.2 a 0.5, título en el color oscuro del bloque (4,5:1 o más). Entre 0.5 y 0.75 no se lee bien ninguno de los dos y el script lo rechaza. Con opacidad menor que 1, los botones van sobre blanco. Sin `estilo`, el aspecto es el del tema `morado`.
  - **Cada tema debe distinguirse de los demás a primera vista**, no solo por el color: combinar tipografías y opciones de `estilo` distintas. Los colores neutros (blancos, grises, avisos) son fijos.
- **Temas disponibles:**
  - **`morado`** (por defecto), moderno y sereno: cabecera blanca, etiquetas suaves con marcador circular, esquinas redondeadas; morado `#7B2CBF` con acento ámbar `#B45309`; DM Sans, Space Grotesk y Source Serif 4.
  - **`rojo`**, institucional: cabecera en franja oscura, bloques con línea lateral y marcador cuadrado, esquinas casi rectas, títulos con serifa (Source Serif 4) y texto en Source Sans 3; rojo `#C62A1F` (oscurecido para buen contraste), negro casi puro `#1D1D1B` como oscuro y texto, fondos rosados muy claros (`#FDF1EF`) y acento ámbar.
  - **`colorido`**, desenfadado: etiquetas de bloque en color al 40 % de opacidad con título grande en el color oscuro del bloque, sin marcador, esquinas muy redondeadas; seis colores sin morados y con la misma luminosidad (azul, naranja, turquesa, rojo, azul cielo, verde), uno por bloque y en ciclo, también en sus gráficos. Alterna fríos y cálidos para que se distingan con daltonismo; fondos generales en gris neutro, acento frambuesa `#BE185D`, títulos en Outfit.
  - **`pool`**, técnico y limpio: cabecera en franja azul marino, etiquetas suaves con marcador cuadrado, esquinas de 12 px; verde azulado `#08786F` y azul marino `#112F40`, con menta `#E3F2EC`, papel `#F3F6F5` y acento dorado `#B36E1D`; fuentes del sistema, sin descargas. Trae serie de seis colores para gráficas.
  - **`tinta`**, editorial, la paleta de diagram-design: cabecera blanca, bloques con línea lateral sin marcador, esquinas de 6; papel claro `#fbfbfa`, tinta azul noche `#25283a` y un solo acento óxido `#b8431c` (primario y acento a la vez); Geist e Instrument Serif. Trae `colores-oscuro` (papel `#1b1d2c`, tinta `#f2f2f0`, óxido `#f08a59`). Es el tema de referencia de la skill `diagramas`.
  - **`teal`**, sobrio: cabecera en franja de color, etiquetas suaves sin marcador, esquinas medianas; verde azulado `#00726B` con acento violeta `#6D28D9` y tipografía Assistant.
- **Logo e identidad de cada proyecto.** El logo no viaja con la skill: vive en la carpeta de identidad del proyecto (ver «Identidad del proyecto»). Si el proyecto no tiene identidad, se crea al definirla: `identidad.json`, el logo si lo hay y, si hace falta, el CSS y las reglas. Cuando el documento se dirige a una organización concreta, **primero se pregunta al autor**, en una sola pregunta con opciones: si quiere imitar la identidad de la organización o usar un tema genérico, de qué tema parte (con su aspecto en una línea), si hay colores que no quiere y si se usa el logo de la organización. Con su respuesta, se investiga su identidad en su web: se descarga el logo al proyecto, se extraen sus colores del propio logo o de la hoja de estilos y se elige el tema genérico que mejor encaje o se crea uno nuevo (el primario oscurecido si hace falta para que el texto tenga contraste). Un tema nuevo va a `assets/temas/<color>.json` si sirve a cualquier proyecto, o a la carpeta de identidad si es propio. Si el logo publicado lleva elementos temporales (un lazo de luto, sellos de programas), se usa solo el emblema. Conviene dejar en la carpeta un `identidad.md` breve con el origen del logo y la orden para generar.
- **CSS del proyecto.** Se añade al final, después del tema, así que puede ajustar cualquier cosa. Debe usar las variables del tema (`var(--primario)`, `var(--fuente-titulos)`, `var(--esquinas, 4px)`…) para seguir funcionando si el proyecto cambia de tema.

## Herramientas y opciones de lectura

La ergonomía de lectura de los documentos es una ventaja que no se pierde y que suma en cada proyecto. No todo sirve en todos los documentos, así que **cada opción del catálogo es opcional: si el autor no la ha especificado, se le pregunta**, al crear o revisar el documento, con una recomendación para ese documento, y se anota su elección. No se activa ni se descarta nada en silencio.

Todo vive en la biblioteca de la SF `tools/kit_documentos/` (`herramientas.js`, `lectura.js`, `edicion.js`, `herramientas.css`, `extraer_notas.py`, `actualizar_copia.py`), junto a `skills/`, dentro del plugin `sf` (`plugins/sf/tools/kit_documentos/` en el repositorio de la SF). El catálogo, con sus valores iniciales, está en `HERRAMIENTAS` de `scripts/tema_identidad.py`. Lo comparten todos los documentos de la SF. Lo que se cree en un proyecto y sirva a otros se trae a la biblioteca.

**Primero se pregunta para quién es el artefacto** (`destino:`), porque cambia los valores iniciales:

- **`proyecto`**: el `.md` es el original y el `.html` se regenera desde él. Lo que el lector cambie se recoge y se lleva al `.md` con `extraer_notas.py`.
- **`usuario`**: el `.html` es el entregable que el usuario se queda y trabaja, y puede tener poca relación con el `.md` del que salió. Aquí tienen sentido la edición del párrafo en su sitio, convertir una nota en párrafo y guardar sobre el mismo archivo.

**Cómo se anota.** En los documentos del generador común (fundacional, informes…), `destino:` y `herramientas:` en la cabecera del `.md`; en la visión, comentarios al principio del `.md` (`<!-- destino: usuario -->`, `<!-- herramientas: … -->`); para todo el proyecto, `"destino"` y `"herramientas"` en `identidad.json`. También con `--destino` y `--herramientas` al generar, que mandan sobre el resto. `herramientas:` admite `recomendadas` (las del destino), la lista completa, `todas`, `ninguna` o cambios sobre los valores del destino (`+acordeon -tablas`, `todas -edicion`). **Si falta el destino o las herramientas, el generador se detiene** y enseña las opciones y el catálogo, con la recomendación para cada destino: no elige por el autor. Se le pregunta y se anota.

**Opciones y valores iniciales** (proyecto / usuario; «el lector lo ajusta» = aparece en «Lectura» con el valor del autor como punto de partida, y se recuerda en su navegador):

- `buscador` (sí / sí): buscar en el documento.
- `notas` (sí / sí): notas personales. La barra (engranaje, chincheta, plegar todo, imprimir y «Guardar») va siempre, con notas o sin ellas. Las notas son de tres clases, que se eligen por separado según para qué se quieran:
  - `nota-texto` (sí / sí): comentar un texto seleccionado con «Anotar»;
  - `nota-seccion` (sí / sí): una nota por sección, sin botones para crearla. En la columna no hay panel común: cada nota es su propia tarjeta, con el aspecto de una herramienta (título en versalitas, flecha, texto amplio y «Convertir en párrafo»). Aparece sola la de la sección que se lee (y las de las secciones que la contienen), plegada si está vacía; dentro van también los comentarios sobre textos de esa sección. Lo escrito se ve, solo para leer, en un recuadro al final de la sección, que no se imprime ni se guarda en la copia;
  - `nota-global` (sí / sí): una nota general de todo el documento, siempre arriba del panel, para la valoración de conjunto.
  Al final, la tarjeta «Tus notas · N», plegada, con el nombre para firmar y el resumen por sección, que lleva a cada nota.
  Las notas abiertas se reparten el alto libre de la columna (entre 12em y el 60 % de la pantalla). Con la columna, la barra de «Guardar» es su primera tarjeta; sin ella, va en el menú. El engranaje de «Lectura» abre la barra por la izquierda, separado de los botones. A la izquierda de «Guardar» van siempre, como iconos sin caja, «Plegar todo» e «Imprimir», que ya no salen como botones de texto en el menú. La versión del documento y la del kit están al pie del modal de «Lectura». El estado está en el rótulo emergente de «Guardar»; si hay cambios sin guardar, lo indica un led rojo en el botón.
  - `nota-a-parrafo` (no / sí): «Convertir en párrafo» lleva el comentario de una nota al documento, tras el texto anotado o al final de su sección, con «Añadido · fecha» y «Retirar». No necesita `edicion`, y la nota general no se convierte. En los del proyecto manda el `.md`, como con la edición.
  Por ejemplo, `todas -nota-texto` deja solo la general y las de sección. Si un documento no nombra ninguna de las tres, tiene las tres. `extraer_notas.py` lista primero la general.
- `lectura` (sí / sí): «Lectura», donde el lector ajusta las opciones ajustables. Es configuración, no una herramienta de trabajo: no va en la columna, sino en un modal que abre el engranaje del extremo izquierdo de la barra (o en el menú si no hay barra). Al pie del modal van la versión del documento y la del kit.
- `fuentes` (sí / sí; el lector lo ajusta): al pasar por una referencia `[E1]`, bocadillo con la fuente y la frase que respalda resaltada.
- `cabecera` (sí / sí; el lector lo ajusta): el título de la sección abierta se queda arriba, bajo el menú, mientras se lee.
- `tablas` (sí / sí): ancho de las columnas de tabla ajustable arrastrando su borde; doble clic, el de partida. No actúa en móvil, donde las tablas son fichas.
- `aviso` (sí / sí): aviso al cerrar solo si hay cambios que se perderían (párrafos editados o añadidos); las notas ya quedan en el navegador.
- `leyenda` (no / sí): «Cómo leer este documento» al principio, plegada, con una muestra de cada cosa que el documento usa. El autor conoce sus convenciones; el lector externo, no.
- `edicion` (no / sí): editar un párrafo en su sitio (lápiz, formato básico, Intro aplica, Esc cancela), con «Modificado · fecha» y el texto anterior en su ayuda, y «Restaurar el original». «Convertir en párrafo» es la opción aparte `nota-a-parrafo`. En los del proyecto manda el `.md`.
- `mismo-archivo` (no / sí): «Guardar» escribe sobre el mismo archivo y, tras la primera vez, no pregunta. En los del proyecto se guarda una copia aparte (`<nombre>.notas-<autor>.html`), para que regenerar el `.html` no la borre.
- `acordeon` (no / no; el lector lo ajusta): un solo bloque abierto a la vez. Por defecto no, porque comparar secciones es frecuente.
- `bocadillos` (no / no; el lector lo ajusta): en la visión, los subapartados de detalle (`####`) se abren en un bocadillo sobre el texto, sin desplazarlo.
- `diagramas` (sí / sí): solo si el documento tiene diagramas de la skill `diagramas` (ver «Diagramas»). Herramienta «Diagramas» de la columna (`tools/kit_documentos/diagramas.js`): los ajustes de la decisión 302 por grupos plegables (Aspecto, Forma, Cabecera, Dibujo, Interacción y Pie), con «Por defecto» (cada figura, como la dejó su autor) y «Como el original» (tinta) fijos arriba; cada cambio vale para todas las figuras y se recuerda en el navegador; la copia guardada lleva lo del autor. Con diagramas, el generador incluye su CSS y su JS y los colores de cada tema para `.diagrama[data-d-tema]`; en el modo oscuro de «Lectura», el dibujo se invierte con la página.

**Modo claro siempre al abrir.** Los temas están pensados en claro y para imprimir. En «Lectura» el lector elige oscuro (la paleta oscura del estilo; imágenes e infografías con sus colores; el lector electrónico, que imita un aparato, sigue en claro; los colores de las tarjetas y del código, aclarados hasta 4,5:1, decisión 350) o el del sistema, y se recuerda por documento. El autor no puede hacer que abra en oscuro.

**Siempre activas**, porque no tienen contra:

- columna de herramientas anclable y despegable, con ancho ajustable, asa visible y plegado de cada herramienta, recordados por documento;
- tarjetas de herramienta con franja de color, fondo tintado y sombra del tema;
- buscador sin tildes ni mayúsculas, F3 / Ctrl+G y Mayús para el anterior, «/» enfoca y selecciona, resultado activo marcado en la lista, «Sin resultados» en rojo, destello de la sección al saltar; dentro de un diagrama señala lo encontrado con rectángulos, sin tocar su texto, cuenta una vez lo repetido y abre la carpeta o la pestaña de la vista del resultado;
- enlaces internos y `#ancla` en la dirección que abren la sección de destino; impresión con todo abierto y sin herramientas;
- una sola convención de flechas: ▸ plegado, ▾ abierto; foco visible en todo lo que se pulsa;
- enlaces externos que se abren aparte y lo dicen con ↗;
- pie con la procedencia: fecha de generación, fuente, huella del `.md` y, si el `.md` está tal cual en un commit, ese commit; con cambios sin commit no nombra ninguno, porque el HTML va en el mismo commit que su `.md`;
- en la copia guardada, cada herramienta limpia su estado (`window.alCopiarDocumento`), y las que cambian el documento lo avisan (`window.marcarCambiosDocumento()`);
- cada bloque de código del kit lleva `data-kit` con su ruta: `python tools/kit_documentos/actualizar_copia.py <copia>.html [--comprobar] [--herramientas "…"]` pone al día las herramientas de una copia ya repartida sin tocar su contenido, y guarda el original en `copias/`;
- `python tools/kit_documentos/extraer_notas.py <copia>.html` lista las notas por sección, los párrafos modificados (antes y ahora) y los añadidos, para llevarlos al `.md`.

Al cambiar cualquier archivo de la biblioteca se sube `VERSION` en `herramientas.js`, que la barra del documento muestra.

## Generar

```bash
python -I -X utf8 <skills>/<skill del tipo>/scripts/<generador>.py <documento>.md
```

El generador de cada tipo llama a `scripts/documento_a_html.py` con su perfil. Escribe el `.html` junto al `.md`; el `.md` es la fuente y el `.html` no se edita a mano. Opciones: `--estilo <ruta>|ninguno` (por defecto, el de la carpeta de `--identidad` o `docs/identidad/estilo.json`; con `--identidad ninguna`, ninguno), `--tema` (solo sin estilo, para muestras y pruebas), `--identidad <carpeta>|ninguna`, `--logo <ruta>|ninguno`, `--producto`, `--tipo`, `--destino`, `--herramientas`, que mandan sobre la cabecera, el estilo y la identidad. Paquetes de Python: `markdown` y Pillow (solo si hay un logo que no es SVG).

**Avisos.** Markdown deja pasar el HTML en bruto, así que un `<documento>` escrito en el texto se toma por una etiqueta y no se ve. El generador avisa de cada `<…>` que no es HTML, con su línea, fuera del código: se escribe entre comillas invertidas (`` `<documento>` ``) o con `&lt;` y `&gt;`. También avisa de una pregunta abierta sin recomendación. Los avisos no detienen la generación: se corrigen antes de entregar.

**Cada cambio del `.md` regenera su HTML** en el mismo cambio («Cada cambio de un .md regenera su HTML», 220).

**Comprobar qué HTML está desfasado.** `python -I -X utf8 <skills>/crear_documentos/scripts/documento_a_html.py --comprobar [<proyecto>]` no escribe nada y lista tres cosas: los HTML cuya huella (la del pie, «fuente … · huella …») no corresponde a su `.md`, los HTML con un `.diagrama` cambiado desde que se generaron (si el `.md` cita dibujos, el pie añade «· dibujos <huella>», que cubre el contenido de todos) y los `.md` de documento (los que llevan la cabecera `---` de portada) sin HTML. Sale con código 1 si hay alguno. No cuentan `_respaldo/`, `copias/`, `assets/`, `tests/`, el material de trabajo sin HTML (decisión 514, que no lleva cabecera) ni un HTML sin ese pie. Un HTML con dibujos generado antes de que el pie llevara su huella solo da un aviso: no se sabe si el dibujo cambió hasta regenerarlo. La huella no depende de los finales de línea (CRLF o LF).

**Regenerar los desfasados con una orden.** `… documento_a_html.py --regenerar [<proyecto>|<documento>.md …]` regenera los que lista `--comprobar` (los desfasados, los de dibujo cambiado y los `.md` sin HTML) con el perfil de su tipo: el de la skill que dice su HTML anterior (`#sf-documento`) o, sin él, el `tipo:` de la cabecera (informe, documento fundacional, documento de visión, documento explicativo). Antes de escribir respalda el `.md` y el `.html` en `_respaldo/` como `<nombre>_antes-regenerar` (`-2`, `-3`… si ya está). El que no sabe de qué tipo es, no lo toca: lo dice y sale con 1; se regenera a mano con el generador de su tipo.

**Al tocar un documento** (cambiarlo, regenerarlo o abrirlo para trabajar), **se regenera con el generador y el kit actuales** (comentarios, respuestas, barra), aunque el cambio sea pequeño; si su maqueta no lo admite, se dice y se propone pasarlo al formato actual («Al tocar un documento, se pone al día su kit de herramientas», 488).

**Las páginas de prueba, maquetas y muestras que se enseñan al propietario** se generan con el generador y el kit actuales, conectadas y comentables (se abren con `abrir_pagina`), nunca a partir de un HTML antiguo.

## Respaldar

En una tarea de la cola no se respalda a mano: `cola.py documento N RUTA`, que lanza el principal, respalda la versión de `develop`, regenera el HTML y la lleva a `develop` (393). Lo que sigue, para una rama o sin cola.

Antes de sustituir un documento por una versión nueva, la que se va a sustituir se copia a `_respaldo/`, en la misma carpeta («Antes de sustituir un documento, se respalda en _respaldo/», 217):

```bash
python -I -X utf8 <skills>/crear_documentos/scripts/respaldar.py <documento>.md <motivo>
```

Copia el `.md` y su `.html` como `<nombre>_antes-<motivo>.<ext>`; el motivo son una o dos palabras de lo que cambia la versión nueva. Volver atrás es copiar de vuelta la versión respaldada, sin tocar git. Si ya hay un respaldo con ese nombre, lleva detrás `-2`, `-3`… Se respaldan los documentos que se reescriben enteros, no los registros (propuestas, decisiones y su índice), que ya guarda git (393).

## Documentos interactivos

Todo documento que genera la SF es una página interactiva cuando Claude la abre: lleva lo de esta lista, que el generador y el kit (`tools/kit_documentos/`) ponen solos. El detalle, donde se enlaza.

- **Abierta por sf_proxy**, con `mcp__sf__abrir_pagina`, nunca desde el disco: un token nuevo por apertura y las peticiones numeradas; desde el disco se lee, pero no se contesta ni se comenta (416, 434, 476). La herramienta pide el permiso normal y solo la usa el principal (456). Ver «Abrir el documento».
- **La barra común**: configuración, fijar, plegar todo, imprimir y «Guardar» («Herramientas y opciones de lectura»); con algo que contestar, siempre con «Preguntas», también en las páginas de decisión y las maquetas (480, 483).
- **Comentarios** (`comentarios.js`): Ctrl+Mayús+clic sobre cualquier punto o, en el móvil, seleccionar un texto y pulsar «Comentar» en la herramienta «Comentarios» (472); llegan al chat con su sitio, y cada uno es una tarjeta plegable con su estado y la respuesta de Claude; las resueltas, plegadas.
- **Preguntas en su sitio**, junto a lo que preguntan, y reunidas en «Preguntas» de la barra con su estado y el salto a cada una (480, 460); lo elegido se envía todo junto (419). Ver «Se contesta en la página», «Se elige en su sitio» y «Lo pendiente también se contesta» (`respuestas.js`).
- **La conexión, a la vista**: led verde, rojo o rojo parpadeante mientras reconecta; sin conexión lo dice y reintenta cada 5 s o con «Reconectar», sin perder lo elegido (459, 460). Con la columna lateral abierta, la barra de respuestas va dentro (458).
- **Al día sola** (`actualizar.js`): al regenerarse el `.html`, se sustituyen solo las secciones cambiadas, sin perder el sitio ni lo elegido; el aviso «Hay una versión nueva de esta página» lista lo que trae antes de aplicarla, y las secciones cambiadas se resaltan al verse (471). Abrirla otra vez la recarga en su pestaña (462).
- **La forma de la página**: portada de tres líneas como mucho (482), el estado breve arriba a la derecha (486), las subsecciones con su triángulo de plegar (481) y la figura explicada por partes junto a su explicación, fija mientras se lee (491), en «Cabecera de datos», «Portada, avisos y secciones», «El perfil de un tipo de documento» y «Bloques».
- **Lo que hace Claude con lo que llega** (registrar las respuestas, resolver un comentario en el momento, acumulado como paso de una sola tarea, y contestar en la página: 417, 478, 590), en `sf:orquestacion` («Con cada mensaje»).
- **Se comprueba** con la orden del plugin, que saca la captura de lo cambiado (485): ver «Comprobación».

## Abrir el documento

Un documento generado se abre con la herramienta del mod `mcp__sf__abrir_pagina` (sf_proxy), nunca desde el disco ni con un navegador suelto: así lleva la herramienta de comentarios (el generador ya pone `#sf-documento` en todo documento con secciones) y, con preguntas abiertas, la de respuestas (434, 476).

La página abierta desde una copia (la del panel, o la de otra carpeta de trabajo) llega sola al archivo que se regenera: si el mismo documento (su misma ruta en el proyecto) se regenera en otro worktree del repositorio, `sf_proxy` pasa a servir ese, en la misma pestaña, dirección y token (507). No hace falta abrirla otra vez, y un aviso a la página vale con la ruta en cualquiera de los dos sitios. Al cerrar la tarea, el documento pasa a `develop` y la página lo sigue; si el documento deja de existir, la página lo dice y sigue conectada. Una copia de `_respaldo/` no sigue a nadie.

## Comprobación

**Orden según el origen** (506): en un cambio pedido desde la página de un documento abierto, se regenera el HTML y se lleva a `develop` primero, para que el propietario lo vea, y esta comprobación va después; si pide un arreglo, llega en otra puesta al día. En un documento nuevo o una vuelta grande, se comprueba antes de enseñarlo.

Antes de entregar, con Playwright y el navegador instalado (sin el Chromium de Playwright, usa el Chrome o el Edge del equipo). **Primero, la orden de comprobar del plugin**, una sola llamada al acabar cada vuelta, con plazo de 10 minutos, que tiene que salir sin errores:

```bash
python -I -X utf8 "$HOME/.claude/sf/comprobar.py"                            # en una rama: lo cambiado frente a develop
python -I -X utf8 "$HOME/.claude/sf/comprobar.py" --archivos <documento>.html  # sin rama (una deliberativa)
```

Junto a los tests que toca lo cambiado, comprueba cada documento `.html` cambiado (no los de `_respaldo/` ni `copias/`) con el comprobador de esta skill, de uno en uno, y devuelve una línea por grupo; su línea «Comprobado: …» pasa tal cual al informe. «Con avisos, en el log» es algo que no sabe juzgar (una caja lejos de la suya, un mensaje de la consola): el log que nombra lo dice. El comprobador suelto, solo para depurar un fallo que dé:

```bash
python -I -X utf8 <skills>/crear_documentos/scripts/comprobar_documento.py <documento>.html [--pdf <ruta.pdf>] [--json]
```

Abre el documento en **escritorio** (1300 px) y en **móvil** (390 × 844), en claro y en oscuro (si tiene la paleta oscura de «Lectura», que tienen todos los temas), con las secciones y las tarjetas abiertas, y dice qué falla: **desplazamiento horizontal y desbordes** (lo que se sale por un lado; una tabla ancha dentro de su caja con desplazamiento no cuenta), **errores de JS** de la página (los de la consola, como un recurso que no carga, como aviso), **contraste** del texto (4,5:1, 3:1 el grande; el texto sobre una imagen o un degradado no se mide), **contraste del título de una sección seleccionada** (abierta desde el índice, con el título fijo, con el foco y con su destello; en oscuro, pasando de claro a oscuro con el título ya fijo), **restos de sintaxis** en el texto visible (`:::`, `{:`, `[!aviso]` o `**`, fuera del código) y **enlaces internos** a un `#id` que no existe. Lo **imprime en A4** (el PDF, en `--pdf` o en la carpeta temporal) y mira nada cortado por la derecha, sin menú ni herramientas, la portada sola en la primera página y ninguna tarjeta ni figura más alta que una página. Un documento que abre en la historia (`data-al-abrir="historia"`) se mide después de salir de ella, como el lector que pasa al documento. Si tiene **diagramas**, pasa `diagramas/scripts/comprobar_diagramas.py` (a 375 y 1440, con `--oscuro`): solapes, desbordes, letra mínima, contraste y la ficha de cada nodo con teclado. Sale con 1 si hay errores.

Después, a mano, lo que la orden no ve:

- En el **móvil**, tarjetas en una columna y menú sin solaparse.
- El buscador de fichas filtra y cuenta. «Plegar las tarjetas» pliega y despliega su bloque. Los componentes propios responden.
- **Sin avisos del generador** (`<…>` sueltos, preguntas sin recomendación).
- **Recursos desde la primera versión** («Desde la primera versión»): el esquema SVG del proceso, si lo hay; los bloques largos, plegables; ninguna sección de más de unas 500 palabras sin partir ni con más de cinco párrafos seguidos sin un recurso; dos secciones seguidas sin el mismo recurso principal. Se comprueba también en la primera versión, no solo al revisar.
- **Secciones plegables:** solo la primera abierta al cargar; un enlace interno (menú, referencia, insignia o `#id` en la dirección) abre la sección de destino; al imprimir se abre todo.
- **Herramientas:** la columna desde 1400 px; por debajo, minimizada hasta «Buscar». El buscador no distingue mayúsculas ni tildes y abre la sección plegada.
- **Sin párrafos que empiecen en negrita** (`<p><strong>` al principio) salvo las cifras destacadas (`.metrica` o el valor de un campo) y los títulos de las fuentes.
- En una conversión, la **comparación de palabras** con el original.
- **Lectura y accesibilidad**, que ya resuelve la hoja de estilos y un componente propio tiene que respetar: texto de lectura a 17 px en pantalla (18 px desde 1600 px); nada que se lea por debajo de 13 px; página de hasta 1240 px; foco visible; controles de al menos 24 px de alto; campos con `name` y etiqueta.

**La captura la saca la orden** (decisión 485): una sola, la de lo cambiado (la figura del `.diagrama` cambiado, la primera sección cambiada del `.md` o el principio de la página, a 1440 × 900), solo si el cambio toca un documento o un diagrama o la comprobación de un documento avisa, con su ruta en la línea «Captura: …»; hay que mirarla. Otras, a mano y solo para depurar, a la carpeta temporal de la sesión. La página usa desplazamiento suave: para capturar una sección, desactivarlo antes (`html{scroll-behavior:auto}`).
