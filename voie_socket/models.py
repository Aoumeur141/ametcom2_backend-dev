from django.db import models
from circuit.models import Circuit
import uuid

class VoieSocket(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    hote = models.CharField(max_length=255, blank=False, null=False)
    port = models.PositiveIntegerField(null=False)
    hote_alternatif = models.CharField(max_length=255, blank=True, null=True)
    port_alternatif = models.PositiveIntegerField(null=True)
    circuit = models.OneToOneField(Circuit, on_delete=models.CASCADE, null=False)

    class Meta:
        db_table = "voie_socket"
