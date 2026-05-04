from django.db import models
from voie_telechargement_ftp.models import VoieTelechargementFTP
import uuid

class Dossier(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    chemin = models.CharField(max_length=255, null=False, blank=False)
    date_modification_plus_recente = models.DateTimeField(null=True)
    voie_telechargement_ftp = models.ForeignKey(VoieTelechargementFTP, on_delete=models.CASCADE, default=uuid.uuid4)

    class Meta:
        db_table = 'dossier'