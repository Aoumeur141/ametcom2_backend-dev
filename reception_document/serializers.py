from rest_framework import serializers
from reception_document.models import ReceptionDocument
from transmission_document.models import TransmissionDocument
from circuit.models import Circuit

class CircuitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Circuit
        fields = ("__all__")

class ReceptionDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReceptionDocument
        fields = ('__all__')


class TransmissionDocumentSerializer(serializers.ModelSerializer):
    circuit = CircuitSerializer(read_only=True)
    class Meta:
        model = TransmissionDocument
        fields = ('__all__')

class ReceptionDocumentTransmissionDocumentSerializer(serializers.ModelSerializer):
    circuit = CircuitSerializer()
    transmission_documents = TransmissionDocumentSerializer(many=True)
    class Meta:
        model = ReceptionDocument
        fields = ('__all__')

class ReceptionDocumentCircuitSerializer(serializers.ModelSerializer):
    circuit = CircuitSerializer()
    class Meta:
        model = ReceptionDocument
        fields = ('__all__')