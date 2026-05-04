from django.core.paginator import Paginator
from rest_framework.views import APIView
from rest_framework.permissions import IsAdminUser
from ametcom2_backend.permissions import *
from rest_framework.response import Response
from rest_framework import status
from evenement.models import Evenement
from evenement.serializers import EvenementSetSerializer
from datetime import datetime, timezone as tz

class EvenementList(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params=request.query_params
        if "type" in params and "historique" in params and "date_debut" in params and "date_fin" in params and "mot_cle" in params:
            kwargs = {}
            if params["date_debut"] != "" and params["date_fin"] != "":
                date_debut = datetime.strptime(params["date_debut"], "%Y-%m-%d %H:%M:%S").replace(microsecond=0, tzinfo=tz.utc)
                date_fin = datetime.strptime(params["date_fin"], "%Y-%m-%d %H:%M:%S").replace(microsecond=999999, tzinfo=tz.utc)
                kwargs["created_at__range"] = (date_debut, date_fin)
            if params["historique"] != "true":
                kwargs["acquitte"] = False
            if params["mot_cle"] != "":
                kwargs["texte__contains"] = params["mot_cle"]
            if params["type"] == "tous":
                evenements = Evenement.objects.filter(**kwargs).order_by("-created_at")
            elif params["type"] == "alarme":
                evenements = Evenement.objects.filter(type_evenement="alarme", **kwargs).order_by("-created_at")
            elif params["type"] == "action":
                evenements = Evenement.objects.filter(type_evenement="action", **kwargs).order_by("-created_at")
            else:
                return Response ({"erreur": "type inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                paginator = Paginator(evenements, elmbypage)
                page = paginator.page(numpage)
            except Exception:
                return Response({'response': 'aucun élément trouvé'}, status=status.HTTP_204_NO_CONTENT)
            evenements_serializer = EvenementSetSerializer(page, many=True)
            return Response({'elements':evenements_serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                         'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)
    def put(self, request, elmbypage=-1, numpage=-1):
        data = request.data
        if "ids" in data:
            Evenement.objects.filter(id__in=data["ids"]).update(acquitte=True)
            return Response({"reponse": "message acquitté avec succès"}, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)
        