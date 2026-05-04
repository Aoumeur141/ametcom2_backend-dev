from django.db import models
from django.core.validators import MinLengthValidator, MaxLengthValidator
from circuit.models import Circuit
import uuid

class ReceptionDocument(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    nom = models.CharField(max_length=255, null=False, blank=False)
    chemin = models.CharField(max_length=500, null=False, blank=False)
    csn = models.CharField(max_length=5, validators=[MinLengthValidator(3), MaxLengthValidator(5)], blank=False, null=False)
    circuit = models.ForeignKey(Circuit, on_delete=models.DO_NOTHING, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'reception_document'