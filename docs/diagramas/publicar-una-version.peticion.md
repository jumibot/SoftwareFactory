# Petición: publicar una versión

## Objetivo

Que quien lee la sección «Cómo se publica una versión» entienda qué pasa al pulsar RELEASE: qué elige el propietario, dónde se para la publicación sin cambiar nada y qué hace git cuando sigue. Así sabe qué hacer si RELEASE no publica.

## Concepto

El propietario pulsa RELEASE en el panel y elige la versión nueva. El panel, con git y sin Claude, comprueba que todo está en orden y revisa lo que va a salir; si algo falla, se para sin tocar nada y dice por qué. Si sigue, sube la versión en un commit en `develop`, lleva `main` hasta `develop` con su tag y lo sube todo a GitHub.

## Puntos clave

- La versión la elige el propietario, a partir de la última publicada. | elegir
- Antes de tocar nada, comprueba el repositorio; si algo no cuadra, no publica y dice cómo arreglarlo. | comp > parar
- Revisa lo que sale; si encuentra algo que no debe salir, se para. | rev > parar
- La versión se sube en un commit propio, en `develop`. | ver
- `main` avanza hasta `develop` sin mezclar y recibe el tag. | main
- Sube `develop`, `main` y el tag a GitHub. | push

## Actores

- El propietario: pulsa RELEASE, elige la versión y la confirma.
- El panel: hace todo lo demás con git, sin Claude.

## Glosario

- RELEASE | botón del panel que publica una versión
- versión | número X.Y.Z: patch, minor o major sobre la última
- tag | la marca vX.Y.Z que fija qué se publicó
- manifiesto | el archivo del proyecto que guarda su versión (en la SF, su plugin.json)
- fast-forward | avanzar una rama hasta otra sin commit de mezcla
- revisión de lo que sale | busca secretos, datos personales y archivos internos en los commits nuevos

## Exterior

- Entrada: el propietario (persona) pulsa RELEASE y elige la versión; llega a «Elegir la versión».
- Salida: la subida de `develop`, `main` y el tag, desde «Subir a GitHub», hacia el remoto del proyecto (sistema).

## Dudas

- Si el push falla, lo local queda hecho y RELEASE lo dice con la orden para repetirlo. No se dibuja: va a la ficha y al texto.
- La revisión tiene tres niveles (ya publicado, ya subido, nuevo) y distingue repositorio público y privado. En el dibujo es una sola decisión; el detalle va al texto.
