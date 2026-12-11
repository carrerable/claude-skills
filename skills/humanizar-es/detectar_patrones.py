#!/usr/bin/env python3
"""Detecta patrones de "tono de IA" en textos en español.

Uso:
    python detectar_patrones.py <archivo|->  [--json]

- Lee UTF-8 (con o sin BOM). Con "-" lee de la entrada estándar.
- Cuenta ocurrencias por patrón (solo los detectables con regex o con reglas simples),
  imprime una tabla y una puntuación por cada 100 palabras.
- No marca código, URLs, citas con « », comillas dobles ni líneas que empiezan con ">".
- Sale con 0 siempre, salvo error de lectura (2). Solo biblioteca estándar.
"""
import argparse
import json
import re
import sys
import unicodedata

FLAGS = re.I | re.M

# (id, nombre, regex, peso). El peso refleja qué tan delator es el patrón.
PATRONES = [
    ("verbo_vacio", "Verbo vacío + sustantivo ('realizar una revisión')",
     r"\b(?:realiz(?:ar|a|an|ó|ando|amos|e|en|ará|arán)|efectu(?:ar|a|an|ó|ando|amos)|"
     r"llev(?:ar|a|an|ó|ando|amos)\s+a\s+cabo)\s+(?:una?|el|la|los|las)?\s*"
     r"(?:revisi[oó]n|an[aá]lisis|evaluaci[oó]n|seguimiento|mejora|implementaci[oó]n|"
     r"optimizaci[oó]n|verificaci[oó]n|actualizaci[oó]n|monitoreo|estudio|gesti[oó]n|"
     r"validaci[oó]n|an[aá]lisis)\b", 2),
    ("llevar_a_cabo", "'Llevar a cabo' como comodín",
     r"\bllev(?:ar|a|an|ó|ando|amos|arán|ará)\s+a\s+cabo\b", 1),
    ("es_importante", "'Es importante destacar / cabe mencionar / vale la pena señalar'",
     r"\b(?:(?:es|resulta|sigue siendo|ser[aá])\s+(?:muy\s+|realmente\s+)?"
     r"(?:importante|crucial|fundamental|esencial|vital|necesario|clave)\s+"
     r"(?:destacar|resaltar|se[ñn]alar|mencionar|notar|recordar|subrayar|tener en cuenta|"
     r"tener presente)|cabe\s+(?:mencionar|destacar|se[ñn]alar|resaltar|recordar|subrayar|aclarar)|"
     r"vale la pena\s+(?:destacar|mencionar|se[ñn]alar|resaltar|notar|recordar|subrayar))\b", 3),
    ("apertura_mundo", "Apertura 'En el mundo actual / En un mundo cada vez más…'",
     r"\b(?:en el mundo (?:actual|de hoy|moderno|digital)|en un mundo (?:cada vez m[aá]s|donde|en el que|en constante)|"
     r"en la era (?:digital|actual|de la)|en el panorama (?:actual|digital)|en el contexto actual|"
     r"en la sociedad actual|en los tiempos que corren)\b", 3),
    ("cierre_resumen", "Cierre 'En resumen / En conclusión / En definitiva'",
     r"\b(?:en resumen|en conclusi[oó]n|en definitiva|para concluir|en s[ií]ntesis|en suma|"
     r"para resumir|como conclusi[oó]n|para finalizar|en pocas palabras)\b", 3),
    ("calco_ingles", "Calco del inglés ('jugar un rol', 'hacer sentido', 'en orden a')",
     r"\b(?:(?:jug(?:ar|ó|ando|ará|arán|amos)|jueg(?:a|an|ue|uen))\s+un\s+(?:rol|papel)|"
     r"(?:hac(?:er|e|en|ía|ían)|hizo)\s+sentido|en orden (?:a|de)\b|al final del d[ií]a|"
     r"tom(?:ar|a|an|ó|ando)\s+ventaja\s+de|moverse hacia adelante|ir hacia adelante|"
     r"a trav[eé]s de la industria|dar un paso atr[aá]s y)\b", 3),
    ("gerundio_cola", "Gerundio de posterioridad (', permitiendo…', ', reflejando…')",
     r",\s+(?:permitiendo|facilitando|garantizando|asegurando|reflejando|demostrando|generando|"
     r"contribuyendo|promoviendo|fomentando|impulsando|consolidando|fortaleciendo|destacando|"
     r"subrayando|mejorando|optimizando|posicion[aá]ndose|convirti[eé]ndose|sentando|"
     r"marcando|se[ñn]alando|evidenciando|ofreciendo)\b", 2),
    ("no_solo_sino", "Falsa contraposición ('no solo X, sino Y' / 'no es X, es Y')",
     r"\b(?:no solo\b[^.\n]{1,120}?\bsino\s+(?:tambi[eé]n|que tambi[eé]n|adem[aá]s)|"
     r"no es\s+(?:solo|solamente|simplemente|[uú]nicamente)?\s*[^.,;\n]{1,60}[,;]\s*(?:sino|es)\b|"
     r"no se trata\s+(?:solo|solamente|simplemente)?\s*de\s+[^.\n]{1,60}[,;]\s*sino\b)", 3),
    ("palabras_moda", "Palabras de moda ('potenciar', 'sumergirse', 'desbloquear', 'holístico')",
     r"\b(?:potenci(?:ar|a|an|ando|e|en|ó|amos|ará|arán)|sum[eé]rgete|sumergirse|sumergirnos|sumergirte|"
     r"desbloque(?:ar|a|an|ando|e|en|ó)|aprovech(?:ar|a|an|ando|e|en|amos)\s+al\s+m[aá]ximo|"
     r"hol[ií]stic[oa]s?|sinergias?|ecosistemas?|robust[oa]s?|vibrantes?|crucial(?:es)?|"
     r"revolucion(?:ar|a|an|ando|ario|aria|arios|arias)|transformador(?:a|es|as)?|"
     r"de vanguardia|de clase mundial|de talla mundial|adent(?:rarnos|r[eé]monos|rarse)|"
     r"profundic(?:emos|e)|navegar? (?:por )?el complejo|tapiz|pilar(?:es)? fundamental(?:es)?)\b", 2),
    ("sin_duda", "Certeza vacía ('sin lugar a dudas', 'sin duda alguna')",
     r"\b(?:sin lugar a dudas|sin duda alguna|indudablemente|innegable(?:mente)?|"
     r"sin lugar a duda)\b", 2),
    ("significado_inflado", "Significado inflado ('marca un antes y un después', 'se erige como')",
     r"\b(?:marca(?:ndo|r|rá)? un antes y un despu[eé]s|un punto de inflexi[oó]n|representa un hito|"
     r"un hito (?:en|de|importante)|es (?:un )?testimonio de|testimonio del? |se erige como|se alza como|"
     r"se posiciona como|funge como|fungir como|se configura como|desempe[ñn](?:a|an|ar)\s+un\s+papel)\b", 3),
    ("lenguaje_publicitario", "Lenguaje publicitario ('inigualable', 'experiencia única', 'solución integral')",
     r"\b(?:inigualable|incomparable|excepcional|l[ií]der en su categor[ií]a|de primer nivel|"
     r"experiencia (?:[uú]nica|inolvidable|incre[ií]ble)|soluci[oó]n integral|siguiente nivel|"
     r"te invitamos a descubrir|no te lo pierdas|descubre (?:c[oó]mo|el poder)|"
     r"una amplia gama de|una (?:amplia|rica|vasta) (?:variedad|selecci[oó]n) de|"
     r"dise[ñn]ad[oa]s? pensando en ti|lo mejor de dos mundos)\b", 2),
    ("autoridad_vaga", "Autoridad sin nombre ('los expertos coinciden')",
     r"\b(?:los expertos (?:coinciden|afirman|se[ñn]alan|opinan|recomiendan)|seg[uú]n (?:los )?expertos|"
     r"diversos estudios|numerosos estudios|m[uú]ltiples estudios|muchos (?:especialistas )?coinciden|"
     r"diversas fuentes|se dice que|algunos cr[ií]ticos|investigaciones recientes)\b", 2),
    ("resto_chat", "Restos de chat ('espero que te sirva', 'aquí tienes')",
     r"(?<!\w)(?:¡?excelente pregunta|¡?buena pregunta|espero que (?:esto )?te (?:sea [uú]til|sirva|ayude)|"
     r"espero haberte ayudado|como (?:un )?(?:modelo de lenguaje|asistente de ia)|"
     r"no dudes en (?:preguntar|contactarme|escribirme|consultarme)|"
     r"¿te gustar[ií]a que (?:profundice|te ayude|ample[ií]e)|"
     r"claro,? aqu[ií] tienes|aqu[ií] tienes (?:una|un|el|la|tu)|¡con gusto|me alegra que)", 4),
    ("preambulo", "Preámbulo ('veamos a fondo…', 'a continuación veremos')",
     r"\b(?:veamos|exploremos|analicemos|vamos a (?:ver|explorar|analizar|sumergirnos|profundizar)|"
     r"a continuaci[oó]n (?:te presento|veremos|exploraremos|se detalla|encontrar[aá]s)|"
     r"en este (?:art[ií]culo|texto|post) (?:veremos|exploraremos|analizaremos))\b", 2),
    ("contrario_inexistente", "Discutir con un contrario inexistente ('no me malinterpretes', 'seamos honestos')",
     r"\b(?:no me malinterpretes|no me malentiendas|no me malinterpreten|seamos honestos|seamos sinceros)\b", 1),
    ("sabiduria_vacia", "Sabiduría vacía ('la clave del éxito')",
     r"\b(?:la clave (?:del|para el|de la|est[aá] en)|la clave del [eé]xito|"
     r"el [eé]xito radica|todo se reduce a|al final (?:lo que importa|del camino))\b", 2),
    ("calificador_apilado", "Calificadores apilados ('podría quizás', 'potencialmente podría')",
     r"\b(?:(?:podr[ií]a|podr[ií]an|puede|pueden)\s+(?:quiz[aá]s?|tal vez|posiblemente|potencialmente)|"
     r"(?:quiz[aá]s?|tal vez|posiblemente|potencialmente)\s+(?:podr[ií]a|podr[ií]an|pueda|puedan)|"
     r"de alguna manera (?:podr[ií]a|puede))\b", 2),
    ("pasiva_traduccion", "Pasiva de traducción ('es realizado por el equipo')",
     r"\b(?:es|son|fue|fueron|ser[aá]n?|est[aá]n?)\s+(?:realizad|efectuad|ejecutad|desarrollad|"
     r"implementad|utilizad|llevad|emplead|proporcionad|brindad)[oa]s?\s+por\b", 1),
    ("cadena_de", "Cadena de 'de/del' (tres o más seguidos)",
     r"\b\w+\s+de(?:l|\s+(?:la|los|las))?\s+\w+\s+de(?:l|\s+(?:la|los|las))?\s+\w+\s+de(?:l|\s+(?:la|los|las))?\s+\w+", 1),
    ("conector_abusivo", "Conectores al inicio de oración ('Además,', 'Asimismo,', 'Adicionalmente,')",
     r"(?:^|[.!?]\s+)(?:adem[aá]s|asimismo|adicionalmente|por otro lado|igualmente|por a[ñn]adidura|"
     r"en consecuencia|cabe se[ñn]alar|es por ello que|es por esto que),", 1),
    ("emoji_vinetas", "Emojis en viñetas o títulos",
     r"^[ \t]*(?:(?:[-*•>]|\d+[.)]|#{1,6})[ \t]*)?[\U0001F300-\U0001FAFF☀-➿⭐⬆✅❌]",
     2),
    ("flechas_titulo", "Flechas o símbolos decorativos al estilo infografía",
     r"(?:^|\s)(?:→|➡️?|➜|⇒)\s", 1),
    ("peninsular", "Formas de 'vosotros' (la skill apunta a español latino neutro)",
     r"\b(?:vosotros|vosotras|vuestr[oa]s?|ten[eé]is|pod[eé]is|quer[eé]is|hab[eé]is|sab[eé]is|"
     r"haced|venid)\b", 2),
]
# Patrones con regla propia (no son una sola regex).
FUNCIONES = [
    ("guion_largo", "Abuso de guion largo (—)", 1),
    ("dos_puntos", "Abuso de dos puntos a media frase", 1),
    ("negritas", "Negritas decorativas en exceso", 1),
    ("titulo_ingles", "Mayúsculas de título al estilo inglés", 2),
]

