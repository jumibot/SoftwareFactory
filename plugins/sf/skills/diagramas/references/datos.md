# Datos del generador

Formato de `scripts/generar_diagrama.py`. Una clave por línea; las secciones, con una entrada sangrada por línea (una clave repetida es un error); `#` empieza un comentario. Un ejemplo por tipo, en `assets/ejemplos/`.

## Antes de dibujar

Lo que fijan los pasos 0 y 1 de `SKILL.md` (decisiones 385 y 387), por escrito al principio de los datos, para que el generador y el comprobador lo usen:

```text
objetivo: Qué tiene que entender o decidir quien lo mira, en qué documento y en qué punto.
concepto: El concepto en dos o tres frases llanas.
puntos-clave:                      # una frase cada uno | dónde se ve: nodo o zona (una caja que lo resume vale), «a > b», «a > b > a» (un bucle: cada tramo, por un camino del dibujo)
  Un fallo vuelve a lanzar lo ya pasado. | pruebas > repetir > pruebas
modulos-clave: vuelta, pruebas, repetir   # los nodos o zonas que tienen que estar; las carpetas, solo de estos
interconexiones-clave:             # las conexiones (o bucles) que tienen que estar
  pruebas > repetir > pruebas
decisiones: repetir               # los pasos del concepto que son decisiones (dec, con su pregunta): cada «si …»
actores: subagente, orden          # quién actúa; con más de uno, el primer paso dice cuál y luego donde cambia
glosario:                          # cinco a diez términos importantes: término | qué es (423); inspira, no obliga (426)
  orden | la herramienta que selecciona, lanza y resume los tests de la vuelta
compara-con: otro.diagrama         # opcional: va al lado de otro, los dos en vertical; avisa si cambian el tipo, las cajas, la forma o el glosario
antes: viejo.diagrama              # opcional: se rehace; mismos pasos, flechas, bucles y etiquetas que él
fijo: pasos, flechas, bucles       # opcional: qué compara «antes:», por ids (por defecto, eso, las decisiones y las etiquetas)
```

### Lo que hay que tener claro antes de concretar

Quien decide un diagrama, muchas veces el mismo agente que escribe el documento, escribe antes, en prosa y con sus palabras, el objetivo, el concepto, los puntos clave, los actores, el glosario y lo exterior (decisiones 447 y 448), y luego lo pasa a estas claves. Esa prosa es la petición del dibujo y va en su propio archivo, `<carpeta del documento>/diagramas/<nombre>.peticion.md`, con una sección por cada cosa (Objetivo, Concepto, Puntos clave, Actores, Glosario, Exterior y Dudas); el `.diagrama` sale de ella y no la cambia. Lo exterior son los actores externos (una persona, como en los casos de uso, o un sistema que no es el foco del concepto) y lo que cruza el borde del sistema: las entradas que llegan de fuera y las salidas que van fuera. No es caja ni carpeta: cada entrada o salida es un punto de fuera, una bolita con su flecha directa a su caja, con su etiqueta y, si se sabe, quién la origina o la recibe. Se identifica antes de concretar y es dato: el generador no lo deduce de una zona ni de unos nodos. Lo que no se tenga claro no se supone: se dice (y se pregunta a quien encargó el trabajo, si se puede) antes de dibujar. Cada condición del concepto se escribe para que el sí siga el flujo: «¿Va bien?», con el sí hacia lo que sigue y el no hacia la rama. También vale la decisión centrada entre sus dos salidas, al mismo nivel (decisiones 466 y 473). Si el camino recto es el del no, el generador lo avisa; con las dos salidas centradas, no. No es un error.

```text
exterior:                          # lo de fuera (447): un punto de fuera (un id nuevo, que no es caja) y su caja
  pide > recibe: LO QUE PIDE | quien=Persona_que_lo_usa | persona   # una entrada: de fuera a la caja que la recibe
  entrega > sale: LO QUE SALE | quien=Otro_sistema | sistema        # una salida: de la caja a fuera
```

