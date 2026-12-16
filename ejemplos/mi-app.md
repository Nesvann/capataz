---
# Perfil de EJEMPLO con datos inventados. Para usarlo de plantilla, cópialo con `capataz.py nuevo`; para verlo funcionar,
# CAPATAZ_PERFIL=mi-app (sus rutas son ficticias: nunca se elige solo).
nombre: mi-app
raiz: ~/code/mi-app
modulos: memoria, pr
comando.claude.guardar: /checkpoint
comando.claude.salir: /exit
comando.claude.retomar: /resumen-para-retomar
comando.claude.limpiar: /clear
contexto.aviso: 200
contexto.lleno: 230
---
# Reglas del perfil mi-app (ejemplo)

- Eres el tab `capataz-mi-app`.
- **`panel.mi-app.example` es producción**: nada que escriba datos reales sin el sí del dueño en esta conversación.
- Lo que el cliente ficticio «Tienda Demo» hace por su cuenta (cobrar, mandar sus correos) no es tarjeta: se nombra una vez, en una línea, si nos detiene algo.
- Un tab con el contexto alto se rota (`docs/reglas.md`, «Rotar un tab») con el sí del dueño, solo si `capataz.py permite rotar <pane>` dice SÍ.
