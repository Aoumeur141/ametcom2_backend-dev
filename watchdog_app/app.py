from django.apps import AppConfig
from utils.ftp_server import ftp_server
from utils.socket_server import socket_server
from utils.telechargement_ftp_server import server_telechargement_ftp
from utils.telechargement_http_server import server_telechargement_http
from utils.telechargement_mf import server_telechargement_mf
from utils.message_observation_attendus import message_attendu_cron, observation_attendue_cron
from utils.calcul_statistiques import calcul_statistiques_horaire, calcul_statistiques_messages,\
    calcul_statistiques_panne, calcul_statistiques_voies
from utils.msg_purger import purge_auto
from utils.email_reader import read_unseen_emails
from utils.vidage_file_attente import vider_file_attente
from apscheduler.executors.pool import ThreadPoolExecutor, ProcessPoolExecutor
from apscheduler.schedulers.background import BackgroundScheduler
from pytz import utc
import threading
from django.db import close_old_connections
import os, socket, time
from utils.traitement_messages import traitement_messages
from django.utils import timezone
from django.db.models import Prefetch
from glob import glob
from django.db.models import Q
import shutil

executors = {
    'default': ThreadPoolExecutor(10),
    'processpool': ProcessPoolExecutor(4)
}

job_defaults = {
    'coalesce': False,
    'max_instances': 1,
    'misfire_grace_time': 10
}

job_defaults_ping = {
    'coalesce': False,
    'max_instances': 100
}

scheduler = BackgroundScheduler(executors=executors, job_defaults=job_defaults, timezone=utc, daemon=False)

@scheduler.scheduled_job(trigger='cron', minute='0', hour='0')
def start_calcul_statistiques_horaire():
    close_old_connections()
    calcul_statistiques_horaire()

@scheduler.scheduled_job(trigger='cron', minute='0', hour='0')
def start_calcul_statistiques_messages():
    close_old_connections()
    calcul_statistiques_messages()

@scheduler.scheduled_job(trigger='cron', minute='0', hour='0')
def start_calcul_statistiques_panne():
    close_old_connections()
    calcul_statistiques_panne()

@scheduler.scheduled_job(trigger='cron', minute='0', hour='0')
def start_calcul_statistiques_voies():
    close_old_connections()
    calcul_statistiques_voies()

@scheduler.scheduled_job(trigger='cron', minute='*')
def start_vidage_file_attente():
    close_old_connections()
    vider_file_attente()

@scheduler.scheduled_job(trigger='cron', minute='0/10')
def start_unseen_emails_reader():
    close_old_connections()
    read_unseen_emails()

@scheduler.scheduled_job(trigger='cron', minute='0/1')
def start_telechargement_ftp():
    close_old_connections()
    server_telechargement_ftp()

@scheduler.scheduled_job(trigger='cron', minute='0/10')
def start_telechargement_http():
    close_old_connections()
    server_telechargement_http()

@scheduler.scheduled_job(trigger='cron', minute='0/1', next_run_time=timezone.now())
def start_telechargement_mf():
    close_old_connections()
    server_telechargement_mf()

@scheduler.scheduled_job(trigger='cron', minute = '0/1')
def launch_compilation():
    from compilation.compilation_all_messages import start_compilations
    close_old_connections()
    start_compilations()

@scheduler.scheduled_job(trigger='cron', minute = '0/1')
def start_message_attendu():
    close_old_connections()
    message_attendu_cron()

@scheduler.scheduled_job(trigger='cron', minute = '0/1')
def start_observation_attendue():
    close_old_connections()
    observation_attendue_cron()

@scheduler.scheduled_job(trigger='cron', minute='0/1')
def launch_purgeur():
    close_old_connections()
    purge_auto()

def contains_damm(filename):
    with open(os.path.join('/var/www/reception', filename), 'rb') as file:
        content = file.read()
        return b'DAMM' in content

def splitToFolders():
    while True:
        time.sleep(2)
        # retrieve all files that ends with ftp, it doesnt retrieve hidden files that starts with .
        files = glob('/var/www/reception/*_ftp')
        # retrieve all files that starts with . and concatenate the two arrays
        files = glob('/var/www/reception/.*_ftp') + files
        for file in files:
            # get the remote ip adress from the name of the file
            remote_ip = file.split('_')[-2]
            i = 0 
            folder_path = os.path.join('/var/www/traitement', remote_ip+'_'+str(i))
            if not os.path.exists(folder_path):
                os.makedirs(folder_path)
            else:
                filesInFolder = glob(folder_path+'/*_ftp')
                while len(filesInFolder) > 10:
                    i = i + 1
                    folder_path = os.path.join('/var/www/traitement', remote_ip+'_'+str(i))
                    if not os.path.exists(folder_path):
                        os.makedirs(folder_path)
                        filesInFolder = []
                    else:
                        filesInFolder = glob(folder_path+'/*_ftp')
            destination_path = os.path.join(folder_path, os.path.basename(file))
            shutil.move(file, destination_path)

