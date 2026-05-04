from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from ametcom2_backend.permissions import *
from pays.models import Pays
from pays.serializers import PaysSerializer
from utils.alarme import ajout_alarme
import unicodedata

class PaysList(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, elmbypage=-1, numpage=-1):
        params = request.query_params
        kwargs = {}
        if "nom" in params:
            kwargs["nom__icontains"] = params["nom"]
        if "code_omm" in params:
            kwargs["code_omm__istartswith"] = params["code_omm"]
        if kwargs:  
            pays = Pays.objects.filter(**kwargs).order_by('nom')
        else:
            pays = Pays.objects.all().order_by('nom')
        if elmbypage != -1 and numpage != -1:
            try:
                paginator = Paginator(pays, elmbypage)
                page = paginator.page(numpage)
            except:
                return Response({"reponse": 'aucun élément trouvé'}, status=status.HTTP_204_NO_CONTENT)
            serializer = PaysSerializer(page, many=True)
            return Response({'elements':serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                         'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)
        else:
            serializer = PaysSerializer(pays, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

class PaysAdd(APIView):
    permission_classes = [ConfigPermission]
    def post(self, request, elmbypage=-1, numpage=-1):
        data = request.data
        if "nom" in data and "code_omm":
            try:
                data["nom"] = unicodedata.normalize('NFD', data["nom"])\
                    .encode('ascii', 'ignore')\
                    .decode("utf-8")\
                    .upper()
            except:
                return Response({"erreur":"format nom inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                data["code_omm"] = unicodedata.normalize('NFD', data["code_omm"])\
                    .encode('ascii', 'ignore')\
                    .decode("utf-8")\
                    .upper()
            except:
                return Response({"erreur":"format code OMM inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            pays_serializer = PaysSerializer(data=data)
            if pays_serializer.is_valid():
                pays_serializer.save()
                ajout_alarme(request, "ajout d'un pays : " + pays_serializer.data["nom"], "action")
                return Response(pays_serializer.data, status=status.HTTP_201_CREATED)
            return Response(pays_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class PaysDetails(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, pk):
        try:
            pays = Pays.objects.prefetch_related("circuits").get(id=pk)
        except Pays.DoesNotExist:
            return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
        pays_serializer = PaysSerializer(pays)
        return Response(pays_serializer.data, status=status.HTTP_200_OK)
    
    def put(self, request, pk):
        data = request.data
        if "nom" in data:
            try:
                data["nom"] = unicodedata.normalize('NFD', data["nom"])\
                    .encode('ascii', 'ignore')\
                    .decode("utf-8")\
                    .upper()
            except:
                return Response({"erreur":"format nom inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                data["code_omm"] = unicodedata.normalize('NFD', data["code_omm"])\
                    .encode('ascii', 'ignore')\
                    .decode("utf-8")\
                    .upper()
            except:
                return Response({"erreur":"format nom inconnu"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                pays = Pays.objects.get(id=pk)
            except Pays.DoesNotExist:
                return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
            pays_serializer = PaysSerializer(pays, data=request.data, partial=True)
            if pays_serializer.is_valid():
                pays_serializer.save()
                ajout_alarme(request, "modification des informations du pays : " + pays_serializer.data["nom"], "action")
                return Response(pays_serializer.data, status=status.HTTP_200_OK)
            return Response(pays_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            pays = Pays.objects.get(id=pk)
            ajout_alarme(request, "suppression du pays : " + pays.nom, "action")
            pays.delete()
        except Pays.DoesNotExist:
            return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
        return Response({"reponse": "élément supprimé avec succès"}, status=status.HTTP_204_NO_CONTENT)