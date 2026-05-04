from rest_framework import serializers
from reception_document.serializers import ReceptionDocumentSerializer, ReceptionDocumentCircuitSerializer
from transmission_document.models import TransmissionDocument

class TransmissionDocumentSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransmissionDocument
        fields = ('__all__')
        
class GetContenuTransmissionDocumentSerializer(serializers.ModelSerializer):
    document = ReceptionDocumentSerializer(read_only=True)      
    class Meta:
        model = TransmissionDocument
        fields = ('__all__')

class TransmissionDocumentCircuitSerializer(serializers.ModelSerializer):
    document = ReceptionDocumentCircuitSerializer(read_only=True)
    class Meta:
        model = TransmissionDocument
        fields = ('__all__')