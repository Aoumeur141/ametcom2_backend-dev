from django.db.models import Q
from django.db.models import Prefetch
from django.utils import timezone
from ametcom2_backend.settings import FICHIER_ARCHIVE, PORT_SERVER_SMTP, IP_SERVER_SMTP, ADRESSE_EMAIL, PASSWORD_EMAIL
from ftplib import FTP
from io import BytesIO
from email.message import EmailMessage
from datetime import timedelta
import socket, smtplib, requests, concurrent.futures as cf, gzip
import random

CR = b"\r"
LF = b"\n"

def verification_activite(ip, port):
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.settimeout(5)
    try:
        client_socket.connect((ip, port))
        client_socket.shutdown(socket.SHUT_RDWR)
        client_socket.close()
        return True
    except Exception as e:
        print(e, ip)
        client_socket.close()
        return False

def ping():
    from circuit.models import Circuit
    from voie_telechargement_ftp.models import VoieTelechargementFTP
    from voie_telechargement_http.models import VoieTelechargementHTTP
    from lien.models import Lien
    from voie_email.models import VoieEmail
    from transmission_message.models import TransmissionMessage
    from transmission_document.models import TransmissionDocument
    from historique_activite_circuit.models import HistoriqueActiviteCircuit

    date = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=2)
    HistoriqueActiviteCircuit.objects.filter(created_at__lt=date).delete()
    circuits = Circuit.objects.all().exclude(Q(is_actif=True)|Q(type_voie="collecte")|Q(type_voie="socket")|Q(type_voie="ftp")).prefetch_related(
        Prefetch("voiehttp", to_attr="voie_http"),
        Prefetch(
            "voietelechargementftp",
            queryset=VoieTelechargementFTP.objects.all().prefetch_related(
                Prefetch("dossier_set",to_attr="dossiers")
            ), 
            to_attr="voie_telechargement_ftp"
        ),
        Prefetch(
            "voietelechargementhttp",
            queryset=VoieTelechargementHTTP.objects.all().prefetch_related(
                Prefetch(
                    "lien_set",
                    queryset=Lien.objects.all().prefetch_related(Prefetch("parametre_set", to_attr="parametres")),
                    to_attr="liens"
                )
            ),
        to_attr="voie_telechargement_http"
        ),
        Prefetch(
            "voieemail",
            queryset=VoieEmail.objects.all().prefetch_related(Prefetch("contactemail_set",to_attr="emails")),
            to_attr="voie_email"
        ),
        Prefetch(
            "transmissionmessage_set",
            queryset=TransmissionMessage.objects.exclude(Q(etat_transmission="transmis")|Q(etat_transmission="purge")).order_by("priorite", "date_file_attente").select_related("message"),
            to_attr="transmission_messages"
        ),
        Prefetch(
            "transmissiondocument_set",
            queryset=TransmissionDocument.objects.exclude(Q(etat_transmission="transmis")|Q(etat_transmission="purge")).order_by("priorite", "date_file_attente").select_related("document"),
            to_attr="transmission_documents"
        ),
    )
    with cf.ThreadPoolExecutor(max_workers=len(circuits)) as executor:
        executor.map(ping_verification, circuits)

