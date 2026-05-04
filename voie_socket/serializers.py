from rest_framework import serializers
from voie_socket.models import VoieSocket

class VoieSocketSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoieSocket
        fields = ('__all__')