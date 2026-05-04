from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
import uuid

class TTAAii(models.Model):
    # Constantes de contrôle de duplication 
    AUCUN='aucun'
    ENTETE='entete'
    ENTETE_TEXTE='entete_et_texte'
    CONTROLE_DUPLICATION= [
        (AUCUN, 'aucun'),
        (ENTETE, 'entete'),
        (ENTETE_TEXTE, 'entete_et_texte'),
    ]

    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    ttaaii = models.CharField(max_length=255, blank=False, null=False)
    cccc = models.CharField(max_length=4, blank=True, null=False)
    expression = models.CharField(max_length=255, blank=False, null=False, unique=True)
    expression2 = models.CharField(max_length=255, blank=True, null=True)
    controle_duplication = models.CharField(max_length=100, choices=CONTROLE_DUPLICATION, null=False)
    conversion_tac = models.BooleanField(default = False)
    entete_conversion = models.CharField(max_length=255, blank=True, null=True)
    priorite = models.IntegerField(validators=[MinValueValidator(1),MaxValueValidator(4)], null=False)
    message_expire = models.BooleanField(null=False)
    corriger = models.BooleanField(null=False)
    volume_c = models.BooleanField(null=False)
    delais_avant_expiration = models.IntegerField(validators=[MinValueValidator(1)])
    delais_avance = models.IntegerField(validators=[MinValueValidator(0)])
    delais_retard = models.IntegerField(validators=[MinValueValidator(0)])
    horaires_reception = models.TextField(blank=True, null=False)
    confidentiel = models.BooleanField(null=False)
    clonage_entete = models.CharField(max_length=255, null=False, blank=True)
    message_service = models.BooleanField(null=False)
    
    class Meta:
        db_table='ttaaii'
