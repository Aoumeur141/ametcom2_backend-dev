from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from ametcom2_backend.permissions import *
from document.models import Document
from document.serializers import DocumentSerializer
from utils.alarme import ajout_alarme

class DocuementAll(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request):
        documents = Document.objects.all().order_by('nom')
        serializer = DocumentSerializer(documents, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class DocumentList(APIView):
    permission_classes = [ConfigPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        kwargs = {}
        if "nom" in params:
            kwargs["nom__icontains"] = params["nom"]
        if "priorite" in params:
            kwargs["priorite"] = params["priorite"]
        documents = Document.objects.filter(**kwargs).order_by('nom')
        try:
            paginator = Paginator(documents, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"reponse": 'aucun élément trouvé'}, status=status.HTTP_204_NO_CONTENT)
        serializer = DocumentSerializer(page, many=True)
        return Response({'elements':serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                         'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)
    def post(self, request, elmbypage=-1, numpage=-1):
        data = request.data
        if "ttaaii" in data or "cccc" in data and ("ttaaii" not in data or "cccc" not in data):
            Response({"erreur": "les champs ttaaii et cccc doivent être présents ou absents en même temps"}, status=status.HTTP_400_BAD_REQUEST)
        elif "ttaaii" in data and "cccc" in data:
            if "/" in data["ttaaii"] or "/" in data["cccc"]:
                Response({"erreur": "les champs ttaaii et cccc ne doivent pas contenir le caractère \\"}, status=status.HTTP_400_BAD_REQUEST)
        serializer = DocumentSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            ajout_alarme(request, "ajout du document : " + serializer.data["nom"], "action")
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class DocumentDetails(APIView):
    permission_classes = [ConfigPermission]
    def put(self, request, pk):
        data = request.data
        if "ttaaii" in data or "cccc" in data and ("ttaaii" not in data or "cccc" not in data):
            Response({"erreur": "les champs ttaaii et cccc doivent être présents ou absents en même temps"}, status=status.HTTP_400_BAD_REQUEST)
        elif "ttaaii" in data and "cccc" in data:
            if "/" in data["ttaaii"] or "/" in data["cccc"]:
                Response({"erreur": "les champs ttaaii et cccc ne doivent pas contenir le caractère \\"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            document = Document.objects.get(id=pk)
        except:
            return Response({"erreur": "document introuvable"}, status=status.HTTP_400_BAD_REQUEST)
        serializer = DocumentSerializer(document, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            ajout_alarme(request, "modification du document : " + serializer.data["nom"], "action")
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    def delete(self, request, pk):
        try:
            document = Document.objects.get(id=pk)
            ajout_alarme(request, "suppression du document : " + document.nom, "action")
            document.delete()
        except:
            return Response({"erreur": "document introuvable"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"reponse": "document supprimé"}, status=status.HTTP_204_NO_CONTENT)
