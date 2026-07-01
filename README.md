# Herramienta de escucha activa en redes sociales (SOCMINT)

Aplicación web desarrollada para una práctica del Máster en Ciberinteligencia.
Automatiza la **escucha activa (social listening)** de la opinión pública sobre
un producto o marca en redes sociales, empleando técnicas de **Google dorking**.
Se enmarca en la disciplina **SOCMINT** (*Social Media Intelligence*),
especialización de **OSINT** centrada en redes sociales, operando en todo
momento sobre información **pública** (contenido indexado por buscadores, sin
acceder a espacios cerrados ni autenticarse), lo que la mantiene dentro del
marco de fuentes abiertas.

## Objetivo

Dado un término de búsqueda (p. ej. un producto de la marca Hacendado), la
herramienta localiza publicaciones públicas que lo mencionan en Facebook,
Instagram y TikTok, las almacena de forma estructurada y las enriquece con
análisis (sentimiento, métricas de impacto y autoría) para apoyar el trabajo
del analista.

## Cómo funciona

1. **Recolección (dorking).** Para cada red se construye el dork
   `términos site:<red>` (p. ej. `humus hacendado site:tiktok.com`) y se lanza
   contra Google a través de la API de **Serper.dev**, que devuelve los
   resultados reales en JSON. Se usa una API porque el scraping directo de
   Google/Bing/DuckDuckGo está bloqueado desde servidor (JS obligatorio,
   captchas, HTTP 429).
2. **Acotación temporal.** Filtro por fecha (`tbs=qdr`) para ceñir la escucha a
   una ventana; por defecto los **últimos 6 meses**.
3. **Paginación completa.** Recorre todas las páginas de resultados del periodo
   (10 por página, con un techo de seguridad), deduplicando por URL.
4. **Persistencia.** Cada resultado se guarda enlazado a su búsqueda, evitando
   duplicados y sin sobrescribir el análisis manual.
5. **Enriquecimiento automático:**
   - **Sentimiento** (positivo / negativo / neutro) mediante un analizador
     heurístico por diccionario en español, con tratamiento de negaciones.
   - **Métricas de impacto** (likes, comentarios, compartidos, visualizaciones)
     extraídas del texto del resultado cuando están presentes.
   - **Autor** obtenido de la URL o del propio texto.
6. **Explotación.** Interfaz de consulta con tabla por búsqueda, resumen de
   sentimiento (conteos y %), edición manual vía Django Admin y **exportación a
   JSON** de cada búsqueda para su posterior análisis.

## Modelo de datos

- **Busqueda**: término, sitio (red social), periodo y nº de entradas.
- **Entrada** (relacionada con su búsqueda): fecha, autor, título, opinión, URL,
  sentimiento, likes, comentarios, compartidos, visualizaciones, respuesta de la
  empresa y notas del analista.

## Funcionalidades principales

- Búsqueda por producto/marca en **Facebook, Instagram y TikTok**.
- Filtro temporal y opción de coincidencia exacta.
- Almacenamiento estructurado en base de datos con histórico de búsquedas.
- Clasificación automática de sentimiento y resumen agregado por búsqueda.
- Extracción automática de métricas de impacto y autoría.
- Exportación a JSON y edición/curado manual desde el panel de administración.

## Stack técnico

- **Python 3.12** / **Django 6**
- **SQLite** como base de datos
- **API Serper.dev** (Google Search) para la recolección
- Analizador de sentimiento y extractor de métricas propios (sin dependencias
  pesadas)

## Aplicación a la ciberinteligencia

La herramienta se inscribe en la disciplina **SOCMINT** (*Social Media
Intelligence*), especialización de **OSINT** aplicada a redes sociales. Al
limitarse a contenido **público** e indexado —sin infiltrarse en grupos
cerrados, acceder a mensajería privada ni emplear cuentas encubiertas— se
mantiene íntegramente dentro del marco de fuentes abiertas (OSINT).

Materializa el ciclo básico de inteligencia: **recolección** dirigida mediante
dorking, **procesamiento** y normalización de los datos, **análisis**
(sentimiento e impacto) y **difusión** (exportación estructurada). Es aplicable
a monitorización de marca, detección de crisis reputacionales, identificación de
cuentas influyentes y seguimiento de la conversación pública en torno a un
objetivo.

## Limitaciones

- Depende de lo que Google haya indexado y de lo que incluya cada snippet: no
  todas las entradas traen métricas o autor.
- Las visualizaciones rara vez aparecen en los resultados de búsqueda.
- El análisis de sentimiento es heurístico (no capta ironía ni sarcasmo); se
  concibe como sugerencia revisable por el analista.
- Uso previsto: investigación y análisis sobre información **pública**.
