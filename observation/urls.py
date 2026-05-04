from django.urls import path
from observation import views

urlpatterns = [
    path("observations/", views.ObservationList.as_view()),
    path("obsonelgaz/", views.BulletinSonelgaz.as_view()),
    # path("testapi/<uuid:pk>/", views.ObservationTest.as_view()),
]