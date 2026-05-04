from rest_framework import serializers
from ttaaii.models import TTAAii
from circuit.models import Circuit

class CircuitSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Circuit
        fields = ('id', 'nom')

class TTAAiiSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = TTAAii
        fields = ('__all__')

class TTAAiiGetSerializer(serializers.ModelSerializer):
    class Meta:
        model = TTAAii
        fields = ('id','ttaaii', 'cccc')

class TTAAiiCircuitGetSerializer(serializers.ModelSerializer):
    circuits_routes = CircuitSetSerializer(many=True)
    circuits_non_routes = CircuitSetSerializer(many=True)
    class Meta:
        model = TTAAii
        fields = ('__all__')

