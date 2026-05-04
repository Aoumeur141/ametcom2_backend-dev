from django.utils import timezone
from ametcom2_backend.settings import PORT_SERVER_SMTP, IP_SERVER_SMTP, ADRESSE_EMAIL, PASSWORD_EMAIL
from django.db.models import Q
import re
from ftplib import FTP
from io import BytesIO
from email.message import EmailMessage
import socket, smtplib, requests

def envoi_message(message, circuit, to_copie=False):
    message_en_file_attente(message, circuit)
    if circuit.etat_transmission == "deroute" and not to_copie:
        message_en_file_attente(message, circuit.circuit_deroutement)
    if not to_copie:
        for circuit_copie in circuit.copie_tx.all():
            message_en_file_attente(message, circuit_copie)

def envoi_ftp(message, circuit, voie, to_copie):
    if circuit.etat_transmission == "desactive" or circuit.etat_transmission == "deroute":
        message_en_file_attente(message, circuit)
        if circuit.etat_transmission == "deroute" and not to_copie:
            envoi_message(message, circuit.circuit_deroutement, to_copie=True)
        return
    ftp = FTP()
    ftp.set_pasv(False)
    if voie.mode_passif:
        ftp.set_pasv(True)
    try:
        try:
            response = ftp.connect(voie.hote, voie.port, 3).split(" ")
        except:
            response = ["erreur"]
        if response[0] != "220" and voie.hote_alternatif != "" and voie.port_alternatif != None:
            try:
                response = ftp.connect(voie.hote_alternatif, voie.port_alternatif, 3).split(" ")
            except:
                response = ["erreur"]
        if response[0] == "220":
            if voie.login !='anonymous':
                ftp.login(voie.login , voie.password)
            else:
                ftp.login()
            ftp.cwd(voie.dossier_depot)
            fichier = BytesIO(message['contenu'], )
            if voie.modele_nom_fichier.strip() != "":
                fichier.name = voie.modele_nom_fichier.strip()
                if "%T" in voie.modele_nom_fichier:
                    fichier.name = fichier.name.replace("%T", message["entete"][0:6])
                if "%C" in voie.modele_nom_fichier:
                    fichier.name = fichier.name.replace("%C", message["entete"][7:11])
                if "%Y" in voie.modele_nom_fichier:
                    fichier.name = fichier.name.replace("%Y", message["entete"][7:11])
                if "%B" in voie.modele_nom_fichier:
                    fichier.name = fichier.name.replace("%Y", message["entete"][19:])
                if message["date"]:
                    if "%y" in voie.modele_nom_fichier:
                        fichier.name = fichier.name.replace("%y", message["date"].strftime("%Y"))
                    if "%m" in voie.modele_nom_fichier:
                        fichier.name = fichier.name.replace("%m", message["date"].strftime("%m"))
                    if "%d" in voie.modele_nom_fichier:
                        fichier.name = fichier.name.replace("%d", message["date"].strftime("%d"))
                    if "%H" in voie.modele_nom_fichier:
                        fichier.name = fichier.name.replace("%H", message["date"].strftime("%H"))
                    if "%M" in voie.modele_nom_fichier:
                        fichier.name = fichier.name.replace("%M", message["date"].strftime("%M"))
                else:
                    if "%y" in voie.modele_nom_fichier:
                        fichier.name = fichier.name.replace("%y","")
                    if "%m" in voie.modele_nom_fichier:
                        fichier.name = fichier.name.replace("%m","")
                    if "%d" in voie.modele_nom_fichier:
                        fichier.name = fichier.name.replace("%d","")
                    if "%H" in voie.modele_nom_fichier:
                        fichier.name = fichier.name.replace("%H","")
                    if "%M" in voie.modele_nom_fichier:
                        fichier.name = fichier.name.replace("%M","")
                if "%S" in voie.modele_nom_fichier:
                    fichier.name = fichier.name.replace("%S", timezone.now().strftime("%S"))
                if "%D" in voie.modele_nom_fichier:
                    fichier.name = fichier.name.replace("%D", timezone.now().strftime("%y%m%d"))
                if "%t" in voie.modele_nom_fichier:
                    fichier.name = fichier.name.replace("%t", timezone.now().strftime("%H%M%S"))
            else:
                fichier.name = message['entete']
            ftp.storbinary('STOR ' + fichier.name, fichier)
            ftp.quit()
            message_envoye(message, circuit)
        else:
            ftp.close()
            message_en_file_attente(message, circuit)
    except :
        ftp.close()
        message_en_file_attente(message, circuit)

    if not to_copie:
        for circuit_copie in circuit.copie_tx.all():
            envoi_message(message, circuit_copie, to_copie=True)

