from django.urls import path
from evenement import views

urlpatterns = [
    path('evenements/<int:elmbypage>/<int:numpage>/',views.EvenementList.as_view()),
    path('evenements/acquitter/',views.EvenementList.as_view()),
]