from rest_framework import serializers
from parametre.models import Parametre

class ParametreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Parametre
        fields = ('__all__')