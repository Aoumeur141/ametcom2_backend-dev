from django.urls import path
from historique_ametprod import views

urlpatterns = [
    path('historique_ametprod/<int:elmbypage>/<int:numpage>/', views.HistoriqueAmetProdList.as_view()),
    path('historique_ametprod/', views.HistoriqueAmetProdList.as_view()),
]