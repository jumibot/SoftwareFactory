# sf_proxy pasará a ser parte de la isla de escritorio

Cuando se construya la isla de escritorio, sf_proxy será parte de ella: el servidor que sirve las páginas y las aplicaciones con su token, recoge sus peticiones y las lleva a Claude vivirá en la isla, no como un hijo del mod que nace y muere con cada sesión de Claude Code.

Por qué: la isla es el canal entre el propietario y Claude y el monitor de los cambios (decisión 518); si sf_proxy vive en ella, hay una sola pieza en el escritorio que sirve, enruta y sigue todo, y deja de depender de la vida de cada sesión (tarea 549).
