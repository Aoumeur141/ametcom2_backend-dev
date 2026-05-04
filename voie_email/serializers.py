from rest_framework import serializers
from voie_email.models import VoieEmail
from contact_email.serializers import ContactEmailSerializer

class VoieEmailSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoieEmail
        fields = ('__all__')

class VoieEmailGetSerializer(serializers.ModelSerializer):
    emails = ContactEmailSerializer(read_only=True, many=True)

    class Meta:
        model = VoieEmail
        fields = ('__all__')