from django.core.paginator import Paginator
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from ametcom2_backend.permissions import *
from message_attendu.models import MessageAttendu
from message_attendu.serializers import MessageAttenduSetSerializer, MessageAttenduGetSerializer
from utils.alarme import ajout_alarme
from croniter import croniter
from datetime import datetime

class MessageAttenduListe(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        kwargs = {}
        if 'ttaaii' in params:
            ttaaii = params["ttaaii"].split(" ")
            kwargs["ttaaii__ttaaii__istartswith"] = ttaaii[0]
            if len(ttaaii) > 1:
                kwargs["ttaaii__cccc__istartswith"] = ttaaii[1]
        message_attendu_serializer = MessageAttendu.objects.filter(**kwargs).order_by("ttaaii__expression")
        try:
            paginator = Paginator(message_attendu_serializer, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        serializer = MessageAttenduGetSerializer(page, many=True)
        return Response({"elements":serializer.data,"nb_elements":paginator.count,"nb_pages":paginator.num_pages,"num_page":numpage,
                         "elm_by_page":elmbypage,"page_has_next":page.has_next(),"page_has_previous":page.has_previous()}, status=status.HTTP_200_OK)

    def post(self, request, elmbypage=-1, numpage=-1):
        data = request.data
        if "expression_cron" in data:
            try:
                data["next_iter"] = croniter(data["expression_cron"], timezone.now()).get_next(datetime)
            except:
                return Response({"erreur": "l'expression CRON est erronée"}, status=status.HTTP_400_BAD_REQUEST)
            message_attendu_serializer = MessageAttenduSetSerializer(data=data)
            if message_attendu_serializer.is_valid():
                message_attendu_serializer.save()
                ajout_alarme(request, "ajout d'une configuration de message attendue : ", "action")
                return Response(message_attendu_serializer.data, status=status.HTTP_200_OK)
            else:
                return Response(message_attendu_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class MessageAttenduDetails(APIView):
    permission_classes = [ConfigPermission]
    def put(self, request, pk):
        data = request.data
        if "expression_cron" in data:
            try:
                message_attendu = MessageAttendu.objects.get(id=pk)
            except MessageAttendu.DoesNotExist:
                return Response({"erreur": "MessageAttendu introuvable"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                data["next_iter"] = croniter(data["expression_cron"], timezone.now()).get_next(datetime)
            except:
                return Response({"erreur": "l'expression CRON est erronée"}, status=status.HTTP_400_BAD_REQUEST)
            message_attendu_serializer = MessageAttenduSetSerializer(message_attendu, data=data, partial=True)
            if message_attendu_serializer.is_valid():
                message_attendu_serializer.save()
                ajout_alarme(request, "modification d'une configuration de message attendue : ", "action")
                return Response(message_attendu_serializer.data, status=status.HTTP_200_OK)
            else:
                return Response(message_attendu_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            MessageAttendu.objects.get(id=pk).delete()
        except MessageAttendu.DoesNotExist:
            return Response({"erreur": "MessageAttendu introuvable"}, status=status.HTTP_400_BAD_REQUEST)
        ajout_alarme(request, "suppression d'une configuration de message attendue : ", "action")
        return Response({"response": "MessageAttendu supprimée"}, status=status.HTTP_204_NO_CONTENT)
