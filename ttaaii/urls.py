from django.urls import path
from ttaaii import views

urlpatterns = [
    path('ttaaiis/', views.TTAAiiList.as_view()),
    path('ttaaiis/all/', views.TTAAiiListAll.as_view()),
    path('ttaaiis/sansautorisation/', views.TTAAiiListSansAutorisation.as_view()),
    path('ttaaiis/<int:elmbypage>/<int:numpage>/', views.TTAAiiList.as_view()),
    path('ttaaiis/<uuid:pk>/', views.TTAAiiDetails.as_view()),
    path('ttaaiis/compilationlist/', views.TTAAiiCompilationList.as_view()),
    path('ttaaiis/config/save/', views.TTAAiiExporterConfig.as_view()),
]