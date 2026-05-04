from django.db import models
from django.core.validators import MinValueValidator
from lien.models import Lien
import uuid

class Parametre(models.Model):
    # Constantes des types de paramètre:
    DATE = 'date'
    VARIABLE = 'variable'
    ECHEANCE = 'echeance'
    STATIQUE = 'statique'
    TYPES_PARAMETRE = [
        (DATE, 'date'),
        (VARIABLE, 'variable'),
        (ECHEANCE, 'echeance'),
        (STATIQUE, 'statique'),
    ]
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    cle = models.CharField(max_length=255, blank=False, null=False)
    valeur = models.TextField(null=False, blank=False)
    type_parametre = models.CharField(max_length=255, choices=TYPES_PARAMETRE,null=False, blank=False)
    ordre = models.IntegerField(null=False, validators=[MinValueValidator(0)])
    lien = models.ForeignKey(Lien, on_delete=models.CASCADE, null=False)
    
    class Meta:
        db_table = "parametre"