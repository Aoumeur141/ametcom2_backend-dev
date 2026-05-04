from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from historique_ametprod.models import HistoriqueAmetProd
from historique_ametprod.serializers import HistoriqueAmetProdSerializer
from email.message import EmailMessage
from ametcom2_backend.settings import PORT_SERVER_SMTP, IP_SERVER_SMTP, ADRESSE_EMAIL, PASSWORD_EMAIL
from ftplib import FTP
from io import BytesIO
import smtplib, requests

#response type
INCORRECT_FORMAT="INCORRECT_FORMAT"
INCORRECT_INFO="INCORRECT_INFO"
CONNEXION_FAILED="CONNEXION_FAILED"
UNFOUND_FILE="UNFOUND_FILE"
PERMISSION_DENIED="PERMISSION_DENIED"
NOT_ENOUGH_PRIVILEGES_OR_FOLDER_NOT_FOUND="NOT_ENOUGH_PRIVILEGES_OR_FOLDER_NOT_FOUND"
SUCCESS_SEND="SUCCESS_SEND"
FAIL_SEND="FAIL_SEND"
PENDING="PENDING"


class HistoriqueAmetProdList(APIView):
    permission_classes = [AllowAny]
    def get(self, request, elmbypage=10, numpage=1):
        historique_ametprod = HistoriqueAmetProd.objects.filter()
        if elmbypage != -1 and numpage != -1:
            try:
                paginator = Paginator(historique_ametprod, elmbypage)
                page = paginator.page(numpage)
            except:
                return Response({"response": "aucun élément trouvé"}, status=status.HTTP_204_NO_CONTENT)
            historique_ametprod_serializer = HistoriqueAmetProdSerializer(page, many=True)
        else:
            historique_ametprod_serializer = HistoriqueAmetProdSerializer(historique_ametprod, many=True)
        return Response(historique_ametprod_serializer.data, status=status.HTTP_200_OK)
    
    def post(self, request, elmbypage=-1, numpage=-1):
        data = request.data
        if "type_connexion" in data and "info_connexion" in data:
            if data["type_connexion"] == "ftp":
                reponses = transmission_ftp(data["info_connexion"])
            elif data["type_connexion"] == "email":
                reponses = transmission_email(data["info_connexion"])
            else:
                return Response("Protocole de transmission non pris en charge", status=status.HTTP_400_BAD_REQUEST)
            historique_ametprod_data = []
            for reponse in reponses:
                if reponse["status"] == 200:
                    historique_ametprod_data.append({"historique": reponse["reponse"], "etat_transmission": "realisee"})
                else:
                    historique_ametprod_data.append({"historique": reponse["reponse"], "etat_transmission": "erreur"})
            historique_ametprod_serializer = HistoriqueAmetProdSerializer(data=historique_ametprod_data, many=True)
            if historique_ametprod_serializer.is_valid():
                historique_ametprod_serializer.save()
            return Response(reponses, status=status.HTTP_200_OK)
        return Response("Requête mal formée", status=status.HTTP_400_BAD_REQUEST)
    
