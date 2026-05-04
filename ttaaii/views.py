from ametcom2_backend.settings import MEDIA, MEDIA_LINK
from django.db.models import Q
from django.db.models import Prefetch
from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from ametcom2_backend.permissions import *
from ttaaii.models import TTAAii
from circuit.models import Circuit
from ttaaii.serializers import TTAAiiSetSerializer, TTAAiiGetSerializer, TTAAiiCircuitGetSerializer
from circuits_autorises.models import CircuitsAutorises
from utils.alarme import ajout_alarme
from datetime import datetime
import os, unicodedata, xml.etree.cElementTree as ET

class TTAAiiListAll(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request):
        ttaaiis = TTAAii.objects.all()
        serilizer = TTAAiiSetSerializer(ttaaiis, many=True)
        return Response(serilizer.data, status=status.HTTP_200_OK)

class TTAAiiListSansAutorisation(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request):
        ttaaiis_avec_autorissation = CircuitsAutorises.objects.filter().values("ttaaii")
        ttaaiis_avec_autorissation_str = []
        for ttaaii in ttaaiis_avec_autorissation:
            ttaaiis_avec_autorissation_str.append(str(ttaaii["ttaaii"]))
        ttaaiis = TTAAii.objects.all()
        ttaaiis = [ttaaii for ttaaii in ttaaiis if str(ttaaii.id) not in ttaaiis_avec_autorissation_str]                 
        serilizer = TTAAiiSetSerializer(ttaaiis, many=True)
        return Response(serilizer.data, status=status.HTTP_200_OK)

