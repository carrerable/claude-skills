# revisar-skill-ajena

Skill para Claude Code que revisa una skill o plugin de internet **sin ejecutarlo** y da un semáforo ROJO / AMARILLO / VERDE antes de que lo instales.

## Qué hace

- Lee una carpeta o un `.zip` (el zip se lee con `zipfile`, sin extraer a disco; protege contra rutas `..` y zip bombs por tamaño, no sigue enlaces simbólicos y rechaza zips con más de 10.000 entradas).
- Busca lo que se ejecuta solo o pide cosas peligrosas: hooks, `.mcp.json`, `.lsp.json`, monitores, `bin/`, `allowed-tools` con Bash libre, descargas canalizadas a la shell, PowerShell codificado, base64 ejecutado, `runOn: folderOpen`, escritura en `settings.json` o perfiles de shell, lectura de secretos con envío por red, binarios, hooks de git activos, `settings.json` de Claude incluidos, URLs externas, ofuscación e instalaciones de paquetes.
- No se salta carpetas en silencio: `node_modules/` y `__pycache__/` no se recorren pero se marcan AMARILLO; de `.git/` revisa `config` y los hooks activos, también los de submódulos (`.git/modules/**`); el resto de `.git/modules/` y `.git/worktrees/` sale AMARILLO `git-metadatos` (uno por carpeta), y un archivo `.git` con `gitdir:` sale AMARILLO `git-redireccion` con su destino (si el destino está dentro del paquete, se revisa como un `.git`). Lee scripts en UTF-16 con BOM (y, por si la marca es falsa, también como UTF-8). Detecta ejecutables renombrados (un `.exe` llamado `.zip`) por su cabecera.
- **Nada se salta por su nombre, su cabecera o su rol** (v1.2.2): una extensión, una firma de medio, una carpeta `.git` o un rol de git no hacen que un archivo deje de analizarse; como mucho bajan el aviso.
- Archivos con bytes nulos: siempre se revisan quitando los nulos, con cada tramo de nulos como salto de línea (lo que va detrás de una cabecera se puede extraer y ejecutar aparte) y, si cerca de la mitad son nulos, como UTF-16 sin BOM. Un medio con firma **fuerte** que coincide con su extensión (PNG con `IHDR`, JPEG, GIF, WEBP, PDF, WOFF/WOFF2, OTF `OTTO`, MP4/MOV, OGG, WAV, `.DS_Store`) no se avisa y de él solo cuentan los hallazgos ROJO (sus metadatos traen URLs y bloques largos que darían falsos AMARILLO). Con firma **débil** (BMP `BM`, MP3 `ID3`, TTF `true` o `00 01 00 00`, ICO/CUR) o sin firma sale AMARILLO (`archivo-con-nulos` o `script-no-legible`) y se reportan todos sus hallazgos.
- **Ninguna lectura sustituye al texto completo** (v1.2.3): los tipos de texto (scripts, `.md`, `.json`, `.txt`, `.yml`, `.toml`, archivos sin extensión o que empiezan por `#!`…) se revisan siempre con el texto entero decodificado, aunque traigan bytes nulos o parezcan binarios; la lectura por cadenas ASCII (como `strings`) solo se añade. Si un archivo trae cualquier byte fuera del ASCII imprimible (bytes altos, de control o nulos), se revisa además **sin esos bytes**: `cu<0xff>rl` se lee `curl` y un payload partido por bytes altos se vuelve a unir. Solo los binarios de verdad de un tipo que no es texto (comprimido, medio con firma fuerte o más de la mitad de bytes no imprimibles) usan la vía rápida por cadenas, y también llevan la lectura sin bytes no ASCII. Un filtro por palabras clave evita probar cada regla en las líneas que no pueden casar con ella (no cambia lo que se detecta): un binario o un script de 2 MB se revisa en menos de un segundo.
- Los comprimidos (`.zip`, `.gz`, `.7z`...) con cabecera válida salen AMARILLO porque no se descomprimen, pero sus bytes se revisan igual: un payload en texto detrás de 2 bytes de cabecera sale ROJO.
- Interior de `.git/`: además de `config` y hooks, todo lo demás (`objects/`, `refs/`, `info/`, `*.sample`, metadatos de submódulos) se revisa y solo cuenta lo ROJO; un clon normal sigue VERDE. Si varias redirecciones `gitdir:` cubren el mismo archivo gana el rol más grave (hook > config), y un archivo con rol de git se revisa también como archivo normal: solo se omiten las URLs del `.git/config` real de la raíz.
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
- De un medio con firma fuerte, un comprimido o el interior de `.git/` solo se reportan hallazgos ROJO: lo que sería AMARILLO ahí dentro (una URL, una instalación de paquetes) no se muestra. Lo que va comprimido (dentro de un `.gz`, un `.zip` interno o un objeto de git) no se descomprime ni se revisa.
- Un `gitdir:` que apunta fuera del paquete solo se avisa.
- Una descarga guardada en una variable y ejecutada en otra línea (por ejemplo, en PowerShell) queda solo AMARILLO por «script con red».
- La ofuscación que arma el comando en tiempo de ejecución (cadenas concatenadas, variables de entorno) no se detecta.
- Para código de un proyecto completo (no una skill) usa una revisión de proyecto.

## Créditos

Idea de semáforo y flujo de revisión previa inspiradas en la skill `revisar-proyecto` de este mismo repo. Qué archivos de un plugin se ejecutan solos, según la documentación oficial de Claude Code (https://code.claude.com/docs/en/plugins-reference). Sin código de terceros.
