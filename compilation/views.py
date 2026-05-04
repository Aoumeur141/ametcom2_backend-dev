from django.utils import timezone as tz
from django.db.models import Prefetch
from compilation.models import Compilation
from station.models import Station
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from ametcom2_backend.permissions import *
from django.core.paginator import Paginator
from compilation.serializers import CompilationSetSerializer,CompilationGetSerializer
from croniter import croniter
from datetime import datetime

class CompilationListDetail(APIView) :
    permission_classes = [ConfigPermission]
    def get(self, request, elmbypage=10, numpage=1):
        params = request.query_params
        kwargs = {}
        if "nom" in params:
            kwargs["nom__icontains"] = params["nom"]
        if "groupe_stations" in params:
            kwargs["groupe_station__nom__icontains"] = params["groupe_stations"]
        if "ttaaii" in params:
            kwargs["ttaaii__ttaaii__istartswith"] = params["ttaaii"]
        if "cccc" in params:
            kwargs["ttaaii__cccc__istartswith"] = params["cccc"]
        compilations = Compilation.objects.filter(**kwargs).select_related(
            "ttaaii", 
            "groupe_station"
        ).prefetch_related(
            Prefetch("groupe_station__stations", queryset=Station.objects.all().order_by("nom"))
        ).order_by("nom")
        try:
            paginator = Paginator(compilations, elmbypage)
            page = paginator.page(numpage)
        except:
            return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
        compilation_serializer = CompilationGetSerializer(page, many = True)
        for compilation in compilation_serializer.data :
            compilation["jour_compilation"] = compilation["jour_compilation"].split(",")
            compilation["delai_compilation"] = str(compilation["delai_compilation"] )
            compilation["frequence_compilation"] = str(compilation["frequence_compilation"] )
        return Response({"elements":compilation_serializer.data,"nb_elements":paginator.count,"nb_pages":paginator.num_pages,"num_page":numpage,
                         "elm_by_page":elmbypage,"page_has_next":page.has_next(),"page_has_previous":page.has_previous()}, status=status.HTTP_200_OK)

