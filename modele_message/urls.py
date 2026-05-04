from django.urls import path
from modele_message import views

urlpatterns = [
    path('modelemessages/', views.ModeleMessageList.as_view()),
    path('modelemessages/add/', views.ModeleMessageAdd.as_view()),
    path('modelemessages/<uuid:pk>/', views.ModeleMessageDetails.as_view()),
]