from rest_framework import serializers
from statistique_horaire.models import StatistiqueHoraire
from circuit.serializers import CircuitSetSerializer

class StatistiqueHoraireGetSerializer(serializers.ModelSerializer):
    circuit = CircuitSetSerializer(read_only=True)
    class Meta:
        model = StatistiqueHoraire
        fields = ('__all__')

class StatistiqueHoraireSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = StatistiqueHoraire
        fields = ('__all__')
