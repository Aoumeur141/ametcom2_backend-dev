from django.db import models
from circuit.models import Circuit
import uuid

class RQM(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    requete = models.TextField(blank=False, null=False)
    circuit = models.ForeignKey(Circuit, on_delete=models.CASCADE, null=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table='rqm'