def foldersFinder():
    alreadyStartedThreads = []
    while True:
        time.sleep(2)
        allFiles = glob('/var/www/traitement/*')
        directories_only = [d for d in allFiles if os.path.isdir(d)]
        for directory in directories_only:
            if directory not in alreadyStartedThreads:
                alreadyStartedThreads.append(directory)
                th = threading.Thread(target=folderThreadStarter, args=(directory,))
                th.start()

def folderThreadStarter(folder):
    while True:
        try:
            newFolderAnalyzer(folder)
            time.sleep(2)
        except:
            pass

def newFolderAnalyzer(folder):
    from circuit.models import Circuit
    from voie_ftp.models import VoieFTP
    # from circuit.serializers import CircuitSetSerializer
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer
    # from voie_email.models import VoieEmail
    from circuits_autorises.models import CircuitsAutorises
    from circuit.models import Circuit
    from ttaaii.models import TTAAii
    from document.models import Document
    from planification.models import Planification
    
    files = glob(folder+'/*_ftp')
    if len(files) != 0:
        circuits_autorises = CircuitsAutorises.objects.all().select_related("ttaaii").prefetch_related("circuits")
        documents_avec_ttaaii = Document.objects.exclude(ttaaii='')
        planifications = Planification.objects.all().select_related("ttaaii").prefetch_related(
            Prefetch("circuits", queryset=Circuit.objects.all()
            ),
        )
        list_ttaaii_correction_duplication = TTAAii.objects.all()
    for file in files:
        try:
            file_size = os.path.getsize(file)
            if file_size == 0:
                os.remove(file)
                continue
        except:
            continue
        try:
            try:
                remote_ip = file.split('_')[-2]
                os.rename(file, file.replace('_'+remote_ip+'_ftp', ''))
                file = file.replace('_'+remote_ip+'_ftp', '')
                ip_found = False
                hote_reconnu = False
            except:
                try:
                    os.remove(file)
                except:
                    continue
                continue
            try:
                voie_ftp = VoieFTP.objects.filter(Q(hote=remote_ip)|Q(hote_alternatif=remote_ip))\
                            .select_related("circuit").prefetch_related("circuit__copie_rx")
                voie_ftp = voie_ftp[0]
                ip_found = True
                hote_reconnu = True
            except Exception as e:
                pass
            if not ip_found:
                try:
                    dns_name = socket.gethostbyaddr(remote_ip)
                    voie_ftp = VoieFTP.objects.filter(Q(hote=dns_name[0])|Q(hote_alternatif=dns_name[0]))\
                                .select_related("circuit").prefetch_related("circuit__copie_rx")[0]
                    hote_reconnu = True
                except Exception as e:
                    print("Hote inconnu " + remote_ip, flush=True)
                    try:
                        os.remove(file)
                    except:
                        continue
            if hote_reconnu:
                circuit = voie_ftp.circuit
                circuit.date_derniere_reception = timezone.now()
                circuit.etat_reception = "actif"
                circuit.save(update_fields=["date_derniere_reception", "etat_reception"])
                data_historique_activite = {
                    "circuit": circuit.id,
                    "etat_transmission": circuit.etat_transmission,
                    "etat_reception": "actif"
                }
                historique_activite_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique_activite)
                if historique_activite_serializer.is_valid():
                    historique_activite_serializer.save()
                else:
                    print(historique_activite_serializer.errors, flush=True)
                extension = file.split("/")[-1].split(".")[-1]
                if extension == "tmp":
                    pass
                else:
                    with open(file, "rb") as input_file:
                        message_recu = input_file.read()
                    
                    traitement_messages(message_recu, circuit, file, True, circuits_autorises, list_ttaaii_correction_duplication, remote_ip, documents_avec_ttaaii)
                    try:
                        os.remove(file)
                    except:
                        pass
        except Exception as e:
            print(e)