Una entrada va como `fuera > caja: ETIQUETA | marcas` y una salida, como `caja > fuera: ETIQUETA | marcas`, con un id propio para su punto de fuera (puede llevar ficha). Las marcas, las de una flecha (`linea=`, `discontinua`…) y, opcionales, `quien=` (quién la origina o la recibe; `_` por espacio) y `persona` o `sistema` (por omisión, sistema): una persona lleva un icono de persona junto a su bolita y su nombre; un sistema, solo el nombre. En un proceso o unos estados, el generador lo dibuja por niveles (SKILL.md, paso 4b): cada punto de fuera, una bolita sólida sin caja ni carpeta, en su fila (vertical) o su columna (horizontal), las entradas al principio y las salidas al final, anidadas para no cruzarse; su flecha, directa, con la etiqueta cerca de su salida (446); con la carpeta de su caja cerrada, hasta su borde, y abierta, hasta la caja; lo que salta filas, por la derecha; quien está detrás, junto a la bolita. Cada vista lo verifica y el comprobador da error si una bolita no tiene su flecha. En los demás tipos, aún no: lo lee, lo comprueba y avisa, sin fallar.

Antes de dibujar, errores de lo concretado (decisión 428): una caja en dos carpetas que no van una dentro de otra, una carpeta vacía, `inicio` a una zona; una decisión con menos de dos salidas, aviso. Errores: un punto clave sin dónde o que no aparece, un módulo o una interconexión clave que no aparecen, una carpeta que no es un módulo clave y lo que cambie respecto a `antes:`. Sin objetivo, concepto o puntos clave, un aviso; con `--exigir`, un error. El comprobador mira que cada punto clave se vea en el dibujo; con las carpetas cerradas al empezar, cuenta como visible si se ve su carpeta; el glosario no se le exige: ni términos sin usar ni palabras de fuera (decisión 426). Avisos de los rótulos (decisiones 422 y 423): un paso sin verbo y objeto o con un modo («a ojo») en su lugar, el actor que no se dice o que va en cada título, un rótulo que no habla de su id, un bucle que no dice cuándo acaba, una rama que no vuelve sin decir en qué acaba, una etiqueta que explica en vez de decir lo que pasa y la discontinua con dos sentidos; y de la estructura: un bucle que vuelve desde una acción, un paso que es una condición («si …», «tras cada …») sin ser decisión y un proceso o unos estados sin `inicio > id`; y de lo que sobra (387, criterio): más de ocho cajas con objetivo («¿la versión más simple?») y un código o una cifra en un nombre o una etiqueta (a la ficha). Error: un paso de «decisiones:» que no es `dec`. Aviso: una marca de colocación obsoleta (`lado`, `izquierda`, `salida`, `una-columna`, `anillo:`, `columnas:`, `orientacion=`), que se ignora. El comprobador da error si una flecha se sale del dibujo (queda cortada) o su etiqueta queda a más de 16 de ella, y avisa si la de una salida de una decisión queda lejos de la decisión. `--lectura` da el encargo de la lectura en frío, con el dibujo en texto (`lectura-en-frio.md`).

## Datos

```text
tipo: estados                      # estados, proceso, arquitectura, piezas, secuencia o fases
titulo: Ciclo de vida de un pedido
descripcion: Una línea; salta si hace falta, nunca se corta.
pie: TIENDA · PANEL | LOS PEDIDOS          # izquierda | derecha (opcional)
foco: curso                        # el nodo destacado
opciones: carriles, cajas=plegadas  # opcional; ver abajo
nodos:                             # en la secuencia, «actores:»
  pend: Recibidos | sin pagar
  cerr: Entregados | en casa | fin
  desc: Cancelado | sin botones | salida
flechas:                           # en la secuencia, «mensajes:»
  inicio > pend
  pend > curso: PREPARAR
  curso > pend: sin existencias | claude
  curso > cerr: ENTREGAR             # en estados, sin color: verde
  curso > desc: CANCELAR | rojo
notas:                             # lo que vale desde varios estados
  DESDE EN REPARTO O ENTREGADOS: la tienda lo reabre → En preparación
zonas:                             # cada zona, sus nodos en el orden en que se colocan (una cadena, en serpentina)
  oficina: OFICINA | cat, pub | El catálogo y lo publicado
fichas:                            # una por nodo, con su resumen y sus líneas
  pend: En la lista, sin pagar.
    - PREPARAR: pagado → En preparación
    - BORRAR (rojo): → fuera de la tienda
    - claude: lo reabre → En preparación
recorrido:                         # opcional: el replay, paso a paso, con el porqué de cada uno
  pend: El pedido espera en la lista, sin pagar.
  pend > curso: Al pagarlo empieza la preparación.
```

