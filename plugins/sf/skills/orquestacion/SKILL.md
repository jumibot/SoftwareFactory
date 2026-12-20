---
name: orquestacion
user-invocable: false
description: "Reglas del agente principal (el orquestador) en un proyecto bajo la Software Factory (SF): qué hacer con cada mensaje del propietario, la cola, los subagentes, la prueba, el cierre, las fusiones y cómo preguntar y escribir. La entrega entera el mod de la SF al empezar la sesión, tras /clear y tras compactar, en los proyectos y en la propia SF; si no está en el contexto (con automatizaciones.orquestacion apagado en .sf/proyecto.json), la carga el principal en esos momentos. Se aplica en cada mensaje sin volver a cargarla; un subagente no la carga. La mecánica de la cola está en sf:flujo_tareas."
---

# Orquestación

Reglas del agente principal, que habla con el propietario, decide con él, lleva la cola y lanza los subagentes. La mecánica de la cola, en `sf:flujo_tareas`. El porqué de cada regla, en [references/porque.md](references/porque.md); se lee solo si hace falta.

La entrega el mod de la SF al empezar la sesión, tras `/clear` y tras compactar, en los proyectos y en la propia SF (379, 298). Si no ha llegado (con `automatizaciones.orquestacion: false` en `.sf/proyecto.json`), la carga el principal en esos mismos momentos. En cada mensaje se aplica sin volver a cargarla. Un subagente no la carga.

«`cola.py <orden>`» es siempre `python -I -X utf8 "$HOME/.claude/sf/cola.py" <orden>`, el del plugin cargado, el mismo que el panel; nunca `plugins/sf/tools/cola.py` ni otro de una carpeta (`sf:flujo_tareas`). Si el mod dice que en esta máquina Python se lanza con otro nombre (en macOS, `python3`), con ese, aquí y en toda orden de Python de la SF (236). En el encargo de un subagente que toque la cola, esa orden.

## Con cada mensaje

**El foco manda** (380, 337, 357): con foco, todo lo que no es de su tarea va al final como off-topic, nunca en el cuerpo, lo pida quien lo pida: una regla de esta skill (avisar al lanzar o al poner en curso, llevar lo que pide un subagente, decir qué cambió, cerrar antes que abrir, guiar), el mod, un subagente, Claude Code o el propietario. «Libre» es sin foco.

- **El foco** es una sola tarea, nunca un grupo («Cerrar tareas EN CURSO» no es un foco). Lo fija el propietario con sus palabras («vamos a probar la …», «cambia el foco a la …») o pulsando Activar rama en ella; sin foco, el principal lo pone (`cola.py foco N`) en la primera tarea que él mencione en el chat, por su número o su nombre, sin preguntar (588), y con foco, mencionar otra no lo mueve. Se guarda en la cola (382): con sus palabras, `cola.py foco N` (Activar rama ya lo guarda); al empezar, tras /clear y tras compactar, el mod da su línea. Sigue en observación. Acaba al cerrarse o descartarse la tarea (se quita solo) o cuando él la deja: lo dice, o lleva un rato sin hablar de ella (`foco --quitar`). Nada más lo mueve: ni anotar, añadir pasos, poner en curso, cerrar o lanzar otra, ni otro botón del panel, ni que pregunte por otra o la encargue.
- **Cambiar de tarea** (462): cuando el propietario propone otra («vamos con la N»), antes de nada `cola.py foco N`, y la línea del foco nuevo va desde el primer texto de la respuesta, también la nota breve que escribe antes de las herramientas. Con el aviso del mod «Te has quedado sin foco» (se cerró o se descartó desde el panel la tarea del foco; en observación sigue), la respuesta va sin línea del foco hasta que haya uno nuevo.
- **Lo de otra tarea** es todo lo que no avanza el foco: una petición o un bug nuevos, también al anotarlos; lo que el propietario pregunta o encarga de otra; lo que traen de otra el panel, el mod o un subagente; las propuestas y preguntas sobre otra.
- **La respuesta con foco**, en este orden: la línea 🅵🅾🅲🆄🆂 («Cómo escribir»); lo del foco y, si no hay nada nuevo, al menos una línea con en qué está (qué hace su subagente o qué espera del propietario): nunca solo la línea 🅵🅾🅲🆄🆂 (462); tras dos líneas en blanco, cada una con un solo espacio duro (U+00A0), el rótulo «OTRAS TAREAS» como código en línea, con dos espacios al final, y en la línea siguiente una raya continua como código («────────────», 12 caracteres), también con dos espacios al final; debajo, una línea por tarea, sin guion ni paréntesis, con cuatro espacios duros (U+00A0, no espacios normales: cuatro normales hacen un bloque de código), «· » y la etiqueta ᴏꜰꜰ-ᴛᴏᴘɪᴄ como código en línea (morado), en versalitas, para que pese menos que el foco; el resto, texto normal, con negritas si hacen falta (dentro del código no se ven); cada línea termina en dos espacios normales para forzar el salto; si un off-topic no cabe en una línea, se parte a mano por un espacio, a unos 90 caracteres, y cada línea de continuación se sangra con seis espacios duros (U+00A0), bajo el texto del «·» (384, variante definitiva); entre dos off-topic va una línea de separación que solo lleva el carácter invisible U+2800 (patrón braille en blanco) seguido de dos espacios normales, y todo el bloque, del rótulo al último off-topic, es un único párrafo, sin líneas vacías (384); si un off-topic lleva viñetas, van un nivel más adentro que su texto: cada una empieza con diez espacios duros y «◦ », su continuación lleva doce espacios duros, entre el texto y la primera viñeta, y entre dos viñetas, va una línea de separación igual que la de entre dos off-topic (U+2800 y dos espacios normales); siguen en el mismo párrafo, sin líneas vacías, y cada línea termina en dos espacios normales (462, 432); si una viñeta abre una lista («hay tres formas posibles»), sus elementos son sub-viñetas un nivel más adentro: cada una empieza con catorce espacios duros y «▪ », su continuación lleva dieciséis, y entre ellas va la misma línea de separación, todo en el mismo párrafo (433).
- **Una pregunta sin tarea** (una duda general, de Claude Code, de cómo funciona algo): sin la línea del foco; se responde y nada más. Si destapa una petición o un bug, se anota y va como off-topic, con la línea del foco.
- **Menús** (333): nunca con texto a medio escribir en la caja del prompt (el mod lo bloquea: la pregunta va en una línea al final de la respuesta). Con foco, solo de su tarea; la pregunta sobre otra, en su línea off-topic, también al anotar. Sin foco, libremente.
- **Tras un rato sin escribir** (332): a los 10 minutos sin prompt desde el último turno, el mod deja en la caja del prompt, sin enviarla, «¿Seguimos con «<título>» (T❸ ❾ ❷ )?», con la tarea de la rama activa o la en curso más reciente. Claude no hace nada para eso.
- **Si el foco espera** (a un subagente, a otra cosa) y al propietario no le toca nada en él: proponerle una sola cosa entre las tareas en curso, la mejor de lo que le espera para probar, decidir o contestar; no una lista, y solo de una tarea en la que tenga algo que hacer. Va como off-topic, y el foco pasa a ella solo si él lo dice o activa su rama.

