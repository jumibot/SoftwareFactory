# Volver a abrir una página que ya está abierta la recarga en su propia pestaña

Regla: si Claude abre con la herramienta una página que ya está abierta y conectada en esta sesión (su pestaña ha consultado a sf_proxy hace pocos segundos), no abre una pestaña nueva: sf_proxy le dice a la abierta que se recargue en su sitio, con la versión nueva del archivo y su token nuevo. Lo elegido y lo enviado sigue marcado. Solo si no hay ninguna pestaña viva de esa página se abre una nueva.

Porqué: cada regeneración abría otra pestaña y dejaba las anteriores sin conexión, con riesgo de contestar desde una muerta (norma del propietario, 28/11/2026, tarea 475).
