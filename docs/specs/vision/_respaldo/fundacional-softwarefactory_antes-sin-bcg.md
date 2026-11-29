---
antetitulo: SoftwareFactory · Documento fundacional · Noviembre 2026
lema: Muchos proyectos, una sola persona, un método que aprende.
subtitulo: El plugin de Claude Code que lleva un método, una cola de tareas y un panel a todos los proyectos de una persona.
version: Versión 0.4 · 29/11/2026
estado: Borrador sin preguntas abiertas · Documento de proyecto
destino: proyecto
herramientas: buscador notas nota-texto nota-seccion nota-global lectura fuentes cabecera tablas aviso
pie: Software Factory · Documento fundacional de SoftwareFactory. Diferencia hechos publicados, objetivos de diseño y supuestos. Las decisiones las toma el propietario de la Software Factory.
---
# SoftwareFactory

> **Alcance**
> La SF existe y se usa a diario: es el plugin `sf`, versión 2.0.1. Lo que hace hoy se cuenta como hecho, con su fuente en el propio repositorio. Lo que este documento dice que aporta es un objetivo de diseño: ningún proyecto ha recorrido todavía el método de la visión al código, y lo medido es de una sola persona. Los datos externos llevan su referencia y su grado de comprobación. Se dirige a su autor, a Claude en sesiones futuras y a quien instale la SF.

## Razón para desarrollar | El método, no el agente, es lo que falta | Razón {#razon}

