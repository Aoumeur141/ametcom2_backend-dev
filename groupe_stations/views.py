from django.core.paginator import Paginator
from django.db.models import Prefetch
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from ametcom2_backend.permissions import *
from rest_framework.permissions import IsAuthenticated
from groupe_stations.models import GroupeStations
from groupe_stations.serializers import GroupeStationsSetSerializer, GroupeStationsGetSerializer
from station.models import Station
from utils.alarme import ajout_alarme

class GroupeStationsList(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, elmbypage=-1, numpage=-1):
        params = request.query_params
        if "nom" in params:
            groupe_stations = GroupeStations.objects.filter(nom__iregex="^"+params["nom"]+".*").prefetch_related(
                Prefetch("stations", queryset=Station.objects.all().order_by("nom"))).order_by('nom')
        else:
            groupe_stations = GroupeStations.objects.all().prefetch_related(
                Prefetch("stations", queryset=Station.objects.all().order_by("nom"))).order_by('nom')
        if elmbypage!=-1 and numpage!=-1:
            try:
                paginator = Paginator(groupe_stations, elmbypage)
                page = paginator.page(numpage)
            except:
                return Response({"reponse": 'aucun élément trouvé'}, status=status.HTTP_204_NO_CONTENT)
            serializer = GroupeStationsGetSerializer(page, many=True)
            return Response({'elements':serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                            'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)
        else:
            serializer = GroupeStationsGetSerializer(groupe_stations, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

class GroupeStationsAdd(APIView):
    permission_classes = [ConfigPermission]
    def post(self, request, elmbypage=-1, numpage=-1):
        groupe_stations_serializer = GroupeStationsSetSerializer(data=request.data)
        if groupe_stations_serializer.is_valid():
            groupe_stations_serializer.save()
            ajout_alarme(request, "création d'un groupe de stations : " + groupe_stations_serializer.data["nom"], "action")
            return Response(groupe_stations_serializer.data, status=status.HTTP_201_CREATED)
        return Response(groupe_stations_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class GroupeStationsDetails(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, pk):
        try:
            groupe_stations = GroupeStations.objects.prefetch_related("stations").get(id=pk)
        except GroupeStations.DoesNotExist:
            return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
        groupe_stations_serializer = GroupeStationsGetSerializer(groupe_stations)
        return Response(groupe_stations_serializer.data, status=status.HTTP_200_OK)
    
    def put(self, request, pk):
        try:
            groupe_stations = GroupeStations.objects.get(id=pk)
        except GroupeStations.DoesNotExist:
            return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
        groupe_stations_serializer = GroupeStationsSetSerializer(groupe_stations, data=request.data, partial=True)
        if groupe_stations_serializer.is_valid():
            groupe_stations_serializer.save()
            ajout_alarme(request, "modification du groupe de stations : " + groupe_stations_serializer.data["nom"], "action")
            return Response(groupe_stations_serializer.data, status=status.HTTP_200_OK)
        return Response(groupe_stations_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            groupe_stations = GroupeStations.objects.get(id=pk)
            ajout_alarme(request, "suppression du groupe de stations : " + groupe_stations.nom, "action")
            groupe_stations.delete()
        except GroupeStations.DoesNotExist:
            return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
        return Response({"reponse": "élément supprimé avec succès"}, status=status.HTTP_204_NO_CONTENT)