def ping_verification(*args):
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer

    circuit = args[0]
    if circuit.is_actif: 
        return circuit
    circuit.is_actif = True
    circuit.etat_transmission = "on"
    circuit.save(update_fields=["is_actif",'etat_transmission'])

    desactive_deroute = False
    ping = False
    type_voie = ""
    if circuit.mode_voie == "reception":
        desactive_deroute = True
    elif circuit.type_voie == "ftp":
        type_voie = "ftp"
        if circuit.etat_transmission != "desactive" and circuit.etat_transmission != "deroute":
            if verification_activite(circuit.voie_ftp.hote, circuit.voie_ftp.port):
                ping = True
            else:
                if circuit.voie_ftp.hote_alternatif != "" and circuit.voie_ftp.port_alternatif != None:
                    if verification_activite(circuit.voie_ftp.hote_alternatif, circuit.voie_ftp.port_alternatif):
                        ping = True
        else:
            desactive_deroute = True
    elif circuit.type_voie == "http":
        type_voie = "http"
        if circuit.etat_transmission != "desactive" and circuit.etat_transmission != "deroute":
            if verification_activite(circuit.voie_http.hote, circuit.voie_http.port):
                ping = True
            else:
                if circuit.voie_http.hote_alternatif != "" and circuit.voie_http.port_alternatif != None:
                    if verification_activite(circuit.voie_http.hote_alternatif, circuit.voie_http.port_alternatif):
                        ping = True
        else:
            desactive_deroute = True
    elif circuit.type_voie == "socket":
        type_voie = "socket"
        if circuit.etat_transmission != "desactive" and circuit.etat_transmission != "deroute":
            ping = True
        else:
            desactive_deroute = True
    elif circuit.type_voie == "email":
        type_voie = "email"
        if circuit.etat_transmission != "desactive" and circuit.etat_transmission != "deroute":
            if verification_activite(IP_SERVER_SMTP, PORT_SERVER_SMTP):
                ping = True
        else:
            desactive_deroute = True
    else:
        desactive_deroute = True
    data_circuit = {}
    data_historique_activite = {
        "circuit": circuit.id
    }
    if desactive_deroute:
        data_historique_activite['etat_transmission'] = circuit.etat_transmission
    elif ping:
        if type_voie == "ftp":
            transfert = envoi_file_attente_ftp(circuit)
        elif type_voie == "socket":
            socket_client = args[1]
            alternatif = args[2]
            transfert = envoi_file_attente_socket(circuit, socket_client, alternatif)
        elif type_voie == "http":
            transfert = envoi_file_attente_http(circuit)
        elif type_voie == "email":
            transfert = envoi_file_attente_email(circuit)
        if transfert:
            data_circuit['etat_transmission'] = "on"
            data_historique_activite['etat_transmission'] = "on"
        else:
            data_circuit['etat_transmission'] = "off"
            data_historique_activite['etat_transmission'] = "off"
    else:
        data_circuit['etat_transmission'] = "off"
        data_historique_activite['etat_transmission'] = "off"
    if circuit.etat_reception == "desactive":
        data_historique_activite['etat_reception'] = "desactive"
    else:
        data_circuit['etat_reception'] = "on"
        data_historique_activite['etat_reception'] = "on"
    if data_circuit:
        field_to_update = []
        circuit.refresh_from_db()
        if "etat_transmission" in data_circuit and circuit.etat_transmission not in ["deroute", "desactive"]:
            circuit.etat_transmission = data_circuit['etat_transmission']
            field_to_update.append("etat_transmission")
        if "etat_reception" in data_circuit:
            circuit.etat_reception = data_circuit['etat_reception']
            field_to_update.append("etat_reception")    
        circuit.save(update_fields=field_to_update)
    historique_activite_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique_activite)
    if historique_activite_serializer.is_valid():
        historique_activite_serializer.save()
    else:
        print(historique_activite_serializer.errors, flush=True)
    circuit.is_actif = False
    circuit.save(update_fields=["is_actif"])
    return circuit