La Software Factory, en corto la SF, es la forma de trabajar del propietario de la Software Factory con Claude Code, convertida en un plugin que se instala una vez y llega a todos sus proyectos. Lleva un método por fases, una cola de tareas con un subagente por tarea, un panel en vivo y un registro de decisiones. Su propósito es que **una sola persona pueda llevar muchos proyectos de riesgo a la vez** sin perder el hilo, el porqué de cada cambio ni lo aprendido en cada uno [[M4]](#src-M4 "Decisión «La SF es para una persona con muchos proyectos» (13)"){: .ref}.

::: preguntas

### 1 · A quién va dirigido {recomendada=B estado=decidida elegida=B icono=dialogo} {: #p1}

Opción A
:   Solo al propietario de la Software Factory y a Claude en sesiones futuras: una descripción de referencia.

Opción B
:   Además, a quien instale la SF, con una sección «Invitación a colaborar».

Opción C
:   También a socios o financiadores, con coste y dimensionamiento.

Recomendación
:   **B.** El plugin ya es público y un colega lo ha usado.

Decisión
:   B: también a quien instale la SF, con la sección [«Invitación a colaborar»](#colaborar) [[M13]](#src-M13 "Decisiones 496 a 501"){: .ref}.

:::

Lo que ya existe resuelve otras partes. Spec Kit ordena el trabajo por especificaciones y funciona con 38 agentes [[T1]](#src-T1 "Spec Kit, historia"){: .ref}. Superpowers trae diseño previo, pruebas primero y verificación antes de terminar [[T2]](#src-T2 "Superpowers"){: .ref}. BMAD ajusta cuánto se planifica al tamaño del cambio [[T3]](#src-T3 "BMAD Method"){: .ref}. Claude Code ya ve las sesiones en segundo plano [[A1]](#src-A1 "Anthropic · vista de agentes"){: .ref}. **Ninguno de ellos guarda las decisiones de cada proyecto**, limita lo que se pide revisar a la persona ni lleva lo aprendido en un proyecto a los demás.

La tesis es construir esa capa de método encima de Claude Code, reutilizando las técnicas de otros y no su flujo [[M5]](#src-M5 "Decisión «Método propio, técnicas reutilizadas» (9)"){: .ref}. Se apoya en tres hechos. **Los agentes multiplican el código, pero no las entregas**: +240 % de commits y solo +30 % de versiones publicadas [[E2]](#src-E2 "NBER, Demirer, Musolff y Yang"){: .ref}. Lo aprendido en los proyectos anteriores no viajaba: un inventario encontró unas 40 reglas y herramientas generales que se habían quedado en ellos [[M8]](#src-M8 "Propuesta «Incorporar lo aprendido en proyectos anteriores» (P01)"){: .ref}. Y la SF ya funciona como plugin en siete proyectos [[M12]](#src-M12 "Datos del repositorio"){: .ref}. Falta saber si el método completo lleva un producto de la visión al código con menos coste para la persona, y eso es lo que debe medir la primera fase de [«Qué debe demostrar»](#fases).

::: tarjetas 3

### El límite es la persona {color=frambuesa icono=aviso}

Problema medido
{: .etiqueta-tarjeta}

Con agentes autónomos, los commits suben un 240 %, los proyectos un 80 % y las versiones publicadas solo un 30 %. El eslabón débil es humano: revisar, decidir y cerrar.

[[E2]](#src-E2 "NBER, Demirer, Musolff y Yang"){: .ref}

### Lo aprendido no viaja {color=naranja icono=carpeta}

Problema observado
{: .etiqueta-tarjeta}

Cada proyecto anterior a la SF tenía sus propias reglas. Unas 40 generales, de OncoCore, PoseTracker, SmartColdBox y otros, no habían llegado a ningún otro proyecto.

[[M8]](#src-M8 "Propuesta «Incorporar lo aprendido en proyectos anteriores» (P01)"){: .ref}

### Retomar cuesta {color=turquesa icono=rama}

Consecuencia
{: .etiqueta-tarjeta}

En 10.000 sesiones de programación, solo el 10 % volvió a editar en menos de un minuto tras una interrupción. Con muchos proyectos, cada vuelta paga ese coste.

[[E1]](#src-E1 "Parnin y Rugaber, 2010"){: .ref}

:::

::: preguntas

### 2 · Para quién es la SF {recomendada=A estado=decidida elegida=A icono=lupa} {: #p2}

La decisión 13 dice «una persona con muchos proyectos»; la portada pública (`README.es.md`, `README.md` y la web), «quien construye solo o con poca gente».

Opción A
:   Mantener la decisión 13 y alinear con ella la portada pública.

Opción B
:   Ampliar la decisión a quien construye solo o con poca gente.

Recomendación
:   **A.** Es lo que la SF ha demostrado hasta hoy; ampliarla pide antes la fase 3.

Decisión
:   A: la SF sigue siendo para una persona con muchos proyectos, y la portada pública se alinea con ello [[M13]](#src-M13 "Decisiones 496 a 501"){: .ref}.

:::

## Producto | Qué es la SF y cómo funciona | Producto {#producto}

La SF es un plugin de Claude Code, `sf`, publicado en un catálogo público de GitHub e instalado una vez por equipo [[M1]](#src-M1 "Cómo funciona la Software Factory"){: .ref}. No vive dentro de los proyectos: les añade dos carpetas propias, `.sf/` para la configuración y la cola y `sf/` para las decisiones, las propuestas y los informes, y deja lo demás como estaba. Sus reglas llegan a cada sesión por el mod, no por el `CLAUDE.md` del proyecto, así que una versión nueva llega a todos sin tocarlos.

El reparto es fijo. El propietario de la Software Factory pide, prueba y decide; el Claude principal habla con él y lleva la cola; un subagente por tarea hace el trabajo en su propia rama. **Nada entra en `develop` sin la prueba del propietario**, y nada se publica sin revisar antes los datos privados.

**15** skills propias
{: .metrica}

**501** decisiones registradas
{: .metrica}

**7** proyectos con la SF
{: .metrica}

**2.0.1** versión publicada
{: .metrica}

Cifras del repositorio a 29 de noviembre de 2026 [[M12]](#src-M12 "Datos del repositorio"){: .ref}.
{: .nota}

### Cómo trabaja una petición

Cada petición entra en la cola como tarea en cuanto llega. Su subagente la hace en un worktree aparte, de modo que varias tareas avanzan a la vez sin pisarse. El propietario la prueba con «Activar rama» y, con su OK, «Cerrar» la entra en `develop` por squash, con un solo commit.

![](diagramas/fundacional-sf-proyecto.diagrama)

Lo que sirve a todos los proyectos vuelve a la SF como propuesta. Solo si el propietario la aprueba sale en una versión nueva, que cada proyecto recibe en su siguiente sesión; si no, queda descartada con su motivo.

![](diagramas/fundacional-sf-mejora.diagrama)

### Qué lleva el plugin

::: tarjetas 3

#### Skills {color=turquesa icono=documento}

El método por fases, la orquestación del agente principal, el ciclo de las tareas, la incorporación de proyectos y una skill por tipo de documento y por fase: interfaz, definición técnica, diagramas e infografías.

#### Mod y panel {color=naranja icono=dialogo}

Una columna junto a la conversación con las tareas en curso, la cola, lo que espera prueba y las propuestas. Entrega las reglas a cada sesión y bloquea las escrituras en otro proyecto.

#### Herramientas {color=verde icono=codigo}

`cola.py`, único escritor de la cola, con copia e historial; el generador de documentos con el estilo de cada proyecto; la revisión de datos privados antes de publicar.

:::

### Cómo guarda la memoria de cada proyecto

Cada decisión del propietario se registra al tomarla, en su archivo y con sus palabras y su porqué. Lo que aún no está decidido va a las propuestas, y lo investigado, a los informes. Así quien vuelve a un proyecto, o Claude en otra sesión, encuentra por qué está hecho así sin reconstruirlo de conversaciones largas [[M10]](#src-M10 "Informe «Trabajo con la SF y sin ella»"){: .ref}.

### Cómo se definen los productos

El método empieza por la visión, para personas y no para programadores, y sigue con la especificación funcional, la interfaz antes que la técnica y la definición técnica [[M2]](#src-M2 "Metodología de la SF"){: .ref}. Después se construye por devslices: incrementos pequeños y verticales, de una o dos sesiones. Los productos con un agente de IA dentro y los de software con hardware, que empiezan por un gemelo digital, son casos principales del método, no añadidos.

### Qué no hace

No escribe en el `CLAUDE.md` del proyecto, ni en el global, ni en las memorias de Claude. No decide por el propietario: propone, y lo aprobado queda registrado. **No es para equipos con papeles distintos** ni para otros agentes que no sean Claude Code: es para una persona que lleva muchos proyectos [[M4]](#src-M4 "Decisión «La SF es para una persona con muchos proyectos» (13)"){: .ref}. No aplica ninguna mejora de sí misma sin aprobación expresa.

### Cómo crece

Hoy el kanban es opcional y, por defecto, ninguno; la integración con JKanban por MCP sigue pendiente [[M3]](#src-M3 "Especificación de la SF"){: .ref}. Está previsto un puesto de mando que vea todas las sesiones a la vez, con su propio documento fundacional [[M7]](#src-M7 "Fundacional del puesto de mando"){: .ref}. Faltan las skills de planificar y preparar devslices, de pruebas y de cierre. Cada pieza nueva se verifica en uso, se reconfigura con lo que se observa y se rediseña si no sirve.

## Escenarios de uso | Cinco situaciones en las que la SF aporta valor | S1–S5 {#escenarios}

La SF aporta valor cuando el trabajo de una persona se reparte entre muchos proyectos, muchas peticiones y mucho tiempo. Los cinco escenarios salen del uso real del propietario de la Software Factory y de los documentos del proyecto. Son compatibles entre sí: un mismo día pasa por varios, y no se suman como poblaciones distintas.

El valor que se describe es un objetivo de diseño. Lo medido hasta ahora es de una sola persona y casi todo en la propia SF, que es a la vez la herramienta y su principal usuario.
{: .texto}

::: tarjetas 2 plegables

### S1 · Empezar un producto desde una idea {: #S1}

Cuándo aporta valor
:   Un emprendimiento que nace de cero, con una visión y pocas certezas: el método dice qué definir antes de construir y en qué orden.

Límite del argumento
:   Ningún proyecto ha recorrido todavía el circuito de la visión al código, y no hay ningún producto designado para hacerlo.

Qué medir
:   Si un producto llega a su primera devslice cerrada sin rehacer la especificación.

[[M3]](#src-M3 "Especificación de la SF"){: .ref} [[M2]](#src-M2 "Metodología de la SF"){: .ref}

### S2 · Incorporar un proyecto ya empezado {: #S2}

Cuándo aporta valor
:   Un proyecto con años de reglas propias entra en la SF sin mover su código ni sus documentos, y sin reescribir su `CLAUDE.md`.

Límite del argumento
:   Seis proyectos se han incorporado, todos del mismo propietario; un usuario ajeno tropezó al instalarla.

Qué medir
:   Cuánto tarda un proyecto en hacer su primera tarea tras incorporarse, y qué choques aparecen.

[[M1]](#src-M1 "Cómo funciona la Software Factory"){: .ref} [[M11]](#src-M11 "Informe «Primeros cinco minutos»"){: .ref}

### S3 · Varias peticiones a la vez {: #S3}

Cuándo aporta valor
:   Peticiones que llegan a mitad de otra tarea: cada una entra en la cola, avanza con su subagente y espera su prueba sin perderse.

Límite del argumento
:   Para un cambio de una línea, el ritual de tarea, rama, prueba y cierre llegó a costar unos 3-4 minutos.

Qué medir
:   El tiempo de la petición al cierre y cuántas tareas quedan abiertas más de una semana.

[[M10]](#src-M10 "Informe «Trabajo con la SF y sin ella»"){: .ref} [[E4]](#src-E4 "BCG, vía The Decoder"){: .ref}

### S4 · Volver a un proyecto parado {: #S4}

Cuándo aporta valor
:   Tras días en otro proyecto: el panel enseña en qué se estaba, y las decisiones dicen por qué está hecho así.

Límite del argumento
:   Ver la tarea y su porqué no devuelve el razonamiento que había detrás, y no se ha medido cuánto acorta la vuelta.

Qué medir
:   El tiempo hasta la primera acción útil al volver, y cuántas veces se pregunta «¿en qué estábamos?».

[[E1]](#src-E1 "Parnin y Rugaber, 2010"){: .ref} [[M10]](#src-M10 "Informe «Trabajo con la SF y sin ella»"){: .ref}

### S5 · Que lo aprendido llegue a los demás {: #S5}

Cuándo aporta valor
:   Una regla o un arreglo descubiertos en un proyecto pasan a la SF y llegan a todos en la siguiente versión, sin copiarlos a mano.

Límite del argumento
:   Casi todo lo aprendido hasta ahora salió de desarrollar la propia SF, no de otros proyectos.

Qué medir
:   Cuántas mejoras publicadas nacen en un proyecto distinto de la SF.

[[M8]](#src-M8 "Propuesta «Incorporar lo aprendido en proyectos anteriores» (P01)"){: .ref} [[M9]](#src-M9 "Mejora continua a la Software Factory"){: .ref}

:::

## Alternativas | Qué existe hoy y qué aporta la SF | Alternativas {#alternativas}

Hay marcos de método con comunidades grandes, y en varias cosas van por delante de la SF. Spec Kit cumplió su versión 1.0.0 en agosto de 2026 y funciona con 38 agentes; la SF solo con Claude Code [[T1]](#src-T1 "Spec Kit, historia"){: .ref}. Superpowers ya resuelve pasos que la SF solo tiene planificados, como las pruebas primero y la revisión de código [[T2]](#src-T2 "Superpowers"){: .ref}.

Lo que distingue a la SF no es una técnica, sino **para quién está hecha**: una persona con muchos proyectos de riesgo que nacen de cero, donde lo primero es entender a quién sirven. Los marcos guiados por especificaciones funcionan mejor cuando el producto ya se conoce, y pueden añadir carga de revisión: en una prueba independiente, Spec Kit resultó «más pesado» que programar con ayuda normal [[E7]](#src-E7 "Böckeler, en martinfowler.com"){: .ref}. Ninguna alternativa revisada guarda una cartera de proyectos vista desde la persona [[M6]](#src-M6 "Informe «Fricciones humanas del desarrollo con IA»"){: .ref}.

| Alternativa | Qué hace bien · publicado | Qué añade la SF · diseño |
| --- | --- | --- |
| Spec Kit | Especificación por funcionalidad, 38 agentes, comunidad grande | Visión primero; el detalle solo cuando está claro |
| Superpowers | Diseño previo, pruebas primero, verificación antes de terminar | Cola, subagente por tarea y prueba del propietario antes de cerrar |
| BMAD | Planificación ajustada al tamaño del cambio | Decisiones registradas con su porqué en cada proyecto |
| Vista de agentes de Claude Code | Oficial; reúne sesiones en segundo plano de varios proyectos | Fase, cola y reglas del método de cada proyecto |

La SF reutiliza las técnicas de estas alternativas, con su procedencia: la skill de interfaz toma de BMAD la tabla de estados por pantalla y de Spec Kit los escenarios «dado, cuando, entonces» [[M5]](#src-M5 "Decisión «Método propio, técnicas reutilizadas» (9)"){: .ref}. El nombre coincide con el de Factory, que llama «software factory» a la ejecución autónoma en empresa; es otro enfoque [[T4]](#src-T4 "Factory"){: .ref}.

## Evidencias | Qué respalda cada fuente y qué no | Evidencias {#evidencias}

Las fuentes externas salen de la investigación «Fricciones humanas del desarrollo con IA», comprobadas contra su fuente primaria el 26 de octubre de 2026, salvo las marcadas como secundarias [[M6]](#src-M6 "Informe «Fricciones humanas del desarrollo con IA»"){: .ref}. No se ha hecho una búsqueda nueva para este documento: se quedan como se comprobaron entonces. Las del proyecto salen de su cola, su historial de git y sus informes: **la evidencia de uso que se recoge es solo la que ya dejan la cola y git**, sin mediciones nuevas [[M13]](#src-M13 "Decisiones 496 a 501"){: .ref}.

Juntas respaldan que el límite del trabajo con agentes es la atención y la revisión de la persona, y que vigilar mejor no basta: **hay que pedirle menos**. No demuestran que la SF reduzca ese coste: no hay ningún estudio sobre una persona que lleve muchos proyectos con agentes, y los datos propios son de un solo usuario.
{: .texto}

::: tarjetas 2 plegables

### Más código, no más entregas

Estudio · más de 500.000 desarrolladores
{: .etiqueta-tarjeta}

Los agentes autónomos suben los commits un 240 %, pero los proyectos solo un 80 % y las versiones publicadas un 30 %.

Escenarios
:   [S3](#S3){: .insignia} [S5](#S5){: .insignia}

Lectura para el proyecto
:   Respalda que el cuello de botella es cerrar y publicar, no producir. No mide a personas con muchos proyectos ni ningún método concreto.

[[E2]](#src-E2 "NBER, Demirer, Musolff y Yang"){: .ref}

### La persona no percibe la diferencia

Ensayo aleatorizado · 16 desarrolladores expertos
{: .etiqueta-tarjeta}

Con IA tardaron un 19 % más, aunque esperaban ir un 24 % más rápido y después creían haber ido un 20 % más rápido. El seguimiento de 2026 no revierte el hallazgo: lo declara difícil de medir con agentes en paralelo.

Escenarios
:   [S3](#S3){: .insignia}

Lectura para el proyecto
:   Respalda medir por entregas cerradas y no por sensación. No dice nada de cómo trabajar con agentes hoy.

[[E3]](#src-E3 "METR, 2025"){: .ref}

### La productividad cae con el cuarto agente

Encuesta · 1.488 trabajadores · secundaria
{: .etiqueta-tarjeta}

La productividad percibida sube hasta tres herramientas y cae a partir de la cuarta; la supervisión intensa se asocia a un 12 % más de fatiga mental.

Escenarios
:   [S3](#S3){: .insignia} [S4](#S4){: .insignia}

Lectura para el proyecto
:   Respalda un límite de frentes abiertos. Las cifras proceden de prensa, no del estudio, y no son de programadores.

[[E4]](#src-E4 "BCG, vía The Decoder"){: .ref}

### Retomar una tarea cuesta

Estudio · 10.000 sesiones de programación
{: .etiqueta-tarjeta}

Solo el 10 % de las sesiones volvió a editar en menos de un minuto tras una interrupción; en el 30 %, la primera edición tardó más de media hora.

Escenarios
:   [S4](#S4){: .insignia}

Lectura para el proyecto
:   Respalda dejar a la vista dónde se estaba y por qué. Ese tiempo incluye lectura legítima, y no se midieron sesiones con agentes.

[[E1]](#src-E1 "Parnin y Rugaber, 2010"){: .ref}

### Aprobar todo no es vigilar

Dato de Anthropic y teoría clásica
{: .etiqueta-tarjeta}

Los usuarios de Claude Code aceptan el 93 % de las peticiones de permiso, lo que Anthropic llama fatiga de aprobación. Bainbridge ya advirtió en 1983 que nadie vigila con atención algo que casi nunca falla.

Escenarios
:   [S3](#S3){: .insignia}

Lectura para el proyecto
:   Respalda pedir al propietario pocas decisiones y de valor: probar y aprobar, no revisar cada línea. Anthropic no publica cómo midió el 93 %.

[[E5]](#src-E5 "Anthropic · modo automático"){: .ref} [[E6]](#src-E6 "Bainbridge, 1983"){: .ref}

### Coordinar mejor no devuelve el control

Preprint · Microsoft Research y Columbia
{: .etiqueta-tarjeta}

Los 14 participantes describieron sobrecarga al coordinar agentes. Con una herramienta de apoyo hicieron un 63 % más de tareas por minuto, pero no mejoró el control percibido ni la confianza al delegar.

Escenarios
:   [S3](#S3){: .insignia}

Lectura para el proyecto
:   Respalda que un panel no basta y que el método debe reducir lo que se supervisa. Es un preprint con pocos participantes, firmado por un fabricante.

[[E8]](#src-E8 "ParallelPilot, preprint"){: .ref}

### Seis días de uso propio

Datos del proyecto · cola y git
{: .etiqueta-tarjeta}

La mitad de los commits de la SF tenían 47 líneas o menos, frente a 1.620 en OncoCore, que no la usa; en seis días se registraron 144 decisiones.

Escenarios
:   [S3](#S3){: .insignia} [S4](#S4){: .insignia}

Lectura para el proyecto
:   Respalda que el trabajo queda partido en cambios pequeños con su porqué. Los dos proyectos son muy distintos, y no hay datos de errores en ninguno.

[[M10]](#src-M10 "Informe «Trabajo con la SF y sin ella»"){: .ref}

### Un usuario ajeno tropieza

Diagnóstico · primera instalación de un colega
{: .etiqueta-tarjeta}

Un colega instaló la SF en un Mac desde la portada pública. Con la versión 1.5.0 quedaban por resolver 8 de los 18 atascos encontrados.

Escenarios
:   [S2](#S2){: .insignia}

Lectura para el proyecto
:   Respalda que la SF supone cosas del equipo de su autor. Es un solo caso, con una versión antigua; no se ha repetido con la 2.0.

[[M11]](#src-M11 "Informe «Primeros cinco minutos»"){: .ref}

:::

::: preguntas

### 4 · Qué evidencia propia se recoge {recomendada=A estado=decidida elegida=A icono=documento} {: #p4}

Opción A
:   Solo lo que ya dejan la cola y git: tareas abiertas, tiempo al cierre, commits fuera de horario y reparto entre proyectos.

Opción B
:   Además, una nota semanal del propietario sobre carga y foco.

Opción C
:   Nada hasta el piloto.

Recomendación
:   **A.** No pide trabajo nuevo y da la línea de base; B, si se quiere medir también la carga.

Decisión
:   A: solo la que dejan la cola y git; no se añade ninguna medición nueva [[M13]](#src-M13 "Decisiones 496 a 501"){: .ref}.

:::

## Riesgos | Qué puede fallar y cómo se mitiga | Riesgos {#riesgos}

El riesgo principal es que **la SF se dedique más a diseñarse a sí misma que a servir a los proyectos**: casi todo lo medido sale de desarrollarla, y cada hora en la SF no va a un producto [[M10]](#src-M10 "Informe «Trabajo con la SF y sin ella»"){: .ref}. El plan lo detecta pronto porque la primera fase se mide en un producto, no en la SF.

Los demás riesgos son de dependencia y de escala. La SF vive sobre Claude Code y su API de mods, y la mantiene una sola persona. El encaje de la credencial de un producto con agente dentro está tratado en la visión, pero no comprobado con Anthropic.
{: .texto}

::: tarjetas 2 plegables

### La SF se mira a sí misma

Operativo
{: .etiqueta-tarjeta}

Mitigación
:   Medir qué parte del trabajo va a productos y qué parte a la SF; parar funciones que no pida un producto.

Se comprueba en
:   Fase 1 y su puerta.

### El ritual pesa más que el cambio

Operativo
{: .etiqueta-tarjeta}

Mitigación
:   Fusionar tareas afines, añadir pasos en lugar de tareas nuevas y documentar una vez por tarea.

Se comprueba en
:   Fase 1: tiempo de la petición al cierre.

### Claude Code cambia por debajo

Técnico
{: .etiqueta-tarjeta}

Mitigación
:   Pruebas del plugin y del panel en cada versión; el mod solo usa la API publicada.

Se comprueba en
:   Cada publicación.

### Anthropic lo resuelve antes

Técnico
{: .etiqueta-tarjeta}

Mitigación
:   Construir encima de las piezas oficiales y retirar las propias cuando una oficial las cubra.

Se comprueba en
:   Fase 2, al comparar con la vista de agentes.

### Hecha a la medida de un equipo

Operativo
{: .etiqueta-tarjeta}

Mitigación
:   La comprobación de la instalación y una prueba con un usuario ajeno en cada versión mayor.

Se comprueba en
:   Fase 3.

### Una sola persona la mantiene

Económico
{: .etiqueta-tarjeta}

Mitigación
:   Plugin público con licencia MIT, decisiones escritas y documentación para retomarla.

Se comprueba en
:   Abierto: sin plan de continuidad.

:::

## Qué debe demostrar | Del uso propio a un producto entero | Fases {#fases}

La SF ya funciona; **lo que falta demostrar es que compensa**. El orden sigue la regla del método: primero lo que hace falta para comprobar lo siguiente. Un producto recorre el método entero, después se observa el trabajo diario en varios proyectos y, solo si las dos fases salen bien, se abre a otros usuarios.

Se valida en tres planos. El técnico, que el plugin hace lo que dice en cualquier equipo. El operativo, que la cola, las decisiones y las versiones se mantienen al día sin pedirlo. El de la persona, que retomar cuesta menos y se cierra más de lo que se abre.
{: .texto}

::: tarjetas 3

### Fase 1 · Un producto entero

Circuito
:   El primer producto que recorra el método, sea cual sea, de la visión a sus primeras devslices cerradas, con todas sus fases.

Motivo
:   Es lo que ningún proyecto ha hecho; sin ello, el método es solo un documento.

Condición para avanzar
:   Primera devslice cerrada con su informe, y el trabajo en el producto supera al de la SF en ese tiempo.

### Fase 2 · Uso diario medido

Circuito
:   Varias semanas de trabajo normal en al menos tres proyectos, midiendo desde la cola y git.

Motivo
:   Comprobar si la SF cambia la forma de trabajar, no solo si funciona.

Condición para avanzar
:   Bajan las tareas abiertas más de una semana y el tiempo hasta volver a un proyecto parado.

### Fase 3 · Otro usuario

Circuito
:   Una persona ajena instala la SF, incorpora un proyecto suyo y cierra su primera tarea sin ayuda.

Motivo
:   Saber si la SF sirve fuera del equipo y de los hábitos de su autor.

Condición para avanzar
:   Primera tarea cerrada sin ayuda y sus atascos, en la cola.

:::

### Decisiones de avance

**No hay producto piloto** [[M15]](#src-M15 "Decisión «La SF no tiene producto piloto» (508)"){: .ref}: la fase 1 no espera a que se designe uno, y se cumple con el primer producto que recorra el método entero. Lo que se mide ya está decidido: lo que dejan la cola y git. Antes de la fase 3, se busca a una persona con el mismo perfil, alguien que lleve muchos proyectos con Claude Code, entre quienes respondan a la invitación a colaborar. **Ampliar para quién es la SF** solo se plantea si la fase 3 sale bien.

> [!decision]
> **Decisión propuesta**
> Sin designar un piloto, no añadir funciones a la SF que no pida un producto mientras ninguno haya cerrado su primera devslice por el método entero. Medir desde la cola y git: tareas abiertas, tiempo al cierre y reparto del trabajo entre los productos y la SF.

::: preguntas

### 3 · Cuál es el producto piloto {recomendada=C estado=decidida icono=check} {: #p3}

Opción A
:   LecturaFàcil, como fija la especificación desde el 25 de octubre; hoy no tiene `.sf/`.

Opción B
:   SmartColdBox, ya incorporado y en desarrollo largo.

Opción C
:   LecturaFàcil para el método completo y SmartColdBox para el uso diario medido.

Recomendación
:   **C.** Separa demostrar el método entero de demostrar el día a día.

Decisión
:   Ninguna de las opciones: no hay producto piloto (508).

:::

## Invitación a colaborar | Para quien instale la SF | Colaborar {#colaborar}

La SF está hecha para **una persona que lleva muchos proyectos con Claude Code**, y hasta hoy esa persona es casi siempre su autor [[M4]](#src-M4 "Decisión «La SF es para una persona con muchos proyectos» (13)"){: .ref}. Lo que más falta es lo que solo puede dar otra persona: instalarla en un equipo distinto, incorporar un proyecto propio y contar dónde tropieza. El único caso hasta ahora dejó 8 de 18 atascos sin resolver con una versión antigua [[M11]](#src-M11 "Informe «Primeros cinco minutos»"){: .ref}.

Se ofrece el plugin con licencia MIT, sus decisiones escritas con su porqué y la comprobación de la instalación, que dice qué falta y lo arregla. Se propone que cada atasco, idea o arreglo llegue como **una issue en el repositorio de GitHub de la SF**, como ya se hace con lo que el estilo de otro proyecto pide al generador [[M14]](#src-M14 "Decisión 324"){: .ref}: quien solo tiene el plugin no tiene otro camino hasta ella. Lo que llega lo decide el propietario de la Software Factory y, si lo aprueba, sale en una versión nueva para todos [[M9]](#src-M9 "Mejora continua a la Software Factory"){: .ref}.

## Fuentes | Fuentes y referencias | Fuentes {#fuentes}

E = estudios y evidencias, comprobados el 26 de octubre de 2026 en la investigación del proyecto; A = documentación de Anthropic; T = alternativas; M = documentos y datos del propio proyecto, revisados el 29 de noviembre de 2026.
{: .nota}

::: fuentes

**E1 · Parnin y Rugaber, 2010** Resumption strategies for interrupted programming tasks. ICPC 2010.<br>[Abrir fuente ↗](https://sites.cc.gatech.edu/reverse/repository/resumptionstrategies.pdf)
{: #src-E1}

**E2 · Demirer, Musolff y Yang, NBER** Documento de trabajo w35275, sobre agentes de código y más de 500.000 desarrolladores.<br>[Abrir fuente ↗](https://www.nber.org/papers/w35275)
{: #src-E2}

**E3 · METR, 10 de julio de 2025** Ensayo con 16 desarrolladores expertos y 246 issues; seguimiento del 24 de febrero de 2026.<br>[Abrir fuente ↗](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/) · [Seguimiento ↗](https://metr.org/blog/2026-02-24-uplift-update/)
{: #src-E3}

**E4 · BCG, vía The Decoder** «AI brain fry», 1.488 trabajadores de EE. UU. Fuente secundaria: el artículo original es de pago.<br>[Abrir fuente ↗](https://the-decoder.com/study-warns-of-ai-brain-fry-as-workers-hit-cognitive-limits-overseeing-ai-agents/)
{: #src-E4}

**E5 · Anthropic Engineering, 25 de marzo de 2026** Modo automático de Claude Code y fatiga de aprobación.<br>[Abrir fuente ↗](https://anthropic.com/engineering/claude-code-auto-mode)
{: #src-E5}

**E6 · Bainbridge, 1983** Ironies of Automation.<br>[Abrir fuente ↗](https://gwern.net/doc/sociology/technology/1983-bainbridge.pdf)
{: #src-E6}

**E7 · Birgitta Böckeler, 15 de octubre de 2025** Herramientas de desarrollo guiado por especificaciones, en martinfowler.com.<br>[Abrir fuente ↗](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)
{: #src-E7}

**E8 · ParallelPilot, 27 de septiembre de 2026** Preprint de Microsoft Research y Columbia sobre coordinar agentes en paralelo.<br>[Abrir fuente ↗](https://arxiv.org/html/2609.33113v1)
{: #src-E8}

**A1 · Anthropic** Vista de agentes de Claude Code.<br>[Abrir fuente ↗](https://code.claude.com/docs/en/agent-view.md)
{: #src-A1}

**T1 · Spec Kit, de GitHub** Y su historia, con la versión 1.0.0. Licencia MIT.<br>[Abrir fuente ↗](https://github.github.com/spec-kit/history.html)
{: #src-T1}

**T2 · Superpowers, de Jesse Vincent** Licencia MIT.<br>[Abrir fuente ↗](https://github.com/obra/superpowers)
{: #src-T2}

**T3 · BMAD Method, de BMad Code** Licencia MIT.<br>[Abrir fuente ↗](https://github.com/bmad-code-org/BMAD-METHOD)
{: #src-T3}

**T4 · Factory** Su enfoque de «software factory».<br>[Abrir fuente ↗](https://factory.ai/news/software-factory)
{: #src-T4}

**M1 · Cómo funciona la Software Factory** Piezas, instalación, incorporación y flujo de trabajo, con el plugin 1.9.11.<br>[Abrir documento](../../como-funciona-la-software-factory.html)
{: #src-M1}

**M2 · Metodología de la SF** Fases, devslices, perfiles y pruebas.<br>[Abrir documento](../../../plugins/sf/skills/metodologia/references/desarrollo-de-proyectos.md)
{: #src-M2}

**M3 · Especificación de la SF** Borrador de trabajo, con lo pendiente.<br>[Abrir documento](../funcional/software-factory.md)
{: #src-M3}

**M4 · Decisión «La SF es para una persona con muchos proyectos» (13)** 26 de octubre de 2026.<br>[Abrir documento](../../../sf/decisiones/013-2026-10-26-la-sf-es-para-una-persona-con-muchos-proyectos.md)
{: #src-M4}

**M5 · Decisión «Método propio, técnicas reutilizadas» (9)** 25 de octubre de 2026.<br>[Abrir documento](../../../sf/decisiones/009-2026-10-25-metodo-propio-tecnicas-reutilizadas.md)
{: #src-M5}

**M6 · Informe «Fricciones humanas del desarrollo con IA»** Investigación con fe de erratas del 26 de octubre de 2026.<br>[Abrir documento](../../../sf/informes/Fricciones%20humanas%20del%20desarrollo%20con%20IA.html)
{: #src-M6}

**M7 · Fundacional del puesto de mando** Antes «Claude Code Commander»: ver y conducir todas las sesiones.<br>[Abrir documento](fundacional-software-factory.html)
{: #src-M7}

**M8 · Propuesta «Incorporar lo aprendido en proyectos anteriores» (P01)** Inventario del 27 de octubre de 2026.<br>[Abrir documento](../../../sf/propuestas.md)
{: #src-M8}

**M9 · Mejora continua a la Software Factory** Cómo se proponen, deciden y publican las mejoras.<br>[Abrir documento](../../mejora-continua-a-la-software-factory.html)
{: #src-M9}

**M10 · Informe «Trabajo con la SF y sin ella»** Seis días de uso comparados con OncoCore, 31 de octubre de 2026.<br>[Abrir documento](../../../sf/informes/Trabajo%20con%20la%20SF%20y%20sin%20ella.html)
{: #src-M10}

**M11 · Informe «Primeros cinco minutos»** Diagnóstico de la primera instalación de un colega, 2 de noviembre de 2026.<br>[Abrir documento](../../../sf/informes/Primeros%20cinco%20minutos.html)
{: #src-M11}

**M12 · Datos del repositorio, 29 de noviembre de 2026** Plugin 2.0.1, 15 skills propias, 501 decisiones, 526 tareas numeradas y siete proyectos con `.sf/proyecto.json` en el equipo del propietario.
{: #src-M12}

**M13 · Decisiones 496 a 501, 29 de noviembre de 2026** Las respuestas del propietario a las preguntas de la versión 0.2 de este documento: a quién va dirigido (496), para quién es la SF (497), la evidencia propia (498), el nombre del fundacional del puesto de mando (499), las evidencias (500) y las herramientas de lectura (501).<br>[Abrir documento](../../../sf/decisiones/README.md)
{: #src-M13}

**M14 · Decisión «Un parámetro de estilo que pide otro proyecto se dice en una línea y se ofrece abrir una issue en GitHub de la SF» (324)** 6 de noviembre de 2026.<br>[Abrir documento](../../../sf/decisiones/324-2026-11-06-un-parametro-de-estilo-que-pide-otro-proyecto-se-dice-en-una-linea-sin-anotarlo.md)
{: #src-M14}

**M15 · Decisión «La SF no tiene producto piloto» (508)** 29 de noviembre de 2026.<br>[Abrir documento](../../../sf/decisiones/508-2026-11-29-la-sf-no-tiene-producto-piloto.md)
{: #src-M15}

:::

## Anexo A · Documentos | Los demás documentos fundacionales de la SF | Anexo A {#anexo-a}

La SF se cuenta en varios documentos, uno por perspectiva. Este describe el conjunto; los demás profundizan en una parte o la cuentan con una historia.

::: tarjetas 2

### Visión del método

Documento de visión
{: .etiqueta-tarjeta}

El método contado con el caso de LecturaFàcil, de la visión al cierre de una devslice. Escrito el 25 de octubre de 2026, antes del plugin.

[Abrir documento](software-factory.html){: .salto}

### El hombre orquesta

Documento de visión
{: .etiqueta-tarjeta}

El factor humano: una persona que lleva muchos proyectos con agentes y lo que eso le cuesta.

[Abrir documento](hombre-orquesta.html){: .salto}

### Panel de la SF

Documento fundacional
{: .etiqueta-tarjeta}

El mod de estado: qué enseña, qué hace cumplir y qué debe demostrar.

[Abrir documento](fundacional-panel-sf.html){: .salto}

### Puesto de mando

Documento fundacional y visión
{: .etiqueta-tarjeta}

La aplicación prevista para ver y conducir todas las sesiones desde el ordenador, la tableta o el móvil.

[Abrir documento](fundacional-software-factory.html){: .salto}

:::

## Sobre este documento | Su nombre, sus fuentes y su lectura | Sobre {#sobre}

Tres preguntas sobre el propio documento, no sobre la SF, ya decididas: el fundacional del puesto de mando conserva su nombre, las evidencias se quedan como están y las herramientas de lectura valen [[M13]](#src-M13 "Decisiones 496 a 501"){: .ref}.

::: preguntas

### 5 · Renombrar el fundacional del puesto de mando {recomendada=A estado=decidida elegida=B icono=carpeta} {: #p5}

`fundacional-software-factory.md` es el del Commander y se confunde con este, `fundacional-softwarefactory.md`.

Opción A
:   Llamarlo `fundacional-claude-code-commander.md`, en una tarea aparte.

Opción B
:   Dejarlo como está.

Recomendación
:   **A.** El nombre dice lo que es y no cambia nada en esta tarea.

Decisión
:   B: se deja como está (499).

### 6 · Poner al día las evidencias en la web {recomendada=A estado=decidida elegida=B icono=lupa} {: #p6}

Las externas se comprobaron hace un mes, y las de BCG [[E4]](#src-E4 "BCG, vía The Decoder"){: .ref} son secundarias.

Opción A
:   Sí: buscar en la web y ponerlas al día, solo con fuentes primarias.

Opción B
:   No: se quedan como están.

Recomendación
:   **A.** Una evidencia secundaria no sostiene un documento formal.

Decisión
:   B: se quedan como están (500); la de BCG sigue marcada como secundaria.

### 7 · Las herramientas de lectura {recomendada=A estado=decidida elegida=A icono=documento} {: #p7}

Las mismas que en los otros fundacionales: buscador, notas, lectura, fuentes, cabecera, tablas y aviso.

Opción A
:   Valen.

Opción B
:   Cambiar alguna (dila en el matiz).

Recomendación
:   **A.** Son las de los demás fundacionales y ninguna sobra.

Decisión
:   A: valen (501).

:::

## Historial | Historial del documento | Historial {#historial}

| Versión | Fecha | Qué cambió |
| --- | --- | --- |
| 0.1 | 29/11/2026 | Primera versión, con el núcleo, las alternativas, los riesgos y las fuentes. |
| 0.2 | 29/11/2026 | Las siete preguntas, cada una en su sitio, junto a la sección que preguntan. |
| 0.3 | 29/11/2026 | Respuestas del propietario a seis de las siete preguntas (decisiones 496 a 501): sección «Invitación a colaborar», la evidencia propia solo de la cola y git, y las cifras de las evidencias y del repositorio corregidas. Queda abierta la del producto piloto. |
| 0.4 | 29/11/2026 | Respuesta a la pregunta del producto piloto (decisión 508): no hay piloto, y «Qué debe demostrar» no presupone ninguno. |
