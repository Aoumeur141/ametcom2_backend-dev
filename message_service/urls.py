from django.urls import path
from message_service import views

urlpatterns = [
    path('messageservices/<int:elmbypage>/<int:numpage>/', views.MessageServiceList.as_view()),
    path('messageservices/<uuid:pk>/', views.MessageServiceDetails.as_view()),
    path('messageservices/<uuid:pk>/acquitter/', views.MessageServiceAcquitter.as_view()),
    path('messageservices/acquittertous/', views.MessageServiceAcquitterAll.as_view()),
    path('messageservices/count/', views.MessageServiceCount.as_view()),
]