from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from ametcom2_backend.permissions import *
from ametcom2_backend.settings import FICHIER_ARCHIVE
from utils.ttaaii_type import get_ttaaii_type_fichier
# from utils.traitement_messages import save_observations
# from entete_message.models import EnteteMessage
from observation.models import Observation
from observation.serializers import *
from pybufrkit.decoder import Decoder
from pybufrkit.renderer import FlatTextRenderer
from wand.image import Image
from datetime import datetime, timezone as tz, timedelta, time
import pygrib, re, os, uuid

class ObservationList(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request) :
        data = request.data
        if "hhmm" in data and "typeMessages" in data and "stations" in data and "date" in data:
            kwargs = {}
            stations = []
            if data["stations"]:
                for station in data["stations"]:
                    stations.append(station["code_oaci"])
                    stations.append(station["code_omm"]) 
            if data["date"] != "" :
                if  data["hhmm"] != "" :
                    hh, mm = data["hhmm"].split(":")
                    try:
                        date_debut = datetime.strptime(data["date"], "%Y-%m-%d %H:%M:%S").replace(hour=int(hh), minute= int(mm),second=0, microsecond=0, tzinfo=tz.utc)
                        date_fin = datetime.strptime(data["date"], "%Y-%m-%d %H:%M:%S").replace(hour=int(hh), minute= int(mm),second=59, microsecond=999999, tzinfo=tz.utc)
                    except:
                        return Response({"erreur": "format de date inconnu"}, status=status.HTTP_400_BAD_REQUEST)
                else :
                    try:
                        date_debut = datetime.strptime(data["date"], "%Y-%m-%d %H:%M:%S").replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=tz.utc)
                        date_fin = datetime.strptime(data["date"], "%Y-%m-%d %H:%M:%S").replace(hour=23, minute=59, second=59, microsecond=999999, tzinfo=tz.utc)
                    except:
                        return Response({"erreur": "format de date inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            else :
                date_debut = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
                date_fin = timezone.now().replace(hour=23, minute=59, second=59, microsecond=999999)
            kwargs["date__range"] = (date_debut, date_fin)
            kwargs["type_message__in"] = data["typeMessages"]
            kwargs["station__in"] = stations
            observations = Observation.objects.filter(**kwargs).exclude(contenu__contains='NIL').order_by("station","type_message","-date","-entete","-created_at").distinct("station","type_message","date")
            data_to_return = []
            for obs in observations:
                observation = {
                    "id": obs.id,
                    "entete": obs.entete,
                    "date": obs.date.strftime("%Y-%m-%d %H:%M:%S"),
                    "station":obs.station,
                    "type_message":obs.type_message,
                    "created_at":obs.created_at,
                }
                content = ""
                if obs.binaire:
                    type_fichier = get_ttaaii_type_fichier(obs.entete[0:2])
                    if type_fichier == "grib" :
                        try:
                            grbs = pygrib.open(FICHIER_ARCHIVE + obs.chemin_fichier).select()
                            grib_keys = grbs[0].keys()
                            for grb in grbs:
                                for attribut in grib_keys:
                                    if "values" in attribut:
                                        continue
                                    content = content + attribut + " " + str(grb[attribut])
                        except:
                            return Response({"erreur": "contenu introuvable"}, status=status.HTTP_404_NOT_FOUND)
                    elif type_fichier == "bufr" :
                        try:
                            decoder = Decoder()
                            with open(FICHIER_ARCHIVE + obs.chemin_fichier, 'rb') as input_file:
                                bufr_message = decoder.process(input_file.read())
                            content = FlatTextRenderer().render(bufr_message)
                        except Exception as e:
                            return Response({"erreur": "contenu introuvable"}, status=status.HTTP_404_NOT_FOUND)
                    elif type_fichier == "autre":
                        try:
                            with open(FICHIER_ARCHIVE + obs.chemin_fichier, "rb") as input_file:
                                fichier = input_file.read()
                        except:
                            return Response({"erreur": "contenu introuvable"}, status=status.HTTP_404_NOT_FOUND)
                        if re.search(b"PNG", fichier):
                            try:
                                index = fichier.index(b"\x89PNG")
                                contenu = fichier[index:]
                                contenu = contenu.decode(encoding="ISO-8859-1")
                            except:
                                return Response({"erreur": "contenu introuvable"}, status=status.HTTP_400_BAD_REQUEST)
                        elif re.search(b"DFAX", fichier):
                            nom_fichier_temp = str(uuid.uuid4())
                            try:
                                os.system('fax2tiff -M -o '+ nom_fichier_temp + ' ' + FICHIER_ARCHIVE + obs.chemin_fichier)
                            except:
                                return Response({"erreur": "contenu introuvable"}, status=status.HTTP_400_BAD_REQUEST)
                            with Image(filename = nom_fichier_temp) as Sampleimg:  
                                Sampleimg.format = 'png' 
                                Sampleimg.save(filename = nom_fichier_temp)
                            with open(nom_fichier_temp,"rb") as input_file:
                                contenu = input_file.read()
                                content = contenu.decode(encoding="ISO-8859-1")
                            os.remove(nom_fichier_temp)
                        else:
                            content = fichier.decode('ISO-8859-1')
                    observation["contenu"] = content
                else:
                    observation["contenu"] = obs.contenu
                data_to_return.append(observation)
            return Response(data_to_return, status=status.HTTP_200_OK)
        return Response({"erreur": "requete mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class BulletinSonelgaz(APIView):
    permission_classes = [AllowAny]
    def get(self, request) :
        yesterday = datetime.now().date() - timedelta(days=1)
        start_datetime = datetime.combine(yesterday, time.min)
        
        # Get today's date at 7 AM
        today = datetime.now().date()
        end_datetime = datetime.combine(today, time(7, 0))

        stations = ['60490', '60531', '60507', '60536', '60557', '60492', '60520', '60549', '60550', '60540', '60518', '60457', '60390', '60425', '60395', '60437', '60535', '60467', '60417', '60430', '60511', '60360', '60402', '60355', '60351', '60419', '60468', '60403', '60475', '60445', '60423', '60421', '60444', '60476', '60571', '60656', '60566', '60563', '60545', '60525', '60559', '60581', '60555', '60590', '60640', '60680', '60620', '60630']
        obs = Observation.objects.filter(station__in=stations, type_message__in=['SI', 'SM'], date__range=(start_datetime, end_datetime)).order_by("station","type_message","-date","-entete","-created_at").values('station', 'date', 'contenu')
        return Response(obs)

# class ObservationTest(APIView):
#     permission_classes = [ConfigPermission]
#     def get(self, request, pk):
#         try:
#             entete_message = EnteteMessage.objects.get(id=pk)
#             msg = {
#                     "entete" : entete_message.entete,
#                     "binaire" : entete_message.binaire,
#                     "chemin_fichier" : entete_message.chemin_fichier,
#                     "contenu" : None,
#                     "date": entete_message.date
#                 }
#             if not entete_message.binaire:
#                 msg["contenu"] = entete_message.contenu
#             save_observations(msg)
#             return Response({"rep": "Succes"}, status=status.HTTP_200_OK)
#         except EnteteMessage.DoesNotExist :
#             return Response({"erreur": "Données manquantes"}, status=status.HTTP_400_BAD_REQUEST)            
