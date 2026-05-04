from django.db import models
from django.core.validators import MinValueValidator
from groupe_stations.models import GroupeStations
from ttaaii.models import TTAAii
import uuid

class Compilation(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    nom = models.CharField(unique=True, max_length=255, null=False, blank=False)
    expression_cron = models.CharField(max_length=100, null=False, blank=False)
    next_iter = models.DateTimeField(null=False)
    minute_compilation = models.CharField(max_length=255, null=False, default="0")
    heure_compilation = models.CharField(max_length=255, null=False, default="0")
    jour_compilation = models.CharField(max_length=255, null=False, default="1" )
    frequence_compilation = models.IntegerField(null=False, validators=[MinValueValidator(1)], default=1)
    autoriser_null = models.BooleanField(null=False)
    delai_compilation = models.IntegerField( default= 0)
    pretraitement = models.CharField(max_length=255, default="", blank=True)
    groupe_station = models.ForeignKey(GroupeStations, on_delete=models.CASCADE, null=False)
    ttaaii = models.ForeignKey(TTAAii, on_delete=models.CASCADE, null=False)

    class Meta:
        db_table = "compilation"