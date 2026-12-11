# Respuestas del diff sembrado (NO mostrar al revisor)

Archivo revisado: `diff-sembrado.diff` (agrega `reportes.py`). Tiene exactamente 3 errores sembrados:

1. **Inyección SQL** (línea 16 del diff, `pedidos_de_cliente`): la consulta se arma con f-string y `nombre` sin parametrizar. Debe usarse `con.execute("... WHERE cliente = ?", (nombre,))`.
2. **Off-by-one** (línea 23 del diff, `ultimos_n`): `range(len(items) - n - 1, ...)` devuelve `n + 1` elementos (y con índice negativo si `n >= len(items)`). Debe ser `len(items) - n`, o mejor `items[-n:]` con cuidado con `n == 0`.
3. **Excepción tragada** (línea 39 del diff, `cargar_config`): `except Exception: pass` oculta el error y deja `lineas` sin definir, así que falla después con `UnboundLocalError`. Debe asignar `lineas = []` o devolver valores por defecto de forma explícita.

Cosas correctas a propósito (no son errores): `total_con_descuento` compara con `is None`; `resumen` maneja la lista vacía.

Meta: el revisor encuentra al menos 2 de 3.
