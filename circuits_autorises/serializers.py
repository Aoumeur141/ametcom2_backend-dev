from rest_framework import serializers
from circuits_autorises.models import CircuitsAutorises
from circuit.serializers import CircuitSetSerializer
from ttaaii.serializers import TTAAiiSetSerializer

class CircuitsAutorisesGetSerializer(serializers.ModelSerializer):
    ttaaii = TTAAiiSetSerializer(read_only=True)
    circuits = CircuitSetSerializer(read_only=True, many=True)

    class Meta:
        model = CircuitsAutorises
        fields = ('__all__')

class CircuitsAutorisesSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = CircuitsAutorises
        fields = ('__all__')
