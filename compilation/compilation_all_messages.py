from ametcom2_backend.settings import FICHIER_ARCHIVE
from django.utils import timezone as tz
from django.db.models import Prefetch
from datetime import datetime, timedelta, timezone
from croniter import croniter
from compilation.models import Compilation
from entete_message.models import EnteteMessage
from observation.models import Observation
from entete_message.serializers import EnteteMessageSetSerializer
from message_service.serializers import MessageServiceSerializer
from utils.ttaaii_type import get_type_donnee
from utils.envoi_message import transmission_compilation
from utils.conversion_message import convert_message_tac
from synop_codes.decoder_fun import *
from synop_codes.converter_fun import *
from metar_codes.decoder_fun import *
from metar_codes.converter_fun import *
from sigmet_codes.decode_fun import *
from sigmet_codes.convert_fun import *
from climat_codes.CLIMAT_decoder import *
from climat_codes.CLIMAT_converter import *
from taf_codes.decode_fun import decode_taf_bulletin
from taf_codes.convert_fun import convertCompilationTAF
from taf_codes.TAF_converter import *
from temp.compilation_bufr import compilation_temp_bufr
import os, uuid, re, time, concurrent.futures as cf, threading
from django.db.models import Prefetch
from django.db.models import Q

SP = " "
CR = "\r"
LF = "\n"
SOH = "\x01"
ETX = "\x03"


def envoi_new_message(messageExpressionDict, matching_rows, ttaaii_non_routes, compiled_regexes, circuit_origin = None, verify=True):
    from transmission_message.models import TransmissionMessage

    sent = set()
    trans_messages = []
    for matching_row in matching_rows:
        try:
            for message in messageExpressionDict[matching_row.expression2]:
                if verify and (message["valide"] == False or message["duplique"] == True):
                    continue
                for circuit in matching_row.circuits:
                    key = f'{circuit.id}_{message["id"]}'
                    if key in sent:
                        continue
                    ttaaii_non_route = ttaaii_non_routes[circuit.id]
                    message["priorite"] = matching_row.priorite
                    ttaaii_a_router = True
                    if len(ttaaii_non_route) != 0:                        
                        for non_route in ttaaii_non_route:
                            if compiled_regexes[matching_row.expression2].search(non_route.expression.replace('/', '.')):
                                ttaaii_a_router = False
                                break
                    if ttaaii_a_router and (circuit_origin == None or circuit_origin != circuit.id):
                        sent.add(key)
                        trans_messages.append(TransmissionMessage(message_id= message["id"],
                                                circuit_id= circuit.id,
                                                priorite= message["priorite"],
                                                csn= "-001",
                                                etat_transmission= "en_file_attente",
                                                date_file_attente= tz.now()
                                                ))
        except Exception as e:
            print(e)
            pass
    if len(trans_messages) != 0:
        TransmissionMessage.objects.bulk_create(trans_messages)

def transmission_compilation_new(message, list_ttaaii_all) :
    from circuit.models import Circuit
    from ttaaii.models import TTAAii

    compiled_regexes = {}
    matching_rows = []
    ttaaii_non_routes = {}
    or_condition = Q()
    or_condition2 = Q()
    messageExpressionDict = {}
    try:
        for ttaaii in list_ttaaii_all:
            if ttaaii.expression2 not in compiled_regexes:
                compiled_regexes[ttaaii.expression2] = re.compile(ttaaii.expression2)
            if compiled_regexes[ttaaii.expression2].search(message['entete']):
                or_condition |= Q(expression2=ttaaii.expression2)
                or_condition2 |= Q(routage__expression2=ttaaii.expression2)
                if ttaaii.expression2 in messageExpressionDict:
                    messageExpressionDict[ttaaii.expression2].append(message)
                else:
                    messageExpressionDict[ttaaii.expression2] = [message]
        if or_condition != Q():
            matching_rows = TTAAii.objects.filter(or_condition).prefetch_related(Prefetch("circuit_set", to_attr="circuits"))
            matching_circuits = Circuit.objects.filter(or_condition2).prefetch_related(Prefetch("routage", queryset=TTAAii.objects.filter(or_condition)))
            for cir in matching_circuits:
                ttaaii_non_routes[cir.id] = [item for item in matching_rows if item not in cir.routage.all()]
            envoi_new_message(messageExpressionDict, matching_rows, ttaaii_non_routes, compiled_regexes, None, False)
    except Exception as e:
        print('huge problem in compilation..')
        print(e)

def check_if_nil (message_list) :
    # Vérifie que tous les messages à compiler ne sont pas absent sinon crée un bulletin nil
    all_nil = True
    for station in message_list :
        if "NIL" not in message_list[station] :
            all_nil = False
            break
    return all_nil

