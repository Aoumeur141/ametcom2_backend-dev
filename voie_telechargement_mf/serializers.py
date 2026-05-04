from rest_framework import serializers
from voie_telechargement_mf.models import VoieTelechargementMf

class VoieTelechargementMfSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoieTelechargementMf
        fields = ('__all__')