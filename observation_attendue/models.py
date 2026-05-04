from django.db import models
from django.core.validators import MinValueValidator
from groupe_stations.models import GroupeStations
import uuid 

class ObservationAttendue(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    groupe_stations = models.ForeignKey(GroupeStations, on_delete=models.CASCADE, null=False)
    type_message = models.CharField(max_length=2, blank=False, null=False)
    delais_avant_alarme = models.IntegerField(null=False, validators=[MinValueValidator(0)])
    delais_avance = models.IntegerField(null=False, validators=[MinValueValidator(0)])
    expression_cron = models.CharField(max_length=100, null=False, blank=False)
    next_iter = models.DateTimeField(null=False)

    class Meta:
        db_table = "observation_attendue"