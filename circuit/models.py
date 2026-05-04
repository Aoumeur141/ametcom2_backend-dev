from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
from ttaaii.models import TTAAii
from document.models import Document
import uuid

class Circuit(models.Model):
    # Constantes des types de voie:
    FTP = 'ftp'
    HTTP = 'http'
    EMAIL = 'email'
    SOCKET = 'socket'
    TELECHARGEMENT_HTTP = 'telechargement_http'
    TELECHARGEMENT_FTP = 'telechargement_ftp'
    TELECHARGEMENT_MF = 'telechargement_mf'
    COLLECTE = 'collecte'
    TYPES_VOIE = [
        (FTP, 'ftp'),
        (HTTP, 'http'),
        (EMAIL, 'email'),
        (SOCKET, 'socket'),
        (COLLECTE, 'collecte'),
        (TELECHARGEMENT_HTTP, 'telechargement_http'),
        (TELECHARGEMENT_FTP, 'telechargement_ftp'),
        (TELECHARGEMENT_MF, 'telechargement_mf'),
    ]
    # Constantes des modes de voie:
    TRANSMISSION = 'transmission'
    RECEPTION = 'reception'
    BIDIRECTIOBNNELLE = 'bidirectionnelle'
    MODES_VOIE = [
        (TRANSMISSION, 'transmission'),
        (RECEPTION, 'reception'),
        (BIDIRECTIOBNNELLE, 'bidirectionnelle'),
    ]
    # Constantes des types de circuit:
    GTS = 'gts'
    FICHIER = 'fichier'
    MIXED = 'mixed'
    TYPES_CIRCUIT = [
        (GTS, 'gts'),
        (FICHIER, 'fichier'),
        (MIXED, 'mixed'),
    ]
    # Constantes des états de circuit:
    ON = 'on'
    OFF = 'off'
    ACTIF = 'actif'
    DESACTIVE = 'desactive'
    DEROUTE = 'deroute'
    ETATS_TRANSMISSION = [
        (ON, 'on'),
        (OFF, 'off'),
        (ACTIF, 'actif'),
        (DESACTIVE, 'desactive'),
        (DEROUTE, 'deroute'),
    ]
    ETATS_RECEPTION = [
        (ON, 'on'),
        (OFF, 'off'),
        (ACTIF, 'actif'),
        (DESACTIVE, 'desactive'),
    ]
    
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    numero = models.IntegerField(unique=True, validators=[MinValueValidator(1)], null=False)
    nom = models.CharField(unique=True, max_length=255, null=False, blank=False)
    type_circuit = models.CharField(max_length=100, choices=TYPES_CIRCUIT, null=False)
    description = models.TextField(blank=False, null=False)
    indicateur_gts = models.CharField(max_length=4, blank=True, null=True)
    verifier_longueur_message = models.BooleanField(null=False)
    reponse_sans_enveloppe = models.BooleanField(null=False)
    is_actif = models.BooleanField(null=False, default=False)
    type_voie = models.CharField(max_length=100, choices=TYPES_VOIE, null=False)
    mode_voie = models.CharField(max_length=100, choices=MODES_VOIE, null=False)
    taille_csn = models.IntegerField(validators=[MinValueValidator(3), MaxValueValidator(5)], null=False)
    alarme_apres_silence = models.IntegerField(validators=[MinValueValidator(0)])
    purger_message_expire = models.BooleanField(null=False)
    routage = models.ManyToManyField(TTAAii, blank=True)
    documents = models.ManyToManyField(Document, blank=True)
    date_derniere_transmission = models.DateTimeField(null=True)
    date_derniere_reception = models.DateTimeField(null=True)
    etat_transmission = models.CharField(max_length=100, choices=ETATS_TRANSMISSION, null=False)
    etat_reception = models.CharField(max_length=100, choices=ETATS_RECEPTION, null=False)
    taille_file_attente = models.IntegerField(validators=[MinValueValidator(0)])
    copie_rx = models.ManyToManyField('self', blank=True, related_name="%(class)s_copie_rx", symmetrical=False)
    copie_tx = models.ManyToManyField('self', blank=True, related_name="%(class)s_copie_tx", symmetrical=False)
    circuit_deroutement = models.ForeignKey('self', on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'circuit'