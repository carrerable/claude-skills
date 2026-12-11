# Casos de resultado: aviso-al-esperar

Se comprueban con `python -B -m unittest test_avisar` (desde la carpeta de la skill) y con la lista de cada caso.

## Caso 1: instalar sin pisar hooks existentes

- **Entrada:** el usuario dice «avísame cuando termine»; su `~/.claude/settings.json` ya tiene `hooks.Stop` con otro comando y `permissions`.
- **Debe pasar:** la skill pregunta dónde y qué eventos, muestra el diff, pide confirmación y, solo con un sí, escribe el archivo con la entrada nueva **añadida** a `Stop`, sin tocar el otro hook ni `permissions`.
- **Cómo se comprueba (lista):**
  1. Antes del sí, el archivo no cambió (fecha de modificación igual).
  2. Después existe `settings.json.bak` idéntico al original.
  3. El JSON nuevo es válido, y contiene el comando anterior y el de `avisar.py`.
  4. Repetir la instalación no duplica la entrada.

## Caso 2: entrada vacía o corrupta

- **Entrada:** `echo {corrupto | python avisar.py` y `python avisar.py < /dev/null`.
- **Debe salir:** código 0 en menos de 5 segundos, sin traza de error; avisa con el texto por defecto.
- **Cómo se comprueba:** script (`test_vacio_y_corrupto`, `test_proceso_real_sale_0_y_rapido`, `test_principal_no_lanza_aunque_todo_falle`).

## Caso 3: ventana de silencio y plataforma

- **Entrada:** `--silencio-de 22:00-07:00` a las 23:30; y la elección de comandos con `sys.platform` en win32, darwin y linux sin `notify-send`.
- **Debe salir:** a las 23:30 no se lanza ningún proceso; en cada plataforma solo se usan las herramientas que existen y en Linux sin ninguna la lista queda vacía.
- **Cómo se comprueba:** script (`test_cruza_medianoche`, `test_en_silencio_no_lanza`, `test_linux_sin_nada_es_vacio`, `test_mac_solo_sonido`).

## Caso 4: no bloquea a Claude

- **Entrada:** disparo del hook con un proceso de sonido lento.
- **Debe pasar:** `avisar.py` no espera al proceso (no llama a `wait` ni `communicate`) y termina de inmediato.
- **Cómo se comprueba:** script (`test_no_espera_al_proceso`).
