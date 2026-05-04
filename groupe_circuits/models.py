from django.db import models
from circuit.models import Circuit
import uuid

class GroupeCircuits(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    nom = models.CharField(unique=True, max_length=255, null=False, blank=False)
    circuits = models.ManyToManyField(Circuit, blank=False)

    class Meta:
        db_table = 'groupe_circuits'