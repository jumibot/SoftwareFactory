---
antetitulo: Software Factory · Informe de investigación · Noviembre 2026
lema: En simulado carga y responde; // al girar el teléfono, falla. Falta el iPhone real.
subtitulo: Qué está comprobado de la plantilla de infografía en un iPhone simulado, qué no, y cómo hacer la prueba en uno real.
version: Versión 1.1 · 17/12/2026
estado: Versión autónoma lista; espera la prueba en el iPhone real · Tarea 233
destino: proyecto
herramientas: buscador lectura cabecera tablas
menu: secciones
tipo: Informe de investigación
pie: Informe de la tarea «Probar la plantilla de infografía en un iPhone real» (233). Parte de la plantilla, los scripts y la skill infografia_tecnica, y de pruebas con Playwright en WebKit y Chrome. Ningún resultado es de un iPhone real. La prueba real la hace el propietario de la Software Factory.
---
# La plantilla de infografía en un iPhone real

> **Alcance**
> «Simulado» es WebKit para Windows, manejado por Playwright, con la pantalla, el toque y la identificación de un iPhone. No es Safari en iOS: no tiene su gráfica, su memoria, su temperatura ni sus gestos. Lo que falla en simulado puede ir bien en el teléfono, y al revés.

## Resumen | Lista para probar, con un fallo que mirar primero | Resumen {#resumen}

La versión autónoma está preparada (2,4 MB) en `%TEMP%\infografia-iphone-233\infografia-iphone.html` y arranca sin red en Chrome y en WebKit. En el iPhone simulado hay lienzo, no hay errores de página ni scroll, y responden al toque las etiquetas, los modos, el corte, las capas y el idioma. **Que funcione en un iPhone real sigue sin comprobar.**

En simulado salen tres fallos visibles. El más serio aparece al girar el teléfono: **el modelo deja de verse y no vuelve**, aunque las etiquetas siguen. Solo pasa en WebKit, y no se sabe si Safari en iOS lo hace también: es lo primero que hay que mirar. Los otros dos son el modelo pequeño tras girar y el botón «i» sobre la autonomía. Además, si se pierde y se recupera la gráfica, el aviso de error no se quita.

No hay preguntas con opciones. Falta la prueba real: cada punto de [Pendiente](#pendiente) se puede contestar en la página. Se proponen [cinco tareas aparte](#tareas); aquí no se ha corregido nada.

<figure class="vertical">
<svg viewBox="0 0 560 500" role="img" aria-label="La prueba real en cuatro pasos: el ordenador sirve el archivo en la Wi-Fi de casa, Safari lo abre en el iPhone, se mira y se anota, y se para el servidor. Nada sale a internet salvo la letra de Google, que la página pide." style="font-family:var(--fuente-texto)">
<defs><marker id="flecha233" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--primario-linea)"/></marker></defs>
<g style="fill:var(--superficie);stroke:var(--primario-linea)" stroke-width="2"><rect x="60" y="10" width="440" height="84" rx="8"/><rect x="60" y="140" width="440" height="84" rx="8"/><rect x="60" y="270" width="440" height="84" rx="8"/><rect x="60" y="400" width="440" height="84" rx="8"/></g>
<g style="stroke:var(--primario-linea)" stroke-width="2"><path d="M280 94V138" marker-end="url(#flecha233)"/><path d="M280 224V268" marker-end="url(#flecha233)"/><path d="M280 354V398" marker-end="url(#flecha233)"/></g>
<g text-anchor="middle" font-size="18" font-weight="600" style="fill:var(--texto)"><text x="280" y="46">1 · El ordenador sirve el archivo</text><text x="280" y="176">2 · Safari lo abre en el iPhone</text><text x="280" y="306">3 · Mirar y anotar</text><text x="280" y="436">4 · Parar el servidor</text></g>
<g text-anchor="middle" font-size="15" style="fill:var(--texto-suave)"><text x="280" y="74">Solo en la Wi-Fi de casa, sin subirlo</text><text x="280" y="204">Con la dirección del ordenador</text><text x="280" y="334">Lo primero, girar el teléfono</text><text x="280" y="464">Ctrl+C: la dirección deja de abrir</text></g>
</svg>
<figcaption><em>El archivo no pasa por ningún servicio: va del ordenador al iPhone por la Wi-Fi de casa.</em></figcaption>
</figure>

