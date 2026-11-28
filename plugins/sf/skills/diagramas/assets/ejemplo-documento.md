---
antetitulo: Software Factory · Ejemplo de la skill diagramas
lema: Seis diagramas generados // con todas las herramientas del documento.
subtitulo: Comprueba que los diagramas y las herramientas conviven: buscador, notas, lectura, fuentes, tablas, edición y la herramienta «diagramas».
version: 1
estado: Ejemplo
destino: usuario
herramientas: todas
pie: Cada diagrama se nombra en el .md (![](ejemplos/x.diagrama)) y documento_a_html.py lo dibuja con generar_diagrama.py.
---
# Diagramas de una tienda

> **Cómo se hizo**
> Cada figura sale de un archivo de datos de assets/ejemplos con generar_diagrama.py --fragmento, pegada tal cual en el .md. La herramienta «Diagramas» cambia cómo se ven todas a la vez.

## Estados | El ciclo de un pedido {#estados-sec}

Un pedido pasa por cuatro fases: Recibidos, En preparación, En reparto y Entregados. La tienda lo devuelve a Recibidos si no hay existencias; Cancelar y Borrar lo sacan del camino [[E1]](#src-E1 "Manual de la tienda"){: .ref}.

![](ejemplos/estados.diagrama)

## Proceso | Enviar un pedido {#proceso-sec}

ENVIAR comprueba que hay existencias, aparta las unidades, pasa el paquete a la furgoneta con su etiqueta y avisa al cliente. Si algo falta, no envía y dice qué.

![](ejemplos/proceso.diagrama)

## Arquitectura | Del catálogo al cliente {#arquitectura-sec}

La oficina publica, el servidor instala la tienda y el lector, y el almacén guarda los pedidos que el panel lee.

![](ejemplos/arquitectura.diagrama)

## Piezas | Lo que lleva la aplicación {#piezas-sec}

Páginas, servidor web, herramientas, pruebas, plantillas y módulos, y de qué dependen.

![](ejemplos/piezas.diagrama)

## Secuencia | Del pedido a la entrega {#secuencia-sec}

El cliente pide; la tienda lleva el registro y encarga la preparación al almacén; el cliente confirma y la tienda cierra.

![](ejemplos/secuencia.diagrama)

## Fases | Las fases de la metodología {#fases-sec}

De la visión al cierre, con lo que deja cada fase: visión, especificación, definición técnica, devslices, preparación, desarrollo y cierre.

![](ejemplos/fases.diagrama)

## Fuentes | Fuentes {#fuentes}

::: fuentes
**Manual de la tienda.** Pedidos y estados, en un manual de ejemplo.
{: #src-E1}
:::
