import requests
from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify

from .metricas import extraer_autor, extraer_metricas
from .models import Busqueda, Entrada
from .sentimiento import analizar_sentimiento

# Sitios sobre los que se puede buscar (dork site:...).
SITIOS = {
    "facebook.com": "Facebook",
    "instagram.com": "Instagram",
    "tiktok.com": "TikTok",
}
SITIO_POR_DEFECTO = "facebook.com"

SERPER_URL = "https://google.serper.dev/search"

# El plan gratuito de Serper solo permite 10 resultados por petición (num=10),
# pero la paginación (page=1,2,3…) sí está disponible, así que encadenamos
# páginas hasta agotar los resultados del periodo.
RESULTADOS_POR_PAGINA = 10

# Techo de seguridad de páginas (cada página = 1 crédito de Serper y Google
# deja de paginar por sí mismo mucho antes de esto en la práctica).
MAX_PAGINAS = 30

# Filtros temporales de Google (tbs=qdr:...). Clave -> (valor tbs, etiqueta).
PERIODOS = {
    "": ("", "Cualquier fecha"),
    "m": ("qdr:m", "Último mes"),
    "m6": ("qdr:m6", "Últimos 6 meses"),
    "y": ("qdr:y", "Último año"),
}
PERIODO_POR_DEFECTO = "m6"

def _buscar_en_google(cadena, sitio=SITIO_POR_DEFECTO, paginas=None, exacta=False,
                      periodo=PERIODO_POR_DEFECTO):
    """Busca `cadena` con el dork cadena site:<sitio>.

    Usa la API de Serper.dev (resultados reales de Google en JSON).
    - `sitio`: dominio al que se limita la búsqueda (facebook.com, instagram.com).
    - `exacta`: si es True, envuelve la cadena en comillas (frase exacta).
    - `paginas`: nº máximo de páginas de 10 resultados. Si es None, recorre
      TODAS las páginas del periodo hasta agotarlas (con techo MAX_PAGINAS).
    - `periodo`: clave de PERIODOS para acotar por fecha (6 meses por defecto).
    Devuelve una lista de dicts con title, url, description y date.
    """
    api_key = getattr(settings, "SERPER_API_KEY", "")
    if not api_key:
        raise RuntimeError(
            "Falta la clave de Serper. Define la variable de entorno "
            "SERPER_API_KEY (consíguela gratis en https://serper.dev)."
        )

    termino = f'"{cadena}"' if exacta else cadena
    query = f"{termino} site:{sitio}"
    tbs = PERIODOS.get(periodo, PERIODOS[PERIODO_POR_DEFECTO])[0]
    headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}

    tope = MAX_PAGINAS if paginas is None else min(paginas, MAX_PAGINAS)

    resultados = []
    vistos = set()
    for page in range(1, tope + 1):
        payload = {
            "q": query,
            "num": RESULTADOS_POR_PAGINA,
            "page": page,
            "gl": "es",
            "hl": "es",
        }
        if tbs:
            payload["tbs"] = tbs

        resp = requests.post(SERPER_URL, json=payload, headers=headers, timeout=20)
        resp.raise_for_status()
        organicos = resp.json().get("organic", [])
        if not organicos:
            break  # no hay más resultados

        nuevos = 0
        for r in organicos:
            url = r.get("link", "")
            if not url or url in vistos:
                continue
            vistos.add(url)
            nuevos += 1
            resultados.append({
                "title": r.get("title", ""),
                "url": url,
                "description": r.get("snippet", ""),
                "date": r.get("date", ""),
            })

        # Si Google devuelve una página incompleta o solo repetidos, se acabó.
        if nuevos == 0 or len(organicos) < RESULTADOS_POR_PAGINA:
            break
    return resultados


def _guardar_resultados(cadena, sitio, periodo_label, resultados):
    """Guarda los resultados asociados a su búsqueda (dedup por URL).

    Reutiliza la búsqueda si ya existe (misma cadena, sitio y periodo) y no
    sobrescribe entradas existentes para no pisar el análisis manual.
    Devuelve (busqueda, nº de entradas nuevas).
    """
    busqueda, _ = Busqueda.objects.get_or_create(
        cadena=cadena, sitio=sitio, periodo=periodo_label,
    )
    nuevas = 0
    for r in resultados:
        url = r.get("url", "")
        if not url:
            continue
        titulo = r.get("title", "")
        opinion = r.get("description", "")
        metricas = extraer_metricas(opinion)
        _, creada = Entrada.objects.get_or_create(
            busqueda=busqueda,
            url=url,
            defaults={
                "cadena": cadena,
                "fecha": r.get("date", ""),
                "titulo": titulo,
                "opinion": opinion,
                "author": extraer_autor(url, opinion),
                "sentimiento": analizar_sentimiento(f"{titulo} {opinion}"),
                "likes": metricas["likes"],
                "comentarios": metricas["comentarios"],
                "compartidos": metricas["compartidos"],
                "visualizaciones": metricas["visualizaciones"],
            },
        )
        if creada:
            nuevas += 1

    busqueda.num_entradas = busqueda.entradas.count()
    busqueda.save(update_fields=["num_entradas"])
    return busqueda, nuevas


