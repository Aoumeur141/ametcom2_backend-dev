from django.db import models
from station.models import Station
import uuid

class GroupeStations(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    nom = models.CharField(unique=True, max_length=255, null=False, blank=False)
    stations = models.ManyToManyField(Station, blank=True)

    class Meta:
        db_table = 'groupe_stations'