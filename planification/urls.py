from django.urls import path
from planification import views

urlpatterns = [
    path('planifications/', views.PlanificationListe.as_view()),
    path('planifications/<int:elmbypage>/<int:numpage>/', views.PlanificationListe.as_view()),
    path('planifications/<uuid:pk>/', views.PlanificationDetails.as_view()),
]