from ametcom2_backend.settings import FICHIER_ARCHIVE
import re

def controle_duplication2(message, liste_ttaaii):
    from entete_message.models import EnteteMessage

    for entete in liste_ttaaii:
        if re.search((entete.ttaaii + " " + entete.cccc).replace("/","."), message['entete']):
            try:
                entete_message = EnteteMessage.objects.filter(date=message["date"], entete=message["entete"], valide=True).order_by("created_at")[0]
            except:
                return False
            if entete.controle_duplication == "entete":
                return entete_message.entete == message["entete"]
            
            elif entete.controle_duplication == "entete_et_texte":
                if entete_message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "r") as input_file:
                            entete_message.contenu = input_file.read()
                    except:
                        return False
                return message["contenu"].decode("ISO-8859-1").strip() == entete_message.contenu.strip() and entete_message.entete == message["entete"]
            else:
                return False
    return False



def controle_duplication(message, liste_ttaaii):
    from entete_message.models import EnteteMessage
    entete_messages = EnteteMessage.objects.filter(date=message["date"], entete__startswith=message["entete"][:18], valide=True).order_by("created_at")
    if len(entete_messages) == 0:
        return False
    entete_messages_array = [entete_message.entete for entete_message in entete_messages]

    for entete in liste_ttaaii:
        if re.search((entete.ttaaii + " " + entete.cccc).replace("/","."), message['entete']):
            
            if entete.controle_duplication == "entete":
                if message['entete'] in entete_messages_array:
                    return True
                checkRR_CC = re.search("[A-Z]{4}[0-9]{2} [A-Z]{4} [0-9]{6}( (RR|CC)[A-Z])?", message["entete"])
                if checkRR_CC.group(2) and checkRR_CC.group(2) == 'RR':
                    return True
                    
            elif entete.controle_duplication == "entete_et_texte":
                checkRR_CC = re.search("[A-Z]{4}[0-9]{2} [A-Z]{4} [0-9]{6}( (RR|CC)[A-Z])?", message["entete"])
                for entete_message in entete_messages:
                    if message['entete'] == entete_message.entete:
                        if entete_message.binaire:
                            try:
                                with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "r") as input_file:
                                    entete_message.contenu = input_file.read()
                            except:
                                continue
                        if message["contenu"].decode("ISO-8859-1").strip() == entete_message.contenu.strip():
                            return True
    return False