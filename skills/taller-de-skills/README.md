# taller-de-skills

Crea, revisa y prueba skills de Claude Code en español, sin necesidad de saber programar.

## Qué hace

- **Crear:** una entrevista corta (qué tarea, cuándo activarse, cuándo no, qué no tocar) y genera un `SKILL.md` con buenas prácticas.
- **Validar** (`validar_skill.py`): frontmatter válido, `name` igual a la carpeta, descripción de 250 caracteres o menos (error si pasa de 1024, límite conservador de este validador; aviso si no dice cuándo usarla), BOM, saltos de línea mezclados, rutas personales, cuerpo de más de 500 líneas y archivos referenciados que no existen.
- **Probar disparo** (`probar_disparo.py`): corre `claude -p` por cada frase de un `disparo.json` en una carpeta temporal aislada y reporta aciertos, fallos y falsos positivos.
- Explica en llano por qué una skill no se activa y cómo arreglarlo.

## Requisitos

- Python 3.10 o superior (solo biblioteca estándar).
- Claude Code CLI instalado y con sesión iniciada (solo para `probar_disparo.py`; cada frase es una llamada al modelo y gasta cupo).
- Funciona en Windows, macOS y Linux.
- `probar_disparo.py` da a Claude las herramientas Skill y Read. No pruebes skills de terceros sin pasarlas antes por `revisar-skill-ajena`.

## Uso

```
python validar_skill.py <carpeta_de_la_skill> [--json]
python probar_disparo.py <carpeta_de_la_skill> <disparo.json> [--modelo sonnet] [--repeticiones 1] [--salida informe.md]
```

`disparo.json`:

```json
{"debe": ["frase que debe activarla", "..."], "no_debe": ["frase que no", "..."]}
```

Códigos de salida: 0 si todo bien (validador: sin errores; probador: cumple el umbral de al menos 5 de cada 6 frases `debe` y 0 falsos positivos) y 1 si no. El probador sale con 2 si no se pudo probar (sin sesión, sin cupo o claude no instalado).

Tests: `python -m unittest discover -s tests` desde esta carpeta.

## Cómo se aísla la prueba

`probar_disparo.py` copia la skill a `.claude/skills/<nombre>/` dentro de una carpeta temporal y lanza `claude` con `--setting-sources project`, `--strict-mcp-config`, `--no-session-persistence`, `--max-turns 1`, `--tools Skill,Read` y `--model` explícito, para que no influyan tus skills, plugins ni hooks personales. Quita la variable `CLAUDECODE` del proceso hijo. No usa `--bare` porque exige clave de API y no lee el inicio de sesión normal.

## Créditos

La idea de medir el disparo con `claude -p` y `--output-format stream-json` (contar un `tool_use` de `Skill`) se inspira en el `skill-creator` de [anthropics/skills](https://github.com/anthropics/skills). Ese repositorio no declara licencia, así que solo se tomó como idea: no se copió código.
