from django.db import models
import uuid

class AlarmeMessageAttendu(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    ttaaii = models.CharField(max_length=50, null=False, blank=False)
    date = models.DateTimeField(null=False)
    date_affichage = models.DateTimeField(null=False)
    acquitte = models.BooleanField(default=False)
    recu = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'alarme_message_attendu'