## Simulado | Lo comprobado sin iPhone real | Simulado {#simulado}

Se probó una copia idéntica de la plantilla, empaquetada con `empaquetar_autonomo.py`. El iPhone simulado es WebKit 27.2 (Playwright 1.64.0): 390 × 844, `is_mobile`, `has_touch`, densidad 3 e identificación de iPhone. Internet estaba bloqueado, salvo en la prueba de la letra.

| Qué | Resultado en simulado |
| --- | --- |
| Sin red, con `comprobar_sin_red.py` | Bien en Chrome y WebKit: lienzo, three.js 186 y ningún error. Es en escritorio (1400 × 900), no en el iPhone simulado. |
| Abrir desde el disco y por `http` | Bien: lienzo, sin errores ni avisos. |
| Scroll y controles | Sin scroll, en vertical y en horizontal. Ningún control se sale de la pantalla. |
| Perfil ligero | Densidad del lienzo, 1,5, aunque la pantalla es de 3. |
| Etiquetas y fichas | Un toque abre la ficha de la tapa y la X la cierra. La ficha no necesita scroll. El interruptor oculta todas las etiquetas. |
| Modos, corte y capas | Responden al toque. «En marcha» pasa a 3,6 W. Las cuatro capas se apagan y se encienden. |
| Despiece | Llega al 100 % y muestra las piezas. El valor se puso por script: arrastrar con el dedo no está probado. |
| Balance e idioma | El botón «i» abre y cierra el balance. El inglés recarga bien por `http`; desde el disco no se probó. |
| Girar el teléfono | **Falla**: el modelo deja de verse. Se simuló cambiando el tamaño de la ventana. |
| Perder y recuperar la gráfica | El modelo vuelve. **Falla** el aviso, que se queda encima. Se forzó con `WEBGL_lose_context`, no pasando a segundo plano. |
| Botón «i» | **Falla**: tapa parte de la autonomía. |

No hubo errores de página en ninguna prueba del iPhone simulado. Los 5,1 fotogramas por segundo son de WebKit sin ventana en el ordenador: **no dicen nada de la fluidez en el teléfono**.

No se han probado, ni en simulado, girar el modelo y hacer zoom con los dedos, el paso a segundo plano, las barras de Safari, las zonas del recorte de la pantalla y Safari anterior a 16.4.

## Fallos | Lo encontrado en simulado | Fallos {#fallos}

Tres fallos se ven en pantalla y el cuarto aparece al recuperar la gráfica. Los otros detalles son del empaquetado y del tamaño de los controles. No se ha corregido ninguno.

### Al girar, el modelo deja de verse {#giro}

Pasa en WebKit las dos veces que se repitió la prueba aislada, y también en el recorrido general. Al volver a vertical **tampoco aparece**. La escena sigue viva: WebGL dibuja 51.290 píxeles opacos, casi los mismos que antes de girar (51.286), y el contexto no se pierde. Pero en el centro de la captura los píxeles claros pasan de unos 140.500 a 0. En Chrome, la misma prueba recupera los 140.323 del principio.

Lo que falla es **cómo WebKit muestra el lienzo tras cambiar de tamaño**. La causa no está aislada: puede ser la plantilla o WebKit para Windows. Si se abre ya en horizontal, se ve bien.

### Tras girar, el modelo queda pequeño {#pequeno}

Pasa en WebKit y en Chrome. En horizontal, el modelo ocupa unos 10.200 píxeles del lienzo tras girar y unos 62.300 si se abre así: **unas seis veces menos**. La distancia de la cámara se calcula al cargar, y `recenter()` solo sabe alejarla.