def format_tac(message_type, tac):
    # Formater le bulletin résultant
    tac = " ".join(tac.split())
    if message_type == 'TAF':
        tac = tac.replace(' BECMG ', CR + CR + LF + 'BECMG ')
        tac = tac.replace(' FM ', CR + CR + LF + 'FM ')
        tac = tac.replace(' TEMPO ', CR + CR + LF + 'TEMPO ')

    elif message_type == 'CLIMAT':
        tac = tac.replace(' 222', CR + CR + LF + '     222')
        tac = tac.replace(' 333 ', CR + CR + LF + '    333 ')
        tac = tac.replace(' 444 ', CR + CR + LF + '    444 ')
        tac = tac.replace(' 555 ', CR + CR + LF + '    555 ')
    
    elif message_type == 'SYNOP':
        tac = tac.replace(' 222', CR + CR + LF + '     222')
        tac = tac.replace(' 333 ', CR + CR + LF + '    333 ')
        tac = tac.replace(' 444 ', CR + CR + LF + '    444 ')
        tac = tac.replace(' 555 ', CR + CR + LF + '    555 ')

    new_tac = ""
    for line in tac.splitlines():
        if len(line) > 68 :
            k = 0
            while k< len(line):
                if k + 68 > len(line) :
                    max = len(line)
                else :
                    max = k + 68
                try : 
                    whitespace_index = line.rindex(" ", k, max)
                except :
                    whitespace_index = max
                new_tac += line[k:whitespace_index] + CR + CR + LF
                k = whitespace_index+1
        elif len(line) == 0 :
            pass
        else :
            new_tac += line +CR + CR + LF
    return new_tac

def start_compilations() :
    # Lancement du processus de compilation des observations/prévisions
    now = tz.now()
    compilations = Compilation.objects.filter(next_iter__lte=now).select_related('groupe_station', "ttaaii").prefetch_related(Prefetch('groupe_station__stations'))
    with cf.ThreadPoolExecutor(max_workers=24) as executor:
        executor.map(compilation_thread, compilations)

def compilation_thread(*args):
    from ttaaii.models import TTAAii
    from alarme_message_attendu.models import AlarmeMessageAttendu
    ii_station_header_allowed = ["99", "88", "77", "20"]    ###TO DEFINE
    csn_max = int("9".zfill(3).replace("0","9")) + 1 
    now = tz.now()
    compilation = args[0]
    list_ttaaii_all = TTAAii.objects.all()
    while (compilation.next_iter + timedelta(minutes=compilation.delai_compilation)) <= now:
        if not (compilation.ttaaii.ttaaii.startswith('SN') and compilation.next_iter.hour in [0, 3, 6, 9, 12, 15, 18, 21]):
            try:
                ii_station_header_allowed = define_list_ii_station_header_allowed(compilation.ttaaii.ttaaii)
                header_compilation, bulletin_content, chemin_fichier = create_first_compilation(compilation, ii_station_header_allowed, now)
                try:
                    last_message_ametcom = EnteteMessage.objects.filter(creation_ametcom = True).order_by("-csn")[0]
                    csn_last = (int(last_message_ametcom.csn) + 1 )  % csn_max
                except:
                    csn_last = 0
                if bulletin_content != None or chemin_fichier != None :
                    if bulletin_content :
                        message = {
                            "binaire" : False,
                            "entete" : header_compilation ,
                            "date" : compilation.next_iter,
                            "valide" : True,
                            "creation_ametcom" : True ,
                            "csn" : format(csn_last , '03d') ,
                            "taille" : len(bulletin_content),
                            "type_message": get_type_donnee(header_compilation[0:2]),
                            "contenu": bulletin_content,
                        }
                    else:
                        message = {
                            "chemin_fichier" : chemin_fichier ,
                            "binaire" : True,
                            "entete" : header_compilation ,
                            "date" : compilation.next_iter,
                            "valide" : True,
                            "creation_ametcom" : True ,
                            "csn" : format(csn_last , '03d'),
                            "taille" : 0,
                            "type_message" : get_type_donnee(header_compilation[0:2])
                        }
                    enteteMessage_serializer = EnteteMessageSetSerializer(data = message)    
                    if enteteMessage_serializer.is_valid() :
                        enteteMessage_serializer.save()
                        message["id"] = enteteMessage_serializer.data["id"]
                        try:
                            convert_message_tac(message)
                        except:
                            pass
                    if compilation.ttaaii.message_service :
                        message_service_serializer = MessageServiceSerializer(data={"message": message["id"]})
                        if message_service_serializer.is_valid():
                            message_service_serializer.save()
                        else:
                            print(message_service_serializer.errors, flush=True)

                    AlarmeMessageAttendu.objects.filter(date=message["date"],ttaaii=message["entete"]).update(recu=True)
                    thread_transmission_compilation = threading.Thread(target=transmission_compilation_new, args=(message,list_ttaaii_all,))
                    thread_transmission_compilation.start()
            except Exception as e:
                print(e)
                print("Erreur de génération de la compilation ", compilation.nom , "!")
        compilation.next_iter = croniter(compilation.expression_cron, compilation.next_iter + timedelta(minutes=compilation.delai_compilation)).get_next(datetime) 
        compilation.save(update_fields=["next_iter"])

