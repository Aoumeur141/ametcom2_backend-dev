from ametcom2_backend.settings import FICHIER_ARCHIVE
from datetime import datetime, timedelta
from synop_codes.decoder_fun import get_decoded_synop_bulletin_json
from synop_codes.converter_fun import from_decodedSynop_to_BUFR
from metar_codes.decoder_fun import get_decoded_metar_bulletin_json
from metar_codes.converter_fun import convertCompilation
from climat_codes.CLIMAT_decoder import decode_CLIMAT
from climat_codes.CLIMAT_converter import decode_tac_to_bufr
from taf_codes.TAF_converter import TAF_converter
from sigmet_codes.decode_fun import decodeCompilation
from sigmet_codes.convert_fun import convert_sigmet_compilation
from utils.envoi_message import transmission_compilation
from utils.ttaaii_type import get_type_donnee
import re, os, uuid


def convert_message_tac(message, entetes_conversion = None) :
    # Lancement de la conversion d’un message à la réception
    from entete_message.models import EnteteMessage
    from entete_message.serializers import EnteteMessageSetSerializer
    from alarme_message_attendu.models import AlarmeMessageAttendu

    if entetes_conversion == None:
        entetes_conversion = get_entete_conversion(message["entete"])
        
    ttaaii = message["entete"][0:6]
    content = " ".join(message["contenu"].split())
    content = content.replace(message["entete"],"")
    all_msgs_list = []
    chemin_fichier = None
    
    yesterday = datetime.utcnow().replace(hour=0,minute=0,second=0,microsecond=0) - timedelta(days=1)
    today = datetime.utcnow().replace(hour=0,minute=0,second=0,microsecond=0)
    tomorrow = datetime.utcnow().replace(hour=0,minute=0,second=0,microsecond=0) + timedelta(days=1)
    try: 
        time = datetime.utcnow().replace(day=int(message["entete"][12:14]), hour=int(message["entete"][14:16]), minute=int(message["entete"][16:18]), second=0, microsecond=0)
        if tomorrow.day == time.day:
            time = time.replace(month=tomorrow.month, year=tomorrow.year)
        elif yesterday.day == time.day:
            time = time.replace(month=yesterday.month, year=yesterday.year)
        elif today.day != time.day:
            time = None
    except:
        time = today
    for entete_conv in entetes_conversion :
        message["entete_conversion"] = entete_conv + ' ' + message["entete"][12:]
        if ttaaii[:2] == 'SI' or ttaaii[:2] == 'SM' or ttaaii[:2] == 'SN' :
            msgs_all = re.finditer("(AAXX [0-9]{5} )?[0-9]{5}[^=]*=", content)
            for msg in msgs_all :
                if msg.group(1) :
                    common_factor = msg.group(1)
                    all_msgs_list.append(msg.group(0))
                else :
                    all_msgs_list.append(common_factor + msg.group(0))
            arr_decoded_synop_json = get_decoded_synop_bulletin_json("\n".join(all_msgs_list))
            directory = FICHIER_ARCHIVE + today.strftime("%Y_%m_%d") + "/"
            if not os.path.exists(directory):
                os.makedirs(directory)
            file_name = "_".join(message["entete_conversion"].split()) + "_" + str(uuid.uuid4())
            if arr_decoded_synop_json :
                typicalDate = {
                    "typicalYear" : time.year ,
                    "typicalMonth" : time.month,
                    "typicalDay" : time.day ,
                    "typicalHour" : time.hour ,
                    "typicalMinute" : time.minute ,
                    "typicalSecond" : 0
                }
                if from_decodedSynop_to_BUFR(arr_decoded_synop_json,typicalDate, file_name, directory, message["entete_conversion"]) :
                    chemin_fichier = today.strftime("%Y_%m_%d") + "/" + file_name
            else:
                outfile = open(directory + file_name, 'wb')
                outfile.write(message["entete_conversion"].encode("ISO-8859-1") + b"\r\r\n")
                outfile.write(b'NIL=')
                outfile.close()
                chemin_fichier = today.strftime("%Y_%m_%d") + "/" + file_name
        elif ttaaii[:2] == 'SA' or ttaaii[:2] == 'SP' :
            msgs_all = re.finditer("((METAR|SPECI) )?(COR )?[A-Z]{4}[^=]*=", content)
            for msg in msgs_all :
                if msg.group(1) :
                    common_factor = msg.group(1)
                    all_msgs_list.append(msg.group(0))
                else :
                    all_msgs_list.append(common_factor + msg.group(0))
            arr_decoded_metar_json = get_decoded_metar_bulletin_json(message["entete_conversion"], "\n".join(all_msgs_list))
            directory = FICHIER_ARCHIVE + today.strftime("%Y_%m_%d") + "/"
            if not os.path.exists(directory):
                os.makedirs(directory)
            fn = convertCompilation(arr_decoded_metar_json, directory, message["entete_conversion"])
            chemin_fichier = today.strftime("%Y_%m_%d") + "/" + fn
        elif ttaaii[:2] == 'WS' or ttaaii[:2] == 'WV': #continuer le décodage WV
            msgs_all = re.finditer("[A-Z]{4}[^=]*=", content)
            for msg in msgs_all :
                all_msgs_list.append(message["entete"] + ' ' + msg.group(0))
            arr_decoded_sigmet_json = decodeCompilation( "\n".join(all_msgs_list))
            directory = FICHIER_ARCHIVE + today.strftime("%Y_%m_%d") + "/"
            if not os.path.exists(directory):
                os.makedirs(directory)
            file_name = convert_sigmet_compilation(arr_decoded_sigmet_json, directory, message["entete_conversion"])
            chemin_fichier = today.strftime("%Y_%m_%d") + "/" + file_name
        elif ttaaii[:2] == 'FT' or ttaaii[:2] == 'FC' :
            msgs_all = re.finditer("TAF[^=]*=", content)
            for msg in msgs_all :
                all_msgs_list.append(msg.group(0))
            try :
                YYYYMMddhhmmss = time.strftime("%Y%m%d%H%M%S")
            except :
                YYYYMMddhhmmss = today.strftime("%Y%m%d%H%M%S")
            bulletin_id =  "".join(message['entete_conversion'].split()) + '_C_' + message['entete_conversion'][7:11] + '_' + YYYYMMddhhmmss
            file_name = "_".join(message['entete_conversion'].split()) + '_b' + str(uuid.uuid4())
            # folder_name = time.strftime("%Y_%m_%d") #<----------- Bug
            folder_path = os.path.join(FICHIER_ARCHIVE, today.strftime("%Y_%m_%d"))
            file_path = os.path.join(folder_path, file_name)
            if not os.path.exists(folder_path):
                os.mkdir(folder_path)
            taf_converter = TAF_converter()
            taf_converter.convert_compile_bulletin(bulletin_id, all_msgs_list, file_path, message["entete_conversion"])
            chemin_fichier = today.strftime("%Y_%m_%d") + "/" + file_name

        elif ttaaii[:2] == 'CS':
            msgs_all = re.finditer("((CLIMAT) [0-9]{5} )?[0-9]{5}[^=]*=", content)
            for msg in msgs_all :
                if msg.group(1) :
                    common_factor = msg.group(1)
                    all_msgs_list.append(msg.group(0))
                else :
                    all_msgs_list.append(common_factor + msg.group(0))
            
            file_name = "_".join(message['entete_conversion'].split()) + '_b' + str(uuid.uuid4())
            folder_name = today.strftime("%Y_%m_%d") 
            folder_path = os.path.join(FICHIER_ARCHIVE, folder_name)
            file_path = os.path.join(folder_path, file_name)
            if not os.path.exists(folder_path):
                os.mkdir(folder_path) 
            infos_array = decode_CLIMAT(all_msgs_list)
            decode_tac_to_bufr(infos_array, time.year, time.month, file_path, message["entete_conversion"])
            chemin_fichier = today.strftime("%Y_%m_%d") + "/" + file_name
        else :
            return False
        csn_max = int("9".zfill(5).replace("0","9"))
        try :
            #last_message_ametcom = EnteteMessage.objects.filter(creation_ametcom = True).order_by("-csn")[0]
            #csn_last = int(last_message_ametcom.csn)  % csn_max
            csn_last = 0
        except:
            csn_last = 0
        message_binaire = {
            "chemin_fichier" : chemin_fichier ,
            "binaire" : True,
            "entete" : message["entete_conversion"],
            "date" : message["date"],
            "valide" : True ,
            "creation_ametcom" : True,
            "csn" : format(csn_last + 1, '05d') ,
            "taille" : 0,
            "type_message" : get_type_donnee(message["entete_conversion"][0:2])
        }

        entete_message_serializer = EnteteMessageSetSerializer(data=message_binaire)
        if entete_message_serializer.is_valid() and message_binaire['chemin_fichier'] != None:
            entete_message_serializer.save()
            message_service_compilation(entete_message_serializer.data)
            AlarmeMessageAttendu.objects.filter(date=entete_message_serializer.data["date"],ttaaii=entete_message_serializer.data["entete"]).update(recu=True)
            transmission_compilation(entete_message_serializer.data)
        else:
            print(entete_message_serializer.errors)

