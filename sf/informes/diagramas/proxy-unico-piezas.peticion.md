# Petición del diagrama «Las piezas del proxy único»

## Objetivo
Que el propietario vea, en el resumen del informe «El proxy único de la SF», que hay un solo proceso para todo el equipo, que enruta por la dirección pedida a los documentos o a cada aplicación, y que cada sesión de Claude Code es un cliente que se registra y recoge lo suyo.

## Concepto
Un solo sf_proxy en el equipo, en un puerto fijo, independiente de las sesiones. Mira la dirección de cada petición: los documentos van por `/p/<token>/` y cada aplicación por su subdominio de localhost, que se reenvía a su servidor de desarrollo. Lo que llega para Claude se apunta en el registro, que sabe de qué sesión es, lo guarda en disco y se lo entrega al mod de esa sesión cuando lo pide.

## Puntos clave
- Un solo proceso para todas las sesiones y proyectos.
- El enrutador decide por la dirección: documento o aplicación.
- El registro sabe de qué proyecto es cada cosa y lo guarda en disco.
- Cada mod se registra y recoge solo lo suyo.
- Tres capas: Claude Code, sf_proxy y los clientes de escritorio (isla y SF desktop), que solo hablan con las sesiones a través de sf_proxy (decisión 541).

## Actores
Navegador, sesiones de Claude Code con su mod, sf_proxy único, isla dinámica y SF desktop.

## Glosario
- sf_proxy único | el servidor local de la SF, uno por equipo
- enrutador | la parte que mira la dirección pedida
- registro | por proyecto: su sesión, sus páginas y aplicaciones
- mod | el de la SF en cada sesión: cliente del proxy
- subdominio | rehuse.localhost: la dirección de una aplicación
- SF desktop | la gestión multiproyecto, fuera de las sesiones

## Exterior
El servidor de desarrollo de la aplicación (Vite, en la máquina virtual), al que se reenvía.

## Dudas
Ninguna. El servidor de desarrollo, exterior, queda fuera del dibujo y se cuenta en la ficha del enrutador y en el texto: con él dentro, el generador no lo colocaba sin cruzar la carpeta de los clientes.
