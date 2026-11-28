# Un flujo que sale de una carpeta sale de ella cuanto antes, y los que salen se reparten entre los dos lados

Regla: con una carpeta abierta, un flujo que va a otra carpeta o a una caja de fuera sale de su carpeta por el borde más cercano a su caja, nada más salir de ella, y sigue por fuera; no recorre el interior de la carpeta junto a su borde. Los flujos que salen de una carpeta se reparten entre los dos lados: en vertical, unos por la izquierda y otros por la derecha; en horizontal, unos por arriba y otros por abajo, según quede más cerca su destino y sin cruzarse.

Porqué: en «De las ramas locales a GitHub», la salida «NO: PUSH» de la decisión bajaba pegada al borde izquierdo por dentro de la carpeta, pasando junto a dos cajas que no eran suyas, y todas las salidas iban por el mismo lado; se leía como parte del interior y amontonaba las líneas (norma del propietario, 28/11/2026, tarea 483).