### El botón «i» tapa la autonomía {#boton-i}

En español, en vertical y en reposo, el texto «batería para ≈ 342 h» se parte en dos líneas. La primera llega hasta x = 358 y el botón ocupa de 340 a 364, a la misma altura. Pasa en WebKit con y sin la letra de Google, y en Chrome solo con ella. En Chrome, sin ella, el texto cabe en una línea y el botón no lo toca.

### El aviso de error se queda tras recuperarse {#aviso}

Al perder la gráfica sale «El dispositivo se ha quedado sin memoria gráfica. Recarga la página». Al recuperarla, el modelo vuelve a verse detrás, pero **el aviso sigue encima**: la plantilla no hace nada con `webglcontextrestored`. En un iPhone podría verse al volver de segundo plano, si iOS ha liberado la gráfica; eso no está probado.

### Detalles de empaquetado y tamaño {#detalles}

- `empaquetar_autonomo.py` añade su etiqueta `viewport`, con `viewport-fit=cover`, pero deja la de la plantilla: el archivo lleva dos. No se ha comprobado qué efecto tiene en las zonas del recorte.
- La letra sigue enlazada a Google Fonts. Sin red se usa la del sistema; con red, la página la pide a Google. El archivo funciona sin conexión, pero no lleva todo dentro.
- El archivo autónomo quita `es-module-shims`, el respaldo de la plantilla para Safari anterior a 16.4. Por el código, ahí no debería arrancar; no está probado.
- El módulo `three.core.js` queda registrado como `three/addons/ore.js`, por un recorte mal hecho de la ruta. Funciona, pero confunde al depurar.
- En vertical, los números de las etiquetas miden 22 × 22 px, las banderas 24 × 16 y la barra de despiece 18 de alto. Son pequeños para el dedo; hay que ver si se aciertan.

## Guía | Cómo hacer la prueba real | Guía {#guia}

El iPhone y el ordenador tienen que estar en **la misma Wi-Fi, de confianza**; una red de invitados suele impedir que se vean. El ordenador sirve el archivo y Safari lo abre como una página normal. No se usa la vista previa de Archivos, que puede no ejecutar JavaScript. La orden se probó dentro del ordenador (`127.0.0.1`), **pero no desde un teléfono**.

### 1. Servir el archivo

La versión autónoma se regeneró el 17/12/2026 desde la plantilla actual, en una carpeta fuera del repositorio que solo contiene ese archivo (2,4 MB):

```text
%TEMP%\infografia-iphone-233
```

Se comprobó que se sirve por `http` en `127.0.0.1` (respuesta 200, 2.424.463 bytes) y que arranca sin red, con lienzo, three.js 186 y sin errores, en Chrome y en WebKit de escritorio. El servidor de esa comprobación ya se paró. Si la carpeta se borra (el sistema limpia las temporales), se regenera con `python empaquetar_autonomo.py plantilla-infografia.html infografia-iphone.html`, de la skill `infografia_tecnica`.

La carpeta que se sirve tiene que llevar **solo** `infografia-iphone.html`: todo lo que haya en ella se puede abrir desde la Wi-Fi mientras el servidor esté en marcha. En PowerShell, la dirección del ordenador sale con esta orden, en «Dirección IPv4» del adaptador de Wi-Fi:

```powershell
ipconfig
```

Con esa dirección en lugar de `<IP>` y la carpeta en lugar de `<carpeta>`:

```powershell
python -I -m http.server 8233 --bind <IP> --directory "<carpeta>"
```

Si el cortafuegos de Windows pregunta, se permite solo en **redes privadas**. Si no pregunta y el iPhone no conecta, puede que el cortafuegos lo bloquee: se anota y no se desactiva.

### 2. Abrirlo en Safari

En el iPhone, en la barra de direcciones de Safari, con `http` y no `https`:

```text
http://<IP>:8233/infografia-iphone.html
```

Safari puede avisar de que la conexión no es segura, porque es `http` dentro de casa. Si no abre, se comprueban la Wi-Fi de los dos y la dirección.

