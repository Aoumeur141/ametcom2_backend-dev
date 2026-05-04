from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from ametcom2_backend.permissions import *
from configuration_alerte_station.models import ConfigurationAlerteStation
from configuration_alerte_station.serializers import ConfigurationAlerteStationGetSerializer, ConfigurationAlerteStationSetSerializer, UserAlerteConfigureeEtNonConfigureeSerializer
from core.models import User

class ConfigurationAlerteStationListe(APIView):
    permission_classes = [IsStationPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        kwargs = {}
        if 'ttaaii' in params:
            kwargs["ttaaii__ttaaii__istartswith"] = params["ttaaii"]
        if 'cccc' in params:
            kwargs["ttaaii__cccc__istartswith"] = params["cccc"]
        try:
            user = User.objects.get(email=request.user)
        except User.DoesNotExist:
            return Response({"erreur": "utilisteur introuvable"},status=status.HTTP_404_NOT_FOUND)
        configurations_alertes_station = ConfigurationAlerteStation.objects.filter(**kwargs, user=user.id).order_by("id")
        try:
            paginator = Paginator(configurations_alertes_station, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        serializer = ConfigurationAlerteStationGetSerializer(page, many=True)
        return Response({"elements":serializer.data,"nb_elements":paginator.count,"nb_pages":paginator.num_pages,"num_page":numpage,
                         "elm_by_page":elmbypage,"page_has_next":page.has_next(),"page_has_previous":page.has_previous()}, status=status.HTTP_200_OK)
    
    def post(self, request, elmbypage=-1, numpage=-1):
        data = request.data
        try:
            user = User.objects.get(email=request.user)
        except User.DoesNotExist:
            return Response({"erreur": "utilisteur introuvable"},status=status.HTTP_404_NOT_FOUND)
        data["user"] = str(user.id)
        serializer = ConfigurationAlerteStationSetSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ConfigurationAlerteStationAvecNonConfigures(APIView):
    permission_classes = [IsStationPermission]
    def get(self, request):
        try:
            user = User.objects.prefetch_related("ttaaii").get(email=request.user)
        except User.DoesNotExist:
            return Response({"erreur": "utilisateur introuvable"}, status=status.HTTP_404_NOT_FOUND)
        ids_ttaaii_autorises = [ttaaii.id for ttaaii in user.ttaaii.all()]
        configurations_alertes_station = ConfigurationAlerteStation.objects.select_related("ttaaii").filter(user=user.id)
        ids_ttaaii_configure = [configuration.ttaaii.id for configuration in configurations_alertes_station]
        ids_ttaaii_non_configurer = [id for id in ids_ttaaii_autorises if id not in ids_ttaaii_configure]
        ttaaii_non_configurer = [ttaaii for ttaaii in user.ttaaii.all() if ttaaii.id in ids_ttaaii_non_configurer]
        user.configurations_alertes_station = configurations_alertes_station
        user.ttaaii_non_configures = ttaaii_non_configurer
        serialize = UserAlerteConfigureeEtNonConfigureeSerializer(user)
        return Response(serialize.data['ttaaii_non_configures'], status=status.HTTP_200_OK)


class ConfigurationAlerteStationDetail(APIView):
    permission_classes = [IsStationPermission]
    def delete(seld, request, pk):
        try:
            user = User.objects.get(email=request.user)
        except User.DoesNotExist:
            return Response({"erreur": "utilisteur introuvable"},status=status.HTTP_404_NOT_FOUND)
        try:
            ConfigurationAlerteStation.objects.get(id=pk, user=user.id).delete()
        except ConfigurationAlerteStation.DoesNotExist:
            return Response({"erreur": "configuration alerte station introuvable"})
        return Response({"reponse": "configuration alerte station supprimée avec succès"}, status=status.HTTP_204_NO_CONTENT)
