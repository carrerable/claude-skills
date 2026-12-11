---
name: terminado-de-verdad
description: Evita que Claude diga «terminado» sin probar. Úsala si «Claude dice que terminó y no probó», quieres «definir verificación», un «comando verify», «que corra los tests antes de terminar» o una definition of done.
---

# Terminado de verdad

Claude a veces dice «listo» sin haber corrido los tests. Esta skill hace dos cosas: define **un comando de verificación** para el proyecto y, si quieres, instala un **hook Stop** que impide cerrar el turno si se editó código y no se corrió ese comando.

**Reglas de oro:** nunca escribas en `CLAUDE.md` ni en `settings.json` sin mostrar el cambio y recibir un sí claro. Nunca pises hooks que ya existan.

## Modo A: definir el comando de verificación

1. **Mira si ya existe.** Busca una línea `verify: <comando>` en el `CLAUDE.md` del proyecto (también la forma `- **verify**: \`comando\``). Si existe, muéstrala y pregunta si quiere cambiarla.
2. **Detecta el stack** leyendo solo lo necesario en la raíz del proyecto:
   - `package.json` → scripts `test`, `lint`, `build` (usa `npm test` o el gestor que corresponda: `pnpm`, `yarn`, `bun`).
   - `pytest.ini`, `pyproject.toml`, `tests/` → `python -m pytest` (o `python -B -m unittest discover` si usa unittest).
   - `Cargo.toml` → `cargo test`. `go.mod` → `go test ./...`.
   - `Makefile` con objetivo `test` o `check` → `make test`.
   - Si hay varios, propone uno que encadene lo esencial (por ejemplo `npm run lint && npm test`).
   - Si no detectas nada, pregunta al usuario qué comando usa para probar su proyecto.
3. **Propón y confirma.** Muestra el comando elegido, por qué, y la línea exacta que escribirás: `verify: <comando>`. Espera el sí.
4. **Escribe.** Haz copia `CLAUDE.md.bak` (si ya existe, `.bak2`, `.bak3`…) y añade la línea en una sección de comandos. Si no hay `CLAUDE.md`, pregunta antes de crearlo.
5. **Pruébalo.** Corre el comando una vez para comprobar que funciona y cuánto tarda; si tarda mucho (más de unos minutos), avisa: el hook lo exigirá en cada cierre de turno con ediciones de código.

## Modo B: instalar el hook Stop

1. Pregunta dónde: **proyecto** (`.claude/settings.json`, solo ese proyecto) o **global** (`~/.claude/settings.json`, todos). Recomienda proyecto.
2. Copia `verificar_al_terminar.py` a una ruta estable (por ejemplo `~/.claude/skills/terminado-de-verdad/`) si no está ya ahí.
3. Lee el `settings.json` destino. Si no existe, será `{}`. Si no es JSON válido, **detente** y avisa.
4. **Fusiona sin pisar:** añade un elemento al arreglo `hooks.Stop` (créalo si falta) con el comando del hook; conserva todo lo demás y cualquier hook Stop existente. Si ya está el mismo comando, no lo dupliques.
5. **Muestra el diff** (antes y después) y pide confirmación. Sin sí claro, no escribas.
6. Haz copia `settings.json.bak` (o `.bak2`…), escribe el archivo en UTF-8 sin BOM y vuelve a leerlo para comprobar que sigue siendo JSON válido.
7. El comando del hook, según sistema:
   - Windows (Git Bash o PowerShell): `python "$HOME/.claude/skills/terminado-de-verdad/verificar_al_terminar.py"` (la shell de los hooks no expande las variables de Windows con porcentaje; usa `$HOME`)
   - macOS / Linux: `python3 "$HOME/.claude/skills/terminado-de-verdad/verificar_al_terminar.py"`
   - En ambos casos añade `"timeout": 30` junto a `"type": "command"`.
8. Explica cómo se apaga: quitar ese elemento de `hooks.Stop` o restaurar el `.bak`.

## Qué hace el hook (dilo al usuario)

- Solo bloquea si **en el turno actual** hubo ediciones de archivos que no son `.md` ni `.txt` y **después de la última edición** no se corrió un comando de Bash o PowerShell que contenga el comando `verify`.
- Bloquea **una sola vez** por cierre: si Claude vuelve a intentar terminar, lo deja pasar (nunca hay bucle).
- Si no hay línea `verify:` en `CLAUDE.md`, o hay cualquier error, no hace nada.

## Límites que debes decir

- Solo comprueba que el comando se **ejecutó**, no que **pasó**: eso lo debe revisar Claude leyendo la salida.
- Reconoce el comando por texto: si Claude lo corre con otra forma (por ejemplo `npx jest` cuando `verify` dice `npm test`), el hook no lo verá.
- No ve ediciones hechas con comandos de shell (`sed`, `echo >`), solo las herramientas Edit, Write, MultiEdit y NotebookEdit.
- El transcript se escribe con un pequeño retraso; en casos raros el hook puede no ver la última acción.

## Cuándo NO usarla

- Si el usuario pide escribir los tests o arreglar un test que falla: es trabajo de código, no de esta skill.
- Si pide un aviso sonoro al terminar (otra skill) o configurar permisos.
