from django.db.models import Prefetch, Q
from ametcom2_backend.settings import INDICATEUR_GTS, FICHIER_ARCHIVE
from utils.envoi_message import envoi_message
from datetime import datetime, timezone as tz
import os, re, uuid, threading, sys

def traitement_requete_reponse(message):
    #                     12    3    45    6    7    8
    regex_entete_rqm = r"^((BM)|(BI))((AA)|(BB)|(RQ)|(RR))01 "+ INDICATEUR_GTS + " [0-9]{6}"
    pattern_entete_rqm = re.compile(regex_entete_rqm)
    matcher =  pattern_entete_rqm.search(message["entete"])
    if matcher:
        if matcher.group(7):
            thread_traitement_message = threading.Thread(target=traitement_requete_rq, args=(message, matcher.group(1)))
        elif matcher.group(8):
            thread_traitement_message = threading.Thread(target=traitement_requete_rr, args=(message, matcher.group(1)))
        thread_traitement_message.start()
        return True
    return False

def traitement_requete_rr(message, type_message):
    regex_cente_origine = "^([A-Z]{4})$"
    pattern_centre_origine = re.compile(regex_cente_origine)
    regex_sqn = "SQN (([0-9]{3}-[0-9]{3})|([0-9]{3}(/[0-9]{3}){0,}))="
    pattern_sqn = re.compile(regex_sqn)
    regex_ahd = "AHD ([A-Z]{4}[0-9]{2} [A-Z]{4} [0-9/]{6}( [A-Z]{3})?)="
    pattern_ahd = re.compile(regex_ahd)
    matcher_entete_origine = None
    matcher_sqn = None
    matcher_ahd = None
    requete_ahd = []
    contenu = message["contenu"].decode("ISO-8859-1")
    for line in contenu.split("\n"):
        if matcher_entete_origine == None:
            matcher_entete_origine = pattern_centre_origine.match(line.strip())
        else:
            matcher_sqn = pattern_sqn.search(line.strip())
            matcher_ahd = pattern_ahd.search(line.strip())
            if matcher_sqn:
                reponse_requete_sqn(matcher_sqn.group(1), matcher_entete_origine.group(1), type_message)
                return
            elif matcher_ahd:
                requete_ahd.append(matcher_ahd.group(1))
    if 0 < len(requete_ahd) <= 8:
        reponse_requete_ahd(requete_ahd, matcher_entete_origine.group(1), type_message)