def define_list_ii_station_header_allowed(ttaaii) :
    # Récupère les messages avec les entêtes appropriés pour chaque compilation
    if ttaaii[:2] == 'SI' or ttaaii[:2] == 'SM' or ttaaii[:2] == 'SN' :
        return ["99", "77", "11"]
    elif ttaaii[:2] == 'SA' or ttaaii[:2] == 'SP' :
        return ["99", "88", "77", "31", "11"] 
    elif ttaaii[:2] == 'WS' :
        return [ "31"] 
    if ttaaii[:2] == 'FT' or ttaaii[:2] == 'FC' :
        return ["99"]
    elif ttaaii[:2] == 'US' or  ttaaii[:2] == 'UK' or ttaaii[:2] == 'UL' or  ttaaii[:2] == 'UE':
        return ["99"]
    elif ttaaii[:2] == 'CS':
        return ["99"]
    elif ttaaii[:2] == 'CX':
        return ["99"]
    elif ttaaii[:4] == 'LFTN' or ttaaii[:4] == 'LFCN':
        return ["99"]
    elif ttaaii[:4] == 'IUSN' or ttaaii[:4] == 'IUKN' or ttaaii[:4] == 'IULN' or ttaaii[:4] == 'IUEN':
        return ["99"]
    elif ttaaii[:4] == 'ISCN' :
        return ["99"]
    elif ttaaii[:4] == 'ISMN' or ttaaii[:4] == 'ISIN' or ttaaii[:4] == 'ISNN' :
        return ["99"]
    elif ttaaii[:2] == 'LA' or ttaaii[:2] == 'LP' :
        return ["99", "88", "77"] 
    elif ttaaii[:2] == 'LS' :
        return [ "20"] 
    else :
        return ["99"]