def envoi_file_attente_ftp(circuit):
    from transmission_message.models import TransmissionMessage
    from transmission_document.models import TransmissionDocument

    transfert = True
    if circuit.type_circuit == "gts" or circuit.type_circuit == "mixed":
        csn_max = int("9".zfill(circuit.taille_csn).replace("0","9")) + 1
        try:
            csn = 100
            #transmission_message = TransmissionMessage.objects.filter(circuit=circuit.id, etat_transmission="transmis").order_by("-date_transmission")[0]
            #csn = (int(transmission_message.csn) + 1) % csn_max
        except:
            csn = 1
        message_a_envoye = b""
        transmission_a_envoye = []
        nb_transmission = len(circuit.transmission_messages)
        numero = 0
        nom_fichier_a_envoyer = ""
        iteration = 0
        if "%N" in circuit.voie_ftp.modele_nom_fichier:
            date_debut = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
            date_fin = date_debut.replace(hour=23, minute=59, second=59, microsecond=999999)
            num_msg = random.randint(0, 10000)
            #num_msg = TransmissionMessage.objects.filter(
            #                        circuit=circuit.id,
            #                        etat_transmission="transmis",
            #                        date_transmission__range=(date_debut, date_fin)).count() + 1
        for transmission_message in circuit.transmission_messages:
            numero = numero + 1
            iteration = iteration + 1
            try:
                try:
                    if circuit.voie_ftp.modele_nom_fichier.strip() != "" and nom_fichier_a_envoyer == "":
                        nom_fichier_a_envoyer = circuit.voie_ftp.modele_nom_fichier.strip()
                        if "%T" in circuit.voie_ftp.modele_nom_fichier:
                            nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%T", transmission_message.message.entete[0:6])
                        if "%C" in circuit.voie_ftp.modele_nom_fichier:
                            nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%C", transmission_message.message.entete[7:11])
                        if "%Y" in circuit.voie_ftp.modele_nom_fichier:
                            nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%Y", transmission_message.message.entete[12:18])
                        if "%B" in circuit.voie_ftp.modele_nom_fichier and len(transmission_message.message.entete) > 19:
                            nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%B", transmission_message.message.entete[19:])
                        else:
                            nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%B","")
                        if "%N" in circuit.voie_ftp.modele_nom_fichier:
                            nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%N",str(num_msg).zfill(8))
                            num_msg = num_msg + 1
                        if "%E" in circuit.voie_ftp.modele_nom_fichier:
                            nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%E", "a")
                        if transmission_message.message.date:
                            if "%y" in circuit.voie_ftp.modele_nom_fichier:
                                nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%y", transmission_message.message.date.strftime("%Y"))
                            if "%m" in circuit.voie_ftp.modele_nom_fichier:
                                nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%m", transmission_message.message.date.strftime("%m"))
                            if "%d" in circuit.voie_ftp.modele_nom_fichier:
                                nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%d", transmission_message.message.date.strftime("%d"))
                            if "%H" in circuit.voie_ftp.modele_nom_fichier:
                                nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%H", transmission_message.message.date.strftime("%H"))
                            if "%M" in circuit.voie_ftp.modele_nom_fichier:
                                nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%M", transmission_message.message.date.strftime("%M"))
                        else:
                            if "%y" in circuit.voie_ftp.modele_nom_fichier:
                                nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%y","")
                            if "%m" in circuit.voie_ftp.modele_nom_fichier:
                                nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%m","")
                            if "%d" in circuit.voie_ftp.modele_nom_fichier:
                                nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%d","")
                            if "%H" in circuit.voie_ftp.modele_nom_fichier:
                                nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%H","")
                            if "%M" in circuit.voie_ftp.modele_nom_fichier:
                                nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%M","")
                        if "%S" in circuit.voie_ftp.modele_nom_fichier:
                            nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%S", timezone.now().strftime("%S"))
                        if "%D" in circuit.voie_ftp.modele_nom_fichier:
                            nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%D", timezone.now().strftime("%y%m%d"))
                        if "%t" in circuit.voie_ftp.modele_nom_fichier:
                            nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%t", timezone.now().strftime("%H%M%S"))
                    elif nom_fichier_a_envoyer == "":
                        nom_fichier_a_envoyer = transmission_message.message.entete
                except Exception as e:
                    print(transmission_message.message.entete, e)
                message_a_envoye, csn = append_message_new(circuit.taille_csn, transmission_a_envoye, transmission_message, csn, csn_max, message_a_envoye)
                if (circuit.voie_ftp.taille_max_fichier != 0 and message_a_envoye.__sizeof__() > circuit.voie_ftp.taille_max_fichier * 1024)\
                    or (circuit.voie_ftp.nombre_messages_max !=0 and numero % circuit.voie_ftp.nombre_messages_max == 0)\
                    or iteration == nb_transmission:
                    circuit.refresh_from_db()
                    if circuit.etat_transmission in ["deroute", "desactive"]:
                        return False
                    #transfert = envoi_ftp_transmission_message(circuit, transmission_a_envoye, nom_fichier_a_envoyer, message_a_envoye)
                    transfert = envoi_ftp_transmission_message_new(circuit, nom_fichier_a_envoyer, message_a_envoye)
                    message_a_envoye = b""
                    nom_fichier_a_envoyer = ""
                    #transmission_a_envoye = []
                    numero = 0
                if not transfert or len(transmission_a_envoye) > 100:
                    break
            except Exception as e:
                print(transmission_message.message.entete, e)
        if len(transmission_a_envoye) != 0:
            try:
                historique_activite_circuit_save(circuit)
            except:
                pass
            transmission_message_update_new(transmission_a_envoye)
    if circuit.type_circuit == "fichier" or circuit.type_circuit == "mixed":
        csn_max = int("9".zfill(circuit.taille_csn).replace("0","9")) + 1
        try:
            csn = 100
            #transmission_message = TransmissionDocument.objects.filter(circuit=circuit.id, etat_transmission="transmis").order_by("-date_transmission")[0]
            #csn = (int(transmission_message.csn) + 1) % csn_max
        except Exception:
            csn = 1
        for transmission_document in circuit.transmission_documents:
            circuit.refresh_from_db()
            if circuit.etat_transmission in ["deroute", "desactive"]:
                return False
            try:
                transfert = envoi_ftp_transmission_document(circuit, transmission_document, transmission_document.document.chemin, csn)
                if not transfert:
                    break
                csn = (csn + 1) % csn_max
            except Exception as e:
                print(e)
    return transfert