- **Nodo**: `id: Nombre | detalle | clases`. Clases: `accion` (una acción fuera del camino que cambia algo: píldora con borde morado; con eje, a la izquierda salvo con `lado`), `nuevo` (lo que cambia: «Solo lo nuevo» lo deja a la vista; también como marca de flecha), `previsto` (lo que aún no existe: discontinuo y en gris; también como marca de flecha), `lado`, `izquierda` y `salida` (obsoletas, decisión 428: la colocación es del generador, que deduce de las flechas lo que va al lado; las ignora con un aviso), `final` (anillo de fin, sin caja), `fin` (estado final con su marca), `dec` (decisión, hexágono), `externo` (borde discontinuo), `chip=TIPO` (con `opciones: chips`; en la ficha del HUD sale siempre, como tipo encima del nombre). Las clases van separadas por `|` o por espacios (`externo lado`).
- **Flecha**: `de > a: ETIQUETA | marcas` o, sin etiqueta, `de > a | marcas`; las marcas, separadas por `|` o por espacios (`flujo discontinua`). El generador no da color ni estilo por su cuenta: lo dan los datos de cada flecha. Marcas:
  - **Color de la etiqueta**: `color=X` o `X` sola; **color de la línea** (y de su punta): `linea=X`. Colores: `acento`, `segundo` (los del tema), `gris`, `verde`, `rojo` y `morado`. `principal` es `linea=acento`.
  - **Flujo**: `flujo` marca las flechas que llevan el concepto que fluye (`SKILL.md`, «Flujos que se leen de un tirón»): en el acento y más gruesas, las principales; `principal` solo colorea la línea.
  - **Estilo**: `cursiva` (la etiqueta en la cursiva de escena), `discontinua` (la línea), `vuelta` (discontinua y, entre vecinas hacia atrás en la fila horizontal, por encima). `claude` es un atajo de estilo: `cursiva` y `vuelta`.
  - `estado=X` (secuencia: el estado al que pasa).
  - El ejemplo de estados pide en sus datos el verde de sus botones (`| verde`) y la marca `claude` en lo que hace Claude.