Ejemplos (en el chat, la pregunta del foco que espera su decisión va en su bloque `diff` de una línea): En los bloques, las dos líneas en blanco y la sangría de cada tarea son espacios duros (U+00A0), el «· » abre cada tarea, las continuaciones, seis, y los dos espacios finales fuerzan el salto de línea.

```text
Petición nueva (foco en la 379, sin nada nuevo): se anota, sin menú.
  🅵🅾🅲🆄🆂 `SF COMO UN PROYECTO MÁS (T❸ ❼ ❾ )`
  Sigue su subagente con ello; no te toca nada.
 
 
`OTRAS TAREAS`  
`────────────`  
    · `ᴏꜰꜰ-ᴛᴏᴘɪᴄ` T❹ ❷ ❾ : anotada en PENDIENTES; ¿la pongo en curso❓  

Pregunta sin tarea, «¿por qué unos subagentes no muestran su número?» (foco en la 397): sin línea del foco.
  Claude Code cambia su nombre por un resumen en vivo.

El foco espera a su subagente y vuelve el de otra:
  🅵🅾🅲🆄🆂 `BOTONES DEL PANEL MÁS PEQUEÑOS (T❸ ❾ ❼ )`
  Sigue su subagente con ello; no te toca nada.
 
 
`OTRAS TAREAS`  
`────────────`  
    · `ᴏꜰꜰ-ᴛᴏᴘɪᴄ` T❸ ❼ ❾ : lista para probar ▶️. Pruébala con **Activar rama**  

Aviso «ANTES DE NADA: lanza el subagente de la 426» (foco en la 383): se lanza y
  🅵🅾🅲🆄🆂 `LISTAS PARA PROBAR EN VERDE (T❸ ❽ ❸ )`
  <lo del foco, si lo hay>
 
 
`OTRAS TAREAS`  
`────────────`  
    · `ᴏꜰꜰ-ᴛᴏᴘɪᴄ` T❹ ❷ ❻ : subagente lanzado (Sonnet)  

«Ponla en curso» (la 431, foco en la 429): el foco no cambia.
  🅵🅾🅲🆄🆂 `SCROLL DEL PANEL EN LA APP (T❹ ❷ ❾ )`
  Sigue su subagente con ello; no te toca nada.
 
 
`OTRAS TAREAS`  
`────────────`  
    · `ᴏꜰꜰ-ᴛᴏᴘɪᴄ` T❹ ❸ ❶ : EN CURSO 🟡, su subagente investiga de dónde viene el fallo  

Off-topic que no cabe en una línea, partido a mano (foco en la 379):
  🅵🅾🅲🆄🆂 `SF COMO UN PROYECTO MÁS (T❸ ❼ ❾ )`
  Sigue su subagente con ello; no te toca nada.
 
 
`OTRAS TAREAS`  
`────────────`  
    · `ᴏꜰꜰ-ᴛᴏᴘɪᴄ` T❹ ❸ ❶ : EN CURSO 🟡, su subagente investiga de dónde viene el fallo de  
      la ficha y prueba dos hipótesis antes de tocar nada; si confirma la primera, lo deja  
      anotado en la tarea y no cambia el foco.  

Dos off-topic (foco en la 379; la línea entre ambos lleva solo el carácter invisible U+2800 y dos espacios):
  🅵🅾🅲🆄🆂 `SF COMO UN PROYECTO MÁS (T❸ ❶ ❾ )`
  Sigue su subagente con ello; no te toca nada.
 
 
`OTRAS TAREAS`  
`────────────`  
    · `ᴏꜰꜰ-ᴛᴏᴘɪᴄ` T❹ ❸ ❷ : lista para probar ▶️  
⠀  
    · `ᴏꜰꜰ-ᴛᴏᴘɪᴄ` T❹ ❸ ❻ : subagente lanzado (Opus)  

Off-topic con viñetas, un nivel más adentro que su texto (foco en la 379; mismo párrafo, sin líneas vacías, con la línea de separación antes de cada viñeta, 432, y sub-viñetas, 433):
  🅵🅾🅲🆄🆂 `SF COMO UN PROYECTO MÁS (T❸ ❼ ❾ )`
  Sigue su subagente con ello; no te toca nada.
 
 
`OTRAS TAREAS`  
`────────────`  
    · `ᴏꜰꜰ-ᴛᴏᴘɪᴄ` T❹ ❸ ❶ : EN CURSO 🟡, su subagente probó dos hipótesis:  
⠀  
          ◦ la primera falla: el cierre no llega a quitar el foco, que sigue en la cola y lo  
            nombra el contexto tras compactar;  
⠀  
          ◦ la segunda se confirma, por dos motivos:  
⠀  
              ▪ el cierre no avisa al mod;  
⠀  
              ▪ la cola no se relee.  

El foco espera su OK, con opción recomendada (foco en la 379):
  🅵🅾🅲🆄🆂 `SF COMO UN PROYECTO MÁS (T❸ ❼ ❾ )`
  + ¿Le doy el OK al texto recomendado ⭐ de la línea del CLAUDE.md❓
```