def folderAnalyzer():
    from circuit.models import Circuit
    from voie_ftp.models import VoieFTP
    # from circuit.serializers import CircuitSetSerializer
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer
    # from voie_email.models import VoieEmail
    from circuits_autorises.models import CircuitsAutorises
    from circuit.models import Circuit
    from ttaaii.models import TTAAii
    from document.models import Document
    from planification.models import Planification
    
    files = glob('/var/www/reception/*_ftp')
    circuits_autorises = CircuitsAutorises.objects.all().select_related("ttaaii").prefetch_related("circuits")
    documents_avec_ttaaii = Document.objects.exclude(ttaaii='')
    planifications = Planification.objects.all().select_related("ttaaii").prefetch_related(
            Prefetch("circuits", queryset=Circuit.objects.all()
            ),
        )
    list_ttaaii_correction_duplication = TTAAii.objects.all()
    for file in files:
        try:
            file_size = os.path.getsize(file)
            if file_size == 0:
                os.remove(file)
                continue
        except:
            continue
        try:
            try:
                remote_ip = file.split('_')[-2]
                os.rename(file, file.replace('_'+remote_ip+'_ftp', ''))
                file = file.replace('_'+remote_ip+'_ftp', '')
                ip_found = False
                hote_reconnu = False
            except:
                try:
                    os.remove(file)
                except:
                    continue
                continue
            try:
                voie_ftp = VoieFTP.objects.filter(Q(hote=remote_ip)|Q(hote_alternatif=remote_ip))\
                            .select_related("circuit").prefetch_related("circuit__copie_rx")
                voie_ftp = voie_ftp[0]
                ip_found = True
                hote_reconnu = True
            except Exception as e:
                pass
            if not ip_found:
                try:
                    dns_name = socket.gethostbyaddr(remote_ip)
                    voie_ftp = VoieFTP.objects.filter(Q(hote=dns_name[0])|Q(hote_alternatif=dns_name[0]))\
                                .select_related("circuit").prefetch_related("circuit__copie_rx")[0]
                    hote_reconnu = True
                except Exception as e:
                    print("Hote inconnu " + remote_ip, flush=True)
                    try:
                        os.remove(file)
                    except:
                        continue
            if hote_reconnu:
                circuit = voie_ftp.circuit
                circuit.date_derniere_reception = timezone.now()
                circuit.etat_reception = "actif"
                circuit.save(update_fields=["date_derniere_reception", "etat_reception"])
                data_historique_activite = {
                    "circuit": circuit.id,
                    "etat_transmission": circuit.etat_transmission,
                    "etat_reception": "actif"
                }
                historique_activite_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique_activite)
                if historique_activite_serializer.is_valid():
                    historique_activite_serializer.save()
                else:
                    print(historique_activite_serializer.errors, flush=True)
                extension = file.split("/")[-1].split(".")[-1]
                if extension == "tmp":
                    pass
                else:
                    with open(file, "rb") as input_file:
                        message_recu = input_file.read()
                    ifbreak = traitement_messages(message_recu, circuit, file, True, circuits_autorises, 
                                                  list_ttaaii_correction_duplication, remote_ip, documents_avec_ttaaii)
                    if ifbreak:
                        break
                    try:
                        os.remove(file)
                    except:
                        pass
        except Exception as e:
            print(e)

def folderLoop():
    while True:
        try:
            folderAnalyzer()
        except:
            pass

class WatchdogAppConfig(AppConfig):
    name = 'watchdog_app'
    def ready(self):
        # inserer_stations()
        thread_ftp = threading.Thread(target=ftp_server)
        thread_ftp.start()
        thread_socket = threading.Thread(target=socket_server)
        thread_socket.start()
        #thread_loop = threading.Thread(target=folderLoop)
        #thread_loop.start()
        thread_loop1 = threading.Thread(target=splitToFolders)
        thread_loop1.start()
        #thread_loop2 = threading.Thread(target=foldersFinder)
        #thread_loop2.start()
        scheduler.start()
        pass

# def inserer_stations():
#     import pandas as pd
#     from datetime import datetime, timezone as tz
#     from station.serializers import StationSetSerializer
    
#     df = pd.read_csv("copie_de_station.csv", delimiter=";")
#     df["date_ouverture"] = pd.to_datetime(df['date_ouverture'], format='%Y-%m-%d').apply(lambda x: x.to_pydatetime().replace(tzinfo=tz.utc))
#     obj = df.to_dict(orient="records")
#     serializer = StationSetSerializer(data=obj, many=True)
#     if serializer.is_valid():
#         serializer.save()
#     else:
#         print(serializer.errors)