- **Eje con entradas** (proceso y estados, decisión 326): lo que el generador pone al lado (una entrada, una rama, la vuelta de una ida y vuelta entre carpetas) va así: la vertical pone el camino en una columna y cada nodo de al lado en la suya, a la altura de su ancla: el primer nodo del eje al que se une o, si no hay, el de la otra columna. Su flecha va recta y corta. Los de al lado sin ancla se apilan en su columna, en el orden de los datos (el control encima de las entradas, por ejemplo). Un origen con tres flechas o más a una misma columna de al lado reparte en bus: un tronco por fuera de la columna y ramas cortas. Cada zona es un marco alrededor de sus nodos, estén en la columna que estén; las vueltas van por un carril a la derecha, por fuera de todo. Los nombres se parten en dos líneas (una ruta, tras una barra); si aun así no cabe, es un fallo de la skill.
- **Caja con acento**: `foco: id` arriba o la clase `foco` en el nodo. `inicio > id` pone el punto de inicio (a la izquierda de la fila si cabe).
- **Recorrido** (replay): un paso por línea, en el orden de la historia: `id: porqué` ilumina un nodo y `de > a: porqué` una flecha de «flechas:». El porqué, una o dos frases con lo que pasa y por qué, que el dibujo no dice; sin él, el paso enseña la ficha del nodo. La figura gana el botón «Recorrer paso a paso» (`references/interaccion.md`).
- **Nota**: `CABECERA: texto`, con la acción primero («DESDE EN REPARTO O ENTREGADOS: Devolver → Recibidos o fuera de la tienda»). Recuadro tintado sin borde; en la horizontal, en el hueco a la derecha de las salidas si cabe en las cuatro variantes y con el tamaño amplio; si no, y en la vertical, debajo, en su propio `<svg>` del mismo ancho (y otro de 240 para ponerlas al lado). Se dibujan los tres tamaños y se ve el del ajuste. La cabecera salta de línea si no cabe.
- **Carpetas por niveles** (proceso y estados con zonas, decisiones 435 a 446 y tarea 483): la figura se dibuja por niveles (SKILL.md, paso 4b), con una vista con las carpetas cerradas, una por cada combinación de abiertas (con más de cinco carpetas, cada una sola) y «todo», todas abiertas. Abrir una no mueve las demás ni su pestaña, y cada flujo va por el lado de su carril. Cada zona es una sola carpeta. `anillo:`, `columnas:` y `opciones: una-columna` son obsoletas (decisión 428): el generador las ignora con un aviso. Si una combinación no cabe en la vertical, es un fallo de la skill; la horizontal va vista a vista: la combinación que no cabe se ve en vertical, y si alguna pasa del ancho de la figura, van todas con scroll. Empieza con las carpetas de más de un elemento abiertas y las de uno solo, cerradas (decisión 597); `desplegada` o `plegada`, un campo más de la zona (`control: CONTROL | pac, prog | Programa los eventos | plegada`), lo cambian en la suya, y `opciones: abiertos` o `cerrados`, en todas. Con más de cinco carpetas no hay vista de cada combinación: si se abre más de una, todas. Una flecha a una zona llega a su carpeta, abierta o cerrada.
- **Ramas laterales** (proceso y estados): una caja que solo se une con un paso que no es el de antes va al lado de ese paso si así se lee mejor (el generador dibuja las dos y mide; en la horizontal, en la segunda fila). Lo que sale del camino y acaba fuera de él (la rama de una decisión que no vuelve) también. Lo deduce de las flechas: no hay marca en los datos.
- **Caja suelta** (arquitectura y piezas, tarea 491): una caja sin zona va al lado de la caja con la que se une, a su altura y fuera del marco de su carpeta, en horizontal y en vertical, con sitio para la etiqueta de su flecha. Unida a varias, junto a la que deje el dibujo con menos cruces (a igualdad, la de más flechas y la primera en los datos); varias sueltas de la misma carpeta, una debajo de otra; una que solo se une con otra suelta, con ella. Si no cabe (en la vertical, 400 de ancho) o se lee peor, o si no se une con nada, va al final. En la vertical, la que abre el diagrama se queda encima de todo. No hay marca en los datos.
- **Orden** (decisión 428): el generador ordena las carpetas y, dentro de cada una, las cajas por las flechas (la ida antes que la vuelta; un ciclo, desde `inicio`); el orden en que se escriben las zonas y los nodos solo desempata donde las flechas no deciden, y una zona nunca se parte.
- **Zonas dentro de zonas**: una zona nombra otra por su id (`motor: MOTOR | cad, d` y `cad: CADENA | a, b, c`). La de dentro es una carpeta dentro de la de fuera, con su nombre en la pestaña y el fondo suave de su cauce, en todos los tipos (opción B del propietario): en el eje y en los bloques, si en su marco no cae ninguna caja de fuera; en la columna, si sus nodos van seguidos en el camino; en la rejilla de arquitectura y piezas, en su propio trozo de la banda o de la columna, o en su fila. Si no hay sitio para la pestaña sin que la cruce una flecha, su nombre va de cabecera sobre su primer nodo. La fila horizontal del proceso y de los estados no dibuja zonas: si una es un punto clave, la figura se queda en vertical. Una zona va dentro de una sola.
- **Carriles** (`carriles:`, decisiones 437 y 439): entre dos carpetas, un solo carril por sentido, que agrega sus flujos; su etiqueta describe lo que pasa. La descripción es de lo concretado: `control > voces: EVENTOS A LAS VOCES`, con los ids de dos carpetas de primer nivel (o de un nodo fuera de ellas) entre las que va algún flujo; si no la trae, el generador la compone con las etiquetas de sus flujos, sin inventar, y sin etiquetas dice cuántos. Con varios flujos, también cuántos si cabe («EVENTOS A LAS VOCES · 4 flujos»). La etiqueta va junto a su carril, en varias líneas si hace falta; el dibujo solo crece, lo justo, si ni así cabe (decisión 440). El detalle de cada flujo, dentro de las carpetas.
- **Qué hace cada carpeta** (decisión 440): un tercer campo de la zona, `control: CONTROL | pac, prog, cola | Programa los eventos del paciente`. La carpeta cerrada lo enseña en las líneas que pida y, debajo, en su propia fila, cuántas cajas lleva; sin él, al concretar sale un aviso de datos, y no se inventa.
- **Flecha a una zona** (decisión 420): lo que actúa sobre varias cajas a la vez apunta a la zona que las lleva (`acc > cadena`, con el id de la zona) y la flecha llega a su carpeta, a la altura de su centro; una zona de dentro a la que llega una flecha se dibuja como carpeta, con su nombre en la pestaña. Sus pasos van seguidos en una columna. En arquitectura y piezas, la flecha se enruta a su paso de en medio y se corta donde entra en la carpeta. Donde no hay carpetas (la fila sin bloques, la columna), la flecha llega a su paso de en medio. `corchetes:` es un error: se usa una zona.
- **Completo**: `opciones: completo` deja en informativo el aviso del presupuesto (9 nodos y 12 flechas, una recomendación), para un diagrama que tiene que estar entero.
- **Cauces**: `cauce=X` en una flecha dice qué viaja por ella (audio, control…; `_` por espacio). El cauce de las flechas `flujo` va en el color del camino (acento); los demás, en segundo, morado, verde y gris, por orden (una `linea=` de los datos manda). Con dos cauces o más, la figura lleva su leyenda bajo la cabecera: una raya de cada color con su nombre.
- **Fichas**: cada línea, `- texto`; `- CABECERA: texto` la pone en negrita (`(color)` tras la cabecera le da color), `- claude: texto` en cursiva y `- codigo: texto`, una orden, una ruta o un nombre del código, en mono.
- **Opciones** (decisión 302): casillas, encendidas por defecto tarjeta, color (los colores de los datos), estilos (su cursiva y su discontinua), notas, foco, resaltado, fichas y regla, y apagadas carriles, chips, recuento y letra; se apagan con `sin X` y se encienden con `X`. Selectores, con su valor por defecto primero: `cajas=plegadas|desplegadas|acordeon`, `forma=redondeada|croqueta`, `borde=fino|ninguno|grueso`, `fondo=papel|ninguno|tintado`, `orientacion=` (obsoleta en los datos, decisión 429: la orientación es del generador y del lector, que la cambia en la herramienta), `antetitulo=oculto|encima|lado`, `titulo=sans|serifa|serifa-p|mono|oculto`, `desc=linea|completa|corta|oculta`, `pie=dos|izquierda|derecha|centrado|oculto`, `ayuda=encima|debajo|discreta|oculta`, `recorrido=segundo|acento|grueso`, `lienzo=papel|ninguno|tintado` (fondo del diagrama; en la herramienta, claro, sin fondo o tintado, como `fondo` y `fondo-nota`), `grosor=fino|normal|grueso`, `punta=llena|abierta|ninguna`, `esquinas=redondeadas|rectas`, `recuadro=sin|fino|barra`, `fondo-nota=tintado|papel|ninguno`, `tamano-nota=normal|compacto|amplio`, `lugar-nota=hueco|debajo|lado` y `cabecera-nota=mono|negrita`. Quedan en la figura (`d-no-X`, `data-d-X`) y la herramienta «diagramas» del documento las cambia; carriles y chips solo existen si los datos los piden.
- **Croqueta que no cabe**: si la vertical en croqueta no cabe (es más ancha) y la redondeada sí, esa variante usa el dibujo redondeado (`data-forma-dibujo`) y se avisa.
- **Orientación**: la vertical siempre; la horizontal, con sus carpetas como en la vertical (decisión 431). Si pasa de 960, se dibuja al ancho que pide y se ofrece igual, con scroll lateral dentro de la figura (la página no se desliza ni el dibujo se encoge); entonces la figura empieza en vertical y la horizontal se ve al elegir «Horizontal». El comprobador la mide así: sin error por su ancho, sí por solapes, cruces o lo que falte. Si no sale ni así (más de 4000, o una flecha cruzaría una caja), avisa y deja solo la vertical (también por variante); la figura lo apunta (`data-sin-h`) y, si se elige «Horizontal», dice «No cabe en horizontal a este ancho: se ve en vertical». En la fila horizontal, las cajas llevan un mismo ancho si cabe y las flechas entre vecinas van rectas si su etiqueta cabe entre las cajas; si no, en arco por encima (la ida) o por debajo (la vuelta). Con la letra de diagram-design, las del ejemplo de estados van todas rectas. Si una etiqueta o un nombre no caben, para y dice cuál acortar.
- **Fases**: en vertical, una por fila, con su detalle entero (una o dos líneas). En horizontal, una línea con los textos de cada fase centrados en su punto, encima y debajo, alternos. Con una sola fase, o si un texto no cabe, solo la vertical; el aviso dice por qué.
- Grosores y letra: los de diagram-design (`references/estilo.md`).

