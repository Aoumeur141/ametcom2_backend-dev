from django.db.models import Q
from django.db.models import Prefetch
from django.utils import timezone
from utils.traitement_messages import traitement_messages
from ametcom2_backend.settings import PORT_SERVER_SOCKET, NOMBRE_CONNEXIONS
import socket, threading, time

# regex_line_num_fichier = b"(\d{7}AN\x01\r\r\n)"
# pattern_line_num_fichier = re.compile(regex_line_num_fichier)

def nouveau_client(connexion, adresse):
    from circuit.models import Circuit
    from circuit.serializers import CircuitSetSerializer
    from voie_socket.models import VoieSocket
    from voie_email.models import VoieEmail
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer

    ip_found = False
    hote_reconnu = False
    adresse = adresse[0]
    line = connexion.recv(4096)
    firstTime = True
    if adresse == '10.16.40.181':
        adresse = str(line).split(' ')[2]
        line = line.split(b'\r\n', 1)[1]
    try:
        dns_name = socket.gethostbyaddr(adresse)[0]
    except Exception as e:
        print(e, adresse)
        dns_name = ""
    try:
        voie_socket = VoieSocket.objects.filter(Q(hote=adresse)|Q(hote=dns_name))\
                            .exclude(Q(circuit__etat_reception="desactive") | Q(circuit__mode_voie="transmission"))\
                            .select_related("circuit").prefetch_related(
                                Prefetch(
                                    "circuit__copie_rx",
                                    queryset=Circuit.objects.all().prefetch_related(
                                        Prefetch("voieftp", to_attr="voie_ftp"),
                                        Prefetch("voiehttp", to_attr="voie_http"),
                                        Prefetch("voiesocket", to_attr="voie_socket"),
                                        Prefetch("voieemail", queryset=VoieEmail.objects.all().prefetch_related(
                                            Prefetch("contactemail_set", to_attr="emails")),
                                            to_attr="voie_email"
                                        )
                                    ),
                                )
                            ).exclude(circuit__etat_reception="desactive")[0]
        ip_found = True
        hote_reconnu = True
    except Exception as e:
        print(e)
        pass
    if not ip_found:
        try:
            print('before', adresse, dns_name)
            voie_socket = VoieSocket.objects.filter(Q(hote_alternatif=adresse)|Q(hote_alternatif=dns_name))\
                            .exclude(Q(circuit__etat_reception="desactive") | Q(circuit__mode_voie="transmission"))\
                            .select_related("circuit").prefetch_related(
                                Prefetch(
                                    "circuit__copie_rx",
                                    queryset=Circuit.objects.all().prefetch_related(
                                        Prefetch("voieftp", to_attr="voie_ftp"),
                                        Prefetch("voiehttp", to_attr="voie_http"),
                                        Prefetch("voiesocket", to_attr="voie_socket"),
                                        Prefetch("voieemail", queryset=VoieEmail.objects.all().prefetch_related(
                                            Prefetch("contactemail_set", to_attr="emails")),
                                            to_attr="voie_email"
                                        )
                                    ),
                                )
                            ).exclude(circuit__etat_reception="desactive")[0]
            print('after', adresse, dns_name)
            hote_reconnu = True
        except Exception as e:
            print(e)
            print("Hote inconnu, circuit desactive ou mode de voie en transmission " + adresse, flush=True)
            connexion.close()
    if hote_reconnu:
        circuit = voie_socket.circuit
        try:
            while line or firstTime == True:
                firstTime = False
                if b'\r\r\n\x03' in line:
                    containedMessages = line.split(b'\r\r\n\x03')
                    for i, message in enumerate(containedMessages):
                        message_recu = b""
                        if i == len(containedMessages) - 1:
                            if message == b'':
                                line = b''
                                break
                            else:
                                line = message
                        # Message Traitement début
                        message_recu = b'00' + message_recu + message + b'\r\r\n\x03'
                        circuit.date_derniere_reception = timezone.now()
                        circuit.etat_reception = "actif"
                        circuit.save(update_fields=["date_derniere_reception", "etat_reception"])
                        data_historique_activite = {
                            "circuit": circuit.id,
                            "etat_transmission": circuit.etat_transmission,
                            "etat_reception": "actif"
                        }
                        historiqur_activite_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique_activite)
                        if historiqur_activite_serializer.is_valid():
                            historiqur_activite_serializer.save()
                        else:
                            print(historiqur_activite_serializer.errors, flush=True)
                        traitement_messages(message_recu.replace(b'AN', b'', 1), circuit)
                        #thread_traitement_message = threading.Thread(target=traitement_messages, args=(message_recu.replace(b'AN', b'', 1), circuit))
                        #thread_traitement_message.start()
                        circuit.etat_reception = "on"
                        circuit.save(update_fields=["etat_reception"])
                        # Message Traitement fin
                if adresse == '10.16.40.181':
                    temp = connexion.recv(4096)
                    line = line + temp.split(b'\r\n', 1)[1]
                else:
                    line = line + connexion.recv(4096)
        except Exception as e:
            print(e)
            if connexion:
                connexion.close()
        # circuit_data = {
        #     'etat_reception': "on",
        # }
        # circuit_serializer = CircuitSetSerializer(circuit, data=circuit_data, partial=True)
        # if circuit_serializer.is_valid():
        #     circuit_serializer.save()
        # else:
        #     print(circuit_serializer.errors, flush=True)
        data_historique_activite = {
            "circuit": circuit.id,
            "etat_transmission": circuit.etat_transmission,
            "etat_reception": "on"
        }
        # print(circuit_serializer['date_derniere_reception'].value)
        historiqur_activite_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique_activite)
        if historiqur_activite_serializer.is_valid():
            historiqur_activite_serializer.save()
        else:
            print(historiqur_activite_serializer.errors, flush=True)
    if connexion:
        connexion.close()
    
def socket_server():
    actif = False
    while not actif:
        try:
            socket_server = socket.socket()
            socket_server.bind(('', PORT_SERVER_SOCKET))
            socket_server.listen(NOMBRE_CONNEXIONS)
            actif = True
        except:
            print("Port de connexion socket non disponible. Nouvelle tentative dans 10")
            time.sleep(2)
    print("Serveur socket actif")
    try:
        while True:
            connexion, adresse = socket_server.accept()
            thread = threading.Thread(target=nouveau_client, args=(connexion, adresse))
            thread.start()
    except:
        if connexion:
            connexion.close()
