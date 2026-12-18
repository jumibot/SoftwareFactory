# Petición del diagrama «La planificación del proxy único»

## Objetivo
Que el propietario vea, en la planificación del informe «El proxy único de la SF», en qué orden van las tareas, qué va en paralelo y qué en serie, y que al acabar la versión 1 arrancan la isla y SF desktop.

## Concepto
Antes de nada se comprueba que en Windows un proceso lanzado desde el mod sobrevive al mod, porque condiciona todo; la versión mínima de la tarea 549 va antes y su reenvío se reutiliza. Después, el proceso del proxy; tras él, en paralelo, el mod como cliente y las aplicaciones por subdominio; tras el mod, en paralelo, las rutas de los clientes y el paso al proxy único. La prueba con dos sesiones y ReHuse cierra la versión 1; a partir de ahí se documenta y arrancan la isla y SF desktop.

## Puntos clave
- La comprobación del proceso desligado va primero y condiciona todo.
- La versión mínima de la 549 va antes y alimenta las aplicaciones.
- Hay dos tramos en paralelo.
- La prueba cierra la versión 1.
- Tras la versión 1 arrancan la isla y SF desktop.

## Actores
Ninguno: son tareas.

## Glosario
- proceso desligado | el proxy lanzado por el mod que sigue vivo cuando el mod muere
- versión mínima | el sf_proxy de cada sesión que ya reenvía a la aplicación (549)
- versión 1 | lo que la isla y SF desktop necesitan para arrancar
- hito | el punto en que la versión 1 está lista
- cliente | la isla, SF desktop o un mod

## Exterior
Ninguno.

## Dudas
Ninguna.
