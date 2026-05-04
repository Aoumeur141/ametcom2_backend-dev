from django.db.models import Q
from django.db.models import Prefetch
from django.utils import timezone
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.servers import FTPServer
from ametcom2_backend.settings import FICHIER_RECPETION, PORT_SERVER_FTP, FTP_USER, FTP_PASSWORD, MASQUERADE_ADDRESS
from utils.traitement_messages import traitement_messages
import socket, os, threading, time
import logging
from pyftpdlib.log import config_logging
config_logging(level=logging.DEBUG)

class ftp_handler(FTPHandler):
    def on_connect(self):
        pass

    def on_disconnect(self):
        pass

    def on_login(self, username):
        pass

    def on_logout(self, username):
        pass

    def on_file_sent(self, file):
        pass

    def on_file_received(self, file):
        if ('.tmp' not in file and 'temp' not in file) or file.split('/')[-1].startswith('.'):
            os.rename(file, file+'_'+self.remote_ip+'_ftp')
                
    def on_incomplete_file_sent(self, file):
        pass

    def on_incomplete_file_received(self, file):
        os.remove(file)

    def on_file_rename(self, file):
        os.rename(file, file+'_'+self.remote_ip+'_ftp')

def ftp_server():
    authorizer = DummyAuthorizer()
    authorizer.add_user(FTP_USER, FTP_PASSWORD, FICHIER_RECPETION, perm="elradfmw")
    authorizer.add_user("ftp_damm_onm", "vf%rmWHF$G", FICHIER_RECPETION, perm="elradfmw")
    authorizer.add_user("ftp_lnmc", "vf%rmWHF", FICHIER_RECPETION, perm="elradfmw")
    handler = ftp_handler
    handler.authorizer = authorizer
    handler.banner = "Welcome to Ametcom"
    handler.permit_foreign_addresses = True
    #handler.permit_privileged_ports = True
    #handler.use_sendfile = False
    #handler.masquerade_address = '192.168.0.146'
    #handler.passive_ports = range(1024, 65535)
    address = ("0.0.0.0", PORT_SERVER_FTP)
    server = FTPServer(address, handler)
    server.serve_forever()
    
def ftp_server2():
    authorizer = DummyAuthorizer()
    authorizer.add_user("test", "test", FICHIER_RECPETION, perm="elradfmw")
    handler = ftp_handler
    handler.authorizer = authorizer
    handler.banner = "Welcome to Ametcom2"
    handler.masquerade_address = MASQUERADE_ADDRESS
    handler.passive_ports = range(40000, 50000)
    address = ("0.0.0.0", 5000)
    server = FTPServer(address, handler)
    server.serve_forever()
    
