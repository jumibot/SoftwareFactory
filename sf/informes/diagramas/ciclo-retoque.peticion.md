# Petición del diagrama «Cómo se comunican las piezas de un retoque en caliente»

## Objetivo
Que el propietario vea de un vistazo cómo se comunican las piezas de un retoque en caliente: cómo sale el comentario del kit, cómo le llegan al kit las respuestas de Claude y qué hace la recarga en caliente (comentario del propietario sobre la figura: «convierte esto en un diagrama de comunicaciones lógico»).

## Concepto
En la misma pestaña hay dos piezas separadas, la aplicación React y el kit de comentarios (script que mete sf_proxy, en su shadow DOM); no se hablan por red y el kit solo lee la página. La aplicación pasa por sf_proxy hasta Vite (HTTP y el websocket de la recarga, que sf_proxy copia en los dos sentidos); Vite habla con la API por /api. El kit manda el comentario a sf_proxy (POST con token) y pregunta por los avisos (GET /sf/estado cada 3 s, 10 s con la pestaña oculta): sf_proxy nunca empieza una comunicación hacia el kit. sf_proxy pasa el comentario a su proceso padre, el mod, con una línea JSON por la salida estándar; el mod lo pone en el chat; Claude contesta con la herramienta abrir_pagina y el mod avisa a sf_proxy por HTTP a /_mod/. Claude edita el código y Vite lo vigila.

## Puntos clave
- El kit solo habla con sf_proxy y la aplicación no habla con el kit.
- El comentario va kit, sf_proxy, mod, chat.
- Las respuestas llegan al kit porque este las pregunta; sf_proxy no empuja nada.
- La recarga en caliente es un websocket aplicación, sf_proxy, Vite, sin pasar por el kit.

## Actores
Aplicación, kit, sf_proxy, mod, Claude, Vite, API, código del frontal.

## Glosario
- sf_proxy | el servidor local de la sesión, proceso hijo del mod
- kit | el kit de comentarios, metido en la página por sf_proxy
- mod | la parte de la SF dentro de Claude Code
- WS | websocket de la recarga en caliente de Vite

## Exterior
Ninguno: todo ocurre en la misma máquina.

## Dudas
El motor de esquemas de red no distingue por color varios caminos ni dibuja dos flechas del mismo sentido entre las mismas piezas: los tres caminos se distinguen por el rojo (comentario) y las etiquetas.
