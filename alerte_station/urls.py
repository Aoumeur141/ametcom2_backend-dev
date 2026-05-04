from django.urls import path
from alerte_station import views

urlpatterns = [
    path('alerte_station/<int:elmbypage>/<int:numpage>/', views.AlerteStationListe.as_view()),
    path('alerte_station/<uuid:pk>/acquitter/', views.AlerteStationDelete.as_view()),
    path('alerte_station/acquittertous/', views.AlerteStationDeleteAll.as_view()),
    path('alerte_station/count/', views.AlerteStationCount.as_view()),
]