def envoi_ftp_transmission_message(circuit, transmission_messages, fichier, contenu):
    voie = circuit.voie_ftp
    ftp = FTP()
    if voie.mode_passif:
        ftp.set_pasv(True)
    else:
        ftp.set_pasv(False)
    try:
        try:
            response = ftp.connect(voie.hote, voie.port, 40).split(" ")
        except:
            response = ["erreur"]
        if "220" not in response[0] and voie.hote_alternatif != "" and voie.port_alternatif != None:
            try:
                response = ftp.connect(voie.hote_alternatif, voie.port_alternatif, 40).split(" ")
            except:
                response = ["erreur"]
        if "220" in response[0]:
            if voie.login !='anonymous':
                ftp.login(voie.login , voie.password)
            else:
                ftp.login()
            ftp.cwd(voie.dossier_depot)
            if voie.compression_gzip:
                ftp.storbinary('STOR ' + fichier+'.tmp', BytesIO(gzip.compress(contenu), ))
            else:
                ftp.storbinary('STOR ' + fichier+'.tmp', BytesIO(contenu, ))
            ftp.rename(fichier+'.tmp', fichier)
            ftp.quit()
    except Exception as e:
        print(circuit.nom, flush=True)
        print(e, flush=True)
        ftp.close()
        return False
    if response[0] != "erreur":
        transmission_message_update(transmission_messages)
        return True
    return False

def envoi_ftp_transmission_message_new(circuit, fichier, contenu):
    voie = circuit.voie_ftp
    ftp = FTP()
    if voie.mode_passif:
        ftp.set_pasv(True)
    else:
        ftp.set_pasv(False)
    try:
        try:
            response = ftp.connect(voie.hote, voie.port, 120).split(" ")
        except:
            response = ["erreur"]
        if "220" not in response[0] and voie.hote_alternatif != "" and voie.port_alternatif != None:
            try:
                response = ftp.connect(voie.hote_alternatif, voie.port_alternatif, 120).split(" ")
            except:
                response = ["erreur"]
        if "220" in response[0]:
            if voie.login !='anonymous':
                ftp.login(voie.login , voie.password)
            else:
                ftp.login()
            ftp.cwd(voie.dossier_depot)
            file_list = ftp.nlst()
            if fichier+'.tmp' not in file_list:
                if voie.compression_gzip:
                    ftp.storbinary('STOR ' + fichier+'.tmp', BytesIO(gzip.compress(contenu), ))
                else:
                    ftp.storbinary('STOR ' + fichier+'.tmp', BytesIO(contenu, ))
            ftp.rename(fichier+'.tmp', fichier)
            ftp.quit()
    except Exception as e:
        print(circuit.nom, fichier, e)
        ftp.close()
        return False
    if response[0] != "erreur":
        return True
    return False

def envoi_ftp_transmission_document(circuit, transmission_document, fichier, csn):
    voie = circuit.voie_ftp
    ftp = FTP()
    if voie.mode_passif:
        ftp.set_pasv(True)
    else:
        ftp.set_pasv(False)
    try:
        try:
            response = ftp.connect(voie.hote, voie.port, 120).split(" ")
        except:
            response = ["erreur"]
        if "220" not in response[0] and voie.hote_alternatif != "" and voie.port_alternatif != None:
            try:
                response = ftp.connect(voie.hote_alternatif, voie.port_alternatif, 120).split(" ")
            except:
                response = ["erreur"]
        if "220" in response[0]:
            if voie.login !='anonymous':
                ftp.login(voie.login , voie.password)
            else:
                ftp.login()
            ftp.cwd(voie.dossier_depot)
            file_list = ftp.nlst()
            if fichier.split("/")[-1]+'.tmp' not in file_list:
                if voie.compression_gzip:
                    ftp.storbinary('STOR ' + fichier.split("/")[-1]+'.tmp', BytesIO(gzip.compress(open(FICHIER_ARCHIVE + fichier, "rb")), ))
                else:
                    ftp.storbinary('STOR ' + fichier.split("/")[-1]+'.tmp', open(FICHIER_ARCHIVE + fichier, "rb"))
            ftp.rename(fichier.split("/")[-1]+'.tmp', fichier.split("/")[-1])
            historique_activite_circuit_save(circuit)
            ftp.quit()
    except Exception as e:
        print(e, flush=True)
        ftp.quit()
        return False
    if response[0] != "erreur":
        print(response[0], fichier, flush=True)
        transmission_document_update(transmission_document, circuit, csn)
        return True
    return False

