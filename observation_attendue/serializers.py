from rest_framework import serializers
from observation_attendue.models import ObservationAttendue
from groupe_stations.serializers import GroupeStationsGetSerializer

class ObservationAttendueGetSerializer(serializers.ModelSerializer):
    groupe_stations = GroupeStationsGetSerializer(read_only=True)
    class Meta:
        model = ObservationAttendue
        fields = ('__all__')

class ObservationAttendueSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = ObservationAttendue
        fields = ('__all__')