### 3. Mirar y anotar

Primero se abre en vertical y se gira el teléfono sin tocar nada más, con el bloqueo de giro quitado. Después se sigue la lista de [Pendiente](#pendiente). Se anotan:

- el **modelo** y la **versión de iOS** (Ajustes → General → Información);
- **qué falla**, en qué paso y si se repite al recargar, con el texto exacto del aviso, si sale;
- una **captura** de cada fallo, o una grabación de pantalla si es de movimiento.

### 4. Parar el servidor

Ctrl+C en PowerShell. Desde ese momento, la dirección no debe abrir al recargar. Si se aceptó el aviso del cortafuegos, su regla para Python se queda en Windows; se puede quitar en «Permitir una aplicación a través de Firewall».

## Pendiente | Lo que falta por ver en el iPhone real | Pendiente {#pendiente}

Nada de esta lista está comprobado en un iPhone real. Cada punto se contesta con «bien» o con lo que falla.

### Modelo de iPhone y versión de iOS {#r-modelo}

Sirven para saber en qué teléfono vale el resultado.

### Girar el teléfono {#r-giro}

De vertical a horizontal y vuelta, dos veces. ¿Se sigue viendo el modelo? ¿De qué tamaño queda en horizontal? Si desaparece, ¿vuelve al tocarlo o al recargar?

### Carga {#r-carga}

¿Cuánto tarda en verse el modelo? ¿Sale algún aviso? ¿Se mueve la página, o la tapan las barras de Safari o el recorte de la pantalla?

### Giro y zoom con los dedos {#r-gestos}

Un dedo gira el modelo; dos lo acercan y lo alejan. ¿Responde bien, sin ampliar ni mover la página?

### Etiquetas y paneles {#r-etiquetas}

¿Se aciertan los números, las banderas y la barra de despiece? ¿Se abren y se cierran las fichas y el balance? ¿Tapa el botón «i» la autonomía? ¿Funcionan las capas y el inglés?

### Modos, despiece y corte {#r-modos}

Pasar a «En marcha», arrastrar el despiece de 0 a 100 % y volver, y activar y quitar el corte. ¿Se ven las flechas de aire y las piezas de dentro?

### Fluidez y calentamiento {#r-fluidez}

Usarla unos cinco minutos, con «En marcha» y girando el modelo. ¿Va a tirones, se calienta el teléfono o se recarga la página sola?

### Vuelta desde segundo plano {#r-segundo-plano}

Cambiar de aplicación unos 30 segundos y volver; después, bloquear el teléfono un par de minutos y volver. ¿Sigue el modelo? ¿Sale el aviso de memoria gráfica y se queda?

## Tareas | Las tareas que se proponen | Tareas {#tareas}

Son cinco, aparte de esta y con rama. Las dos del giro esperan a lo que se vea en el iPhone real.

| Tarea | Tipo | Qué hace |
| --- | --- | --- |
| Que el modelo no desaparezca al girar el teléfono | Corregir | Aísla la causa y la arregla, si es de la plantilla. La prioridad depende de [Girar el teléfono](#r-giro). |
| Que el modelo se reencuadre al girar el teléfono | Corregir | Recalcula la distancia al cambiar de tamaño, mientras el usuario no haya movido la cámara. |
| Que el botón «i» no tape la autonomía en el móvil | Corregir | Le deja sitio, en los dos idiomas y con y sin la letra de Google. |
| Que el aviso de la gráfica se quite al recuperarse | Corregir | Retira ese aviso con `webglcontextrestored`, sin tocar los de otros errores. |
| Que la versión autónoma lleve un solo `viewport` y todo dentro | Corregir | Deja un `viewport`, decide qué hacer con la letra y con Safari anterior a 16.4, y corrige el nombre `ore.js`. Añade a la comprobación sin red el iPhone simulado y el giro. |

El tamaño de los controles espera a la prueba: si cuesta acertarlos, saldrá otra tarea.
