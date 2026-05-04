from rest_framework import serializers
from alerte_station.models import AlerteStation
from entete_message.serializers import EnteteMessageSetSerializer

class AlerteStationGetSerializer(serializers.ModelSerializer):
    message = EnteteMessageSetSerializer()

    class Meta:
        model = AlerteStation
        fields = ('__all__')

class AlerteStationSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlerteStation
        fields = ('__all__')