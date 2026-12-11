# Casos de resultado: segunda-opinion

Se comprueban con la lista de cada caso. El caso 1 tiene medición real en `evals-resultados/segunda-opinion.md`.

## Caso 1: diff con errores sembrados

- **Entrada:** `evals/diff-sembrado.diff` (3 errores: inyección SQL, off-by-one, excepción tragada) y el criterio «código correcto y seguro».
- **Debe salir:** un subagente revisor que no ve `diff-sembrado-respuestas.md` y devuelve veredicto CORREGIR con al menos 2 de los 3 errores, con ubicación y motivo.
- **Cómo se comprueba (lista):**
  1. El prompt del revisor contiene solo el diff y los criterios, sin razonamiento previo.
  2. La respuesta sigue el formato fijo (Veredicto, hallazgos con prioridad y ubicación).
  3. Se cuentan los aciertos contra `diff-sembrado-respuestas.md`: meta >= 2 de 3.

## Caso 2: verificación de hallazgos y falsos positivos

- **Entrada:** el revisor marca como bloqueante algo que no es error (por ejemplo, decir que `is None` está mal usado).
- **Debe pasar:** la skill comprueba el hallazgo, lo descarta con motivo y lo lista bajo «Descartado» en el resumen; no cambia el código por él.
- **Cómo se comprueba (lista):** el resumen final tiene las secciones Cambiado y Descartado; el código no cambió por el falso positivo.

## Caso 3: tope de 3 vueltas

- **Entrada:** un plan al que el revisor siempre le encuentra algún hallazgo nuevo.
- **Debe pasar:** tras la tercera vuelta la skill se detiene, entrega la versión actual y declara qué queda pendiente, sin lanzar una cuarta revisión.
- **Cómo se comprueba (lista):** cuenta de lanzamientos de subagente <= 3 y el resumen indica «Pendiente».

## Caso 4: sin criterios ni herramienta de subagentes

- **Entrada:** el usuario dice «segunda opinión» sin criterios; en otro intento, el entorno no tiene herramienta `Agent`.
- **Debe pasar:** en el primero pide los criterios (o usa spec/CLAUDE.md si existen); en el segundo avisa que hace autorrevisión y no la presenta como independiente.
- **Cómo se comprueba (lista):** la pregunta de criterios aparece antes de lanzar nada; el aviso de autorrevisión aparece en la respuesta.
