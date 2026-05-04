from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from ametcom2_backend.permissions import *
from modele_message.models import ModeleMessage
from core.models import User
from modele_message.serializers import ModeleMessageSerializer
from utils.alarme import ajout_alarme

class ModeleMessageList(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        modeles_message = ModeleMessage.objects.all().order_by('titre')
        serializer = ModeleMessageSerializer(modeles_message, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class ModeleMessageAdd(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def post(self, request):
        data = request.data
        ajout = False
        try:
            user = User.objects.get(email=request.user)
        except User.DoesNotExist:
            return Response({"erreur": "Utilisateur introuvable"}, status=status.HTTP_404_NOT_FOUND)
        if str(user.id) == data["user"]:
            if "id" in data and data["id"] != "":
                try:
                    modele_message = ModeleMessage.objects.get(id=data["id"])
                    serializer = ModeleMessageSerializer(modele_message, data=data, partial=True)
                    ajout = True
                except Exception as e:
                    return Response({"erreur": "element introuvable"}, status=status.HTTP_404_NOT_FOUND)
            else:
                serializer = ModeleMessageSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                if ajout:
                    ajout_alarme(request, "création d'un modèle de message : " + serializer.data["titre"], "action")
                else:
                    ajout_alarme(request, "modification du modèle de message : " + serializer.data["titre"], "action")
                return Response(serializer.data, status=status.HTTP_200_OK)
            else:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

class ModeleMessageDetails(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def delete(self, request, pk):
        try:
            modele_message = ModeleMessage.objects.get(id=pk)
            ajout_alarme(request, "suppression du modèle de message : " + modele_message.titre, "action")
            modele_message.delete()
        except ModeleMessage.DoesNotExist:
            return Response({"erreur": "aucun élément trouvé"}, status=status.HTTP_404_NOT_FOUND)
        return Response({"reponse": "élément supprimé"}, status=status.HTTP_204_NO_CONTENT)