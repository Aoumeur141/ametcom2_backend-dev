from rest_framework import serializers
from transmission_message.models import TransmissionMessage
from entete_message.serializers import EnteteMessageCircuitSerializer, EnteteMessageSetSerializer#, EnteteMessageSetStatistiquesSerializer 
from circuit.models import Circuit

class TransmissionMessageSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransmissionMessage
        fields = ('__all__')

class ContenuTransmissionMessageSerializer(serializers.ModelSerializer):
    message = EnteteMessageSetSerializer()
    class Meta:
        model = TransmissionMessage
        fields = ('__all__')

class TransmissionMessageCircuitSerializer(serializers.ModelSerializer):
    message = EnteteMessageCircuitSerializer()
    class Meta:
        model = TransmissionMessage
        fields = ('__all__')