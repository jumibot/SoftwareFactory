"""Genera una página de decisión: una página suelta que Claude prepara para que el propietario decida (tarea 475).

Uso:
    python <skills>/crear_documentos/scripts/decision_to_html.py <pagina>.md [opciones de documento_a_html.py]

Es el generador común con el perfil de la página de decisión (../assets/decision/perfil.json): una o varias
preguntas («::: preguntas») con sus opciones, que pueden enseñar una muestra de color o una vista de lo que proponen.
Cada pregunta abierta se contesta en la página (tools/kit_documentos/respuestas.js) y, abierta por sf_proxy, llega
al chat al pulsar «Enviar a Claude». La plantilla, en ../assets/decision/plantilla.md; «al-responder» de su cabecera
es la última línea del mensaje: lo que ha de hacer Claude con lo elegido.
"""
import runpy
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.argv[1:1] = ["--perfil", str(AQUI.parent / "assets" / "decision" / "perfil.json")]
runpy.run_path(str(AQUI / "documento_a_html.py"), run_name="__main__")
