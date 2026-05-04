from django.urls import path
from entete_message import views

urlpatterns = [
    path("entetemessages/<int:elmbypage>/<int:numpage>/filtre/", views.EnteteMessageFiltre.as_view()),
    path("entetemessages/<uuid:pk>/affichage/", views.EnteteMessageContenu.as_view()),
    path("entetemessages/envoi/", views.EnteteMessageEnvoi.as_view()),
    path("entetemessages/observations/", views.EnteteMessageObservation.as_view()),
    path("entetemessages/correction/<int:elmbypage>/<int:numpage>/", views.EnteteMessageCorrectionListe.as_view()),
    path("entetemessages/correction/count/", views.EnteteMessageCorrectionCount.as_view()),
    path("entetemessages/acquitter/", views.EnteteMessagesAcquitte.as_view()),
    path("entetemessages/<uuid:pk>/acquitter/", views.EnteteMessageAcquitte.as_view()),
    path("entetemessages/controle_observation_attendu/affichage/<int:elmbypage>/<int:numpage>/", views.EnteteMessageObservationAttendues.as_view()),
    path("entetemessages/rqm/<int:elmbypage>/<int:numpage>/", views.StatistiquesRQM.as_view()),
    path("controlecatalogue/<int:elmbypage>/<int:numpage>/", views.ControleCatalogue.as_view()),
    path("entetemessages/<uuid:pk>/correction/", views.CorrectionMessage.as_view()),
    path("entetemessages/correction/", views.CorrectionMessages.as_view()),
    path("entetemessages/exporter/", views.EnteteMessageExporter.as_view()),
    #path("entetemessages/temp/", views.EnteteMessageContenuTEMP.as_view()),
    # path("entetemessages/testAPIConversion/<uuid:pk>/", views.TestEnteteMessageConversion.as_view()),
]