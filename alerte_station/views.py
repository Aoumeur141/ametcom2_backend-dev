from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from ametcom2_backend.permissions import *
from alerte_station.models import AlerteStation
from alerte_station.serializers import AlerteStationGetSerializer, AlerteStationSetSerializer
from core.models import User

class AlerteStationListe(APIView):
    permission_classes = [IsStationPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        kwargs = {}
        if 'entete' in params:
            kwargs["message__entete__istartswith"] = params["entete"]
        try:
            user = User.objects.prefetch_related("ttaaii").get(email=request.user)
        except User.DoesNotExist:
            return Response({"erreur": "utilisateur introuvable"}, status=status.HTTP_404_NOT_FOUND)
        alertes_station = AlerteStation.objects.filter(**kwargs, user=user.id).order_by("id")
        try:
            paginator = Paginator(alertes_station, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        serializer = AlerteStationGetSerializer(page, many=True)
        return Response({"elements":serializer.data,"nb_elements":paginator.count,"nb_pages":paginator.num_pages,"num_page":numpage,
                         "elm_by_page":elmbypage,"page_has_next":page.has_next(),"page_has_previous":page.has_previous()}, status=status.HTTP_200_OK)

class AlerteStationDelete(APIView):
    permission_classes = [IsStationPermission]
    def delete(self, request, pk):
        try:
            user = User.objects.get(email=request.user)
        except User.DoesNotExist:
            return Response({"erreur": "utilisteur introuvable"},status=status.HTTP_404_NOT_FOUND)
        try:
            AlerteStation.objects.get(id=pk, user=user.id).delete()
        except AlerteStation.DoesNotExist:
            return Response({"erreur": "alerte sation introuvable"})
        return Response({"reponse": "alerte station supprimée avec succès"}, status=status.HTTP_204_NO_CONTENT)

class AlerteStationDeleteAll(APIView):
    permission_classes = [IsStationPermission]
    def delete(self, request):
        AlerteStation.objects.filter(user=request.user.id).delete()
        return Response({"reponse": " toutes les alertes station ont été supprimées avec succès"}, status=status.HTTP_204_NO_CONTENT)

class AlerteStationCount(APIView):
    permission_classes = [IsStationPermission]
    def get(self, request):
        alerte_count = AlerteStation.objects.filter(user=request.user.id).count()
        return Response({"alerte_count": alerte_count}, status=status.HTTP_200_OK)
