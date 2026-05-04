from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from ametcom2_backend.permissions import *
from station.models import Station
from station.serializers import StationGetSerializer, StationSetSerializer
from utils.alarme import ajout_alarme
from datetime import datetime, timezone as tz
import unicodedata, json

class StationList(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, elmbypage=-1, numpage=-1):
        params = request.query_params
        if params:
            kwargs = {}
            if "nom" in params:
                kwargs["nom__icontains"] = params["nom"]
            if "pays" in params:
                kwargs["pays__nom__icontains"] = params["pays"]
            if "code_oaci" in params:
                kwargs["code_oaci__istartswith"] = params["code_oaci"]
            if "date_ouverture" in params:
                kwargs["date_ouverture"] = params["date_ouverture"]
            if "date_fermeture" in params:
                kwargs["date_fermeture"] = params["date_fermeture"]
            if "code_omm" in params:
                kwargs["code_omm__istartswith"] = params["code_omm"]
            if "code_wigos" in params:
                kwargs["code_wigos__istartswith"] = params["code_wigos"]
            if "type_station" in params:
                kwargs["type_station"] = params["type_station"]
            if "classe_station" in params:
                kwargs["classe_station"] = params["classe_station"]
            if "latitude" in params:
                kwargs["latitude"] = params["latitude"]
            if "longitude" in params:
                kwargs["longitude"] = params["longitude"]
            if "altitude" in params:
                kwargs["altitude"] = params["altitude"]
            stations = Station.objects.filter(**kwargs).select_related("pays").order_by('nom')
        else:
            stations = Station.objects.all().select_related("pays").order_by('nom')
        if elmbypage!=-1 and numpage!=-1:
            try:
                paginator = Paginator(stations, elmbypage)
                page = paginator.page(numpage)
            except:
                return Response({"reponse": 'aucun élément trouvé'}, status=status.HTTP_204_NO_CONTENT)
            serializer = StationGetSerializer(page, many=True)
            return Response({'elements':serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                            'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)
        else:
            serializer = StationGetSerializer(stations, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

class StationAdd(APIView):
    permission_classes = [ConfigPermission]
    def post(self, request, elmbypage=-1, numpage=-1):
        data = request.data
        if "nom" in data and "date_ouverture" in data and "date_fermeture" in data and "code_oaci" in data:
            try:
                data["nom"] = unicodedata.normalize('NFD', data["nom"])\
                    .encode('ascii', 'ignore')\
                    .decode("utf-8")\
                    .upper()
            except:
                return Response({"erreur":"format nom inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            if data["date_ouverture"]:
                try:
                    data["date_ouverture"] = datetime.strptime(data["date_ouverture"], "%Y-%m-%d").replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=tz.utc)
                except:
                    return Response({"erreur": "format de la date d'ouverture incorrecte"},status=status.HTTP_400_BAD_REQUEST)
            if data["date_fermeture"]:
                try:
                    data["date_fermeture"] = datetime.strptime(data["date_fermeture"], "%Y-%m-%d").replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=tz.utc)
                except:
                    return Response({"erreur": "format de la date de fermeture incorrecte"},status=status.HTTP_400_BAD_REQUEST)
            if data["code_oaci"] and len(Station.objects.filter(code_oaci=data["code_oaci"])) != 0:
                return Response({"erreur": "une station avec ce code OACI existe déjà"}, status=status.HTTP_400_BAD_REQUEST)
            station_serializer = StationSetSerializer(data=request.data)
            if station_serializer.is_valid():
                station_serializer.save()
                ajout_alarme(request, "création d'une station : " + station_serializer.data["nom"], "action")
                return Response(station_serializer.data, status=status.HTTP_201_CREATED)
            return Response(station_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"ereeur": 'requête mal formée'}, status=status.HTTP_400_BAD_REQUEST)
class StationDetails(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, pk):
        try:
            station = Station.objects.get(id=pk)
        except Station.DoesNotExist:
            return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
        station_serializer = StationGetSerializer(station)
        return Response(station_serializer.data, status=status.HTTP_200_OK)
    
    def put(self, request, pk):
        data = request.data
        if "date_ouverture" in data and "date_fermeture" in data and "code_oaci" in data:
            if data["date_ouverture"]:
                try:
                    data["date_ouverture"] = datetime.strptime(data["date_ouverture"], "%Y-%m-%d").replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=tz.utc)
                except:
                    return Response({"erreur": "format de la date d'ouverture incorrecte"},status=status.HTTP_400_BAD_REQUEST)
            if data["date_fermeture"]:
                try:
                    data["date_fermeture"] = datetime.strptime(data["date_fermeture"], "%Y-%m-%d").replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=tz.utc)
                except:
                    return Response({"erreur": "format de la date de fermeture incorrecte"},status=status.HTTP_400_BAD_REQUEST)
            if data["code_oaci"] and len(Station.objects.filter(code_oaci=data["code_oaci"]).exclude(id=pk)) != 0:
                return Response({"erreur": "une station avec ce code OACI existe déjà"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                station = Station.objects.get(id=pk)
            except Station.DoesNotExist:
                return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
            station_serializer = StationSetSerializer(station, data=data, partial=True)
            if station_serializer.is_valid():
                station_serializer.save()
                ajout_alarme(request, "modification de la station : " + station_serializer.data["nom"], "action")
                return Response(station_serializer.data, status=status.HTTP_200_OK)
            else:
                return Response(station_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            station = Station.objects.get(id=pk)
            ajout_alarme(request, "suppression de la station : " + station.nom, "action")
            station.delete()
        except Station.DoesNotExist:
            return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
        return Response({"reponse": "élément supprimé avec succès"}, status=status.HTTP_204_NO_CONTENT)

class StationCCCC(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        station_cccc = Station.objects.all().exclude(code_oaci="").values("code_oaci")
        station_cccc = [cccc["code_oaci"] for cccc in station_cccc]
        return Response(station_cccc, status=status.HTTP_200_OK)

class StationsImport(APIView):
    permission_classes = [AllowAny]
    def get(self, request):
        all_code_omms = []
        all_stations_nom = []
        stations = Station.objects.all().values('code_omm', 'nom')
        for st in stations:
            all_code_omms.append(st['code_omm'])
            all_stations_nom.append(unicodedata.normalize('NFD', st["nom"])\
                    .encode('ascii', 'ignore')\
                    .decode("utf-8")\
                    .upper().strip())
        with open('new_stations.json') as json_file:
            data = json.load(json_file)
        to_add_stations = []
        for station in data:
            
            if station['code_omm'] in all_code_omms or station['code_omm'] == '':
                continue
            if unicodedata.normalize('NFD', station["nom"])\
                    .encode('ascii', 'ignore')\
                    .decode("utf-8")\
                    .upper().strip() in all_stations_nom or unicodedata.normalize('NFD', station["nom"])\
                    .encode('ascii', 'ignore')\
                    .decode("utf-8")\
                    .upper().strip() == '':
                continue
            all_stations_nom.append(unicodedata.normalize('NFD', station["nom"])\
                    .encode('ascii', 'ignore')\
                    .decode("utf-8")\
                    .upper().strip())
            station['code_omm'] = station['code_omm'].zfill(5)
            to_add_stations.append(station)
        station_serializer = StationSetSerializer(data=to_add_stations, many=True)
        if station_serializer.is_valid():
            station_serializer.save()
        else:
            print(len(station_serializer.errors))
        
        