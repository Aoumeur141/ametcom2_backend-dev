from rest_framework import serializers
from voie_telechargement_ftp.models import VoieTelechargementFTP
from dossier.serializers import DossierSerializer

class VoieTelechargementFTPSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoieTelechargementFTP
        fields = ('__all__')

class VoieTelechargementFTPGetSerializer(serializers.ModelSerializer):
    dossiers = DossierSerializer(read_only=True, many=True)
    
    class Meta:
        model = VoieTelechargementFTP
        fields = ('__all__')