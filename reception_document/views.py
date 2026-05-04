from django.core.paginator import Paginator
from django.db.models import Prefetch
from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from ametcom2_backend.settings import FICHIER_ARCHIVE
from datetime import datetime, timezone as tz
from reception_document.models import ReceptionDocument
from reception_document.serializers import ReceptionDocumentSerializer, ReceptionDocumentTransmissionDocumentSerializer, ReceptionDocumentCircuitSerializer
from transmission_document.models import TransmissionDocument
from circuit.models import Circuit
from voie_email.models import VoieEmail
from utils.traitement_messages import routage_fichier
from utils.envoi_fichier import envoi_fichier
import threading, xmltodict

class ReceptionDocumentFilter(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, elmbypage=10, numpage=1):
        reception_documents = get_reception_docupment(request)
        if isinstance(reception_documents, Response):
            return reception_documents
        try:
            paginator = Paginator(reception_documents, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        reception_document_serializer = ReceptionDocumentCircuitSerializer(page, many=True)
        return Response({'elements':reception_document_serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                     'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)

class ReceptionDocumentContenu(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, pk):
        data = request.query_params
        if "affichage" in data:
            if data["affichage"] == "contenu":
                try:
                    reception_document = ReceptionDocument.objects.get(id=pk)
                except ReceptionDocument.DoesNotExist:
                    return Response({"erreur": "element introuvable"}, status=status.HTTP_404_NOT_FOUND)
                reception_document_serializer = ReceptionDocumentSerializer(reception_document)
                try:
                    with open(FICHIER_ARCHIVE + reception_document_serializer.data["chemin"], "rb") as input_file:
                        contenu = {
                            "content": input_file.read().decode("ISO-8859-1")
                        }
                except:
                    return Response({"erreur": "contenu introuvable"}, status=status.HTTP_404_NOT_FOUND)
                try:
                    contenu["content"] = xmltodict.parse(contenu["content"])
                    contenu["type"] = "json"
                except:
                    contenu["content"] = contenu["content"][0:50]
                    contenu["type"] = "text"
                return Response(contenu, status=status.HTTP_200_OK)
            elif data["affichage"] == "journal":
                try:
                    reception_document = ReceptionDocument.objects.prefetch_related(
                        Prefetch("transmissiondocument_set", queryset=TransmissionDocument.objects.all(), to_attr="transmission_documents")
                    ).get(id=pk)
                except ReceptionDocument.DoesNotExist:
                    return Response({"erreur": "element introuvable"}, status=status.HTTP_404_NOT_FOUND)
                reception_message_serializer = ReceptionDocumentTransmissionDocumentSerializer(reception_document)
                return Response(reception_message_serializer.data, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class ReceptionDocumentEnvoi(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request):
        reception_documents = get_reception_docupment(request)
        if isinstance(reception_documents, Response):
            return reception_documents
        if "circuits" in request.data and len(request.data["circuits"])>0:
            thread_envoi_message = threading.Thread(target=envoi_reception_document, args=(reception_documents, request.data["circuits"]))
        else:
             thread_envoi_message = threading.Thread(target=envoi_reception_document, args=(reception_documents,))
        thread_envoi_message.start()
        return Response({"reponse": "envoi en cours"}, status=status.HTTP_200_OK)

def get_reception_docupment(request):
    query_data = request.query_params
    data = request.data
    if "filtre" in query_data:
        kwargs = {}
        if "ids" in data and len(data["ids"])>0:
            reception_documents = ReceptionDocument.objects.filter(id__in=data["ids"]).prefetch_related("circuit").order_by("-created_at")
        elif query_data["filtre"] == "date" and "date_debut" in data and "date_fin" in data and "circuit" in data\
             and "transmission" in data:
            kwargs["circuit"] = data["circuit"]
            try:
                date_debut = datetime.strptime(data["date_debut"], "%Y-%m-%dT%H:%M").replace(second=0, microsecond=0,tzinfo=tz.utc)
                date_fin = datetime.strptime(data["date_fin"], "%Y-%m-%dT%H:%M").replace(second=59, microsecond=999999, tzinfo=tz.utc)
            except:
                return Response({"erreur": "Format des dates incorrecte"}, status=status.HTTP_400_BAD_REQUEST)
            if data["transmission"] == "rx":
                kwargs["created_at__range"] = (date_debut, date_fin)
                if "fichier" in data:
                    kwargs["nom__regex"] = "^" + data["fichier"].replace("/",".").replace("*",".*")
                reception_documents = ReceptionDocument.objects.filter(**kwargs).prefetch_related("circuit").order_by("-created_at")
            elif data["transmission"] == "tx":
                kwargs["document__created_at__range"] = (date_debut, date_fin)
                if "fichier" in data:
                    kwargs["document__nom__regex"] = data["fichier"].replace("/",".")
                    kwargs["document__nom__regex"] = "^" + kwargs["document__nom__regex"].replace("*",".*")  + "$"
                transmission_documents = TransmissionDocument.objects.filter(**kwargs).select_related("document").prefetch_related("document__circuit").order_by("-document__created_at")
                reception_documents = [document.document for document in transmission_documents]
            else:
                return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)
        elif query_data["filtre"] == "fichier" and "fichier" in data and "date_debut" in data and "date_fin" in data\
            and "dernier_recu" in data:
            kwargs["nom__regex"] = data["fichier"].replace("/",".")
            kwargs["nom__regex"] = "^" + kwargs["nom__regex"].replace("*",".*") + "$"
            try:
                date_debut = datetime.strptime(data["date_debut"], "%Y-%m-%dT%H:%M").replace(hour=0, minute=0, second=0, microsecond=0,tzinfo=tz.utc)
                date_fin = datetime.strptime(data["date_fin"], "%Y-%m-%dT%H:%M").replace(hour=23, minute=59, second=59, microsecond=999999,tzinfo=tz.utc)
            except:
                return Response({"erreur": "format des dates incorrecte"}, status=status.HTTP_400_BAD_REQUEST)
            kwargs["created_at__range"] = (date_debut, date_fin)
            reception_documents = ReceptionDocument.objects.filter(**kwargs).prefetch_related("circuit").order_by("-created_at")
            if data["dernier_recu"]:
                reception_documents = reception_documents[:1]
        elif query_data["filtre"] == "csn" and "csn_debut" in data and "csn_fin" in data and "date_debut" in data and "date_fin" in data\
             and "circuit" in data and 'taille_csn' in data and "transmission" in data:
            try:
                csn_debut = int(data["csn_debut"])
                csn_fin = int(data["csn_fin"])
            except:
                return Response({"erreur": "format csn incorrecte"}, status=status.HTTP_400_BAD_REQUEST)
            list_csn = []
            for csn in range(csn_debut, csn_fin + 1):
                list_csn.append(str(csn).zfill(data['taille_csn']))
            # regex = r"(?=("+'|'.join(list_csn)+r"))"
            regex = r"^(" + "|".join(list_csn) + r")$"
            kwargs["csn__regex"] = regex
            try:
                date_debut = datetime.strptime(data["date_debut"], "%Y-%m-%dT%H:%M").replace(hour=0 , minute=0, second=0, microsecond=0, tzinfo=tz.utc)
                date_fin = datetime.strptime(data["date_fin"], "%Y-%m-%dT%H:%M").replace(hour=23 , minute=59, second=59, microsecond=999999, tzinfo=tz.utc)
            except:
                return Response({"erreur": "format des dates incorrecte"}, status=status.HTTP_400_BAD_REQUEST)
            kwargs["circuit"] = data["circuit"]
            if data["transmission"] == "rx":
                reception_documents = ReceptionDocument.objects.filter(**kwargs).prefetch_related("circuit").order_by("-created_at")
            elif data["transmission"] == "tx":
                transmission_documents = TransmissionDocument.objects.filter(**kwargs).select_related("document").prefetch_related("document__circuit").order_by("-document__created_at")
                reception_documents = [document.document for document in transmission_documents]
            else:
                return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response({"erreur": "filtre inconnu ou données manquantes"}, status=status.HTTP_400_BAD_REQUEST)
        return reception_documents
    return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

def envoi_reception_document(documents, circuits_ids=[]):
    fichier_a_envoyer = [{
        "id": document.id,
        "nom": document.nom,
        "chemin": document.chemin,
        "circuit": document.circuit,
    } for document in documents]
    if len(circuits_ids) == 0:
        circuits = Circuit.objects.all().exclude(
            Q(type_circuit="gts")|
            Q(mode_voie="reception")|
            Q(type_voie="telechargement_http")|
            Q(type_voie="telechargement_ftp")).prefetch_related(
                Prefetch("voieftp", to_attr="voie_ftp"),
                Prefetch("voiehttp", to_attr="voie_http"),
                Prefetch("voiesocket", to_attr="voie_socket"),
                Prefetch("voieemail", queryset=VoieEmail.objects.all().prefetch_related(Prefetch("contactemail_set", to_attr="emails")),
                    to_attr="voie_email"),
            "routage",
            )
        for fichier in fichier_a_envoyer:
            routage_fichier(fichier, circuits, True)
    else:
        circuits = Circuit.objects.filter(id__in=circuits_ids).exclude(
            Q(type_circuit="gts")|
            Q(mode_voie="reception")|
            Q(type_voie="telechargement_http")|
            Q(type_voie="telechargement_ftp")).prefetch_related(
                # Prefetch("voieftp", to_attr="voie_ftp"),
                # Prefetch("voiehttp", to_attr="voie_http"),
                # Prefetch("voiesocket", to_attr="voie_socket"),
                # Prefetch("voieemail", queryset=VoieEmail.objects.all().prefetch_related(Prefetch("contactemail_set", to_attr="emails")),
                #     to_attr="voie_email"),
            "routage",
            )
        for fichier in fichier_a_envoyer:
            for circuit in circuits:
                envoi_fichier(fichier, circuit, 1, True)
