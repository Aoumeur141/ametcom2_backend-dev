from django.db import models
from django.core.validators import MinValueValidator
from ttaaii.models import TTAAii
import uuid 

class MessageAttendu(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    ttaaii = models.ForeignKey(TTAAii, on_delete=models.CASCADE, null=False)
    expression_cron = models.CharField(max_length=100, null=False, blank=False)
    next_iter = models.DateTimeField(null=False)
    delais_avant_alarme = models.IntegerField(null=False, validators=[MinValueValidator(0)])
    delais_avance = models.IntegerField(null=False, validators=[MinValueValidator(0)])

    class Meta:
        db_table = "message_attendu"