def envoi_file_attente_socket(circuit, socket_client, alternatif):
    from transmission_message.models import TransmissionMessage
    message_a_envoye = b""
    transmission_a_envoye = []
    transfert = True
    nb_transmission = len(circuit.transmission_messages)
    csn_max = int("9".zfill(circuit.taille_csn).replace("0","9")) + 1
    try:
        csn = 100
        #transmission_message = TransmissionMessage.objects.filter(circuit=circuit.id, etat_transmission="transmis").order_by("-date_transmission")[0]
        #csn = (int(transmission_message.csn) + 1) % csn_max
    except:
        csn = 1
    try:
        numero = 0
        iteration = 0
        for transmission_message in circuit.transmission_messages:
            numero = numero + 1
            iteration = iteration + 1
            message_a_envoye, csn = append_message_new(circuit.taille_csn, transmission_a_envoye, transmission_message, csn, csn_max, message_a_envoye, True)
            if (numero % 50 == 0 and numero != 0) or iteration == nb_transmission:
                circuit.refresh_from_db()
                if circuit.etat_transmission in ["deroute", "desactive"]:
                    return False
                transfert = envoi_socket_transmission_message(circuit, transmission_a_envoye, message_a_envoye, socket_client, alternatif)
                message_a_envoye = b""
                #transmission_a_envoye = []
                numero = 0
            if not transfert:
                break
        if len(transmission_a_envoye) != 0:
            transmission_message_update_new(transmission_a_envoye)
    except Exception as e:
        print(e, circuit.nom)
    return transfert

def envoi_socket_transmission_message(circuit, transmission_messages, message_a_envoye, socket_client, alternatif):
    try:
        sent = False
        try:
            socket_client.send(message_a_envoye)
            sent = True
        except Exception as e:
            pass
        if not sent:
            if not alternatif:
                socket_client.connect((circuit.voie_socket.hote, circuit.voie_socket.port))
            else:
                socket_client.connect((circuit.voie_socket.hote_alternatif, circuit.voie_socket.port_alternatif))
            socket_client.send(message_a_envoye)
        historique_activite_circuit_save(circuit)
        #transmission_message_update(transmission_messages)
        return True
    except Exception as e:
        print(e, circuit.nom)
        return False

def envoi_file_attente_http(circuit):
    from transmission_message.models import TransmissionMessage
    if circuit.type_circuit == "gts" or circuit.type_circuit == "mixed":
        csn_max = int("9".zfill(circuit.taille_csn).replace("0","9")) + 1
        try:
            csn = 100
            #transmission_message = TransmissionMessage.objects.filter(circuit=circuit.id, etat_transmission="transmis").order_by("-date_transmission")[0]
            #csn = (int(transmission_message.csn) + 1) % csn_max
        except:
            csn = 1
        transfert = True
        message_a_envoye = b""
        transmission_a_envoye = []
        nb_transmission = len(circuit.transmission_messages)
        numero = 0
        iteration = 0
        for transmission_message in circuit.transmission_messages:
            numero = numero + 1
            iteration = iteration + 1
            message_a_envoye, csn = append_message(circuit.taille_csn, transmission_a_envoye, transmission_message, csn, csn_max, message_a_envoye)
            if message_a_envoye == b"":
                nom_fichier_a_envoyer = transmission_message.message.entete
            if (numero % 50 == 0) or iteration == nb_transmission:
                circuit.refresh_from_db()
                if circuit.etat_transmission in ["deroute", "desactive"]:
                    return False
                transfert = envoi_http_transmission_message(circuit, circuit.voie_http, transmission_a_envoye, nom_fichier_a_envoyer, message_a_envoye)
                message_a_envoye = b""
                transmission_a_envoye = []
                numero = 0
            if not transfert:
                break
    if circuit.type_circuit == "fichier" or circuit.type_circuit == "mixed":
        for transmission_document in circuit.transmission_documents.all():
            circuit.refresh_from_db()
            if circuit.etat_transmission in ["deroute", "desactive"]:
                return False
            transfert = envoi_http_transmission_document(circuit, circuit.voie_http, transmission_document, transmission_document.document.chemin)
            if not transfert:
                break
    return transfert

