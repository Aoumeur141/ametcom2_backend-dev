from django.urls import path
from core import views

urlpatterns = [
    path('users/<int:elmbypage>/<int:numpage>/', views.UserList.as_view()),
    path('signup/', views.UserRegistrationView.as_view()),
    path('signin/', views.UserLoginView.as_view()),
    path('users/<uuid:pk>/', views.UserDetails.as_view()),
    path('users/sanscircuit/', views.UserSansCircuit.as_view()),
]