def home(request):
    cadena = (request.GET.get("cadena") or "").strip()
    exacta = request.GET.get("exacta") == "1"
    periodo = request.GET.get("periodo")
    if periodo not in PERIODOS:
        periodo = PERIODO_POR_DEFECTO
    sitio = request.GET.get("sitio")
    if sitio not in SITIOS:
        sitio = SITIO_POR_DEFECTO

    resultados = []
    error = None
    nuevas = 0

    if cadena:
        try:
            resultados = _buscar_en_google(cadena, sitio=sitio, exacta=exacta, periodo=periodo)
            periodo_label = PERIODOS[periodo][1]
            _, nuevas = _guardar_resultados(cadena, sitio, periodo_label, resultados)
        except requests.HTTPError as exc:
            error = f"Serper devolvió un error HTTP: {exc}"
        except requests.RequestException as exc:
            error = f"No se pudo conectar con Serper: {exc}"
        except Exception as exc:  # noqa: BLE001
            error = str(exc)

    # Texto para volcar en el textarea de resultados.
    if resultados:
        lineas = []
        for i, r in enumerate(resultados, 1):
            cabecera = f"{i}. {r['title']}".rstrip()
            if r["date"]:
                cabecera += f"  ({r['date']})"
            lineas.append(cabecera)
            lineas.append(f"   {r['url']}")
            if r["description"]:
                lineas.append(f"   {r['description']}")
            lineas.append("")
        texto_resultados = "\n".join(lineas).rstrip()
    else:
        texto_resultados = ""

    contexto = {
        "seccion": "buscar",
        "cadena": cadena,
        "exacta": exacta,
        "periodo": periodo,
        "periodos": [(clave, etiqueta) for clave, (_, etiqueta) in PERIODOS.items()],
        "sitio": sitio,
        "sitio_nombre": SITIOS[sitio],
        "resultados": resultados,
        "texto_resultados": texto_resultados,
        "error": error,
        "buscado": bool(cadena),
        "nuevas": nuevas,
        "total_bd": Entrada.objects.count(),
    }
    return render(request, "scrap/home.html", contexto)


def busquedas(request, busqueda_id=None):
    """Lista las búsquedas (submenú) y las entradas de la seleccionada."""
    todas = Busqueda.objects.all()

    seleccionada = None
    if busqueda_id is not None:
        seleccionada = get_object_or_404(Busqueda, pk=busqueda_id)
    elif todas:
        seleccionada = todas.first()

    entradas = seleccionada.entradas.all() if seleccionada else Entrada.objects.none()

    contexto = {
        "seccion": "busquedas",
        "busquedas": todas,
        "seleccionada": seleccionada,
        "entradas": entradas,
        "resumen": _resumen_sentimiento(entradas),
    }
    return render(request, "scrap/busquedas.html", contexto)


def _resumen_sentimiento(entradas):
    """Devuelve contadores y porcentajes de sentimiento de un conjunto."""
    total = len(entradas)
    conteo = {"positivo": 0, "negativo": 0, "neutro": 0, "": 0}
    for e in entradas:
        conteo[e.sentimiento] = conteo.get(e.sentimiento, 0) + 1

    def pct(n):
        return round(100 * n / total) if total else 0

    return {
        "total": total,
        "positivo": conteo["positivo"], "positivo_pct": pct(conteo["positivo"]),
        "negativo": conteo["negativo"], "negativo_pct": pct(conteo["negativo"]),
        "neutro": conteo["neutro"], "neutro_pct": pct(conteo["neutro"]),
        "sin_clasificar": conteo[""], "sin_clasificar_pct": pct(conteo[""]),
    }


def analizar_busqueda(request, busqueda_id):
    """Asigna sentimiento a las entradas de la búsqueda que estén sin clasificar.

    No toca las que ya tienen sentimiento (para no pisar el análisis manual).
    """
    busqueda = get_object_or_404(Busqueda, pk=busqueda_id)
    for entrada in busqueda.entradas.filter(sentimiento=""):
        entrada.sentimiento = analizar_sentimiento(
            f"{entrada.titulo} {entrada.opinion}")
        entrada.save(update_fields=["sentimiento"])
    return redirect("busquedas_detalle", busqueda_id=busqueda.id)


def exportar_busqueda(request, busqueda_id):
    """Exporta a JSON las entradas guardadas de una búsqueda.

    Usa los datos de la base de datos (con el análisis manual ya rellenado),
    sin volver a llamar a Google.
    """
    busqueda = get_object_or_404(Busqueda, pk=busqueda_id)

    entradas = [
        {
            "n": i,
            "fecha": e.fecha,
            "author": e.author,
            "titulo": e.titulo,
            "opinion": e.opinion,
            "url": e.url,
            "sentimiento": e.sentimiento,
            "likes": e.likes,
            "comentarios": e.comentarios,
            "compartidos": e.compartidos,
            "visualizaciones": e.visualizaciones,
            "respuesta_empresa": e.respuesta_empresa,
            "notas_analista": e.notas_analista,
        }
        for i, e in enumerate(busqueda.entradas.all(), 1)
    ]

    datos = {
        "busqueda": {
            "cadena": busqueda.cadena,
            "sitio": busqueda.sitio,
            "periodo": busqueda.periodo,
            "num_entradas": busqueda.num_entradas,
            "creado_en": busqueda.creado_en.isoformat(),
        },
        "resumen_sentimiento": _resumen_sentimiento(busqueda.entradas.all()),
        "entradas": entradas,
    }

    red = busqueda.sitio.split(".")[0]  # facebook / instagram
    nombre = slugify(busqueda.cadena) or "busqueda"
    response = JsonResponse(
        datos,
        json_dumps_params={"ensure_ascii": False, "indent": 2},
    )
    response["Content-Disposition"] = f'attachment; filename="{red}_{nombre}.json"'
    return response
