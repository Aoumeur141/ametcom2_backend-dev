from django.db import models
import uuid

class Pays(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    nom = models.CharField(unique=True, max_length=100, null=False, blank=False)
    code_omm = models.CharField(max_length=2, null=False, blank=False)
    class Meta:
        db_table = 'pays'