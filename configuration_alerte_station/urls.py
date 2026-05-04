from django.urls import path
from configuration_alerte_station import views

urlpatterns = [
    path('configuration_alerte_station/', views.ConfigurationAlerteStationListe.as_view()),
    path('configuration_alerte_station/<int:elmbypage>/<int:numpage>/', views.ConfigurationAlerteStationListe.as_view()),
    path('configuration_alerte_station/<uuid:pk>/delete/', views.ConfigurationAlerteStationDetail.as_view()),
    path('configuration_alerte_station/configuration/', views.ConfigurationAlerteStationAvecNonConfigures.as_view()),
]