from django.db.models import Prefetch
from django.utils import timezone
from datetime import datetime, timezone as tz
from ftplib import FTP
from ametcom2_backend.settings import FICHIER_RECPETION
from utils.traitement_messages import traitement_messages
import concurrent.futures as cf, re, threading
from croniter import croniter
from utils.extracteur_message import extraire
from datetime import timedelta

def server_telechargement_ftp():
    from circuit.models import Circuit
    from voie_telechargement_ftp.models import VoieTelechargementFTP
    from dossier.models import Dossier
    from voie_email.models import VoieEmail

    voies_telechargement_ftp = VoieTelechargementFTP.objects.exclude(circuit__etat_reception="desactive").prefetch_related(Prefetch("dossier_set", 
                                            queryset=Dossier.objects.all(), to_attr="dossiers")).select_related("circuit").prefetch_related(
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
                            )
    with cf.ThreadPoolExecutor(max_workers=15) as executor:
        executor.map(thread_telechargement_ftp, voies_telechargement_ftp)

def thread_telechargement_ftp(*args):
    from circuit.serializers import CircuitSetSerializer
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer
    from dossier.serializers import DossierSerializer
    from voie_telechargement_ftp.serializers import VoieTelechargementFTPSetSerializer

    voie_telechargement_ftp = args[0]
    circuit = voie_telechargement_ftp.circuit
    if voie_telechargement_ftp.next_iter <= timezone.now():
        try:
            ftp = FTP()
            try:
                response = ftp.connect(voie_telechargement_ftp.hote, voie_telechargement_ftp.port, 3).split(" ")
            except:
                response = ["erreur"]
            if response[0] != "220" and voie_telechargement_ftp.hote_alternatif != "" and voie_telechargement_ftp.port_alternatif != None:
                try:
                    response = ftp.connect(voie_telechargement_ftp.hote_alternatif, voie_telechargement_ftp.port_alternatif, 3).split(" ")
                except:
                    response = ["erreur"]
            if response[0] == "220":
                if voie_telechargement_ftp.login != "anonymous":
                    ftp.login(voie_telechargement_ftp.login , voie_telechargement_ftp.password)
                else:
                    ftp.login()
                for dossier in voie_telechargement_ftp.dossiers:
                    derniere_modification, plus_recent = telechargement_ftp(voie_telechargement_ftp, ftp, dossier.chemin, dossier.date_modification_plus_recente, voie_telechargement_ftp.ajouter_date)
                    if derniere_modification:
                        if derniere_modification > plus_recent:
                            data_dossier = {
                                "date_modification_plus_recente": derniere_modification
                            }
                            dossier_serializer = DossierSerializer(dossier, data=data_dossier, partial=True)
                            if dossier_serializer.is_valid():
                                dossier_serializer.save()
                            else:
                                print(dossier_serializer.errors, flush=True)
                ftp.quit()
                try:
                    data_telechargement_ftp = {
                        "next_iter": croniter(voie_telechargement_ftp.expression_cron, timezone.now()).get_next(datetime)
                    }
                    voie_telechargement_ftp_serializer = VoieTelechargementFTPSetSerializer(voie_telechargement_ftp, data=data_telechargement_ftp, partial=True)
                    if voie_telechargement_ftp_serializer.is_valid():
                        voie_telechargement_ftp_serializer.save()
                    else:
                        print(voie_telechargement_ftp_serializer.errors, flush=True)
                except Exception as e:
                    print("Server telechargement FTP erreur croniter\n", e, flush=True)
                circuit.etat_reception = "on"
                circuit.save(update_fields=["etat_reception"])
                # circuit_data = {
                #     "etat_reception":"on"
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
                historique_activite_circuit_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique_activite)
                if historique_activite_circuit_serializer.is_valid():
                    historique_activite_circuit_serializer.save()
                else:
                    print(historique_activite_circuit_serializer.errors, flush=True)
        except Exception as e:
            ftp.close()
            circuit.etat_reception = "off"
            circuit.save(update_fields=["etat_reception"])
            # circuit_data = {
            #     "etat_reception":"off"
            # }
            # circuit_serializer = CircuitSetSerializer(circuit, data=circuit_data, partial=True)
            # if circuit_serializer.is_valid():
            #     circuit_serializer.save()
            # else:
            #     print(circuit_serializer.errors, flush=True)
            data_historique_activite = {
                "circuit": circuit.id,
                "etat_transmission": circuit.etat_transmission,
                "etat_reception": "off"
            }
            historique_activite_circuit_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique_activite)
            if historique_activite_circuit_serializer.is_valid():
                historique_activite_circuit_serializer.save()
            else:
                print(historique_activite_circuit_serializer.errors, flush=True)