def get_entete_conversion(entete) :
    # Constituer l'entête de la conversion
    from ttaaii.models import TTAAii
    entete_list = []
    ttaaiis = TTAAii.objects.all()
    for ttaaii in ttaaiis :
        ttaaii_ttaaii = ttaaii.ttaaii.replace("/",".")
        ttaaii_cccc = ttaaii.cccc.replace("/",".")
        if ttaaii.conversion_tac and re.match(ttaaii_ttaaii + ' ' + ttaaii_cccc, entete[:11]) :
            ttaaii_cccc_conversion = ''
            for idx, item in enumerate(ttaaii.entete_conversion) :
                if item == '/' :
                    ttaaii_cccc_conversion += entete[idx]
                else :
                    ttaaii_cccc_conversion += item
            entete_list.append(ttaaii_cccc_conversion)
    return entete_list

def message_service_compilation(message) :
    # Enregistrer le message converti comme message service si c’est le cas
    from ttaaii.models import TTAAii
    from message_service.serializers import MessageServiceSerializer

    ttaaiis_service = TTAAii.objects.filter(message_service=True)
    for ttaaii in ttaaiis_service :
        if re.match(ttaaii.ttaaii.replace('/','.') + ' ' + ttaaii.cccc.replace('/','.')  , message["entete"]) :
            message_service_serializer = MessageServiceSerializer(data={"message": message["id"]})
            if message_service_serializer.is_valid():
                message_service_serializer.save()