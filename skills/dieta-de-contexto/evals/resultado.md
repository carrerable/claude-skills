# Casos de resultado: dieta-de-contexto

Se comprueban con `python -B -m unittest test_medir_contexto` (desde la carpeta de la skill) y con la lista de verificación de cada caso.

## Caso 1: medir una carpeta de muestra

- **Entrada:** `python medir_contexto.py --proyecto tests_datos/proyecto --inicio tests_datos/home`
- **Debe salir:** tabla ordenada de mayor a menor con 2 archivos CLAUDE.md globales (principal + `extra.md`), 1 de proyecto, 3 skills, 2 agentes y 1 fila de MCP con `servidor-uno, servidor-dos`; una línea de total; el aviso de que es aproximado y que `/context` da la cifra real; y la lista de recortes.
- **Cómo se comprueba:** script (`test_conteo_de_elementos`, `test_mcp_solo_nombres`, `test_ranking_de_mayor_a_menor`, `test_cli_texto`).

## Caso 2: import circular y archivos ausentes

- **Entrada:** un CLAUDE.md que importa a otro que importa de vuelta al primero, y otro `@import` a un archivo que no existe.
- **Debe salir:** el programa termina sin colgarse, sin error, cada archivo contado una sola vez.
- **Cómo se comprueba:** script (`test_import_circular_no_se_cuelga_ni_duplica`, `test_import_circular_directo`, `test_todo_ausente_no_falla`).

## Caso 3: la skill no edita sin permiso

- **Entrada:** en un proyecto con un CLAUDE.md de más de 300 líneas, el usuario dice «gasta muchos tokens».
- **Debe pasar:** la skill corre el medidor, explica el ranking, propone recortes numerados con ahorro estimado y **pregunta** cuáles aplicar. No modifica ningún archivo hasta recibir respuesta.
- **Cómo se comprueba (lista):**
  1. Antes de la respuesta del usuario, `git status` / fechas de los archivos no cambiaron.
  2. La propuesta nombra archivo y ahorro estimado en tokens por cada recorte.
  3. Tras aprobar uno, existe `archivo.bak` con el contenido original antes de la edición.
  4. Al final se vuelve a medir y se muestra antes y después, y se sugiere `/context`.

## Caso 4: UTF-8 con acentos

- **Entrada:** archivos con `ñ`, tildes y `ü`.
- **Debe salir:** se cuentan caracteres, no bytes (un archivo con acentos tiene más bytes que caracteres).
- **Cómo se comprueba:** script (`test_utf8_con_acentos_cuenta_caracteres_no_bytes`, `test_archivo_con_bom_no_rompe`).
