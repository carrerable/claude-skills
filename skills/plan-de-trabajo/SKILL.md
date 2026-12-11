---
name: plan-de-trabajo
description: Ante un problema, bug o cambio no trivial, investiga la causa, compara 2-3 opciones con pros y contras, recomienda una y entrega el plan. Úsala con «qué opciones hay», «qué hacemos con», «cómo lo arreglamos», «hazme un plan» o /plan-de-trabajo.
---

# Plan de trabajo

Antes de tocar nada, hay que **entender el problema y escoger bien cómo resolverlo**. Esta skill es el paso que falta entre «pulir la petición» (`pulir-prompt`) y «ejecutar el plan»: aquí se **investiga la causa, se comparan caminos y se decide**, para no lanzarse a programar una solución equivocada (por ejemplo, arreglar el síntoma de una regla que, vista de cerca, sobraba entera).

Regla de oro: **siempre orientada a resolver el problema real, no a describirlo.** Si al final no hay una recomendación clara y un plan ejecutable, la skill no terminó.

## Cuándo NO usarla

- Petición trivial o de una sola acción obvia: ejecútala directo.
- Pregunta de información pura (¿qué hace X?, ¿dónde está Y?): respóndela directo.
- **El usuario ya trae la opción decidida** y solo falta el plan detallado: salta los pasos 2 a 5 y ve directo al paso 6, usando su opción tal cual. La Fase 0 aplica igual si el encargo es grande.

## Fase 0: spec primero (solo encargos grandes)

Si el encargo es grande (más de un día de trabajo, varias piezas o un proyecto nuevo), **antes del paso 1** escribe una spec en `docs/specs/AAAA-MM-DD-<tema>.md` (si no existe `docs/specs/`, pregunta dónde guardarla; no la crees sin avisar). Debe llevar:
- **Objetivo:** qué se logra y por qué.
- **Para quién:** quién lo usa o recibe el resultado.
- **Requisitos verificables:** cada uno con una forma concreta de comprobarlo.
- **Fuera de alcance:** lo que no se hace.

Pide al usuario que la apruebe y continúa con los pasos de abajo. El plan final **cita la spec** (ruta) en su sección Contexto. Si el encargo es chico, sáltate esta fase.

## Contexto limpio entre fases

Un encargo grande se hace por fases, y la conversación se llena de ruido. Para no arrastrarlo:
1. **El plan vive en un archivo**, no solo en el chat.
2. **Al terminar cada fase,** actualiza la sección Registro del plan (qué se hizo, comandos y resultados, qué queda).
3. **Sugiere `/clear`** al usuario antes de empezar la fase siguiente.
4. **Para retomar,** lee solo el archivo del plan y la sección del paso que sigue, no todo el historial.

## Pasos

### 1. Enmarca el problema (1-3 frases)
Di cuál es el problema real y **por qué importa** (qué duele, qué se pierde, qué se gana al resolverlo). Separa el **síntoma** («sale este error») de lo que de verdad hay que lograr («no perder pedidos»). Si el problema no está claro, haz **una** pregunta y detente.

### 2. Investiga antes de opinar (no adivines)
Reúne los hechos antes de proponer nada:
- Código, logs o configuración: lee los archivos y pide rutas y líneas exactas, no impresiones.
- Opiniones, comparativas o soluciones conocidas: si tienes una skill de investigación (`investigar`), úsala; si no, busca en la web o en foros.
- Antes de proponer escribir código nuevo, comprueba si ya existe: la skill `buscar-codigo-github` sirve para eso.
- Si hay varias búsquedas independientes, hazlas en paralelo.

Lista los hechos con su fuente (`archivo:línea` o enlace). Marca lo que **no** pudiste verificar como hipótesis.

### 3. Encuentra la causa raíz, no el síntoma
Pregunta «¿por qué?» hasta llegar a la causa que, si se corrige, el problema no vuelve. Di explícitamente cuál es el síntoma y cuál la causa. Si la causa es una regla o un supuesto del propio sistema, cuestiónalo: quizá la mejor solución es **quitar** algo, no añadir.

### 4. Propón 2-3 opciones de solución (este es el corazón)
Para cada opción, en formato corto y comparable:

```
**Opción N: <nombre>**
- Qué hace: <en una frase>
- Pros: <lo bueno, concreto>
- Contras / riesgos: <lo malo, honesto; qué puede romper>
- Esfuerzo: <bajo / medio / alto> · Reversible: <sí / no>
```

Reglas:
- Incluye siempre la opción «más simple / hacer menos» (a veces quitar una regla vence a añadir lógica).
- No propongas opciones de adorno para rellenar: 2 buenas valen más que 3 con una floja.
- Sé honesto con los contras de tu propia favorita.

### 5. Recomienda una y di por qué
Elige una (o una combinación) y explica el porqué en función del **objetivo y su motivo** (paso 1), no del gusto. Si hay una decisión que solo el usuario puede tomar (costo, riesgo, algo irreversible, algo que afecta a un tercero), **pregúntala** y pon tu recomendación como primera opción.