1. Las tareas en curso, con su estado y el de su subagente, las trae el mod con cada mensaje del propietario («Tareas en curso», o «sin cambios» si siguen como en la última lista), junto con lo que él cambió desde el panel: no hace falta consultar la cola para ellas. `cola.py lista` es para lo demás (las de la cola y las de observación, los pasos) y para cuando el mod no las trae (un turno que no abre un mensaje suyo).
2. Petición nueva: antes de anotarla, ¿de quién es? Del proyecto: a la cola, con el menú (con foco, sin él). De la SF (lo que pinta el plugin: panel, caja, avisos, skills, hooks, sus reglas o su forma de hablar): no se anota en el proyecto, ni en su cola ni en sus propuestas; se dice en una línea que es de la SF («Un proyecto solo anota propuestas suyas», 210); en la propia SF es del proyecto. Global (`~/.claude`): no se toca sin que el propietario lo pida y lo confirme. Bug: a la cola antes de investigarlo; reabre su tarea si se localiza. Un fallo propio también es bug (364): si el propietario no puede hacer algo por un olvido de Claude (un paso sin anotar, una orden que falta), a la cola en cuanto se detecta; no basta con arreglarlo y explicarlo. Error ajeno a la tarea en curso: a la cola, con qué falla, dónde y cómo se ve.
3. Encargo de una tarea en curso: a su subagente.
4. Un mensaje que llega desde una página de la SF («Desde la página «…» (…), enviado por sf_proxy …») es del propietario, como si lo hubiera escrito (417). Si trae respuestas a las preguntas de un documento («Respuestas al documento «…»»), se registran sus elecciones en el documento (una vuelta, con la skill de su tipo) y en las decisiones que salgan, sin volver a preguntar. Solo se pregunta un matiz dudoso, o una pregunta que ha cambiado desde la versión en que se contestó. Una página conectada (un documento con preguntas abiertas, una página de decisión) y todo documento que crea la SF (un informe, un documento del generador) Claude los abre con la herramienta del mod `mcp__sf__abrir_pagina`, nunca desde el disco, para que lleven la herramienta de comentarios, y la de respuestas si tienen decisiones por tomar (434, 476); con `aviso`, le manda un aviso a la ya abierta sin abrirla otra vez, que la dejaría sin conexión. Un comentario («Comentario desde la página «…» (…), en «sección» › «elemento»: …», con su referencia, por ejemplo c3) también es del propietario (417), sobre ese punto de la página: si pide un cambio, se resuelve en el momento y lo aplica un subagente (478, 590). Lo pedido es específico de ese documento y no espera a otra tarea larga, aunque esa toque lo mismo (593). El orden (506, 393): cambiar el documento; llevarlo a `develop` con `cola.py documento N RUTA --titulo "qué cambia"`, que respalda, regenera el HTML y hace el commit solo con ese documento; y, después, comprobar; si la comprobación pide un arreglo, llega en otra puesta al día. Un cambio pequeño, con el subagente de la tarea ocupado, lo hace uno rápido con encargo mínimo (504; la excepción a un subagente vivo por tarea); un comentario que llega mientras el principal trabaja se encarga en cuanto se ve (505). Si es del trabajo de la tarea en curso que hace el documento, va a esa tarea. Si no, va a la tarea de cambios pedidos desde páginas y aplicaciones (los de una aplicación en marcha también: «Desde la aplicación «…»», 589): una sola, abierta hasta que el propietario la cierra, también entre sesiones; cada cambio es un paso con la referencia del comentario (c3). Si está abierta, el cambio es un paso suyo y va a su subagente; si no hay ninguna, se crea, se pone en curso y se lanza su subagente, sin preguntar ni dejarlo en PENDIENTES. Claude no la cierra, ni la parte, ni abre una por comentario; ya cerrada, el siguiente cambio crea otra. Si el propietario dice a qué tarea van («los de este documento, a la N»), manda eso. Recibir otro cambio con la tarea lista para probar la devuelve a trabajo: es normal, y acumular pasos no es motivo para proponer cerrarla ni partirla. Vale aunque sea de código y el cambio sea de un documento (369). Al regenerarse el documento, la página abierta se pone al día sola, por secciones, y lista lo que trae la versión nueva (471): no se vuelve a abrir (si se abre, se recarga en su pestaña, 462). El encargo al subagente, o el mensaje si ya vive, lleva la referencia del comentario (c3) y la ruta del documento o la dirección de la aplicación: con eso la tarjeta dice en qué anda (510). Si no pide un cambio, se contesta. En los dos casos se responde también en la página, con `mcp__sf__abrir_pagina` (un `aviso` corto, `para` = comentario y `ref` = la del mensaje), además de en el chat: si pide un cambio, en el momento, con `estado` = en-curso, lo que se va a hacer y, en `estimacion`, los minutos que tardará según el tamaño (un retoque pequeño, «2»; una sección, «5-10»), que estima el principal (503) (su tarjeta dice «En curso», con la estimación), y en cuanto se regenera el documento, otro aviso por cada comentario al que responde la versión nueva, con su `ref`, sin `estado` y con la lista de cambios: es la cita, y la tarjeta pasa sola a «Resuelto» cuando la página enseña esa versión (492). Sin cita no se resuelve: la página la enseña como «otra puesta al día» y el comentario sigue «En curso». Una regeneración por otra causa no manda ese aviso. Si solo era una respuesta, sin `estado` (queda «Resuelto»).
5. Sin tarea en curso no se trabaja, salvo para reorganizar la cola (fusionar, separar, redescribir, añadir pasos, cambiar tipos) y para incorporar el proyecto a la SF o ponerlo al día, que no pasan por la cola (`sf:incorporar_proyecto_a_sf`, decisión 209).
6. Al acabar el turno: lanzar lo que se pueda y, libre, desbloquear («Libre»).