def envoi_socket(message, circuit, voie, to_copie):
    if circuit.etat_transmission == "desactive" or circuit.etat_transmission == "deroute":
        message_en_file_attente(message, circuit)
        if circuit.etat_transmission == "deroute" and not to_copie:
            envoi_message(message, circuit.circuit_deroutement, to_copie=True)
        return
    socket_client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    socket_client.settimeout(2)
    connecte = False
    try:
        socket_client.connect((voie.hote, voie.port))
        connecte = True
    except:
        pass
    if not connecte:
        try:
            socket_client.connect((voie.hote_alternatif, voie.port_alternatif))
            connecte = True
        except:
            pass
    if connecte:
        socket_client.send(message['contenu'])
        message_envoye(message, circuit)
    else:
        message_en_file_attente(message, circuit)
    if not to_copie:
        for circuit_copie in circuit.copie_tx.all():
            envoi_message(message, circuit_copie, to_copie=True)

def envoi_email(message, circuit, voie, to_copie):
    if circuit.etat_transmission == "desactive" or circuit.etat_transmission == "deroute":
        message_en_file_attente(message, circuit)
        if circuit.etat_transmission == "deroute" and not to_copie:
            envoi_message(message, circuit.circuit_deroutement, to_copie=True)
        return
    destinataires = [destinataire.email for destinataire in voie.emails]
    destinataires = ", ".join(destinataires)
    email = EmailMessage()
    if message['binaire']:
        nom_fichier = message['entete']
        email.add_attachment(message['contenu'], maintype="application",subtype="octet-stream", filename=nom_fichier)
    else:
        email.set_content(message['contenu'].decode('ISO-8859-1'))
    if voie.corps.strip() != "":
        email["Subject"] = voie.objet.strip()
        if "%T" in voie.objet:
            email["Subject"] = email["Subject"].replace("%T", message["entete"][0:6])
        if "%C" in voie.objet:
            email["Subject"] = email["Subject"].replace("%C", message["entete"][7:11])
        if "%Y" in voie.objet:
            email["Subject"] = email["Subject"].replace("%Y", message["entete"][7:11])
        if "%B" in voie.objet:
            email["Subject"] = email["Subject"].replace("%Y", message["entete"][19:])
    else:
        email['Subject'] = message['entete']
    email['From'] = ADRESSE_EMAIL
    email['Bcc'] = destinataires
    try:
        server_smtp = smtplib.SMTP(IP_SERVER_SMTP, PORT_SERVER_SMTP)
        server_smtp.login(ADRESSE_EMAIL, PASSWORD_EMAIL)
        server_smtp.send_message(email)
        server_smtp.quit()
        message_envoye(message, circuit)
    except:
        message_en_file_attente(message, circuit)
    if not to_copie:
        for circuit_copie in circuit.copie_tx.all():
            envoi_message(message, circuit_copie, to_copie=True)

def envoi_http(message, circuit, voie, to_copie):
    if circuit.etat_transmission == "desactive" or circuit.etat_transmission == "deroute":
        message_en_file_attente(message, circuit)
        if circuit.etat_transmission == "deroute" and not to_copie:
            envoi_message(message, circuit.circuit_deroutement, to_copie=True)
        return
    url = voie.hote + ':' + str(voie.port)+ "/" + voie.api
    url_alternative = voie.hote_alternatif + ':' + str(voie.port_alternatif)+ "/" + voie.api
    envoye = False
    fichier = BytesIO(message['contenu'], )
    fichier.name = message['entete']
    files = { 'file': fichier }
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
        message_envoye(message, circuit)
    else:
        message_en_file_attente(message, circuit)
    if not to_copie:
        for circuit_copie in circuit.copie_tx.all():
            envoi_message(message, circuit_copie, to_copie=True)

def message_envoye(message, circuit):
    from circuit.serializers import CircuitSetSerializer
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer
    from transmission_message.serializers import TransmissionMessageSetSerializer
    from transmission_message.models import TransmissionMessage

    csn_max = int("9".zfill(circuit.taille_csn).replace("0","9"))
    try:
        transmission_message = TransmissionMessage.objects.filter(circuit=circuit.id, etat_transmission="transmis").order_by("-date_transmission")[0]
        csn = str(int(transmission_message.csn) % csn_max + 1).zfill(circuit.taille_csn)
    except Exception:
        csn = "1".zfill(circuit.taille_csn)
    data_transmission_message = {
        "message": message["id"],
        "circuit": circuit.id,
        "priorite": message["priorite"],
        "csn": csn,
        "etat_transmission": "transmis",
        "date_transmission": timezone.now()
    }
    transmission_message_serializer = TransmissionMessageSetSerializer(data=data_transmission_message)
    if transmission_message_serializer.is_valid():
        transmission_message_serializer.save()
    else:
        print(transmission_message_serializer.errors, flush=True)
    circuit_data = {
        "date_dernier_transmission": timezone.now(),
        "etat_transmission": "actif"
    }
    circuit_serializer = CircuitSetSerializer(circuit, data=circuit_data, partial=True)
    if circuit_serializer.is_valid():
        circuit_serializer.save()
    else:
        print(circuit_serializer.errors, flush=True)
    data_historique_activite = {
        "circuit": circuit.id,
        "etat_transmission": "actif",
        "etat_reception": circuit.etat_reception
    }
    historique_activite_circuit_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique_activite)
    if historique_activite_circuit_serializer.is_valid():
        historique_activite_circuit_serializer.save()
    else:
        print(historique_activite_circuit_serializer.errors, flush=True)