def envoi_http_transmission_message(circuit, transmission_messages, nom_fichier, contenu):
    voie = circuit.voie_http
    url = voie.hote + ':' + str(voie.port)+ "/" + voie.api
    url_alternative = voie.hote_alternatif + ':' + str(voie.port_alternatif)+ "/" + voie.api
    envoye = False
    fichier = BytesIO(contenu, )
    fichier.name = nom_fichier
    files = {'file': fichier}
    try:
        requests.post(url, files=files)
        envoye = True
    except Exception:
        pass
    if not envoye:
        try:
            requests.post(url_alternative, files=files)
            envoye = True
        except Exception:
            pass
    if envoye:
        historique_activite_circuit_save(circuit)
        transmission_message_update(transmission_messages)
        return True
    return False

def envoi_http_transmission_document(circuit, transmission_document, fichier):
    voie = circuit.voie_http
    url = voie.hote + ':' + str(voie.port)+ "/" + voie.api
    url_alternative = voie.hote_alternatif + ':' + str(voie.port_alternatif)+ "/" + voie.api
    envoye = False
    files = {'file': FICHIER_ARCHIVE + fichier}
    try:
        requests.post(url, files=files)
        envoye = True
    except Exception:
        pass
    if not envoye:
        try:
            requests.post(url_alternative, files=files)
            envoye = True
        except Exception:
            pass
    if envoye:
        historique_activite_circuit_save(circuit)
        transmission_document_update(transmission_document, circuit)
        return True
    return False

def envoi_file_attente_email(circuit):
    from transmission_message.models import TransmissionMessage
    from transmission_document.models import TransmissionDocument

    transfert = True
    if circuit.type_circuit == "gts" or circuit.type_circuit == "mixed":
        csn_max = int("9".zfill(circuit.taille_csn).replace("0","9")) + 1
        try:
            csn = 100
            #transmission_message = TransmissionMessage.objects.filter(circuit=circuit.id, etat_transmission="transmis").order_by("-date_transmission")[0]
            #csn = (int(transmission_message.csn) + 1) % csn_max
        except:
            csn = 1
        message_a_envoye = b""
        transmission_a_envoye = []
        nb_transmission = len(circuit.transmission_messages)
        numero = 0
        iteration = 0
        for transmission_message in circuit.transmission_messages:
            numero = numero + 1
            iteration = iteration + 1
            if message_a_envoye == b"":
                if circuit.voie_email.objet.strip() != "":
                    nom_fichier_a_envoyer = circuit.voie_email.objet.strip()
                    if "%T" in circuit.voie_email.objet:
                        nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%T", transmission_message.message.entete[0:6])
                    if "%C" in circuit.voie_email.objet:
                        nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%C", transmission_message.message.entete[7:11])
                    if "%Y" in circuit.voie_email.objet:
                        nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%Y", transmission_message.message.entete[7:11])
                    if "%B" in circuit.voie_email.objet:
                        nom_fichier_a_envoyer = nom_fichier_a_envoyer.replace("%Y", transmission_message.message.entete[19:])
                else:
                    nom_fichier_a_envoyer = transmission_message.message.entete
            message_a_envoye, csn = append_message(circuit.taille_csn, transmission_a_envoye, transmission_message, csn, csn_max, message_a_envoye)
            if (circuit.voie_email.nombre_messages_max !=0 and numero % circuit.voie_email.nombre_messages_max == 0)\
               or iteration == nb_transmission:
            # if numero % 50 == 0 or iteration == nb_transmission:
                circuit.refresh_from_db()
                if circuit.etat_transmission in ["deroute", "desactive"]:
                    return False
                transfert = envoi_email_transmission_message(circuit, transmission_a_envoye, nom_fichier_a_envoyer, message_a_envoye)
                message_a_envoye = b""
                transmission_a_envoye = []
                numero = 0
            if not transfert:
                break
    if circuit.type_circuit == "fichier" or circuit.type_circuit == "mixed":
        try:
            csn = 100
            #transmission_message = TransmissionDocument.objects.filter(circuit=circuit.id, etat_transmission="transmis").order_by("-date_transmission")[0]
            #csn = (int(transmission_message.csn) + 1) % csn_max
        except Exception:
            csn = 1
        for transmission_document in circuit.transmission_documents:
            circuit.refresh_from_db()
            if circuit.etat_transmission in ["deroute", "desactive"]:
                return False
            transfert = envoi_email_transmission_document(circuit, transmission_document, transmission_document.document.chemin, csn)
            if not transfert:
                break
            csn = (csn + 1) % csn_max
    return transfert