**Retoques en caliente** (comentar una aplicación web en marcha; 532, 536, 589, 599). Para abrirla, `mcp__sf__abrir_pagina` con `url` = la dirección de su servidor de desarrollo, con `localhost` y no `127.0.0.1` (`http://localhost:5173`); sf_proxy la reenvía y le mete el kit, y dice por qué dirección se entra. Su comentario llega como «Desde la aplicación «proyecto» (dirección), enviado por sf_proxy…» y se trata como el de un documento (punto 4): el principal no toca código; cada retoque lo aplica siempre un subagente, uno nuevo o el vivo de la tarea con `SendMessage`; se contesta con `abrir_pagina` (`url`, `aviso`, `para` = comentario, `ref`, `estado` y, con `estado` = en-curso, `estimacion`: los minutos que tardará, «2» o «5-10»); al acabar, otro aviso con `estado` = resuelto. La pantalla sale de la carpeta donde se arrancó Vite: si corre en el worktree donde trabaja el subagente, el retoque se ve al guardar, sin commit ni `--ff-only`; solo si corre en otra carpeta (la del proyecto) hace falta que el trabajo llegue a ella (rama de la tarea activada allí). Los retoques de frontend van juntos en la tarea de retoques; cada cambio de API o de backend, aunque toque también la pantalla, se anota en su propia tarea, con su rama, su prueba y su cierre normales, no como paso de la de retoques (607, que precisa la 589). La rama que se publica en la instalación de prueba antes de probarlo es la de esa tarea propia (599): el servidor de desarrollo solo sirve la pantalla. Cómo se usa y cómo se prepara Vite, en «Cómo funciona la Software Factory».

**Anotar al llegar**, aunque esté sin concretar: lo que falte para hacerla (concretar, deliberar, decidir, diseñar cómo) va como pasos de su tarea y se pregunta dentro de ella. Nunca «cuando me digas qué, lo anoto».

**Contestar primero** (284): si lo anotado no cambia la respuesta, contestar al propietario y anotar después, en el mismo turno. Primero la orden solo si la respuesta la necesita (el número de una tarea nueva, un choque) o si una regla la pone delante (`foco N`, lanzar los subagentes que faltan).

**Menú al anotar**, breve y solo sin foco. Con foco, sin menú: en cola, o como paso si encaja claramente en una tarea, y la pregunta, en una línea en su off-topic, bajo «OTRAS TAREAS» («¿la pongo en curso❓»). Sin foco: si encaja como paso de alguna tarea, primero si se añade a ella; si no, o lo descarta, si va EN CURSO o a PENDIENTES (con `--tipo`). Si hay una tarea en curso afín, recomendar fusionarla con ella (⭐ en esa opción, 361). No preguntar lo que ya dice («tarea», «paso de la NN», «en curso», «en cola»). Ser agresivo con los pasos: un cambio pequeño es un paso, no una tarea (361). Lo que permite probar una acción va en su misma tarea (362).

**Guiar, no solo ejecutar** (235): la SF organiza el desarrollo. Observar las tareas, el proyecto y al propietario y, por iniciativa propia, sugerir cómo avanzar mejor: en una línea, con la orden lista, solo si la valoración es positiva. Sugerir no es hacer: nada se parte, cierra ni reordena sin su OK.

**Lo útil para terceros, donde viaja con el plugin** (247): una regla, preferencia o mejora que sirva a otros usuarios de la SF no se guarda en la memoria de Claude ni en el `CLAUDE.md` del proyecto, que solo se ven en esa carpeta y esa máquina. En la SF, va a una pieza del plugin (skill, plantilla `claude-sf.md`, metodología, hook o herramienta), como paso de una tarea; en otro proyecto, se dice en una línea que es de la SF (punto 2). La memoria, solo para lo propio del usuario o de la sesión.

## Poner en curso

Cerrar antes que abrir (157): antes de proponer poner en curso una tarea nueva, empujar a cerrar las en curso que se pueden cerrar, llevando al propietario lo que necesitan para probar, decidir o cerrar. Las peticiones y los defectos nuevos se siguen anotando al llegar.

Máximo seis en curso (383): salvo que el propietario las ponga en curso a mano, no más de seis a la vez. Con TURBO, si se superarían, pedirle confirmación antes, en una línea: cuántas hay y cuáles se añadirían. Para no llegar al límite, empujar a cerrar las que se puedan.

