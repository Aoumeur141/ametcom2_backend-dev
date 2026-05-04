from rest_framework import serializers
from contact_email.models import ContactEmail

class ContactEmailSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactEmail
        fields = ('__all__')