def traitement_requete_rq(message, type_message):
    from ttaaii.models import TTAAii

    ttaaii_confidentiels = TTAAii.objects.filter(confidentiel=True)
    regex_cente_origine = "^([A-Z]{4})$"
    pattern_centre_origine = re.compile(regex_cente_origine)
    #                  1        2 3        4               5             6                7        8                 9        10               11      12                13       14              15        16               17        18                19         20               21       22         23        24                25       26         27               28         29        30
    regex_rqm = "RQM/([A-Z]{2})(([A-Z]{4}(,[A-Z]{4}){0,})|([A-Z]{4}[1-3](,[A-Z]{4}){0,})|([0-9]{5}(,[0-9]{5}){0,})|([A-Z]{4}(,[A-Z]{2}){0,})|([0-9]{5}(,[A-Z]{2}){0,})|([A-Z]{4}(,[0-9]{4}){0,})|([0-9]{5}(,[0-9]{4}){0,})|(XX[0-9]{4}(,[A-Z]{4}){1,})|(XX[0-9]{4}(,[0-9]{5}){1,})|([A-Z]{2}([0-9]{2})?(,[A-Z]{2}([0-9]{2})?){0,})|([A-Z]{2}([0-9]{2})?(,[0-9]{4}){0,})|(XX[0-9]{4}(,[A-Z]{2}([0-9]{2})?){1,}))="
    pattern_rqm = re.compile(regex_rqm)
    date_creation = datetime.now().replace(second=0, microsecond=0, tzinfo=tz.utc)
    matcher_entete_origine = None
    cas = 0
    contenu = message["contenu"].decode("ISO-8859-1")
    for line in contenu.split("\n"):
        if matcher_entete_origine == None:
            matcher_entete_origine = pattern_centre_origine.search(line.strip())
            if matcher_entete_origine:
                entete_envoi = type_message.encode("ISO-8859-1") + b"DA01 " + matcher_entete_origine.group(1).encode("ISO-8859-1") + b" " + date_creation.strftime("%d%H%M").encode("ISO-8859-1")
                message_a_envoyer = entete_envoi + b"\n" + INDICATEUR_GTS.encode("ISO-8859-1") + b"\n"
        else:
            matcher_rqm = pattern_rqm.search(line.strip())
            if matcher_rqm:
                if matcher_rqm.group(3):
                    rqm = matcher_rqm.group(3).split(",")
                    cas = 1
                elif matcher_rqm.group(5):
                    continue
                    # plus de détails concernant le "1<=n<=3"
                    rqm = matcher_rqm.group(5).split(",")
                    cas = 2
                elif matcher_rqm.group(7):
                    rqm = matcher_rqm.group(7).split(",")
                    cas = 3
                elif matcher_rqm.group(9):
                    rqm = matcher_rqm.group(9).split(",")
                    cas = 4
                elif matcher_rqm.group(11):
                    rqm = matcher_rqm.group(11).split(",")
                    cas = 5
                elif matcher_rqm.group(13):
                    rqm = matcher_rqm.group(13).split(",")
                    cas = 6
                elif matcher_rqm.group(15):
                    rqm = matcher_rqm.group(15).split(",")
                    cas = 7
                elif matcher_rqm.group(17):
                    rqm = matcher_rqm.group(17).split(",")
                    cas = 8
                elif matcher_rqm.group(19):
                    rqm = matcher_rqm.group(19).split(",")
                    cas = 9
                elif matcher_rqm.group(21):
                    rqm = matcher_rqm.group(21).split(",")
                    cas = 10
                elif matcher_rqm.group(25):
                    rqm = matcher_rqm.group(25).split(",")
                    cas = 11
                elif matcher_rqm.group(28):
                    rqm = matcher_rqm.group(28).split(",")
                    cas = 12
                if cas > 0:
                    message_a_envoyer = reponse_requete_rqm(matcher_rqm.group(1), rqm, cas, message_a_envoyer, ttaaii_confidentiels)
                    cas = 0
    if matcher_entete_origine:
        envoi_reponse_requete(message_a_envoyer, entete_envoi, date_creation, type_message)
