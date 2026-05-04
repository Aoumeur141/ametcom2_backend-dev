from rest_framework import serializers
from groupe_circuits.models import GroupeCircuits
from circuit.serializers import CircuitSetSerializer

class GroupeCircuitsSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = GroupeCircuits
        fields = ('__all__')

class GroupeCircuitsGetSerializer(serializers.ModelSerializer):
    circuits = CircuitSetSerializer(read_only=True, many=True)
    class Meta:
        model = GroupeCircuits
        fields = ('__all__')