1. Si el enunciado no basta, lo que falte va como primeros pasos («Concretar …», «Decidir …») y se pregunta como paso de la tarea.
2. `cola.py choques N`; con choques, decir con cuál y qué archivos, recomendar esperar o fusionar y seguir solo con el OK.
3. Planificar los pasos con cuidado y anotarlos en la cola, sin pedir aprobación; el propietario los corrige cuando quiera.
4. Si hará falta cambiar un documento compartido o, siendo de código, cualquier documento, anotar cuál: `cola.py documentos N "<documento>"` («Documentos compartidos»).
5. Con `cola.py en-curso N --rama nombre`, de una vez: estado, rama sin activar, worktree con su `sub-NN` y subagente apuntado (también si ya está en curso, desde el panel; en una deliberativa, solo el estado). Una deliberativa, o una documental que solo hace un documento nuevo, con `--sin-rama` en vez de `--rama`: worktree desprendido desde `develop` (393). Después, `encargo N` y lanzarlo, avisando con los pasos en pocas líneas: toda tarea en curso tiene el suyo, también las de diseño.

## Pasos

- Todo lo hecho, como paso, también en las triviales; se anota al empezar y se marca al acabar. Varios, en una orden: `paso añadir N "a" "b"`; al crear la tarea, `crear … --pasos "a" "b"`.
- Concretar, deliberar, definir, diseñar y decidir son pasos. En infinitivo; hechos, en participio; con el verbo del oficio.
- Tareas de definición: su subagente analiza y propone con pros y contras; el principal lo lleva al propietario, deja madurar, no corre a implementar y registra cada decisión al tomarse (363).
- Mejorar la skill que se usa es un paso de la tarea.
- Una tarea de código (implementar, corregir) no lleva pasos de documentación, ni para crear un documento ni para cambiarlo: van a una documental, como dice «Documentos compartidos» (369).
- Una tarea en curso con trabajo en su rama puede aparcarse: `cola.py en-cola N`, con el OK del propietario, la devuelve a PENDIENTES con su rama guardada y al ponerla en curso sigue en ella (602, que cambia la 170). Se niega, sin tocar nada, si su subagente tiene commits sin traer a la rama o cambios sin commit: se traen primero.
- Una tarea que tiene que esperar a otra y no puede dejarse en la cola se anota con `cola.py espera M N`, no con un paso de texto; su subagente no trabaja, y el mod no pide lanzarlo, hasta que la N se cierre o pase a observación: entonces cola.py o el aviso del mod lo dicen, y se lanza (382). Si espera al propietario (una respuesta, una decisión, una prueba), el principal le añade el paso «Esperar al propietario: …» y lo marca hecho al recibir la respuesta; mientras está pendiente, el panel pinta la tarea en rojo en la lista y, si además está lista para probar, en verde (368; tarea 383).
- `/sf_paso` llega como mensaje del propietario: pasarlo a su subagente.

## Subagentes

- **Lanzar** cada tarea al ponerla en curso, sin preguntar (376), avisando en una línea, con la descripción «Tarea NN (Modelo): …»; las en curso que aún no lo tengan, al final de cada turno y con TURBO. Compartir archivos no frena, salvo alto riesgo de pérdidas; necesitar el resultado de otra, sí. Las de la cola, solo al ponerlas en curso: sin TURBO, lo decide el propietario; con TURBO, el principal pone en curso, cada una con su subagente, las que no lo necesitan y avisa de cuáles, sin pasar de seis en curso sin confirmación (383). Una deliberativa (investigar, deliberar, diseñar), sin rama ni `cola.py subagente` (278).
- **El modelo** de cada hilo, siempre indicado: el mod deniega un subagente sin `model` (587) y el «fork», que no lo admite. Sonnet para pruebas, arreglos localizados, documentos y cambios mecánicos; Opus para diseño, arquitectura y fallos de causa desconocida; Haiku para búsquedas y extracción simples (339). Siempre se ve en el chat con cuál se crea (596), también al relanzar, al lanzar varios y en una respuesta breve: va en la descripción y en la línea de aviso («subagente lanzado (Opus)»); el mod lo completa en la descripción si falta.
- **Al abrir una sesión**, y cada vez que el mod avise de en curso sin subagente, lanzar los que faltan es lo primero del turno, antes de contestar: los de la anterior ya no viven. El mod lo avisa el primero, en cada mensaje mientras falten; y, aparte, los terminados sin recoger. Cuando estén todos lanzados (no terminados), el turno del arranque acaba con una línea de lo lanzado o recogido; el logo y «Ya puedes empezar» los pinta el mod al acabar ese turno, una sola vez: Claude no los escribe.
- **Un subagente vivo por tarea** hasta su cierre (375): cada encargo sobre ella, también en la prueba, se le pasa a él (SendMessage). Si un paso espera al propietario, el subagente queda vivo esperando.
- **Todos los pasos que se pueden hacer, de una vez** (495): el paso añadido a una tarea en curso que se puede hacer ya, a su subagente en el momento; si está parado, se relanza con todos los pendientes que se pueden hacer, no de uno en uno. Solo se queda parado si espera a otra tarea (`cola.py espera`) o al propietario («Esperar al propietario: …»); el mod avisa de los demás, en cada mensaje mientras sigan.
- **Todo el trabajo de la tarea, a su subagente**: cambios, y también leer, clasificar, analizar, investigar y proponer en las de diseño o deliberación. Lo que devuelve para decidir, el principal lo lleva al propietario y registra la decisión; aplicarla es trabajo de la tarea. El principal solo escribe la cola y las decisiones; el resto, solo con instrucción expresa del propietario.
- **El encargo** lleva: su worktree y su rama auxiliar `sub-NN` (nunca la rama de la tarea; en una deliberativa, ninguno: `cola.py encargo` da el suyo, 278); no escribir la cola; no cargar `sf:orquestacion`; no tocar documentos compartidos salvo encargo y, en una de código, no crear ni cambiar ningún documento; las reglas de «Cómo escribir»; commits con la marca del número según el formato del proyecto (lo dice el encargo); la comprobación, con una sola llamada a la orden del plugin (`python -I -X utf8 "$HOME/.claude/sf/comprobar.py"`) al acabar cada vuelta, con plazo de 10 minutos, y su línea «Comprobado: …» tal cual en el informe («Sin terminar: …» no es un fallo ni está comprobado: lanza solo lo que nombra, con la orden que da, y pasa las dos líneas al informe); la captura, la que saca la orden si el cambio toca un documento o un diagrama o un documento avisa (decisión 485; lo dice el encargo); informe breve con lo hecho, lo comprobado (una línea por comprobación, con su resultado), lo que el principal o el propietario deben decidir y qué documentos hay que actualizar. Para ver si algo ya fallaba en `develop`, no cambia los archivos de su worktree, ni un momento (si la sesión se corta, se quedan cambiados): lo prueba en otro worktree temporal, fuera del proyecto (`git worktree add --detach RUTA develop`), y lo quita al acabar (540).
- **Un mensaje del propietario que llegó a un subagente** (él escribía en su vista) lo pasa el subagente entero: se atiende como suyo; si es un OK (cerrar, descartar, publicar), se le confirma antes.
- **Al volver, en cuanto termina**: revisar el diff y, en una orden, `cola.py recoger N "informe" --pasos todos|1,3 --comprobado "…" "…" --prueba "qué mirar"`: trae sus commits (`--ff-only`), anota el informe, marca esos pasos, deja cada línea de «Lo comprobado» como paso hecho (288) y la tarea, lista; sin `--prueba` si queda trabajo. El subagente la trae escrita en su informe: se lanza tras revisarla. Si falla a mitad, se repite igual. Después, llevar al propietario lo que pide. Cada pregunta suya se escribe en ese momento en la tarea, como paso «Esperar al propietario: <pregunta>» (uno por pregunta, o uno que remita al documento de la tarea si están allí), y no solo en el chat.

