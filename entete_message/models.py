from django.db import models
from django.core.validators import MinLengthValidator, MaxLengthValidator
from circuit.models import Circuit
import uuid

class EnteteMessage(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    chemin_fichier = models.CharField(max_length=255, null=True, blank=True)
    binaire = models.BooleanField(null=False)
    entete = models.CharField(max_length=100, null=False, blank=False)
    circuit = models.ForeignKey(Circuit, on_delete=models.DO_NOTHING, null=True)
    date = models.DateTimeField(null=True)
    csn = models.CharField(max_length=5, validators=[MinLengthValidator(3), MaxLengthValidator(5)], blank=False, null=False)
    taille = models.IntegerField(null=False)
    contenu = models.TextField(null=True, blank=True)
    erreur_initiale = models.TextField(null=True, blank=True)
    type_message = models.CharField(max_length=100, null=False, blank=False)
    acquitte = models.BooleanField(default=False, null=False)
    valide = models.BooleanField(null=False)
    corrige = models.BooleanField(default=False, null=False)
    date_correction = models.DateTimeField(default=None, null=True)
    duplique = models.BooleanField(null=False, default = False)
    creation_ametcom = models.BooleanField(default=False)
    rqm = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'entete_message'