from rest_framework import serializers
from circuit.models import Circuit
from voie_ftp.serializers import VoieFTPSetSerializer
from voie_socket.serializers import VoieSocketSetSerializer
from voie_http.serializers import VoieHTTPSetSerializer
from voie_email.serializers import VoieEmailGetSerializer
from voie_telechargement_ftp.serializers import VoieTelechargementFTPGetSerializer
from voie_telechargement_http.serializers import VoieTelechargementHTTPGetSerializer
from voie_telechargement_mf.serializers import VoieTelechargementMfSetSerializer
from core.serializers import UserSerializer
from document.serializers import DocumentSerializer
from ttaaii.serializers import TTAAiiSetSerializer
from transmission_message.serializers import ContenuTransmissionMessageSerializer, TransmissionMessageSetSerializer
from transmission_document.serializers import GetContenuTransmissionDocumentSerializer, TransmissionDocumentSetSerializer
from entete_message.serializers import EnteteMessageSetSerializer #,EnteteMessageSetStatistiquesSerializer

class CircuitSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Circuit
        fields = ('__all__')

class CircuitGetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Circuit
        fields = ('__all__')

class CircuitIdAndNomGetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Circuit
        fields = ('__all__')

class CircuitGetSerializer(serializers.ModelSerializer):
    voie_ftp = VoieFTPSetSerializer()
    voie_socket = VoieSocketSetSerializer()
    voie_http = VoieHTTPSetSerializer()
    voie_email = VoieEmailGetSerializer()
    voie_collecte = UserSerializer()
    voie_telechargement_ftp = VoieTelechargementFTPGetSerializer()
    voie_telechargement_http = VoieTelechargementHTTPGetSerializer()
    voie_telechargement_mf = VoieTelechargementMfSetSerializer()
    routage = TTAAiiSetSerializer(many=True)
    documents = DocumentSerializer(many=True)
    non_route = TTAAiiSetSerializer(many=True)
    documents_non_route = DocumentSerializer(many=True)
    class Meta:
        model = Circuit
        fields = ('__all__')

class CircuitCopieRXTXGetSerializer(serializers.ModelSerializer):
    copie_rx = CircuitSetSerializer(many=True)
    copie_tx = CircuitSetSerializer(many=True)
    class Meta:
        model = Circuit
        
        fields = ('__all__')

class CircuitSetTableauDetailleSerializer(serializers.ModelSerializer):
    messages = TransmissionMessageSetSerializer(many=True)
    document = TransmissionDocumentSetSerializer(many=True)
    class Meta:
        model = Circuit
        fields=('__all__')


class CircuitTransEnteteContnueGetStatistiquesSerializer(serializers.ModelSerializer):
    transmission_message= ContenuTransmissionMessageSerializer(many=True)
    transmission_document= GetContenuTransmissionDocumentSerializer(many=True)
    entete_message=EnteteMessageSetSerializer(many=True)

    class Meta:
        model = Circuit
        fields =  ('__all__')