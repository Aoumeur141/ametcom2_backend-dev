"""ametcom2_backend URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.1/topics/http/urls/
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
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('core.urls')),
    path('api/', include('circuit.urls')),
    path('api/', include('ttaaii.urls')),
    path('api/', include('document.urls')),
    path('api/', include('voie_http.urls')),
    path('api/', include('planification.urls')),
    path('api/', include('circuits_autorises.urls')),
    path('api/', include('modele_message.urls')),
    path('api/', include('message_service.urls')),
    path('api/', include('entete_message.urls')),
    path('api/', include('reception_document.urls')),
    path('api/', include('pays.urls')),
    path('api/', include('station.urls')),
    path('api/', include('groupe_circuits.urls')),
    path('api/', include('groupe_stations.urls')),
    path('api/', include('evenement.urls')),
    path('api/', include('compilation.urls')),
    path('api/', include('message_attendu.urls')),
    path('api/', include('alarme_message_attendu.urls')),
    path('api/', include('observation_attendue.urls')),
    path('api/', include('alarme_observation_attendue.urls')),
    path('api/', include('observation.urls')),
    path('api/', include('voie_telechargement_ftp.urls')),
    path('api/', include('alerte_station.urls')),
    path('api/', include('configuration_alerte_station.urls')),
    path('api/', include('historique_ametprod.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
