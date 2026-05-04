from rest_framework import serializers
from historique_activite_circuit.models import HistoriqueActiviteCircuit
from circuit.models import Circuit
from circuit.serializers import CircuitSetSerializer
from entete_message.serializers import EnteteMessageSetSerializer #EnteteMessageSetStatistiquesSerializer
from reception_document.serializers import ReceptionDocumentSerializer

from rest_framework import serializers
from transmission_document.serializers import TransmissionDocumentSetSerializer
from transmission_message.serializers import ContenuTransmissionMessageSerializer

class HistoriqueActiviteCircuitSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistoriqueActiviteCircuit
        fields = ('__all__')

class GetHistoriqueActiviteCircuitSerializer(serializers.ModelSerializer):
    circuit=CircuitSetSerializer(read_only=True)
    class Meta:
        model = HistoriqueActiviteCircuit
        fields = ('__all__')
        
class HistoriqueActiviteCircuitGetStatistiques(serializers.ModelSerializer):
    transmission_message= ContenuTransmissionMessageSerializer(many=True)
    entete_message=EnteteMessageSetSerializer(many=True)
    historique_activite_circuit=HistoriqueActiviteCircuitSerializer(many=True)
   
    class Meta:
        model = Circuit
        fields =  ['id' ,'nom' ,'entete_message','transmission_message','historique_activite_circuit']
        
class CircuitGetDiagrammeStatistiques_Tx(serializers.ModelSerializer):
    transmission_message= ContenuTransmissionMessageSerializer(many=True)
    historique_activite_circuit=HistoriqueActiviteCircuitSerializer(many=True)
   
    class Meta:
        # ordering = ['-id']
        model = Circuit
        fields =  ("__all__")

class CircuitGetDiagrammeStatistiques_Rx(serializers.ModelSerializer):
    transmission_message= ContenuTransmissionMessageSerializer(many=True)
    transmission_document=TransmissionDocumentSetSerializer(many=True)
    entete_message=EnteteMessageSetSerializer(many=True)
    reception_document=ReceptionDocumentSerializer(many=True)
    historique_activite_circuit=HistoriqueActiviteCircuitSerializer(many=True)
   
    class Meta:
        model = Circuit
        fields =  ("__all__")

class DiagrammeStatistiques_Tx(serializers.ModelSerializer):
    transmission_message= ContenuTransmissionMessageSerializer(many=True,read_only=True)
    historique_activite_circuit=HistoriqueActiviteCircuitSerializer(many=True,read_only=True)
    class Meta:
        model = Circuit
        fields = ("__all__")

class DiagrammeStatistiques_Rx(serializers.ModelSerializer):
    entete_message= EnteteMessageSetSerializer(many=True, read_only=True)
    historique_activite_circuit=HistoriqueActiviteCircuitSerializer(many=True,read_only=True)
    class Meta:
        model = Circuit
        fields =  ("__all__")