# Cada sesión guarda y borra solo sus páginas de sf_proxy

Las páginas abiertas con sf_proxy se guardan por sesión y por proyecto, no en una entrada común a todas las sesiones. Otra sesión, o un /clear hecho en ella, no pisa ni desconecta las páginas de esta; un /clear borra solo las de su propia sesión, y lo que una sesión deja sin cerrar se olvida a los 7 días.

Por qué: con una sola entrada común, otra sesión o un /clear pisaban las páginas abiertas y dejaban sin conexión, por ejemplo, el informe «Fallos de ReHuse». Es la opción A de las tres que se estudiaron, la recomendada, y la más simple de las que mantienen cada página conectada a su sesión (tarea 548).
