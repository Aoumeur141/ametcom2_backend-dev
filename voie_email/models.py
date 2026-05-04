from django.db import models
from circuit.models import Circuit
import uuid

class VoieEmail(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    objet = models.CharField(max_length=255, blank=True, null=False)
    corps = models.TextField(blank=True, null=False)
    piece_jointe = models.BooleanField(default=False)
    nombre_messages_max = models.PositiveIntegerField()
    extensions_piece_jointe = models.CharField(max_length=255, blank=True, null=True)
    circuit = models.OneToOneField(Circuit, on_delete=models.CASCADE, null=False)
    
    class Meta:
        db_table = "voie_email"