## Esquemas

Red, infraestructura y sistemas de información (tarea 550): `tipo: red`, `infraestructura` o `sistemas`. Los datos no llevan coordenadas: dicen qué hay y qué se une; la colocación, el trazado y el plegado son del motor de la página (`assets/esquemas.js`). `scripts/esquemas.py datos.diagrama` los valida sin dibujar. Un ejemplo de cada tipo y de cada vista en `assets/ejemplos/` (`red*.diagrama`, `infraestructura.diagrama`, `sistemas*.diagrama`).

```text
tipo: red                          # red, infraestructura o sistemas
vista: tecnica                     # red: tecnica, topologica, logica o flujo; sistemas: negocio o caso; infraestructura: tecnica
titulo: … | descripcion: … | pie: …
foco: nat                          # la caja destacada
objetivo: … | primero: … | fondo: …   # una clave por línea (ver «Objetivos»)
puntos-clave:
  El navegador solo ve la NAT. | nav > nat
flujos:
  web: Abrir la aplicación | Del navegador a la NAT, y de ahí a la máquina
plegadas: docker, pc               # opcional: lo que empieza plegado, además de lo que dice la regla
vistas:                            # opcional, en la primera: las otras vistas del mismo sistema, cada una en su archivo
  topologica: red-topologica.diagrama
regiones:                          # de arriba abajo, de fuera adentro; cada una, una banda con su frontera
  casa: Red de casa | 192.168.1.0/24 | contiene=pc
zonas:                             # lo que contiene algo: un equipo, una máquina, un compose
  pc: Equipo de desarrollo | 2 programas | icono=equipo | contiene=nav, ide
nodos:
  nav: Navegador | del equipo | icono=navegador
  router: Router de casa | icono=enrutador | frontera=inet/casa | reglas=salida a Internet
  nat: NAT | nat | frontera=casa/nat-red | reenvios=8443 → 443; 5173 → 5173 nuevo
flechas:
  nav > nat: :8443 | flujo=web
```

