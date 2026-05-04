from groupe_stations.serializers import GroupeStationsGetSerializer
from ttaaii.serializers import TTAAiiGetSerializer
from rest_framework import serializers
from compilation.models import Compilation

class CompilationSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Compilation
        fields = ('__all__')

class CompilationGetSerializer(serializers.ModelSerializer):
    ttaaii = TTAAiiGetSerializer(read_only=True)
    groupe_station = GroupeStationsGetSerializer(read_only = True)
    class Meta:
        model = Compilation
        fields = ['id','nom','minute_compilation','heure_compilation','jour_compilation','frequence_compilation','autoriser_null','delai_compilation','groupe_station','pretraitement','ttaaii']