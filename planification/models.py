from django.db import models
from circuit.models import Circuit
from ttaaii.models import TTAAii
import uuid

class Planification(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    nom = models.CharField(unique=True, max_length=100, null=False, blank=False)
    expression_cron = models.CharField(max_length=100, null=False, blank=False)
    prochain_envoi = models.DateTimeField(null=False)
    ttaaii = models.ForeignKey(TTAAii, on_delete=models.CASCADE, null=False)
    circuits = models.ManyToManyField(Circuit, blank=False)
    
    class Meta:
        db_table = 'planification'
