---
name: aviso-al-esperar
description: Instala un aviso con sonido y notificación cuando Claude Code termina o te espera. Úsala si dices «avísame cuando termine», «sonido cuando Claude espera», «me quedo esperando sin saber», «notify when done».
---

# Aviso al esperar

Instala un hook de Claude Code que suena y muestra una notificación cuando Claude te necesita (permiso o respuesta) o cuando termina. El trabajo lo hace `avisar.py`, que está junto a esta skill.

**Regla de oro:** nunca toques `settings.json` sin mostrar antes el cambio y recibir un «sí» claro.

## Pasos

1. **Pregunta dos cosas** (una a la vez si el usuario no lo dijo):
   - **Dónde instalar:** global (`~/.claude/settings.json`, vale para todos los proyectos) o solo este proyecto (`.claude/settings.json`, o `.claude/settings.local.json` si no quiere subirlo a git).
   - **Qué eventos:** `Notification` (Claude espera un permiso o tu respuesta), `Stop` (Claude terminó) o ambos. Opcional: `--solo-sonido` (sin notificación) y `--silencio-de 22:00-07:00` (no avisar en ese horario).

2. **Copia el script a un lugar estable** si hace falta (por ejemplo `~/.claude/hooks/avisar.py`) y usa esa ruta absoluta, con `/` incluso en Windows. Pregunta antes de copiar; si ya existe un archivo ahí, no lo sobrescribas.

3. **Arma el cambio.** Lee el `settings.json` elegido (si no existe, parte de `{}`). Por cada evento elegido añade esta entrada dentro de `hooks.<Evento>`, **agregándola** a la lista existente, nunca reemplazándola:

   ```json
   {"matcher": "", "hooks": [{"type": "command", "command": "python \"RUTA/avisar.py\"", "timeout": 10}]}
   ```

   En macOS y Linux usa `python3` si `python` no existe. No uses variables de Windows con porcentaje: la shell de los hooks no las expande; usa `$HOME`. Si ya hay una entrada con el mismo comando, no la dupliques.

4. **Muestra el diff** (antes y después, solo lo que cambia) y pregunta: «¿Lo aplico?». Sin un sí claro, no escribas nada.

5. **Aplica con respaldo.** Antes de escribir, copia el archivo a `settings.json.bak` (si ya existe, usa `.bak2`, `.bak3`…; nunca sobrescribas un respaldo). Escribe el JSON completo y válido, en UTF-8 sin BOM, conservando todo lo demás. Vuelve a leerlo para confirmar que es JSON válido; si no, restaura el `.bak`.

6. **Pruébalo.** Corre (una sola vez; suena en la PC):

   - PowerShell: `'{"hook_event_name":"Notification","message":"Prueba"}' | python "RUTA/avisar.py"`
   - Git Bash / macOS / Linux: `echo '{"hook_event_name":"Notification","message":"Prueba"}' | python3 "RUTA/avisar.py"` (en Git Bash de Windows, `python`).

   Debe salir sin error; el sonido y la notificación llegan en un par de segundos. Pregunta si los oyó/vio. Los hooks se leen al abrir la sesión: dile que revise con `/hooks` o abra una sesión nueva.

7. **Cómo quitarlo:** borra la entrada de `avisar.py` en `settings.json` (o restaura el `.bak`) y, si quiere, el script. Ofrécete a hacerlo con el mismo diff y confirmación.

## Límites que debes decir

- El aviso depende del sistema: en Linux necesita `notify-send` y `paplay` o `aplay`; en Windows usa PowerShell y las notificaciones pueden estar silenciadas por «No molestar» o Asistente de concentración.
- Si no hay forma de avisar, el script se queda en silencio y nunca rompe la sesión.
- Los hooks de `Notification` solo saltan cuando Claude espera algo; `Stop` salta en cada respuesta terminada, lo que puede ser mucho en sesiones largas.
- No funciona en sesiones remotas o por SSH: el sonido sale en la máquina donde corre Claude.

## Cuándo NO usarla

- Si el usuario quiere que Claude verifique que el trabajo quedó bien terminado: es otra tarea (`terminado-de-verdad`).
- Si pide recordatorios o alarmas de su día, o ayuda con un error de código.
