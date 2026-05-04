from rest_framework import serializers
from statistique_voie.models import StatistiqueVoie
from circuit.serializers import CircuitSetSerializer

class StatistiqueVoieGetSerializer(serializers.ModelSerializer):
    circuit = CircuitSetSerializer(read_only=True)
    class Meta:
        model = StatistiqueVoie
        fields = ('__all__')

class StatistiqueVoieSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = StatistiqueVoie
        fields = ('__all__')