def reponse_requete_rqm(type_bulletin, rqms, cas, message_a_envoyer, ttaaii_confidentiels):
    from entete_message.models import EnteteMessage
    from station.models import Station

    if cas == 1:
        for rqm in rqms:
            entete_confidentiel = False
            try:
                entete_message = EnteteMessage.objects.filter(entete__regex="^" + type_bulletin + ".*" + rqm).prefetch_related(
                    Prefetch("contenumessage", to_attr="contenu")
                ).order_by("-date")[0]
                for ttaaii_confidentiel in ttaaii_confidentiels:
                    if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        entete_confidentiel = True
                        break
                if entete_confidentiel:
                    continue
                if entete_message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                            message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
                    except:
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        print("fichier introuvable (reponse requête RQM)", flush=True)
                else:
                    message_a_envoyer = message_a_envoyer + entete_message.contenu.contenu.encode("ISO-8859-1") + b"\n"
            except:
                print("reponse_requete_rqm : entete introuvable " + "^" + type_bulletin + ".*" + rqm, flush=True)
    elif cas == 2:
        # a vérifier (signification du n)
        pass
    elif cas == 3:
        stations = Station.objects.filter(code_omm__in=rqms)
        stations = [station.code_oaci for station in stations]
        for station in stations:
            entete_confidentiel = False
            try:
                entete_message = EnteteMessage.objects.filter(entete__regex="^" + type_bulletin + ".... " + station).prefetch_related(
                    Prefetch("contenumessage", to_attr="contenu")
                ).order_by("-date")[0]
                for ttaaii_confidentiel in ttaaii_confidentiels:
                    if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        entete_confidentiel = True
                        break
                if entete_confidentiel:
                    continue
                if entete_message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                            message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
                    except:
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        print("fichier introuvable (reponse requête RQM)", flush=True)
                else:
                    message_a_envoyer = message_a_envoyer + entete_message.contenu.contenu.encode("ISO-8859-1") + b"\n"
            except:
                print("reponse_requete_rqm : entete introuvable" + type_bulletin + ".... " + station, flush=True)
    elif cas == 4:
        cccc = rqms[0]
        rqms[0] = type_bulletin
        for rqm in rqms:
            entete_confidentiel = False
            try:
                entete_message = EnteteMessage.objects.filter(entete__regex="^" + rqm + ".... " + cccc).prefetch_related(
                    Prefetch("contenumessage", to_attr="contenu")
                ).order_by("-date")[0]
                for ttaaii_confidentiel in ttaaii_confidentiels:
                    if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        entete_confidentiel = True
                        break
                if entete_confidentiel:
                    continue
                if entete_message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                            message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
                    except:
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        print("fichier introuvable (reponse requête RQM)", flush=True)
                else:
                    message_a_envoyer = message_a_envoyer + entete_message.contenu.contenu.encode("ISO-8859-1") + b"\n"
            except:
                print("reponse_requete_rqm : entete introuvable" + rqm + ".... " + cccc, flush=True)
    elif cas == 5:
        try:
            station = Station.objects.get(code_omm=rqms[0])
            rqms[0] = type_bulletin
            for rqm in rqms:
                entete_confidentiel = False
                try:
                    entete_message = EnteteMessage.objects.filter(entete__regex="^" + rqm + ".... " + station.code_oaci).prefetch_related(
                        Prefetch("contenumessage", to_attr="contenu")
                    ).order_by("-date")[0]
                    for ttaaii_confidentiel in ttaaii_confidentiels:
                        if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                            message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                            entete_confidentiel = True
                            break
                    if entete_confidentiel:
                        continue
                    if entete_message.binaire:
                        try:
                            with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                                message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
                        except:
                            message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                            print("fichier introuvable (reponse requête RQM)", flush=True)
                    else:
                        message_a_envoyer = message_a_envoyer + entete_message.contenu.contenu.encode("ISO-8859-1") + b"\n"
                except:
                    print("reponse_requete_rqm : entete introuvable" + rqm + ".... " + station.code_oaci, flush=True)
        except:
            print("erreur requête RQM", flush=True)
    elif cas == 6:
        cccc = rqms.pop(0)
        for rqm in rqms:
            entete_confidentiel = False
            try:
                entete_message = EnteteMessage.objects.filter(entete__regex="^" + type_bulletin + cccc + " .." + rqm).prefetch_related(
                    Prefetch("contenumessage", to_attr="contenu")
                ).order_by("-date")[0]
                for ttaaii_confidentiel in ttaaii_confidentiels:
                    if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        entete_confidentiel = True
                        break
                if entete_confidentiel:
                    continue
                if entete_message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                            message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
                    except:
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        print("fichier introuvable (reponse requête RQM)", flush=True)
                else:
                    message_a_envoyer = message_a_envoyer + entete_message.contenu.contenu.encode("ISO-8859-1") + b"\n"
            except:
                print("reponse_requete_rqm : entete introuvable" + type_bulletin + cccc + " .." + rqm, flush=True)
    elif cas == 7:
        code_omm = rqms.pop(0)
        try:
            station = Station.objects.get(code_omm=code_omm)
            for rqm in rqms:
                entete_confidentiel = False
                try:
                    entete_message = EnteteMessage.objects.filter(entete__regex="^" + type_bulletin + station.code_oaci + " .." + rqm).prefetch_related(
                        Prefetch("contenumessage", to_attr="contenu")
                    ).order_by("-date")[0]
                    for ttaaii_confidentiel in ttaaii_confidentiels:
                        if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                            message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                            entete_confidentiel = True
                            break
                    if entete_confidentiel:
                        continue
                    if entete_message.binaire:
                        try:
                            with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                                message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
                        except:
                            message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                            print("fichier introuvable (reponse requête RQM)", flush=True)
                    else:
                        message_a_envoyer = message_a_envoyer + entete_message.contenu.contenu.encode("ISO-8859-1") + b"\n"
                except:
                    print("reponse_requete_rqm : entete introuvable" + type_bulletin + station.code_oaci + " .." + rqm, flush=True)
        except:
            print("Erreur requête RQM", flush=True)
    elif cas == 8:
        cccc_gggg = rqms.pop(0)
        for rqm in rqms:
            entete_confidentiel = False
            try:
                entete_message = EnteteMessage.objects.filter(entete__regex="^" + type_bulletin + cccc_gggg.replace("XX", rqm + " ..")).prefetch_related(
                    Prefetch("contenumessage", to_attr="contenu")
                ).order_by("-date")[0]
                for ttaaii_confidentiel in ttaaii_confidentiels:
                    if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        entete_confidentiel = True
                        break
                if entete_confidentiel:
                    continue
                if entete_message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                            message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
                    except:
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        print("fichier introuvable (reponse requête RQM)", flush=True)
                else:
                    message_a_envoyer = message_a_envoyer + entete_message.contenu.contenu.encode("ISO-8859-1") + b"\n"
            except:
                print("reponse_requete_rqm : entete introuvable" + type_bulletin + cccc_gggg.replace("XX", rqm + " .."), flush=True)
    elif cas == 9:
        cccc_gggg = rqms.pop(0)
        stations = Station.objects.filter(code_omm__in=rqms)
        stations = [station.code_oaci for station in stations]
        for station in stations:
            entete_confidentiel = False
            try:
                entete_message = EnteteMessage.objects.filter(entete__regex="^" + type_bulletin + cccc_gggg.replace("XX", station + " ..")).prefetch_related(
                    Prefetch("contenumessage", to_attr="contenu")
                ).order_by("-date")[0]
                for ttaaii_confidentiel in ttaaii_confidentiels:
                    if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        entete_confidentiel = True
                        break
                if entete_confidentiel:
                    continue
                if entete_message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                            message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
                    except:
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        print("fichier introuvable (reponse requête RQM)", flush=True)
                else:
                    message_a_envoyer = message_a_envoyer + entete_message.contenu.encode("ISO-8859-1") + b"\n"
            except:
                print("reponse_requete_rqm : entete introuvable" + type_bulletin + cccc_gggg.replace("XX", station + " .."), flush=True)
    elif cas == 10:
        for rqm in rqms:
            entete_confidentiel = False
            try:
                entete_message = EnteteMessage.objects.filter(entete__regex="^" + type_bulletin + rqm).prefetch_related(
                    Prefetch("contenumessage", to_attr="contenu")
                ).order_by("-date")[0]
                for ttaaii_confidentiel in ttaaii_confidentiels:
                    if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        entete_confidentiel = True
                        break
                if entete_confidentiel:
                    continue
                if entete_message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                            message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
                    except:
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        print("fichier introuvable (reponse requête RQM)", flush=True)
                else:
                    message_a_envoyer = message_a_envoyer + entete_message.contenu.contenu.encode("ISO-8859-1") + b"\n"
            except:
                print("reponse_requete_rqm : entete introuvable" + type_bulletin + rqm, flush=True)
    elif cas == 11:
        aaii = rqms.pop(0)
        for rqm in rqms:
            entete_confidentiel = False
            try:
                entete_message = EnteteMessage.objects.filter(entete__regex="^" + type_bulletin + aaii + ".*" + rqm).prefetch_related(
                    Prefetch("contenumessage", to_attr="contenu")
                ).order_by("-date")[0]
                for ttaaii_confidentiel in ttaaii_confidentiels:
                    if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        entete_confidentiel = True
                        break
                if entete_confidentiel:
                    continue
                if entete_message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                            message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
                    except:
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        print("fichier introuvable (reponse requête RQM)", flush=True)
                else:
                    message_a_envoyer = message_a_envoyer + entete_message.contenu.contenu.encode("ISO-8859-1") + b"\n"
            except:
                print("reponse_requete_rqm : entete introuvable" + type_bulletin + aaii + ".*" + rqm, flush=True)
    elif cas == 12:
        gggg = rqms.pop(0)
        for rqm in rqms:
            entete_confidentiel = False
            try:
                entete_message = EnteteMessage.objects.filter(entete__regex="^" + type_bulletin + gggg.replace("XX", rqm + ".*")).prefetch_related(
                    Prefetch("contenumessage", to_attr="contenu")
                ).order_by("-date")[0]
                for ttaaii_confidentiel in ttaaii_confidentiels:
                    if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        entete_confidentiel = True
                        break
                if entete_confidentiel:
                    continue
                if entete_message.binaire:
                    try:
                        with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                            message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
                    except:
                        message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") +b"=\n"
                        print("fichier introuvable (reponse requête RQM)", flush=True)
                else:
                    message_a_envoyer = message_a_envoyer + entete_message.contenu.contenu.encode("ISO-8859-1") + b"\n"
            except:
                print("reponse_requete_rqm : entete introuvable" + type_bulletin + gggg.replace("XX", rqm + ".*"), flush=True)
    return message_a_envoyer
    
