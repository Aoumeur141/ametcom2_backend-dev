from django.urls import path
from document import views


urlpatterns = [
    path('documents/all/', views.DocuementAll.as_view()),
    path('documents/', views.DocumentList.as_view()),
    path('documents/<int:elmbypage>/<int:numpage>/', views.DocumentList.as_view()),
    path('documents/<uuid:pk>/', views.DocumentDetails.as_view()),
]