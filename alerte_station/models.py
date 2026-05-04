from django.db import models
from entete_message.models import EnteteMessage
from core.models import User
import uuid

class AlerteStation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=False)
    message = models.ForeignKey(EnteteMessage, on_delete=models.CASCADE, null=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "alerte_station"
    
