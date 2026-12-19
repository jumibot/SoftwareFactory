# Los retoques en caliente se ven desde Vite en el equipo, con la API de la instalación de prueba, y el móvil los ve en vivo solo si se enciende

Al retocar una aplicación en marcha:

- La pantalla la sirve Vite en el equipo, desde la carpeta de la tarea, y cambia al momento. La API y los datos salen de donde apunte la configuración de Vite; en ReHuse, de la instalación de prueba de la máquina virtual. No se lleva Vite dentro de la máquina virtual ni se repite allí la prueba piloto.
- Norma: los retoques de pantalla van en caliente. Si la tarea toca también la API, su rama se publica en la instalación de prueba antes de probarla.
- El kit de comentarios dice de qué rama y tarea es la pantalla y a dónde va la API, y avisa si la API está en otra máquina (577).
- En el móvil conviven dos direcciones: la de siempre, con lo último publicado, y otra en vivo. La segunda la da sf_proxy, que abre una segunda entrada en la red local, en otro puerto y por https, y pasa lo que llega a Vite. Vale para todos los proyectos, sin tocar su Vite.
- Esa entrada no se enciende sola: con el primer retoque, el kit ofrece el botón «Ver en el móvil», que la abre y enseña un código QR. Se apaga con el mismo botón o al cerrar la sesión de Claude.
- Por esa entrada solo se mira: los comentarios y los avisos quedan cerrados, porque cualquiera de la red podría darle órdenes a Claude.

Precisa la 586: la máquina virtual deja de ser el destino de Vite.

Porqué: el propietario lo acepta el 2026-12-19, tras ver en el móvil la versión anterior y repasar de dónde sale cada parte: «Acepto todo incluido el botón». Retocar así es lo más rápido, y abrir la red es decisión suya cada vez.