class TTAAiiList(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        kwargs = {}
        if "ttaaii" in params:
            kwargs["ttaaii__iregex"] = "^" + params["ttaaii"] + ".*"
        if "cccc" in params:
            kwargs["cccc__iregex"] = "^" + params["cccc"] + ".*"
        if kwargs:
            ttaaiis = TTAAii.objects.filter(**kwargs).order_by('ttaaii')
        else:
            ttaaiis = TTAAii.objects.all().order_by('ttaaii')
        try:
            paginator = Paginator(ttaaiis, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"reponse": 'aucun élément trouvé'}, status=status.HTTP_204_NO_CONTENT)
        serializer = TTAAiiSetSerializer(page, many=True)
        return Response({'elements':serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                         'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)
    def post(self, request, elmbypage=-1, numpage=-1):
        data = request.data
        if 'ttaaii' in data and 'cccc' in data:
            try:
                data["ttaaii"] = unicodedata.normalize('NFD', data["ttaaii"])\
                    .encode('ascii', 'ignore')\
                    .decode("utf-8")\
                    .upper()
            except:
                return Response({"erreur":"format TTAAii inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                data["cccc"] = unicodedata.normalize('NFD', data["cccc"])\
                        .encode('ascii', 'ignore')\
                        .decode("utf-8")\
                        .upper()
            except:
                return Response({"erreur":"format CCCC inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            if data['cccc'] != '':
                data['expression'] = data['ttaaii'] + '.*' + data['cccc'] + '.*'
                data['expression2'] = ("^" + data['ttaaii'] + '.*' + data['cccc'] + '.*' + "$").replace("/",".")
            else:
                data['expression'] = data['ttaaii'] + '.*'
                data['expression2'] = ("^" + data['ttaaii'] + '.*' + "$").replace("/", ".")
            ttaaii_serializer = TTAAiiSetSerializer(data=data)
            if ttaaii_serializer.is_valid():
                ttaaii_serializer.save()
                if "circuits" in data:
                    ttaaii = TTAAii.objects.get(id=ttaaii_serializer.data["id"])
                    ttaaii.circuit_set.add(*data["circuits"])
                ajout_alarme(request, "création d'un entête : " + ttaaii_serializer.data["ttaaii"] + " " + ttaaii_serializer.data["cccc"], "action")
                return Response(ttaaii_serializer.data, status=status.HTTP_200_OK)
            else:
                return Response(ttaaii_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class TTAAiiDetails(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, pk):
        try:
            ttaaii = TTAAii.objects.prefetch_related(Prefetch("circuit_set", to_attr="circuits_routes")).get(id=pk)
        except TTAAii.DoesNotExist:
            return Response({"erreur": "TTAAii introuvable"}, status=status.HTTP_404_NOT_FOUND)
        circuits = Circuit.objects.exclude(Q(type_voie="collecte") | Q(type_voie="telechargement_http") | Q(type_voie="telechargement_ftp"))
        ttaaii.circuits_non_routes = [circuit for circuit in circuits if circuit not in ttaaii.circuits_routes]
        serializer = TTAAiiCircuitGetSerializer(ttaaii)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        data = request.data
        if 'ttaaii' in data and 'cccc' in data and "circuits" in data:
            try:
                ttaaii = TTAAii.objects.get(id=pk)
            except:
                return Response({"erreur": "TTAAii introuvable"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                data["ttaaii"] = unicodedata.normalize('NFD', data["ttaaii"])\
                    .encode('ascii', 'ignore')\
                    .decode("utf-8")\
                    .upper()
            except:
                return Response({"erreur":"format TTAAii inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                data["cccc"] = unicodedata.normalize('NFD', data["cccc"])\
                        .encode('ascii', 'ignore')\
                        .decode("utf-8")\
                        .upper()
            except:
                return Response({"erreur":"format CCCC inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            if data['cccc'] != '':
                data['expression'] = data['ttaaii'] + '.*' + data['cccc'] + '.*'
                data['expression2'] = ("^" + data['ttaaii'] + '.*' + data['cccc'] + '.*' + "$").replace("/",".")
            else:
                data['expression'] = data['ttaaii'] + '.*'
                data['expression2'] = ("^" + data['ttaaii'] + '.*' + "$").replace("/", ".")
            ttaaii_serializer = TTAAiiSetSerializer(ttaaii, data=data, partial=True)
            if ttaaii_serializer.is_valid():
                ttaaii_serializer.save()
                ttaaii.circuit_set.clear()
                ttaaii.circuit_set.add(*data["circuits"])
                ajout_alarme(request, "modification de l'entête : " + ttaaii_serializer.data["ttaaii"] + " " + ttaaii_serializer.data["cccc"], "action")
                return Response(ttaaii_serializer.data, status=status.HTTP_200_OK)
            else:
                return Response(ttaaii_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)
    def delete(self, request, pk):
        try:
            ttaaii = TTAAii.objects.get(id=pk)
            ajout_alarme(request, "suppression de l'entête : " + ttaaii.ttaaii + " " + ttaaii.cccc, "action")
            ttaaii.delete()
        except:
            return Response({"erreur": "TTAAii introuvable"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"reponse": "TTAAii supprimé"}, status=status.HTTP_204_NO_CONTENT)

class TTAAiiCompilationList(APIView) :
    permission_classes = [ConfigPermission]
    def get(self, request) :
        try :
            kwargs = {}
            kwargs["ttaaii__regex"] = "[^/]"
            kwargs["cccc__regex"] = "[^/]"
            ttaaiis = TTAAii.objects.filter(**kwargs).order_by('ttaaii')
            ttaaii_serializer = TTAAiiGetSerializer(ttaaiis, many=True)
            return Response(ttaaii_serializer.data, status=status.HTTP_200_OK)
        except :
            return Response({"erreur": "Contenu introuvable"}, status=status.HTTP_400_BAD_REQUEST)

class TTAAiiExporterConfig(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request):
        ttaaiis = TTAAii.objects.all()
        root = ET.Element("ttaaiis")
        for ttaaii_object in ttaaiis:
            ttaaii = ET.SubElement(root, "ttaaii_config")
            ET.SubElement(ttaaii, "id").text = str(ttaaii_object.id)
            ET.SubElement(ttaaii, "ttaaii").text = str(ttaaii_object.ttaaii)
            ET.SubElement(ttaaii, "cccc").text = str(ttaaii_object.cccc)
            ET.SubElement(ttaaii, "expression").text = str(ttaaii_object.expression)
            ET.SubElement(ttaaii, "controle_duplication").text = str(ttaaii_object.controle_duplication)
            ET.SubElement(ttaaii, "conversion_tac").text = str(ttaaii_object.conversion_tac)
            ET.SubElement(ttaaii, "entete_conversion").text = str(ttaaii_object.entete_conversion)
            ET.SubElement(ttaaii, "priorite").text = str(ttaaii_object.priorite)
            ET.SubElement(ttaaii, "message_expire").text = str(ttaaii_object.message_expire)
            ET.SubElement(ttaaii, "corriger").text = str(ttaaii_object.corriger)
            ET.SubElement(ttaaii, "volume_c").text = str(ttaaii_object.volume_c)
            ET.SubElement(ttaaii, "delais_avant_expiration").text = str(ttaaii_object.delais_avant_expiration)
            ET.SubElement(ttaaii, "delais_avance").text = str(ttaaii_object.delais_avance)
            ET.SubElement(ttaaii, "delais_retard").text = str(ttaaii_object.delais_retard)
            ET.SubElement(ttaaii, "horaires_reception").text = str(ttaaii_object.horaires_reception)
            ET.SubElement(ttaaii, "confidentiel").text = str(ttaaii_object.confidentiel)
            ET.SubElement(ttaaii, "clonage_entete").text = str(ttaaii_object.clonage_entete)
            ET.SubElement(ttaaii, "message_service").text = str(ttaaii_object.message_service)
        if not os.path.exists(MEDIA):
            os.mkdir(MEDIA)
        output_file = ET.ElementTree(root)
        file_name = MEDIA + "configuration_ttaaii_" + datetime.now().strftime("%Y-%m-%dT%H.%M.%S.%f") + ".xml"
        output_file.write(file_name, xml_declaration=True, method="xml", encoding='utf-8')
        return Response({"link":MEDIA_LINK + file_name}, status=status.HTTP_200_OK)