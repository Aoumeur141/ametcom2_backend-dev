from rest_framework import serializers
from lien.models import Lien
from parametre.serializers import ParametreSerializer

class LienSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lien
        fields = ('__all__')

class LienGetSerializer(serializers.ModelSerializer):
    parametres = ParametreSerializer(read_only=True, many=True)

    class Meta:
        model = Lien
        fields = ('__all__')