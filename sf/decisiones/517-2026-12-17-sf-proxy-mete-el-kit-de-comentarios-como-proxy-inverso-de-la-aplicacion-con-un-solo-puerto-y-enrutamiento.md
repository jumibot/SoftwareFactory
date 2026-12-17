# sf_proxy mete el kit de comentarios como proxy inverso de la aplicación, con un solo puerto y enrutamiento

Para comentar una aplicación web en marcha, sf_proxy hace de proxy inverso delante del servidor de desarrollo del frontal y le mete el kit de comentarios al servir la página. Con un matiz del propietario: en lugar de un puerto por aplicación, se prefiere un mismo puerto para todas, y sf_proxy enruta cada petición a su aplicación.

Por qué: es la opción recomendada en el informe «Comentar una aplicación web en marcha» (pregunta 1), porque no toca el proyecto ni pide instalar nada. Con un solo puerto, el propietario tiene una sola dirección que recordar y sf_proxy gestiona un solo punto de entrada (tarea 549).
