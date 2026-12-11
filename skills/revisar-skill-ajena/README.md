# revisar-skill-ajena

Skill para Claude Code que revisa una skill o plugin de internet **sin ejecutarlo** y da un semáforo ROJO / AMARILLO / VERDE antes de que lo instales.

## Qué hace

- Lee una carpeta o un `.zip` (el zip se lee con `zipfile`, sin extraer a disco; protege contra rutas `..` y zip bombs por tamaño).
- Busca lo que se ejecuta solo o pide cosas peligrosas: hooks, `.mcp.json`, `.lsp.json`, monitores, `bin/`, `allowed-tools` con Bash libre, descargas canalizadas a la shell, PowerShell codificado, base64 ejecutado, `runOn: folderOpen`, escritura en `settings.json` o perfiles de shell, lectura de secretos con envío por red, binarios, URLs externas, ofuscación e instalaciones de paquetes.
- Devuelve el semáforo y la lista `archivo:línea:regla:fragmento` (fragmento de máx. 120 caracteres).
- Código de salida: 0 VERDE, 1 AMARILLO, 2 ROJO, 3 error de uso.

## Uso

Como skill: copia la carpeta a `~/.claude/skills/revisar-skill-ajena/` y di «¿es segura esta skill?» o «revisar plugin antes de instalar».

Directo (Python 3.10+, solo biblioteca estándar; Windows, macOS y Linux):

```
python revisar_skill.py RUTA_O_ZIP
python revisar_skill.py RUTA_O_ZIP --json
python revisar_skill.py RUTA_O_ZIP --excluir "tests/*"
```

Tests: `python -B -m unittest discover -s tests -t .`

## Muestras y auto-escaneo

`tests/muestras/` guarda muestras **falsas e inofensivas** (texto que imita los patrones, con `example.com`; nada se ejecuta nunca). Por eso, si escaneas la carpeta de esta misma skill, saldrá ROJO en `tests/` y `revisar_skill.py`: es esperado. No hay exclusiones automáticas (así una skill ajena no puede esconderse con un nombre parecido); usa `--excluir "tests/*" --excluir revisar_skill.py` de forma explícita. El zip con ruta `..` y el binario falso se crean en una carpeta temporal durante los tests, no se guardan en el repo.

## Límites

- Es análisis **estático por patrones**: no detecta todo (código muy ofuscado, payloads que se arman en tiempo de ejecución, dependencias comprometidas, instrucciones maliciosas escritas en lenguaje natural).
- VERDE no es garantía; AMARILLO exige que una persona decida; los falsos positivos existen (por ejemplo un `npx` en la documentación).
- No revisa dependencias descargadas después de instalar ni `.git/` ni `node_modules/`.
- Para código de un proyecto completo (no una skill) usa una revisión de proyecto.

## Créditos

Idea de semáforo y flujo de revisión previa inspiradas en la skill `revisar-proyecto` de este mismo repo. Qué archivos de un plugin se ejecutan solos, según la documentación oficial de Claude Code (https://code.claude.com/docs/en/plugins-reference). Sin código de terceros.
