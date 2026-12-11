---
name: dieta-de-contexto
description: Mide y recorta lo que Claude Code carga al arrancar. Úsala si «se me acaba el límite», «gasta muchos tokens», «Claude Code va lento», quieres reducir contexto, context window o token usage.
---

# Dieta de contexto

Cada sesión arranca cargando CLAUDE.md, memoria, descripciones de skills y agentes, y herramientas de MCP. Todo eso gasta tokens antes de tu primer mensaje. Esta skill mide ese peso, te muestra qué pesa más y te propone recortes.

**Regla de oro:** nunca edites nada sin que el usuario lo apruebe. Medir es solo lectura.

## Pasos

1. **Mide.** Corre el medidor desde la carpeta del proyecto del usuario:

   ```
   python <carpeta-de-esta-skill>/medir_contexto.py
   ```

   Opciones: `--proyecto RUTA` (otro proyecto), `--json` (salida para procesar). Si `python` no existe, prueba `python3` o `py`.

2. **Explica el ranking en llano.** Resume en pocas líneas: cuál es el total aproximado, qué 3 cosas pesan más y qué significan («este CLAUDE.md se carga completo en cada sesión»). Aclara siempre que la cifra es aproximada (caracteres/4) y que las herramientas de MCP suman tokens que el script no puede medir.

3. **Propone recortes concretos**, cada uno con su ahorro estimado en tokens y el archivo exacto:
   - **CLAUDE.md largo:** deja solo reglas que se usen siempre; mueve el detalle a archivos aparte (por ejemplo `docs/`) y deja una línea que diga cuándo leerlos. No pongas `@import` para eso: un `@import` se carga igual al arrancar.
   - **Descripciones de skills y agentes largas:** acórtalas a lo esencial (qué hace y cuándo usarla, unos 250 caracteres).
   - **MCP que no se usan:** desactiva o quita los servidores que el usuario no use.
   - **Memoria:** limpia entradas viejas o repetidas del índice `MEMORY.md`.
   - **Skills o agentes que no usa:** sugiere moverlas fuera de `~/.claude/skills` o `~/.claude/agents`.

4. **Pide aprobación.** Muestra la lista numerada y pregunta cuáles aplicar. Sin respuesta clara, no cambies nada.

5. **Aplica solo lo aprobado.** Antes de editar un archivo, haz una copia `archivo.bak` junto a él (si ya existe un `.bak`, usa `.bak2`, `.bak3`…; nunca sobrescribas un respaldo). Edita con cuidado: al mover detalle, no pierdas contenido, solo cámbialo de lugar.

6. **Verifica.** Vuelve a correr el medidor y muestra el antes y el después. Sugiere confirmar la cifra real con `/context` en una sesión nueva.

## Límites que debes decir

- La estimación es aproximada; en español los tokens reales suelen ser algo más que caracteres/4.
- Solo se mide lo que carga al arrancar. Lo que se lee después (archivos, resultados de comandos) no entra.
- Los MCP: el script solo cuenta y nombra los servidores; sus herramientas pueden pesar mucho. La cifra real está en `/context`.

## Cuándo NO usarla

- Si el usuario quiere acortar un texto o prompt suyo: es otra tarea (por ejemplo `pulir-prompt` o `humanizar-es`).
- Si pide ayuda con un error de código o con el precio de la API.
