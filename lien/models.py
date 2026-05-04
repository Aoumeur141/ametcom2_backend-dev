from django.db import models
from voie_telechargement_http.models import VoieTelechargementHTTP
import uuid

class Lien(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    expression_cron = models.CharField(max_length=100, null=False, blank=False)
    next_iter = models.DateTimeField(null=False)
    voie_telechargement_http = models.ForeignKey(VoieTelechargementHTTP, on_delete=models.CASCADE, null=False)

    class Meta:
        db_table = "lien"
