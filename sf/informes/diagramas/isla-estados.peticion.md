# Petición del diagrama «Los estados de la isla»

## Objetivo
Que el propietario vea, en la sección de la isla del informe de la tarea 549, por qué estados pasa la píldora de la isla de escritorio y qué la hace cambiar, para decidir si el comportamiento es el que quiere.

## Concepto
La isla está en reposo como una píldora pequeña. Al pedir señalar, el puntero de la página resalta elementos; al elegir uno, la isla se expande para escribir. Al enviar, el comentario queda en curso hasta que Claude lo aplica y la recarga en caliente lo trae: entonces se ve resuelto un momento y vuelve al reposo. Un aviso la expande un momento, y sin conexión con sf_proxy se queda desconectada hasta reconectar.

## Puntos clave
- En reposo es una píldora pequeña; solo se expande cuando hace falta.
- Señalar y escribir son dos pasos: primero el elemento en la página, luego el texto en la isla.
- «Resuelto» llega con la recarga en caliente, no con la respuesta de Claude.
- Avisos y desconexión son estados de paso que vuelven al reposo.

## Actores
Propietario, puntero de la página, Claude, sf_proxy.

## Glosario
- isla | la aplicación de escritorio del kit: una píldora siempre encima
- puntero | el script mínimo en la página que resalta y recoge el elemento
- recarga en caliente | la actualización de Vite que cambia el componente sin recargar
- sf_proxy | el servidor local de la sesión con el que habla la isla

## Exterior
Ninguno.

## Dudas
Ninguna.
