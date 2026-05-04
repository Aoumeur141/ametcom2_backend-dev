from django.db import models
import uuid

class Observation(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    entete = models.CharField(max_length=100, null=False, blank=False)
    chemin_fichier = models.CharField(max_length=255, null=True, blank=True)
    binaire = models.BooleanField(null=False)
    date = models.DateTimeField(null=True)
    station = models.CharField(max_length=100, null=False, blank=False)
    contenu = models.TextField( null=True, blank=True)
    type_message = models.CharField(max_length=100, null=False, blank=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'observation'