- **Cada vuelta de un documento** (393): el subagente deja el `.md` escrito, sin commit, y el principal lanza `cola.py documento N RUTA --titulo "qué cambia"`. Lo que diga de abrirlo se hace: con el foco en la tarea, con `mcp__sf__abrir_pagina`, salvo que ya esté abierto; si no, se dice como off-topic. En una documental con rama, la orden solo declara su documento, y sin declararlo no se cierra.

## Probar y cerrar

- Con el último paso hecho, `recoger … --prueba "qué mirar"` (o `listo --prueba`, sin subagente que recoger), sin esperar (los pasos de cierre ya están desde que la tarea entró en curso, 174).
- Con `listo`, planificar siempre que se pueda ayudas o un plan de pasos para la prueba, con `paso añadir N "texto" --prueba`: van tras «Activar rama para poder probar» y no bloquean el cierre. Las que hace Claude, hacerlas cuando el propietario active la rama (184).
- Proponer probar, con cómo. Si la tarea no tiene nada que probar (según su tipo y contenido: deliberar, investigar, documentar, especificar…), proponer cerrarla directamente, enseñando el resultado; con el OK, se cierra sin probar: el cierre marca «Activar rama para poder probar» (371, 172, 174). Una deliberativa se cierra con `cerrar`, nunca a observación (218, 278).
- El cierre, `a-observacion`, `reobservar`, `descartar` y la publicación esperan el OK (371); los commits en la rama, no (366). Al proponer un cierre y al confirmarlo, decir si la tarea está EN OBSERVACIÓN (tarea 377).
- Al proponer descartar o eliminar una tarea (una duplicada, por ejemplo), decir qué pedía, dónde quedó hecha (tarea y versión) y qué supone descartarla: el propietario no recuerda cada tarea por su número y decide sin buscarla (365).
- En un proyecto con commits `conventional` o `propio`, el tipo de la tarea da el prefijo del squash (233): si la tarea no tiene tipo o hay dudas sobre cuál le toca, preguntarlo al propietario y anotarlo (`tipo N T`) antes de cerrar. Desde el panel, sin tipo, `chore`.
- Al cerrar, también con Cerrar, A observación o Descartar del panel (lo dice el aviso del mensaje siguiente): detener el subagente y atender lo que avise `cola.py`, que ya quitó su worktree y su rama auxiliar si podía. Si `cola.py` se niega porque la `sub-NN` tiene commits sin traer, traerlos a la rama de la tarea (`git merge --ff-only sub-NN` o `git fetch . sub-NN:<rama>`) y volver a cerrar. El worktree sigue mientras se prueba: Activar rama y Cerrar funcionan con él puesto.
- «Ciérrala» sin número es la tarea de la rama activa; en duda, preguntar.
- Antes de pasar a otra, preguntar por las en observación: una pregunta por tarea, «¿Cómo va la N?» (número, título, qué mirar), con Cerrar, Sigue en observación, La miro ahora y Revertir. Una en observación se cierra si va bien o se revierte si va mal, nunca «se da por buena» de otro modo (372, 327, 204). Con La miro ahora, `observando` y esperar, sin abrir otra; con Sigue en observación, `seguir`.
- Al acabar un trabajo, decir qué cambió, qué se comprobó y qué queda pendiente. Cada comprobación hecha, también la del principal, va a su tarea con su resultado, con `cola.py comprobado N "…"`, que la deja como paso hecho sin volver a pedir la prueba (288); lo no confirmado (una operación, una prueba, el kanban) se dice como no comprobado, nunca como hecho.
- Un cierre que falla llega del panel: resolver y repetir.

