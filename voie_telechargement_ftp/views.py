from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from ametcom2_backend.permissions import *
from datetime import datetime, timezone as tz
from dossier.models import Dossier


class RelancerTelechargementFTP(APIView):
    permission_classes = [ConfigPermission]
    def post(self, request, pk):
        data = request.data
        if "date" in data:
            try:
                date = datetime.strptime(data["date"], "%Y-%m-%dT%H:%M").replace(second=0, microsecond=0, tzinfo=tz.utc)
            except:
                return Response({"erreur": "format de date inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            Dossier.objects.filter(voie_telechargement_ftp=pk).update(date_modification_plus_recente=date)
            return Response({"reponse": "date mise à jour"}, status=status.HTTP_200_OK)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)