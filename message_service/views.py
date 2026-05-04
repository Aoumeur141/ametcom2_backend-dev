from django.core.paginator import Paginator
from django.db.models import Prefetch
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from ametcom2_backend.settings import FICHIER_ARCHIVE
from ametcom2_backend.permissions import *
from utils.ttaaii_type import get_ttaaii_type_fichier
from message_service.models import MessageService
from message_service.serializers import MessageServiceSerializer, MessageServiceGetSerializer
from entete_message.serializers import EnteteMessageTransmissionMessageSerializer
from pybufrkit.decoder import Decoder
from pybufrkit.renderer import FlatTextRenderer
from wand.image import Image
import pygrib, re, uuid, os

class MessageServiceList(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request, elmbypage=10, numpage=1):
        query_data = request.query_params
        if "filtre" in query_data:
            if query_data["filtre"] == "non_acquitte":
                messages_service = MessageService.objects.filter(acquitte=False).order_by("-created_at")
            elif query_data["filtre"] == "acquitte":
                messages_service = MessageService.objects.filter(acquitte=True).order_by('-created_at')
            elif query_data["filtre"] == "tout":
                messages_service = MessageService.objects.all().order_by('-created_at')
            else:
                return Response({"erreur": "filtre inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                paginator = Paginator(messages_service, elmbypage)
                page = paginator.page(numpage)
            except:
                return Response({"reponse": 'aucun élément trouvé'}, status=status.HTTP_204_NO_CONTENT)
            serializer = MessageServiceGetSerializer(page, many=True)
            return Response({'elements':serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                            'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)

class MessageServiceDetails(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request, pk):
        data = request.query_params
        
        if "affichage" in data:
            if data["affichage"] == "contenu":
                try:
                    message_service = MessageService.objects.select_related("message").get(id=pk)
                except MessageService.DoesNotExist:
                    return Response({"erreur": "aucun élément trouvé"}, status=status.HTTP_404_NOT_FOUND)
                message_service_serializer = MessageServiceGetSerializer(message_service)
                if message_service_serializer.data["message"]["binaire"]:
                    type_fichier = get_ttaaii_type_fichier(message_service_serializer.data["message"]["entete"][0:2])
                    if type_fichier == "grib":
                        try:
                            grbs = pygrib.open(
                                FICHIER_ARCHIVE + message_service_serializer.data["message"]["chemin_fichier"]).select()
                        except:
                            return Response({"erreur": "contenu introuvable"}, status=status.HTTP_404_NOT_FOUND)
                        try:
                            grib_keys = grbs[0].keys()
                            contenu = {
                                "type": "text",
                                "content": ""
                            }
                            for grb in grbs:
                                for attribut in grib_keys:
                                    if "values" in attribut:
                                        continue
                                    contenu["content"] = contenu["content"] + \
                                        attribut + " " + str(grb[attribut])
                        except:
                            return Response({"erreur": "erreur lors de la récupération du contenu"}, status=status.HTTP_400_BAD_REQUEST)
                        return Response(contenu, status=status.HTTP_200_OK)
                    elif type_fichier == "bufr":
                        try:
                            decoder = Decoder()
                            with open(FICHIER_ARCHIVE + message_service_serializer.data["message"]["chemin_fichier"], 'rb') as input_file:
                                bufr_message = decoder.process(
                                    input_file.read())
                            contenu = {
                                "type": "text",
                                "content": FlatTextRenderer().render(bufr_message).split("\n")
                            }
                            contenu["content"] = "\n".join(
                                contenu["content"][1:])
                        except:
                            return Response({"erreur": "contenu introuvable"}, status=status.HTTP_404_NOT_FOUND)
                        return Response(contenu, status=status.HTTP_200_OK)
                    elif type_fichier == "autre":
                        try:
                            with open(FICHIER_ARCHIVE + message_service_serializer.data["message"]["chemin_fichier"], "rb") as input_file:
                                fichier = input_file.read()
                        except:
                            return Response({"erreur": "erreur lors de la récupération du contenu"}, status=status.HTTP_404_NOT_FOUND)
                        if re.search(b"PNG", fichier):
                            try:
                                index = fichier.index(b"\x89PNG")
                                contenu = fichier[index:]
                                contenu = contenu.decode(encoding="ISO-8859-1")
                                return Response({"type": "img", "content": contenu}, status=status.HTTP_200_OK)
                            except:
                                return Response({"erreur": "erreur lors de la récupération du contenu"}, status=status.HTTP_400_BAD_REQUEST)
                        elif re.search(b"DFAX", fichier):
                            nom_fichier_temp = str(uuid.uuid4())
                            try:
                                os.system('fax2tiff -M -o ' + nom_fichier_temp + ' ' +
                                          FICHIER_ARCHIVE + message_service_serializer.data["message"]["chemin_fichier"])
                            except:
                                return Response({"erreur": "erreur lors de la récupération du contenu"}, status=status.HTTP_400_BAD_REQUEST)
                            with Image(filename=nom_fichier_temp) as Sampleimg:
                                Sampleimg.format = 'png'
                                Sampleimg.save(filename=nom_fichier_temp)
                            with open(nom_fichier_temp, "rb") as input_file:
                                contenu = input_file.read()
                                contenu = contenu.decode(encoding="ISO-8859-1")
                            os.remove(nom_fichier_temp)
                            return Response({"type": "img", "content": contenu}, status=status.HTTP_200_OK)
                        else:
                            return Response({"type": "text", "content": fichier.decode('ISO-8859-1')}, status=status.HTTP_200_OK)
                else:
                    if message_service_serializer.data["message"]["contenu"]:
                        return Response(
                            {"type": "text",
                                "content": message_service_serializer.data["message"]["contenu"]},
                            status=status.HTTP_200_OK
                        )
                    else:
                        return Response(
                            {"type": "text", "content": "contenu introuvable"},
                            status=status.HTTP_200_OK
                        )
            elif data["affichage"] == "journal":
                try:
                    message_service = MessageService.objects.select_related("message").prefetch_related(
                        Prefetch("message__transmissionmessage_set", to_attr="message__transmission_messages")
                    ).get(id=pk)
                except MessageService.DoesNotExist:
                    return Response({"erreur": "element introuvable"}, status=status.HTTP_404_NOT_FOUND)
                entete_message_serializer = EnteteMessageTransmissionMessageSerializer(message_service.message)
                return Response(entete_message_serializer.data, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class MessageServiceAcquitter(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def delete(self, request, pk):
        try:
            message_service = MessageService.objects.get(id=pk)
            data = {
                "acquitte": True
            }
            message_service_serializer = MessageServiceSerializer(message_service, data=data, partial=True)
            if message_service_serializer.is_valid():
                message_service_serializer.save()
                return Response({"reponse": "message service acquitté avec succès"}, status=status.HTTP_200_OK)
            else:
                return Response(message_service_serializer.errors, status=status.HTTP_404_NOT_FOUND)
        except MessageService.DoesNotExist:
            return Response({"erreur": "aucun élément trouvé"}, status=status.HTTP_404_NOT_FOUND)

class MessageServiceCount(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request):
        messages_service_count = MessageService.objects.filter(acquitte=False).count()
        return Response({"message_service_count": messages_service_count}, status=status.HTTP_200_OK)

class MessageServiceAcquitterAll(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def delete(self, request):
        MessageService.objects.filter(acquitte=False).update(acquitte=True)
        return Response({"reponse": "messages de service acquittés avec succès"}, status=status.HTTP_200_OK)