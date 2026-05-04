from django.db import models
from circuit.models import Circuit
import uuid

class VoieFTP(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    hote = models.CharField(max_length=100, blank=False, null=False)
    port = models.PositiveIntegerField(null=False)
    hote_alternatif = models.CharField(max_length=100, blank=True, null=True)
    port_alternatif = models.PositiveIntegerField(null=True)
    dossier_depot = models.CharField(max_length=255, blank=False, null=False)
    mode_passif = models.BooleanField(null=False)
    taille_max_fichier = models.PositiveIntegerField()
    nombre_messages_max = models.PositiveIntegerField()
    login = models.CharField(max_length=255)
    password = models.CharField(max_length=255)
    modele_nom_fichier = models.CharField(max_length=255, blank=True)
    compression_gzip = models.BooleanField(null=False)
    circuit = models.OneToOneField(Circuit, on_delete=models.CASCADE, null=False)

    class Meta:
        db_table = "voie_ftp"
