from django.urls import path
from circuits_autorises import views

urlpatterns = [
    path('circuitsautorises/', views.CircuitsAutorisesList.as_view()),
    path('circuitsautorises/<int:elmbypage>/<int:numpage>/', views.CircuitsAutorisesList.as_view()),
    path('circuitsautorises/<uuid:pk>/', views.CircuitsAutorisesDetails.as_view()),
]