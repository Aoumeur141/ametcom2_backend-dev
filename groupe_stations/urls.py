from django.urls import path
from groupe_stations import views

urlpatterns = [
    path('groupestations/', views.GroupeStationsList.as_view()),
    path('groupestations/add/', views.GroupeStationsAdd.as_view()),
    path('groupestations/<int:elmbypage>/<int:numpage>/', views.GroupeStationsList.as_view()),
    path('groupestations/<uuid:pk>/', views.GroupeStationsDetails.as_view()),
]