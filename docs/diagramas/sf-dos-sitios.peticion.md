# Petición: dos sitios, tu proyecto y tu equipo

Diagrama de «La SF, el CLAUDE.md y las memorias», en «Cómo funciona la Software Factory». Se rehízo en la tarea 523 porque fallaba la comprobación a 375 (la flecha ESCRIBE cruzaba el nombre de «Tu equipo» y su etiqueta quedaba lejos de ella); cuenta lo mismo que antes: las mismas cajas, flechas y etiquetas.

## Objetivo

Que quien usa la SF vea dónde vive cada cosa de la SF (en su proyecto o en su equipo), qué sube al repositorio y que lo suyo queda intacto.

## Concepto

Hay dos sitios: el proyecto, en local, y tu equipo, fuera del proyecto. En el proyecto están lo que ya tenías, lo que añade la SF y lo que solo vale en tu máquina; al repositorio solo suben `develop` y `main`, con Cerrar y RELEASE. En tu equipo viven el plugin y su estado, que dan las reglas a la sesión, y la sesión escribe en el proyecto.

## Puntos clave

- Lo que ya tenías queda intacto.
- La SF añade `.sf/` y `sf/` a tu proyecto.
- Al repositorio solo suben `develop` y `main`, con Cerrar y RELEASE.
- La cola, el historial y los worktrees no suben.
- El plugin vive en tu equipo y da las reglas a la sesión.
- Claude escribe en tu proyecto.
- Tu CLAUDE.md global y tus memorias quedan intactos.

## Actores

- Claude, en tu sesión: escribe en el proyecto.
- El mod: entrega a la sesión las reglas del plugin.

## Glosario

- plugin sf | el paquete instalado en tu equipo con el método, las skills y las herramientas
- ~/.claude/sf/ | el estado local de la SF en tu equipo
- .sf/ y sf/ | las dos carpetas que la SF añade a tu proyecto
- develop, main, feature/NN | la rama de trabajo, la de lo publicado y la de cada tarea
- Cerrar y RELEASE | los botones del panel que suben develop, y main con su tag
- repositorio | el remoto del proyecto, en GitHub

## Exterior

Nada: el repositorio es una pieza del dibujo, no algo de fuera.

## Dudas

- La carpeta del repositorio se llama «REPO EN GITHUB» y no «REPO DEL PROYECTO»: con el nombre largo, su pestaña no deja sitio a la etiqueta CERRAR/RELEASE en la vertical. El texto del documento la nombra «el repo del proyecto, en GitHub».
