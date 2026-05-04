from django.core.paginator import Paginator
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from ametcom2_backend.permissions import *
from planification.models import Planification
from planification.serializers import PlanificationSetSerializer, PlanificationGetSerializer
from utils.alarme import ajout_alarme
from croniter import croniter
from datetime import datetime

class PlanificationListe(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, elmbypage=10, numpage=1):
        planifications = Planification.objects.all().order_by("nom")
        try:
            paginator = Paginator(planifications, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        serializer = PlanificationGetSerializer(page, many=True)
        return Response({"elements":serializer.data,"nb_elements":paginator.count,"nb_pages":paginator.num_pages,"num_page":numpage,
                         "elm_by_page":elmbypage,"page_has_next":page.has_next(),"page_has_previous":page.has_previous()}, status=status.HTTP_200_OK)

    def post(self, request, elmbypage=-1, numpage=-1):
        data = request.data
        if "expression_cron" in data:
            try:
                data["prochain_envoi"] = croniter(data["expression_cron"], timezone.now()).get_next(datetime)
            except:
                return Response({"erreur": "l'expression CRON est erronée"}, status=status.HTTP_400_BAD_REQUEST)
            planification_serializer = PlanificationSetSerializer(data=data)
            if planification_serializer.is_valid():
                planification_serializer.save()
                ajout_alarme(request, "création d'une planification : " + planification_serializer.data["nom"], "action")
                return Response(planification_serializer.data, status=status.HTTP_200_OK)
            else:
                return Response(planification_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class PlanificationDetails(APIView):
    permission_classes = [ConfigPermission]
    def put(self, request, pk):
        data = request.data
        if "expression_cron" in data:
            try:
                planification = Planification.objects.get(id=pk)
            except Planification.DoesNotExist:
                return Response({"erreur": "Planification introuvable"}, status=status.HTTP_400_BAD_REQUEST)
            planification_serializer = PlanificationSetSerializer(planification, data=data, partial=True)
            if planification_serializer.is_valid():
                planification_serializer.save()
                ajout_alarme(request, "modification de la planification : " + planification_serializer.data["nom"], "action")
                return Response(planification_serializer.data, status=status.HTTP_200_OK)
            else:
                return Response(planification_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            planification = Planification.objects.get(id=pk)
            ajout_alarme(request, "suppression de la planification : " + planification.nom, "action")
            planification.delete()
        except Planification.DoesNotExist:
            return Response({"erreur": "Planification introuvable"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"response": "Planification supprimée"}, status=status.HTTP_204_NO_CONTENT)