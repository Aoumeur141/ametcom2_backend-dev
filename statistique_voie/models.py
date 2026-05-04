from django.db import models
from circuit.models import Circuit
import uuid

class StatistiqueVoie(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    circuit = models.ForeignKey(Circuit, on_delete=models.CASCADE, null=False)
    rx_pret = models.FloatField(null=False)
    rx_cars = models.PositiveIntegerField(null=False)
    pic_rx_heure = models.DateTimeField(null=True)
    pic_rx_cars = models.PositiveIntegerField(null=False)
    tx_pret = models.FloatField(null=False)
    tx_cars = models.PositiveIntegerField(null=False)
    pic_tx_heure = models.DateTimeField(null=True)
    pic_tx_cars = models.PositiveIntegerField(null=False)
    created_at = models.DateTimeField(null=False)

    class Meta:
        db_table = "statistique_voie"
