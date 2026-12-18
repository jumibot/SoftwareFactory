# Los retoques desde una aplicación en marcha pasan por el principal

Cada comentario sobre una aplicación en marcha llega al agente principal, que lanza un subagente por retoque o le pasa el encargo a uno vivo con SendMessage; sf_proxy no habla directamente con el subagente. Porque hoy Claude Code solo deja escribir a un subagente desde el principal. En una fase siguiente se valorará que sf_proxy hable directamente con un subagente de retoques, para ganar inmediatez, porque ese subagente ya tendrá el contexto. Tarea 549, pregunta 17.
