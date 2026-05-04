from django.urls import path
from groupe_circuits import views

urlpatterns = [
    path('groupecircuits/', views.GroupeCircuitsList.as_view()),
    path('groupecircuits/add/', views.GroupeCircuitsAdd.as_view()),
    path('groupecircuits/<int:elmbypage>/<int:numpage>/', views.GroupeCircuitsList.as_view()),
    path('groupecircuits/<uuid:pk>/', views.GroupeCircuitsDetails.as_view()),
]