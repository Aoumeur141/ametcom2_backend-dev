from django.urls import path
from station import views

urlpatterns = [
    path('stations/', views.StationList.as_view()),
    path('import_stations/', views.StationsImport.as_view()),
    path('stations/add/', views.StationAdd.as_view()),
    path('stations/cccc/', views.StationCCCC.as_view()),
    path('stations/<int:elmbypage>/<int:numpage>/', views.StationList.as_view()),
    path('stations/<uuid:pk>/', views.StationDetails.as_view()),
]