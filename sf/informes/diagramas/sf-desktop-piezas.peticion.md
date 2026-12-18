# Petición del diagrama «Las piezas de SF desktop»

## Objetivo
Que el propietario vea, en la arquitectura del informe «SF desktop», las tres capas de la SF (Claude Code, sf_proxy y los dos clientes de escritorio), que SF desktop habla con las sesiones solo a través de sf_proxy, y qué pasa con un proyecto sin sesión abierta.

## Concepto
La SF tiene tres capas: las sesiones de Claude Code, una por proyecto con el mod de la SF; sf_proxy, el proxy único que las une; y dos clientes de escritorio, la isla, que da el pulso y lanza SF desktop, y SF desktop, que lleva la gestión de todos los proyectos. Una acción de SF desktop va por sf_proxy a la sesión de su proyecto, cuyo mod la ejecuta en la cola. Sin sesión abierta, SF desktop lee la cola del disco y la acción espera en sf_proxy hasta que la sesión se abra.

## Puntos clave
- Tres capas: clientes de escritorio, sf_proxy y sesiones.
- La isla lanza SF desktop.
- SF desktop habla con las sesiones solo a través de sf_proxy.
- La acción la ejecuta el mod de la sesión, en la cola del proyecto.
- Sin sesión, SF desktop lee la cola del disco y la acción espera.

## Actores
Propietario, isla, SF desktop, sf_proxy, sesiones de Claude Code.

## Glosario
- SF desktop | la aplicación de escritorio de la gestión multiproyecto
- isla | la píldora del escritorio que da el pulso
- sf_proxy | el proxy único de la SF, uno por equipo
- mod | el de la SF en cada sesión: ejecuta las acciones
- cola | las tareas de cada proyecto, en `.sf/peticiones.json`

## Exterior
Ninguno: el propietario actúa en los clientes.

## Dudas
Ninguna.
