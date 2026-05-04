from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from ametcom2_backend.permissions import *
from circuits_autorises.models import CircuitsAutorises
from circuits_autorises.serializers import CircuitsAutorisesGetSerializer, CircuitsAutorisesSetSerializer
from ttaaii.models import TTAAii
from utils.alarme import ajout_alarme

class CircuitsAutorisesList(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, elmbypage=10, numpage=1):
        circuits_autorises = CircuitsAutorises.objects.all().order_by('ttaaii')
        try:
            paginator = Paginator(circuits_autorises, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"reponse": 'aucun élément trouvé'}, status=status.HTTP_204_NO_CONTENT)
        serializer = CircuitsAutorisesGetSerializer(page, many=True)
        return Response({'elements':serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                         'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)
    
    def post(self, request, elmbypage=-1, numpage=-1):
        serializer = CircuitsAutorisesSetSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            ttaaii = TTAAii.objects.get(id=serializer.data["ttaaii"])
            ajout_alarme(request, "création d'une autorisation pour les circuits pout l'entête : " + ttaaii.ttaaii + " " + ttaaii.cccc, "action")
            return Response(serializer.data, status=status.HTTP_200_OK)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CircuitsAutorisesDetails(APIView):
    permission_classes = [ConfigPermission]
    def put(self, request, pk):
        try:
            circuits_autorises = CircuitsAutorises.objects.get(id=pk)
        except CircuitsAutorises.DoesNotExist:
            return Response({"erreur": "aucun élément trouvé"}, status=status.HTTP_404_NOT_FOUND)
        serializer = CircuitsAutorisesSetSerializer(circuits_autorises, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            ttaaii = TTAAii.objects.get(id=serializer.data["ttaaii"])
            ajout_alarme(request, "modification de l'autorisation pour les circuits : " + ttaaii.ttaaii + " " + ttaaii.cccc, "action")
            return Response(serializer.data, status=status.HTTP_200_OK)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            circuits_autorises = CircuitsAutorises.objects.select_related("ttaaii").get(id=pk)
            ttaaii = TTAAii.objects.get(id=str(circuits_autorises.ttaaii.id))
            ajout_alarme(request, "suppression de l'autorisation pour les circuits : " + ttaaii.ttaaii + " " + ttaaii.cccc, "action")
            circuits_autorises.delete()
        except CircuitsAutorises.DoesNotExist:
            return Response({"erreur": "aucun élément trouvé"}, status=status.HTTP_404_NOT_FOUND)
        return Response({"reponse": "élément supprimé"}, status=status.HTTP_204_NO_CONTENT)