def envoi_email_transmission_message(circuit, transmission_messages, nom_fichier, contenu):
    voie = circuit.voie_email
    destinataires = [destinataire.email for destinataire in voie.emails]
    destinataires = ", ".join(destinataires)
    email = EmailMessage()
    if voie.piece_jointe:
        email.add_attachment(contenu, maintype="application",subtype="octet-stream", filename=nom_fichier)
    else:
        email.set_content(contenu.decode('ISO-8859-1'))
    
    if voie.objet == '':
        email['Subject'] = nom_fichier
    else:
        email['Subject'] = voie.objet
    email['From'] = ADRESSE_EMAIL
    email['Bcc'] = destinataires
    try:
        server_smtp = smtplib.SMTP(IP_SERVER_SMTP, PORT_SERVER_SMTP)
        server_smtp.login(ADRESSE_EMAIL, PASSWORD_EMAIL)
        server_smtp.send_message(email)
        server_smtp.quit()
        historique_activite_circuit_save(circuit)
        transmission_message_update(transmission_messages)
        return True
    except Exception as e:
        pass
    return False

def envoi_email_transmission_document(circuit, transmission_document, fichier, csn):
    voie = circuit.voie_email
    destinataires = [destinataire.email for destinataire in voie.emails]
    destinataires = ", ".join(destinataires)
    email = EmailMessage()
    with open(FICHIER_ARCHIVE + fichier, "rb") as input_file:
        fichier_a_envoye = input_file.read()
    nom_fichier = fichier.split("/")[-1]
    extension = nom_fichier.split(".")[-1]
    extensions_piece_jointe = []
    if voie.extensions_piece_jointe and voie.extensions_piece_jointe != '':
        extensions_piece_jointe = voie.extensions_piece_jointe.split(',')
    if voie.piece_jointe and extension in extensions_piece_jointe:
        email.add_attachment(fichier_a_envoye, maintype="application",subtype="octet-stream", filename=nom_fichier)
    else:
        email.set_content(fichier_a_envoye.decode('ISO-8859-1'))
    if voie.objet == '':
        email['Subject'] = nom_fichier
    else:
        email['Subject'] = voie.objet
    email['From'] = ADRESSE_EMAIL
    email['Bcc'] = destinataires
    try:
        server_smtp = smtplib.SMTP(IP_SERVER_SMTP, PORT_SERVER_SMTP)
        server_smtp.login(ADRESSE_EMAIL, PASSWORD_EMAIL)
        server_smtp.send_message(email)
        server_smtp.quit()
        historique_activite_circuit_save(circuit)
        transmission_document_update(transmission_document, circuit, csn)
        return True
    except Exception as e:
        print(e)
    return False

def historique_activite_circuit_save(circuit):
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer
    from circuit.serializers import CircuitSetSerializer

    circuit.etat_transmission = "actif"
    circuit.date_derniere_transmission = timezone.now()
    circuit.save(update_fields=["etat_transmission", "date_derniere_transmission"])
    data_historique = {
        "circuit": circuit.id,
        "etat_transmission": "actif",
        "etat_reception": circuit.etat_reception
    }
    historique_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique)
    if historique_serializer.is_valid():
        historique_serializer.save()
    else:
        print(historique_serializer.errors, flush=True)


def transmission_message_update_new(transmission_messages):
    from transmission_message.models import TransmissionMessage
    try:
        TransmissionMessage.objects.bulk_update(transmission_messages, ['etat_transmission', 'date_transmission', 'csn'])
    except Exception as e:
        print(e)

def transmission_message_update(transmission_messages):
    from transmission_message.serializers import TransmissionMessageSetSerializer
    for transmission in transmission_messages:
        transmission_serializer = TransmissionMessageSetSerializer(transmission["transmission"], data=transmission, partial=True)
        if transmission_serializer.is_valid():
            transmission_serializer.save()
        else:
            print(transmission_serializer.errors, flush=True)

