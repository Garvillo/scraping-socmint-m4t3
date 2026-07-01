"""Análisis de sentimiento heurístico (por diccionario) en español.

No usa dependencias externas: normaliza el texto, cuenta palabras positivas y
negativas y tiene en cuenta negaciones cercanas ("no bueno" -> negativo).
Es una sugerencia orientativa; el analista puede corregirla a mano.
"""

import re
import unicodedata

# Palabras (ya sin tildes) que aportan sentimiento positivo.
POSITIVAS = {
    "bueno", "buena", "buenos", "buenas", "buenisimo", "buenisima",
    "rico", "rica", "riquisimo", "riquisima", "delicioso", "deliciosa",
    "sabroso", "sabrosa", "excelente", "genial", "encanta", "encantan",
    "encantado", "encantada", "gusta", "gustan", "gusto", "mejor", "mejores",
    "recomiendo", "recomendable", "recomendado", "perfecto", "perfecta",
    "calidad", "fantastico", "fantastica", "maravilla", "maravilloso",
    "maravillosa", "increible", "espectacular", "sano", "sana", "saludable",
    "fresco", "fresca", "barato", "barata", "economico", "economica",
    "favorito", "favorita", "adoro", "amo", "super", "estupendo", "estupenda",
    "agradable", "satisfecho", "satisfecha", "contento", "contenta", "feliz",
    "brutal", "vicio", "engancha", "adictivo", "top", "bien", "gracias",
    "aprobado", "impresionante", "bueniiisimo", "rikisimo",
    # ámbito alimentación (positivo)
    "cremoso", "cremosa", "delicia", "jugoso", "jugosa", "tierno", "tierna",
    "crujiente", "natural", "autentico", "autentica", "casero", "casera",
    "refrescante", "ligero", "ligera", "recomendadisimo", "riquisimas",
    "buenisimas", "espectaculares", "sabrosisimo",
}

# Palabras (ya sin tildes) que aportan sentimiento negativo.
NEGATIVAS = {
    "malo", "mala", "malos", "malas", "malisimo", "malisima", "asco",
    "asqueroso", "asquerosa", "horrible", "feo", "fea", "caro", "cara",
    "carisimo", "carisima", "decepcion", "decepcionante", "decepcionado",
    "peor", "peores", "fatal", "terrible", "incomible", "soso", "sosa",
    "insipido", "insipida", "artificial", "quimico", "quimica", "engano",
    "timo", "estafa", "basura", "vomitar", "vomito", "danino", "danina",
    "perjudicial", "defectuoso", "defectuosa", "caducado", "caducada", "moho",
    "queja", "quejo", "reclamacion", "evitar", "empeorado", "ultraprocesado",
    "porqueria", "repugnante", "nauseas", "intoxicacion", "pesimo", "pesima",
    "horroroso", "vergonzoso", "estropeado", "rancio", "rancia", "chicle",
    "plastico", "enferma", "enfermo", "dano",
    # ámbito alimentación (negativo)
    "seco", "seca", "grasiento", "grasienta", "aguado", "aguada", "empalagoso",
    "empalagosa", "amargo", "amarga", "quemado", "quemada", "duro", "dura",
    "correoso", "pastoso", "pastosa", "vomitivo", "incomestible", "intragable",
    "podrido", "podrida", "malisimas", "asquerosas", "pesimas",
}

# Palabras que invierten la polaridad de la siguiente palabra de sentimiento.
NEGACIONES = {"no", "nunca", "jamas", "sin", "tampoco", "ni", "nada", "menos"}

# Cuántas palabras antes se mira para detectar una negación.
VENTANA_NEGACION = 3


def _normaliza(texto):
    """Pasa a minúsculas y quita tildes para comparar sin depender de acentos."""
    texto = texto.lower()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto if not unicodedata.combining(c))


def analizar_sentimiento(texto):
    """Devuelve 'positivo', 'negativo' o 'neutro' según el texto."""
    score = 0
    # Se procesa por trozos (separados por puntuación) para que una negación
    # no afecte a palabras de otra frase distinta.
    for trozo in re.split(r"[.,;:!?¡¿\n]+", _normaliza(texto or "")):
        tokens = re.findall(r"\w+", trozo)
        for i, tok in enumerate(tokens):
            if tok in POSITIVAS:
                polaridad = 1
            elif tok in NEGATIVAS:
                polaridad = -1
            else:
                continue
            ventana = tokens[max(0, i - VENTANA_NEGACION):i]
            if any(t in NEGACIONES for t in ventana):
                polaridad = -polaridad
            score += polaridad

    if score > 0:
        return "positivo"
    if score < 0:
        return "negativo"
    return "neutro"
