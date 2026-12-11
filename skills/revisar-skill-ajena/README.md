# revisar-skill-ajena

Skill para Claude Code que revisa una skill o plugin de internet **sin ejecutarlo** y da un semáforo ROJO / AMARILLO / VERDE antes de que lo instales.

## Qué hace

- Lee una carpeta o un `.zip` (el zip se lee con `zipfile`, sin extraer a disco; protege contra rutas `..` y zip bombs por tamaño, no sigue enlaces simbólicos y rechaza zips con más de 10.000 entradas).
- Busca lo que se ejecuta solo o pide cosas peligrosas: hooks, `.mcp.json`, `.lsp.json`, monitores, `bin/`, `allowed-tools` con Bash libre, descargas canalizadas a la shell, PowerShell codificado, base64 ejecutado, `runOn: folderOpen`, escritura en `settings.json` o perfiles de shell, lectura de secretos con envío por red, binarios, hooks de git activos, `settings.json` de Claude incluidos, URLs externas, ofuscación e instalaciones de paquetes.
- No se salta carpetas en silencio: `node_modules/` y `__pycache__/` no se recorren pero se marcan AMARILLO; de `.git/` revisa `config` y los hooks activos. Lee scripts en UTF-16 con BOM (y, por si la marca es falsa, también como UTF-8) y avisa de los que no puede leer como texto. Detecta ejecutables renombrados (un `.exe` llamado `.zip`) por su cabecera.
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

Las muestras de los tests son **falsas e inofensivas** (texto que imita los patrones, con `example.com`; nada se ejecuta nunca). Las ROJAS, el zip con ruta `..` y el binario falso se generan en una carpeta temporal durante los tests, con las palabras sensibles partidas, y no se guardan en el repo; en `tests/muestras/` solo quedan muestras AMARILLAS y VERDES.

`revisar_skill.py` está escrito para no marcarse a sí mismo: el paquete descargable escaneado sale **AMARILLO** (por `script-con-red` y `url-externa`, que son sus propias reglas y el enlace a la documentación), no ROJO. Si escaneas la carpeta completa del repo, `tests/` sí da hallazgos; es esperado. No hay exclusiones automáticas (así una skill ajena no puede esconderse con un nombre parecido); usa `--excluir "tests/*"` de forma explícita.

## Qué va en el paquete descargable

El zip que se publica lleva **solo** estos tres archivos, dentro de la carpeta `revisar-skill-ajena/`:

- `SKILL.md`
- `README.md`
- `revisar_skill.py`

Quedan fuera `tests/` (con `muestras/`), `evals/`, `__pycache__/` y cualquier `*.pyc`. El test `test_paquete_descargable_no_es_rojo` comprueba que esos tres archivos, escaneados juntos, no salen ROJO.

## Límites

- Es análisis **estático por patrones**: no detecta todo (código muy ofuscado, payloads que se arman en tiempo de ejecución, dependencias comprometidas, instrucciones maliciosas escritas en lenguaje natural).
- VERDE no es garantía; AMARILLO exige que una persona decida; los falsos positivos existen (por ejemplo un `npx` en la documentación).
- No revisa dependencias descargadas después de instalar, ni el contenido de `node_modules/`, `__pycache__/` o archivos comprimidos dentro de la skill (los marca AMARILLO para que decidas).
- Si escaneas una skill tuya, borra antes `__pycache__/` (se regenera solo) para que no salga AMARILLO por `directorio-omitido`.
- Una descarga guardada en una variable y ejecutada en otra línea (por ejemplo, en PowerShell) queda solo AMARILLO por «script con red».
- La ofuscación que arma el comando en tiempo de ejecución (cadenas concatenadas, variables de entorno) no se detecta.
- Para código de un proyecto completo (no una skill) usa una revisión de proyecto.

## Créditos

Idea de semáforo y flujo de revisión previa inspiradas en la skill `revisar-proyecto` de este mismo repo. Qué archivos de un plugin se ejecutan solos, según la documentación oficial de Claude Code (https://code.claude.com/docs/en/plugins-reference). Sin código de terceros.
