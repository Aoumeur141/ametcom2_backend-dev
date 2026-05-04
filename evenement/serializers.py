from rest_framework import serializers
from evenement.models import Evenement
from core.serializers import UserSerializer

class EvenementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Evenement
        fields = ('__all__')

class EvenementSetSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    class Meta:
        model = Evenement
        fields = ('__all__')