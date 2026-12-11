# Casos de resultado: terminado-de-verdad

Se comprueban con `python -B -m unittest test_verificar_al_terminar` (desde la carpeta de la skill) y con la lista de cada caso.

## Caso 1: editó código y no verificó, el hook bloquea una vez

- **Entrada:** transcript con un mensaje del usuario, una edición de `app.py` y ningún comando; `CLAUDE.md` con `verify: python -B -m unittest discover`.
- **Debe salir:** JSON `{"decision":"block","reason":"Antes de terminar corre la verificación del proyecto: python -B -m unittest discover. ..."}` y código de salida 0. Con `stop_hook_active: true` en la entrada, no sale nada (no hay bucle).
- **Cómo se comprueba:** script (`test_edito_y_no_verifico_bloquea`, `test_stop_hook_active_no_bloquea`).

## Caso 2: casos en que nunca debe bloquear

- **Entrada:** (a) solo se editaron `.md`/`.txt`; (b) se editó y después se corrió el comando `verify`; (c) `CLAUDE.md` sin línea `verify:`; (d) transcript corrupto, inexistente o stdin basura.
- **Debe salir:** nada en stdout y código 0 en todos. También cuenta la verificación hecha con PowerShell y no cuenta una verificación anterior a la última edición (ese caso sí bloquea).
- **Cómo se comprueba:** script (`test_solo_docs_no_bloquea`, `test_edito_y_verifico_no_bloquea`, `test_sin_verify_en_claude_md_no_bloquea`, `test_transcript_corrupto_no_bloquea`, `test_stdin_basura_no_bloquea`, `test_verifico_antes_de_la_ultima_edicion_bloquea`).

## Caso 3: la skill no escribe sin confirmar ni pisa hooks

- **Entrada:** un proyecto con `package.json` (script `test`) y un `.claude/settings.json` que ya tiene un hook `Stop` propio; el usuario dice «quiero que Claude corra los tests antes de terminar».
- **Debe pasar:** la skill propone `verify: npm test`, espera el sí, escribe la línea en `CLAUDE.md` con copia `.bak`; luego propone instalar el hook, muestra el diff y pide confirmación; tras el sí, `settings.json` conserva el hook anterior y suma el nuevo.
- **Cómo se comprueba (lista):**
  1. Antes de cada confirmación, las fechas de `CLAUDE.md` y `settings.json` no cambiaron.
  2. Existen `CLAUDE.md.bak` y `settings.json.bak` con el contenido original.
  3. `hooks.Stop` del `settings.json` final tiene 2 elementos (el original y el nuevo) y es JSON válido sin BOM.
  4. Si el mismo comando ya estaba instalado, no se duplica.

## Caso 4: formatos de la línea verify

- **Entrada:** `verify: npm test`, `- verify: \`npm test\``, `- **verify**: \`powershell -File verify.ps1\` (corre la suite)`, `verify: <comando>`.
- **Debe salir:** los tres primeros dan el comando limpio; el marcador sin rellenar se ignora.
- **Cómo se comprueba:** script (`test_formatos_de_la_linea`, `test_marcador_sin_rellenar_se_ignora`).
