# La isla de la SF se construye con Python y pywebview

La isla de escritorio de la SF se construye en Python con pywebview: viaja como código en el plugin, reutiliza sf_proxy tal cual y su interfaz se hace con la misma web que el kit de los documentos.

Por qué: es la opción recomendada en el informe «La isla dinámica de la SF» (pregunta 2), la que menos piezas añade al plugin; PySide6 queda como alternativa si la ventana de WebView2 falla en las comprobaciones (tarea 551).
