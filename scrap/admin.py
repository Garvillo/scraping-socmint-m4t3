from django.contrib import admin

from .models import Busqueda, Entrada


class EntradaInline(admin.TabularInline):
    model = Entrada
    extra = 0
    fields = ("titulo", "fecha", "sentimiento", "likes", "comentarios",
              "compartidos", "visualizaciones", "respuesta_empresa")


@admin.register(Busqueda)
class BusquedaAdmin(admin.ModelAdmin):
    list_display = ("cadena", "sitio", "periodo", "num_entradas", "creado_en")
    search_fields = ("cadena",)
    inlines = [EntradaInline]


@admin.register(Entrada)
class EntradaAdmin(admin.ModelAdmin):
    list_display = (
        "titulo", "author", "busqueda", "fecha", "sentimiento",
        "likes", "comentarios", "compartidos", "visualizaciones",
        "respuesta_empresa",
    )
    list_editable = (
        "sentimiento", "likes", "comentarios", "compartidos",
        "visualizaciones", "respuesta_empresa",
    )
    list_filter = ("busqueda", "sentimiento")
    search_fields = ("titulo", "opinion", "url", "author")
    ordering = ("-creado_en",)