def create_bulletin(ttaaii, cccc, YYGGgg, now, autoriser_null, list_messages, pretraitement="Aucun", BBB=None):
    # Créer le bulletin de la compilation
    sorted_list = sorted(list_messages.items())
    list_messages = {}
    for key, value in sorted_list:
        list_messages[key] = value
    header_compilation = ttaaii + SP + cccc + SP + YYGGgg
    if BBB :
        header_compilation+= SP + BBB
    bulletin_content = header_compilation + CR + CR + LF
    chemin_fichier = None
    if ttaaii[:2] == 'LS':
        bulletin_content = None
        all_msgs_str = ""
        for key in list_messages :
            all_msgs_str += list_messages[key] + "\n"
        if all_msgs_str != "" :
            arr_decoded_sigmet_json = decodeCompilation( all_msgs_str) 
            directory = FICHIER_ARCHIVE + now.strftime("%Y_%m_%d") + "/"
            if not os.path.exists(directory):
                os.makedirs(directory)
            file_name = convert_sigmet_compilation(arr_decoded_sigmet_json, directory, header_compilation)
            chemin_fichier = now.strftime("%Y_%m_%d") + "/" + file_name #+ ".xml"
    elif ttaaii[:2] == 'LA' or ttaaii[:2] == 'LP':
        if check_if_nil(list_messages) and autoriser_null :
            bulletin_content = None
        else :
            bulletin_content = None
            all_msgs_str = ""
            for key in list_messages :
                all_msgs_str += list_messages[key] + "\n"
            arr_decoded_metar_json = get_decoded_metar_bulletin_json(header_compilation, all_msgs_str) 
            directory = FICHIER_ARCHIVE + now.strftime("%Y_%m_%d") + "/"
            if not os.path.exists(directory):
                os.makedirs(directory)
            fn = convertCompilation(arr_decoded_metar_json, directory, header_compilation)
            chemin_fichier = now.strftime("%Y_%m_%d") + "/" + fn #+ ".xml"
    elif ttaaii[:4] == 'ISMN' or ttaaii[:4] == 'ISIN' or ttaaii[:4] == 'ISNN':
        if check_if_nil(list_messages) and autoriser_null :
            bulletin_content = None
        else :
            bulletin_content = None
            all_msgs_str = ""
            for key in list_messages :
                all_msgs_str += list_messages[key] + "\n"
            arr_decoded_synop_json = get_decoded_synop_bulletin_json(all_msgs_str)
            if arr_decoded_synop_json :
                typicalDate = {
                    "typicalYear" : now.year ,
                    "typicalMonth" : now.month,
                    "typicalDay" : int(YYGGgg[0:2]) ,
                    "typicalHour" : int(YYGGgg[2:4]) ,
                    "typicalMinute" : int(YYGGgg[4:]) ,
                    "typicalSecond" : 0
                }
                file_name = "_".join(header_compilation.split()) + "_" + str(uuid.uuid4())
                directory = FICHIER_ARCHIVE + now.strftime("%Y_%m_%d") + "/"
                if not os.path.exists(directory):
                    os.makedirs(directory)
                if from_decodedSynop_to_BUFR(arr_decoded_synop_json,typicalDate, file_name, directory, header_compilation) :
                    chemin_fichier = now.strftime("%Y_%m_%d") + "/" + file_name #+ ".bufr"
    elif ttaaii[:4] == 'ISCN':
        if check_if_nil(list_messages) and autoriser_null :
            bulletin_content = None
        else :
            bulletin_content = None
            file_name = "_".join(header_compilation.split()) + '_b' + str(uuid.uuid4())
            folder_name = now.strftime("%Y_%m_%d") 
            folder_path = os.path.join(FICHIER_ARCHIVE, folder_name)
            file_path = os.path.join(folder_path, file_name)
            if not os.path.exists(folder_path):
                os.mkdir(folder_path) 
            year = now.year
            month = now.month 
            if month == 1:
                year -= 1
                month = 12
            else:
                month -= 1
            tac_array = []
            for key in list_messages :
                tac_array.append(list_messages[key])
            infos_array = decode_CLIMAT(tac_array)
            decode_tac_to_bufr(infos_array, year, month, file_path, header_compilation)
            chemin_fichier = now.strftime("%Y_%m_%d") + "/" + file_name #+ ".bufr"
    elif ttaaii[:4] == 'LFTN' or ttaaii[:4] == 'LFCN':
        if check_if_nil(list_messages) and autoriser_null :
            bulletin_content = None
        else :
            bulletin_content = None
            tac_array = []
            for key in list_messages :
                tac_array.append(list_messages[key])
            
            entete = ttaaii[1:3] + 'AL' + header_compilation[4:]
            msg_compiled_tac = entete + '\r\r\n' + '\r\r\n'.join(tac_array)
            msg_result, data_bulletin = decode_taf_bulletin(entete,msg_compiled_tac)
            if data_bulletin :
                folder_name = now.strftime("%Y_%m_%d") 
                folder_path = os.path.join(FICHIER_ARCHIVE, folder_name)
                if not os.path.exists(folder_path):
                    os.mkdir(folder_path) 
                fn = convertCompilationTAF(data_bulletin, folder_path, header_compilation)
                chemin_fichier = now.strftime("%Y_%m_%d") + "/" + fn
    elif ttaaii[:2] == 'SI' or ttaaii[:2] == 'SM' or ttaaii[:2] == 'SN' :
        if check_if_nil(list_messages) and autoriser_null :
            bulletin_content +=   "NIL="
        else :
            first = True
            for key in list_messages:
                synop = re.match("(AAXX(\s|\r|\n)+[0-9]{5})((.|\s|\r|\n)*=)", list_messages[key])
                if first :
                    bulletin_content += synop.group(1) + CR + CR + LF
                    first = False
                formated_tac = format_tac("SYNOP", synop.group(3))
                if pretraitement == "Aucun" : 
                    bulletin_content +=  formated_tac
                else :
                    bulletin_content +=  formated_tac.split("=")[0].split(" 555 ")[0].split(" RMK ")[0] + "=" + CR + CR + LF
    elif ttaaii[:2] == 'SA' or ttaaii[:2] == 'SP':
        if check_if_nil(list_messages) and autoriser_null:
            bulletin_content +=   "NIL="
        else :
            for key in list_messages :
                if BBB and BBB[:2] == 'CC' :
                    if 'COR' not in list_messages[key]:
                        list_messages[key] = list_messages[key].replace('METAR', 'METAR COR')
                formated_tac = format_tac("METAR", list_messages[key])
                
                if pretraitement == "Aucun" : 
                    bulletin_content += formated_tac
                else :
                    bulletin_content +=  formated_tac.split("=")[0].split(" RMK ")[0] + "=" +CR + CR + LF
    elif ttaaii[:2] == 'WS':
        for key in list_messages :
            sigmet = re.search("[A-Z]{4}(\s|\r|\n)+SIGMET(\s|\r|\n|.)*=", list_messages[key])
            if sigmet :
                formated_tac = format_tac("SIGMET", sigmet.group(0))
                if pretraitement == "Aucun" : 
                    bulletin_content +=  formated_tac
                else :
                    bulletin_content +=  formated_tac.split("=")[0].split(" RMK ")[0] + "=" +CR + CR + LF
        if not list_messages :
            bulletin_content += "NIL" +CR + CR + LF
    elif ttaaii[:2] == 'FT' or ttaaii[:2] == 'FC':
        if check_if_nil(list_messages) and autoriser_null :
            bulletin_content +=  "NIL="
        else :
            for key in list_messages :
                if BBB and BBB[:2] == 'CC' :
                    if 'COR' not in list_messages[key]:
                        list_messages[key] = list_messages[key].replace('TAF', 'TAF COR')
                formated_tac = format_tac("TAF",list_messages[key])
                bulletin_content += formated_tac
    elif ttaaii[:2] == 'US' or  ttaaii[:2] == 'UK' or ttaaii[:2] == 'UL' or  ttaaii[:2] == 'UE':
        if check_if_nil(list_messages) and autoriser_null :
            bulletin_content +=  "NIL="
        else :
            for key in list_messages :
                formated_tac = format_tac("TEMP",list_messages[key])
                bulletin_content += formated_tac
    elif ttaaii[:2] == 'CS':
        MM = now.month - 1 
        JJJ = now.year % 100
        if JJJ < 10:
            MMJJJ =  str(MM) + '00' + str(JJJ)
        else:
            if JJJ < 100:
                MMJJJ =  str(MM) + '0' + str(JJJ)
            else:
                MMJJJ = str(MM) + str(JJJ)
        if MM < 10:
            MMJJJ = '0' + MMJJJ
        bulletin_content  +=  'CLIMAT ' + MMJJJ + CR + CR + LF
        for key in list_messages :
            climat = re.match("(CLIMAT(\s|\r|\n)+[0-9/]{5})((.|\s|\r|\n)*=)", list_messages[key])
            if climat :
                formated_tac = format_tac("CLIMAT",climat.group(3))
                bulletin_content +=  formated_tac
    elif ttaaii[:2] == 'CX':
        if int(YYGGgg[:2]) <= 10:
            Yd = '3'
            now = now.replace(day=1) - timedelta(days=1)
        elif int(YYGGgg[:2]) <= 20:
            Yd = '1'
        else:
            Yd = '2'
        YdMMYaYa = Yd + str(now.month).zfill(2) + str(now.year)[2:]
        bulletin_content  +=  'AGMET ' + YdMMYaYa + CR + CR + LF
        for key in list_messages :
            agmet = re.match("(AGMET(\s|\r|\n)+[0-9/]{5})((.|\s|\r|\n)*=)", list_messages[key])
            if agmet :
                formated_tac = format_tac("AGMET",agmet.group(3))
                bulletin_content +=  formated_tac
    elif ttaaii[:4] == 'IUSN' or ttaaii[:4] == 'IUKN' or ttaaii[:4] == 'IULN' or ttaaii[:4] == 'IUEN':
        bulletin_content = None
        repertoire = now.strftime("%Y_%m_%d") + "/"
        directory = FICHIER_ARCHIVE + repertoire
        if not os.path.exists(directory):
            os.makedirs(directory)
        nom_fichier = ttaaii + "_" + cccc + "_" + YYGGgg + "_" + str(uuid.uuid4())
        chemin_fichier = repertoire + nom_fichier
        entete = header_compilation + CR + CR + LF
        compilation_temp_bufr(list_messages, autoriser_null, YYGGgg, now, entete, directory + nom_fichier) 
    return header_compilation, bulletin_content, chemin_fichier

