from rest_framework import serializers
from groupe_stations.models import GroupeStations
from station.serializers import StationSetSerializer

class GroupeStationsSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = GroupeStations
        fields = ('__all__')

class GroupeStationsGetSerializer(serializers.ModelSerializer):
    stations = StationSetSerializer(read_only=True, many=True)
    class Meta:
        model = GroupeStations
        fields = ('__all__')

class GroupeStationsGetSerializerCompilation(serializers.ModelSerializer):
    class Meta:
        model = GroupeStations
        fields = ['id', 'nom']
