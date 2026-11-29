# El aspecto de los documentos se ajusta solo en el estilo del proyecto, no con un tema en identidad.json

La clave «tema» de identidad.json desaparece en todos los proyectos. El aspecto de los documentos se fija y se ajusta solo en docs/identidad/estilo.json, con la skill fijar_estilo. Un proyecto sin estilo.json sale con el estilo por defecto y el generador avisa de que lo fije; ya no elige un tema por identidad.json.

Por qué: había dos sitios para el mismo ajuste, y el de identidad.json no hacía nada en cuanto existía estilo.json, lo que confundía (norma del propietario, 29-11-2026).
