# Petición: la vuelta de cada petición

## Objetivo

En el fundacional de la SF, sección «El producto», apartado «Cómo trabaja una petición»: entender que cada petición se hace aparte y solo entra en develop con la prueba del propietario.

## Concepto

El propietario pide algo en una sesión de cualquier proyecto. La petición entra en la cola como tarea, un subagente la hace en su propia rama y el propietario la prueba: si va bien, se cierra en develop; si no, vuelve al subagente. Lo aprendido que sirve a otros proyectos sale hacia la SF.

## Puntos clave

- Toda petición pasa por la cola como tarea.
- La hace un subagente en su rama.
- Nada entra en develop sin la prueba del propietario.

## Actores

Propietario de la Software Factory (pide y prueba); Claude principal (anota); subagente (hace la tarea).

## Glosario

- cola | la lista de tareas del proyecto
- subagente | el Claude que hace una tarea en su rama
- develop | la rama donde entra lo probado
- principal | el Claude que habla con el propietario y lleva la cola
- Activar rama | la orden del panel para probar una tarea

## Exterior

- Entrada: la petición del propietario, a «Anotar la petición».
- Salida: lo aprendido, de «Cerrar en develop» a la SF.

## Dudas

Ninguna: sale de «Cómo funciona la Software Factory» y de la skill de orquestación.
