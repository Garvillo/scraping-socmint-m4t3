from django.db import models


class Busqueda(models.Model):
    """Una búsqueda realizada: qué se buscó, en qué sitio y con qué periodo."""

    cadena = models.CharField("cadena buscada", max_length=255)
    sitio = models.CharField("sitio", max_length=100, default="facebook.com")
    periodo = models.CharField("periodo", max_length=100, blank=True)
    num_entradas = models.PositiveIntegerField("nº de entradas", default=0)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado_en"]
        verbose_name = "búsqueda"
        verbose_name_plural = "búsquedas"

    def __str__(self):
        return f"{self.cadena} · {self.sitio}"


class Entrada(models.Model):
    """Una opinión/post encontrado en una búsqueda.

    Los primeros campos se rellenan automáticamente desde Google (vía Serper);
    el resto son para el análisis manual (mismas columnas que el CSV).
    """

    SENTIMIENTOS = [
        ("", "Sin clasificar"),
        ("positivo", "Positivo"),
        ("negativo", "Negativo"),
        ("neutro", "Neutro"),
    ]

    # Búsqueda a la que pertenece esta entrada.
    busqueda = models.ForeignKey(
        Busqueda, on_delete=models.CASCADE, related_name="entradas",
        null=True, blank=True,
    )

    # --- Automáticos (desde Google) ---
    cadena = models.CharField("búsqueda", max_length=255)
    fecha = models.CharField("fecha", max_length=100, blank=True)
    author = models.CharField("autor", max_length=255, blank=True)
    titulo = models.TextField("título", blank=True)
    opinion = models.TextField("opinión", blank=True)
    url = models.URLField("URL", max_length=1000)

    # --- Para rellenar en el análisis ---
    sentimiento = models.CharField(
        max_length=20, choices=SENTIMIENTOS, blank=True, default="")
    likes = models.PositiveIntegerField(null=True, blank=True)
    comentarios = models.PositiveIntegerField(null=True, blank=True)
    compartidos = models.PositiveIntegerField(null=True, blank=True)
    visualizaciones = models.PositiveIntegerField(null=True, blank=True)
    respuesta_empresa = models.CharField(max_length=255, blank=True)
    notas_analista = models.TextField(blank=True)

    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado_en"]
        verbose_name = "entrada"
        verbose_name_plural = "entradas"
        # Una misma URL puede aparecer en varias búsquedas, pero no repetirse
        # dentro de la misma búsqueda.
        unique_together = ("busqueda", "url")

    def __str__(self):
        return f"{self.titulo[:60]} ({self.cadena})"
