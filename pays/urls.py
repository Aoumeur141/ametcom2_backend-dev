from django.urls import path
from pays import views

urlpatterns = [
    path('pays/', views.PaysList.as_view()),
    path('pays/add/', views.PaysAdd.as_view()),
    path('pays/<int:elmbypage>/<int:numpage>/', views.PaysList.as_view()),
    path('pays/<uuid:pk>/', views.PaysDetails.as_view()),
]