# Prueba piloto de una skill gráfica

Para saber si una skill que dibuja (diagramas, infografías) funciona, y no si quien la prueba sabe dibujar (decisiones 424 y 425).

1. **La referencia la hace el agente principal, y es lo único que hace**: el dibujo con que se compara.
2. **La entrada la escribe quien conoce el tema**: el subagente de la tarea de la que sale el gráfico escribe el objetivo, el concepto, los puntos clave, el glosario y los demás datos, sin ver la referencia. Ni se sacan de ella ni los redacta el principal: llevarían sus cajas y sus conexiones.
3. **Cada gráfico, en un subagente nuevo**: uno por esquema y por variante (con y sin glosario, hoy y propuesta), sin la conversación ni los otros gráficos, con el mismo `model` en todos.
4. **Un encargo fijo**, igual para todos: la skill, la entrada y dónde dejar el resultado. Solo cambia lo que se prueba. No lleva consejos, ni correcciones de otro gráfico, ni la referencia.
5. **La lectura en frío, una por versión**, cada una en otro subagente nuevo ([lectura-en-frio.md](lectura-en-frio.md)).
6. **Se comparan** las lecturas con el concepto, y cada gráfico, con la referencia. Lo que falla se arregla en la skill, no en el dibujo, y se repite desde cero con subagentes nuevos.
