from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from ametcom2_backend.permissions import *
from rest_framework.permissions import IsAuthenticated
from groupe_circuits.models import GroupeCircuits
from groupe_circuits.serializers import GroupeCircuitsSetSerializer, GroupeCircuitsGetSerializer
from utils.alarme import ajout_alarme

class GroupeCircuitsList(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, elmbypage=-1, numpage=-1):
        params = request.query_params
        kwargs = {}
        if "nom" in params:
            kwargs["nom__icontains"] = params["nom"]
        groupe_circuits = GroupeCircuits.objects.filter(**kwargs).order_by('nom')
        if elmbypage!=-1 and numpage!=-1:
            try:
                paginator = Paginator(groupe_circuits, elmbypage)
                page = paginator.page(numpage)
            except:
                return Response({"reponse": 'aucun élément trouvé'}, status=status.HTTP_204_NO_CONTENT)
            serializer = GroupeCircuitsGetSerializer(page, many=True)
            return Response({'elements':serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                            'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)
        else:
            serializer = GroupeCircuitsGetSerializer(groupe_circuits, many=True)
            return Response({'elements':serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                            'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)

class GroupeCircuitsAdd(APIView):
    permission_classes = [ConfigPermission]
    def post(self, request, elmbypage=-1, numpage=-1):
        groupe_circuits_serializer = GroupeCircuitsSetSerializer(data=request.data)
        if groupe_circuits_serializer.is_valid():
            groupe_circuits_serializer.save()
            ajout_alarme(request, "création d'un groupe de circuits : " + groupe_circuits_serializer.data["nom"], "action")
            return Response(groupe_circuits_serializer.data, status=status.HTTP_201_CREATED)
        return Response(groupe_circuits_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class GroupeCircuitsDetails(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, pk):
        try:
            groupe_circuits = GroupeCircuits.objects.prefetch_related("circuits").get(id=pk)
        except GroupeCircuits.DoesNotExist:
            return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
        groupe_circuits_serializer = GroupeCircuitsGetSerializer(groupe_circuits)
        return Response(groupe_circuits_serializer.data, status=status.HTTP_200_OK)
    
    def put(self, request, pk):
        try:
            groupe_circuits = GroupeCircuits.objects.get(id=pk)
        except GroupeCircuits.DoesNotExist:
            return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
        groupe_circuits_serializer = GroupeCircuitsSetSerializer(groupe_circuits, data=request.data, partial=True)
        if groupe_circuits_serializer.is_valid():
            groupe_circuits_serializer.save()
            ajout_alarme(request, "modification du groupe de circuits : " + groupe_circuits_serializer.data["nom"], "action")
            return Response(groupe_circuits_serializer.data, status=status.HTTP_200_OK)
        return Response(groupe_circuits_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            groupe_circuit = GroupeCircuits.objects.get(id=pk)
            ajout_alarme(request, "suppression du groupe de circuits : " + groupe_circuit.nom, "action")
            groupe_circuit.delete()
        except GroupeCircuits.DoesNotExist:
            return Response({"erreur": " element introuvable"}, status=status.HTTP_404_NOT_FOUND)
        return Response({"reponse": "élément supprimé avec succès"}, status=status.HTTP_204_NO_CONTENT)