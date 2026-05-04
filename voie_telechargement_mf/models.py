from django.db import models
from circuit.models import Circuit
import uuid

class VoieTelechargementMf(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    arpege01 = models.BooleanField(null=False)
    mfwam01 = models.BooleanField(null=False)
    reseau00 = models.BooleanField(null=False)
    reseau06 = models.BooleanField(null=False)
    reseau12 = models.BooleanField(null=False)
    reseau18 = models.BooleanField(null=False)
    prochain_reseau_arpege01 = models.DateTimeField(null=False)
    prochain_reseau_mfwam01 = models.DateTimeField(null=False)
    application_id = models.CharField(max_length=255, null=False, blank=False)
    circuit = models.OneToOneField(Circuit, on_delete=models.CASCADE, null=False)

    class Meta:
        db_table = "voie_telechargement_mf"