from rest_framework import serializers
from message_service.models import MessageService
from entete_message.serializers import EnteteMessageCircuitSerializer
from circuit.serializers import CircuitSetSerializer

class MessageServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = MessageService
        fields = ('__all__')

class MessageServiceGetSerializer(serializers.ModelSerializer):
    message = EnteteMessageCircuitSerializer(read_only=True)
    class Meta:
        model = MessageService
        fields = ('__all__')