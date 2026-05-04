from django.utils import timezone
from ametcom2_backend.settings import FICHIER_ARCHIVE, PORT_SERVER_SMTP, IP_SERVER_SMTP, ADRESSE_EMAIL, PASSWORD_EMAIL
from ftplib import FTP
from email.message import EmailMessage
import smtplib, requests

def envoi_fichier(fichier, circuit, priorite, to_copie=False):
    fichier_en_file_attente(fichier, circuit, priorite)
    if circuit.etat_transmission == "deroute" and not to_copie:
        fichier_en_file_attente(fichier, circuit.circuit_deroutement, priorite)
    if not to_copie:
        for circuit_copie in circuit.copie_tx.all():
            fichier_en_file_attente(fichier, circuit_copie, priorite)

def envoi_ftp(fichier, circuit, priorite, to_copie):
    voie = circuit.voie_ftp
    if circuit.etat_transmission == "desactive" or circuit.etat_transmission == "deroute":
        fichier_en_file_attente(fichier, circuit, priorite)
        if circuit.etat_transmission == "deroute" and not to_copie:
            envoi_fichier(fichier, circuit.circuit_deroutement, priorite, to_copie=True)
        return
    ftp = FTP()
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
            ftp.storbinary("STOR " + fichier["nom"], open(FICHIER_ARCHIVE + fichier["chemin"], "rb"))
            ftp.quit()
            fichier_envoye(fichier, circuit, priorite)
        else:
            fichier_en_file_attente(fichier, circuit, priorite)
    except Exception as e:
        print(e, flush=True)
        ftp.quit()
        fichier_en_file_attente(fichier, circuit, priorite)
    if not to_copie:
        for circuit_copie in circuit.copie_tx.all():
            envoi_fichier(fichier, circuit_copie, priorite, to_copie=True)

def envoi_email(fichier, circuit, priorite, to_copie):
    voie = circuit.voie_email
    if circuit.etat_transmission == "desactive" or circuit.etat_transmission == "deroute":
        fichier_en_file_attente(fichier, circuit, priorite)
        if circuit.etat_transmission == "deroute" and not to_copie:
            envoi_fichier(fichier, circuit.circuit_deroutement, priorite, to_copie=True)
        return
    destinataires = [destinataire.email for destinataire in voie.emails.all()]
    destinataires = ", ".join(destinataires)
    email = EmailMessage()
    with open(FICHIER_ARCHIVE + fichier["chemin"], 'rb') as input_file:
        contenu_fichier = input_file.read()
    email.add_attachment(contenu_fichier, maintype="application",subtype="octet-stream", filename=fichier["nom"])
    email['Subject'] = fichier["nom"]
    email['From'] = ADRESSE_EMAIL
    email['Bcc'] = destinataires
    try:
        server_smtp = smtplib.SMTP(IP_SERVER_SMTP, PORT_SERVER_SMTP)
        server_smtp.login(ADRESSE_EMAIL, PASSWORD_EMAIL)
        server_smtp.send_fichier(email)
        server_smtp.quit()
        fichier_envoye(fichier, circuit, priorite)
    except:
        fichier_en_file_attente(fichier, circuit, priorite)
    if not to_copie:
        for circuit_copie in circuit.copie_tx.all():
            envoi_fichier(fichier, circuit_copie, priorite, to_copie=True)

def envoi_http(fichier, circuit, priorite, to_copie):
    voie = circuit.voie_http
    if circuit.etat_transmission == "desactive" or circuit.etat_transmission == "deroute":
        fichier_en_file_attente(fichier, circuit, priorite)
        if circuit.etat_transmission == "deroute" and not to_copie:
            envoi_fichier(fichier, circuit.circuit_deroutement, priorite, to_copie=True)
        return
    url = voie.hote + ':' + str(voie.port)+ "/" + voie.api
    url_alternative = voie.hote_alternatif + ':' + str(voie.port_alternatif)+ "/" + voie.api
    files = {'file': open(FICHIER_ARCHIVE + fichier["chemin"], "rb")}
    envoye = False
    try:
        requests.post(url, files=files)
        fichier_envoye(fichier, circuit, priorite)
        envoye = True
    except Exception:
        pass
    if not envoye and voie.hote_alternatif != "" and voie.port_alternatif != None:
        try:
            requests.post(url_alternative, files=files)
            fichier_envoye(fichier, circuit, priorite)
            envoye = True
        except Exception:
            pass
    if not envoye:
        pass
    if not to_copie:
        for circuit_copie in circuit.copie_tx.all():
            envoi_fichier(fichier, circuit_copie, priorite, to_copie=True)

def fichier_envoye(fichier, circuit, priorite):
    from circuit.serializers import CircuitSetSerializer
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer
    from transmission_document.serializers import TransmissionDocumentSetSerializer
    from transmission_document.models import TransmissionDocument
    csn_max = int("9".zfill(circuit.taille_csn).replace("0","9"))
    try:
        transmission_message = TransmissionDocument.objects.filter(circuit=circuit.id, etat_transmission="transmis").order_by("-date_transmission")[0]
        csn = str(int(transmission_message.csn) % csn_max + 1).zfill(5)
    except Exception:
        csn = "1".zfill(circuit.taille_csn)
    data_transmission_document = {
        "document": fichier["id"],
        "circuit": circuit.id,
        "priorite": priorite,
        "csn": csn,
        "etat_transmission": "transmis",
        "date_transmission": timezone.now()
    }
    transmission_document_serializer = TransmissionDocumentSetSerializer(data=data_transmission_document)
    if transmission_document_serializer.is_valid():
        transmission_document_serializer.save()
    else:
        print(transmission_document_serializer.errors, flush=True)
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

def fichier_en_file_attente(fichier, circuit, priorite):
    from transmission_document.models import TransmissionDocument
    from transmission_document.serializers import TransmissionDocumentSetSerializer
    
    data_transmission_document = {
        "document": fichier["id"],
        "circuit": circuit.id,
        "priorite": priorite,
        "csn": "-001",
        "etat_transmission": "en_file_attente",
        "date_file_attente": timezone.now()
    }
    transmission_document_serializer = TransmissionDocumentSetSerializer(data=data_transmission_document)
    if transmission_document_serializer.is_valid():
        transmission_document_serializer.save()
        # transmission_document_count = TransmissionDocument.objects.filter(circuit=circuit.id, etat_transmission="en_file_attente").count()
        # if transmission_document_count > circuit.taille_file_attente:
        #     try:
        #         TransmissionDocument.objects.filter(
        #                 id__in=TransmissionDocument.objects.filter(
        #                     circuit=circuit.id,
        #                     etat_transmission="en_file_attente"
        #                 ).order_by(
        #                     "date_file_attente"
        #                 ).values_list(
        #                     'id', flat=True
        #                 )[0:transmission_document_count - circuit.taille_file_attente]
        #             ).update(
        #                 etat_transmission='purge',
        #                 date_purge=timezone.now()
        #             )
        #     except:
        #         pass
    else:
        print(transmission_document_serializer.errors, flush=True)
