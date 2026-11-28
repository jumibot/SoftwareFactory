# Lo que la orden de comprobar ha visto lanzar se guarda en sf/, versionado en develop

Regla: lo que comprobar.py ha visto lanzar en un proyecto (sus comprobaciones, lo que cubre cada una, las órdenes propias y sus duraciones) es información de la SF sobre el proyecto y se guarda en su carpeta sf/, como las decisiones, versionado en develop y compartido por todas sus carpetas de trabajo y máquinas. Se hace commit en develop, sin cambiar la rama activa, solo cuando cambia lo que importa: una comprobación nueva o que desaparece, lo que cubre cada una o una orden propia añadida u olvidada. Las duraciones se ponen al día en el archivo y viajan con el siguiente commit, sin uno propio.

Porqué: es información que usa la SF cada vez que lanza tests; en la carpeta de un worktree se perdía al cerrar la tarea, y fuera de git no la compartían las máquinas; un commit por vuelta llenaría develop de commits sin interés (norma del propietario, 28/11/2026, tarea 485).
