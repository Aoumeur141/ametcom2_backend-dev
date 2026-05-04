from rest_framework import serializers
from voie_ftp.models import VoieFTP

class VoieFTPSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoieFTP
        fields = ('__all__')