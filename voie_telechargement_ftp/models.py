from django.db import models
from circuit.models import Circuit
import uuid

class VoieTelechargementFTP(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    hote = models.CharField(max_length=255, blank=False, null=False)
    port = models.PositiveIntegerField(null=False)
    hote_alternatif = models.CharField(max_length=255, blank=True, null=True)
    port_alternatif = models.PositiveIntegerField(null=True)
    expression_cron = models.CharField(max_length=20, null=False, blank=False)
    next_iter = models.DateTimeField(null=False)
    ajouter_date = models.BooleanField(null=False)
    login = models.CharField(max_length=255, blank=True)
    password = models.CharField(max_length=255, blank=True)
    sadis = models.BooleanField(default=False)
    circuit = models.OneToOneField(Circuit, on_delete=models.CASCADE, null=False)

    class Meta:
        db_table = "voie_telechargement_ftp"
