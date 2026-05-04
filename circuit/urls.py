from django.urls import path
from circuit import views


urlpatterns = [
    path('circuits/', views.CircuitList.as_view()),
    path('circuits/transmission/', views.CircuitTransmission.as_view()),
    path('circuits/add/', views.CircuitAdd.as_view()),
    path('circuits/<int:elmbypage>/<int:numpage>/', views.CircuitList.as_view()),
    path('circuits/config/<int:elmbypage>/<int:numpage>/', views.CircuitConfig.as_view()),
    path('circuits/config/save/', views.CircuitConfigSave.as_view()),
    path('circuits/<uuid:pk>/routage/save/', views.CircuitConfigTTAAiiDocument.as_view()),
    path('circuits/<uuid:pk>/', views.CircuitDetail.as_view()),
    path('circuits/collecte/', views.CircuitCollecteEnvoi.as_view()),
    path('circuits/<uuid:pk>/etat_rxtx/',views.CircuitsEtatCopie.as_view()),
    path('circuits/<uuid:pk>/derouter/',views.CircuitsEtatCopie.as_view()),
    path('circuits/tableau_detaille/<int:elmbypage>/<int:numpage>/',views.TableauDetaille.as_view()),
    path('circuits/dashboard/<int:elmbypage>/<int:numpage>/',views.DashboardDetaille.as_view()),
    path('circuits/<uuid:pk>/menu_contextuel/',views.MenuContextuelDetaile.as_view()),
    path('circuits/statistiques/<int:elmbypage>/<int:numpage>/',views.TableauStatistique.as_view()),
    path('circuits/diagramme_statistiques/',views.GetCircuitDiagrammesStatistique.as_view()),
    path('circuits/<uuid:pk>/diagrammes_statistiques/',views.DiagrammesStatistique.as_view()),
    path('circuits/<uuid:pk>/apercu_circuit/',views.ApercuCircuit.as_view()),
    path('circuits/<uuid:pk>/gestion_file_attente/',views.ApercuFileAttente.as_view()),
    path('circuits/<uuid:pk>/gestion_file_attente/purger_selection/',views.PurgerMessageSelection.as_view()),
    path('circuits/<uuid:pk>/gestion_file_attente/modifier_priorite/',views.ModifierPriorite.as_view()),
    path('liens/<uuid:pk>/forcer/',views.ForcerTelechargementHTTP.as_view()),
]