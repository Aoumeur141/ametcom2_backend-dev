from django.db.models import Prefetch, Q
from utils.ping import ping_verification
import threading, time

def start_ftp_ping():
    from circuit.models import Circuit
    from transmission_message.models import TransmissionMessage
    from transmission_document.models import TransmissionDocument

    circuits = Circuit.objects.filter(type_voie="ftp").prefetch_related(Prefetch("voieftp", to_attr="voie_ftp"), 
        Prefetch(
            "transmissionmessage_set",
            queryset=TransmissionMessage.objects.exclude(Q(etat_transmission="transmis")|Q(etat_transmission="purge")).order_by("priorite", "date_file_attente").select_related("message"),
            to_attr="transmission_messages"
        ),
        Prefetch(
            "transmissiondocument_set",
            queryset=TransmissionDocument.objects.exclude(Q(etat_transmission="transmis")|Q(etat_transmission="purge")).order_by("priorite", "date_file_attente").select_related("document"),
            to_attr="transmission_documents"
        ))
    for circuit in circuits:
        thread_ping = threading.Thread(target=start_thread_ping, args=(circuit,))
        thread_ping.start()

def start_thread_ping(circuit):
    from circuit.models import Circuit
    from transmission_message.models import TransmissionMessage
    from transmission_document.models import TransmissionDocument
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer
    if circuit.etat_transmission != "on" and circuit.etat_transmission != "active":
        old_hote = circuit.voie_ftp.hote
        old_port = circuit.voie_ftp.port
        old_hote_alternatif = circuit.voie_ftp.hote_alternatif
        old_port_alternatif = circuit.voie_ftp.port_alternatif
        while True:
            try:
                if circuit.etat_transmission == "deroute" or circuit.etat_transmission == "desactive":
                    break
                etat_circuit = ping_verification(circuit)
                if etat_circuit.etat_transmission == 'off':
                    break
                circuit = Circuit.objects.prefetch_related(Prefetch("voieftp", to_attr="voie_ftp"), 
                                    Prefetch(
                                        "transmissionmessage_set",
                                        queryset=TransmissionMessage.objects.exclude(Q(etat_transmission="transmis")|Q(etat_transmission="purge")).order_by("priorite", "date_file_attente").select_related("message"),
                                        to_attr="transmission_messages"
                                    ),
                                    Prefetch(
                                        "transmissiondocument_set",
                                        queryset=TransmissionDocument.objects.exclude(Q(etat_transmission="transmis")|Q(etat_transmission="purge")).order_by("priorite", "date_file_attente").select_related("document"),
                                        to_attr="transmission_documents"
                                    )).get(id=circuit.id)
                if old_hote != circuit.voie_ftp.hote or old_port != circuit.voie_ftp.port or old_hote_alternatif != circuit.voie_ftp.hote_alternatif or old_port_alternatif != circuit.voie_ftp.port_alternatif:
                    raise Exception("Circuit modified")
                time.sleep(1)
            except:
                data_historique = {
                    "circuit": circuit.id,
                    "etat_transmission": "off",
                    "etat_reception": circuit.etat_reception
                }
                historique_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique)
                if historique_serializer.is_valid():
                    historique_serializer.save()
                else:
                    print(historique_serializer.errors, flush=True)
                circuit.etat_transmission = 'off'
                circuit.save(update_fields=["etat_transmission"])
                break
        