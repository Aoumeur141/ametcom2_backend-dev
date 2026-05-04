from django.urls import path
from alarme_observation_attendue import views

urlpatterns = [
    path('alarme_observation_attendues/<int:elmbypage>/<int:numpage>/', views.AlarmeObservationAttendueListe.as_view()),
    path('alarme_observation_attendues/acquitter/', views.AlarmeObservationAttendueDetails.as_view()),
    path('alarme_observation_attendues/acquittertous/', views.AlarmeObservationAttendueAcquitterTous.as_view()),
]