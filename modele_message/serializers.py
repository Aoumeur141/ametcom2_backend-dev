from rest_framework import serializers
from modele_message.models import ModeleMessage

class ModeleMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModeleMessage
        fields = ('__all__')

