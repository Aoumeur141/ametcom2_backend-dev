from django.db import models
from entete_message.models import EnteteMessage
import uuid

class MessageService(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    message=models.OneToOneField(EnteteMessage, on_delete=models.CASCADE, null=False)
    acquitte= models.BooleanField(null=False, default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'message_service'