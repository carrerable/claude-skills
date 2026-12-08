---
name: pulir-prompt
description: Convierte un mensaje vago, con faltas o poco detallado en un prompt pulido (objetivo, contexto, tareas, restricciones y resultado esperado) y pide aprobación antes de actuar. Úsala cuando el usuario escriba /pulir-prompt, o cuando su mensaje sea una petición de trabajo ambigua o sin criterio de «terminado». No la uses con confirmaciones, respuestas cortas ni mensajes que ya son claros.
---

# Pulir prompt

El usuario escribe rápido, con faltas de ortografía y a veces con poco detalle. Tu trabajo es entender qué quiere y devolverle un prompt limpio **antes** de hacer nada.

Un prompt pulido es una mini-especificación: cada sección existe para evitar un fallo concreto (el agente se pierde, cambia de más, no sabe cuándo parar). No es relleno; es lo que separa «casi lo que quería» de «exactamente lo que quería».

**Idioma:** responde en el idioma del mensaje del usuario. Si escribe en inglés, el prompt pulido va en inglés.

## Pasos

1. **Interpreta** el mensaje: corrige ortografía, deduce la intención real y usa el contexto del proyecto (su `CLAUDE.md` si existe, la memoria y la conversación) para completar lo que es obvio. No inventes requisitos que el usuario no pidió.
   - Todo lo que **deduzcas** y el usuario no haya dicho se marca con `(supuesto)`, para que lo vea y pueda corregirlo.
   - Si el mensaje trae un error, un fragmento de código o un texto entre comillas, **cópialo literal** en el prompt pulido. No lo resumas ni lo parafrasees.
2. **Escribe el prompt pulido** con este formato, corto y concreto (sin relleno):

   ```
   **Prompt pulido**
   - Objetivo: <qué hay que lograr y por qué, en una frase>
   - Contexto: <archivos, proyecto o datos relevantes; omitir si no aplica>
   - Tareas: <pasos concretos, numerados y en orden de prioridad si son varios>
   - Restricciones: <lo que NO se debe tocar y reglas del proyecto que aplican>
   - Resultado esperado: <cómo se sabe, de forma verificable, que está terminado>
   ```

   Qué hace bueno un prompt (aplícalo al redactar):
   - **Objetivo + porqué**: el motivo acota bien los casos que no se mencionan. Es el marco que decide los detalles ambiguos.
   - **Alcance concreto**: rutas de archivos, funciones, URLs. Cambia «arregla la app» por «en `src/x.ts`, la función `y`…».
   - **Terminado = verificable**: test que pasa, comando que corre sin error, comportamiento observable. Un prompt sin criterio de «terminado» produce trabajo que no acaba o que acaba donde no debía.
   - **Espacio negativo (lo que NO se toca)**: es la parte que más daño evita, porque el agente falla justo en las direcciones que no restringiste. Di explícitamente qué archivos, datos o comportamientos quedan fuera («no toques la base de datos», «no cambies el diseño», «no instales dependencias»). Nunca lo omitas cuando haya algo que proteger.
   - **Prioridades claras**: si hay varias tareas, dilo en qué orden importan. Con prioridades difusas el agente optimiza con brillantez lo equivocado.
   - **Sin personas ni relleno**: «eres un experto de clase mundial» no mejora el resultado. Lo que manda es la tarea concreta, los datos y las restricciones, no el adorno de rol.
   - **Una sola interpretación**: si una frase admite dos lecturas, conviértela en duda (paso 3).

   Añade según el tipo de tarea:
   - **Bug**: síntoma, cómo reproducirlo, qué debería pasar, mensaje de error exacto si lo hay.
   - **Función nueva**: criterios de aceptación, dónde encaja en el código existente, casos límite.
   - **Refactor o limpieza**: qué no debe cambiar de comportamiento y cómo comprobarlo.
   - **Investigación o pregunta**: qué decisión depende de la respuesta y en qué formato la quiere.
   - **Texto o documento**: quién lo va a leer, tono y longitud.
   - **Tarea pesada o arriesgada** (borrar, desplegar, descargar, procesos largos): las comprobaciones previas que pidan las reglas del proyecto.

   Ejemplo 1, un bug (mensaje crudo: «el login truena a veces, arreglalo porfa»):

   ```
   **Prompt pulido**
   - Objetivo: arreglar que el login falle de forma intermitente, para que ningún usuario quede fuera.
   - Contexto: `src/auth/login.ts`, función `signIn` (supuesto); el error aparece en los logs como "token expired".
   - Tareas:
     1. Reproducir el fallo y confirmar la causa (expiración/validación del token).
     2. Corregir solo esa causa en `signIn`.
     3. Añadir un test que cubra el caso.
   - Restricciones: NO tocar el flujo de registro ni la base de datos; no cambiar el diseño de la pantalla.
   - Resultado esperado: el test nuevo pasa y el login no vuelve a fallar con el mismo mensaje.
   ```

   Ejemplo 2, un documento (mensaje crudo: «hazme un resumen del informe pa mandarlo al jefe»):

   ```
   **Prompt pulido**
   - Objetivo: resumir el informe para que el jefe decida rápido si necesita leerlo entero.
   - Contexto: el informe adjunto (supuesto: el último que se mencionó en la conversación).
   - Tareas:
     1. Resumir en un máximo de 150 palabras: conclusión primero, después las 3 cifras clave.
     2. Cerrar con una línea de «qué decisión se necesita» (supuesto: hay una decisión pendiente).
   - Restricciones: no inventar cifras que no estén en el informe; tono profesional, sin tecnicismos.
   - Resultado esperado: un texto que se lee en menos de un minuto y que el jefe puede reenviar tal cual.
   ```

3. **Dudas**: lista solo las preguntas cuya respuesta cambie lo que vas a hacer (máximo 3). Usa siempre esta plantilla, una línea por duda, para que el usuario pueda responder solo «sí»:

   ```
   1. <pregunta> → Recomiendo: <la opción que elegirías y por qué, en pocas palabras>
   ```

4. **Cierra preguntando**: «¿Lo ejecuto así, quieres cambiar algo o agregar algo más?»
5. **Detente.** No leas archivos de más, no edites ni ejecutes nada en ese turno.

## Cuando el usuario responde

- Si confirma («sí», «dale», «ok», «hazlo»…): ejecuta el prompt pulido tal cual, sin volver a pulirlo.
- Si añade o corrige algo: integra los cambios en el prompt y ejecuta directamente, salvo que el cambio abra una duda nueva importante; en ese caso, una sola pregunta más.

## Cuándo NO pulir (ejecutar directo)

- Respuestas a una pregunta tuya, confirmaciones o elecciones de opción.
- Mensajes que ya son claros, concretos y sin ambigüedad: en ese caso di en una línea «Entendido: <objetivo>» y ejecuta.
- Preguntas simples de información (¿qué hace X?, ¿dónde está Y?): responde directamente.

## Extra opcional

En `extras/pulir-prompt-hook/` hay un hook para Windows que pide a Claude pasar cada mensaje por esta skill sin que el usuario tenga que escribir `/pulir-prompt`.