def reponse_requete_sqn(sqn, centre_origine, type_message):
    from transmission_message.models import TransmissionMessage

    regex_sqn_interval = "(([0-9]{3}-[0-9]{3})|([0-9]{3}(/[0-9]{3}){0,}))"
    matcher_sqn_interval = re.search(regex_sqn_interval, sqn)
    if matcher_sqn_interval:
        if matcher_sqn_interval.group(2):
            sqns_intervale = matcher_sqn_interval.group(1).split("-")
            sqns_intervale[0] = int(sqns_intervale[0])
            sqns_intervale[1] = int(sqns_intervale[1])
            sqns = []
            for csn in range(sqns_intervale[0], sqns_intervale[1] + 1):
                sqns.append(str(csn).zfill(3))
        elif matcher_sqn_interval.group(3):
            sqns = matcher_sqn_interval.group(3).split("/")
        else:
            return False
    transmission_messages = TransmissionMessage.objects.filter(
        circuit__indicateur_gts = centre_origine,
        etat_transmission="transmis",
        csn__regex= "^("+ "|".join(sqns) +")$"
    ).order_by("csn","-date_transmission").distinct("csn").select_related("message").prefetch_related(
        Prefetch("message__contenumessage", to_attr="contenu")
    )
    date_creation = datetime.now().replace(second=0, microsecond=0, tzinfo=tz.utc)
    entete_envoi = type_message.encode("ISO-8859-1") + b"DA01 " +  centre_origine.encode("ISO-8859-1") + b" " + date_creation.strftime("%d%H%M").encode("ISO-8859-1")
    message_a_envoyer = entete_envoi + b"\n" + INDICATEUR_GTS.encode("ISO-8859-1") + b"\n"
    for transmission_message in transmission_messages:
        if transmission_message.message.binaire:
            try:
                with open(FICHIER_ARCHIVE + transmission_message.message.chemin_fichier, "rb") as input_file:
                    message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
            except:
                print("fichier introuvable (reponse requête RQM)", flush=True)
        else:
            message_a_envoyer = message_a_envoyer + transmission_message.message.contenu.contenu.encode("ISO-8859-1") + b"\n"
    envoi_reponse_requete(message_a_envoyer, entete_envoi, date_creation, type_message)

