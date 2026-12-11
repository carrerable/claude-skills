# Catálogo de patrones de tono de IA en español

Pistas, no listas negras. Los patrones 1 a 5 justifican un cambio con una sola aparición; los demás, sobre todo si se acumulan. Marcados con `[det]` los que detecta `detectar_patrones.py` (id entre paréntesis).

## A. Relleno en lugar de afirmación

1. **Falsa contraposición** `[det no_solo_sino]`. «No solo reduce costos, sino que también mejora la calidad.» / «No es una herramienta, es un aliado.» → Di directo lo que sí es: «Reduce costos y mejora la calidad.»
2. **Cierres dramáticos en fragmentos.** «Se perdió. Desapareció. Nadie volvió a hablar de ello.» → Una frase con el hecho: «Nadie volvió a hablar del tema.»
3. **Sabiduría vacía** `[det sabiduria_vacia]`. «La comunicación es la clave del éxito.» → Borra o sustituye por el hecho concreto.
4. **Preámbulo** `[det preambulo]`. «Veamos a fondo cómo funciona.» → Empieza por cómo funciona.
5. **Contrario inexistente** `[det contrario_inexistente]`. «No me malinterpretes», «seamos honestos». → Borra; afirma sin escudo.

## B. Ritmo por regla

6. **Tríadas forzadas.** «Innovación, eficiencia y calidad.» cuando solo hay dos ideas. → Deja las que el texto sostiene.
7. **Inicios repetidos.** Cuatro frases seguidas que empiezan con «Además», «Asimismo», el mismo sujeto. `[det conector_abusivo]` → Une o reordena.
8. **Guion largo como conector universal** `[det guion_largo]`. Más de un par de «—» por cada 300 palabras. → Coma, punto o paréntesis.
9. **Abuso de dos puntos** `[det dos_puntos]`. «Hay algo importante: la calidad.» en cada párrafo. → Frase corrida.
10. **Calificadores apilados** `[det calificador_apilado]`. «Podría quizás ayudar.» → «Puede ayudar», o «Quizás ayude».
11. **Pasiva de traducción** `[det pasiva_traduccion]`. «La revisión es realizada por el equipo.» → «El equipo revisa.»
12. **Cadenas de «de»** `[det cadena_de]`. «La gestión de la implementación del sistema de calidad.» → «Implementar el sistema de calidad.»
13. **Compuestos inventados con guion.** «Soluciones data-driven y customer-centric.» → Palabras comunes en español.

## C. Inflación y autoridad prestada

14. **Palabras de moda** `[det palabras_moda]`. «Potenciar», «sumergirse», «desbloquear», «aprovechar al máximo», «holístico», «ecosistema», «robusto», «crucial». → La palabra simple: «mejorar», «usar», «revisar».
15. **Significado inflado** `[det significado_inflado]`. «Marca un antes y un después», «es un testimonio de», «se erige como». → «Cambió X» con el dato.
16. **Asociación vaga.** «Este enfoque se vincula con las tendencias globales.» → Di con qué, o borra.
17. **Gerundio de posterioridad** `[det gerundio_cola]`. «Lanzó la app, permitiendo que todos entren.» → «Lanzó la app y ahora todos pueden entrar.»
18. **Lenguaje publicitario** `[det lenguaje_publicitario]`. «Experiencia única», «solución integral», «una amplia gama de». → Hechos medibles: qué incluye, cuántos.
19. **Autoridad sin nombre** `[det autoridad_vaga]`. «Los expertos coinciden.» → Nombra la fuente o quita la afirmación.
20. **Evitar «es/tiene»** `[det significado_inflado]`. «Funge como centro de operaciones.» → «Es el centro de operaciones.»
21. **Certeza vacía** `[det sin_duda]`. «Sin lugar a dudas», «innegablemente». → Borra.

## D. Muletillas y calcos propios del español

22. **«Es importante destacar / cabe mencionar / vale la pena señalar»** `[det es_importante]`. → Di la cosa sin anunciarla.
23. **Aperturas «En el mundo actual / En un mundo cada vez más…»** `[det apertura_mundo]`. → Arranca con el tema.
24. **Cierres «En resumen / En conclusión / En definitiva»** `[det cierre_resumen]`. Sobre todo si repiten lo dicho. → Borra o cierra con la idea nueva.
25. **Verbos vacíos + sustantivo** `[det verbo_vacio]`. «Realizar una revisión» → «revisar»; «llevar a cabo un análisis» → «analizar»; «efectuar un seguimiento» → «dar seguimiento» o «seguir».
26. **Calcos del inglés** `[det calco_ingles]`. «Jugar un rol» → «tener un papel»; «hacer sentido» → «tener sentido»; «en orden a» → «para»; «al final del día» → «al final»; «tomar ventaja de» → «aprovechar».
27. **Conectores abusivos** `[det conector_abusivo]`. «Adicionalmente», «asimismo», «cabe señalar» al inicio de cada párrafo. → Quita o usa «y», «también», «pero».
28. **Formas de «vosotros»** `[det peninsular]`. «Podéis», «tenéis», «vuestro». → «Pueden», «tienen», «su» (neutro latino).
29. **Llevar a cabo como comodín** `[det llevar_a_cabo]`. → Verbo directo.

## E. Formato

30. **Negritas decorativas** `[det negritas]`. Media docena de palabras en negrita por párrafo. → Negrita solo para lo que se busca al leer en diagonal.
31. **Mayúsculas de título al estilo inglés** `[det titulo_ingles]`. «Cómo Mejorar Tu Estrategia De Ventas». → «Cómo mejorar tu estrategia de ventas».
32. **Emojis en viñetas y títulos** `[det emoji_vinetas]`. «🚀 Rápido», «## 💡 Ideas». → Quítalos salvo que el canal los use de verdad (en un post informal de redes puede ser parte de la voz).
33. **Flechas decorativas** `[det flechas_titulo]`. «→ Resultado». → Frase.
34. **Comillas inconsistentes.** Mezcla de «», “” y "". → Una sola convención (en latino se admiten “” o "").

## F. Restos de chat

35. **Frases de asistente** `[det resto_chat]`. «¡Excelente pregunta!», «Espero que te sirva», «No dudes en preguntar», «Aquí tienes…». → Borra.
36. **Título repetido en la primera frase.** «## Ventajas / Las ventajas son…» → Empieza con la primera ventaja.
37. **Descargos vacíos.** «Cabe aclarar que esto puede variar según el caso.» sin decir de qué depende. → Di de qué depende, o borra.
38. **Comentarios sobre la versión anterior.** «Aquí está la versión mejorada» dentro del texto final. → Borra.

## Registro: lo que NO es patrón

Un texto con datos, dudas, anécdotas concretas, errores menores y frases de longitud desigual suele ser humano. Nunca «arregles» eso.