def create_first_compilation(compilation, ii_station_header_allowed, now) :
    # Créer les compilations
    ttaaii = compilation.ttaaii.ttaaii
    cccc = compilation.ttaaii.cccc
    YYGGgg = compilation.next_iter.strftime("%d%H%M")
    stations_list = compilation.groupe_station.stations.all()
    msg_list = get_tacs_to_compile_observations(ttaaii, compilation.next_iter, ii_station_header_allowed, stations_list, now)
    header_compilation, bulletin_content, chemin_fichier= create_bulletin(ttaaii, cccc, YYGGgg, now, compilation.autoriser_null, msg_list, compilation.pretraitement, BBB=None)
    return header_compilation, bulletin_content, chemin_fichier

def get_tacs_to_compile_observations(ttaaii, msg_date, ii_station_header_allowed, stations_list, now) :
    # Récupère les observations à compiler
    YYGGgg = msg_date.strftime("%d%H%M")
    date_debut = msg_date.replace(second=0, microsecond=0, tzinfo=tz.utc)
    date_fin = msg_date.replace(second=59, microsecond=999999, tzinfo=tz.utc)
    tac_list = {}
    ii_headers_allowed = "(" + "|".join(ii_station_header_allowed) + ")"

    stations_list_oaci = []
    stations_list_omm = []
    for station in stations_list :
        stations_list_oaci.append(station.code_oaci)
        stations_list_omm.append(station.code_omm)
    if ttaaii[:2] == 'LS' :
        ttaaii_tac = 'WSAL//'
    
    elif ttaaii[:2] == 'LA' or ttaaii[:2] == 'LP' :
        if ttaaii[:2] == 'LA':
            ttaaii_tac = 'SAAL//' 
        elif ttaaii[:2] == 'LP':
            ttaaii_tac = 'SPAL//'
    
    elif ttaaii[:4] == 'ISMN' or ttaaii[:4] == 'ISIN' or ttaaii[:4] == 'ISNN' :
        if ttaaii[:4] == 'ISMN':
            ttaaii_tac = 'SMAL//' 
        elif ttaaii[:4] == 'ISIN':
            ttaaii_tac = 'SIAL//'
        elif ttaaii[:4] == 'ISNN':
            ttaaii_tac = 'SNAL//'
    
    elif ttaaii[:4] == 'ISCN' :
        ttaaii_tac = 'CSAL//'
    
    elif ttaaii[:4] == 'LFTN' or ttaaii[:4] == 'LFCN':
        if ttaaii[:4] == 'LFTN':
            ttaaii_tac = 'FTAL//' 
        elif ttaaii[:4] == 'LFCN':
            ttaaii_tac = 'FCAL//'
    
    elif ttaaii[:2] == 'SI' or ttaaii[:2] == 'SM' or ttaaii[:2] == 'SN' :
        ttaaii_tac = ttaaii
    
    elif ttaaii[:2] == 'SA' or ttaaii[:2] == 'SP' :
        ttaaii_tac = ttaaii
    
    elif ttaaii[:2] == 'WS' :
        ttaaii_tac = ttaaii
    
    elif ttaaii[:2] == 'FT' or ttaaii[:2] == 'FC' :
        ttaaii_tac = ttaaii
    
    elif ttaaii[:2] == 'US' or  ttaaii[:2] == 'UK' or ttaaii[:2] == 'UL' or  ttaaii[:2] == 'UE':
        ttaaii_tac = ttaaii
    
    elif ttaaii[:2] == 'CS':
        ttaaii_tac = ttaaii
    
    elif ttaaii[:2] == 'CX':
        ttaaii_tac = ttaaii
    
    elif ttaaii[:4] == 'IUSN' or ttaaii[:4] == 'IUKN' or ttaaii[:4] == 'IULN' or ttaaii[:4] == 'IUEN':
        ttaaii_tac = ttaaii
    else :
        ttaaii_tac = "//////"
    if ttaaii_tac[:2] == 'SI' or ttaaii_tac[:2] == 'SM' or ttaaii_tac[:2] == 'SN' :
        for station in stations_list_omm :
            tac_list[station] = "AAXX "+ YYGGgg[:4]+"4 " + station + " NIL="
        entete_regex = ttaaii_tac[:4] + ii_headers_allowed + ' ([A-Z]{4}) ' + YYGGgg
        observations = Observation.objects.filter(
            entete__regex = entete_regex,
            station__in = stations_list_omm,
            date__range = (date_debut, date_fin)
        ).exclude(contenu__contains='NIL').order_by("station","-created_at").distinct("station")
        for obs in observations :
            tac_list[obs.station] = obs.contenu
        
    elif ttaaii_tac[:2] == 'SA' or ttaaii_tac[:2] == 'SP' :
        for station in stations_list_oaci :
            tac_list[station] = "METAR " + station + " " + YYGGgg + "Z NIL="
        entete_regex = ttaaii_tac[:4] + ii_headers_allowed + ' ([A-Z]{4}) ' + YYGGgg
        observations = Observation.objects.filter(
            entete__regex = entete_regex,
            station__in = stations_list_oaci,
            date__range = (date_debut, date_fin)
        ).exclude(contenu__contains='NIL').order_by("station","-created_at").distinct("station")
        for obs in observations :
            tac_list[obs.station] = obs.contenu

    elif ttaaii_tac[:2] == 'WS' :
        entete_regex = ttaaii_tac[:4] + ii_headers_allowed + ' ([A-Z]{4}) ' + YYGGgg
        observations = Observation.objects.filter(
            entete__regex = entete_regex,
            station__in = stations_list_oaci,
            date__range = (date_debut, date_fin)
        ).exclude(contenu__contains='NIL').order_by("station","-created_at").distinct("station")
        for obs in observations :
            tac_list[obs.station] = obs.entete + '\r\r\n' + obs.contenu

    elif ttaaii_tac[:2] == 'FT' or ttaaii_tac[:2] == 'FC' :
        for station in stations_list_oaci :
            tac_list[station] = "TAF " + station + " " + YYGGgg + "Z NIL="
        
        entete_regex = ttaaii_tac[:4] + ii_headers_allowed + ' ([A-Z]{4}) ' + YYGGgg
        observations = Observation.objects.filter(
            entete__regex = entete_regex,
            station__in = stations_list_oaci,
            date__range = (date_debut, date_fin)
        ).exclude(contenu__contains='NIL').order_by("station","-created_at").distinct("station")
        for obs in observations :
            tac_list[obs.station] = obs.contenu

    elif ttaaii_tac[:2] == 'US' or  ttaaii_tac[:2] == 'UK' or ttaaii_tac[:2] == 'UL' or  ttaaii_tac[:2] == 'UE':
        dt = str(int(YYGGgg[:2]) + 50) + YYGGgg[2:4]
        
        part_id_dict = {
        'US': 'TTAA ',
        'UK': 'TTBB ',
        'UL': 'TTCC ',
        'UE': 'TTDD '
        }
        for station in stations_list_omm :
            tac_list[station] = part_id_dict[ttaaii_tac[:2]] + dt + "/ " + station + " NIL="
        entete_regex = ttaaii_tac[:4] + ii_headers_allowed + ' ([A-Z]{4}) ' + YYGGgg
        observations = Observation.objects.filter(
            entete__regex = entete_regex,
            station__in = stations_list_omm,
            date__range = (date_debut, date_fin)
        ).exclude(contenu__contains='NIL').order_by("station","-created_at").distinct("station")
        for obs in observations :
            tac_list[obs.station] = obs.contenu
    elif ttaaii_tac[:2] == 'CS':
        date_debut = date_debut.replace(day=1, hour=0, minute=0)
        date_fin = date_fin.replace(day=4, hour=23, minute=59)
        MM = (date_debut - timedelta(days=1)).month
        # if MM <= 0:
        #     MM = 12 # TODO Si problème peut être une solution
        JJJ = now.year % 100
        if JJJ < 10:
            MMJJJ =  str(MM) + '00' + str(JJJ)
        else:
            if JJJ < 100:
                MMJJJ =  str(MM) + '0' + str(JJJ)
            else:
                MMJJJ = str(MM) + str(JJJ)
        if MM < 10:
            MMJJJ = '0' + MMJJJ
        for station in stations_list_omm :
            tac_list[station] = "CLIMAT "+ MMJJJ + " " + station + " NIL="
        entete_regex = ttaaii_tac[:4] + ii_headers_allowed + ' ([A-Z]{4}) ([0-9]{6})'
        observations = Observation.objects.filter(
            entete__regex = entete_regex,
            station__in = stations_list_omm,
            date__range = (date_debut, date_fin)
        ).exclude(contenu__icontains='NIL').order_by("station","-created_at").distinct("station")
        for obs in observations :
            tac_list[obs.station] = obs.contenu
    elif ttaaii_tac[:2] == 'CX':
        if int(YYGGgg[:2]) <= 10:
            Yd = '3'
            date_debut = date_debut.replace(day=1, hour=0)
            date_fin = date_debut.replace(day=3, hour=23)
        elif int(YYGGgg[:2]) <= 20:
            Yd = '1'
            date_debut = date_debut.replace(day=11, hour=0)
            date_fin = date_debut.replace(day=13, hour=23)
        else:
            Yd = '2'
            date_debut = date_debut.replace(day=21, hour=0)
            date_fin = date_debut.replace(day=23, hour=23)
        YdMMYaYa = Yd + str(now.month).zfill(2) + str(now.year)[2:]
        for station in stations_list_omm :
            tac_list[station] = "AGMET "+ YdMMYaYa + " " + station + " NIL="
        entete_regex = ttaaii_tac[:4] + ii_headers_allowed + ' ([A-Z]{4}) ([0-9]{6})'
        observations = Observation.objects.filter(
            entete__regex = entete_regex,
            station__in = stations_list_omm,
            date__range = (date_debut, date_fin)
        ).exclude(contenu__contains='NIL').order_by("station","-created_at").distinct("station")
        for obs in observations:
            tac_list[obs.station] = obs.contenu
    elif ttaaii_tac[:4] == 'IUSN' or ttaaii_tac[:4] == 'IUKN' or ttaaii_tac[:4] == 'IULN' or ttaaii_tac[:4] == 'IUEN':
        entete_regex = ttaaii_tac[:4] + ii_headers_allowed + ' ([A-Z]{4}) ([0-9]{6})'
        observations = Observation.objects.filter(
            entete__regex = entete_regex,
            station__in = stations_list_oaci,
            date__range = (date_debut, date_fin)
        ).exclude(contenu__contains='NIL').order_by("station","-created_at").distinct("station")
        for obs in observations:
            tac_list[obs.station] = obs.chemin_fichier
    return tac_list

