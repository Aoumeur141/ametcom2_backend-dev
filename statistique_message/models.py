from django.db import models
from circuit.models import Circuit
import uuid

class StatistiqueMessage(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    circuit = models.ForeignKey(Circuit, on_delete=models.CASCADE, null=False)
    reception = models.PositiveIntegerField(null=False)
    rx_alpha = models.PositiveIntegerField(null=False)
    rx_grib = models.PositiveIntegerField(null=False)
    rx_bufr_t4 = models.PositiveIntegerField(null=False)
    rx_fichier = models.PositiveIntegerField(null=False)
    transmission = models.PositiveIntegerField(null=False)
    tx_alpha = models.PositiveIntegerField(null=False)
    tx_grib = models.PositiveIntegerField(null=False)
    tx_bufr_t4 = models.PositiveIntegerField(null=False)
    tx_fichier = models.PositiveIntegerField(null=False)
    duplique = models.PositiveIntegerField(null=False)
    corrige = models.PositiveIntegerField(null=False)
    taille_moyenne_rx = models.FloatField(null=False)
    taille_moyenne_tx = models.FloatField(null=False)
    created_at = models.DateTimeField(null=False)

    class Meta:
        db_table = "statistique_message"
