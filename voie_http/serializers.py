from rest_framework import serializers
from voie_http.models import VoieHTTP

class VoieHTTPSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoieHTTP
        fields = ('__all__')