### Objetivos

Lo que se fija antes de dibujar (decisiones 594 y 595), en la cabecera de los datos. En los esquemas, sin uno de ellos, o con uno vacío, **no se genera**; en los demás tipos, vacío tampoco se genera y, si falta, se avisa (`--exigir` lo hace obligatorio).

| Clave | Qué dice |
|---|---|
| `objetivo:` | La pregunta que contesta la figura y quién la hace |
| `primero:` | Qué se ve primero |
| `puntos-clave:` | Una frase por línea y dónde se ve: `frase \| id, a > b` |
| `flujos:` | Una línea por flujo: `id: Nombre \| de dónde a dónde va \| color=… o fondo`. La topológica no tiene flujos |
| `fondo:` | Lo que está para situarse |

- **Flujos**: cada flecha dice el suyo (`flujo=id`). El color lo pone el motor, por orden (segundo, acento, morado y verde; `color=` manda); `fondo`, en gris. Los pasos se numeran solos, en el orden de las flechas: 1, 2… en el primer flujo, A, B… en el segundo y a, b… en el tercero; ni los de fondo ni la `vuelta` de una pregunta llevan número.
- **Leyenda de los flujos**: sale solo con dos flujos o más (con uno no distingue nada), salvo en la vista sencilla si explica algo más, como un router funcional. `leyenda: no` la quita siempre. Los `flujos:` siguen siendo obligatorios: sin leyenda, su nombre queda para la lectura en frío y para el lector de pantalla, y no queda hueco ni raya.
- **`reparte: id`**: la pieza o la carpeta que reparte; tienen que salir de ella, o de lo que contiene, dos caminos o más.
- **`fichas:`**, `id: texto`, con líneas `- …` debajo: lo que cuenta la ficha al pulsar la pieza; sin ella, su nombre y su dato.
- **`opciones:`**, separadas por comas: `plegado` o `desplegado` (toda la figura; si no, la regla de abajo), `botones` («Plegar todo» y «Desplegar todo») y los ajustes de las figuras (`forma=croqueta`…). El pie solo se ve si se escribe `pie:`.

