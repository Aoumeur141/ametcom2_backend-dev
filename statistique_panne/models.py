from django.db import models
from circuit.models import Circuit
import uuid

class StatistiquePanne(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    circuit = models.ForeignKey(Circuit, on_delete=models.CASCADE, null=False)
    raison = models.CharField(max_length=255, blank=True, null=False)
    direction = models.CharField(max_length=2, blank=False, null=False)
    debut = models.DateTimeField(null=False)
    fin = models.DateTimeField(null=False)
    duree = models.IntegerField(null=False)
    created_at = models.DateTimeField(null=False)

    class Meta:
        db_table = "statistique_panne"
