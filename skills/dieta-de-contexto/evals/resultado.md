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

## Caso 5: plugins habilitados

- **Entrada:** un plugin instalado y habilitado en `enabledPlugins`, con skills, agentes y comandos; variantes deshabilitado, anulado por `settings.local.json`, sin `installed_plugins.json`, ruta inexistente, y rutas propias declaradas en `.claude-plugin/plugin.json`.
- **Debe salir:** solo los plugins habilitados suman filas «(plugin <nombre>)»; las rutas declaradas dentro de la raíz del plugin se cuentan una vez; las que salen de la raíz o repiten la carpeta por defecto no se cuentan.
- **Cómo se comprueba:** script (`test_plugin_habilitado_se_cuenta`, `test_plugin_deshabilitado_no_se_cuenta`, `test_proyecto_local_manda_sobre_home`, `test_sin_installed_plugins_no_falla`, `test_install_path_inexistente_no_falla`, `test_plugin_json_ruta_declarada_se_cuenta_una_vez`, `test_plugin_json_ruta_fuera_de_la_raiz_no_se_cuenta`, `test_plugin_json_ruta_igual_a_la_por_defecto_no_duplica`).

## Caso 6: carpetas superiores y reglas

- **Entrada:** CLAUDE.md en carpetas superiores al proyecto, y reglas `.claude/rules/*.md` con y sin `paths:`.
- **Debe salir:** se cuentan los CLAUDE.md de las carpetas superiores; las reglas sin `paths:` suman y las que llevan `paths:` no (no cargan al arrancar).
- **Cómo se comprueba:** script (`test_claude_md_de_carpetas_superiores`, `test_reglas_sin_paths_se_cuentan_y_con_paths_no`).

## Caso 7: honestidad de las cifras

- **Entrada:** archivos con descripciones largas y una memoria de más de 200 líneas.
- **Debe salir:** cada recorte indica su tipo, la memoria se limita a 200 líneas y el texto del total aclara qué es carga fija y que la cifra es aproximada.
- **Cómo se comprueba:** script (`test_recortes_marcan_tipo`, `test_memoria_se_limita_a_200_lineas`, `test_texto_total_aclara_carga_fija`).