**Cómo empieza** (decisión 597): plegadas las cajas que no contienen nada y las carpetas con un solo elemento; las demás, desplegadas. `desplegada` o `plegada` en una carpeta lo cambian.

- **Entrada**: `id: Nombre | dato | marcas | clave=valor`. El dato es lo que acompaña al nombre (el rango de una red, la IP de una máquina, la línea de detalle de un nodo).
- **Norma de las etiquetas**: desplegada, la cabecera de una región, una zona o un equipo va en mayúsculas con su dato («RED NAT · 10.0.2.0/24»); plegada, el nombre como se escribe y, debajo, como mucho una línea con el dato clave (`dato=` lo fija; si no, el de la red o la máquina, las reglas de un equipo o cuántos reenvíos tiene la NAT; un nodo, sin línea). Las flechas que el plegado lleva a la misma pareja se funden en una y juntan sus etiquetas («:8443 · :5173»).
- **Iconos** (`icono=`), los 27 de `assets/esquemas-iconos.svg`: equipo, servidor, enrutador, conmutador, wifi, modem, balanceador, proxy, cortafuegos, puerta (NAT), red, routerf (router funcional), segmento, nubered; vm, contenedor, servicio, api, endpoint, terminal, navegador, correo; bd, almacen, nas; usuario, nube.
- **Marcas**: `externo`, `previsto` y `nuevo` (discontinuo), `foco`, `funcional` (router funcional, con `nota=`), `mono` (el dato en mono), `plegada`, `desplegada`; en una región, `sin-frontera`; en una zona, `discontinua` (en la topológica, siempre).
- **Qué es cada nodo**: `frontera=arriba/abajo`, un equipo sobre la frontera entre dos regiones seguidas (decisión 564); `sobre=zona`, montado en el borde de abajo de una zona; `nat` con `reenvios=` (cada uno «origen → destino», los nuevos con « nuevo»), la NAT con una casilla por reenvío sobre su frontera o, montada en una zona, un equipo con sus reenvíos (decisión 569); `segmento`, una red como línea (topológica); `nube`, Internet como nube; `reglas=`, la línea de un equipo; `lineas=img nginx:1.27; vol datos foco; proc nginx`, lo de dentro de un contenedor (con ` foco`, destacado). En la vista de flujo, cada nodo es una pieza: su icono grande y, al lado, su nombre y su frase.
- **Flechas**: `de > a: ETIQUETA | marcas`; marcas `principal`, `nuevo` o `previsto`, `enlace` (sin punta; en la topológica, todas), `vuelta` y `discontinua`. `flujo=id`, el flujo al que pertenece; `si=condición`, la de ese camino, que se pone junto a su destino; `corta=` y `si-corto=`, lo mismo para el dibujo estrecho (vacío, nada). En una pieza, `corto=`, su dato en el estrecho. « // » parte la línea. La etiqueta, 14 caracteres como mucho (en la vista de flujo, una frase llana); en la de flujo, la de negocio y el caso de uso, sin IP ni puertos (se avisa).
- **Pieza suelta** (por niveles, tarea 491): la que no está en ninguna zona y tiene otras piezas entre ella y la que se une con ella va al lado de esta, a su altura y fuera de su carpeta, una a cada lado como mucho; con la carpeta plegada, al lado de su icono. Si ya la tiene enfrente, en el nivel de encima o en el de debajo, o no cabe en su fila, se queda en su nivel.
- **Errores**: un objetivo que falta, una flecha sin flujo o con uno que no está, un flujo sin flechas, un punto clave que no dice dónde se ve, un `reparte:` del que no salen dos caminos, un id repetido, un icono que no existe, algo en dos sitios, zonas en círculo, una frontera que no es entre dos regiones seguidas o con el equipo dentro de una de ellas, `sobre=` que no es una zona, `reenvios=` sin `nat`, regiones en la vista de flujo o en el caso de uso, una región vacía que se pide plegada. **Avisos**: una zona vacía, una NAT sin reenvíos, un nodo fuera de toda región en la técnica, una etiqueta larga, una IP o un puerto donde no van.
