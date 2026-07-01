"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path

from scrap import views

urlpatterns = [
    path('', views.home, name='home'),
    path('busquedas/', views.busquedas, name='busquedas'),
    path('busquedas/<int:busqueda_id>/', views.busquedas, name='busquedas_detalle'),
    path('busquedas/<int:busqueda_id>/analizar/', views.analizar_busqueda, name='analizar_busqueda'),
    path('busquedas/<int:busqueda_id>/exportar/', views.exportar_busqueda, name='exportar_busqueda'),
    path('admin/', admin.site.urls),
]
