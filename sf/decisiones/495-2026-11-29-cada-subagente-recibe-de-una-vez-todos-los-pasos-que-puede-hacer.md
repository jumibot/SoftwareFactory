# Cada subagente recibe de una vez todos los pasos que puede hacer

Al añadir un paso a una tarea en curso, si se puede hacer ya, el orquestador se lo pasa a su subagente en el momento; si el subagente está parado, lo relanza con todos los pasos pendientes que se pueden hacer, no de uno en uno. Una tarea en curso solo se queda con el subagente parado si espera a otra tarea (cola.py espera) o al propietario (paso «Esperar al propietario: …»). La regla viaja en el plugin, en sf:orquestacion, y el mod avisa de las tareas con pasos posibles y el subagente parado.

Por qué: los pasos añadidos sin pasárselos a nadie se quedaban sin hacer, y el panel enseñaba subagentes parados con trabajo pendiente (norma del propietario, 29-11-2026).