def transmission_ftp(info_connexion):
    reponses = []
    if "hote" in info_connexion and "port" in info_connexion and "user" in info_connexion and "password" in info_connexion\
        and "client" in info_connexion and "dossier_depot" in info_connexion and "fichiers" in info_connexion and "secret_metadata" in info_connexion:
        ftp = FTP()
        if info_connexion["passive_mode"]:
            ftp.set_pasv(True)
        else:
            ftp.set_pasv(False)
        try:
            ftp.connect(info_connexion["hote"], info_connexion["port"], 3).split(" ")
        except:
            reponses.append({"reponse": "impossible de se connecter au client " + info_connexion["client"] +\
                                    "via le protocole FTP, hote:port " + info_connexion["hote"] + ":" + str(info_connexion["port"]), "status": 400, "type": CONNEXION_FAILED, "hist": info_connexion["secret_metadata"]})
            return reponses
        try:   
            if info_connexion["user"] !='anonymous':
                ftp.login(info_connexion["user"] , info_connexion["password"])
            else:
                ftp.login()
        except:
            reponses.append({"reponse": "impossible de se connecter au client " + info_connexion["client"] +\
                             "identifiant incorrect", "status": 400, "type": INCORRECT_INFO, "hist": info_connexion["secret_metadata"]})
            return reponses
        try:
            ftp.cwd(info_connexion["dossier_depot"])
        except:
            reponses.append({"reponse": "impossible de trouver le dossier de dépot ou manque de privilège (" + info_connexion["dossier_depot"] + ") du client "\
                                    + info_connexion["client"], "status": 400, "type": NOT_ENOUGH_PRIVILEGES_OR_FOLDER_NOT_FOUND, "hist": info_connexion["secret_metadata"]})
            return reponses
        succ_send=[]
        for fichier, hist in zip(info_connexion["fichiers"], info_connexion["secret_metadata"]):
            r = requests.get(fichier, stream=True)
            if r.status_code == 200:
                try:
                    ftp.storbinary('STOR ' + fichier.split("/")[-1], BytesIO(r.content, ))
                    succ_send.append(hist)
                except:
                    reponses.append({"reponse": "impossible de déposer le fichier (" + fichier.split("/")[-1] + ") du client "\
                                    + info_connexion["client"] +" (pas d'authorisation)", "status": 400, "hist": [hist], "type": PERMISSION_DENIED})
            else:
                reponses.append({"reponse": fichier.split("/")[-1] + " introuvable, protocole FTP, client " + info_connexion["client"],
                                    "status": 404,"hist": [hist], "type":UNFOUND_FILE})
        ftp.quit()
        reponses.append({"reponse":"envoi au client " + info_connexion["client"] +\
                    " via le protocole FTP terminée", "status": 200, "hist": succ_send, "type": SUCCESS_SEND})
        return reponses
    reponses.append({"reponse": "la tentative d'envoi au client " +\
                    info_connexion["client"] + " via le protocole FTP a échoué (requête mal formée)", "status": 400, "type": INCORRECT_FORMAT, "hist": info_connexion["secret_metadata"]})
    return reponses

def transmission_email(info_connexion):
    reponses = []
    if "emails" in info_connexion and "contenu" in info_connexion and "objet" in info_connexion\
        and "fichiers" in info_connexion and "client" in info_connexion and "secret_metadata" in info_connexion:
        destinataires = ", ".join(info_connexion["emails"])
        email = EmailMessage()
        # email.set_content(info_connexion["contenu"])
        email.add_alternative(info_connexion["contenu"], subtype='html')
        succ_send=[]
        for fichier, hist in zip(info_connexion["fichiers"], info_connexion["secret_metadata"]):
            r = requests.get(fichier, stream=True)
            if r.status_code == 200:
                email.add_attachment(r.content, maintype="application",subtype="octet-stream", filename=fichier.split("/")[-1])
                succ_send.append(hist)
            else:
                reponses.append({"reponse": fichier.split("/")[-1] + " introuvable, protocole EMAIL, client " + info_connexion["client"],
                                "status": 404, "hist": [hist], "type": UNFOUND_FILE})
        email['Subject'] = info_connexion["objet"]
        email['From'] = "ametprod@meteo.dz"
        email['Bcc'] = destinataires
        email.add_header("X-planDiff", f"{info_connexion['plandiff_idf']}")
        email.add_header("X-secretMetadata", f"{info_connexion['secret_metadata']}")
        try:
            server_smtp = smtplib.SMTP(IP_SERVER_SMTP, PORT_SERVER_SMTP)
            server_smtp.login("ametprod@meteo.dz", "Pr0.@met$")
            server_smtp.send_message(email)
            server_smtp.quit()
            reponses.append({"reponse":"envoi au client " + info_connexion["client"] +\
                    " via le protocole EMAIL est en cours", "status": 202, "hist": succ_send, "type": PENDING})
        except Exception as e:
            print(e)
            reponses.append({"reponse": "la tentative d'envoi au client " +\
                    info_connexion["client"] + " via le protocole EMAIL a échoué", "status": 400, "hist": succ_send, "type": FAIL_SEND})
        return reponses
    reponses.append({"reponse": "la tentative d'envoi au client " +\
                    info_connexion["client"] + " via le protocole EMAIL a échoué (requête mal formée)", "status": 400, "type": INCORRECT_FORMAT, "hist": info_connexion["secret_metadata"]})
    return reponses