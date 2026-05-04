from django.apps import AppConfig
from utils.ftp_server import ftp_server
from utils.socket_server import socket_server
from utils.telechargement_ftp_server import server_telechargement_ftp
from utils.telechargement_http_server import server_telechargement_http
from utils.message_observation_attendus import message_attendu_cron, observation_attendue_cron
from utils.calcul_statistiques import calcul_statistiques_horaire, calcul_statistiques_messages,\
    calcul_statistiques_panne, calcul_statistiques_voies
from utils.ping import ping
from utils.msg_purger import purge_auto
from utils.email_reader import read_unseen_emails
from utils.vidage_file_attente import vider_file_attente
from apscheduler.executors.pool import ThreadPoolExecutor, ProcessPoolExecutor
from apscheduler.schedulers.background import BackgroundScheduler
from pytz import utc
import threading
from django.db import close_old_connections
import os, resource, socket, time
import subprocess
from utils.traitement_messages import traitement_messages
from django.utils import timezone
from django.db.models import Prefetch
from glob import glob
from django.db.models import Q
import shutil
import random

# executors = {
#     'default': ProcessPoolExecutor(64),
# }

# job_defaults = {
#     'coalesce': False,
#     'max_instances': 1,
#     'misfire_grace_time': 10
# }

# job_defaults_ping = {
#     'coalesce': False,
#     'max_instances': 100
# }

# scheduler = BackgroundScheduler(executors=executors, job_defaults=job_defaults, timezone=utc, daemon=False)

# @scheduler.scheduled_job(trigger='cron', minute='0', hour='0')
# def start_calcul_statistiques_horaire():
#     close_old_connections()
#     calcul_statistiques_horaire()

# @scheduler.scheduled_job(trigger='cron', minute='0', hour='0')
# def start_calcul_statistiques_messages():
#     close_old_connections()
#     calcul_statistiques_messages()

# @scheduler.scheduled_job(trigger='cron', minute='0', hour='0')
# def start_calcul_statistiques_panne():
#     close_old_connections()
#     calcul_statistiques_panne()

# @scheduler.scheduled_job(trigger='cron', minute='0', hour='0')
# def start_calcul_statistiques_voies():
#     close_old_connections()
#     calcul_statistiques_voies()

# @scheduler.scheduled_job(trigger='cron', minute='*')
# def start_vidage_file_attente():
#     close_old_connections()
#     vider_file_attente()

# @scheduler.scheduled_job(trigger='cron', minute='0/10')
# def start_unseen_emails_reader():
#     close_old_connections()
#     read_unseen_emails()

# @scheduler.scheduled_job(trigger='cron', minute='0/1')
# def start_telechargement_ftp():
#     close_old_connections()
#     server_telechargement_ftp()

# @scheduler.scheduled_job(trigger='cron', minute='0/10')
# def start_telechargement_http():
#     close_old_connections()
#     server_telechargement_http()

# @scheduler.scheduled_job(trigger='cron', minute = '0/1')
# def launch_compilation():
#     from compilation.compilation_all_messages import start_compilations
#     close_old_connections()
#     start_compilations()

# @scheduler.scheduled_job(trigger='cron', minute = '0/1')
# def start_message_attendu():
#     close_old_connections()
#     message_attendu_cron()

# @scheduler.scheduled_job(trigger='cron', minute = '0/1')
# def start_observation_attendue():
#     close_old_connections()
#     observation_attendue_cron()

# @scheduler.scheduled_job(trigger='cron', minute='0/1')
# def launch_purgeur():
#     close_old_connections()
#     purge_auto()


def contains_damm(filename):
    with open(os.path.join('/var/www/reception', filename), 'rb') as file:
        content = file.read()
        return b'DAMM' in content


def splitToFolders():
    while True:
        time.sleep(2)
        files = glob('/var/www/reception/*_ftp')
        for file in files:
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

def foldersFinderMESSIR():
    while True:
        time.sleep(2)
        allFiles = glob('/var/www/traitement/*192.168.0.205*')
        allFiles2 = glob('/var/www/traitement/*192.168.0.230*')
        allFiles3 = glob('/var/www/traitement/*192.168.0.203*')
        allFiles = allFiles + allFiles2 + allFiles3
        directories_only = [d for d in allFiles if os.path.isdir(d)]
        for directory in directories_only:
            newFolderAnalyzer(directory)