def transmission_document_update(transmission_document, circuit, csn=None):
    from transmission_document.serializers import TransmissionDocumentSetSerializer
    from transmission_document.models import TransmissionDocument

    if not csn:
        csn_max = int("9".zfill(circuit.taille_csn).replace("0","9")) + 1
        try:
            csn = 100
            #transmission_message = TransmissionDocument.objects.filter(circuit=circuit.id, etat_transmission="transmis").order_by("-date_transmission")[0]
            #csn = (int(transmission_message.csn) + 1) % csn_max
        except Exception:
            csn = 1

    transmission_data = {
        "id":transmission_document.id,
        "etat_transmission": "transmis",
        "csn": str(csn).zfill(circuit.taille_csn),
        "date_transmission": timezone.now()
    }

    transmission_serializer = TransmissionDocumentSetSerializer(transmission_document, data=transmission_data, partial=True)
    if transmission_serializer.is_valid():
        transmission_serializer.save()
    else:
        print(transmission_serializer.errors, flush=True)

def append_message(taille_csn, transmission_a_envoye, transmission_message, csn, csn_max, message_a_envoye, messsage_socket = False):

    if transmission_message.message.binaire:
        try:
            with open(FICHIER_ARCHIVE + transmission_message.message.chemin_fichier, "rb") as input_file:
                file_content = input_file.read()
                file_content = b"" + CR + CR + LF + str(csn).zfill(taille_csn).encode("ISO-8859-1") + CR + CR + file_content + CR + CR + LF + b""
                if messsage_socket:
                    message_a_envoye = message_a_envoye + (str(len(file_content)).zfill(8) + "AN").encode("ISO-8859-1") +  file_content
                else:
                    message_a_envoye = message_a_envoye + (str(len(file_content)).zfill(8) + "00").encode("ISO-8859-1") +  file_content
        except:
            print("fichier introuvable (envoi file attente ftp) le message sera comme même marqué comme transmis", flush=True)
    else:
        try:
            file_content = b"" + CR + CR + LF + str(csn).zfill(taille_csn).encode("ISO-8859-1") + CR + CR + LF + transmission_message.message.contenu.encode("ISO-8859-1") + CR + CR + LF + b""
            if messsage_socket:
                message_a_envoye = message_a_envoye + (str(len(file_content)).zfill(8) + "AN").encode("ISO-8859-1") +  file_content
            else:
                message_a_envoye = message_a_envoye + (str(len(file_content)).zfill(8) + "00").encode("ISO-8859-1") +  file_content
        except Exception as e:
            print(e)
            print("contenu introuvable (envoi file attente ftp) le message sera comme même marqué comme transmis", flush=True)
    transmission_a_envoye.append({
        "transmission": transmission_message,
        "etat_transmission": "transmis",
        "date_transmission": timezone.now(),
        "csn": str(csn).zfill(taille_csn)
    })
    csn = (csn + 1) % csn_max
    return (message_a_envoye, csn)

def append_message_new(taille_csn, transmission_a_envoye, transmission_message, csn, csn_max, message_a_envoye, messsage_socket = False):

    if transmission_message.message.binaire:
        try:
            with open(FICHIER_ARCHIVE + transmission_message.message.chemin_fichier, "rb") as input_file:
                file_content = input_file.read()
                file_content = b"" + CR + CR + LF + str(csn).zfill(taille_csn).encode("ISO-8859-1") + CR + CR + file_content + CR + CR + LF + b""
                if messsage_socket:
                    message_a_envoye = message_a_envoye + (str(len(file_content)).zfill(8) + "AN").encode("ISO-8859-1") +  file_content
                else:
                    message_a_envoye = message_a_envoye + (str(len(file_content)).zfill(8) + "00").encode("ISO-8859-1") +  file_content
        except:
            print("fichier introuvable (envoi file attente ftp) le message sera comme même marqué comme transmis", flush=True)
    else:
        try:
            file_content = b"" + CR + CR + LF + str(csn).zfill(taille_csn).encode("ISO-8859-1") + CR + CR + LF + transmission_message.message.contenu.encode("ISO-8859-1") + CR + CR + LF + b""
            if messsage_socket:
                message_a_envoye = message_a_envoye + (str(len(file_content)).zfill(8) + "AN").encode("ISO-8859-1") +  file_content
            else:
                message_a_envoye = message_a_envoye + (str(len(file_content)).zfill(8) + "00").encode("ISO-8859-1") +  file_content
        except Exception as e:
            print(e)
            print("contenu introuvable (envoi file attente ftp) le message sera comme même marqué comme transmis", flush=True)
    
    transmission_message.etat_transmission = "transmis"
    transmission_message.date_transmission = timezone.now()
    transmission_message.csn = str(csn).zfill(taille_csn)
    
    transmission_a_envoye.append(transmission_message)

    csn = (csn + 1) % csn_max
    return (message_a_envoye, csn)