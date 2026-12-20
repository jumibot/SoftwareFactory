# La web en caliente enseña juntas todas las tareas en curso, desde una carpeta de previsualización fija

Al probar una aplicación en marcha, Vite corre siempre en una carpeta de previsualización fija, que junta develop y las ramas de las tareas en curso que tocan la web. La dirección no cambia al activar, pasar a observación o cerrar una tarea.

- La tarea de retoques entra al guardar, para que cada retoque se vea al momento. Las demás entran con cada commit, para que una a medio hacer no rompa la web.
- La SF arranca, vigila y relanza Vite; Claude no lo mueve a mano.
- La web y el panel dicen qué tareas se están viendo.
- «Ábreme la aplicación» abre la web en caliente; la instalada, solo si se pide.
- Activar rama sigue sirviendo para probar una tarea suelta.

Precisa la 533 (la SF arranca el servidor de desarrollo) y la 599 (la pantalla sale de la carpeta de la tarea).

Porqué: 2026-12-20, SoftwareFactory, tras usarlo en ReHuse con varias tareas a la vez: Vite sirve una sola carpeta y siempre faltaba algo de las otras. El propietario lo acepta y va antes que los sprints. Tarea 598.
