from pyexpat import model
from rest_framework import serializers
from entete_message.models import EnteteMessage
from transmission_message.models import TransmissionMessage
from circuit.models import Circuit

class EnteteMessageSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = EnteteMessage
        fields = ('__all__')


class CircuitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Circuit
        fields = ("__all__")

class TransmissionMessageSerializer(serializers.ModelSerializer):
    circuit = CircuitSerializer(read_only=True)
    class Meta:
        model = TransmissionMessage
        fields = ('__all__')

class EnteteMessageCircuitSerializer(serializers.ModelSerializer):
    circuit = CircuitSerializer()
    class Meta:
        model = EnteteMessage
        fields = ('__all__')

class EnteteMessageTransmissionMessageSerializer(serializers.ModelSerializer):
    circuit = CircuitSerializer(read_only=True)
    transmission_messages = TransmissionMessageSerializer(read_only=True, many=True)
    class Meta:
        model = EnteteMessage
        fields = ('__all__')
