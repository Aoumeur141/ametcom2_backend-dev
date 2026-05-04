from django.urls import path
from compilation import views

urlpatterns = [
    path("compilation/", views.CompilationAddElement.as_view()),
    path("compilation/<int:elmbypage>/<int:numpage>/", views.CompilationListDetail.as_view()),
    path("compilation/<uuid:pk>/", views.CompilationDetails.as_view()),
]