PALABRAS_FUNCION_TITULO = {
    "De", "Del", "La", "El", "Los", "Las", "Tu", "Tus", "Para", "Con", "En", "Y", "Un", "Una",
    "Por", "Que", "Como", "Su", "Sus", "Al", "A", "O", "Sin", "Sobre",
}


AVISO = ("AVISO: es un heurístico. El texto humano normal también puntúa; sirve para "
         "comparar el MISMO texto antes y después, no para decidir si algo lo escribió una IA.")


def normalizar(texto):
    return unicodedata.normalize("NFC", texto)


def enmascarar(texto):
    """Quita lo que no debe contarse: código, URLs, citas y líneas con '>'."""
    texto = re.sub(r"```.*?```", " ", texto, flags=re.S)
    texto = re.sub(r"`[^`\n]+`", " ", texto)
    texto = re.sub(r"https?://\S+|www\.\S+", " ", texto)
    texto = re.sub(r"^[ \t]*>.*$", " ", texto, flags=re.M)
    texto = re.sub(r"«[^»\n]{0,400}»", " ", texto)
    texto = re.sub(r"“[^”\n]{0,400}”", " ", texto)
    texto = re.sub(r'"[^"\n]{0,400}"', " ", texto)
    return texto


def contar_palabras(texto):
    sin_codigo = re.sub(r"```.*?```", " ", texto, flags=re.S)
    sin_codigo = re.sub(r"https?://\S+", " ", sin_codigo)
    return len(re.findall(r"\w+", sin_codigo))