def foldersFinderDJEDDAH():
    while True:
        time.sleep(2)
        allFiles = glob('/var/www/traitement/*185.131.76.22*')
        directories_only = [d for d in allFiles if os.path.isdir(d)]
        for directory in directories_only:
            newFolderAnalyzer(directory)

def foldersFinderEGYPT():
    while True:
        time.sleep(2)
        allFiles = glob('/var/www/traitement/*212.103.189.102*')
        directories_only = [d for d in allFiles if os.path.isdir(d)]
        for directory in directories_only:
            newFolderAnalyzer(directory)

def foldersFinderTUNIS():
    while True:
        time.sleep(2)
        allFiles = glob('/var/www/traitement/*193.95.91.67*')
        directories_only = [d for d in allFiles if os.path.isdir(d)]
        for directory in directories_only:
            newFolderAnalyzer(directory)

def foldersFinderMETEOFRANCE():
    while True:
        time.sleep(2)
        allFiles = glob('/var/www/traitement/*137.129.9.62*')
        allFiles = glob('/var/www/traitement/*137.129.9.61*') + allFiles
        directories_only = [d for d in allFiles if os.path.isdir(d)]
        for directory in directories_only:
            newFolderAnalyzer(directory)

def foldersFinderSTATIONAUTO():
    while True:
        time.sleep(2)
        allFiles = glob('/var/www/traitement/*10.11.0.70*')
        allFiles = glob('/var/www/traitement/*10.16.40.111*') + allFiles
        allFiles = glob('/var/www/traitement/*10.105.40.9*') + allFiles
        directories_only = [d for d in allFiles if os.path.isdir(d)]
        for directory in directories_only:
            newFolderAnalyzer(directory)

def foldersFinderMESSIRVISION():
    while True:
        time.sleep(2)
        allFiles = glob('/var/www/traitement/*10.16.50*')
        directories_only = [d for d in allFiles if os.path.isdir(d)]
        for directory in directories_only:
            try:
                newFolderAnalyzer(directory)
            except:
                pass
                

def foldersFinderOTHERS():
    while True:
        time.sleep(2)
        allFiles = glob('/var/www/traitement/*')
        directories_only = [d for d in allFiles if os.path.isdir(d) and '192.168.0.205' not in os.path.basename(d) and '192.168.0.230' not in os.path.basename(d) and '192.168.0.203' not in os.path.basename(d) and '10.16.50' not in os.path.basename(d) and '137.129.9.62' not in os.path.basename(d) and '137.129.9.61' not in os.path.basename(d) and '185.131.76.22' not in os.path.basename(d) and '212.103.189.102' not in os.path.basename(d) and '193.95.91.67' not in os.path.basename(d) and '10.16.40.111' not in os.path.basename(d) and '10.11.0.70' not in os.path.basename(d) and '10.105.40.9' not in os.path.basename(d)]
        for directory in directories_only:
            try:
                newFolderAnalyzer(directory)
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
    files = glob(folder+'/.*_ftp') + files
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
                if voie_ftp.circuit.etat_reception != 'desactive':
                    ip_found = True
                    hote_reconnu = True
            except Exception as e:
                pass
            if not ip_found:
                try:
                    dns_name = socket.gethostbyaddr(remote_ip)
                    voie_ftp = VoieFTP.objects.filter(Q(hote=dns_name[0])|Q(hote_alternatif=dns_name[0]))\
                                .select_related("circuit").prefetch_related("circuit__copie_rx")[0]
                    voie_ftp = voie_ftp[0]
                    if voie_ftp.circuit.etat_reception != 'desactive':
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
        thread_loop = threading.Thread(target=foldersFinderMESSIR)
        thread_loop.start()
        thread_loop2 = threading.Thread(target=foldersFinderMESSIRVISION)
        thread_loop2.start()
        thread_loop3 = threading.Thread(target=foldersFinderOTHERS)
        thread_loop3.start()
        thread_loop4 = threading.Thread(target=foldersFinderDJEDDAH)
        thread_loop4.start()
        thread_loop5 = threading.Thread(target=foldersFinderMETEOFRANCE)
        thread_loop5.start()
        thread_loop6 = threading.Thread(target=foldersFinderEGYPT)
        thread_loop6.start()
        thread_loop7 = threading.Thread(target=foldersFinderTUNIS)
        thread_loop7.start()
        thread_loop8 = threading.Thread(target=foldersFinderSTATIONAUTO)
        thread_loop8.start()
        pass

