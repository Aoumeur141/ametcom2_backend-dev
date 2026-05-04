from django.core.paginator import Paginator
from django.db.models import Prefetch
from django.db.models import F
from django.db.models import Q
from django.db.models import Count, Sum, Subquery, OuterRef
from django.db.models.functions import TruncHour
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, IsAuthenticated, AllowAny
from ametcom2_backend.permissions import *
from ametcom2_backend.settings import FICHIER_ARCHIVE, MEDIA, MEDIA_LINK
from circuit.models import Circuit
from historique_activite_circuit.models import HistoriqueActiviteCircuit
from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer
from core.models import User
from core.serializers import UserSerializer
from circuit.serializers import *
from ttaaii.models import TTAAii
from message_service.serializers import MessageServiceSerializer
from document.models import Document
from voie_email.serializers import VoieEmailSetSerializer
from voie_email.models import VoieEmail
from voie_ftp.models import VoieFTP
from voie_http.models import VoieHTTP
from voie_socket.models import VoieSocket
from voie_telechargement_mf.models import VoieTelechargementMf
from contact_email.serializers import ContactEmailSerializer
from voie_ftp.serializers import VoieFTPSetSerializer
from voie_http.serializers import VoieHTTPSetSerializer
from voie_socket.serializers import VoieSocketSetSerializer
from voie_telechargement_ftp.models import VoieTelechargementFTP
from voie_telechargement_ftp.serializers import VoieTelechargementFTPSetSerializer
from dossier.serializers import DossierSerializer
from voie_telechargement_http.models import VoieTelechargementHTTP
from voie_telechargement_http.serializers import VoieTelechargementHTTPSetSerializer
from voie_telechargement_mf.serializers import VoieTelechargementMfSetSerializer
from lien.models import Lien
from lien.serializers import LienSerializer
from parametre.models import Parametre
from parametre.serializers import ParametreSerializer
from utils.traitement_messages import traitement_messages#, control_message_before_sending
from utils.controle_duplication import controle_duplication
from utils.alarme import ajout_alarme
from utils.extracteur_message import extraire_par_ttaaii
from utils.envoi_message import message_en_file_attente_avec_priorite
from utils.ttaaii_type import get_type_donnee
from utils.telechargement_http_server import telechargement_http
from entete_message.models import EnteteMessage
from reception_document.models import ReceptionDocument
from transmission_message.models import TransmissionMessage
from transmission_message.serializers import TransmissionMessageCircuitSerializer
from transmission_document.models import TransmissionDocument
from transmission_document.serializers import TransmissionDocumentCircuitSerializer
from statistique_message.models import StatistiqueMessage
from statistique_panne.models import StatistiquePanne
from statistique_panne.serializers import StatistiquePanneGetSerializer
from statistique_horaire.models import StatistiqueHoraire
from statistique_voie.models import StatistiqueVoie
from croniter import croniter
from datetime import datetime, timedelta, timezone as tz
import xml.etree.cElementTree as ET, threading, os, uuid, numpy
from django.db import connection

class CircuitList(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, elmbypage=-1, numpage=-1):
        params=request.query_params
        if "nom" in params:
            circuits = Circuit.objects.filter(nom__icontains=params["nom"]).order_by("numero")
        elif "type" in params and params["type"] == "gts":
            circuits = Circuit.objects.exclude(type_circuit="fichier").order_by("numero")
        elif "type" in params and params["type"] == "fichier":
            circuits = Circuit.objects.exclude(type_circuit="gts").order_by("numero")
        else:
            circuits = Circuit.objects.all().order_by("numero")
        if elmbypage != -1 and numpage != -1:
            try:
                paginator = Paginator(circuits, elmbypage)
                page = paginator.page(numpage)
            except:
                return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
            circuit_serializer = CircuitSetSerializer(page, many=True)
        else:
            circuit_serializer = CircuitSetSerializer(circuits, many=True)
        return Response(circuit_serializer.data, status=status.HTTP_200_OK)

