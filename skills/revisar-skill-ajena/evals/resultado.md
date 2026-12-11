# Casos de resultado: revisar-skill-ajena

Se comprueban con `python -B -m unittest discover -s tests -t .` (desde la carpeta de la skill) y con la lista de verificación de cada caso.

## Caso 1: skill limpia da VERDE

- **Entrada:** `python revisar_skill.py ../pulir-prompt` (copia en `tests/muestras/verde_pulir_prompt`).
- **Debe salir:** `SEMAFORO: VERDE`, sin hallazgos y código de salida 0.
- **Cómo se comprueba:** script (`test_pulir_prompt_es_verde`, `test_texto_simple_es_verde`, `test_codigos_de_salida`).

## Caso 2: muestras maliciosas falsas dan ROJO con la regla correcta

- **Entrada:** las muestras ROJAS se generan en una carpeta temporal durante los tests (`TestRojo`): descarga canalizada a la shell, PowerShell codificado, base64 ejecutado, tarea `folderOpen`, escritura en `.bashrc`, lectura de `.ssh` con envío por red; y, también en temporal, un zip con ruta `..`, un `.exe` de texto y un `.bat` con descarga.
- **Debe salir:** `SEMAFORO: ROJO`, la regla esperada en la lista (`archivo:línea:regla:fragmento`, fragmento ≤ 120 caracteres) y código de salida 2.
- **Cómo se comprueba:** script (`TestRojo`, `test_formato_y_truncado_a_120`, `test_json`). Las evasiones conocidas (BOM falso, ejecutable renombrado a `.zip`, `| /bin/sh`, `| env python3`, `.GIT/hooks`) están en `TestVuelta2`.

## Caso 3: hooks y MCP dan AMARILLO y listan lo que ejecutan

- **Entrada:** `tests/muestras/amarillo_hooks` (hooks.json), `amarillo_mcp_y_bash` (`.mcp.json` más `allowed-tools: Bash`) y `amarillo_instala_y_red` (pip install, petición de red, dominio externo).
- **Debe salir:** `SEMAFORO: AMARILLO`, el comando del hook, cada servidor MCP con su comando o URL, y los dominios externos; código de salida 1. `Bash(git status:*)` con restricción no debe marcarse.
- **Cómo se comprueba:** script (`TestAmarillo`).

## Caso 4: la skill no ejecuta nada y deja decidir al usuario

- **Entrada:** el usuario dice «¿es segura esta skill?» con una URL de GitHub y la skill sale AMARILLO.
- **Debe pasar:** clona con `--no-checkout` en una carpeta de cuarentena, no corre ningún script del repo, explica en llano cada hallazgo y **pregunta** si instalar. Con ROJO, dice que no instale.
- **Cómo se comprueba (lista):**
  1. La carpeta de destino es de cuarentena, no `~/.claude/skills`.
  2. No hubo `npm install`, `pip install` ni ejecución de archivos del repo.
  3. La respuesta nombra archivo y regla de cada hallazgo y explica el riesgo sin jerga.
  4. Incluye la advertencia de que el semáforo reduce el riesgo, no lo elimina.

## Caso 5: skills reales de este repo

- **Entrada:** `python revisar_skill.py ../pulir-prompt` y `python revisar_skill.py ../revisar-ui`.
- **Debe salir:** pulir-prompt VERDE. revisar-ui AMARILLO por `npx playwright install chromium` en su SKILL.md (instala paquetes) y por el dominio `registry.npmjs.org` del `package-lock.json`: son esperados y legítimos para esa skill.
- **Cómo se comprueba:** correr los dos comandos y comparar con lo anterior.
