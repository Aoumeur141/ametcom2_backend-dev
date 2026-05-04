from django.db import models
from voie_email.models import VoieEmail
import uuid

class ContactEmail(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    email = models.EmailField(null=False)
    voie_email = models.ForeignKey(VoieEmail, on_delete=models.CASCADE, null=False)

    class Meta:
        db_table = 'contact_email'
