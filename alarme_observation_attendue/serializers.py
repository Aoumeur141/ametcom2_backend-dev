from rest_framework import serializers
from alarme_observation_attendue.models import AlarmeObservationAttendue

class AlarmeObservationAttendueGetSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlarmeObservationAttendue
        fields = ('__all__')

class AlarmeObservationAttendueSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlarmeObservationAttendue
        fields = ('__all__')