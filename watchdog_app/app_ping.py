from django.db.models import Q
from django.apps import AppConfig
from utils.ping import ping
from utils.ping_ftp import start_ftp_ping
from utils.ping_socket import start_socket_ping
from apscheduler.executors.pool import ThreadPoolExecutor, ProcessPoolExecutor
from apscheduler.schedulers.background import BackgroundScheduler
from pytz import utc
import threading
from datetime import datetime

def my_listener(event):
    if event.exception:
        print('The job crashed :(')

executors = {
    'default': ProcessPoolExecutor(20),
}


job_defaults = {
    'coalesce': False,
    'max_instances': 1,
    'misfire_grace_time': 3600
}

job_defaults_ping = {
    'coalesce': False,
    'max_instances': 100
}

scheduler = BackgroundScheduler(executors=executors, job_defaults=job_defaults, timezone=utc, daemon=False)
scheduler__ping = BackgroundScheduler(executors=executors, job_defaults=job_defaults_ping, timezone=utc, daemon=False)

@scheduler__ping.scheduled_job(trigger='cron', minute='0/1',next_run_time=datetime.now())
def start_ping():
    ping()

@scheduler.scheduled_job(trigger='cron', minute='0/1',next_run_time=datetime.now())
def start_ping_socket():
    start_socket_ping()

@scheduler.scheduled_job(trigger='cron', minute='0/1',next_run_time=datetime.now())
def start_ftp_socket():
    start_ftp_ping()

class WatchdogAppConfig(AppConfig):
    name = 'watchdog_app'
    def ready(self):
        from circuit.models import Circuit
        Circuit.objects.filter(Q(type_voie="socket")|Q(type_voie="ftp")).exclude(Q(etat_transmission="deroute")|Q(etat_transmission="desactive")).update(etat_transmission="off")
        Circuit.objects.update(is_actif=False)
        scheduler.start()
        scheduler__ping.start()
        pass