def telechargement_ftp(voie, ftp, dossier, date_modification_plus_recente, ajouter_date):
    from circuit.serializers import CircuitSetSerializer
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer
    from document.models import Document

    circuit = voie.circuit
    pattern_dossier = "/".join(dossier.split("/")[:-1])+"/"
    pattern_fichier = dossier.split("/")[-1].strip().replace("*", ".*")
    if pattern_fichier == "":
        pattern_fichier = ".*"
    if "%y" in pattern_fichier:
        pattern_fichier = pattern_fichier.replace("%y", timezone.now().strftime("%y"))
    if "%Y" in pattern_fichier:
        pattern_fichier = pattern_fichier.replace("%Y", timezone.now().strftime("%Y"))
    if "%d" in pattern_fichier:
        pattern_fichier = pattern_fichier.replace("%d", timezone.now().strftime("%d"))
    if "%m" in pattern_fichier:
        pattern_fichier = pattern_fichier.replace("%m", timezone.now().strftime("%m"))
    try:
        ftp.cwd(pattern_dossier)
        fichiers = ftp.nlst()
        plus_recent = date_modification_plus_recente#.replace(tzinfo=tz.utc)
        latest_modification = None
        for fichier in fichiers:
            matcher = re.match(pattern_fichier, fichier)
            if matcher:
                try:
                    last_modification = datetime.strptime(ftp.sendcmd("MDTM " + fichier)[4:], "%Y%m%d%H%M%S").replace(tzinfo=tz.utc)
                    if latest_modification:
                        if latest_modification < last_modification:
                            latest_modification = last_modification
                    else:
                        latest_modification = last_modification
                    if plus_recent < last_modification:
                        chemin = FICHIER_RECPETION + fichier
                        if ajouter_date:
                            chemin = chemin + '_' + timezone.now().strftime('%Y-%m-%d%H-%M-%S.%f')
                        with open(chemin, "wb+") as input_file:
                            ftp.retrbinary(f"RETR {fichier}", input_file.write)
                            input_file.seek(0)
                            message_recu = input_file.read()
                        if voie.sadis:
                            messages = extraire(message_recu, circuit)
                            if len(messages) == 0 and '.SIG' not in fichier:
                                TTAAiiCCCC = fichier.split('.')[0].replace('_', ' ').encode('ISO-8859-1')
                                if len(TTAAiiCCCC[12:]) < 6:
                                    date_message = timezone.now()
                                    if TTAAiiCCCC[:12].startswith(b'PG'):
                                        date_message = date_message - timedelta(hours=3)
                                    TTAAiiCCCC = TTAAiiCCCC[:12] + date_message.strftime('%d').encode('ISO-8859-1') + TTAAiiCCCC[12:]
                                message_recu = TTAAiiCCCC + b"\r\r\n" + message_recu
                        circuit.date_derniere_reception = timezone.now()
                        circuit.etat_reception = "actif"
                        circuit.save(update_fields=["date_derniere_reception", "etat_reception"])
                        # circuit_data = {
                        #     "date_derniere_reception": timezone.now(),
                        #     "etat_reception": "actif"
                        # }
                        # circuit_serializer = CircuitSetSerializer(circuit, data=circuit_data, partial=True)
                        # if circuit_serializer.is_valid():
                        #     circuit_serializer.save()
                        # else:
                        #     print(circuit_serializer.errors, flush=True)
                        data_historique_activite = {
                            "circuit": circuit.id,
                            "etat_transmission": circuit.etat_transmission,
                            "etat_reception": "actif"
                        }
                        historique_activite_circuit_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique_activite)
                        if historique_activite_circuit_serializer.is_valid():
                            historique_activite_circuit_serializer.save()
                        else:
                            print(historique_activite_circuit_serializer.errors, flush=True)
                        thread_traitement_message = threading.Thread(target=traitement_messages, args=(message_recu, circuit, chemin))
                        thread_traitement_message.start()
                except Exception as e:
                    # Note 550 Failed to change directory.
                    # Veut dire qu'on essaye d'accéder à un repertoire qui n'existe pas au niveau du server distant
                    print('1', e, circuit.nom,pattern_fichier, "server_telechargement_ftp", flush=True)
        return (latest_modification, plus_recent)
    except Exception as e:
        print('2', e, circuit.nom,pattern_fichier, "server_telechargement_ftp",flush=True)
        return (None, None)
