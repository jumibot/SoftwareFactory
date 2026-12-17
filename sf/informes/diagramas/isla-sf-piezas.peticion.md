# Petición del diagrama «Las piezas de la isla»

## Objetivo
Que el propietario vea, en el resumen del informe «La isla dinámica de la SF», qué piezas tiene la isla, dónde vive sf_proxy, por dónde va un comentario hasta el chat de Claude y de vuelta, y de dónde salen los datos de los proyectos y de la suscripción.

## Concepto
La isla es un solo proceso del escritorio con tres partes: la ventana (píldora y panel), sf_proxy (un puerto que sirve los documentos y reenvía las aplicaciones) y el monitor. Las páginas del navegador comentan por sf_proxy; el monitor apunta cada cosa y la entrega al enlace del mod de la sesión de Claude que toca, que la pone en el chat y devuelve el estado y los datos de su sesión. El uso de la suscripción llega de la línea de estado de Claude Code.

## Puntos clave
- sf_proxy vive en la isla, no en cada sesión.
- Un solo puerto: documentos y aplicaciones por el mismo.
- Todo pasa por el monitor, que lo sigue.
- Cada sesión de Claude se conecta a la isla por un enlace del mod, que trae también sus datos.
- El uso de la suscripción sale de la línea de estado.

## Actores
Propietario, navegador, isla, sesiones de Claude Code.

## Glosario
- isla | la aplicación de escritorio de la SF
- sf_proxy | el servidor local: sirve, reenvía y recoge
- monitor | la lista de cambios pedidos, sesiones y su estado
- enlace | el hijo del mod que habla con la isla, uno por sesión
- línea de estado | la orden de Claude Code que recibe el uso y los límites

## Exterior
El servidor de desarrollo de la aplicación (Vite), al que se reenvía.

## Dudas
Ninguna.
