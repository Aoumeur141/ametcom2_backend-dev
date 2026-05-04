from rest_framework import serializers
from planification.models import Planification
from circuit.serializers import CircuitSetSerializer
from ttaaii.serializers import TTAAiiSetSerializer

class PlanificationGetSerializer(serializers.ModelSerializer):
    circuits = CircuitSetSerializer(read_only=True, many=True)
    ttaaii = TTAAiiSetSerializer()
    class Meta:
        model = Planification
        fields = ('__all__')

class PlanificationSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Planification
        fields = ('__all__')