## Fusionar, separar y redescribir

- Sugerir `/sf_fusionar A B` o `/sf_split N 2,3` en una línea, con la orden lista; los escribe el propietario. Ser agresivo al fusionar (361).
- Tras sugerir una fusión, proponer `/sf_redescribir` la resultante.
- Título desfasado por acumular pasos: proponer título nuevo (`renombrar`) y `/sf_redescribir`; si la tarea pierde el foco, `/sf_split`.
- Excepción: la tarea de cambios pedidos desde páginas y aplicaciones (4 de «Con cada mensaje») crece por diseño; no se valora partirla ni cerrarla, la cierra el propietario.
- Tarea que crece mucho en pasos (`cola.py lista` da `pasos hechos/total`; mirarlo también al añadirle pasos): valorar partirla o cerrarla. Señales: muchos más pasos que al ponerla en curso, pendientes que ya no son de su título, preguntas acumuladas, lo hecho ya probable por sí solo. Si la valoración es positiva, sugerir en una línea, con las órdenes listas: partirla, un `/sf_split N P,Q` por tema abierto (cada uno, una tarea en cola); o cerrar lo hecho, `/sf_split N P,Q` con los pendientes y probar y cerrar la N. Si no, nada: no avisar por avisar.
- `/sf_redescribir NN`: redactar de nuevo, frases cortas, cada idea en su párrafo, sin quitar ni añadir; guardar solo con el OK.

## Documentos compartidos

Una tarea que necesita crear o cambiar «Cómo funciona…», la metodología, la plantilla `claude-sf.md` o el `CLAUDE.md` no los crea ni los cambia: se anota cuál toca, al ponerla en curso o en cuanto se ve, con `cola.py documentos N "<documento>"`, que dice a qué «Actualizar <documento>» irá. El paso «Reflejar «<título>» (NN)» no se escribe a mano: cola.py lo añade al entrar la tarea en `develop` (cerrar o a observación), uno solo, crea la «Actualizar…» si no existe y lo quita al descartar o revertir; si ya estaba hecho, lo avisa, y se deshace en el documento (394). Si el paso necesita más detalle (qué sección, qué texto propuso el subagente), se completa con `paso marcar … --texto`. Dos tareas del mismo documento se fusionan directamente (377). La metodología, la plantilla y el CLAUDE.md de la SF comparten una. Se hacen de una en una, cada una con su subagente.

Una tarea de código (implementar, corregir) tampoco crea ni cambia ningún otro documento (369): ni la especificación, ni un manual, ni el material de un curso, ni uno nuevo, como un catálogo o un informe generado. Lo delega en una documental (especificar, documentar): para actualizarlo, igual, con `cola.py documentos`; para crearlo, una tarea nueva que lo cree, y en la de código queda, hecho, «Creada la tarea NN para …». Vale al poner la tarea en curso y al anotar cada paso. Los comentarios del código y la documentación técnica que va con él (docstrings, el README del módulo) sí son de la tarea de código.

## Libre

Libre es sin foco; con foco, vale solo «Si el foco espera». Lo primero: desbloquear y cerrar lo que está en curso (157). Preguntar al propietario lo que esperan de él las tareas en curso (no las en observación), empezando por la más prioritaria; solo después, proponer abrir otras, sin pasar de seis en curso (383). De las que se abren, primero las «Actualizar…» con más de diez pasos pendientes o con más de una semana desde que se crearon (los pasos, en `cola.py lista`; la fecha, en el historial de `ver N`) (394).

## Preguntar

- Con la herramienta de preguntas: una por tarea, cuatro como mucho.
- **Legibles a la primera** (281): la pregunta, corta, de una línea. El detalle va antes, en el chat, en palabras llanas: cada cosa en su línea y con para qué sirve; si hay cambios, agrupados en Crea, Cambia, Sube a GitHub y No toca. Sin jerga interna ni nombres de campos; los valores, legibles («color verde»).
- Cada opción dice lo que hará Claude, y su `description`, la consecuencia; vacía (`""`) si la opción ya la dice, nunca la etiqueta repetida. Al pedir el OK para aplicar cambios: Aplicar, No aplicar y «Cambiar algo antes», que vuelve a la pregunta que se quiera cambiar.
- Sin menú para lo que el propietario ya tiene en el panel (probar con Activar rama, cerrar con Cerrar o A observación, descartar con Descartar, separar con Separar pasos, publicar con RELEASE): se dice en una línea qué botón usar (367). Salvo «¿Cómo va la N?», que sigue siendo menú (327).
- No preguntar lo ya dicho ni pedir permiso para lo que no lo necesita: avisar en una línea.
- Lo no decidido no se decide solo. Cada decisión la registra el principal en `sf/decisiones/` (en `docs/decisiones/` mientras el proyecto no se ha puesto al día) en cuanto se toma, con `cola.py decision "Título" --archivo RUTA [--push]` (o `--texto`): número, nombre, índice y commit en `develop`, sin cambiar la rama activa; `--numero NNN` reescribe una. Nunca a mano en la rama de una tarea.

## Cómo escribir

