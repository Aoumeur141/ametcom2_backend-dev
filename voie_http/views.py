from django.db.models import Q
from django.db.models.query import Prefetch
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.parsers import MultiPartParser
from ametcom2_backend.settings import FICHIER_RECPETION
from circuit.models import Circuit
from circuit.serializers import CircuitSetSerializer
from voie_http.models import VoieHTTP
from voie_email.models import VoieEmail
from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer
from utils.traitement_messages import traitement_messages
import threading

def get_client_ip(request):
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0]
    else:
        ip = request.META.get("REMOTE_ADDR")
    return ip

class ReceptionMessage(APIView):
    permission_classes = [AllowAny]
    parser_classes = (MultiPartParser,)

    def put(self, request):
        ip = get_client_ip(request)
        try:
            voie_http = VoieHTTP.objects.filter(Q(hote=ip) | Q(hote_alternatif=ip)).select_related("circuit").prefetch_related(
                                Prefetch(
                                    "circuit__copie_rx",
                                    queryset=Circuit.objects.all().prefetch_related(
                                        Prefetch("voieftp", to_attr="voie_ftp"),
                                        Prefetch("voiehttp", to_attr="voie_http"),
                                        Prefetch("voiesocket", to_attr="voie_socket"),
                                        Prefetch("voieemail", queryset=VoieEmail.objects.all().prefetch_related(
                                            Prefetch("contactemail_set", to_attr="emails")),
                                            to_attr="voie_email"
                                        )
                                    ),
                                )
                            )[0]
        except:
            return Response({"Erreur": "IP inconnue"}, status=status.HTTP_400_BAD_REQUEST)
        circuit = voie_http.circuit
        if circuit.mode_voie == "transmission" or circuit.etat_reception == "desactive":
            return Response({"Erreur": "Impossible de recevoir des données de ce circuit"}, status=status.HTTP_400_BAD_REQUEST)
        circuit.etat_reception = "actif"
        circuit.date_derniere_reception = timezone.now()
        circuit.save(update_fields=["etat_reception", "date_derniere_reception"])
        data_historique_activite_circuit = {
            "circuit":circuit.id,
            "etat_transmission":circuit.etat_transmission,
            "etat_reception": "actif"
        }
        historique_activite_circuit = HistoriqueActiviteCircuitSerializer(data=data_historique_activite_circuit)
        if historique_activite_circuit.is_valid():
            historique_activite_circuit.save()
        else:
            print(historique_activite_circuit.errors, flush=True)
        try:
            fichier = request.FILES["file"]
            message_recu = b""
            with open(FICHIER_RECPETION + fichier.name, "wb") as output_file:
                for chunk in fichier.chunks():
                    output_file.write(chunk)
                    message_recu = message_recu + chunk
            thread_traitement_message = threading.Thread(target=traitement_messages, args=(message_recu, circuit, FICHIER_RECPETION + fichier.name))
            thread_traitement_message.start()
            return Response({"Success": "fichier reçu avec succès"},status=status.HTTP_200_OK)
        except:
            pass
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)