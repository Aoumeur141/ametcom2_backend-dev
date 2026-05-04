from django.db import models
import uuid

class AlarmeObservationAttendue(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    type_message = models.CharField(max_length=2, null=False, blank=False)
    station = models.CharField(max_length=100, null=False, blank=False)
    date = models.DateTimeField(null=False)
    date_affichage = models.DateTimeField(null=False)
    acquitte = models.BooleanField(default=False)
    recu = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'alarme_observation_attendue'