from django.urls import path
from alarme_message_attendu import views

urlpatterns = [
    path('alarme_message_attendus/<int:elmbypage>/<int:numpage>/', views.AlarmeMessageAttenduListe.as_view()),
    path('alarme_message_attendus/acquitter/', views.AlarmeMessageAttenduDetails.as_view()),
    path('alarme_message_attendus/acquittertous/', views.AlarmeMessageAttenduAcquitterTous.as_view()),
]