def reponse_requete_ahd(ahd, centre_origine, type_message):
    from ttaaii.models import TTAAii
    from entete_message.models import EnteteMessage

    ttaaii_confidentiels = TTAAii.objects.filter(confidentiel=True)
    entete_messages = EnteteMessage.objects.filter(entete__regex= "^("+ "|".join(ahd).replace("/",".") +")$", date__isnull=False).order_by("entete", "-date").distinct("entete").prefetch_related(
        Prefetch("contenumessage", to_attr="contenu")
    )
    date_creation = datetime.now().replace(second=0, microsecond=0, tzinfo=tz.utc)
    entete_envoi = type_message.encode("ISO-8859-1") + b"DA01 " +  centre_origine.encode("ISO-8859-1") + b" " + date_creation.strftime("%d%H%M").encode("ISO-8859-1")
    message_a_envoyer = entete_envoi + b"\n" + INDICATEUR_GTS.encode("ISO-8859-1") + b"\n"
    message_confidentiel = False
    entetes_trouves = []
    for entete_message in entete_messages:
        entetes_trouves.append(entete_message.entete)
        for ttaaii_confidentiel in ttaaii_confidentiels:
            if re.search(ttaaii_confidentiel.expression, entete_message.entete):
                message_a_envoyer = message_a_envoyer + b"ERR " + entete_message.entete.encode("ISO-8859-1") + b"=\n"
                message_confidentiel = True
        if message_confidentiel:
            message_confidentiel = False
            continue
        if entete_message.binaire:
            try:
                with open(FICHIER_ARCHIVE + entete_message.chemin_fichier, "rb") as input_file:
                    message_a_envoyer = message_a_envoyer + input_file.read() + b"\n"
            except:
                print("fichier introuvable (reponse requête RQM)", flush=True)
        else:
            message_a_envoyer = message_a_envoyer + entete_message.contenu.contenu.encode("ISO-8859-1") + b"\n"
    for entete_ahd in ahd:
        trouve = False
        for entete_trouve in entetes_trouves:
            if re.search(entete_ahd, entete_trouve):
                trouve = True
                break
        if trouve:
            trouve = False
        else:
            message_a_envoyer = message_a_envoyer + b"NIL " + entete_ahd.encode("ISO-8859-1") + b"=\n"
    envoi_reponse_requete(message_a_envoyer, entete_envoi, date_creation, type_message)

