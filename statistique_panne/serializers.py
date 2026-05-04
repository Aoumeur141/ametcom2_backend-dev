from rest_framework import serializers
from statistique_panne.models import StatistiquePanne
from circuit.serializers import CircuitSetSerializer

class StatistiquePanneGetSerializer(serializers.ModelSerializer):
    circuit = CircuitSetSerializer(read_only=True)
    class Meta:
        model = StatistiquePanne
        fields = ('__all__')

class StatistiquePanneSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = StatistiquePanne
        fields = ('__all__')