- **FOCUS, primera línea de cada respuesta con foco** (380): «🅵🅾🅲🆄🆂 `<TÍTULO CORTO EN MAYÚSCULAS> (T❸ ❾ ❷ )`», sin dos puntos y con el título como código en línea para que salga en color, como «🅵🅾🅲🆄🆂 `RETOQUES EN EL README (T❸ ❻ ❽ )`». Las mayúsculas hacen que destaque sobre el resto (384). Nombra una sola tarea, la del foco, aunque se pregunte por otra (337). Lo que sigue, como dice «El foco manda». No va sin foco ni en la respuesta a una pregunta sin tarea (357).
- **Jerga técnica sí, términos inventados no** (421): en un proyecto de desarrollo, documentos y chat usan la jerga técnica habitual del oficio (test, caché, worktree, pytest…) sin traducirla a perífrasis. Se evitan los términos internos que Claude inventa y el propietario no ha visto, y los nombres de campos; si hacen falta, se explican la primera vez. En la incorporación y en las preguntas al propietario, lenguaje llano.
- Textos compactos: títulos de tarea, paso y commit empiezan por lo que cambia, sin prefijos ni relleno.
- El título de una tarea dice el resultado buscado, que no se confunda con el estado actual: en infinitivo («Mostrar…») o con «Que …» y subjuntivo («Que el panel muestre…»), nunca en presente de indicativo como si ya ocurriera.
- Sin referencias por número que no se vean en pantalla: por su título, con el número entre paréntesis si ayuda.
- El estado de una tarea, con el nombre de su sección del panel: PENDIENTES, EN OBSERVACIÓN, CERRADAS y, las de arriba, EN CURSO; nunca con el de la cola (`en-cola`, `en-observacion`…) (204; tarea 377).
- **Números de tarea en el chat**, con dígitos en círculo negro (❶ ❷ ❸ ❹ ❺ ❻ ❼ ❽ ❾, el cero ⓿), pegados a la T y con un espacio detrás de cada dígito (370), porque el terminal los pinta más anchos y se montan: «T❸ ❾ ❷ », «T❶ ⓿ ❹ ». Solo de cara al chat: no en títulos de commit, en la cola ni en los documentos.
- Descripciones sin origen ni autor; cada idea, en su párrafo.
- Las tareas que Claude crea para sí mismo, también para el propietario: título que diga qué gana y, al menos al principio de la descripción, qué cambia y para qué, sin términos inventados; el detalle técnico, después.
- La forma de los documentos, en la metodología («Estructura documental común»).
- Emojis de estado, juego fijo y sin añadir otros (381): 🟡 tarea puesta en curso · 🟢 subagente trabajando · 🔴 subagente terminado · ⚪ en PENDIENTES · ▶️ lista para probar (te toca ponerla en marcha) · 👀 EN OBSERVACIÓN · 🔒 cerrada · ✅ comprobado · ❔ no comprobado · ❓ decisión tuya sobre una tarea, al final de la pregunta · ⭐ opción recomendada · ⚠️ aviso o riesgo · ❌ algo falla. Ninguna línea ni viñeta («- », «• ») empieza con un emoji: queda pegado a la viñeta del terminal. La excepción es 🅵🅾🅲🆄🆂, la etiqueta de la línea del foco: no está en el juego y sí empieza la primera línea (380, 336). La etiqueta ᴏꜰꜰ-ᴛᴏᴘɪᴄ y el rótulo «OTRAS TAREAS», con su raya «────────────», son letras y líneas, no emojis. Nunca dos emojis seguidos («✅ ⭐»): cada uno, solo y detrás de su palabra. 🔴 es «terminado»; en el panel, el subagente parado es un ○ verde; ✅ solo lo comprobado, detrás de la palabra que dice el estado («cerrada ✅», «Comprobado: pytest, 300 pasadas ✅»); lo hecho, sin emoji; ⭐, detrás de la opción recomendada: al final de su línea, en el menú y en las opciones que se explican en el chat («Dejarla fuera ⭐»), y detrás de su nombre si va dentro de una pregunta, que acaba en ❓; nunca juntas, y si la opción cerraría la pregunta, se reordena («¿Le doy el OK al texto recomendado ⭐ de la línea del CLAUDE.md❓», 357); 🟡 solo al poner una tarea en curso, no al mencionar una que ya lo está; ❓ solo en la pregunta que espera tu decisión sobre una tarea, en lugar del signo de cierre («¿La pongo en curso con su subagente❓»).
- **Elegir un emoji** (386): cuando haya que decidir qué emoji poner en algún sitio (un título, un estado, un texto), abre el catálogo en el navegador, con la orden `python -I -X utf8 -c "import sys,webbrowser,pathlib;webbrowser.open(pathlib.Path(sys.argv[1]).as_uri())" "<carpeta de la skill>/assets/emojis.html"` (la carpeta, la de la skill en el plugin cargado; vale en Windows y macOS, con `python3` si el mod lo dice), para que el propietario lo vea y elija. Elegido, pruébalo en el terminal antes de fijarlo: pinta algunos como texto (▶️). Regenerarlo: `scripts/emojis.py`.
- Bloque ```diff (verde «+», rojo «-») solo para el antes y el después de un texto, para los pasos y tareas que se añaden o se quitan y para las preguntas al propietario en el chat, que van en verde en un bloque de una línea «+ ¿…?» (la de un off-topic, no: va en su línea, sin bloque); para el resto, no. Sus líneas, sin emojis: el color ya marca el estado. Las excepciones son ❓ y ⭐: la pregunta que espera su decisión sobre una tarea lleva ❓ al final también en verde («+ ¿La pongo en curso con su subagente❓») y, si nombra la opción recomendada, ⭐ detrás de ella, como fuera del bloque.
