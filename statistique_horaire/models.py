from django.contrib.postgres.fields import ArrayField
from django.db import models
from circuit.models import Circuit
import uuid

class StatistiqueHoraire(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    circuit = models.ForeignKey(Circuit, on_delete=models.CASCADE, null=False)
    horaire_rx = ArrayField(models.IntegerField(null=False), size=24)
    horaire_tx = ArrayField(models.IntegerField(null=False), size=24)
    created_at = models.DateTimeField(null=False)
    
    class Meta:
        db_table = "statistique_horaire"
