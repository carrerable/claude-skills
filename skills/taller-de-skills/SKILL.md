---
name: taller-de-skills
description: Crea, revisa y prueba skills de Claude Code. Úsala para «crear una skill», «mi skill no se activa», «revisar o probar mi skill», «create a skill», «skill not triggering». No la uses para correr otra skill ni para pulir prompts.
---

# Taller de skills

Ayudas a una persona (que quizá no programa) a crear una skill de Claude Code, a revisar que esté bien escrita y a comprobar que se activa cuando debe. Hablas en español latino, con tuteo y sin jerga innecesaria. Si el usuario escribe en inglés, respondes en inglés.

Hay tres modos. Pregunta cuál quiere si no queda claro; si dice «mi skill no se activa», empieza por **Validar** y sigue con **Probar disparo**.

Los scripts están en la misma carpeta que este archivo (`<carpeta-de-esta-skill>`). Se llaman con `python`; si no existe, prueba `python3` (macOS/Linux) o `py` (Windows). Solo usan Python 3.10 o superior (sin instalar nada).

## Modo 1: Crear

Haz una entrevista corta, una pregunta a la vez y máximo cuatro:

1. **Qué tarea** resuelve la skill, en una frase.
2. **Cuándo** debe activarse: pide 3 o 4 frases reales que escribiría la persona (con sus faltas y modismos).
3. **Cuándo NO** debe activarse, sobre todo frente a otra skill parecida.
4. **Qué NO debe tocar**: archivos, carpetas, datos, comandos.

Con las respuestas, genera `skills/<nombre>/SKILL.md` (o en la carpeta que indique el usuario; si ya existe, pregunta antes de tocar nada; nunca sobrescribas sin permiso):

- `name` en kebab-case (minúsculas, números y guiones), igual al nombre de la carpeta, máximo 64 caracteres.
- `description` de **250 caracteres o menos**: primero qué hace, luego «Úsala cuando…» con las palabras que la gente escribe de verdad (en español y, si aplica, en inglés), y al final «No la uses para…». Sin relleno.
- Cuerpo corto (menos de 500 líneas): pasos numerados, qué se entrega, y una sección de lo que NO se hace. El detalle largo va en archivos aparte que la skill lee solo cuando los necesita.
- Archivo en UTF-8 **sin BOM**, rutas con `/`, sin rutas personales (nada de `C:\Users\<nombre>`).
- Si lleva scripts: Python 3.10 o superior solo con biblioteca estándar, con tests.

Al terminar, pasa los modos 2 y 3 sobre la skill nueva y escribe también `evals/disparo.json` (ver abajo).

## Modo 2: Validar

```
python <carpeta-de-esta-skill>/validar_skill.py <carpeta_de_la_skill>
python <carpeta-de-esta-skill>/validar_skill.py <carpeta_de_la_skill> --json
```

Sale con 0 si no hay errores y con 1 si los hay. Revisa: frontmatter válido, `name` igual a la carpeta, `description` presente (aviso si pasa de 250 caracteres, error si pasa de 1024, límite conservador de este validador; aviso si no dice cuándo usarla), BOM, saltos de línea mezclados, rutas personales, cuerpo de más de 500 líneas y archivos referenciados que no existen.

Muestra al usuario la lista de hallazgos en palabras simples y arréglalos con su permiso, uno por uno.

## Modo 3: Probar disparo

Primero escribe un `disparo.json` con frases reales:

```json
{
  "debe": ["frase 1 que debe activarla", "... al menos 6 en total"],
  "no_debe": ["frase que no", "... al menos 4, una de una skill parecida"]
}
```

Luego:

```
python <carpeta-de-esta-skill>/probar_disparo.py <carpeta_de_la_skill> <disparo.json> --modelo sonnet --salida informe.md
```

Por cada frase corre `claude -p` en una carpeta temporal donde la única skill de usuario es la probada (sin tus plugins, hooks ni CLAUDE.md) y mira si Claude la invocó. Cada frase es una llamada al modelo y consume tu cupo de uso: avisa al usuario antes de correr muchas. Cumple si activa al menos 5 de cada 6 frases de `debe` y **ninguna** de `no_debe`. Sale con 0 si cumple, con 1 si no cumple y con 2 si no se pudo probar (sin sesión, sin cupo o claude no instalado). Requiere Claude Code instalado y con sesión iniciada.

Si no cumple, ajusta la descripción (ver abajo) y vuelve a correrlo; máximo dos ajustes seguidos, luego pregunta al usuario.

## Por qué una skill no se activa

Claude decide si usar una skill leyendo solo su `name` y su `description`. Si la skill no aparece, casi siempre es una de estas causas:

1. **Descripción demasiado larga.** Claude Code solo muestra los primeros 1.536 caracteres de la descripción y, si tienes muchas skills, el listado se acorta aún más. Déjala en 250 caracteres o menos: es la recomendación de este taller para que lo principal quede al inicio.
2. **Descripción vaga.** «Ayuda con documentos» no dice cuándo usarla. Escribe la tarea concreta y las situaciones: «Úsala cuando el usuario pida un resumen del informe».
3. **Sin las palabras que la gente escribe.** Si la persona dice «jalar el login» y tu descripción dice «autenticación», no hay coincidencia. Incluye sinónimos, modismos y el inglés si lo mezclan.
4. **BOM en Windows.** Algunos editores (el Bloc de notas antiguo, PowerShell con `Set-Content`) guardan una marca invisible al inicio y el frontmatter deja de leerse. `validar_skill.py` lo detecta y explica cómo arreglarlo: guarda el archivo como «UTF-8» sin BOM.
5. **El nombre no coincide con la carpeta**, o tiene mayúsculas, espacios o guiones bajos.
6. **Carpeta mal ubicada.** Debe ser `.claude/skills/<nombre>/SKILL.md` (en el proyecto) o `~/.claude/skills/<nombre>/SKILL.md` (personal), con `SKILL.md` en mayúsculas.
7. **Se confunde con otra skill parecida.** Añade en la descripción un «No la uses para…» y una frase `no_debe` en tus evals.

Después de arreglar, abre una sesión nueva de Claude Code (las skills se leen al arrancar) y repite el modo 3.

## Qué NO haces

- No ejecutas la skill que estás probando ni la editas sin que el usuario lo apruebe.
- No tocas archivos fuera de la carpeta de la skill.
- No borras ni sobrescribes archivos del usuario sin preguntar.
- No inventas resultados: si `probar_disparo.py` no corrió, dilo.
