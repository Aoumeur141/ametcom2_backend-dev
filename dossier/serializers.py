from rest_framework import serializers
from dossier.models import Dossier

class DossierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dossier
        fields = ('__all__')