def _hits_regex(regex, texto):
    return [m.group(0).strip() for m in re.finditer(regex, texto, FLAGS)]


def _guion_largo(texto, palabras):
    n = texto.count("—")
    permitido = max(2, palabras // 150)
    exceso = max(0, n - permitido)
    return ["—"] * exceso


def _dos_puntos(texto, palabras):
    n = 0
    for linea in texto.splitlines():
        for m in re.finditer(r":(?=\s+\S)", linea):
            i = m.start()
            if i > 0 and linea[i - 1].isdigit():
                continue  # horas 10:30, proporciones 3:1
            n += 1
    permitido = max(1, palabras // 120)
    return [":"] * max(0, n - permitido)


def _negritas(texto, palabras):
    n = len(re.findall(r"\*\*[^*\n]+\*\*", texto))
    permitido = max(1, palabras // 100)
    return ["**"] * max(0, n - permitido)


def _titulo_ingles(texto, palabras):
    hits = []
    for linea in texto.splitlines():
        crudo = linea.strip()
        if not crudo:
            continue
        limpio = re.sub(r"^(?:#{1,6}\s*|\*\*|\d+[.)]\s*|[-*•]\s*)", "", crudo)
        limpio = limpio.strip("* ").strip()
        if not limpio or limpio[-1] in ".!?;,":
            continue
        if limpio.isupper():
            continue
        pal = limpio.split()
        if not 4 <= len(pal) <= 14:
            continue
        resto = pal[1:]
        funcion_mayus = [p for p in resto if p in PALABRAS_FUNCION_TITULO]
        largas = [p for p in resto if len(re.sub(r"\W", "", p)) > 3]
        largas_mayus = [p for p in largas if p[:1].isupper()]
        if funcion_mayus and len(largas_mayus) >= 2:
            hits.append(limpio)
        elif len(largas) >= 4 and len(largas_mayus) / len(largas) >= 0.8:
            hits.append(limpio)
    return hits


_FUNC = {
    "guion_largo": _guion_largo,
    "dos_puntos": _dos_puntos,
    "negritas": _negritas,
    "titulo_ingles": _titulo_ingles,
}


def analizar(texto):
    texto = normalizar(texto)
    palabras = contar_palabras(texto)
    limpio = enmascarar(texto)
    resultados = []
    for pid, nombre, regex, peso in PATRONES:
        hits = _hits_regex(regex, limpio)
        resultados.append({"id": pid, "nombre": nombre, "peso": peso,
                           "conteo": len(hits), "ejemplos": hits[:3]})
    for pid, nombre, peso in FUNCIONES:
        # Las funciones trabajan sobre el texto sin código ni citas.
        hits = _FUNC[pid](limpio, palabras)
        resultados.append({"id": pid, "nombre": nombre, "peso": peso,
                           "conteo": len(hits), "ejemplos": hits[:3]})
    total = sum(r["conteo"] for r in resultados)
    ponderado = sum(r["conteo"] * r["peso"] for r in resultados)
    puntuacion = round(ponderado / palabras * 100, 2) if palabras else 0.0
    return {"palabras": palabras, "total_hallazgos": total,
            "puntuacion_por_100_palabras": puntuacion, "aviso": AVISO,
            "patrones": resultados}


def imprimir_tabla(res, salida):
    activos = [r for r in res["patrones"] if r["conteo"]]
    activos.sort(key=lambda r: r["conteo"] * r["peso"], reverse=True)
    print(f"{'patron':<24}{'n':>4}{'peso':>6}  ejemplo", file=salida)
    print("-" * 70, file=salida)
    for r in activos:
        ej = (r["ejemplos"][0] if r["ejemplos"] else "").replace("\n", " ")[:40]
        print(f"{r['id']:<24}{r['conteo']:>4}{r['peso']:>6}  {ej}", file=salida)
    if not activos:
        print("(sin hallazgos)", file=salida)
    print("-" * 70, file=salida)
    print(AVISO, file=salida)
    print(f"palabras: {res['palabras']} | hallazgos: {res['total_hallazgos']} | "
          f"puntuacion por 100 palabras: {res['puntuacion_por_100_palabras']}", file=salida)


def leer(origen):
    if origen == "-":
        datos = sys.stdin.buffer.read()
    else:
        with open(origen, "rb") as f:
            datos = f.read()
    return datos.decode("utf-8-sig")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Detecta patrones de tono de IA en español.")
    ap.add_argument("archivo", help="ruta del texto o '-' para la entrada estándar")
    ap.add_argument("--json", action="store_true", help="salida en JSON")
    args = ap.parse_args(argv)
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    try:
        texto = leer(args.archivo)
    except (OSError, UnicodeDecodeError) as e:
        print(f"error de lectura: {e}", file=sys.stderr)
        return 2
    res = analizar(texto)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        imprimir_tabla(res, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
