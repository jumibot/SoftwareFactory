# Las flechas que salen por un lateral de un diagrama van por fuera del contenedor, con un margen generoso

En los diagramas, una flecha que sale por el lateral de una caja hacia otro contenedor sale del todo de su contenedor por ese lateral y baja o sube por fuera, separada de los bordes con un margen generoso. No va pegada al borde ni entre el borde y las cajas.

Vale para los dos laterales y para todos los diagramas con contenedores, como regla general del motor, no como arreglo de uno.

Porqué: 2026-12-19, SoftwareFactory. En el diagrama de comunicaciones de «Comentar una aplicación web en marcha», la flecha de la aplicación a sf_proxy bajaba pegada al borde izquierdo de los contenedores y se confundía con él.