def envoi_reponse_requete(message_a_envoyer, entete_envoi, date_creation, type_message):
    from entete_message.models import EnteteMessage
    from entete_message.serializers import EnteteMessageSetSerializer
    from circuit.models import Circuit
    csn = "001"
    try:
        entete_message = EnteteMessage.objects.filter(creation_ametcom=True).order_by("-created_at")
        csn = str((int(entete_message.csn) + 1) % 999)
    except:
        pass
    data_entete = {
        "binaire": type_message == "BI",
        "entete": entete_envoi.decode("ISO-8859-1"),
        "circuit": None,
        "date": date_creation,
        "csn": csn,
        "valide": True,
        "duplique": False, # Ajouter le contrôle de duplication TODO
        "creation_ametcom": True,
        "rqm": True
    }
    if data_entete['binaire']:
        repertoire = datetime.now().strftime("%Y_%m_%d")+"/"
        if not os.path.exists(FICHIER_ARCHIVE):
            os.mkdir(FICHIER_ARCHIVE)
        if not os.path.exists(FICHIER_ARCHIVE + repertoire):
            os.mkdir(FICHIER_ARCHIVE + repertoire)
        nom_fichier = repertoire + data_entete["entete"].replace(" ", "_") + "_" + str(uuid.uuid4())
        data_entete["chemin_fichier"] = nom_fichier
        entete_message_serializer = EnteteMessageSetSerializer(data=data_entete)
        with open(FICHIER_ARCHIVE + nom_fichier, "wb") as output_file:
            output_file.write(message_a_envoyer)
    else:
        data_entete["contenu"] = message_a_envoyer.decode("ISO-8859-1")
    entete_message_serializer = EnteteMessageSetSerializer(data=data_entete)
    if entete_message_serializer.is_valid():
        entete_message_serializer.save()
        data_entete["id"] = entete_message_serializer.data["id"]
        circuits = Circuit.objects.filter(
            Q(type_circuit="gts") | 
            Q(type_circuit="mixed")
        ).exclude(
            Q(mode_voie="reception") |
            Q(type_voie="telechargement_http")|
            Q(type_voie="telechargement_ftp")|
            Q(type_voie="collecte")
        ).prefetch_related(
            "routage",
            "copie_tx",
            "circuit_deroutement",
        )
        routage_message(data_entete, circuits)

def routage_message(message, circuits, to_copie=False):
    for circuit in circuits:
        for ttaaii in circuit.routage.all():
            expression = ttaaii.expression.replace("/",".")
            if re.search("^"+expression+"$", message['entete']):
                message["priorite"] = ttaaii.priorite
                envoi_message(message, circuit, to_copie)
                break