class CompilationAddElement(APIView):
    permission_classes = [ConfigPermission]
    def post(self, request) :
        data = request.data
        if "ttaaii" in data  :
            if "jour_compilation" in data and "frequence_compilation" in data and "heure_compilation" in data and "minute_compilation" in data :
                cron_exp = get_cron_expression(data["jour_compilation"],int(data["frequence_compilation"]), data["heure_compilation"],data["minute_compilation"] )
                if croniter.is_valid(cron_exp) :
                    iter = croniter(cron_exp, tz.now())
                    next_iter =  iter.get_next(datetime)
                    comp = {
                        "nom" : data["nom"],
                        "expression_cron" : cron_exp,
                        "next_iter" : next_iter,
                        "minute_compilation" : data["minute_compilation"],
                        "heure_compilation" :  data["heure_compilation"],
                        "jour_compilation" : ','.join(data["jour_compilation"]),
                        "frequence_compilation" : int(data["frequence_compilation"]),
                        "autoriser_null" : data["autoriser_null"] ,
                        "delai_compilation" : int(data["delai_compilation"]),
                        "groupe_station" : data["groupe_station"]["id"],
                        "ttaaii" : data["ttaaii"]["id"],
                        "pretraitement" : data["pretraitement"],
                    }
                  
                    compilation_serializer = CompilationSetSerializer(data = comp)
                    if compilation_serializer.is_valid() :
                        compilation_serializer.save()
                        return Response( {"reponse" : "Compilation ajoutée"}, status = status.HTTP_201_CREATED)
                    else :
                        return Response({"erreur" : "Création impossible"}, status=status.HTTP_400_BAD_REQUEST) 
                else :
                    return Response({"erreur" : "Expression Cron invalide"}, status=status.HTTP_400_BAD_REQUEST)
            else :
                return Response({"erreur" : "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)
        else :
            return Response({"erreur" : "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST) 

class CompilationDetails(APIView) :
    permission_classes = [ConfigPermission]
    def get(self, request, pk) :
        try:
            compilation = Compilation.objects.select_related("ttaaii", "groupe_station").get(id=pk)
            compilation_serializer = CompilationGetSerializer(compilation)
            compilation_serializer.data["jour_compilation"] = compilation_serializer.data["jour_compilation"].split(",")
            compilation_serializer.data["delai_compilation"] = str(compilation_serializer.data["delai_compilation"] )
            compilation_serializer.data["frequence_compilation"] = str(compilation_serializer.data["frequence_compilation"] )
            return Response(compilation_serializer.data, status=status.HTTP_200_OK)
        except:
            return Response({"erreur": "Comoilation introuvable"}, status=status.HTTP_400_BAD_REQUEST)
    def put(self, request, pk):
        data = request.data
        try:
            compilation = Compilation.objects.get(id=pk)
        except:
            return Response({"erreur": "Comoilation introuvable"}, status=status.HTTP_400_BAD_REQUEST)
        if "ttaaii" in data : 
            if "jour_compilation" in data and "frequence_compilation" in data and "heure_compilation" in data and "minute_compilation" in data :
                cron_exp = get_cron_expression(data["jour_compilation"],int(data["frequence_compilation"]), data["heure_compilation"],data["minute_compilation"] )
                if croniter.is_valid(cron_exp) :
                    iter = croniter(cron_exp, tz.now())
                    comp = {
                        "id" : compilation.id , 
                        "nom" : data["nom"],
                        "expression_cron" : cron_exp,
                        "next_iter" : iter.get_next(datetime),
                        "minute_compilation" : data["minute_compilation"],
                        "heure_compilation" :  data["heure_compilation"],
                        "jour_compilation" : ','.join(data["jour_compilation"]),
                        "frequence_compilation" : int(data["frequence_compilation"]),
                        "autoriser_null" : data["autoriser_null"] ,
                        "delai_compilation" : int(data["delai_compilation"]),
                        "groupe_station" : data["groupe_station"]["id"],
                        "ttaaii" : data["ttaaii"]["id"],
                        "pretraitement" : data["pretraitement"],
                    }
                    compilation_serializer = CompilationSetSerializer(compilation, data=comp, partial=True)
                    if compilation_serializer.is_valid():
                        compilation_serializer.save()
                        return Response(compilation_serializer.data, status=status.HTTP_200_OK)
                    else:
                        return Response(compilation_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                else :
                    return Response({"erreur" : "Expression Cron invalide"}, status=status.HTTP_400_BAD_REQUEST)
            else :
                return Response({"erreur" : "requête mal formée"}, status=status.HTTP_400_BAD_REQUEST)
        else :
            return Response({"erreur" : "requête mal formée, TTAAii introuvable"}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            Compilation.objects.get(id=pk).delete()
        except:
            return Response({"erreur": "Compilation introuvable"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"reponse": "Compilation supprimée"}, status=status.HTTP_200_OK)

def get_cron_expression(days, freqperday, hour, minute ) :
    cron_exp = ""   
    nb_min = 24*60/freqperday
    nb_min = int(nb_min)
    if nb_min >= 60 :
        cron_exp += ",".join(minute.split("/")) + " "
        nb_min = int(nb_min/60)
        hour_step = int(hour)
        cron_exp += hour
        while hour_step + nb_min <24 :
            hour_step = hour_step + nb_min
            cron_exp += "," + str(hour_step)
        cron_exp = cron_exp + " "
    else :
        if "/" in minute :
            cron_exp += ",".join(minute.split("/"))
        else :
            minute_step = int(minute)
            cron_exp += str(minute_step)
            while minute_step + nb_min <60 :
                minute_step = minute_step + nb_min
                cron_exp += "," + str(minute_step)
        cron_exp = cron_exp + " * "
    if len(days) == 31 :
        cron_exp += "* "
    else :
        cron_exp += ','.join(days) + " "
    cron_exp += "* *"
    return cron_exp