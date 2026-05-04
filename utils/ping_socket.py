from django.db.models import Prefetch, Q
import socket, threading
from utils.ping import ping_verification
import time

def start_socket_ping():
    from circuit.models import Circuit
    from transmission_message.models import TransmissionMessage
    from transmission_document.models import TransmissionDocument

    circuits = Circuit.objects.filter(type_voie="socket").prefetch_related(Prefetch("voiesocket", to_attr="voie_socket"), 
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
        socket_client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        connect = False
        old_hote = circuit.voie_socket.hote
        old_port = circuit.voie_socket.port
        old_hote_alternatif = circuit.voie_socket.hote_alternatif
        old_port_alternatif = circuit.voie_socket.port_alternatif
        alternatif = False
        try:
            socket_client.connect((circuit.voie_socket.hote, circuit.voie_socket.port))
            connect = True
        except:
            pass
        if not connect:
            try:
                socket_client.connect((circuit.voie_socket.hote_alternatif, circuit.voie_socket.port_alternatif))
                alternatif = True
                connect = True
            except:
                pass
        if connect:
            while True:
                try:
                    if circuit.etat_transmission == "deroute" or circuit.etat_transmission == "desactive":
                        break
                    etat_circuit = ping_verification(circuit, socket_client, alternatif)
                    if etat_circuit.etat_transmission == 'off':
                        break
                    circuit = Circuit.objects.prefetch_related(Prefetch("voiesocket", to_attr="voie_socket"), 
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
                    if old_hote != circuit.voie_socket.hote or old_port != circuit.voie_socket.port or old_hote_alternatif != circuit.voie_socket.hote_alternatif or old_port_alternatif != circuit.voie_socket.port_alternatif:
                        raise Exception("Circuit modified")
                    time.sleep(2)
                except Exception as e:
                    print(e)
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
            if socket_client:
                socket_client.close()
