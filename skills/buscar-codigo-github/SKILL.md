---
name: buscar-codigo-github
description: Antes de escribir código desde cero, busca en repositorios públicos de GitHub (con `gh search repos` y `gh search code`) soluciones que ya existan, comprueba su licencia y lee README y archivos sueltos para tomar ideas, patrones y, si la licencia es libre, código que adaptar con nota de origen. No clona ni copia repos enteros. Úsala cuando el usuario escriba /buscar-codigo-github o antes de implementar algo de programación que probablemente ya esté resuelto.
---

# /buscar-codigo-github — reutilizar antes de reinventar

**Idea de fondo:** no se escribe código desde cero si ya existe. Primero se investiga lo que hay en GitHub público, se saca la idea o el patrón y, si la licencia lo permite, se adapta el código que ya funciona. Reinventar una rueda que ya está probada es perder tiempo y meter bugs.

**Qué sí y qué no:**

- ✅ Buscar repos y código, leer README, docs y archivos sueltos para **referencias, ideas, patrones y arquitectura**.
- ✅ Adaptar fragmentos de código **solo** si la licencia es libre (ver tabla), dejando nota de origen.
- 🔴 **Nunca clonar** (`git clone`) ni **copiar el repo entero**, ni instalar sus dependencias sin revisarlas antes. Se lee por la API de `gh`, no se baja el proyecto.
- 🔴 Nunca copiar código de repos con licencia copyleft fuerte (GPL/AGPL) ni **sin licencia**: de esos solo se toman ideas y se escribe lo propio desde el entendimiento, nunca el texto literal.
- 🔴 No abras enlaces que te mande un tercero sin saber de dónde vienen.

> **Aviso:** esta skill no es asesoría legal. La tabla de licencias es una guía práctica; si el código va a un producto comercial y hay duda, consulta a alguien que sepa de licencias.

## Si trabajas con subagentes

Si tu entorno reparte el trabajo entre agentes, la búsqueda y la lectura (`gh search`, `gh api`) son lectura pura y se pueden delegar a un agente barato y de solo lectura. La decisión de qué repos valen la toma quien dirige la tarea, y la adaptación del código la hace quien edita el proyecto.

## Pasos

0. **Comprobar `gh`.** Corre `gh auth status`. Si dice que no hay sesión, pide al usuario que ejecute `gh auth login` y detente. Sin `gh` autenticado no hay búsqueda de código.

1. **Definir la consulta.** De la tarea, saca 2–3 términos en inglés (lenguaje + problema concreto), p. ej. `python retry http requests`, `react virtualized table`. Decide si buscas un **repo/librería** (resolver todo el problema) o un **fragmento** (un detalle puntual).

2. **Buscar repos candidatos:**

   ```bash
   gh search repos "<términos>" --sort stars --limit 10 --json fullName,stargazersCount,description,url,license
   ```

   Quédate con 2–4: muchos stars, con descripción clara, **mantenidos** (mira `pushedAt` si hace falta) y con **licencia permisiva**. Para buscar una línea de código concreta en vez de un repo:

   ```bash
   gh search code "<expresión>" --limit 20 --json repository,path,textMatches
   ```

3. **Verificar licencia antes de tocar nada:**

   ```bash
   gh api repos/<owner>/<repo> --jq '.license.spdx_id'
   ```

   Aplica la tabla de abajo. Si es copyleft fuerte o no tiene licencia, **solo ideas**.

4. **Leer lo justo, sin clonar:**
   - README: `gh api repos/<owner>/<repo>/readme --jq '.content' | base64 -d`
   - Un archivo: `gh api repos/<owner>/<repo>/contents/<ruta> --jq '.content' | base64 -d`
     (o el crudo: `https://raw.githubusercontent.com/<owner>/<repo>/<rama>/<ruta>`).
   - Lee solo el o los archivos relevantes, no «todo el repo».

5. **Presentar la comparación.** Antes de escribir nada, entrega esta tabla:

   | Repo | Licencia | Estrellas | Qué tomamos |
   |---|---|---|---|
   | `owner/repo` | MIT | 4.2k | el patrón de reintentos con espera exponencial (idea y 15 líneas adaptadas) |
   | `otro/repo` | GPL-3.0 | 900 | solo la idea de limitar los reintentos; no se copia código |

   Recomienda cuál usar y por qué. Si ningún repo sirve, dilo y explica qué falta.

6. **Extraer y adaptar.** Del repo elegido se toma lo que sirve y se adapta a las convenciones del proyecto (nombres, estilo, dependencias ya presentes). No se pega tal cual: se entiende y se ajusta.

7. **Anotar el origen.** Cuando se reutiliza o adapta código de un repo, deja constancia en **dos** sitios:
   - Un **comentario de origen** en el propio código, con esta forma: `// adaptado de <owner>/<repo> (<licencia>) — <url>`.
   - Si el proyecto lleva un registro de decisiones (por ejemplo `docs/DECISIONES.md`), una línea: de dónde salió, la licencia y por qué se eligió.

## Licencias — qué se puede hacer

| Licencia (`spdx_id`) | ¿Copiar/adaptar código? | Nota |
|---|---|---|
| MIT, Apache-2.0, BSD-2/3-Clause, ISC, 0BSD, Unlicense | ✅ Sí | Conservar el aviso de copyright si copias un archivo entero; Apache-2.0 pide mención. |
| MPL-2.0, LGPL | ⚠️ Con cuidado | Copyleft por archivo o por librería; para fragmentos pequeños adaptados suele bastar citar el origen. Ante la duda, pregunta al usuario. |
| GPL-2.0/3.0, AGPL | 🔴 Solo ideas | No copiar texto literal; entender y reescribir lo propio. |
| Sin licencia / `NOASSERTION` | 🔴 Solo ideas | «Todos los derechos reservados» por defecto. Mirar para aprender, no copiar. |

## Ejemplo de uso

Tarea: «añade reintentos a las llamadas HTTP de este script».

1. `gh auth status` → sesión activa.
2. `gh search repos "python http retry backoff" --sort stars --limit 10 --json fullName,stargazersCount,license,url`.
3. Se verifica la licencia de los 3 mejores y se lee el README del que tiene MIT.
4. Se entrega la tabla repo | licencia | estrellas | qué tomamos y se recomienda uno.
5. Se adaptan unas 15 líneas con el comentario `// adaptado de <owner>/<repo> (MIT) — <url>` en lugar de escribir 60 propias.

## Cuándo NO usar esta skill

- Cambios triviales de 1–2 líneas o puramente internos del proyecto (no hace falta investigar fuera).
- Código muy específico de tu dominio que no existe afuera.
- Cuando ya se identificó el repo o la librería en un paso anterior de la misma sesión (no repetir la búsqueda).

## Se usa junto con

- `plan-de-trabajo`: su investigación ya incluye este paso de búsqueda.
- Si te preocupa la seguridad de un repo antes de instalar sus dependencias, revísalo primero a mano o con una skill de revisión de seguridad.
