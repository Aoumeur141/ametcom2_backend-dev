from django.urls import path
from voie_telechargement_ftp import views

urlpatterns = [
    path('voietelechargementftp/<uuid:pk>/majdossiers/', views.RelancerTelechargementFTP.as_view()),
]