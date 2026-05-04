from django.db import models
from circuit.models import Circuit
import uuid

class VoieTelechargementHTTP(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    circuit = models.OneToOneField(Circuit, on_delete=models.CASCADE, null=False)
    wifs = models.BooleanField(default=False)

    class Meta:
        db_table = "voie_telechargement_http"
