# Petición del diagrama «El ciclo de un retoque en caliente»

## Objetivo
Que el propietario vea, en el resumen del informe de la tarea 549, cómo un comentario sobre una pantalla de su aplicación React llega a Claude y cómo el cambio vuelve a la pantalla abierta sin recargarla, todo en la misma máquina.

## Concepto
sf_proxy se pone delante del servidor de desarrollo de la aplicación (Vite, en local o en un contenedor Docker de la misma máquina), en un puerto suyo: reenvía la aplicación, sus llamadas a /api y el websocket de la recarga en caliente, y mete en el HTML el kit de comentarios. El comentario va del kit a sf_proxy, al mod y al chat; Claude cambia el código del frontal, el servidor de desarrollo lo ve y manda la actualización en caliente por el mismo websocket, y el kit marca el comentario como resuelto cuando la ve llegar.

## Puntos clave
- Todo pasa por sf_proxy: la aplicación, /api y el websocket de la recarga en caliente.
- El comentario llega a Claude por el mismo camino que los de un documento: kit, sf_proxy, mod y chat.
- Claude cambia el código; el servidor de desarrollo lo ve y la pantalla se pone al día sin recargar.
- sf_proxy ve pasar la actualización y el kit marca el comentario «Resuelto».

## Actores
Propietario (en el navegador), Claude (principal o subagente), servidor de desarrollo.

## Glosario
- sf_proxy | el servidor local de la sesión; aquí, delante de la aplicación en un puerto propio
- kit | el kit de comentarios de la SF, metido en la página por sf_proxy
- servidor de desarrollo | Vite (npm run dev), en la máquina o en un contenedor con el código montado
- recarga en caliente | HMR de Vite y React Fast Refresh: cambia el componente sin recargar ni perder el estado
- mod | la parte de la SF dentro de Claude Code que pone lo recibido en el chat

## Exterior
Ninguno: todo ocurre en la misma máquina.

## Dudas
Ninguna para el dibujo; las decisiones del diseño van como preguntas en el informe.
