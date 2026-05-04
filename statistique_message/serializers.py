from rest_framework import serializers
from statistique_message.models import StatistiqueMessage
from circuit.serializers import CircuitSetSerializer

class StatistiqueMessageGetSerializer(serializers.ModelSerializer):
    circuit = CircuitSetSerializer(read_only=True)
    class Meta:
        model = StatistiqueMessage
        fields = ('__all__')

class StatistiqueMessageSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = StatistiqueMessage
        fields = ('__all__')
