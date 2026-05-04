from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
import uuid

class Document(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    nom = models.CharField(max_length=255, null=False, blank=False, unique=True)
    ttaaii = models.CharField(max_length=255, blank=True)
    cccc = models.CharField(max_length=255, blank=True)
    priorite=models.IntegerField(validators=[MinValueValidator(1),MaxValueValidator(4)], null=False)

    class Meta:
        db_table = 'document'