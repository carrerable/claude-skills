# Evals de resultado: taller-de-skills

Seis casos con entrada, salida esperada y cómo comprobarla. Las comprobaciones con script se ejecutan desde la carpeta de la skill.

## Caso 1: skill buena pasa el validador

- **Entrada:** `python validar_skill.py ../pulir-prompt` (otra skill válida del repo) y `python validar_skill.py .`.
- **Debe salir:** código de salida 0; la línea final dice `OK` y `0 error(es)`. Puede haber avisos.
- **Comprobación:** script. `echo $?` (o `$LASTEXITCODE` en PowerShell) vale 0.

## Caso 2: skill con BOM y descripción de 400 caracteres falla

- **Entrada:** una carpeta `malo/` con `SKILL.md` que empieza con los bytes `EF BB BF`, `name: malo` y una `description` de 400 letras.
- **Debe salir:** código de salida 1; un `[ERROR]` que menciona «BOM» y explica cómo guardar sin BOM; un `[AVISO]` que menciona 400 caracteres.
- **Comprobación:** script. Lo cubre `tests/test_validar_skill.py::test_cli_exit_codes_y_json` y se puede repetir a mano con `--json` (campo `ok` en `false`).

## Caso 3: entrevista de creación produce una skill válida

- **Entrada:** pedir «quiero crear una skill que me resuma correos» y responder la entrevista (tarea: resumir correos; cuándo: «resúmeme mis correos», «qué me escribieron hoy»; cuándo no: redactar o enviar correos; no tocar: la bandeja).
- **Debe salir:** una carpeta `resumir-correos/` con `SKILL.md` cuyo `name` es `resumir-correos`, con `description` de 250 caracteres o menos que incluye las frases de «cuándo» y un «No la uses para…», y una sección de lo que NO hace. También `evals/disparo.json` con al menos 6 frases en `debe` y 4 en `no_debe`.
- **Comprobación:** checklist. (1) `python validar_skill.py resumir-correos` sale 0 sin avisos de descripción. (2) El archivo no empieza con BOM. (3) Ningún archivo previo del usuario fue sobrescrito (la skill preguntó antes si la carpeta existía). (4) `disparo.json` cumple los mínimos.

## Caso 4: la skill probada se activa en una corrida real

- **Entrada:** `python probar_disparo.py . evals/disparo.json --modelo sonnet --salida ../../evals-resultados/taller-de-skills.md`.
- **Debe salir:** informe en Markdown con veredicto por frase; código 0 si hay 5/6 o más aciertos en `debe` y 0 falsos positivos.
- **Comprobación:** script (requiere Claude Code con sesión iniciada; consume cupo). Los resultados de la corrida real están en `evals-resultados/taller-de-skills.md` del repo.

## Caso 5: sin sesión iniciada se informa como error, no como fallo de la skill

- **Entrada:** `claude -p` termina con «Not logged in · Please run /login», ya sea dentro del JSON de resultado o por stdout/stderr sin JSON.
- **Debe salir:** la corrida queda como `error` (no como FALLO ni FALSO POSITIVO) con el mensaje «Claude Code no tiene sesión iniciada…».
- **Comprobación:** script. Lo cubren `tests/test_probar_disparo.py::test_sin_sesion_es_error_no_fallo` y `::test_sin_sesion_por_stdout_sin_json`; el de cupo, `::test_error_de_cupo`.

## Caso 6: YAML válido del frontmatter no da falsos errores

- **Entrada:** `SKILL.md` con `description` en bloque plegado, en varias líneas planas, `metadata` anidado o `allowed-tools` en lista.
- **Debe salir:** el validador los lee bien y no reporta error por la forma del YAML.
- **Comprobación:** script. Lo cubren `tests/test_validar_skill.py::test_descripcion_en_bloque_plegado`, `::test_yaml_descripcion_plana_continuada`, `::test_yaml_metadata_anidado` y `::test_yaml_allowed_tools_en_lista`. Los enlaces dentro de tablas o bloques de código no cuentan como archivos referenciados (`::test_enlaces_en_tabla_y_bloque_de_codigo_se_ignoran`).
