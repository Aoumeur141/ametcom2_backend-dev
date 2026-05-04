from rest_framework import serializers
from configuration_alerte_station.models import ConfigurationAlerteStation
from core.models import User
from core.serializers import UserSerializer
from ttaaii.serializers import TTAAiiSetSerializer

class ConfigurationAlerteStationGetSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    ttaaii = TTAAiiSetSerializer()

    class Meta:
        model = ConfigurationAlerteStation
        fields = ('__all__')

class ConfigurationAlerteStationSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConfigurationAlerteStation
        fields = ('__all__')

class UserAlerteConfigureeEtNonConfigureeSerializer(serializers.ModelSerializer):
    configurations_alertes_station = ConfigurationAlerteStationSetSerializer(many=True)
    ttaaii_non_configures = TTAAiiSetSerializer(many=True)
    
    class Meta:
        model = User
        fields = ("id", "name", "email", "ttaaii_non_configures", "configurations_alertes_station")