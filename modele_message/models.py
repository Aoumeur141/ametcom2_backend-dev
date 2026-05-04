from django.db import models
from core.models import User
import uuid

class ModeleMessage(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    titre = models.CharField(unique=True, max_length=100, null=False, blank=False)
    contenu = models.TextField(null=False, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=False)

    class Meta:
        db_table = 'modele_message'