### 6. Entrega el plan de trabajo (al aprobar la opción)
Convierte la opción elegida en un plan con el formato de la sección «Formato del plan» de más abajo. Si el proyecto tiene una carpeta `docs/planes/`, guárdalo ahí como `docs/planes/AAAA-MM-DD-<tema>.md`. Si esa carpeta no existe, **no la crees**: entrega el plan en la conversación y pregunta dónde guardarlo.

### 7. Cierra
«¿Ejecuto la opción recomendada, prefieres otra, o cambio algo del plan?» Y detente hasta que el usuario decida, salvo que ya haya dado el visto bueno.

## Formato del plan

Un plan tiene que estar a prueba de errores: un ejecutor más sencillo debe poder seguirlo a la perfección sin interpretar nada. Usa siempre estas 9 secciones, en este orden:

1. **Objetivo**: qué se logra y por qué, en 1–3 frases.
2. **Resultado esperado**: criterios verificables de «terminado» (test que pasa, comando sin error, comportamiento observable concreto).
3. **Contexto**: archivos, funciones y datos relevantes, con rutas exactas, y el estado actual del código (lo que realmente hay, no lo que se supone).
4. **Restricciones**: qué no se toca, reglas del proyecto que aplican, límites de recursos, cosas que piden confirmación del usuario.
5. **Fuera de alcance**: lo que no se hace aunque parezca relacionado.
6. **Pasos**: numerados y atómicos. Cada uno lleva:
   - **Acción**: archivo exacto y cambio exacto (código literal si es corto; si no, firma, ubicación y comportamiento).
   - **Depende de**: número de paso previo, o «—».
   - **Verificación**: comando o comprobación concreta y la salida esperada.
   - **Si falla**: qué hacer (corrección concreta, o detenerse y avisar).
   - Si trabajas con varios agentes o modelos, añade también **quién lo ejecuta** y por qué.
7. **Registro (logs)**: qué debe reportar el ejecutor al terminar cada paso (comando corrido, salida resumida, archivos tocados).
8. **Riesgos y reversión**: qué puede salir mal y cómo deshacerlo (copia de seguridad, git, archivo `.bak`).
9. **Dudas abiertas**: decisiones que solo puede tomar el usuario. Si hay alguna, no se ejecuta hasta resolverla.

Prohibido en los pasos: «etc.», «según convenga», «lo que haga falta», «similar a…» sin decir exactamente qué.

## Salida (plantilla)

```
**Problema:** <qué y por qué importa; síntoma vs. objetivo>
**Hechos (investigación):** <viñetas con fuente; hipótesis marcadas>
**Causa raíz:** <la de fondo>

**Opciones:**
Opción 1: … (pros / contras / esfuerzo / reversible)
Opción 2: …
Opción 3: …

**Recomiendo:** <cuál y por qué>
**Dudas para el usuario:** <solo las que cambian el rumbo; con recomendación>
**Plan:** docs/planes/AAAA-MM-DD-<tema>.md (si ya se aprobó la opción)
```

## Ejemplo de salida llena

Petición: «la búsqueda de productos tarda 8 segundos».

```
**Problema:** la búsqueda tarda 8 s y los usuarios abandonan. Síntoma: lentitud; objetivo: respuesta en menos de 1 s.
**Hechos (investigación):**
- `src/search.py:42`: por cada producto devuelto se hace una consulta aparte a la tabla de precios (50 resultados = 51 consultas).
- Hipótesis (sin verificar): la base de datos tampoco tiene índice en `products.name`.
**Causa raíz:** consulta N+1 en `search.py`, no la falta de caché.

**Opciones:**
Opción 1: Cargar los precios con un JOIN
- Qué hace: una sola consulta trae productos y precios.
- Pros: ataca la causa; sin estado nuevo que mantener.
- Contras / riesgos: hay que cambiar la consulta y revisar sus tests.
- Esfuerzo: bajo · Reversible: sí
Opción 2: Añadir una caché de resultados
- Qué hace: guarda la respuesta de cada búsqueda 5 minutos.
- Pros: rápida de poner.
- Contras / riesgos: no arregla las búsquedas nuevas; hay que invalidarla cuando cambian los precios.
- Esfuerzo: medio · Reversible: sí

**Recomiendo:** Opción 1, porque quita la causa; la caché solo escondería el problema.
**Dudas para el usuario:** ninguna.
**Plan:** docs/planes/2026-12-08-busqueda-n-mas-1.md
```

## Errores que esta skill existe para evitar

- Arreglar el síntoma sin ver la causa (tocar la caché cuando el problema era la consulta; parchear una regla cuando la regla sobraba).
- Lanzarse a programar sin comparar caminos.
- Dar un «análisis» bonito que no termina en una decisión ni en un plan ejecutable.

## Se usa junto con

- `pulir-prompt`: aclara la petición antes de planificar.
- `investigar`: aporta opiniones y comparativas externas en el paso 2.
- `buscar-codigo-github`: comprueba si la solución ya existe.

## Cambios

- **v2 (2026-12):** Fase 0 spec primero; contexto limpio entre fases. Todo lo anterior se conserva igual.
- **v1:** versión inicial (investigar, causa raíz, 2-3 opciones, recomendación y plan de 9 secciones).
