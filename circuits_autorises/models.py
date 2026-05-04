from django.db import models
from ttaaii.models import TTAAii
from circuit.models import Circuit
import uuid

class CircuitsAutorises(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ttaaii = models.OneToOneField(TTAAii, on_delete=models.CASCADE)
    circuits = models.ManyToManyField(Circuit, blank=True)

    class Meta:
        db_table = "circuits_autorises"