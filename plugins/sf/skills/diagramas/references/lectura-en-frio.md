# La lectura en frío

El último paso de un diagrama: alguien que solo ve el dibujo cuenta qué pasa. Si no cuenta lo que se quería contar, fallan los rótulos (decisión 422). Se hace con el dibujo ya comprobado y la captura mirada.

**Cuándo.** Al acabar un diagrama nuevo, rehecho o convertido, y al cambiar sus rótulos, sus etiquetas o su estructura (cajas, flechas, carpetas). No se pide si solo cambian las fichas, los colores, los ajustes, el pie o el motor: lo que se lee es lo mismo.

**Quién.** Un subagente nuevo por diagrama, con `model: haiku` y de tipo `Explore`, que no carga el CLAUDE.md del proyecto. Quien lo dibuja, quien lo encargó y un subagente que ya leyó otra versión conocen el tema y no valen. Varios diagramas, en tandas de cuatro como mucho.

**Qué recibe.** Solo la ruta de un archivo con el encargo, sin decirle de dónde sale el dibujo. Lo escribe el generador, en una carpeta temporal y con un nombre que no diga nada:

```bash
python -I -X utf8 <skills>/diagramas/scripts/generar_diagrama.py datos.diagrama --lectura -o <temporal>/1.txt
```

El encargo al subagente, literal: «Lee `<temporal>/1.txt` y contesta solo lo que pide, en español. No abras ningún otro archivo.»

El archivo lleva las preguntas fijas (`assets/encargo-lectura.txt`: qué pasa, en dos frases; qué pregunta contesta; dónde se reparte; qué rótulos impiden entenderlo) y lo que se lee en el dibujo, con el glosario delante (decisión 426). Las preguntas no se cambian ni adelantan el concepto.

- **Proceso, estados, arquitectura, piezas, secuencia y fases**: basta el texto.
- **Red, infraestructura y sistemas**, donde el sitio y el color también cuentan: además, `--imagen <temporal>/1.png`, la captura de la figura, y el lector dice qué ha visto primero y qué queda de fondo.
- **Un dibujo a mano**, sin `.diagrama`: las preguntas de los dos archivos `assets/encargo-lectura*.txt` y la ruta de su captura, en un archivo igual. Con la imagen, el encargo literal dice «No abras ningún otro archivo, salvo la imagen que nombra.»

**Cómo se compara.** Quien dibuja pone la respuesta junto a lo escrito antes de dibujar (en los datos o en la petición):

| Lo escrito | Coincide si el lector |
|---|---|
| Concepto | Cuenta los mismos pasos, en el mismo orden, con el mismo actor y el mismo final |
| Objetivo | Da con la misma pregunta, aunque la diga de otra forma |
| Puntos clave y flujos | Los nombra, o se siguen de lo que cuenta |
| Reparto | Dice dónde se reparte y con qué condición |
| Primero y fondo (con captura) | Ve primero lo mismo y deja atrás lo de fondo |

**Cuándo se rehacen los rótulos.** Si cuenta otra cosa, cambia el actor o el orden, se salta un punto clave, o un rótulo le hizo entender mal. No, si lo cuenta bien y solo pide más detalle, ni si señala una palabra que el lector del documento ya conoce (la explica el texto de antes o el glosario). Se cambia el rótulo o la etiqueta donde se torció, y nada más; si lo que falta es del concepto, se corrigen el concepto o los puntos clave, y la estructura solo si sale de ellos.

**Cuántas vueltas.** Dos como mucho después de la primera lectura, cada una con un lector nuevo y solo para los diagramas cambiados. Si a la segunda sigue sin coincidir, se entrega lo mejor y se dice qué no se entiende: ya no es cosa de un rótulo.

**Si quien dibuja es un subagente.** Si puede lanzar subagentes, lo hace él. Si no, no se hace pasar por lector: deja escritos los encargos y los pide en su informe, con la ruta de cada uno y el concepto y los puntos clave con que comparar. El principal los lanza con el encargo literal de arriba, compara y, si algo no coincide, devuelve la respuesta a quien lo dibujó.

**Al informe**, una línea por diagrama: qué entendió, si coincide y qué rótulo cambió.
