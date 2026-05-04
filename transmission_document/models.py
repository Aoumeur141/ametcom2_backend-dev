from django.core.validators import MaxValueValidator, MinValueValidator, MinLengthValidator, MaxLengthValidator
from django.db import models
from circuit.models import Circuit
from reception_document.models import ReceptionDocument
import uuid

class TransmissionDocument(models.Model):
    # Constante de la file d'attente
    TRANSMIS = 'transmis'
    EN_FILE_ATTENTE='en_file_attente'
    PURGE='purge'
    ETATS_TRANSMISSION = [
        (TRANSMIS, 'transmis'),
        (EN_FILE_ATTENTE, 'en_file_attente'),
        (PURGE, 'purge'),
    ]
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    circuit = models.ForeignKey(Circuit, on_delete=models.DO_NOTHING, null=True)
    document = models.ForeignKey(ReceptionDocument, on_delete=models.CASCADE, null=False)
    priorite=models.IntegerField(validators=[MinValueValidator(1),MaxValueValidator(4)], null=False)
    csn = models.CharField(max_length=5, validators=[MinLengthValidator(3), MaxLengthValidator(5)], blank=False, null=False)
    etat_transmission = models.CharField(max_length=100, choices=ETATS_TRANSMISSION, null=False, blank=False)
    date_file_attente = models.DateTimeField(null=True)
    date_transmission = models.DateTimeField(null=True)
    date_purge = models.DateTimeField(null=True)
    
    class Meta:
        db_table = 'transmission_document'