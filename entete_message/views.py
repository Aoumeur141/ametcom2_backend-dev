from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Prefetch
from django.db.models import Q
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from ametcom2_backend.permissions import *
from ametcom2_backend.settings import FICHIER_ARCHIVE, MEDIA, MEDIA_LINK
from entete_message.models import EnteteMessage
from entete_message.serializers import EnteteMessageSetSerializer,\
    EnteteMessageTransmissionMessageSerializer,\
    EnteteMessageCircuitSerializer
from transmission_message.models import TransmissionMessage
from circuit.models import Circuit
from ttaaii.models import TTAAii
from station.models import Station
from core.models import User
from compilation.compilation_all_messages import create_RR_compilation
from utils.ttaaii_type import get_ttaaii_type_fichier
from utils.traitement_messages import routage_message, message_validator, api_control_production, save_observations, envoi_new_message
from utils.envoi_message import transmission_compilation #, envoi_message
from datetime import date,datetime,timedelta, timezone as tz
from pybufrkit.decoder import Decoder
from pybufrkit.renderer import FlatTextRenderer
from wand.image import Image
import pygrib, re, uuid, os, threading, xmltodict, csv
from utils.conversion_message import convert_message_tac

class EnteteMessageFiltre(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, elmbypage=10, numpage=1):
        entete_messages = get_entete_messages(request)
        if isinstance(entete_messages, Response):
            return entete_messages
        try:
            paginator = Paginator(entete_messages, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        entete_message_serializer = EnteteMessageCircuitSerializer(
            page, many=True)
        return Response({'elements': entete_message_serializer.data, 'nb_elements': paginator.count, 'nb_pages': paginator.num_pages, 'num_page': numpage,
                         'elm_by_page': elmbypage, 'page_has_next': page.has_next(), 'page_has_previous': page.has_previous()}, status=status.HTTP_200_OK)

class EnteteMessageContenu(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, pk):
        data = request.query_params
        if "affichage" in data:
            if data["affichage"] == "contenu":
                try:
                    entete_message = EnteteMessage.objects.get(id=pk)
                except EnteteMessage.DoesNotExist:
                    return Response({"erreur": "element introuvable"}, status=status.HTTP_404_NOT_FOUND)
                entete_message_serializer = EnteteMessageSetSerializer(
                    entete_message)
                if entete_message_serializer.data["binaire"]:
                    type_fichier = get_ttaaii_type_fichier(
                        entete_message_serializer.data["entete"][0:2])
                    if type_fichier == "grib":
                        try:
                            grbs = pygrib.open(
                                FICHIER_ARCHIVE + entete_message_serializer.data["chemin_fichier"]).select()
                        except:
                            return Response({"type": "text", "content": "Aucun contenu trouvé"}, status=status.HTTP_200_OK)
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
                            return Response({"type": "text", "content": "erreur de lecture de fichier grib"}, status=status.HTTP_200_OK)
                        return Response(contenu, status=status.HTTP_200_OK)
                    elif type_fichier == "bufr":
                        contenu_fichier = "Aucun contenu trouvé"
                        try:
                            decoder = Decoder()
                            with open(FICHIER_ARCHIVE + entete_message_serializer.data["chemin_fichier"], 'rb') as input_file:
                                contenu_fichier = input_file.read()
                                bufr_message = decoder.process(
                                    contenu_fichier)
                            contenu = {
                                "type": "text",
                                "content": FlatTextRenderer().render(bufr_message).split("\n")
                            }
                            contenu["content"] = "\n".join(
                                contenu["content"][1:])
                        except:
                            return Response({"type": "text", "content": contenu_fichier}, status=status.HTTP_200_OK)
                        return Response(contenu, status=status.HTTP_200_OK)
                    elif type_fichier == "autre":
                        try:
                            with open(FICHIER_ARCHIVE + entete_message_serializer.data["chemin_fichier"], "rb") as input_file:
                                fichier = input_file.read()
                        except:
                            return Response({"erreur": "erreur lors de la récupération du contenu"}, status=status.HTTP_404_NOT_FOUND)
                        if re.search(b"xml", fichier):
                            fichier = re.sub(b"^[A-Z]{4}[0-9]{2} [A-Z]{4} [0-9]{6}( [A-Z]{3})?\r\r\n", b"", fichier)
                            try:
                                contenu = xmltodict.parse(fichier)
                                return Response({"type": "json", "content": contenu}, status=status.HTTP_200_OK)
                            except:
                                return Response({"erreur": "erreur lors de la récupération du contenu"}, status=status.HTTP_400_BAD_REQUEST)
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
                                          FICHIER_ARCHIVE + entete_message_serializer.data["chemin_fichier"])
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
                    if entete_message_serializer.data["contenu"]:
                        return Response(
                            {"type": "text",
                                "content": entete_message_serializer.data["contenu"]},
                            status=status.HTTP_200_OK
                        )
                    else:
                        return Response(
                            {"type": "text", "content": "contenu introuvable"},
                            status=status.HTTP_200_OK
                        )
            elif data["affichage"] == "journal":
                try:
                    entete_message = EnteteMessage.objects.prefetch_related(
                        Prefetch("transmissionmessage_set",
                                 to_attr="transmission_messages")
                    ).get(id=pk)
                except EnteteMessage.DoesNotExist:
                    return Response({"erreur": "element introuvable"}, status=status.HTTP_404_NOT_FOUND)
                entete_message_serializer = EnteteMessageTransmissionMessageSerializer(
                    entete_message)
                return Response(entete_message_serializer.data, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class EnteteMessageEnvoi(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request):
        entete_messages = get_entete_messages(request)
        if isinstance(entete_messages, Response):
            return entete_messages
        if "circuits" in request.data and len(request.data["circuits"]) > 0:
            thread_envoi_message = threading.Thread(
                target=envoi_entete_message, args=(entete_messages, request.data["circuits"]))
        else:
            thread_envoi_message = threading.Thread(
                target=envoi_entete_message, args=(entete_messages, ))
        thread_envoi_message.start()
        return Response({"reponse": "envoi en cours"}, status=status.HTTP_200_OK)

def get_entete_messages(request):
    query_data = request.query_params
    data = request.data
    if "filtre" in query_data:
        kwargs = {}
        if "ids" in data and len(data["ids"]) > 0:
            entete_messages = EnteteMessage.objects.filter(
                id__in=data["ids"]).prefetch_related("circuit").order_by("-created_at")
        elif query_data["filtre"] == "date" and "date_debut" in data and "date_fin" in data and "circuit" in data\
                and "transmission" in data:
            try:
                date_debut = datetime.strptime(
                    data["date_debut"], "%Y-%m-%dT%H:%M").replace(second=0, microsecond=0, tzinfo=tz.utc)
                date_fin = datetime.strptime(
                    data["date_fin"], "%Y-%m-%dT%H:%M").replace(second=59, microsecond=999999, tzinfo=tz.utc)
            except:
                return Response({"erreur": "format des dates incorrecte"}, status=status.HTTP_400_BAD_REQUEST)
            if data["circuit"] == "AMETCOM":
                kwargs["creation_ametcom"] = True
            elif data["circuit"] == "corrections":
                kwargs["valide"] = False
            else:
                kwargs["circuit"] = data["circuit"]
            if data["transmission"] == "rx":
                kwargs["created_at__range"] = (date_debut, date_fin)
                if "ttaaii" in data and data["ttaaii"] != "":
                    kwargs["entete__regex"] = "^" + \
                        data["ttaaii"].replace("/", ".") + ".*"
                entete_messages = EnteteMessage.objects.filter(
                    **kwargs).prefetch_related("circuit").order_by("-created_at")
            elif data["transmission"] == "tx":
                kwargs["message__created_at__range"] = (date_debut, date_fin)
                if "ttaaii" in data:
                    kwargs["message__entete__regex"] = "^" + \
                        data["ttaaii"].replace("/", ".") + ".*"
                transmission_message = TransmissionMessage.objects.filter(
                    **kwargs).values("message")
                transmission_message = [id["message"]
                                        for id in transmission_message]
                entete_messages = EnteteMessage.objects.filter(
                    id__in=transmission_message).prefetch_related("circuit").order_by("-created_at")
            else:
                return Response({"erreur": "type de transmission inconnu"}, status=status.HTTP_400_BAD_REQUEST)
        elif query_data["filtre"] == "entete" and "ttaaii" in data and "cccc" in data and "hhmm" in data and "date_debut" in data\
                and "date_fin" in data and "dernier_recu" in data:
            try:
                date_debut = datetime.strptime(
                    data["date_debut"], "%Y-%m-%dT%H:%M").replace(hour=0 , minute=0, second=0, microsecond=0, tzinfo=tz.utc)
                date_fin = datetime.strptime(
                    data["date_fin"], "%Y-%m-%dT%H:%M").replace(hour=23 , minute=59, second=59, microsecond=999999, tzinfo=tz.utc)
            except:
                return Response({"erreur": "format des dates incorrecte"}, status=status.HTTP_400_BAD_REQUEST)
            kwargs["date__range"] = (date_debut, date_fin)
            ttaaii = data["ttaaii"].replace("/", ".")
            regex = "^" + ttaaii + " "
            if data["cccc"] != "":
                cccc = data["cccc"].replace("/", ".")
                regex = regex + cccc + " "
            if data["hhmm"] != "":
                hhmm = ".." + data["hhmm"].replace("/", ".")
                regex = regex + hhmm + ".*"
            kwargs["entete__regex"] = regex
            entete_messages = EnteteMessage.objects.filter(
                **kwargs).prefetch_related("circuit").order_by("-created_at")
            if data["dernier_recu"]:
                entete_messages = entete_messages[:1]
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
                date_debut = datetime.strptime(
                    data["date_debut"], "%Y-%m-%dT%H:%M").replace(second=0, microsecond=0, tzinfo=tz.utc)
                date_fin = datetime.strptime(
                    data["date_fin"], "%Y-%m-%dT%H:%M").replace(second=59, microsecond=999999, tzinfo=tz.utc)
            except:
                return Response({"erreur": "format des dates incorrecte"}, status=status.HTTP_400_BAD_REQUEST)
            if data["circuit"] == "AMETCOM":
                kwargs["creation_ametcom"] = True
            elif data["circuit"] == "corrections":
                kwargs["valide"] = False
            else:
                kwargs["circuit"] = data["circuit"]
            if data["transmission"] == "rx":
                entete_messages = EnteteMessage.objects.filter(
                    **kwargs).prefetch_related("circuit").order_by("-created_at")
            elif data["transmission"] == "tx":
                transmission_message = TransmissionMessage.objects.filter(
                    **kwargs).values("message")
                transmission_message = [id["message"]
                                        for id in transmission_message]
                entete_messages = EnteteMessage.objects.filter(
                    id__in=transmission_message).prefetch_related("circuit").order_by("-created_at")
            else:
                return Response({"erreur": "type de transmission inconnu"}, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response({"erreur": "filtre inconnu ou données manquantes"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = User.objects.prefetch_related(
                "ttaaii").get(email=request.user)
        except User.DoesNotExist:
            return Response({"erreur": "utilisteur introuvable"}, status=status.HTTP_400_BAD_REQUEST)
        if user.is_station:
            users_ttaaii = ["xxxx.*"]
            for ttaaii in user.ttaaii.all():
                users_ttaaii.append(ttaaii.expression.replace("/", "."))
            entete_messages = entete_messages.filter(
                entete__regex="^("+"|".join(users_ttaaii)+")")
        return entete_messages
    return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

def envoi_entete_message(messages, circuits_ids=[]):
    messages_a_envoyer = []
    for message in messages:
        message_a_envoyer = {
            "id": message.id,
            "binaire": message.binaire,
            "entete": message.entete,
            "circuit": message.circuit,
            "priorite": 1,
        }
        if message.binaire:
            try:
                with open(FICHIER_ARCHIVE + message.chemin_fichier, "rb") as input_file:
                    message_a_envoyer["contenu"] = input_file.read()
            except:
                print("envoi entête message: fichier introuvable", flush=True)
                continue
        elif message.contenu:
            message_a_envoyer["contenu"] = message.contenu.encode("ISO-8859-1")
        else:
            continue
        messages_a_envoyer.append(message_a_envoyer)
    if len(circuits_ids) == 0:
        circuits = Circuit.objects.all().exclude(
            Q(type_circuit="fichier") |
            Q(mode_voie="reception") |
            Q(type_voie="telechargement_http") |
            Q(type_voie="telechargement_ftp")).prefetch_related(
            "routage",
        )
        list_ttaaii_correction_duplication = TTAAii.objects.all()
        compiled_regexes = {}
        or_condition = Q()
        or_condition2 = Q()
        messageExpressionDict = {}
        for message in messages_a_envoyer:
            for ttaaii in list_ttaaii_correction_duplication:
                if ttaaii.expression2 not in compiled_regexes:
                    compiled_regexes[ttaaii.expression2] = re.compile(ttaaii.expression2)
                if compiled_regexes[ttaaii.expression2].search(message['entete']):
                    or_condition |= Q(expression2=ttaaii.expression2)
                    or_condition2 |= Q(routage__expression2=ttaaii.expression2)
                    if ttaaii.expression2 in messageExpressionDict:
                        messageExpressionDict[ttaaii.expression2].append(message)
                    else:
                        messageExpressionDict[ttaaii.expression2] = [message]

        matching_rows = []
        ttaaii_non_routes = {}
        if or_condition != Q():
            matching_rows = TTAAii.objects.filter(or_condition).prefetch_related(Prefetch("circuit_set", to_attr="circuits"))
            matching_circuits = Circuit.objects.filter(or_condition2).prefetch_related(Prefetch("routage", queryset=TTAAii.objects.filter(or_condition)))
            for cir in matching_circuits:
                ttaaii_non_routes[cir.id] = [item for item in matching_rows if item not in cir.routage.all()]
            myThread = threading.Thread(target=envoi_new_message, args=(messageExpressionDict, matching_rows, ttaaii_non_routes, compiled_regexes, None, False))
            myThread.start()
        #routage_message(messages_a_envoyer, circuits, True)
        # for message in messages_a_envoyer:
        #     routage_message(message, circuits, True)
    else:
        circuits = Circuit.objects.filter(id__in=circuits_ids).exclude(
            Q(type_circuit="fichier") |
            Q(mode_voie="reception") |
            Q(type_voie="telechargement_http") |
            Q(type_voie="telechargement_ftp")).prefetch_related(
            "routage",
        )
        routage_message(messages_a_envoyer, circuits, True)
        # for message in messages_a_envoyer:
        #     for circuit in circuits:
        #         envoi_message(message, circuit, True)

class EnteteMessageCorrectionListe(APIView):
    permission_classes = [IsAdminUser | IsConfigPermission | IsUserPermission]

    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        if 'entete' in params:
            entete_messages = EnteteMessage.objects.filter(valide=False, acquitte=False, entete__istartswith=params['entete'],duplique=False).order_by(
                "-created_at")
        else:
            entete_messages = EnteteMessage.objects.filter(valide=False, acquitte=False,duplique=False).order_by(
                "-created_at")
        try:
            paginator = Paginator(entete_messages, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        entete_message_serializer = EnteteMessageCircuitSerializer(page, many=True)
        return Response({'elements': entete_message_serializer.data, 'nb_elements': paginator.count, 'nb_pages': paginator.num_pages, 'num_page': numpage,
                         'elm_by_page': elmbypage, 'page_has_next': page.has_next(), 'page_has_previous': page.has_previous()}, status=status.HTTP_200_OK)

class EnteteMessageCorrectionCount(APIView):
    permission_classes = [IsAdminUser | IsConfigPermission | IsUserPermission]
    def get(self, request):
        correction_count = EnteteMessage.objects.filter(valide=False, acquitte=False,duplique=False).count()
        return Response({"correction_count": correction_count}, status=status.HTTP_200_OK)

class EnteteMessageAcquitte(APIView):
    permission_classes = [IsAdminUser | IsConfigPermission | IsUserPermission]

    def get(self, request, pk):
        EnteteMessage.objects.filter(id=pk).update(acquitte=True)
        return Response({"reponse": "message acquitte avec succès"}, status=status.HTTP_200_OK)


class EnteteMessagesAcquitte(APIView):
    permission_classes = [IsAdminUser | IsConfigPermission | IsUserPermission]

    def post(self, request):
        data = request.data
        if "ids" in data:
            EnteteMessage.objects.filter(
                id__in=data["ids"]).update(acquitte=True)
            return Response({"reponse": "message acquitte avec succès"}, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class EnteteMessageObservation(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        entete_messages = get_entete_messages_observation(request)
        if isinstance(entete_messages, Response):
            return entete_messages
        entete_messages = EnteteMessageSetSerializer(
            entete_messages, many=True)
        resp = []
        for msg in entete_messages.data:
            if msg["binaire"]:
                type_fichier = get_ttaaii_type_fichier(msg["entete"][0:2])
                if type_fichier == "bufr":
                    try:
                        decoder = Decoder()
                        with open(FICHIER_ARCHIVE + msg["chemin_fichier"], 'rb') as input_file:
                            bufr_message = decoder.process(input_file.read())
                        contenu = {
                            "id": msg["id"],
                            "contenu": FlatTextRenderer().render(bufr_message)
                        }
                        resp.append(contenu)
                    except Exception:
                        return Response({"erreur": "contenu introuvable"}, status=status.HTTP_404_NOT_FOUND)
                else:
                    return Response({"erreur": "contenu non correspondant à un message d'observation"}, status=status.HTTP_200_OK)
            else:
                resp.append({"id": msg["id"], "contenu": msg["contenu"]})
        return Response(resp, status=status.HTTP_200_OK)

def get_entete_messages_observation(request):
    data = request.data
    kwargs = {}
    if "typeMessages" in data and "stations" in data and "date" in data and "hhmm" in data:
        typeMessages = "|".join(data["typeMessages"])
        stations = "|".join(data["stations"])
        stations = stations.replace("/", ".")
        hh, mm = data["hhmm"].split(":")
        try:
            kwargs["date"] = datetime.strptime(data["date"], "%Y-%m-%d %H:%M:%S").replace(
                hour=int(hh), minute=int(mm), second=0, microsecond=0, tzinfo=tz.utc)
            dd = str(kwargs["date"].day)
        except:
            return Response({"erreur": "format des dates incorrect"}, status=status.HTTP_400_BAD_REQUEST)

        kwargs["entete__regex"] = "^(" + typeMessages + \
            ").... (" + stations + ").*" + dd + hh + mm + ".*"
        entete_messages = EnteteMessage.objects.filter(
            **kwargs).order_by("-date")
        last_entete_messages = []
        kwargs = {}
        for station in data["stations"]:
            kwargs["entete__regex"] = ".*" + station + ".*"
            station_msg = entete_messages.filter(**kwargs)
            if station_msg:
                last_entete_messages.append(station_msg[0])
        return last_entete_messages
    else:
        return Response({"erreur": "Données manquantes"}, status=status.HTTP_400_BAD_REQUEST)

class EnteteMessageObservationAttendues(APIView):
    permission_classes = [IsAdminUser | IsConfigPermission | IsUserPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        if "date_debut" in params and "date_fin" in params and "typeMessages" in params and "stations":
            try:
                date_debut = datetime.strptime(
                    params["date_debut"], "%Y-%m-%d %H:%M:%S").replace(microsecond=0, tzinfo=tz.utc)
                date_fin = datetime.strptime(
                    params["date_fin"], "%Y-%m-%d %H:%M:%S").replace(microsecond=999999, tzinfo=tz.utc)
            except:
                return Response({"erreur": "format de date inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            entete_messages = EnteteMessage.objects.filter(
                entete__regex="^(" + "|".join(params["typeMessages"].split(
                    ",")) + ").... (" + "|".join(params["stations"].split(",")) + ").*",
                created_at__range=(date_debut, date_fin)
            ).order_by("-created_at")
            try:
                paginator = Paginator(entete_messages, elmbypage)
                page = paginator.page(numpage)
            except:
                return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
            entete_message_seralizer = EnteteMessageSetSerializer(
                page.object_list, many=True)
            return Response({'elements': entete_message_seralizer.data, 'nb_elements': paginator.count, 'nb_pages': paginator.num_pages, 'num_page': numpage,
                             'elm_by_page': elmbypage, 'page_has_next': page.has_next(), 'page_has_previous': page.has_previous()}, status=status.HTTP_200_OK)

class ControleCatalogue(APIView):
    permission_classes = [IsAdminUser | IsConfigPermission | IsUserPermission]

    def get(self, request, elmbypage, numpage):
        params = request.query_params
        if "date_debut" in params and "date_fin" in params:
            try:
                date_debut = datetime.strptime(
                    params["date_debut"], "%Y-%m-%d %H:%M:%S").replace(microsecond=0, tzinfo=tz.utc)
                date_fin = datetime.strptime(
                    params["date_fin"], "%Y-%m-%d %H:%M:%S").replace(microsecond=999999, tzinfo=tz.utc)
            except:
                return Response({"erreur": "format de date inconnu"})
            ttaaiis = TTAAii.objects.all().order_by("expression")
            entete_messages = EnteteMessage.objects.filter(
                created_at__range=(date_debut, date_fin))#.distinct('entete')
            try:
                paginator = Paginator(ttaaiis, elmbypage)
                pages = paginator.page(numpage)
            except:
                return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
            catalogue = []
            for ttaaii in pages.object_list:
                trouve = False
                for entete_message in entete_messages:
                    if re.search("^"+ttaaii.expression, entete_message.entete):
                        trouve = True
                        break
                if not trouve:
                    catalogue.append({
                        "id": str(ttaaii.id),
                        "entete": ttaaii.ttaaii + " " + ttaaii.cccc,
                        "volume_c": ttaaii.volume_c
                    })
            return Response({'elements': catalogue, 'nb_elements': paginator.count, 'nb_pages': paginator.num_pages, 'num_page': numpage,
                             'elm_by_page': elmbypage, 'page_has_next': pages.has_next(), 'page_has_previous': pages.has_previous()}, status=status.HTTP_200_OK)
        return Response({"erreur": "requete mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class StatistiquesRQM(APIView):
    permission_classes = [IsAdminUser | IsConfigPermission | IsUserPermission]

    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        if "date_debut" in params and "date_fin" in params:
            stations = Station.objects.all().order_by("code_oaci")
            try:
                paginator = Paginator(stations, elmbypage)
                page = paginator.page(numpage)
            except:
                return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
            try:
                date_debut = datetime.strptime(
                    params["date_debut"], "%Y-%m-%d %H:%M:%S").replace(microsecond=0, tzinfo=tz.utc)
                date_fin = datetime.strptime(
                    params["date_fin"], "%Y-%m-%d %H:%M:%S").replace(microsecond=999999, tzinfo=tz.utc)
            except:
                return Response({"erreur": "format de date inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            stations_list = []
            for station in page.object_list:
                if station.code_oaci:
                    stations_list.append(station.code_oaci)
            entete_messages = EnteteMessage.objects.filter(
                entete__regex="^(BMDA01|BIDA01) (" +
                "|".join(stations_list)+").*",
                date__range=(date_debut, date_fin)
            )
            stations = {station: {"total": 0, "SA": 0, "SP": 0, "SM": 0, "SI": 0, "SN": 0, "US": 0, "UK": 0,
                                  "UL": 0, "UE": 0, "CS": 0, "CX": 0, "FC": 0, "FT": 0, "WS": 0} for station in stations_list}
            for message in entete_messages:
                matcher_station = re.search(
                    "[A-Z]{4}[0-9]{2} ([A-Z]{4}).*", message.entete)
                if matcher_station:
                    if message.binaire:
                        try:
                            with open(FICHIER_ARCHIVE + message.chemin_fichier, "r", encoding="ISO-8859-1") as input_file:
                                contenu = input_file.read()
                        except:
                            contenu = "contenu introuvable"
                    elif message.contenu:
                        contenu = message.contenu
                    else:
                        contenu = "contenu introuvable"
                    for line in contenu.split("\n"):
                        matcher_entete = re.search(
                            "([A-Z]{2})[A-Z]{2}[0-9]{2} ([A-Z]{4}) [0-9]{6}", line)
                        if matcher_entete and matcher_entete.group(1) != "BI" and matcher_entete.group(1) != "BM":
                            if matcher_entete.group(1) in stations[matcher_station.group(1)]:
                                stations[matcher_station.group(1)][matcher_entete.group(
                                    1)] = stations[matcher_station.group(1)][matcher_entete.group(1)] + 1
                            stations[matcher_station.group(
                                1)]["total"] = stations[matcher_station.group(1)]["total"] + 1
            data_to_return = []
            for station in stations:
                stat = {
                    "station": station,
                }
                for data in stations[station]:
                    stat[data] = stations[station][data]
                data_to_return.append(stat)
            return Response(data_to_return, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class CorrectionMessage(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    # permission_classes = [AllowAny]

    def get(self, request, pk):
        try:
            entete_message = EnteteMessage.objects.get(id=pk)
            # .replace("\n\n", "\r\r\n")
            list_ttaaii_correction = TTAAii.objects.filter(corriger=True)
            modified_content, list_err, ttaaii_exists = message_validator(
                entete_message.entete, entete_message.contenu, entete_message.date,list_ttaaii_correction, True)
            rsps = {
                "contenu": modified_content,
                "erreurs": list_err,
            }
            return Response(rsps, status=status.HTTP_200_OK)
        except Exception as e:
            print(e)
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, pk):
        data = request.data
        params = request.query_params
        yesterday = datetime.utcnow().replace(hour=0,minute=0,second=0,microsecond=0) - timedelta(days=1)
        today = datetime.utcnow().replace(hour=0,minute=0,second=0,microsecond=0)
        tomorrow = datetime.utcnow().replace(hour=0,minute=0,second=0,microsecond=0) + timedelta(days=1)
        
        try:
            # entete_messsage = EnteteMessage.objects.filter(id=pk)
            if "contenu" in data:
                entete_message = EnteteMessage.objects.filter(id=pk)
                entete_updated = entete_message[0].entete
                date_updated = entete_message[0].date
                content = " ".join(data["contenu"].split())
                entete_updated_match = re.search(
                    "([A-Z]{4}[0-9]{2} [A-Z]{4} ([0-9]{6})( (RR|AA|CC)[A-Z])?) ", content)
                if entete_updated_match:
                    if entete_updated_match.group(1) != entete_message[0].entete:
                        entete_updated = entete_updated_match.group(1)
                        try:
                            date_updated = datetime.utcnow().replace(day=int(entete_updated_match.group(2)[0:2]), hour=int(entete_updated_match.group(2)[2:4]), minute=int(entete_updated_match.group(2)[4:]), second=0, microsecond=0)
                            if tomorrow.day == date_updated.day:
                                date_updated = date_updated.replace(month=tomorrow.month, year=tomorrow.year)
                            elif yesterday.day == date_updated.day:
                                date_updated = date_updated.replace(month=yesterday.month, year=yesterday.year)
                            elif today.day != date_updated.day:
                                date_updated = None
                        except:
                            date_updated = None
                list_ttaaii_correction = TTAAii.objects.filter(corriger=True)
                modified_content, list_err, ttaaii_exists = message_validator(
                    entete_updated, data["contenu"], date_updated,list_ttaaii_correction, True)
                if list_err and "acquitter" in params and params["acquitter"] == "False":
                    entete_message.update(
                        entete=entete_updated, date=date_updated,contenu=modified_content, valide=False, corrige=False)
                else:
                    entete_message.update(
                        entete=entete_updated, date=date_updated,contenu=modified_content, valide=True, corrige=True, date_correction = datetime.now())
                    if entete_updated_match.group(4) and ("RR" in entete_updated_match.group(4) or "CC" in entete_updated_match.group(4) or "AA" in entete_updated_match.group(4)):
                        thread_compilation_retard = threading.Thread(target=create_RR_compilation, args=(entete_message[0].id,))
                        thread_compilation_retard.start()
                    entete_message_serializer = EnteteMessageSetSerializer(entete_message, many=True)
                    thread_envoi_vers_api_control_production = threading.Thread(target=envoi_vers_api_control_production, args=(entete_message_serializer.data,))
                    thread_envoi_vers_api_control_production.start()
                    thread_transmission_correction = threading.Thread(target=transmission_compilation, args=(entete_message_serializer.data[0],))
                    thread_transmission_correction.start()
                    list_err = []
                    try:
                        message_copy = entete_message_serializer.data[0].copy()
                        save_observations(message_copy)
                        convert_message_tac(message_copy)
                    except Exception as e:
                        print(e)
                        pass
                return Response({"contenu": modified_content, "erreurs": list_err}, status=status.HTTP_200_OK)
            else:
                return Response({"response": "aucun contenu trouvé"}, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            print(e)
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)

class CorrectionMessages(APIView):
    permission_classes = [IsAdminUser | IsConfigPermission | IsUserPermission]
    # permission_classes = [AllowAny]
    def post(self, request):
        data = request.data
        ids_msg_corriges = []
        if "ids" in data:
            entete_message = EnteteMessage.objects.filter(
                id__in=data["ids"])
            list_ttaaii_correction = TTAAii.objects.filter(corriger=True)
            for msg in entete_message:
                message_content, list_err, ttaaii_exists = message_validator(msg.entete, msg.contenu, msg.date, list_ttaaii_correction, True)
                if not list_err:
                    EnteteMessage.objects.filter(id=msg.id).update(
                        corrige=True, valide=True, date_correction = timezone.now())
                    entete_updated_match = re.search(
                        "([A-Z]{4}[0-9]{2} [A-Z]{4} ([0-9]{6})( (RR|AA|CC)[A-Z]))?", msg.entete)
                    if entete_updated_match.group(4) and ("RR" in entete_updated_match.group(4) or "CC" in entete_updated_match.group(4) or "AA" in entete_updated_match.group(4)):
                        thread_compilation_retard = threading.Thread(target=create_RR_compilation, args=(msg.id,))
                        thread_compilation_retard.start()
                    entete_message_serializer = EnteteMessageSetSerializer(msg)
                    thread_envoi_vers_api_control_production = threading.Thread(target=envoi_vers_api_control_production, args=([entete_message_serializer.data],))
                    thread_envoi_vers_api_control_production.start()
                    thread_transmission_correction = threading.Thread(target=transmission_compilation, args=(entete_message_serializer.data,))
                    thread_transmission_correction.start()
                    ids_msg_corriges.append(str(msg.id))
                    try:
                        message_copy = entete_message_serializer.data.copy()
                        save_observations(message_copy)
                        convert_message_tac(message_copy)
                    except:
                        pass
            return Response({"reponse": "Seuls les messages valides ont été corrigés", "data": ids_msg_corriges}, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class EnteteMessageExporter(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request):
        try:
            entete_messages = get_entete_messages(request)
            if isinstance(entete_messages, Response):
                return entete_messages
            file_name = MEDIA + "messages_" + datetime.now().strftime("%Y-%m-%dT%H.%M.%S.%f") + ".csv"
            headers = ["acquitte", "binaire", "chemin_fichier", "circuit", "contenu",
                       "corrige", "created_at", "creation_ametcom", "csn", "date",
                       "date_correction", "duplique", "entete", "valide"]
            data_to_print = []
            for message in entete_messages:
                message_temp = {
                    "acquitte": message.acquitte,
                    "binaire": message.binaire,
                    "chemin_fichier": message.chemin_fichier,
                    "corrige": message.corrige,
                    "created_at": message.created_at,
                    "creation_ametcom": message.creation_ametcom,
                    "csn": message.csn,
                    "date": message.date,
                    "date_correction": message.date_correction,
                    "duplique": message.duplique,
                    "entete": message.entete,
                    "valide": message.valide,
                }
                if message.contenu:
                    message_temp["contenu"] = re.sub("(\s){1,}", " ", message.contenu)
                else:
                    message_temp["contenu"] = ""
                if message.circuit:
                    message_temp["circuit"] = message.circuit.nom
                else:
                    message_temp["circuit"] = "AmetCom"
                data_to_print.append(message_temp)
            with open(file_name, "w", encoding='UTF8', newline='') as output_file:
                writer = csv.DictWriter(output_file, fieldnames=headers)
                writer.writeheader()
                writer.writerows(data_to_print)
            return Response({"link":MEDIA_LINK + file_name}, status=status.HTTP_200_OK)
        except Exception as e:
            print(e)

def envoi_vers_api_control_production(messages):
    for message in messages:
        matcher = re.search("[A-Z]{2}AL99 [A-Z]{4} [0-9]{6}( (AA|RR|CC)[A-Z])?", message["entete"])
        if matcher:
            api_control_production_thread = threading.Thread(target=api_control_production, args=(message,))
            api_control_production_thread.start()