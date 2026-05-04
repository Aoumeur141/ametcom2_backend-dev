from rest_framework import serializers
from voie_telechargement_http.models import VoieTelechargementHTTP
from lien.serializers import LienGetSerializer

class VoieTelechargementHTTPSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoieTelechargementHTTP
        fields = ('__all__')

class VoieTelechargementHTTPGetSerializer(serializers.ModelSerializer):
    liens = LienGetSerializer(read_only=True, many=True)

    class Meta:
        model = VoieTelechargementHTTP
        fields = ('__all__')