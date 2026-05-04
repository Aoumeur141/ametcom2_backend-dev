from django.urls import path
from voie_http import views

urlpatterns = [
    path('fileretrieves/', views.ReceptionMessage.as_view()),
]