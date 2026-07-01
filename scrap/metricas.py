"""Extracción de métricas (likes, comentarios, compartidos, visualizaciones)
y del autor a partir del texto y la URL de una entrada.

Los snippets de Google (sobre todo de TikTok) suelen incluir cosas como
"280Me gusta. 8Comentarios. 54Veces compartido." o "24.8K Likes, 73 Comments".
"""

import re

# Etiquetas (en español e inglés) que siguen al número de cada métrica.
_ETIQUETAS = {
    "likes": r"me gusta|likes?|reacciones?",
    "comentarios": r"comentarios?|comments?",
    "compartidos": r"veces compartido|compartidos?|compartir|shares?",
    "visualizaciones": r"reproducciones?|visualizaciones?|views?|reproducc\w*",
}

# Un número tipo 280, 1.244, 21.3K, 24.8K, 3M...
_NUM = r"(\d[\d.,]*)\s*([KkMm]|mil)?"


def _a_entero(numero, sufijo):
    """Convierte ('21.3', 'K') -> 21300, ('1.244', None) -> 1244."""
    numero = numero.strip()
    sufijo = (sufijo or "").lower()
    if sufijo in ("k", "mil"):
        mult = 1000
    elif sufijo == "m":
        mult = 1_000_000
    else:
        mult = 1

    try:
        if mult != 1:
            # Con sufijo el punto/coma es decimal: 21.3K -> 21.3 * 1000
            return int(round(float(numero.replace(",", ".")) * mult))
        # Sin sufijo, puntos/comas son separadores de miles: 1.244 -> 1244
        return int(numero.replace(".", "").replace(",", ""))
    except ValueError:
        return None


def extraer_metricas(texto):
    """Devuelve un dict con las métricas encontradas en el texto (o None)."""
    texto = texto or ""
    metricas = {}
    for campo, etiquetas in _ETIQUETAS.items():
        m = re.search(_NUM + r"\s*(?:" + etiquetas + r")", texto, re.IGNORECASE)
        metricas[campo] = _a_entero(m.group(1), m.group(2)) if m else None
    return metricas


# Nombres de ruta que NO son un autor (perfiles/páginas de Facebook).
_NO_AUTOR = {
    "groups", "watch", "story.php", "permalink.php", "media", "events",
    "pages", "p", "reel", "reels", "explore", "tv", "discover", "tag",
}


def extraer_autor(url, texto=""):
    """Intenta obtener el autor desde la URL y, si no, desde el texto."""
    url = url or ""

    # TikTok: tiktok.com/@usuario/video/...
    m = re.search(r"tiktok\.com/@([A-Za-z0-9_.]+)", url)
    if m:
        return m.group(1)

    # Facebook: facebook.com/<perfil>/posts|videos|photos|reel...
    m = re.search(r"facebook\.com/([A-Za-z0-9.\-]+)/(?:posts|videos|photos|reels?)", url)
    if m and m.group(1) not in _NO_AUTOR:
        return m.group(1)

    # Instagram: instagram.com/<usuario>/ (no /p/ ni /reel/)
    m = re.search(r"instagram\.com/([A-Za-z0-9_.]+)/?$", url)
    if m and m.group(1) not in _NO_AUTOR:
        return m.group(1)

    # Fallback fiable: "... video from AUTOR (@handle)" -> handle.
    m = re.search(r"\(@([A-Za-z0-9_.]{2,})\)", texto or "")
    if m:
        return m.group(1)

    return ""
