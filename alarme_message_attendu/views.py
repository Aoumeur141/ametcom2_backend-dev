from django.core.paginator import Paginator
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from ametcom2_backend.permissions import *
from alarme_message_attendu.serializers import AlarmeMessageAttenduGetSerializer
from alarme_message_attendu.models import AlarmeMessageAttendu


class AlarmeMessageAttenduListe(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        kwargs = {}
        if "entete" in params:
            kwargs["ttaaii__istartswith"] = params["entete"]
        if "type" in params:
            if params["type"] == "non_acquitte_non_recu":
                kwargs["acquitte"] = False
                kwargs["recu"] = False
            elif params["type"] == "recu":
                kwargs["recu"] = True
            elif params["type"] == "acquitte":
                kwargs["acquitte"] = True
        alarmemessageattendus = AlarmeMessageAttendu.objects.filter(**kwargs, date_affichage__lte=timezone.now()).order_by("-date")
        try:
            paginator = Paginator(alarmemessageattendus, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        serializer = AlarmeMessageAttenduGetSerializer(page, many=True)
        return Response({"elements":serializer.data,"nb_elements":paginator.count,"nb_pages":paginator.num_pages,"num_page":numpage,
                         "elm_by_page":elmbypage,"page_has_next":page.has_next(),"page_has_previous":page.has_previous()}, status=status.HTTP_200_OK)

class AlarmeMessageAttenduDetails(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def put(seld, request):
        data = request.data
        AlarmeMessageAttendu.objects.filter(id__in=data, acquitte=False, recu=False).update(acquitte=True)
        return Response({"reponse": "Alarmes de messages acquittées avec succes"})

class AlarmeMessageAttenduAcquitterTous(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def delete(seld, request):
        AlarmeMessageAttendu.objects.filter(acquitte=False, recu=False).update(acquitte=True)
        return Response({"reponse": "Alarmes de messages acquittées avec succes"})