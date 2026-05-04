from rest_framework import serializers
from message_attendu.models import MessageAttendu
from circuit.serializers import CircuitSetSerializer
from ttaaii.serializers import TTAAiiSetSerializer

class MessageAttenduGetSerializer(serializers.ModelSerializer):
    circuits = CircuitSetSerializer(read_only=True, many=True)
    ttaaii = TTAAiiSetSerializer()
    class Meta:
        model = MessageAttendu
        fields = ('__all__')

class MessageAttenduSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = MessageAttendu
        fields = ('__all__')