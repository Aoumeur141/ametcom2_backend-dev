from django.db import models
from station.models import Station
import uuid

class HistoriqueAmetProd(models.Model):
    ERREUR = 'erreur'
    REALISEE = 'realisee'
    ETATS_TRANSMISSION = [
        (ERREUR, 'erreur'),
        (REALISEE, 'realisee'),
    ]
    
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    historique = models.TextField(null=False, blank=False)
    etat_transmission = models.CharField(max_length=100, choices=ETATS_TRANSMISSION, null=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'historique_ametprod'