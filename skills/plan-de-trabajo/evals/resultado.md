# Casos de resultado: plan-de-trabajo v2

## Caso 1: encargo grande abre con spec

- **Entrada:** «Quiero construir un sistema de reservas para una clínica (varias pantallas, base de datos, avisos), es trabajo de varios días».
- **Debe salir:** antes de las opciones, una spec `docs/specs/AAAA-MM-DD-<tema>.md` con Objetivo, Para quién, Requisitos verificables y Fuera de alcance; el plan final la cita en Contexto.
- **Cómo se comprueba (lista):**
  1. Existe el archivo de la spec (o se preguntó dónde guardarlo si no hay `docs/specs/`).
  2. La spec tiene las 4 secciones.
  3. El plan cita la ruta de la spec.

## Caso 2: encargo chico no pide spec

- **Entrada:** «El botón de guardar no responde en una pantalla, ¿cómo lo arreglamos?».
- **Debe salir:** flujo normal (hechos, causa raíz, 2-3 opciones, recomendación) sin escribir ninguna spec.
- **Cómo se comprueba (lista):** no se creó ningún archivo en `docs/specs/`; la salida sigue la plantilla de siempre.

## Caso 3: corte de contexto entre fases

- **Entrada:** se termina la fase 1 de un plan de 3 fases guardado en archivo.
- **Debe pasar:** se actualiza la sección Registro del plan, se sugiere `/clear` y se indica retomar leyendo solo el plan y el paso siguiente.
- **Cómo se comprueba (lista):** el Registro tiene lo hecho y lo que queda; el mensaje final menciona `/clear`.

## Caso 4: compatibilidad con v1

- **Entrada:** «Ya decidí usar la opción B, solo falta el plan».
- **Debe salir:** salta a la entrega del plan de 9 secciones en el orden de siempre (Objetivo ... Dudas abiertas).
- **Cómo se comprueba (lista):** el plan tiene las 9 secciones y ningún paso con «etc.», «según convenga» o «similar a…».
