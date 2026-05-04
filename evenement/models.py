from django.db import models
from core.models import User
import uuid

class Evenement(models.Model):
    ALARME = 'alarme'
    ACTION = 'action'
    TYPE_EVEN = [
        (ALARME, 'alarme'),
        (ACTION, 'action'),
    ]
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    texte = models.TextField(blank=False, null=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    acquitte = models.BooleanField(default=False, null=False)
    type_evenement = models.CharField(max_length=100, choices=TYPE_EVEN, null=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'evenement'
