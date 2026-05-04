from django.core.paginator import Paginator
from django.utils import timezone
from ametcom2_backend.permissions import *
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from observation_attendue.models import ObservationAttendue
from observation_attendue.serializers import ObservationAttendueSetSerializer, ObservationAttendueGetSerializer
from utils.alarme import ajout_alarme
from croniter import croniter
from datetime import datetime

class ObservationAttendueListe(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        kwargs = {}
        if "groupe_stations" in params:
            kwargs["groupe_stations__nom__icontains"] = params["groupe_stations"]
        if "type_message" in params:
            kwargs["type_message__istartswith"] = params["type_message"]
        observations_attendues = ObservationAttendue.objects.filter(**kwargs).order_by("type_message")
        try:
            paginator = Paginator(observations_attendues, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        serializer = ObservationAttendueGetSerializer(page, many=True)
        return Response({"elements":serializer.data,"nb_elements":paginator.count,"nb_pages":paginator.num_pages,"num_page":numpage,
                         "elm_by_page":elmbypage,"page_has_next":page.has_next(),"page_has_previous":page.has_previous()}, status=status.HTTP_200_OK)

    def post(self, request, elmbypage=-1, numpage=-1):
        data = request.data
        if "expression_cron" in data:
            try:
                data["next_iter"] = croniter(data["expression_cron"], timezone.now()).get_next(datetime)
            except:
                return Response({"erreur": "l'expression CRON est erronée"}, status=status.HTTP_400_BAD_REQUEST)
            observation_attendue_serializer = ObservationAttendueSetSerializer(data=data)
            if observation_attendue_serializer.is_valid():
                observation_attendue_serializer.save()
                ajout_alarme(request, "ajout d'une configuration d'observation attendue : ", "action")
                return Response(observation_attendue_serializer.data, status=status.HTTP_200_OK)
            else:
                return Response(observation_attendue_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class ObservationAttendueDetails(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def put(self, request, pk):
        data = request.data
        if "expression_cron" in data:
            try:
                observation_attendue = ObservationAttendue.objects.get(id=pk)
            except ObservationAttendue.DoesNotExist:
                return Response({"erreur": "ObservationAttendue introuvable"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                data["next_iter"] = croniter(data["expression_cron"], timezone.now()).get_next(datetime)
            except:
                return Response({"erreur": "l'expression CRON est erronée"}, status=status.HTTP_400_BAD_REQUEST)
            observation_attendue_serializer = ObservationAttendueSetSerializer(observation_attendue, data=data, partial=True)
            if observation_attendue_serializer.is_valid():
                ajout_alarme(request, "modification d'une configuration d'observation attendue : ", "action")
                observation_attendue_serializer.save()
                return Response(observation_attendue_serializer.data, status=status.HTTP_200_OK)
            else:
                return Response(observation_attendue_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            ObservationAttendue.objects.get(id=pk).delete()
        except ObservationAttendue.DoesNotExist:
            return Response({"erreur": "ObservationAttendue introuvable"}, status=status.HTTP_400_BAD_REQUEST)
        ajout_alarme(request, "suppression d'une configuration d'observation attendue : ", "action")
        return Response({"response": "ObservationAttendue supprimée"}, status=status.HTTP_204_NO_CONTENT)
