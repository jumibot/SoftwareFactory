# Petición del diagrama «Un comentario, de la aplicación al chat y a la isla»

## Objetivo
Que el propietario vea, en la sección del registro, cómo llega un comentario hecho en una aplicación a la sesión que la lleva, sin que el proxy dependa de esa sesión, y cómo se enteran la página y la isla de cada estado.

## Concepto
El mod de la sesión se registra en el proxy, manda sus datos (turno, tareas, subagentes, foco) y deja una petición de espera abierta. El puntero de la aplicación manda el comentario al proxy, que lo apunta para la sesión del proyecto de esa aplicación y se lo entrega en la espera, y la isla lo ve como cambio nuevo. El mod lo pone en el chat del principal, acusa, y la página ve el estado; cuando Claude lo da por hecho, el aviso vuelve por el mismo camino.

## Puntos clave
- La sesión se registra antes y espera.
- El comentario va a la sesión del proyecto de la aplicación (como mucho, una).
- Siempre al principal, por el mod.
- La isla se entera de cada estado por eventos.
- Los estados vuelven a la página por el proxy.

## Actores
Puntero (en la página de la aplicación), isla del equipo, sf_proxy único, mod de la sesión, Claude (principal).

## Glosario
- puntero | lo mínimo del kit dentro de la aplicación
- espera | la petición que el mod deja abierta para recibir lo suyo
- acuse | dónde quedó el mensaje: en el chat o no entregado
- sesión del proyecto | la única viva de su proyecto bajo la SF

## Exterior
Ninguno.

## Dudas
Ninguna.