def message_en_file_attente(message, circuit):
    from transmission_message.models import TransmissionMessage
    from transmission_message.serializers import TransmissionMessageSetSerializer

    data_transmission_message = {
        "message": message["id"],
        "circuit": circuit.id,
        "priorite": message["priorite"],
        "csn": "-001",
        "etat_transmission": "en_file_attente",
        "date_file_attente": timezone.now()
    }
    transmission_message_serializer = TransmissionMessageSetSerializer(data=data_transmission_message)
    if transmission_message_serializer.is_valid():
        transmission_message_serializer.save()
        # transmission_message_count = TransmissionMessage.objects.filter(circuit=circuit.id, etat_transmission="en_file_attente").count()
        # if transmission_message_count > circuit.taille_file_attente:
        #     try:
        #         TransmissionMessage.objects.filter(
        #                 id__in=TransmissionMessage.objects.filter(
        #                     circuit=circuit.id,
        #                     etat_transmission="en_file_attente"
        #                 ).order_by(
        #                     "date_file_attente"
        #                 ).values_list(
        #                     'id', flat=True
        #                 )[0:transmission_message_count - circuit.taille_file_attente]
        #             ).update(
        #                 etat_transmission='purge',
        #                 date_purge=timezone.now()
        #             )
        #     except:
        #         pass
    else:
        print(transmission_message_serializer.errors, flush=True)

def message_en_file_attente_avec_priorite(message, circuit, priorite):
    from transmission_message.models import TransmissionMessage
    from transmission_message.serializers import TransmissionMessageSetSerializer

    data_transmission_message = {
        "message": message["id"],
        "circuit": circuit.id,
        "priorite": priorite,
        "csn": "-001",
        "etat_transmission": "en_file_attente",
        "date_file_attente": timezone.now()
    }
    transmission_message_serializer = TransmissionMessageSetSerializer(data=data_transmission_message)
    if transmission_message_serializer.is_valid():
        transmission_message_serializer.save()
        # transmission_message_count = TransmissionMessage.objects.filter(circuit=circuit.id, etat_transmission="en_file_attente").count()
        # if transmission_message_count > circuit.taille_file_attente:
        #     try:
        #         TransmissionMessage.objects.filter(
        #                 id__in=TransmissionMessage.objects.filter(
        #                     circuit=circuit.id,
        #                     etat_transmission="en_file_attente"
        #                 ).order_by(
        #                     "date_file_attente"
        #                 ).values_list(
        #                     'id', flat=True
        #                 )[0:transmission_message_count - circuit.taille_file_attente]
        #             ).update(
        #                 etat_transmission='purge',
        #                 date_purge=timezone.now()
        #             )
        #     except:
        #         pass
    else:
        print(transmission_message_serializer.errors, flush=True)

def transmission_compilation(message) :
    from circuit.models import Circuit
    from ttaaii.models import TTAAii
    from transmission_message.models import TransmissionMessage
    trans_messages = []

    try:
        circuits = Circuit.objects.filter(
                Q(type_circuit="gts") | 
                Q(type_circuit="mixed")
            ).exclude(
                Q(mode_voie="reception")|
                Q(type_voie="telechargement_http")|
                Q(type_voie="telechargement_ftp")|
                Q(type_voie="collecte")
            ).prefetch_related(
                "routage",
            )
        for circuit in circuits:
            ttaaii_a_router = False
            ttaaiis_routes = [ttaaii.id for ttaaii in circuit.routage.all()]
            ttaaiis_non_routes = TTAAii.objects.all().exclude(id__in=ttaaiis_routes)
            for ttaaii_route in circuit.routage.all():
                expression_route = ttaaii_route.expression.replace("/",".")
                if re.search("^"+expression_route+"$", message['entete']):
                    ttaaii_a_router = True
                    message["priorite"] = ttaaii_route.priorite
                    for ttaaii_non_route in ttaaiis_non_routes:
                        expression_non_route = ttaaii_non_route.expression.replace("/",".")
                        if re.search("^"+expression_non_route+"$", message['entete']) and re.search(expression_route,expression_non_route):
                            ttaaii_a_router = False
                            break
                    if ttaaii_a_router:
                        break
            if ttaaii_a_router:
                trans_messages.append(TransmissionMessage(message_id= message["id"],
                                                circuit_id= circuit.id,
                                                priorite= message["priorite"],
                                                csn= "-001",
                                                etat_transmission= "en_file_attente",
                                                date_file_attente= timezone.now()
                                                ))
    except Exception as e:
        print(e, message)
    
    if len(trans_messages) != 0:
        TransmissionMessage.objects.bulk_create(trans_messages)