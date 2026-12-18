# Cada aplicación tiene su subdominio de localhost en el puerto único

sf_proxy distingue cada aplicación por un subdominio de localhost (rehuse.localhost:<puerto>) en su puerto único. Porque así cada aplicación queda en la raíz de su dirección, con sus rutas y cookies intactas. La aplicación sigue respondiendo también en su dirección de siempre, sin el proxy. Tarea 549, pregunta 10.
