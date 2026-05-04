from django.db import models
from django.core.validators import MinLengthValidator, MaxLengthValidator
from pays.models import Pays
import uuid

#TYPE DE STATION
AIR_FIXE = "air_fixe"
AIR_MOBILE = "air_mobile"
LAC_FLEUVE_FIXE = "lac_fleuve_fixe"
LAC_FLEUVE_MOBILE = "lac_fleuve_mobile"
SURFACE_FIXE = "surface_fixe"
SURFACE_MOBILE = "surface_mobile"
SURFACE_SUR_GLACE = "surface_sur_glace"
MER_FIXE = "mer_fixe"
MER_MOBILE = "mer_mobile"
MER_SUR_GLACE = "mer_sur_glace"
SOUS_MARINE_FIXE = "sous_marine_fixe"
SOUS_MARINE_MOBILE = "sous_marine_mobile"
TYPE_STATION = [
    (AIR_FIXE, "air_fixe"),
    (AIR_MOBILE, "air_mobile"),
    (LAC_FLEUVE_FIXE, "lac_fleuve_fixe"),
    (LAC_FLEUVE_MOBILE, "lac_fleuve_mobile"),
    (SURFACE_FIXE, "surface_fixe"),
    (SURFACE_MOBILE, "surface_mobile"),
    (SURFACE_SUR_GLACE, "surface_sur_glace"),
    (MER_FIXE, "mer_fixe"),
    (MER_MOBILE, "mer_mobile"),
    (MER_SUR_GLACE, "mer_sur_glace"),
    (SOUS_MARINE_FIXE, "sous_marine_fixe"),
    (SOUS_MARINE_MOBILE, "sous_marine_mobile"),
]

#CLASSE DE LA STATION
AGRICOLE = "agricole"
AERONERF = "aeronerf"
AUTOMATIQUE = "automatique"
CLIMATOLOGIQUE = "climatologique"
CRYOSPHERE = "cryosphere"
PRECIPITATION = "precipitation"
PROFILAGE_VENT_RADAR = "profilage_vent_radar"
RAYONNEMENT = "rayonnement"
PROFILAGE_MER = "profilage_mer"
SPATIALE = "spatiale"
SYNOPTIQUE = "synoptique"
METEOROLOGIQUE_MARINE_SURFACE = "meteorologique_marine_surface"
ALTITUDE_PILOTE = "altitude/pilote"
ALTITUDE_RADIOSONDE = "altitude/radiosondage"
RADAR_METEO = "radar_meteo"

CLASSE_STATION = [
    (AGRICOLE, "agricole"),
    (AERONERF, "aeronerf"),
    (AUTOMATIQUE, "automatique"),
    (CLIMATOLOGIQUE, "climatologique"),
    (CRYOSPHERE, "cryosphere"),
    (PRECIPITATION, "precipitation"),
    (PROFILAGE_VENT_RADAR, "profilage_vent_radar"),
    (RAYONNEMENT, "rayonnement"),
    (PROFILAGE_MER, "profilage_mer"),
    (SPATIALE, "spatiale"),
    (SYNOPTIQUE, "synoptique"),
    (METEOROLOGIQUE_MARINE_SURFACE, "meteorologique_marine_surface"),
    (ALTITUDE_PILOTE, "altitude/pilote"),
    (ALTITUDE_RADIOSONDE, "altitude/radiosondage"),
    (RADAR_METEO, "radar_meteo"),
]
class Station(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    nom = models.CharField(max_length=255, unique=True, blank=False, null=False)
    pays = models.ForeignKey(Pays, on_delete=models.CASCADE, null=False)
    code_omm = models.CharField(max_length=5, validators=[MinLengthValidator(5), MaxLengthValidator(5)], blank=False, null=False)
    code_oaci = models.CharField(max_length=4, validators=[MinLengthValidator(4), MaxLengthValidator(4)], blank=True, null=False)
    code_wigos = models.CharField(max_length=50, blank=True, null=False)
    date_ouverture = models.DateTimeField(null=True)
    date_fermeture = models.DateTimeField(null=True)
    type_station = models.CharField(max_length=100, choices=TYPE_STATION, null=False)
    classe_station = models.CharField(max_length=100, choices=CLASSE_STATION, null=False)
    latitude = models.FloatField(null=True)
    longitude = models.FloatField(null=True)
    altitude = models.FloatField(null=True)
    elevation_sol = models.FloatField(null=True)
    elevation_barometre = models.FloatField(null=True)
    
    automatique = models.BooleanField(default=False)

    #ADDED BY MHAMED

    elevation_mer = models.FloatField(null=True)
    temperature_sensor_elevation = models.FloatField(null=True)
    visibility_sensor_elevation = models.FloatField(null=True)
    precipitation_sensor_elevation = models.FloatField(null=True)
    wind_sensor_elevation = models.FloatField(null=True)

    #REMOVED BY MHAMED
    #hauteur_capteurs = models.FloatField(null=True)


    class Meta:
        db_table = "station"