def create_RR_compilation(entete_message_id, notRRA=False, entetemessage={}):
    # Créer une compilation en retard
    from station.models import Station
    from alarme_message_attendu.models import AlarmeMessageAttendu
    header_compilation = ""
    bulletin_content = ""
    chemin_fichier = None
    if not notRRA:
        try:
            entete_message = EnteteMessage.objects.get(id=entete_message_id)
            entetemessage['entete'] = entete_message.entete
            entetemessage['date'] = entete_message.date
            entetemessage['contenu'] = entete_message.contenu
        except:
            return False
    entete_regex = re.match("([A-Z]{4}[0-9]{2}) ([A-Z]{4}) ([0-9]{6})( [A-Z]{3})?", entetemessage['entete'])
    if entete_regex :
        ttaaii_msg = entete_regex.group(1)
        if entetemessage["entete"][:2] in ["FC", "FT"] :
            msgs_match = re.finditer("TAF( AMD| COR)? ([A-Z]{4})[^=]*=", entetemessage['contenu'])
            cccc_msg = []
            for msg in msgs_match :
                cccc_msg.append(msg.group(2))
        else:
            cccc_msg = entete_regex.group(2)
        # yyGGgg_msg = entete_regex.group(3)
        if entete_regex.group(4):
            bbb = entete_regex.group(4).strip()
        else:
            bbb = 'RRA'
    #get station infos
    if isinstance(cccc_msg, list):
        station_msg = Station.objects.filter(code_oaci__in=cccc_msg)
    else:
        station_msg = Station.objects.filter(code_oaci=cccc_msg)
    if station_msg:
        station_info = station_msg[0]
    else:
        return False
    #check if station in compilation 
    #check if header of compilation 
    #check if date belongs to cron expression
    compilations = Compilation.objects.filter(ttaaii__ttaaii__startswith=entetemessage['entete'][:4])
    try:
        if isinstance(entetemessage['date'], str):
            entetemessage['date'] = datetime.strptime(entetemessage['date'], "%Y-%m-%dT%H:%M:%SZ")
        date_msg = entetemessage['date'].replace(second = 0 ,microsecond=0) 
    except:
        return False
    for compilation in compilations:
        ttaaii = from_ttaaii_comp_to_ttaaii_tac(compilation.ttaaii.ttaaii)
        if entetemessage['entete'][:2] in ['IU', 'UK', 'UL', 'UE', 'US']:
            if 0<= date_msg.hour <=6:
                date_comp_msg = (croniter(compilation.expression_cron, date_msg.replace(hour=0) - timedelta(minutes=10)).get_next(datetime)).replace(tzinfo=timezone.utc)
            else:
                date_comp_msg = (croniter(compilation.expression_cron, date_msg.repalce(hour=12) - timedelta(minutes=10)).get_next(datetime)).replace(tzinfo=timezone.utc)
        else:
            date_comp_msg = (croniter(compilation.expression_cron, date_msg - timedelta(minutes=10)).get_next(datetime)).replace(tzinfo=timezone.utc)
        if (str(station_info.id) in [str(a['id']) for a in compilation.groupe_station.stations.all().values("id")]) and (ttaaii[:4] == ttaaii_msg[:4]) and ((date_comp_msg == date_msg) or (date_msg - date_comp_msg <= timedelta(hours=6) and entetemessage['entete'][:2] in ['IU', 'UK', 'UL', 'UE', 'US'])):
            YYGGgg = date_comp_msg.strftime("%d%H%M")
            cccc = compilation.ttaaii.cccc
            ttaaii = compilation.ttaaii.ttaaii

            #find compilation with last with BBB
            if bbb:
                header_compilation = "^"+ttaaii + SP + cccc + SP + YYGGgg + "( " + bbb[:2] + "[A-Z])?$"
            else:
                header_compilation = ttaaii + SP + cccc + SP + YYGGgg + "( RR[A-Z])?"
            try:
                entete_message_compilation = EnteteMessage.objects.filter(entete__regex=header_compilation, date=date_comp_msg, creation_ametcom=True).order_by("-created_at", "-entete")
                entete_message_compilation = entete_message_compilation[0]
                entete_regex = re.match(ttaaii + SP + cccc + SP + YYGGgg + "( (AA|CC|RR)[A-Z])?", entete_message_compilation.entete)
                if entete_regex.group(1):
                    new_bbb = entete_regex.group(1).strip()
                    ch = new_bbb[2]
                    if ch == "Z":
                        new_bbb = bbb[:2] + 'Z'
                    else:
                        new_bbb = bbb[:2] + chr(ord(ch) + 1)
                else:
                    new_bbb = bbb[:2] + "A"
                header_compilation = ttaaii + SP + cccc + SP + YYGGgg + SP + new_bbb
            except:
                header_compilation = ""
                bulletin_content = ""
                chemin_fichier = None
                continue
                # return False
            ii_station_header_allowed = define_list_ii_station_header_allowed(ttaaii)
            now = tz.now()
            stations_list = []
            if isinstance(cccc_msg, list):
                stations_list = station_msg
            else:
                stations_list.append(station_info)
            msg_list = get_tacs_to_compile_observations(ttaaii, date_msg, ii_station_header_allowed, stations_list, now)
            header_compilation, bulletin_content, chemin_fichier = create_bulletin(ttaaii, cccc, YYGGgg, date_comp_msg, compilation.autoriser_null, msg_list, compilation.pretraitement, BBB=new_bbb)
            csn_max = int("9".zfill(5).replace("0","9")) + 1
            try :
                last_message_ametcom = EnteteMessage.objects.filter(creation_ametcom = True).order_by("-csn")[0]
                csn_last = (int(last_message_ametcom.csn) + 1 )  % csn_max
            except:
                csn_last = 0
            if bulletin_content :
                message = {
                    "binaire" : False,
                    "entete" : header_compilation ,
                    "date" : date_comp_msg,
                    "valide" : True,
                    "creation_ametcom" : True ,
                    "csn" : format(csn_last , '05d') ,
                    "taille" : len(bulletin_content) ,
                    "type_message" : get_type_donnee(header_compilation[0:2]),
                    "contenu": bulletin_content,
                }
            else :
                message = {
                    "chemin_fichier" : chemin_fichier,
                    "binaire" : True,
                    "entete" : header_compilation,
                    "date" : date_comp_msg,
                    "valide" : True,
                    "creation_ametcom" : True ,
                    "csn" : format(csn_last , '05d'),
                    "taille" : 0,
                    "type_message" : get_type_donnee(header_compilation[0:2])
                }
            enteteMessage_serializer = EnteteMessageSetSerializer(data = message)
            if enteteMessage_serializer.is_valid():
                enteteMessage_serializer.save()
                message["id"] = enteteMessage_serializer.data["id"]
                try:
                    convert_message_tac(message)
                except:
                    pass
            
            if compilation.ttaaii.message_service :
                message_service_serializer = MessageServiceSerializer(data={"message": message["id"]})
                if message_service_serializer.is_valid():
                    message_service_serializer.save()
                else:
                    print(message_service_serializer.errors, flush=True)
            AlarmeMessageAttendu.objects.filter(date=message["date"],ttaaii=message["entete"]).update(recu=True)
            transmission_compilation(message)

def from_ttaaii_comp_to_ttaaii_tac(ttaaii_comp) :
    if ttaaii_comp[:2] == 'LS' :
        ttaaii_tac = 'WSAL//'
    elif ttaaii_comp[:2] == 'LA' or ttaaii_comp[:2] == 'LP' :
        if ttaaii_comp[:2] == 'LA':
            ttaaii_tac = 'SAAL//' 
        elif ttaaii_comp[:2] == 'LP':
            ttaaii_tac = 'SPAL//'
    elif ttaaii_comp[:4] == 'ISMN' or ttaaii_comp[:4] == 'ISIN' or ttaaii_comp[:4] == 'ISNN' :
        if ttaaii_comp[:4] == 'ISMN':
            ttaaii_tac = 'SMAL//' 
        elif ttaaii_comp[:4] == 'ISIN':
            ttaaii_tac = 'SIAL//'
        elif ttaaii_comp[:4] == 'ISNN':
            ttaaii_tac = 'SNAL//'
    else :
        ttaaii_tac = ttaaii_comp
    return ttaaii_tac
