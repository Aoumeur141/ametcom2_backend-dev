from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, AllowAny
from ametcom2_backend.permissions import *
from core.models import User
from core.serializers import UserRegistrationSerializer, SuperUserRegistrationSerializer, UserLoginSerializer, \
                             UserSerializer, UserEmailAndNameSerializer, UserTTAAiiSerializer, TTAAiiSetSerializer
from circuit.models import Circuit
from ttaaii.models import TTAAii

class UserList(APIView):
    permission_classes = [IsAdminUser]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        kwargs = {}
        if "email" in params and "nom" in params:
            if params["email"] != "":
                kwargs["email__icontains"] = params["email"]
            if params["nom"] != "":
                kwargs["name__icontains"] = params["nom"]
        if kwargs:
            users = User.objects.filter(**kwargs).order_by('email')
        else:
            users = User.objects.all().order_by('email')
        try:
            paginator = Paginator(users, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"reponse": 'aucun élément trouvé'}, status=status.HTTP_204_NO_CONTENT)
        serializer = UserSerializer(page, many=True)
        return Response({'elements':serializer.data,'nb_elements':paginator.count,'nb_pages':paginator.num_pages,'num_page':numpage,
                         'elm_by_page':elmbypage,'page_has_next':page.has_next(),'page_has_previous':page.has_previous()}, status=status.HTTP_200_OK)

class UserRegistrationView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        data_query = request.query_params
        data = request.data
        if 'type' in data_query and 'name' in data and 'email' in data and 'password1' in data and 'password2' in data:
            if data_query['type'] == 'user':
                serializer = UserRegistrationSerializer(data=request.data)
            elif data_query['type'] == 'admin':
                serializer = SuperUserRegistrationSerializer(data=request.data)
            else:
                return Response({"erreur": "requête mal formée"}, status = status.HTTP_400_BAD_REQUEST)
            if data['password1'] != data['password2']:
                return Response({"erreur": "password1 et password2 ne sont pas egaux"}, status = status.HTTP_400_BAD_REQUEST)
            else:
                data['password'] = data['password1']
            print(data)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            else:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response({"erreur": "requête mal formée"}, status = status.HTTP_400_BAD_REQUEST)

class UserLoginView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            response = {
                'token' : serializer.data['token']
            }
            return Response(response, status=status.HTTP_200_OK)
        else:
            return Response({"erreur": "email ou mot de passe incorrect"}, status = status.HTTP_400_BAD_REQUEST)

class UserDetails(APIView):
    permission_classes = [IsAdminUser]
    def get(self, request, pk, format=None):
        try:
            user = User.objects.prefetch_related("ttaaii").get(id=pk)
        except User.DoesNotExist:
            return Response({"reponse": 'utilisateur introuvable'}, status=status.HTTP_404_NOT_FOUND)
        routage = [ttaaii.id for ttaaii in user.ttaaii.all()]
        autre_ttaaii = TTAAii.objects.all().exclude(id__in=routage)
        user.non_route = autre_ttaaii
        serializer = UserTTAAiiSerializer(user)
        return Response(serializer.data, status=status.HTTP_200_OK)
        
    def put(self, request, pk, format=None):
        data = request.data
        if 'password1' in data and 'password2' in data:
            if data['password1'] != data['password2']:
                return Response({"reponse": ' password 1 et password 2 ne sont pas identiques'}, status=status.HTTP_404_NOT_FOUND)
            try:
                user = User.objects.get(pk=pk)
                user.set_password(data['password1'])
                user.save()
                return Response({"reponse": 'mot de passé modifié avec succès'}, status=status.HTTP_200_OK)
            except User.DoesNotExist:
                return Response({"reponse": 'utilisateur introuvable'}, status=status.HTTP_404_NOT_FOUND)
        return Response({'erreur': 'requête mal formée'}, status=status.HTTP_400_BAD_REQUEST)
    
    def patch(self, request, pk, format=None):
        data = request.data
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_404_NOT_FOUND)
        if 'email' in data and 'name' in data:
            data.pop('password', None)
            data.pop('is_superuser', None)
            data.pop('is_staff', None)
            data.pop('is_collecte', None)
            serializer = UserSerializer(user, data=data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_200_OK)
            else:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({"erreur": "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk, format=None):
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response({"erreur": "Utilisateur introuvable"}, status=status.HTTP_404_NOT_FOUND)
        if str(request.user) == str(user.email):
            return Response({"erreur": "Vous ne pouvez pas supprimer votre propre compte"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            Circuit.objects.get(id=user.circuit).delete()
        except:
            pass
        user.delete()
        return Response({"response": "Utilisateur supprimé"}, status=status.HTTP_204_NO_CONTENT)

class UserSansCircuit(APIView):
    permission_classes = [IsAdminUser|IsConfigPermission|IsUserPermission]
    def get(self, request):
        users = User.objects.filter(is_collecte=False)
        user_serializer = UserEmailAndNameSerializer(users, many=True)
        return Response(user_serializer.data, status=status.HTTP_200_OK)
