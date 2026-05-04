from django.urls import path
from reception_document import views

urlpatterns = [
    path("receptiondocuments/<int:elmbypage>/<int:numpage>/filtre/", views.ReceptionDocumentFilter.as_view()),
    path("receptiondocuments/<uuid:pk>/affichage/", views.ReceptionDocumentContenu.as_view()),
    path("receptiondocuments/envoi/", views.ReceptionDocumentEnvoi.as_view()),
]