from rest_framework import serializers
from station.models import Station
from pays.serializers import PaysSerializer

class StationGetSerializer(serializers.ModelSerializer):
    pays = PaysSerializer(read_only=True)
    class Meta:
        model = Station
        fields = ('__all__')

class StationSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Station
        fields = ('__all__')
        
class StationObservationSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Station
        fields = ('id','code_oaci','code_omm')