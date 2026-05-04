from django.urls import path
from message_attendu import views

urlpatterns = [
    path('message_attendus/', views.MessageAttenduListe.as_view()),
    path('message_attendus/<int:elmbypage>/<int:numpage>/', views.MessageAttenduListe.as_view()),
    path('message_attendus/<uuid:pk>/', views.MessageAttenduDetails.as_view()),
]