from django.db import models
from circuit.models import Circuit
import uuid

class HistoriqueActiviteCircuit(models.Model):
    # Constantes des états de circuit:
    ON = 'on'
    OFF = 'off'
    ACTIF = 'actif'
    DESACTIVE = 'desactive'
    DEROUTE = 'deroute'
    ETATS_TRANSMISSION = [
        (ON, 'on'),
        (OFF, 'off'),
        (ACTIF, 'actif'),
        (DESACTIVE, 'desactive'),
        (DEROUTE, 'deroute'),
    ]
    ETATS_RECEPTION = [
        (ON, 'on'),
        (OFF, 'off'),
        (ACTIF, 'actif'),
        (DESACTIVE, 'desactive'),
    ]

    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    circuit = models.ForeignKey(Circuit, on_delete=models.CASCADE, null=False)
    etat_transmission = models.CharField(max_length=100, choices=ETATS_TRANSMISSION, null=False)
    etat_reception = models.CharField(max_length=100, choices=ETATS_RECEPTION, null=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "historique_activite_circuit"