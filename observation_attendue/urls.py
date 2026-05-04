from django.urls import path
from observation_attendue import views

urlpatterns = [
    path('observation_attendues/', views.ObservationAttendueListe.as_view()),
    path('observation_attendues/<int:elmbypage>/<int:numpage>/', views.ObservationAttendueListe.as_view()),
    path('observation_attendues/<uuid:pk>/', views.ObservationAttendueDetails.as_view()),
]