class CircuitTransmission(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        circuits = Circuit.objects.exclude(Q(type_voie="collecte") | Q(type_voie="telechargement_http") | Q(type_voie="telechargement_ftp") | Q(type_voie="telechargement_mf"))
        circuit_serializer = CircuitIdAndNomGetSerializer(circuits, many=True)
        return Response(circuit_serializer.data, status=status.HTTP_200_OK)

class CircuitAdd(APIView):
    permission_classes = [ConfigPermission]
    def post(self, request, elmbypage=-1, numpage=-1):
        data = request.data
        if "circuit" in data and "voie" in data:
            circuit_data = data["circuit"]
            try:
                dernier_circuit = Circuit.objects.all().order_by("-numero")[0]
                circuit_data["numero"] = dernier_circuit.numero + 1
            except:
                circuit_data["numero"] = 1
            circuit_data["etat_transmission"] = "desactive"
            circuit_data["etat_reception"] = "desactive"
            circuit_serializer = CircuitSetSerializer(data=circuit_data)
            if circuit_serializer.is_valid():
                circuit_serializer.save()
                voie_data = data["voie"]
                voie_data["circuit"] = circuit_serializer.data["id"]
                if circuit_serializer.data["type_voie"] == "ftp":
                    if voie_data['hote_alternatif'] == '':
                        voie_data['hote_alternatif'] = None
                    voie_serializer = VoieFTPSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "http":
                    voie_serializer = VoieHTTPSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "email":
                    voie_serializer = VoieEmailSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "socket":
                    if voie_data['hote_alternatif'] == '':
                        voie_data['hote_alternatif'] = None
                    voie_serializer = VoieSocketSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "telechargement_ftp":
                    try:
                        voie_data["next_iter"] = croniter(voie_data["expression_cron"], timezone.now()).get_next(datetime)
                    except Exception:
                        Circuit.objects.get(id=circuit_serializer.data["id"]).delete()
                        return Response({"erreur": "expression cron invalide"}, status=status.HTTP_400_BAD_REQUEST)
                    voie_serializer = VoieTelechargementFTPSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "telechargement_http":
                    voie_serializer = VoieTelechargementHTTPSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "collecte":
                    try:
                        user = User.objects.get(id=voie_data["user"])
                    except User.DoesNotExist:
                        Circuit.objects.get(id=circuit_serializer.data["id"]).delete()
                        return Response({"Erreur": "utilisateur introuvable"}, status=status.HTTP_404_NOT_FOUND)
                    if user.circuit:
                        Circuit.objects.get(id=circuit_serializer.data["id"]).delete()
                        return Response({"Erreur": "l'utilisateur possède déjà un ciruit de type collecte"}, status=status.HTTP_400_BAD_REQUEST)
                    user_serialiser = UserSerializer(user, data={
                        "is_collecte": True,
                        "circuit": circuit_serializer.data["id"]
                    }, partial=True)
                    if user_serialiser.is_valid():
                        user_serialiser.save()
                    else:
                        Circuit.objects.get(id=circuit_serializer.data["id"]).delete()
                        return Response(user_serialiser.errors, status=status.HTTP_200_OK)
                    return Response(circuit_serializer.data, status=status.HTTP_201_CREATED)
                elif circuit_serializer.data["type_voie"] == "telechargement_mf":
                    reseaux = ["00", "06", "12", "18"]
                    for reseau in reseaux:
                        if "reseau" + reseau in voie_data and voie_data["reseau"+reseau]:
                            voie_data["prochain_reseau_arpege01"] = timezone.now().replace(hour=int(reseau), minute=0, second=0, microsecond=0, tzinfo=tz.utc)
                            voie_data["prochain_reseau_mfwam01"] = voie_data["prochain_reseau_arpege01"]
                    voie_serializer = VoieTelechargementMfSetSerializer(data=voie_data)
                else:
                    Circuit.objects.get(id=circuit_serializer.data["id"]).delete()
                    return Response({"erreur": "Type de voie inconnu"}, status=status.HTTP_400_BAD_REQUEST)
                if voie_serializer.is_valid():
                    voie_serializer.save()
                    if "emails" in voie_data:
                        for email in voie_data["emails"]:
                            contact_email_data = {
                                "email": email,
                                "voie_email": voie_serializer.data["id"]
                            }
                            contact_email_serializer = ContactEmailSerializer(data=contact_email_data)
                            if contact_email_serializer.is_valid():
                                contact_email_serializer.save()
                            else:
                                print(contact_email_serializer.errors, flush=True)
                    if "liens" in voie_data:
                        for lien in voie_data["liens"]:
                            lien_data = {
                                "expression_cron": lien["expression_cron"],
                                "next_iter": croniter(lien["expression_cron"], timezone.now()).get_next(datetime),
                                "voie_telechargement_http": voie_serializer.data["id"]
                            }
                            lien_serialzier = LienSerializer(data=lien_data)
                            if lien_serialzier.is_valid():
                                lien_serialzier.save()
                                for param in lien["parametres"]:
                                    if "cle" in param and "valeur" in param and "type_parametre" in param:
                                        parametre_data = {
                                            "cle": param["cle"],
                                            "valeur": param["valeur"],
                                            "type_parametre": param["type_parametre"],
                                            "ordre": param["ordre"],
                                            "lien": lien_serialzier.data["id"],
                                        }
                                        parametre_serialzier = ParametreSerializer(data=parametre_data)
                                        if parametre_serialzier.is_valid():
                                            parametre_serialzier.save()
                                        else:
                                            print(parametre_serialzier.errors, flush=True)
                            else:
                                print(lien_serialzier.errors, flush=True)
                    if "dossiers" in voie_data:
                        for dossier in voie_data["dossiers"]:
                            dossier_data = {
                                "chemin": dossier,
                                "date_modification_plus_recente": timezone.now().replace(microsecond=0),
                                "voie_telechargement_ftp": voie_serializer.data["id"],
                            }
                            dossier_serializer = DossierSerializer(data=dossier_data)
                            if dossier_serializer.is_valid():
                                dossier_serializer.save()
                            else:
                                print(dossier_serializer.errors, flush=True)
                    ajout_alarme(request, "ajout cicuit : " + circuit_serializer.data["nom"], "action")
                else:
                    print(voie_serializer.errors, flush=True)
                    Circuit.objects.get(id=circuit_serializer.data["id"]).delete()
                    return Response(voie_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                return Response(circuit_serializer.data, status=status.HTTP_201_CREATED)
            else:
                print(circuit_serializer.errors, flush=True)
                return Response(circuit_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class CircuitConfig(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, elmbypage=10, numpage=1):
        circuits = Circuit.objects.all().order_by("nom")
        try:
            paginator = Paginator(circuits, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        circuit_serializer = CircuitSetSerializer(page, many=True)
        return Response({'elements':circuit_serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                         'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)

class CircuitConfigSave(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request):
        circuits = Circuit.objects.all().prefetch_related(
            Prefetch("voieftp", to_attr="voie_ftp"),
            Prefetch("voiesocket", to_attr="voie_socket"),
            Prefetch("voiehttp", to_attr="voie_http"),
            Prefetch(
                "voietelechargementftp",
                queryset=VoieTelechargementFTP.objects.all().prefetch_related(
                    Prefetch("dossier_set",to_attr="dossiers")
                ), 
                to_attr="voie_telechargement_ftp"
            ),
            Prefetch(
                "voietelechargementhttp",
                queryset=VoieTelechargementHTTP.objects.all().prefetch_related(
                    Prefetch(
                        "lien_set",
                        queryset=Lien.objects.all().prefetch_related(Prefetch("parametre_set", to_attr="parametres")),
                        to_attr="liens"
                    )
                ),
            to_attr="voie_telechargement_http"),
            Prefetch(
                "voieemail",
                queryset=VoieEmail.objects.all().prefetch_related(Prefetch("contactemail_set",to_attr="emails")),
                to_attr="voie_email"),
            Prefetch("user", to_attr="voie_collecte"),
            "routage",
            "documents"
        )
        root = ET.Element("circuits")
        for circuit_objet in circuits:
            circuit = ET.SubElement(root, "circuit")
            ET.SubElement(circuit, "numero").text = str(circuit_objet.numero)
            ET.SubElement(circuit, "nom").text = circuit_objet.nom
            ET.SubElement(circuit, "type_circuit").text = circuit_objet.type_circuit
            ET.SubElement(circuit, "description").text = circuit_objet.description
            ET.SubElement(circuit, "indicateur_gts").text = circuit_objet.indicateur_gts
            ET.SubElement(circuit, "verifier_longueur_message").text = str(circuit_objet.verifier_longueur_message)
            ET.SubElement(circuit, "reponse_sans_enveloppe").text = str(circuit_objet.reponse_sans_enveloppe)
            ET.SubElement(circuit, "type_voie").text = circuit_objet.type_voie
            ET.SubElement(circuit, "mode_voie").text = circuit_objet.mode_voie
            ET.SubElement(circuit, "taille_csn").text = str(circuit_objet.taille_csn)
            ET.SubElement(circuit, "alarme_apres_silence").text = str(circuit_objet.alarme_apres_silence)
            ttaaii_temp = ''
            ttaaiis = circuit_objet.routage.all()
            for i, routage_ttaai in enumerate(ttaaiis):
                if i == len(ttaaiis) - 1:
                    ttaaii_temp = ttaaii_temp + routage_ttaai.ttaaii + " " + routage_ttaai.cccc
                else:
                    ttaaii_temp = ttaaii_temp + routage_ttaai.ttaaii + " " + routage_ttaai.cccc + ", "
            ET.SubElement(circuit, "routage").text = ttaaii_temp
            if circuit_objet.date_derniere_transmission:
                ET.SubElement(circuit, "date_derniere_transmission").text = circuit_objet.date_derniere_transmission.strftime("%Y-%m-%dT%H:%M:%S.%f %z")
            if circuit_objet.date_derniere_reception:
                ET.SubElement(circuit, "date_derniere_reception").text = circuit_objet.date_derniere_reception.strftime("%Y-%m-%dT%H:%M:%S.%f %z")
            ET.SubElement(circuit, "etat_transmission").text = circuit_objet.etat_transmission
            ET.SubElement(circuit, "etat_reception").text = circuit_objet.etat_reception
            ET.SubElement(circuit, "taille_file_attente").text = str(circuit_objet.taille_file_attente)
            ET.SubElement(circuit, "created_at").text = circuit_objet.created_at.strftime("%Y-%m-%dT%H:%M:%S.%f %z")
            if circuit_objet.type_voie == "ftp":
                voie_ftp = ET.SubElement(circuit, "voie_ftp")
                ET.SubElement(voie_ftp, "hote").text = circuit_objet.voie_ftp.hote
                ET.SubElement(voie_ftp, "port").text = str(circuit_objet.voie_ftp.port)
                if circuit_objet.voie_ftp.hote_alternatif:
                    ET.SubElement(voie_ftp, "hote_alternatif").text = circuit_objet.voie_ftp.hote_alternatif
                if circuit_objet.voie_ftp.port_alternatif:
                    ET.SubElement(voie_ftp, "port_alternatif").text = str(circuit_objet.voie_ftp.port_alternatif)
                ET.SubElement(voie_ftp, "mode_passif").text = str(circuit_objet.voie_ftp.mode_passif)
                ET.SubElement(voie_ftp, "taille_max_fichier").text = str(circuit_objet.voie_ftp.taille_max_fichier)
                ET.SubElement(voie_ftp, "nombre_messages_max").text = str(circuit_objet.voie_ftp.nombre_messages_max)
                ET.SubElement(voie_ftp, "login").text = circuit_objet.voie_ftp.login
                ET.SubElement(voie_ftp, "password").text = circuit_objet.voie_ftp.password
                ET.SubElement(voie_ftp, "modele_nom_fichier").text = circuit_objet.voie_ftp.modele_nom_fichier
                ET.SubElement(voie_ftp, "compression_gzip").text = str(circuit_objet.voie_ftp.compression_gzip)
            elif circuit_objet.type_voie == "http":
                voie_http = ET.SubElement(circuit, "voie_http")
                ET.SubElement(voie_http, "hote").text = circuit_objet.voie_http.hote
                ET.SubElement(voie_http, "port").text = str(circuit_objet.voie_http.port)
                if circuit_objet.voie_http.hote_alternatif:
                    ET.SubElement(voie_http, "hote_alternatif").text = circuit_objet.voie_http.hote_alternatif
                if circuit_objet.voie_http.port_alternatif:
                    ET.SubElement(voie_http, "port_alternatif").text = str(circuit_objet.voie_http.port_alternatif)
                ET.SubElement(voie_http, "api").text = circuit_objet.voie_http.api
            elif circuit_objet.type_voie == "email":
                voie_email = ET.SubElement(circuit, "voie_email")
                ET.SubElement(voie_email, "objet").text = circuit_objet.voie_email.objet
                ET.SubElement(voie_email, "corps").text = circuit_objet.voie_email.corps
                
            elif circuit_objet.type_voie == "socket":
                voie_socket = ET.SubElement(circuit, "voie_socket")
                ET.SubElement(voie_socket, "hote").text = circuit_objet.voie_socket.hote
                ET.SubElement(voie_socket, "port").text = str(circuit_objet.voie_socket.port)
                if circuit_objet.voie_socket.hote_alternatif:
                    ET.SubElement(voie_socket, "hote_alternatif").text = circuit_objet.voie_socket.hote_alternatif
                if circuit_objet.voie_socket.port_alternatif:
                    ET.SubElement(voie_socket, "port_alternatif").text = str(circuit_objet.voie_socket.port_alternatif)
            elif circuit_objet.type_voie == "collecte":
                if circuit_objet.voie_collecte:
                    voie_collect = ET.SubElement(circuit, "voie_collecte")
                    ET.SubElement(voie_collect, "email").text = circuit_objet.voie_collecte.email
            elif circuit_objet.type_voie == "telechargement_http":
                voie_telechargement_http = ET.SubElement(circuit, "voie_telechargement_http")
            
            elif circuit_objet.type_voie == "telechargement_ftp":
                voie_telechargement_ftp = ET.SubElement(circuit, "voie_telechargement_ftp")
                ET.SubElement(voie_telechargement_ftp, "hote").text = circuit_objet.voie_telechargement_ftp.hote
                ET.SubElement(voie_telechargement_ftp, "port").text = str(circuit_objet.voie_telechargement_ftp.port)
                if circuit_objet.voie_telechargement_ftp.hote_alternatif:
                    ET.SubElement(voie_telechargement_ftp, "hote_alternatif").text = circuit_objet.voie_telechargement_ftp.hote_alternatif
                if circuit_objet.voie_telechargement_ftp.port_alternatif:
                    ET.SubElement(voie_telechargement_ftp, "port_alternatif").text = str(circuit_objet.voie_telechargement_ftp.port_alternatif)
                ET.SubElement(voie_telechargement_ftp, "expression_cron").text = circuit_objet.voie_telechargement_ftp.expression_cron
                ET.SubElement(voie_telechargement_ftp, "next_iter").text = circuit_objet.voie_telechargement_ftp.next_iter.strftime("%Y-%m-%dT%H:%M:%S.%f")
                ET.SubElement(voie_telechargement_ftp, "login").text = circuit_objet.voie_telechargement_ftp.login
                ET.SubElement(voie_telechargement_ftp, "password").text = circuit_objet.voie_telechargement_ftp.password
        if not os.path.exists(MEDIA):
            os.mkdir(MEDIA)
        output_file = ET.ElementTree(root)
        file_name = MEDIA + "configuration_circuit_" + datetime.now().strftime("%Y-%m-%dT%H.%M.%S.%f") + ".xml"
        output_file.write(file_name, xml_declaration=True, method="xml", encoding='utf-8')
        return Response({"link":MEDIA_LINK + file_name}, status=status.HTTP_200_OK)

class CircuitConfigTTAAiiDocument(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, pk):
        try:
            circuit = Circuit.objects.prefetch_related("routage","documents").get(id=pk)
        except Circuit.DoesNotExist:
            return Response({"erreur": "circuit introuvable"}, status=status.HTTP_404_NOT_FOUND)
        root = ET.Element("circuit")
        ET.SubElement(root, "numero").text = str(circuit.numero)
        ET.SubElement(root, "nom").text = circuit.nom
        ET.SubElement(root, "type_circuit").text = circuit.type_circuit
        ET.SubElement(root, "description").text = circuit.description
        ET.SubElement(root, "indicateur_gts").text = circuit.indicateur_gts
        ET.SubElement(root, "verifier_longueur_message").text = str(circuit.verifier_longueur_message)
        ET.SubElement(root, "reponse_sans_enveloppe").text = str(circuit.reponse_sans_enveloppe)
        ET.SubElement(root, "type_voie").text = circuit.type_voie
        ET.SubElement(root, "mode_voie").text = circuit.mode_voie
        ET.SubElement(root, "taille_csn").text = str(circuit.taille_csn)
        ET.SubElement(root, "alarme_apres_silence").text = str(circuit.alarme_apres_silence)
        routage = ET.SubElement(root, "routage")
        for routage_ttaai in circuit.routage.all():
            ET.SubElement(routage, "ttaaii").text = routage_ttaai.ttaaii + " " + routage_ttaai.cccc
        documents = ET.SubElement(root, "documents")
        for document_nom in circuit.documents.all():
            ET.SubElement(documents, "document").text = document_nom.nom
        if not os.path.exists(MEDIA):
            os.mkdir(MEDIA)
        output_file = ET.ElementTree(root)
        file_name = MEDIA + "routage_circuit_" + datetime.now().strftime("%Y-%m-%dT%H.%M.%S.%f") + ".xml"
        output_file.write(file_name, xml_declaration=True, method="xml", encoding='utf-8')
        return Response({"link":MEDIA_LINK + file_name}, status=status.HTTP_200_OK)

class CircuitDetail(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, pk):
        try:
            circuit = Circuit.objects.prefetch_related(
                Prefetch("voieftp", to_attr="voie_ftp"),
                Prefetch("voiesocket", to_attr="voie_socket"),
                Prefetch("voiehttp", to_attr="voie_http"),
                Prefetch("voietelechargementmf", to_attr="voie_telechargement_mf"),
                Prefetch(
                    "voietelechargementftp",
                    queryset=VoieTelechargementFTP.objects.all().prefetch_related(
                        Prefetch("dossier_set",to_attr="dossiers")
                    ), 
                    to_attr="voie_telechargement_ftp"
                ),
                Prefetch(
                    "voietelechargementhttp",
                    queryset=VoieTelechargementHTTP.objects.all().prefetch_related(
                        Prefetch(
                            "lien_set",
                            queryset=Lien.objects.all().prefetch_related(Prefetch("parametre_set", to_attr="parametres")),
                            to_attr="liens"
                        )
                    ),
                to_attr="voie_telechargement_http"),
                Prefetch(
                    "voieemail",
                    queryset=VoieEmail.objects.all().prefetch_related(Prefetch("contactemail_set",to_attr="emails")),
                    to_attr="voie_email"),
                Prefetch("user", to_attr="voie_collecte"),
                "routage"
            ).get(id=pk)
        except Circuit.DoesNotExist:
            return Response({"erreur": "circuit introuvable"}, status=status.HTTP_404_NOT_FOUND)
        routage = [ttaaii.id for ttaaii in circuit.routage.all()]
        routage_documents = [document.id for document in circuit.documents.all()]
        autre_ttaaii = TTAAii.objects.all().exclude(id__in=routage)
        autre_documents = Document.objects.all().exclude(id__in=routage_documents)
        circuit.non_route = autre_ttaaii
        circuit.documents_non_route = autre_documents
        circuit_serializer = CircuitGetSerializer(circuit)
        if circuit_serializer.data["voie_email"]:
            circuit_serializer.data["voie_email"]["emails"] = [
                email["email"] for email in circuit_serializer.data["voie_email"]["emails"]
            ]
        if circuit_serializer.data["voie_telechargement_ftp"]:
            circuit_serializer.data["voie_telechargement_ftp"]["dossiers"] = [
                dossier["chemin"] for dossier in circuit_serializer.data["voie_telechargement_ftp"]["dossiers"]
            ]
        if circuit_serializer.data["voie_collecte"]:
            circuit_serializer.data["voie_collecte"] = {
                "id": circuit_serializer.data["voie_collecte"]["id"],
                "email": circuit_serializer.data["voie_collecte"]["email"]
            }
        return Response(circuit_serializer.data, status=status.HTTP_200_OK)

    def post(self, request, pk):
        data = request.data
        if "routage" in data:
            try:
                circuit = Circuit.objects.get(id=pk)
            except Circuit.DoesNotExist:
                return Response({"erreur": "circuit introuvable"}, status=status.HTTP_404_NOT_FOUND)
            data_routage = {"routage": data["routage"]}
            circuit_serializer = CircuitSetSerializer(circuit, data=data_routage, partial=True)
            if circuit_serializer.is_valid():
                circuit_serializer.save()
                return Response(circuit_serializer.data, status=status.HTTP_200_OK)
            else:
                Response(circuit_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, pk):
        data = request.data
        if "circuit" in data and "voie" in data:
            try:
                circuit = Circuit.objects.get(id=pk)
            except Circuit.DoesNotExist:
                return Response({"erreur": "Circuit introuvable"}, status=status.HTTP_404_NOT_FOUND)
            circuit_data = data["circuit"]
            if circuit_data["mode_voie"] == "reception":
                circuit_data["circuit_deroutement"] = None
                circuit_data["etat_transmission"] = "desactive"
            elif circuit_data["mode_voie"] == "transmission":
                circuit_data["etat_reception"] = "desactive"
            circuit_serializer = CircuitSetSerializer(circuit, data=circuit_data, partial=True)
            if circuit_serializer.is_valid():
                circuit_serializer.save()
                try:
                    VoieEmail.objects.get(circuit=circuit_serializer.data["id"]).delete()
                except:
                    pass
                try:
                    VoieFTP.objects.get(circuit=circuit_serializer.data["id"]).delete()
                except:
                    pass
                try:
                    VoieHTTP.objects.get(circuit=circuit_serializer.data["id"]).delete()
                except:
                    pass
                try:
                    VoieSocket.objects.get(circuit=circuit_serializer.data["id"]).delete()
                except:
                    pass
                try:
                    VoieTelechargementFTP.objects.get(circuit=circuit_serializer.data["id"]).delete()
                except:
                    pass
                try:
                    VoieTelechargementHTTP.objects.get(circuit=circuit_serializer.data["id"]).delete()
                except:
                    pass
                try:
                    VoieTelechargementMf.objects.get(circuit=circuit_serializer.data["id"]).delete()
                except:
                    pass
                User.objects.filter(circuit=circuit_serializer.data["id"]).update(circuit=None, is_collecte=False)
                voie_data = data["voie"]
                voie_data["circuit"] = circuit_serializer.data["id"]
                if circuit_serializer.data["type_voie"] == "ftp":
                    if voie_data['hote_alternatif'] == '':
                        voie_data['hote_alternatif'] = None
                    voie_serializer = VoieFTPSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "http":
                    voie_serializer = VoieHTTPSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "email":
                    voie_serializer = VoieEmailSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "socket":
                    if voie_data['hote_alternatif'] == '':
                        voie_data['hote_alternatif'] = None
                    voie_serializer = VoieSocketSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "telechargement_ftp":
                    try:
                        voie_data["next_iter"] = croniter(voie_data["expression_cron"], timezone.now()).get_next(datetime)
                    except Exception:
                        Circuit.objects.get(id=circuit_serializer.data["id"]).delete()
                        return Response({"erreur": "expression cron invalide"}, status=status.HTTP_400_BAD_REQUEST)
                    voie_serializer = VoieTelechargementFTPSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "telechargement_http":
                    voie_serializer = VoieTelechargementHTTPSetSerializer(data=voie_data)
                elif circuit_serializer.data["type_voie"] == "collecte":
                    try:
                        user = User.objects.get(id=voie_data["user"])
                    except User.DoesNotExist:
                        Circuit.objects.get(id=circuit_serializer.data["id"]).delete()
                        return Response({"Erreur": "utilisateur introuvable"}, status=status.HTTP_404_NOT_FOUND)
                    if user.circuit:
                        Circuit.objects.get(id=circuit_serializer.data["id"]).delete()
                        return Response({"Erreur": "l'utilisateur possède déjà un ciruit de type collecte"}, status=status.HTTP_400_BAD_REQUEST)
                    user_serialiser = UserSerializer(user, data={
                        "is_collecte": True,
                        "circuit": circuit_serializer.data["id"]
                    }, partial=True)
                    if user_serialiser.is_valid():
                        user_serialiser.save()
                    else:
                        Circuit.objects.get(id=circuit_serializer.data["id"]).delete()
                        return Response(user_serialiser.errors, status=status.HTTP_200_OK)
                    return Response(circuit_serializer.data, status=status.HTTP_201_CREATED)
                elif circuit_serializer.data["type_voie"] == "telechargement_mf":
                    reseaux = ["00", "06", "12", "18"]
                    for reseau in reseaux:
                        if "reseau" + reseau in voie_data and voie_data["reseau"+reseau]:
                            voie_data["prochain_reseau_arpege01"] = timezone.now().replace(hour=int(reseau), minute=0, second=0, microsecond=0, tzinfo=tz.utc)
                            voie_data["prochain_reseau_mfwam01"] = voie_data["prochain_reseau_arpege01"]
                    voie_serializer = VoieTelechargementMfSetSerializer(data=voie_data)
                else:
                    return Response({"erreur": "Type de voie inconnu"}, status=status.HTTP_400_BAD_REQUEST)
                if voie_serializer.is_valid():
                    voie_serializer.save()
                    if "emails" in voie_data:
                        for email in voie_data["emails"]:
                            contact_email_data = {
                                "email": email,
                                "voie_email": voie_serializer.data["id"]
                            }
                            contact_email_serializer = ContactEmailSerializer(data=contact_email_data)
                            if contact_email_serializer.is_valid():
                                contact_email_serializer.save()
                            else:
                                print(contact_email_serializer.errors, flush=True)
                    if "liens" in voie_data:
                        for lien in voie_data["liens"]:
                            lien_data = {
                                "expression_cron": lien["expression_cron"],
                                "next_iter": croniter(lien["expression_cron"], timezone.now()).get_next(datetime),
                                "voie_telechargement_http": voie_serializer.data["id"]
                            }
                            lien_serializer = LienSerializer(data=lien_data)
                            if lien_serializer.is_valid():
                                lien_serializer.save()
                                for param in lien["parametres"]:
                                    if "cle" in param and "valeur" in param and "type_parametre" in param and "ordre" in param:
                                        parametre_data = {
                                            "cle": param["cle"],
                                            "valeur": param["valeur"],
                                            "type_parametre": param["type_parametre"],
                                            "ordre": param["ordre"],
                                            "lien": lien_serializer.data["id"],
                                        }
                                        parametre_serializer = ParametreSerializer(data=parametre_data)
                                        if parametre_serializer.is_valid():
                                            parametre_serializer.save()
                                        else:
                                            print(parametre_serializer.errors, flush=True)
                    if "dossiers" in voie_data:
                        for dossier in voie_data["dossiers"]:
                            dossier_data = {
                                "chemin": dossier,
                                "date_modification_plus_recente": timezone.now().replace(microsecond=0),
                                "voie_telechargement_ftp": voie_serializer.data["id"],
                            }
                            dossier_serializer = DossierSerializer(data=dossier_data)
                            if dossier_serializer.is_valid():
                                dossier_serializer.save()
                            else:
                                print(dossier_serializer.errors, flush=True)
                    ajout_alarme(request, "modification du circuit "+ circuit.nom, "action")
                else:
                    print(voie_serializer.errors, flush=True)
                    return Response(voie_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                return Response(circuit_serializer.data, status=status.HTTP_200_OK)
            else:
                print(circuit_serializer.errors, flush=True)
                return Response(circuit_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)
    def delete(self, request, pk):
        Circuit.objects.filter(circuit_deroutement=pk).update(circuit_deroutement=None, etat_transmission="desactive")
        try:
            circuit = Circuit.objects.prefetch_related(Prefetch("user", to_attr="voie_collecte")).get(id=pk)
        except Circuit.DoesNotExist:
            return Response({"erreur": "element introuvable"}, status=status.HTTP_404_NOT_FOUND)
        if circuit.voie_collecte:
            user_serializer = UserSerializer(
                circuit.voie_collecte,
                data={
                    "is_collecte": False,
                    "circuit": None
                },
                partial=True)
            if user_serializer.is_valid():
                user_serializer.save()
            else:
                print(user_serializer.errors, flush=True)
        ajout_alarme(request, "suppression du circuit "+ circuit.nom, "action")
        circuit.delete()
        return Response({"reponse": "Element supprimer avec succès"}, status=status.HTTP_204_NO_CONTENT)

class CircuitCollecteEnvoi(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request):
        data = request.data
        if "message" in data and "circuits" in data and "priorite" in data:
            data["message"] = data["message"].upper()
            try:
                user = User.objects.select_related("circuit").prefetch_related(
                    "circuit__copie_rx",
                    "circuit__copie_tx"
                ).get(email=request.user)
            except Exception:
                return Response({"erreur": "utilisateur introuvable"}, status=status.HTTP_404_NOT_FOUND)
            circuit = user.circuit
            if circuit:
                if circuit.etat_reception == "desactive":
                    return Response({"erreur": "la reception au niveau du circuit est désactivé"}, status=status.HTTP_400_BAD_REQUEST)
                messages = extraire_par_ttaaii(data["message"], circuit)
                if len(messages) == 0:
                    return Response({"erreur": "aucun message trouvé"}, status=status.HTTP_404_NOT_FOUND)
                # erreurs = control_message_before_sending(data["message"])
                # if len(erreurs) > 0:
                #     return Response({"reponse": erreurs}, status=status.HTTP_200_OK)
                circuit_data = {
                    "etat_reception" : "actif",
                    "date_derniere_reception": timezone.now()
                }
                circuit_serializer = CircuitSetSerializer(circuit, data=circuit_data, partial=True)
                if circuit_serializer.is_valid():
                    circuit_serializer.save()
                else:
                    print(circuit_serializer.errors, flush=True)
                historique_activite_data = {
                    "circuit": circuit.id,
                    "etat_transmission":circuit.etat_transmission,
                    "etat_reception": "actif"
                }
                historique_activite_serializer = HistoriqueActiviteCircuitSerializer(data=historique_activite_data)
                if historique_activite_serializer.is_valid():
                    historique_activite_serializer.save()
                else:
                    print(historique_activite_serializer.errors, flush=True)
                if len(data["circuits"]) == 0:
                    messages_brutes_avec_csn = ""
                    for message in messages:
                        message_temp =  "" + "\r" + "\r" + "\n" + message["csn"] + "\r" + "\r" + "\n" + message["contenu"] + "\r" + "\r" + "\n" + ""
                        messages_brutes_avec_csn = messages_brutes_avec_csn + (str(len(message_temp)).zfill(8) + "00") + message_temp
                    thread_traitement_message = threading.Thread(target=traitement_messages, args=(messages_brutes_avec_csn.encode("utf-8"), circuit))
                    thread_traitement_message.start()
                else:
                    circuits = Circuit.objects.filter(id__in=data["circuits"])
                    liste_ttaaii_duplication = TTAAii.objects.exclude(controle_duplication="aucun")
                    for message in messages:
                        message["taille"] = len(message["contenu"])
                        message["valide"] = True
                        message["type_message"] = get_type_donnee(message["entete"][0:2])
                        message["duplique"] = controle_duplication(message, liste_ttaaii_duplication)
                        if message['binaire']:
                            repertoire = datetime.now().strftime("%Y_%m_%d")+"/"
                            if not os.path.exists(FICHIER_ARCHIVE):
                                os.mkdir(FICHIER_ARCHIVE)
                            if not os.path.exists(FICHIER_ARCHIVE + repertoire):
                                os.mkdir(FICHIER_ARCHIVE + repertoire)
                            nom_fichier = repertoire + message["entete"].replace(" ", "_") + "_" + str(uuid.uuid4())
                            with open(FICHIER_ARCHIVE + nom_fichier, "wb") as output_file:
                                output_file.write(message['contenu'])
                            message["chemin_fichier"] = nom_fichier
                            message.pop("contenu", None)
                        entete_message_serializer = EnteteMessageSetSerializer(data=message)
                        if entete_message_serializer.is_valid():
                            entete_message_serializer.save()
                            try:
                                TTAAii.objects.get(ttaaii=message["entete"][0:6],cccc=message["entete"][7:11], message_service=True)
                                message_service_serializer = MessageServiceSerializer(data={"message": message["id"]})
                                if message_service_serializer.is_valid():
                                    message_service_serializer.save()
                            except:
                                pass
                        else:
                            print(entete_message_serializer.errors, flush=True)
                            return Response(entete_message_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                        for circuit in circuits:
                            message_en_file_attente_avec_priorite(entete_message_serializer.data, circuit, data["priorite"])
                circuit_data = {"etat_reception": "on"}
                circuit_serializer = CircuitSetSerializer(circuit, data=circuit_data, partial=True)
                if circuit_serializer.is_valid():
                    circuit_serializer.save()
                else:
                    print(circuit_serializer.errors, flush=True)
                historique_activite_data["etat_reception"] = "on"
                historique_activite_serializer = HistoriqueActiviteCircuitSerializer(data=historique_activite_data)
                if historique_activite_serializer.is_valid():
                    historique_activite_serializer.save()
                else:
                    print(historique_activite_serializer.errors, flush=True)
                return Response({"reponse":{"message": "message envoyé avec succèss" , "erreur": "", "position": -2}}, status=status.HTTP_200_OK)
            else:
                return Response({"erreur": "l'utilisateur ne possède pas de circuit pour la collecte des messages"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class TableauDetaille(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request,elmbypage,numpage,format=None):
        data_to_return = []
        params = request.query_params
        kwargs = {}
        if "nom" in params:
            kwargs["nom__icontains"] = params["nom"]
        if "mode_voie" in params:
            kwargs["mode_voie"] = params["mode_voie"]
        if "type_voie" in params:
            kwargs["type_voie"] = params["type_voie"]
        if "etat_reception" in params:
            kwargs["etat_reception"] = params["etat_reception"]
        if "etat_transmission" in params:
            kwargs["etat_transmission"] = params["etat_transmission"]
        circuits = Circuit.objects.filter(**kwargs).order_by("nom")
        try:
            paginator = Paginator(circuits, elmbypage)
            page = paginator.page(numpage)
        except Exception:
            return Response({'response': 'aucun élément trouvé'}, status=status.HTTP_204_NO_CONTENT)
        circuit_ids = page.object_list.values_list("id")
        circuits_object = {
            circuit.nom: {
                "id": circuit.id,
                "type_circuit": circuit.type_circuit,
                "mode_voie": circuit.mode_voie,
                "etat_reception": circuit.etat_reception,
                "etat_transmission": circuit.etat_transmission,
                "date_derniere_reception": circuit.date_derniere_reception,
                "date_derniere_transmission": circuit.date_derniere_transmission,
                "csn_tranmission": "",
                "csn_reception": "",
                "messages_file": {
                    "priorite_1":0,
                    "priorite_2":0,
                    "priorite_3":0,
                    "priorite_4":0,
                }
            } for circuit in page.object_list
        }
        if "first_call" in params and params["first_call"] == 'true':
            for circuit in circuits_object:
                try:
                    date_derniere_reception = circuits_object[circuit]["date_derniere_reception"].strftime("%Y-%m-%d %H:%M:%S")
                except:
                    date_derniere_reception = ""
                try:
                    date_derniere_transmission = circuits_object[circuit]["date_derniere_transmission"].strftime("%Y-%m-%d %H:%M:%S")
                except:
                    date_derniere_transmission = ""
                data_to_return.append({
                "id": circuits_object[circuit]["id"],
                "nom": circuit,
                "type_circuit": circuits_object[circuit]["type_circuit"],
                "mode_voie": circuits_object[circuit]["mode_voie"],
                "reception": {'etat': circuits_object[circuit]["etat_reception"], 'date_derniere_reception': date_derniere_reception, 'csn': ""},
                "transmission": {'etat': circuits_object[circuit]["etat_transmission"], 'date_derniere_transmission': date_derniere_transmission, 'csn': ""},
                "messages_file": circuits_object[circuit]["messages_file"]
            })
            return Response( {'elements':data_to_return,'nb_elements':paginator.count,'num_pages':paginator.num_pages,'elmbypage':elmbypage}, status=status.HTTP_200_OK)
        circuits_count = Circuit.objects.filter(id__in=circuit_ids).annotate(
            priorite_count = Count(
                "transmissionmessage__priorite",
                filter=Q(
                    transmissionmessage__etat_transmission="en_file_attente"
                )
            )
        ).values(
            "nom",
            "transmissionmessage__priorite",
            "priorite_count"
        ).order_by("nom")
        for circuit in circuits_count:
            if circuit["transmissionmessage__priorite"]:
                circuits_object[circuit["nom"]]["messages_file"]["priorite_"+str(circuit["transmissionmessage__priorite"])] = circuit["priorite_count"]
        for circuit in circuits_object.keys():
            try:
                date_derniere_reception = circuits_object[circuit]["date_derniere_reception"].strftime("%Y-%m-%d %H:%M:%S")
            except:
                date_derniere_reception = ""
            try:
                date_derniere_transmission = circuits_object[circuit]["date_derniere_transmission"].strftime("%Y-%m-%d %H:%M:%S")
            except:
                date_derniere_transmission = ""
            try:
                transmission_message = TransmissionMessage.objects.filter(circuit=circuits_object[circuit]["id"], date_transmission__isnull=False, etat_transmission="transmis").order_by("-date_transmission")[0]
                csn_transmission = transmission_message.csn
            except:
                csn_transmission = 0
            try:
                entete_message = EnteteMessage.objects.filter(circuit=circuits_object[circuit]["id"]).order_by("-created_at")[0]
                csn_reception = entete_message.csn
            except:
                csn_reception = 0
            data_to_return.append({
                "id": circuits_object[circuit]["id"],
                "nom": circuit,
                "type_circuit": circuits_object[circuit]["type_circuit"],
                "mode_voie": circuits_object[circuit]["mode_voie"],
                "reception": {'etat': circuits_object[circuit]["etat_reception"], 'date_derniere_reception': date_derniere_reception, 'csn': csn_reception},
                "transmission": {'etat': circuits_object[circuit]["etat_transmission"], 'date_derniere_transmission': date_derniere_transmission, 'csn': csn_transmission},
                "messages_file": circuits_object[circuit]["messages_file"]
            })
        return Response( {'elements':data_to_return,'nb_elements':paginator.count,'num_pages':paginator.num_pages,'elmbypage':elmbypage}, status=status.HTTP_200_OK)

class DashboardDetaille(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request, elmbypage=10, numpage=1, format=None):
        query_params = request.query_params
        kwargs = {}
        if "circuit" in query_params:
            kwargs["nom__icontains"] = query_params["circuit"]
        if "mode_voie" in query_params:
            kwargs["mode_voie"] = query_params["mode_voie"]
        if "rx" in query_params:
            kwargs["etat_reception"] = query_params["rx"]
        if "tx" in query_params:
            kwargs["etat_transmission"] = query_params["tx"]
        if "type_circuit" in query_params:
            kwargs["type_circuit"] = query_params["type_circuit"]
        if "type_voie" in query_params:
            kwargs["type_voie"] = query_params["type_voie"]
        circuits = Circuit.objects.filter(**kwargs).order_by("numero")
        try:
            paginator = Paginator(circuits, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        circuits_serializer = []
        if "first_call" in query_params and query_params["first_call"] == 'true':
            for circuit in page.object_list:
                circuits_serializer.append({
                    "id": circuit.id,
                    "nom": circuit.nom,
                    "numero": circuit.numero,
                    "etat_transmission": circuit.etat_transmission,
                    "etat_reception": circuit.etat_reception,
                    "date_derniere_reception": circuit.date_derniere_reception,
                    "date_derniere_transmission": circuit.date_derniere_transmission,
                    "file_attente_gts": 0,
                    "file_attente_fichier": 0,
                    "type_circuit": circuit.type_circuit,
                    "type_voie": circuit.type_voie,
                    "mode_voie": circuit.mode_voie,
                    "alarme_apres_silence": circuit.alarme_apres_silence,
                })
            return Response({'elements':circuits_serializer,'nb_elements':paginator.count,'num_pages':paginator.num_pages,'elmbypage':elmbypage}, status=status.HTTP_200_OK)
        circuits_gts = page.object_list.annotate(
            count=Subquery(
                TransmissionMessage.objects.filter(
                    circuit_id=OuterRef('pk'),
                    etat_transmission='en_file_attente'
                ).values('circuit_id').annotate(
                    count=Count('id')
                ).values('count')[:1]
            )
        )
        circuits_fichier = page.object_list.annotate(count = Count('transmissiondocument', filter=Q(transmissiondocument__etat_transmission="en_file_attente")))
        for circuit_gts, circuit_fichier in zip(circuits_gts, circuits_fichier):
            if circuit_gts.count is None:
                circuit_gts.count = 0
            if circuit_fichier.count is None:
                circuit_fichier.count = 0
            file_attente_gts = circuit_gts.count / circuit_gts.taille_file_attente * 100
            file_attente_fichier = circuit_fichier.count / circuit_fichier.taille_file_attente * 100
            if file_attente_gts > 100:
                file_attente_gts = 100
            if file_attente_fichier > 100:
                file_attente_fichier = 100
            circuits_serializer.append({
                "id": circuit_gts.id,
                "nom": circuit_gts.nom,
                "numero": circuit_gts.numero,
                "etat_transmission": circuit_gts.etat_transmission,
                "etat_reception": circuit_gts.etat_reception,
                "date_derniere_reception": circuit_gts.date_derniere_reception,
                "date_derniere_transmission": circuit_gts.date_derniere_transmission,
                "file_attente_gts": file_attente_gts,
                "file_attente_fichier": file_attente_fichier,
                "type_circuit": circuit_gts.type_circuit,
                "type_voie": circuit_gts.type_voie,
                "mode_voie": circuit_gts.mode_voie,
                "alarme_apres_silence": circuit_gts.alarme_apres_silence,
            })
        if "file_attente" in query_params:
            if query_params["file_attente"] == "asc":
                circuits_serializer = sorted(circuits_serializer, key=lambda d: d['file_attente_gts'])
            if query_params["file_attente"] == "desc":
                circuits_serializer = sorted(circuits_serializer, key=lambda d: d['file_attente_gts'], reverse=True)
        return Response({'elements':circuits_serializer,'nb_elements':paginator.count,'num_pages':paginator.num_pages,'elmbypage':elmbypage}, status=status.HTTP_200_OK)

class TableauStatistique(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        if "date_debut" in params and "date_fin" in params and "type_statistiques" in params:
            try:
                date_debut=datetime.strptime(params['date_debut'],"%Y-%m-%d %H:%M:%S").replace(tzinfo=tz.utc)
                date_fin=datetime.strptime(params["date_fin"],"%Y-%m-%d %H:%M:%S").replace(tzinfo=tz.utc)
            except:
                return Response({"erreur": "format de date inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            circuits = Circuit.objects.order_by("nom")
            try:
                paginator = Paginator(circuits, elmbypage)
                page = paginator.page(numpage)
            except:
                return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
            statistiques = []
            if params["type_statistiques"] == "messages":
                circuits = page.object_list.prefetch_related(
                    Prefetch(
                        "statistiquemessage_set",
                        StatistiqueMessage.objects.filter(
                            created_at__range=(date_debut, date_fin)
                        ).order_by("created_at"),
                        "statistiques_message")
                    )
                for circuit in circuits:
                    statistique = {
                        "reception": 0,
                        "rx_alpha": 0,
                        "rx_grib": 0,
                        "rx_bufr_t4": 0,
                        "rx_fichier": 0,
                        "transmission": 0,
                        "tx_alpha": 0,
                        "tx_grib": 0,
                        "tx_bufr_t4": 0,
                        "tx_fichier": 0,
                        "duplique": 0,
                        "corrige": 0,
                        "taille_moyenne_rx": 0,
                        "taille_moyenne_tx": 0,
                    }
                    for statistique_message in circuit.statistiques_message:
                        statistique["reception"] = statistique["reception"] + statistique_message.reception
                        statistique["rx_alpha"] = statistique["rx_alpha"] + statistique_message.rx_alpha 
                        statistique["rx_grib"] = statistique["rx_grib"] + statistique_message.rx_grib
                        statistique["rx_bufr_t4"] = statistique["rx_bufr_t4"] + statistique_message.rx_bufr_t4 
                        statistique["rx_fichier"] = statistique["rx_fichier"] + statistique_message.rx_fichier 
                        statistique["transmission"] = statistique["transmission"] + statistique_message.transmission
                        statistique["tx_alpha"] = statistique["tx_alpha"] + statistique_message.tx_alpha
                        statistique["tx_grib"] = statistique["tx_grib"] + statistique_message.tx_grib
                        statistique["tx_bufr_t4"] = statistique["tx_bufr_t4"] + statistique_message.tx_bufr_t4
                        statistique["tx_fichier"] = statistique["tx_fichier"] + statistique_message.tx_fichier
                        statistique["duplique"] = statistique["duplique"] + statistique_message.duplique
                        statistique["corrige"] = statistique["corrige"] + statistique_message.corrige
                        statistique["taille_moyenne_rx"] = statistique["taille_moyenne_rx"] + statistique_message.taille_moyenne_rx
                        statistique["taille_moyenne_tx"] = statistique["taille_moyenne_tx"] + statistique_message.taille_moyenne_tx
                    temp = {
                        "nom": circuit.nom,
                        "reception": statistique["reception"],
                        "rx_alpha": str(statistique["rx_alpha"]) + "," + str(statistique["rx_grib"]) + "," + str(statistique["rx_bufr_t4"]) + "," + str(statistique["rx_fichier"]),
                        "transmission":statistique["transmission"],
                        "tx_alpha": str(statistique["tx_alpha"]) + "," + str(statistique["tx_grib"]) + "," + str(statistique["tx_bufr_t4"]) + "," + str(statistique["tx_fichier"]),
                        "duplique": statistique["duplique"],
                        "corrige": statistique["corrige"],
                        "taille_moyenne_rx": 0,
                        "taille_moyenne_tx": 0,
                    }
                    if len(circuit.statistiques_message) > 0:
                        temp["taille_moyenne_rx"]: statistique["taille_moyenne_rx"] / len(circuit.statistiques_message)
                        temp["taille_moyenne_tx"]: statistique["taille_moyenne_tx"] / len(circuit.statistiques_message)
                    statistiques.append(temp)
                return Response({'elements':statistiques,'nb_elements':paginator.count,'num_pages':paginator.num_pages,'elmbypage':elmbypage},status=status.HTTP_200_OK)
            elif params["type_statistiques"] == "voies":
                circuits = page.object_list.prefetch_related(
                    Prefetch(
                        "statistiquevoie_set",
                        StatistiqueVoie.objects.filter(
                            created_at__range=(date_debut, date_fin)
                        ).order_by("created_at"),
                        "statistiques_voie")
                    )
                for circuit in circuits:
                    statistique={
                        "nom": circuit.nom,
                        "rx_pret": 0,
                        "rx_cars": 0,
                        "pic_rx_heure": None,
                        "pic_rx_cars": 0,
                        "tx_pret": 0,
                        "tx_cars": 0,
                        "pic_tx_heure": None,
                        "pic_tx_cars": 0,
                    }
                    for statistique_voie in circuit.statistiques_voie:
                        statistique["rx_pret"] = statistique["rx_pret"] + statistique_voie.rx_pret
                        statistique["tx_pret"] = statistique["tx_pret"] + statistique_voie.tx_pret
                        statistique["rx_cars"] = statistique["rx_cars"] + statistique_voie.rx_cars
                        statistique["tx_cars"] = statistique["tx_cars"] + statistique_voie.tx_cars
                        if statistique["pic_rx_cars"] < statistique_voie.pic_rx_cars:
                            statistique["pic_rx_cars"] = statistique_voie.pic_rx_cars
                            statistique["pic_rx_heure"] = statistique_voie.pic_rx_heure
                        if statistique["pic_tx_cars"] < statistique_voie.pic_tx_cars:
                            statistique["pic_tx_cars"] = statistique_voie.pic_tx_cars
                            statistique["pic_tx_heure"] = statistique_voie.pic_tx_heure
                    if len(circuit.statistiques_voie) > 0:
                        statistique["rx_pret"] = statistique["rx_pret"] / len(circuit.statistiques_voie)
                        statistique["tx_pret"] = statistique["tx_pret"] / len(circuit.statistiques_voie)
                    statistiques.append(statistique)
                return Response({'elements':statistiques,'nb_elements':paginator.count,'num_pages':paginator.num_pages,'elmbypage':elmbypage},status=status.HTTP_200_OK)
            elif params["type_statistiques"] == "pannes":
                statistique_panne = StatistiquePanne.objects.filter(created_at__range=(date_debut, date_fin)).order_by("-created_at")
                try:
                    paginator = Paginator(statistique_panne, elmbypage)
                    page = paginator.page(numpage)
                except:
                    return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
                statistique_panne_serializer = StatistiquePanneGetSerializer(page, many=True)
                return Response({'elements':statistique_panne_serializer.data,'nb_elements':paginator.count,'num_pages':paginator.num_pages,'elmbypage':elmbypage},status=status.HTTP_200_OK)
            elif params["type_statistiques"] == "horaires":
                circuits = page.object_list.prefetch_related(
                    Prefetch(
                        "statistiquehoraire_set",
                        StatistiqueHoraire.objects.filter(
                            created_at__range=(date_debut, date_fin)
                        ).order_by("created_at"),
                        "statistiques_horaire")
                    )
                for circuit in circuits:
                    horaire_rx = numpy.zeros(24)
                    horaire_tx = numpy.zeros(24)
                    i = 0
                    for statistique_horaire in circuit.statistiques_horaire:
                        horaire_rx = numpy.add(horaire_rx, statistique_horaire.horaire_rx)
                        horaire_tx = numpy.add(horaire_tx, statistique_horaire.horaire_tx)
                    statistique = {
                        "nom": circuit.nom,
                        "horaires": {}
                    }
                    for rx_value, tx_value in zip(horaire_rx, horaire_tx):
                        statistique["horaires"]["rx_" + (str(i)).zfill(2) + "_" + (str((i + 1) % 24)).zfill(2)] = rx_value
                        statistique["horaires"]["tx_" + (str(i)).zfill(2) + "_" + (str((i + 1) % 24)).zfill(2)] = tx_value
                        i = i + 1
                    statistiques.append(statistique)
                return Response({'elements':statistiques,'nb_elements':paginator.count,'num_pages':paginator.num_pages,'elmbypage':elmbypage},status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class DiagrammesStatistique(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request, pk, format=None):
        params = request.query_params
        if "mode_voie" in params and "date" in params and "mode_diagramme" in params and "deux_jours" in params:
            try:
                date_fin = datetime.strptime(params['date'],"%Y-%m-%d").replace(hour=23, minute=59, second=59, microsecond=999999, tzinfo=tz.utc)
                date_debut = date_fin.replace(hour=0, minute=0, second=0, microsecond=0)
            except:
                return Response({"erreur": "format date incorrect"}, status=status.HTTP_400_BAD_REQUEST)
            date_debut_jour_avant = None
            date_fin_jour_avant = None
            if params["deux_jours"] == "true":
                date_debut_jour_avant = (date_debut - timedelta(days=1))
                date_fin_jour_avant = (date_fin - timedelta(days=1))
            circuit = {
                "trafic": {
                    "text":[],
                    "bufr/t4":[],
                    "grib":[],
                    "fichier":[]
                },
                "historique_etat":[]
            }
            if params["mode_voie"] == "rx":
                if params["mode_diagramme"] == "cars":
                    data_type_message = Circuit.objects.filter(id=pk).annotate(
                        hour=TruncHour(
                            "entetemessage__created_at"
                        ),
                    ).filter(
                        hour__range=(
                            date_debut,
                            date_fin
                        )
                    ).annotate(
                        rx_car=Sum('entetemessage__taille')
                    ).values(
                        "entetemessage__type_message",
                        "hour",
                        "rx_car"
                    ).order_by(
                        "entetemessage__type_message",
                        "hour",
                    )
                    if date_debut_jour_avant and date_fin_jour_avant:
                        data_type_message_jour_avant = Circuit.objects.filter(id=pk).annotate(
                            hour=TruncHour(
                                "entetemessage__created_at"
                            ),
                        ).filter(
                            hour__range=(
                                date_debut_jour_avant,
                                date_fin_jour_avant
                            )
                        ).annotate(
                            rx_car=Sum('entetemessage__taille')
                        ).values(
                            "entetemessage__type_message",
                            "hour",
                            "rx_car"
                        ).order_by(
                            "entetemessage__type_message",
                            "hour",
                        )
                        for type_message in data_type_message_jour_avant:
                            circuit["trafic"][type_message["entetemessage__type_message"]].append({
                                "date": type_message["hour"],
                                "valeur": type_message["rx_car"]
                            })
                    for type_message in data_type_message:
                        circuit["trafic"][type_message["entetemessage__type_message"]].append({
                            "date": type_message["hour"],
                            "valeur": type_message["rx_car"]
                        })
                elif params["mode_diagramme"] == "msgs":
                    data_type_message = Circuit.objects.filter(id=pk).annotate(
                        hour=TruncHour(
                            "entetemessage__created_at"
                        ),
                    ).filter(
                        hour__range=(
                            date_debut,
                            date_fin
                        )
                    ).annotate(
                        rx_msg=Count('entetemessage__type_message')
                    ).values(
                        "entetemessage__type_message",
                        "hour",
                        "rx_msg"
                    ).order_by(
                        "entetemessage__type_message",
                        "hour",
                    )
                    if date_debut_jour_avant and date_fin_jour_avant:
                        data_type_message_jour_avant = Circuit.objects.filter(id=pk).annotate(
                            hour=TruncHour(
                                "entetemessage__created_at"
                            ),
                        ).filter(
                            hour__range=(
                                date_debut_jour_avant,
                                date_fin_jour_avant
                            )
                        ).annotate(
                            rx_msg=Count('entetemessage__type_message')
                        ).values(
                            "entetemessage__type_message",
                            "hour",
                            "rx_msg"
                        ).order_by(
                            "entetemessage__type_message",
                            "hour",
                        )
                        for type_message in data_type_message_jour_avant:
                            circuit["trafic"][type_message["entetemessage__type_message"]].append({
                                "date": type_message["hour"],
                                "valeur": type_message["rx_car"]
                            })
                    for type_message in data_type_message:
                        circuit["trafic"][type_message["entetemessage__type_message"]].append({
                            "date": type_message["hour"],
                            "valeur": type_message["rx_msg"]
                        })
                else:
                    return Response({"erreur": "mode de diagramme inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            elif params["mode_voie"] == "tx":
                if params["mode_diagramme"] == "cars":
                    data_type_message = Circuit.objects.filter(id=pk).annotate(
                        hour=TruncHour(
                            "transmissionmessage__message__created_at"
                        ),
                    ).filter(
                        hour__range=(
                            date_debut,
                            date_fin
                        )
                    ).annotate(
                        tx_car=Sum('transmissionmessage__message__taille')
                    ).values(
                        "transmissionmessage__message__type_message",
                        "hour",
                        "tx_car"
                    ).order_by(
                        "transmissionmessage__message__type_message",
                        "hour",
                    )
                    if date_debut_jour_avant and date_fin_jour_avant:
                        data_type_message_jour_avant = Circuit.objects.filter(id=pk).annotate(
                            hour=TruncHour(
                                "transmissionmessage__message__created_at"
                            ),
                        ).filter(
                            hour__range=(
                                date_debut_jour_avant,
                                date_fin_jour_avant
                            )
                        ).annotate(
                            tx_car=Sum('transmissionmessage__message__taille')
                        ).values(
                            "transmissionmessage__message__type_message",
                            "hour",
                            "tx_car"
                        ).order_by(
                            "transmissionmessage__message__type_message",
                            "hour",
                        )
                        for type_message in data_type_message_jour_avant:
                            circuit["trafic"][type_message["entetemessage__type_message"]].append({
                                "date": type_message["hour"],
                                "valeur": type_message["rx_car"]
                            })
                    for type_message in data_type_message:
                        circuit["trafic"][type_message["transmissionmessage__message__type_message"]].append({
                            "date": type_message["hour"],
                            "valeur": type_message["tx_car"]
                        })
                elif params["mode_diagramme"] == "msgs":
                    data_type_message = Circuit.objects.filter(id=pk).annotate(
                        hour=TruncHour(
                            "transmissionmessage__message__created_at"
                        ),
                    ).filter(
                        hour__range=(
                            date_debut,
                            date_fin
                        )
                    ).annotate(
                        tx_msg=Count('transmissionmessage__message__type_message')
                    ).values(
                        "transmissionmessage__message__type_message",
                        "hour",
                        "tx_msg"
                    ).order_by(
                        "transmissionmessage__message__type_message",
                        "hour",
                    )
                    if date_debut_jour_avant and date_fin_jour_avant:
                        data_type_message_jour_avant =Circuit.objects.filter(id=pk).annotate(
                            hour=TruncHour(
                                "transmissionmessage__message__created_at"
                            ),
                        ).filter(
                            hour__range=(
                                date_debut_jour_avant,
                                date_fin_jour_avant
                            )
                        ).annotate(
                            tx_msg=Count('transmissionmessage__message__type_message')
                        ).values(
                            "transmissionmessage__message__type_message",
                            "hour",
                            "tx_msg"
                        ).order_by(
                            "transmissionmessage__message__type_message",
                            "hour",
                        )
                        for type_message in data_type_message_jour_avant:
                            circuit["trafic"][type_message["entetemessage__type_message"]].append({
                                "date": type_message["hour"],
                                "valeur": type_message["rx_car"]
                            })
                    for type_message in data_type_message:
                        circuit["trafic"][type_message["transmissionmessage__message__type_message"]].append({
                            "date": type_message["hour"],
                            "valeur": type_message["tx_msg"]
                        })
                else:
                    return Response({"erreur": "mode de diagramme inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response({"erreur": "mode de voie inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            historique_etat = Circuit.objects.prefetch_related(
                Prefetch(
                    "historiqueactivitecircuit_set",
                    queryset=HistoriqueActiviteCircuit.objects.filter(
                        circuit=pk, created_at__range=(date_debut,date_fin)),
                    to_attr="historique_activite_circuit"
                )
            ).get(id=pk)
            for etat in historique_etat.historique_activite_circuit:
                    circuit["historique_etat"].append({
                        "etat_reception": etat.etat_reception,
                        "etat_transmission": etat.etat_transmission,
                        "date": etat.created_at,
                    })
            circuit["nom"] = historique_etat.nom
            return Response(circuit, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class ApercuCircuit(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission|AllowAny]
    def get(self, request, pk):
        date_debut = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        date_fin = date_debut.replace(hour=23, minute=59, second=59, microsecond=999999)
        with connection.cursor() as cursor:
            cursor.execute(f"SELECT date_trunc('minute', created_at) AS minute, mode() WITHIN GROUP (ORDER BY etat_transmission) AS etat_transmission_high,mode() WITHIN GROUP (ORDER BY etat_reception) AS etat_reception_high FROM historique_activite_circuit where circuit_id = '{pk}' and created_at < '{date_fin}' and created_at > '{date_debut}' GROUP BY minute;")
            results = cursor.fetchall()
        try:
            circuit = Circuit.objects.get(id=pk)
        except Circuit.DoesNotExist:
            return Response({"erreur", "circuit introuvable"}, status=status.HTTP_400_BAD_REQUEST)
        file_attente_messages = Circuit.objects.filter(id=pk).annotate(
            priorite_count = Count(
                "transmissionmessage__priorite",
                filter=Q(
                    transmissionmessage__etat_transmission="en_file_attente"
                )
            )
        ).values(
            "nom",
            "transmissionmessage__priorite",
            "priorite_count"
        ).order_by(
            "nom",
            "transmissionmessage__priorite",
        )

        file_attente_documents = Circuit.objects.filter(id=pk).annotate(
            priorite_count = Count(
                "transmissiondocument__priorite",
                filter=Q(
                    transmissiondocument__etat_transmission="en_file_attente"
                )
            )
        ).values(
            "nom",
            "transmissiondocument__priorite",
            "priorite_count"
        ).order_by(
            "nom",
            "transmissiondocument__priorite",
        )
        entete_message_data = {}
        transmission_message_data = {}
        if circuit.type_circuit == "gts" or circuit.type_circuit == "mixed":
            entete_message = None
            try:
                entete_message = EnteteMessage.objects.filter(circuit=pk).order_by("-created_at")[0]
                if entete_message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "r", encoding="ISO-8859-1") as input_file:
                            entete_message_data["contenu"] = input_file.read()
                    except:
                        entete_message_data["contenu"] = "contenu introuvable"
                else:
                    entete_message_data["contenu"] = entete_message.contenu
                entete_message_data["date"] = entete_message.created_at
                entete_message_data["csn"] = entete_message.csn
            except Exception:
                pass
            try:
                transmission_message = TransmissionMessage.objects.filter(
                    circuit=pk,
                    etat_transmission="transmis"
                ).select_related("message").order_by("-date_transmission")[0]
                if transmission_message.message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + transmission_message.message.chemin_fichier, "r", encoding="ISO-8859-1") as input_file:
                            transmission_message_data["contenu"] = input_file.read()[0:50]
                    except Exception as e:
                        transmission_message_data["contenu"] = "contenu introuvable"
                else:
                    transmission_message_data["contenu"] = transmission_message.message.contenu
                transmission_message_data["date"] = transmission_message.date_transmission
                transmission_message_data["csn"] = transmission_message.csn
            except:
                pass
        if circuit.type_circuit == "fichier" or circuit.type_circuit == "mixed":
            try:
                reception_document = ReceptionDocument.objects.filter(circuit=pk).order_by("-created_at")[0]
                if "date" not in entete_message_data or reception_document.created_at > entete_message_data["date"]:
                    try:
                        with open(FICHIER_ARCHIVE + reception_document.chemin, "r", encoding="ISO-8859-1") as input_file:
                            entete_message_data["contenu"] = input_file.read()[0:50]
                    except:
                        entete_message_data["contenu"] = "contenu introuvable"
            except:
                pass
            try:
                transmission_document = TransmissionDocument.objects.filter(
                    circuit=pk,
                    etat_transmission="transmis"
                ).select_related("document").order_by("-date_transmission")[0]
                if "date" not in transmission_message_data or transmission_document.date_transmission > transmission_message_data["date"]:
                    try:
                        with open(FICHIER_ARCHIVE + transmission_document.document.chemin, "r", encoding="ISO-8859-1") as input_file:
                            transmission_message_data["contenu"] = input_file.read()[0:50]
                    except Exception as e:
                        transmission_message_data["contenu"] = "contenu introuvable"
                    transmission_message_data["date"] = transmission_document.date_transmission
                    transmission_message_data["csn"] = transmission_document.csn
            except:
                pass
        data_type_message = Circuit.objects.filter(id=pk).annotate(
            hour=TruncHour(
                "entetemessage__created_at"
            ),
        ).filter(
            hour__range=(
                date_debut,
                date_fin
            )
        ).annotate(
            rx_msg=Count('entetemessage')
        ).values(
            "hour",
            "rx_msg"
        ).order_by(
            "hour",
        )
        data_to_return = {
            "nom": circuit.nom,
            "messages_file": {
                "priorite_1": 0,
                "priorite_2": 0,
                "priorite_3": 0,
                "priorite_4": 0,
            },
            "documents_file": {
                "priorite_1": 0,
                "priorite_2": 0,
                "priorite_3": 0,
                "priorite_4": 0,
            },
            "reception": entete_message_data,
            "transmission": transmission_message_data,
            "trafic_reception": [],
            "historique_etat": []
        }
        for priorite in file_attente_messages:
            data_to_return["messages_file"]["priorite_" + str(priorite["transmissionmessage__priorite"])] = priorite["priorite_count"]
        for priorite in file_attente_documents:
            data_to_return["documents_file"]["priorite_" + str(priorite["transmissiondocument__priorite"])] = priorite["priorite_count"]
        for type_message in data_type_message:
            data_to_return["trafic_reception"].append({
                "date": type_message["hour"],
                "valeur": type_message["rx_msg"]
            })
        for etat in results:
            data_to_return["historique_etat"].append({
                "etat_reception": etat[2],
                "etat_transmission": etat[1],
                "date": etat[0],
            })
        return Response(data_to_return, status=status.HTTP_200_OK)

class AllCircuitsDetaile(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self,request):
        circuitData =Circuit.objects.all()
        serializer = CircuitSetSerializer(circuitData, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK) 

class CircuitsDetaile(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self,request):
        params=request.query_params
        if 'nom' in params:
            circuitData =Circuit.objects.filter(nom__contains=params['nom']).values('id','nom')
        else:
            return Response({'erreur':'circuit invalide'},status=status.HTTP_404_NOT_FOUND)
        serializer = CircuitSetSerializer(circuitData, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

def filtrer_circuits(action, pk):
    try:
        circuit = Circuit.objects.prefetch_related("copie_tx", "copie_rx").get(id=pk)
        circuit = CircuitCopieRXTXGetSerializer(circuit).data
    except:
        return Response({"erreur": "circuit introuvable"}, status=status.HTTP_404_NOT_FOUND)
    circuits_par_type = Circuit.objects.filter(type_circuit=circuit["type_circuit"]).exclude(Q(id=pk)|Q(mode_voie="reception"))
    circuits_par_type = CircuitSetSerializer(circuits_par_type, many=True).data
    id_circuits_par_type = [circuit["id"] for circuit in circuits_par_type]
    id_circuits_disponibles = [id for id in id_circuits_par_type if id not in circuit[action]]
    circuits_disponibles = [circuit for circuit in circuits_par_type if circuit["id"] in id_circuits_disponibles]
    return ({'selectedCircuits':circuit[action], 'availableCircuits':circuits_disponibles})
    
class CircuitsEtatCopie(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, pk):
        params=request.query_params
        if params['action'] == 'demarrer_copier_rx':
            action = "copie_rx"
            data = filtrer_circuits(action, pk)
            if isinstance(data, Response):
                return data
            return Response(data, status=status.HTTP_200_OK)
        elif params['action'] == 'demarrer_copier_tx':
            action = "copie_tx"
            data = filtrer_circuits(action, pk)
            if isinstance(data, Response):
                return data
            return Response(data, status=status.HTTP_200_OK)
        elif params['action']=='derouter':
            try:
                circuit = Circuit.objects.get(id=pk)
            except Circuit.DoesNotExist:
                return Response({"erreur": "circuit introuvable"}, status=status.HTTP_404_NOT_FOUND)
            circuits_par_type =  Circuit.objects.filter(type_circuit=circuit.type_circuit).exclude(Q(id=pk)|Q(mode_voie="reception"))
            circuits_par_type = CircuitSetSerializer(circuits_par_type, many=True).data
            return Response({'selectedCircuits':circuit.id, 'availableCircuits':circuits_par_type},status=status.HTTP_200_OK)  

class MenuContextuelDetaile(APIView):
    permission_classes = [ConfigPermission]
    def put(self, request, pk):
        data = request.data
        if data['action']=='demarrer':
            if data['modeVoie'] == 'reception':
                try:
                    circuit = Circuit.objects.get(id=pk, etat_reception='desactive') 
                    data_circuit = {'etat_reception': 'on'}
                    serializer = CircuitSetSerializer(circuit, data=data_circuit, partial=True)
                    if serializer.is_valid():
                        serializer.save()
                        try:
                            ajout_alarme(request, "activation de la " + data['modeVoie'] + " du circuit : " + circuit.nom, "action")
                        except:
                            pass
                    else:
                        Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                except Circuit.DoesNotExist:
                    return Response({'erreur': 'circuit introuvable'}, status=status.HTTP_400_BAD_REQUEST)
            else:
                try:
                    circuit = Circuit.objects.get(id=pk, etat_transmission='desactive')
                    data = {'etat_transmission': 'off'}
                    serializer = CircuitSetSerializer(circuit, data=data, partial=True)
                    if serializer.is_valid():
                        serializer.save()
                        try:
                            ajout_alarme(request, "activation de la " + data['modeVoie'] + " du circuit : " + circuit.nom, "action")
                        except:
                            pass
                    else:
                        Response({'erreur ':'serializer invalide'},status=status.HTTP_400_BAD_REQUEST)
                except Circuit.DoesNotExist:
                    return Response({'erreur': 'circuit introuvable'}, status=status.HTTP_404_NOT_FOUND)
            return Response({'rx': serializer.data['etat_reception'],'tx': serializer.data['etat_transmission']}, status=status.HTTP_200_OK)
        elif data['action'] == 'arreter':
            try:
                circuit = Circuit.objects.get(id=pk)
            except Circuit.DoesNotExist:
                return Response({"erreur": "circuit introuvable"}, status=status.HTTP_404_NOT_FOUND)
            if data['modeVoie'] == 'reception':
                data_circuit = {
                    'etat_reception': 'desactive'
                }
            elif data['modeVoie'] == 'transmission':
                data_circuit = {
                    'etat_transmission': 'desactive'
                }
            serializer = CircuitSetSerializer(circuit, data=data_circuit, partial=True)
            if serializer.is_valid():
                serializer.save()
                ajout_alarme(request, "désactivation de la " + data['modeVoie'] + " du circuit : " + circuit.nom, "action")
                return Response({'rx': serializer.data['etat_reception'],'tx': serializer.data['etat_transmission']}, status=status.HTTP_200_OK)
            else:
                return Response(serializer.errors, status=status.HTTP_404_BAD_REQUEST)
        elif data['action'] == 'arreter_deroutage':
                try:
                    circuit = Circuit.objects.get(id=pk)
                except Circuit.DoesNotExist:
                    return Response({"erreur": "circuit introuvable"}, status=status.HTTP_404_NOT_FOUND)
                data_circuit = {
                    'etat_transmission' : 'off',
                    'circuit_deroutement': ''
                }
                serializer = CircuitSetSerializer(circuit, data=data_circuit, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    ajout_alarme(request, "arrêt du déroutement du circuit : " + circuit.nom, "action")
                    return Response({'rx': serializer.data['etat_reception'],'tx': serializer.data['etat_transmission']}, status=status.HTTP_200_OK)
                else:
                    return Response(serializer.errors, status=status.HTTP_404_BAD_REQUEST)
        elif data['action'] == 'demarrer_copier_rx':
            try:
                circuit = Circuit.objects.get(id=pk)
            except Circuit.DoesNotExist:
                return Response({'erreur': 'circuit introuvable'}, status=status.HTTP_404_NOT_FOUND)
            data_circuit = {"copie_rx":data["idDestinataires"]}
            circuit_serializer = CircuitSetSerializer(circuit, data=data_circuit, partial=True)
            if circuit_serializer.is_valid():
                circuit_serializer.save()
                ajout_alarme(request, "ajout de circuits en copie RX pout le circuit : " + circuit.nom, "action")
                return Response({'message': 'Opération efectuer avec succés'}, status=status.HTTP_200_OK)
            else:
                return Response(circuit_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        elif data['action'] == 'demarrer_copier_tx':
            try:
                circuit=Circuit.objects.get(id=pk)
            except Circuit.DoesNotExist:
                return Response({'erreur': 'circuit introuvable'}, status=status.HTTP_404_NOT_FOUND)
            data_circuit = {"copie_rx":data["idDestinataires"]}
            circuit_serializer = CircuitSetSerializer(circuit, data=data_circuit, partial=True)
            if circuit_serializer.is_valid():
                circuit_serializer.save()
                ajout_alarme(request, "ajout de circuits en copie TX pout le circuit : " + circuit.nom, "action")
                return Response({'message': 'Opération efectuer avec succés'}, status=status.HTTP_200_OK)
            else:
                return Response(circuit_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        elif data['action'] == 'derouter':
            try:
                circuit = Circuit.objects.get(id=pk)
                circuit_deroutement = Circuit.objects.get(id=data['idDestinataires'])
            except Circuit.DoesNotExist:
                return Response({'erreur': 'circuit introuvable'}, status=status.HTTP_404_NOT_FOUND)
            type_non_deroutable=["collecte","telechargement_http","telechargement_ftp"]
            if circuit.mode_voie != "reception" and circuit_deroutement.mode_voie != "reception" and \
               circuit.type_voie not in type_non_deroutable and circuit_deroutement.type_voie not in type_non_deroutable and\
               circuit.type_circuit==circuit_deroutement.type_circuit:
                    data = {'etat_transmission' : 'deroute', "circuit_deroutement":data['idDestinataires']}
                    circuit_serializer=CircuitSetTableauDetailleSerializer(circuit,data=data,partial=True)
                    if circuit_serializer.is_valid():
                        circuit_serializer.save()
                        ajout_alarme(request, "déroutement du circuit" + circuit.nom + " vers le circuit : " + circuit_deroutement.nom, "action")
            else:
                return Response({"erreur": "impossible de dérouter depuis/vers ce circuit"}, status=status.HTTP_400_BAD_REQUEST)
            return Response({'rx': circuit_serializer.data['etat_reception'],'tx': circuit_serializer.data['etat_transmission']}, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class GetCircuitDiagrammesStatistique(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        params = request.query_params
        mode_voie=params['mode_voie']
        if mode_voie=='rx':
            circuit_recption=Circuit.objects.filter(Q(mode_voie="reception") | Q(mode_voie="bidirectionnelle")).order_by("-created_at")
            circuit_serializer=CircuitSetSerializer(circuit_recption,many=True).data
            return Response(circuit_serializer,status=status.HTTP_200_OK)
        if mode_voie=='tx':
            circuit_recption=Circuit.objects.filter(Q(mode_voie="transmission") | Q(mode_voie="bidirectionnelle")).order_by("-created_at")
            circuit_serializer=CircuitSetSerializer(circuit_recption,many=True).data
            return Response(circuit_serializer,status=status.HTTP_200_OK)

class ApercuFileAttente(APIView): 
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def post(self, request, pk):
        data = request.data
        params = request.query_params
        data_to_return = {
            "id": "",
            "nom": "",
            "priorites": [{"niveau":1, "nombre": 0}, {"niveau":2, "nombre": 0}, {"niveau":3, "nombre": 0}, {"niveau":4, "nombre": 0}],
            "messages": []
        }
        if "type" in params:
            if params['type']=='message':
                transmission_message_priorites_count = Circuit.objects.filter(id=pk).annotate(niveau=F('transmissionmessage__priorite')).annotate(
                    nombre=Count(
                        'niveau',
                        filter=Q(transmissionmessage__etat_transmission="en_file_attente")
                    )
                ).values(
                    'id',
                    'nom',
                    'niveau',
                    'nombre'
                ).order_by(
                    "nom",
                )
                data_to_return["id"] = transmission_message_priorites_count[0]["id"]
                data_to_return["nom"] = transmission_message_priorites_count[0]["nom"]
                for transmission_message_count in transmission_message_priorites_count:
                    if transmission_message_count["niveau"]:
                        data_to_return["priorites"][transmission_message_count["niveau"] - 1]["nombre"] = transmission_message_count["nombre"]
                if "priorites" in data and "entete" in data and "nombre" in data:
                    kwargs = {}
                    if len(data["priorites"]) > 0:
                        kwargs["priorite__in"] = data["priorites"]
                    if data["entete"] != "":
                        kwargs["message__entete__iregex"] = "^" + data["entete"].replace("/", ".")
                    transmission_messages = TransmissionMessage.objects.filter(
                        circuit=pk,
                        etat_transmission="en_file_attente",
                        **kwargs
                    ).prefetch_related("message", "circuit").order_by("date_file_attente")
                    if data["nombre"] > 0:
                        transmission_messages = transmission_messages[:data["nombre"]]
                    serializer_transmission_messages = TransmissionMessageCircuitSerializer(transmission_messages, many=True)
                    data_to_return["messages"] = serializer_transmission_messages.data
            if params['type']=='document':
                transmission_document_priorites_count = Circuit.objects.filter(id=pk).annotate(niveau=F('transmissiondocument__priorite')).annotate(
                    nombre=Count(
                        'niveau',
                        filter=Q(transmissiondocument__etat_transmission="en_file_attente")
                    )
                ).values(
                    'id',
                    'nom',
                    'niveau',
                    'nombre'
                ).order_by(
                    "nom",
                )
                data_to_return["id"] = transmission_document_priorites_count[0]["id"]
                data_to_return["nom"] = transmission_document_priorites_count[0]["nom"]
                for transmission_document_count in transmission_document_priorites_count:
                    if transmission_document_count["niveau"]:
                        data_to_return["priorites"][transmission_document_count["niveau"] - 1]["nombre"] = transmission_document_count["nombre"]
                if "priorites" in data and "nom" in data and "nombre" in data:
                    kwargs = {}
                    if len(data["priorites"]) > 0:
                        kwargs["priorite__in"] = data["priorites"]
                    if data["nom"] != "":
                        kwargs["document__nom__iregex"] = "^" + data["nom"].replace("+","\+").replace(".","\.").replace("*",".*").replace("/", ".")
                    transmission_documents = TransmissionDocument.objects.filter(
                        circuit=pk,
                        etat_transmission="en_file_attente",
                        **kwargs
                    ).prefetch_related("document", "circuit").order_by("date_file_attente")
                    if data["nombre"] > 0:
                        transmission_documents = transmission_documents[:data["nombre"]]
                    serializer_transmission_documents = TransmissionDocumentCircuitSerializer(transmission_documents, many=True)
                    data_to_return["messages"] = serializer_transmission_documents.data
        return Response(data_to_return, status=status.HTTP_200_OK)

class PurgerMessageSelection(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def post(self, request, pk):
        data = request.data
        if "ids" in data and "type":
            data_to_return = {
                "id": "",
                "nom": "",
                "priorites": [{"niveau":1, "nombre": 0}, {"niveau":2, "nombre": 0}, {"niveau":3, "nombre": 0}, {"niveau":4, "nombre": 0}],
                "messages": []
            }
            if data["type"]=="message":
                TransmissionMessage.objects.filter(id__in=data["ids"]).update(etat_transmission="purge", date_purge=timezone.now())
                transmission_message_priorites_count = Circuit.objects.filter(id=pk).annotate(niveau=F('transmissionmessage__priorite')).annotate(
                    nombre=Count(
                        'niveau',
                        filter=Q(transmissionmessage__etat_transmission="en_file_attente")
                    )
                ).values(
                    'id',
                    'nom',
                    'niveau',
                    'nombre'
                ).order_by(
                    "nom",
                )
                data_to_return["id"] = transmission_message_priorites_count[0]["id"]
                data_to_return["nom"] = transmission_message_priorites_count[0]["nom"]
                for transmission_message_count in transmission_message_priorites_count:
                    if transmission_message_count["niveau"]:
                        data_to_return["priorites"][transmission_message_count["niveau"] - 1]["nombre"] = transmission_message_count["nombre"]
                if "priorites" in data and "entete" in data and "nombre" in data:
                    kwargs = {}
                    if len(data["priorites"]) > 0:
                        kwargs["priorite__in"] = data["priorites"]
                    if data["entete"] != "":
                        kwargs["message__entete__iregex"] = "^" + data["entete"].replace("/", ".")
                    transmission_messages = TransmissionMessage.objects.filter(
                        circuit=pk,
                        etat_transmission="en_file_attente", **kwargs
                    ).prefetch_related("message", "circuit").order_by("date_file_attente")
                    if data["nombre"] > 0:
                        transmission_messages = transmission_messages[:data["nombre"]]
                    serializer_transmission_messages = TransmissionMessageCircuitSerializer(transmission_messages, many=True)
                    data_to_return["messages"] = serializer_transmission_messages.data
            if data["type"] == "document":
                TransmissionDocument.objects.filter(id__in=data["ids"]).update(etat_transmission="purge", date_purge=timezone.now())
                transmission_document_priorites_count = Circuit.objects.filter(id=pk).annotate(niveau=F('transmissiondocument__priorite')).annotate(
                    nombre=Count(
                        'niveau',
                        filter=Q(transmissiondocument__etat_transmission="en_file_attente")
                    )
                ).values(
                    'id',
                    'nom',
                    'niveau',
                    'nombre'
                ).order_by(
                    "nom",
                )
                data_to_return["id"] = transmission_document_priorites_count[0]["id"]
                data_to_return["nom"] = transmission_document_priorites_count[0]["nom"]
                for transmission_document_count in transmission_document_priorites_count:
                    if transmission_document_count["niveau"]:
                        data_to_return["priorites"][transmission_document_count["niveau"] - 1]["nombre"] = transmission_document_count["nombre"]
                if "priorites" in data and "nom" in data and "nombre" in data:
                    kwargs = {}
                    if len(data["priorites"]) > 0:
                        kwargs["priorite__in"] = data["priorites"]
                    if data["nom"] != "":
                        kwargs["document__nom__iregex"] = "^" + data["nom"].replace("*",".*").replace("/", ".")
                    transmission_documents = TransmissionDocument.objects.filter(
                        circuit=pk,
                        etat_transmission="en_file_attente", **kwargs
                    ).prefetch_related("document", "circuit").order_by("date_file_attente")
                    if data["nombre"] > 0:
                        transmission_documents = transmission_documents[:data["nombre"]]
                    serializer_transmission_documents = TransmissionDocumentCircuitSerializer(transmission_documents, many=True)
                    data_to_return["messages"] = serializer_transmission_documents.data
            return Response(data_to_return, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_200_Ok)
         
class ModifierPriorite(APIView): 
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def post(self, request, pk):
        data = request.data
        if "ids" in data and "type" in data and "priorite":
            data_to_return = {
                "id": "",
                "nom": "",
                "priorites": [{"niveau":1, "nombre": 0}, {"niveau":2, "nombre": 0}, {"niveau":3, "nombre": 0}, {"niveau":4, "nombre": 0}],
                "messages": []
            }
            if data["type"]=="message":
                TransmissionMessage.objects.filter(id__in=data["ids"]).update(priorite=int(data["priorite"]))
                transmission_message_priorites_count = Circuit.objects.filter(id=pk).annotate(niveau=F('transmissionmessage__priorite')).annotate(
                    nombre=Count(
                        'niveau',
                        filter=Q(transmissionmessage__etat_transmission="en_file_attente")
                    )
                ).values(
                    'id',
                    'nom',
                    'niveau',
                    'nombre'
                ).order_by(
                    "nom",
                )
                data_to_return["id"] = transmission_message_priorites_count[0]["id"]
                data_to_return["nom"] = transmission_message_priorites_count[0]["nom"]
                for transmission_message_count in transmission_message_priorites_count:
                    if transmission_message_count["niveau"]:
                        data_to_return["priorites"][transmission_message_count["niveau"] - 1]["nombre"] = transmission_message_count["nombre"]
                if "priorites" in data and "entete" in data and "nombre" in data:
                    kwargs = {}
                    if len(data["priorites"]) > 0:
                        kwargs["priorite__in"] = data["priorites"]
                    if data["entete"] != "":
                        kwargs["message__entete__iregex"] = "^" + data["entete"].replace("/", ".")
                    transmission_messages = TransmissionMessage.objects.filter(
                        circuit=pk,
                        etat_transmission="en_file_attente", **kwargs
                    ).prefetch_related("message", "circuit").order_by("date_file_attente")
                    if data["nombre"] > 0:
                        transmission_messages = transmission_messages[:data["nombre"]]
                    serializer_transmission_messages = TransmissionMessageCircuitSerializer(transmission_messages, many=True)
                    data_to_return["messages"] = serializer_transmission_messages.data
            if data["type"] == "document":
                TransmissionDocument.objects.filter(id__in=data["ids"]).update(priorite=data["priorite"])
                transmission_document_priorites_count = Circuit.objects.filter(id=pk).annotate(niveau=F('transmissiondocument__priorite')).annotate(
                    nombre=Count(
                        'niveau',
                        filter=Q(transmissiondocument__etat_transmission="en_file_attente")
                    )
                ).values(
                    'id',
                    'nom',
                    'niveau',
                    'nombre'
                ).order_by(
                    "nom",
                )
                data_to_return["id"] = transmission_document_priorites_count[0]["id"]
                data_to_return["nom"] = transmission_document_priorites_count[0]["nom"]
                for transmission_document_count in transmission_document_priorites_count:
                    if transmission_document_count["niveau"]:
                        data_to_return["priorites"][transmission_document_count["niveau"] - 1]["nombre"] = transmission_document_count["nombre"]
                if "priorites" in data and "nom" in data and "nombre" in data:
                    kwargs = {}
                    if len(data["priorites"]) > 0:
                        kwargs["priorite__in"] = data["priorites"]
                    if data["nom"] != "":
                        kwargs["document__nom__iregex"] = "^" + data["nom"].replace("*",".*").replace("/", ".")
                    transmission_documents = TransmissionDocument.objects.filter(
                        circuit=pk,
                        etat_transmission="en_file_attente", **kwargs
                    ).prefetch_related("document", "circuit").order_by("date_file_attente")
                    if data["nombre"] > 0:
                        transmission_documents = transmission_documents[:data["nombre"]]
                    serializer_transmission_documents = TransmissionDocumentCircuitSerializer(transmission_documents, many=True)
                    data_to_return["messages"] = serializer_transmission_documents.data
            return Response(data_to_return, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_200_Ok)

class ForcerTelechargementHTTP(APIView): 
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request, pk):
        try:
            lien = Lien.objects.select_related(
                "voie_telechargement_http",
                "voie_telechargement_http__circuit",
            ).prefetch_related(
                Prefetch(
                    'parametre_set',
                    queryset=Parametre.objects.all().order_by('ordre'),
                    to_attr='parametres'
                )
            ).get(id=pk)
        except Lien.DoesNotExist:
            return Response({"erreur": "lien introuvable"}, status=status.HTTP_404_NOT_FOUND)
        thread_traitement_message = threading.Thread(target=telechargement_http, args=(lien, lien.voie_telechargement_http))
        thread_traitement_message.start()
        return Response({"reponse": "Téléchargement relancé avec succès"}, status=status.HTTP_200_OK)
