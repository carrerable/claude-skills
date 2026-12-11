# Resultados de humanizar-es

> Generado 2026-12-11. Detector: `skills/humanizar-es/detectar_patrones.py`. Muestras: `skills/humanizar-es/evals/muestras/`.

## Antes / después (puntuación por 100 palabras)

| Muestra | Palabras antes | Palabras después | Hallazgos antes | Hallazgos después | Puntuación antes | Puntuación después | Baja |
|---|---|---|---|---|---|---|---|
| 01 negocio | 421 | 307 | 37 | 1 | 19.48 | 0.33 | 98.3 % |
| 02 técnico | 439 | 303 | 26 | 3 | 12.30 | 0.99 | 91.9 % |
| 03 LinkedIn | 316 | 239 | 21 | 1 | 16.14 | 0.42 | 97.4 % |
| 04 correo | 325 | 171 | 14 | 1 | 9.23 | 0.58 | 93.7 % |
| 05 ficha de producto | 401 | 235 | 25 | 2 | 14.21 | 0.85 | 94.0 % |

**Meta (bajar ≥ 60 % sin perder datos): cumplida en las 5.** Comprobación de datos: todos los números del original aparecen en la versión humanizada y no hay números nuevos (comparación automática de cifras, 0 faltantes y 0 nuevos en las 5).

## Salvedades honestas

- Las reescrituras las hizo la misma sesión que construyó el detector, así que están sesgadas a «pasar» el detector. Es una medida mecánica, no un juicio de calidad. La lectura independiente de 2026-12-11 pidió corregir (falsos positivos del detector, fórmula de cortesía en 04, sentido en 02); ya aplicado y pendiente de re-revisión.
- Las versiones humanizadas son entre 25 % y 51 % más cortas porque se quitó relleno. En 01 se conservó una afirmación sin fuente del original («los expertos coinciden») como «se recomienda…» y se anotó entre paréntesis que el original no cita fuente; en un uso real conviene preguntar a quien escribió si hay fuente.
- En 03 y 05 se quitaron afirmaciones puramente decorativas («un planeta más verde», «aprender, adaptar, avanzar») sin datos asociados. Se decidió así porque no aportaban información; podría discutirse.
- Los patrones que el detector no ve (tríadas, cierres dramáticos, asociación vaga, tono general) se corrigieron a mano pero no se miden.
- El detector es un heurístico: el texto humano normal también puntúa (dos párrafos naturales dieron 9 y 14 antes de quitar tres patrones propensos a falso positivo). Sirve para comparar el MISMO texto antes y después, no para decidir autoría. No mide tríadas ni cierres dramáticos.
- Los textos «con tono IA» son sintéticos y escritos a propósito con muchos patrones; con textos reales el descenso será menor.

## Comparación lado a lado: categorías Humanizer-zh vs humanizar-es

Referencia: informe de referencia de Humanizer-zh, 2026-12-11 (31 patrones A–F de Humanizer-zh, a su vez traducción de blader/humanizer v3.0.0).

| Categoría / patrón en Humanizer-zh | Destino en humanizar-es | Decisión |
|---|---|---|
| A1 falsa contraposición («no solo X, sino Y») | patrón 1 (`no_solo_sino`) | Tomado, regex propia del español |
| A2 cierres dramáticos en fragmentos | patrón 2 | Tomado (sin detector) |
| A3 sabiduría vacía | patrón 3 (`sabiduria_vacia`) | Tomado |
| A4 preámbulo | patrón 4 (`preambulo`) | Tomado |
| A5 contrario inexistente | patrón 5 (`contrario_inexistente`) | Tomado |
| B6 tríos forzados | patrón 6 | Tomado (sin detector: demasiados falsos positivos) |
| B7 inicios repetidos | patrón 7 (`conector_abusivo`) | Adaptado a conectores del español |
| B8 guion largo como conector | patrón 8 (`guion_largo`) | Tomado, con tolerancia por longitud |
| B9 calificadores apilados | patrón 10 (`calificador_apilado`) | Tomado |
| B10 compuestos inventados con guiones | patrón 13 | Tomado (sin detector) |
| B11 pasiva sin sujeto | patrón 11 (`pasiva_traduccion`) | Adaptado: pasiva de traducción |
| C12 palabras de moda | patrón 14 (`palabras_moda`) | Reemplazado: lista propia del español («potenciar», «sumergirse», «desbloquear») |
| C13 significado inflado | patrón 15 (`significado_inflado`) | Tomado, frases propias |
| C14 asociación vaga | patrón 16 | Tomado (sin detector) |
| C15 cola con gerundio | patrón 17 (`gerundio_cola`) | Tomado; en español es el gerundio de posterioridad |
| C16 lenguaje publicitario | patrón 18 (`lenguaje_publicitario`) | Tomado |
| C17 autoridad sin nombre | patrón 19 (`autoridad_vaga`) | Tomado |
| C18 evitar «es/tiene» | patrón 20 | Tomado («funge como») |
| D19 negritas decorativas | patrón 30 (`negritas`) | Tomado |
| D20 títulos con emojis/flechas | patrones 32 y 33 (`emoji_vinetas`, `flechas_titulo`) | Tomado y ampliado a viñetas |
| D21 comillas inconsistentes | patrón 34 | Tomado (sin detector) |
| E22 restos de chat | patrón 35 (`resto_chat`) | Tomado |
| E23 descargos vacíos | patrón 37 | Tomado |
| E24 título repetido en la primera frase | patrón 36 | Tomado |
| E25 comentarios sobre la versión anterior | patrón 38 | Tomado |
| F (propios del chino: cadenas de «的», clasificadores, cheng-yu…) | patrones 12, 22–29, 31 | **Reemplazados** por propios del español: cadenas de «de/del», «es importante destacar», aperturas «En el mundo actual», cierres «En resumen», verbos vacíos («realizar una revisión»), calcos del inglés («jugar un rol», «hacer sentido»), conectores abusivos, «vosotros» fuera, mayúsculas de título al estilo inglés |
| Sección «Cuándo NO actuar» (blader) | SKILL.md | Tomada y ampliada (cartas, contratos, ficción) |
| Prioridades de conservación, flujo de 4 pasos, protección de archivos, controles, ejemplo | SKILL.md | Estructura tomada; texto propio |
| (no existe en la referencia) | `detectar_patrones.py`, medida antes/después | Nuevo |

Resumen: el catálogo tiene 38 patrones (`patrones.md`); los de las categorías A–E de la referencia se tomaron o adaptaron y los de la F se reemplazaron por patrones propios del español. El detector tiene 28 reglas (24 regex y 4 reglas con lógica propia), algunas cubren más de un patrón del catálogo.
