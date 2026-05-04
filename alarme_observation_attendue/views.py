from django.core.paginator import Paginator
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from ametcom2_backend.permissions import *
from alarme_observation_attendue.models import AlarmeObservationAttendue
from alarme_observation_attendue.serializers import AlarmeObservationAttendueSetSerializer

class AlarmeObservationAttendueListe(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        kwargs = {}
        if "type_message" in params:
            kwargs["type_message__istartswith"] = params["type_message"]
        if "station" in params:
            kwargs["station__contains"] = params["station"]
        if "type" in params:
            if params["type"] == "non_acquitte_non_recu":
                kwargs["acquitte"] = False
                kwargs["recu"] = False
            elif params["type"] == "recu":
                kwargs["recu"] = True
            elif params["type"] == "acquitte":
                kwargs["acquitte"] = True
        alarme_observation_attendues = AlarmeObservationAttendue.objects.filter(**kwargs, date_affichage__lte=timezone.now()).order_by("-date")
        try:
            paginator = Paginator(alarme_observation_attendues, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        serializer = AlarmeObservationAttendueSetSerializer(page, many=True)
        return Response({"elements":serializer.data,"nb_elements":paginator.count,"nb_pages":paginator.num_pages,"num_page":numpage,
                         "elm_by_page":elmbypage,"page_has_next":page.has_next(),"page_has_previous":page.has_previous()}, status=status.HTTP_200_OK)

class AlarmeObservationAttendueDetails(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def put(seld, request):
        data = request.data
        AlarmeObservationAttendue.objects.filter(id__in=data, acquitte=False, recu=False).update(acquitte=True)
        return Response({"reponse": "Alarmes d'observation acquittées avec succes"})

class AlarmeObservationAttendueAcquitterTous(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def delete(seld, request):
        AlarmeObservationAttendue.objects.filter(acquitte=False, recu=False).update(acquitte=True)
        return Response({"reponse": "Alarmes d'observation acquittées avec succes"})
