from rest_framework import serializers
from observation.models import Observation

class ObservationGetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Observation
        fields = ('__all__')
