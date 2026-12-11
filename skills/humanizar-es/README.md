# humanizar-es

Quita el «tono de IA» a textos en español latino: muletillas («es importante destacar», «en el mundo actual»), verbos inflados, calcos del inglés, cierres de plantilla, emojis en viñetas y mayúsculas al estilo inglés. Respeta los datos, el sentido y el registro del original. Incluye un detector (`detectar_patrones.py`) para medir antes y después.

## Instalar

1. Copia esta carpeta a `~/.claude/skills/humanizar-es/` (en Windows: `%USERPROFILE%\.claude\skills\humanizar-es\`).
2. Funciona en Windows, macOS y Linux. No hay dependencias: el detector usa solo la biblioteca estándar de Python 3.10 o superior.
3. Pídele a Claude: «humaniza este texto», «que no suene a ChatGPT», «quita el tono de IA».

## Medir

```
python detectar_patrones.py texto.md
python detectar_patrones.py texto.md --json
```

Imprime los patrones encontrados y una puntuación por cada 100 palabras. No marca citas, código ni URLs. No modifica ningún archivo. No mide tríadas ni cierres dramáticos.

Es un heurístico: el texto humano normal también puntúa. Sirve para comparar el MISMO texto antes y después, no para decidir si algo lo escribió una IA.

## Pruebas

```
python -m unittest
```

Las evals (frases de disparo, casos de resultado y cinco muestras con su versión humanizada) están en `evals/`.

## Créditos

Inspirada en [Humanizer-zh](https://github.com/op7418/Humanizer-zh) (MIT, Copyright (c) 2026 歸藏) y [blader/humanizer](https://github.com/blader/humanizer) (MIT, «Copyright (c) 2025 Siqi Chen», según el `LICENSE` del repositorio consultado el 2026-12-11). Se tomó la estructura (prioridades de conservación, flujo de cuatro pasos, cuándo no actuar, controles) y varias categorías de patrones; el catálogo se rehízo para el español y el detector es nuevo.

Licencia de esta skill: la del repositorio `claude-skills`.
