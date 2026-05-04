from django.db import models
from core.models import User
from ttaaii.models import TTAAii
import uuid

class ConfigurationAlerteStation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=False)
    ttaaii = models.ForeignKey(TTAAii, on_delete=models.CASCADE, null=False)

    class Meta:
        db_table = "configuration_alerte_station"
        unique_together = ('user', 'ttaaii',)