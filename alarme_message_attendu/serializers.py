from rest_framework import serializers
from alarme_message_attendu.models import AlarmeMessageAttendu

class AlarmeMessageAttenduGetSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlarmeMessageAttendu
        fields = ('__all__')

class AlarmeMessageAttenduSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlarmeMessageAttendu
        fields = ('__all__')