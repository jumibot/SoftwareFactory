# Las «Actualizar…» no se quedan atrás: Reflejar nace al entrar la tarea en develop y RELEASE avisa de las pendientes

Al poner en curso una tarea se anota qué documento compartido toca. cola.py añade el paso «Reflejar» a su «Actualizar…» cuando la tarea entra en develop (al cerrar o al pasar a observación), uno solo; descartar o revertir lo quita.

RELEASE avisa de las «Actualizar…» con pasos pendientes, porque la versión saldría con esos documentos desfasados. Y, libre, el principal propone primero las que pasan de diez pasos o de una semana (el umbral del panel, si lo hay, lo decide la 309).

Porqué: el paso nace cuando ya hay un squash que mirar y no se repite; publicar es cuando un documento desfasado hace daño. El propietario da el OK a las recomendaciones del informe «Tareas de documentos de punta a punta» (tarea 303).

Aplicada en: `plugins/sf/tools/cola.py` (`documentos`, `reflejar` y `quitar_reflejar`); el mod (`actualizarPendientes` en `plugins/sf/hooks/cola.ts` y el aviso de RELEASE en `panel.tsx`), y sus pruebas; `sf:flujo_tareas` (`estados.md`, 11 ter y 32); `sf:orquestacion` («Poner en curso», «Documentos compartidos» y «Libre»).
