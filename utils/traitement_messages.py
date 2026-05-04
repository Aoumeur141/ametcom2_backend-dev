from django.db.models import Q
from django.db.models import Prefetch
from django.utils import timezone
from ametcom2_backend.settings import FICHIER_ARCHIVE
from utils.envoi_message import envoi_message
from utils.envoi_fichier import envoi_fichier
from utils.extracteur_message import extraire, extraire_par_ttaaii
from utils.requete_rqm import traitement_requete_reponse
from utils.clonage_messages import clonage_messages
from utils.ttaaii_type import get_type_donnee
from utils.alarme import ajout_alarme
from utils.controle_duplication import controle_duplication
from utils.conversion_message import convert_message_tac
from datetime import datetime, timedelta
from croniter import croniter
from utils.format_message import format_tac
from synop_codes.corrector_fun_v1 import correct_synop_message, formate_synop_bulletin_update_positionV2,from_Synop_bulletin_to_array 
from metar_codes.corrector_fun_v1 import correct_metar_message, formate_metar_bulletin_update_position_V2, correct_apicorrection
from sigmet_codes.correct_fun import correct_sigmet_message
from taf_codes.correct_fun_v1 import correct_taf_message, correct_api_correction_taf, formate_taf_bulletin_update_position
from climat_codes.correct_fun import from_climat_bulletin_to_array, messages_decoder_corrector_climat, formate_climat_bulletin_update_position
from agmet_codes.correct_fun import from_agmet_bulletin_to_array, messages_decoder_corrector_agmet, formate_agmet_bulletin_update_position
import time
from django.db.models import CharField, Value, F
import re, uuid, os, shutil, threading, requests
from glob import glob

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
                                                date_file_attente= timezone.now()
                                                ))
        except Exception as e:
            print(e)
            pass
    if len(trans_messages) != 0:
        TransmissionMessage.objects.bulk_create(trans_messages)

def traitement_messages(message_recu, circuit, fichier=None, loaded=False,circuits_autorises=[],list_ttaaii_all=[], remote_ip=None, documents_avec_ttaaii=[]):
    from circuits_autorises.models import CircuitsAutorises
    from circuit.models import Circuit
    from ttaaii.models import TTAAii
    from entete_message.serializers import EnteteMessageSetSerializer
    from alarme_message_attendu.models import AlarmeMessageAttendu
    from reception_document.serializers import ReceptionDocumentSerializer
    from reception_document.models import ReceptionDocument
    from planification.models import Planification
    from compilation.compilation_all_messages import create_RR_compilation
    from document.models import Document

    ifbreak = False
    not_gts = True
    if circuit.type_circuit == "gts" or circuit.type_circuit == "mixed":
        messages = extraire(message_recu, circuit)
        if len(messages) == 0:
            messages = extraire_par_ttaaii(message_recu, circuit, True)
            messages_brutes_avec_csn = b""
            for message in messages:
                message_temp =  b"" + b"\r" + b"\r" + b"\n" + message["csn"].encode('utf-8') + b"\r" + b"\r" + b"\n" + message["contenu"] + b"\r" + b"\r" + b"\n" + b""
                messages_brutes_avec_csn = messages_brutes_avec_csn + (str(len(message_temp)).zfill(8) + "00").encode('utf-8') + message_temp
            messages = extraire(messages_brutes_avec_csn, circuit)
        if len(messages) != 0:
            not_gts = False
        if len(messages) == 0 and fichier:
           if not loaded:
                documents_avec_ttaaii = Document.objects.exclude(ttaaii='')
           message_temp = b""
           date_now = datetime.now().strftime("%d%H%M")
           file_name = fichier.split("/")[-1]
           for document_avec_ttaaii in documents_avec_ttaaii:
               if re.search("^"+document_avec_ttaaii.nom.replace("/", ".").replace("*", ".*")+"$", file_name, re.IGNORECASE):
                   not_gts = True
                   entete = document_avec_ttaaii.ttaaii.encode("ISO-8859-1") + b" " +\
                            document_avec_ttaaii.cccc.encode("ISO-8859-1") + b" " + date_now.encode("ISO-8859-1") + b"\r\r\n"
                   message_temp = entete + message_recu + b"\n" + message_temp
           messages = extraire_par_ttaaii(message_temp, circuit, True) + messages

        if not loaded:
            circuits_autorises = CircuitsAutorises.objects.all().select_related("ttaaii").prefetch_related("circuits")
            documents_avec_ttaaii = Document.objects.exclude(ttaaii='')
            planifications = Planification.objects.all().select_related("ttaaii").prefetch_related(
                Prefetch("circuits", queryset=Circuit.objects.all()
                ),
            )        
            list_ttaaii_all = TTAAii.objects.all()
        compiled_regexes = {}
        corrections_for_file = {}
        conversion_for_file = {}
        duplications_for_file = {}
        services_for_file = {}
        or_condition = Q()
        or_condition2 = Q()
        messageExpressionDict = {}
        expressionDict = {}

        message_clone = []
        
        for message in messages:
            if message['entete'] not in duplications_for_file:
                duplications_for_file[message['entete']] = []
            if message['entete'] not in corrections_for_file:
                corrections_for_file[message['entete']] = []
            if message['entete'] not in services_for_file:
                services_for_file[message['entete']] = []
            if message['entete'] not in conversion_for_file:
                conversion_for_file[message['entete']] = []
            for ttaaii in list_ttaaii_all:
                nouveau_message = None
                if ttaaii.expression2 not in compiled_regexes:
                    compiled_regexes[ttaaii.expression2] = re.compile(ttaaii.expression2)
                if compiled_regexes[ttaaii.expression2].search(message['entete']):
                    try:
                        if ttaaii.conversion_tac and ttaaii.entete_conversion:
                            ttaaii_cccc_conversion = ''
                            for idx, item in enumerate(ttaaii.entete_conversion) :
                                if item == '/' :
                                    ttaaii_cccc_conversion += message['entete'][idx]
                                else :
                                    ttaaii_cccc_conversion += item
                            conversion_for_file[message['entete']].append(ttaaii_cccc_conversion)
                    except Exception as e:
                        print(e)
                    if ttaaii.clonage_entete != '':
                        entete_clonage = ttaaii.clonage_entete.replace("/",".")
                        index_of_slash = [index for index in range(len(entete_clonage)) if entete_clonage.startswith('.', index)]                
                        for index in index_of_slash:
                            entete_clonage = entete_clonage[:index] + message["entete"][index] + entete_clonage[index + 1:]
                        nouveau_message = message.copy()
                        nouveau_message["circuit"] = None
                        nouveau_message["creation_ametcom"] = True
                        nouveau_message["entete"] = entete_clonage + message["entete"][len(entete_clonage):]
                        nouveau_message["contenu"] = nouveau_message["contenu"].replace(message["entete"].encode("utf-8"), nouveau_message["entete"].encode("utf-8"))
                        message_clone.append(nouveau_message)
                    if ttaaii.controle_duplication != 'aucun':
                        duplications_for_file[message['entete']].append(ttaaii)
                    if ttaaii.corriger:
                        corrections_for_file[message['entete']].append(ttaaii)
                    if ttaaii.message_service:
                        services_for_file[message['entete']].append(ttaaii)
                    or_condition |= Q(expression2=ttaaii.expression2)
                    or_condition2 |= Q(routage__expression2=ttaaii.expression2)
                    if message['entete'] in expressionDict:
                        expressionDict[message['entete']].append(ttaaii.expression2)
                    else:
                        expressionDict[message['entete']] = [ttaaii.expression2]
        

        for message in message_clone:
            if message['entete'] not in conversion_for_file:
                conversion_for_file[message['entete']] = []
            if message['entete'] not in duplications_for_file:
                duplications_for_file[message['entete']] = []
            if message['entete'] not in corrections_for_file:
                corrections_for_file[message['entete']] = []
            if message['entete'] not in services_for_file:
                services_for_file[message['entete']] = []
            for ttaaii in list_ttaaii_all:
                if ttaaii.expression2 not in compiled_regexes:
                    compiled_regexes[ttaaii.expression2] = re.compile(ttaaii.expression2)
                if compiled_regexes[ttaaii.expression2].search(message['entete']):
                    try:
                        if ttaaii.conversion_tac and ttaaii.entete_conversion:
                            ttaaii_cccc_conversion = ''
                            for idx, item in enumerate(ttaaii.entete_conversion) :
                                if item == '/' :
                                    ttaaii_cccc_conversion += message['entete'][idx]
                                else :
                                    ttaaii_cccc_conversion += item
                            conversion_for_file[message['entete']].append(ttaaii_cccc_conversion)
                    except Exception as e:
                        print(e)
                    if ttaaii.controle_duplication != 'aucun':
                        duplications_for_file[message['entete']].append(ttaaii)
                    if ttaaii.corriger:
                        corrections_for_file[message['entete']].append(ttaaii)
                    if ttaaii.message_service:
                        services_for_file[message['entete']].append(ttaaii)
                    or_condition |= Q(expression2=ttaaii.expression2)
                    or_condition2 |= Q(routage__expression2=ttaaii.expression2)
                    if message['entete'] in expressionDict:
                        expressionDict[message['entete']].append(ttaaii.expression2)
                    else:
                        expressionDict[message['entete']] = [ttaaii.expression2]
                    
        data_to_save = []

        messages = messages + message_clone
        for message in messages:
            circuit_autorise = source_autorisee(message, circuits_autorises)
            if not circuit_autorise:
                ajout_alarme(None, "reception d'un message " + message["entete"] + " d'un circuit non autorisé " + circuit.nom, "alarme")
                continue
            verify_duplique = False
            if message['entete'] in duplications_for_file and len(duplications_for_file[message['entete']]) > 0:
                verify_duplique = controle_duplication(message, duplications_for_file[message['entete']])
            valide = False
            erreur_initiale = ""
            if not verify_duplique:
                valide = True
                if message['entete'] in corrections_for_file:
                    modified_content, val, ttaaii_exists = message_validator(message['entete'], message["contenu"], message['date'], corrections_for_file[message['entete']], True, False, message)
                else:
                    modified_content = message['contenu']
                    val = []
                    ttaaii_exists = False
                if not message["binaire"] and ttaaii_exists:
                    correct_messages, erreurs = observations_validator(message['entete'],  modified_content, message['date'])
                else: 
                    erreurs = []
                if val:
                    erreur_initiale = val[0]["message_erreurs"][0]
                    valide = False
                elif erreurs:
                    try:
                        erreur_initiale = erreurs[0]["message_erreurs"][0]
                    except:
                        erreur_initiale = erreurs[0]
                    valide = False
            data_entete = {
                "binaire": message["binaire"],
                "entete": message["entete"],
                "contenu": "",
                "date": message['date'],
                "csn": message["csn"],
                "taille": len(message["contenu"]),
                "type_message": get_type_donnee(message["entete"][0:2]),
                "valide": valide,
                "duplique": verify_duplique,
                "erreur_initiale": erreur_initiale,
                "rqm": False,  #traitement_requete_reponse(message)
            }
            if "creation_ametcom" in message and message["creation_ametcom"]:
                data_entete["creation_ametcom"] = message["creation_ametcom"]
            else:
                data_entete["circuit"] = message["circuit"].id
            if data_entete["binaire"]:
                repertoire = datetime.now().strftime("%Y_%m_%d")+"/"
                if not os.path.exists(FICHIER_ARCHIVE):
                    os.mkdir(FICHIER_ARCHIVE)
                if not os.path.exists(FICHIER_ARCHIVE + repertoire):
                    os.mkdir(FICHIER_ARCHIVE + repertoire)
                nom_fichier = repertoire + data_entete["entete"].replace(" ", "_") + "_" + str(uuid.uuid4())
                data_entete["chemin_fichier"] = nom_fichier
                with open(FICHIER_ARCHIVE + nom_fichier, "wb") as output_file:
                    output_file.write(message['contenu'])
            else:
                try:
                    data_entete["contenu"] = message["contenu"].decode("ISO-8859-1")
                except:
                    data_entete["contenu"] = message["contenu"].decode("ISO-8859-1")
            if not data_entete["duplique"]:
                message_copy = data_entete.copy()
                if ttaaii_exists:
                    if not message["binaire"]:
                        message_copy["contenu"] = correct_messages
                        try:
                            api_control_production_thread = threading.Thread(target=api_control_production, args=(message_copy,))
                            api_control_production_thread.start()
                        except:
                            pass
                    save_observations(message_copy)

                try:
                    if message['entete'] in conversion_for_file and len(conversion_for_file[message['entete']]) != 0:
                        convert_message_tac(message_copy, conversion_for_file[message['entete']])
                except:
                    pass
            data_to_save.append(data_entete)
        entete_message_serializer = EnteteMessageSetSerializer(data=data_to_save, many=True)
        if entete_message_serializer.is_valid():
            entete_message_serializer.save()
            alertes_stations = []
            for message in entete_message_serializer.data:
                matcher = re.search("[A-Z]{4}[0-9]{2} [A-Z]{4} [0-9]{6}( (AA|RR|CC)[A-Z])?", message["entete"])
                if matcher and matcher.group(1) and not message['duplique']:
                    create_RR_compilation_thread = threading.Thread(target=create_RR_compilation, args=(message["id"],))
                    create_RR_compilation_thread.start()
                if message['entete'] in services_for_file:
                    verification_message_service(message, services_for_file[message['entete']])
                AlarmeMessageAttendu.objects.filter(date=message["date"],ttaaii=message["entete"]).update(recu=True, acquitte=True)
                if message["valide"] and not message["duplique"]:
                    routage_message_copie_rx(message, circuit.copie_rx)
                    #routage_planification(message, planifications)
                    alertes_stations.append(message)
                    if message['entete'] in expressionDict:
                        for tempExpression in expressionDict[message['entete']]:
                            if tempExpression in messageExpressionDict:
                                messageExpressionDict[tempExpression].append(message)
                            else:
                                messageExpressionDict[tempExpression] = [message]
            ajout_alerte_station(alertes_stations)
            matching_rows = []
            ttaaii_non_routes = {}

            if or_condition != Q():
                matching_rows = TTAAii.objects.filter(or_condition).prefetch_related(Prefetch("circuit_set", to_attr="circuits"))
                matching_circuits = Circuit.objects.filter(or_condition2).prefetch_related(Prefetch("routage", queryset=TTAAii.objects.filter(or_condition)))
                for cir in matching_circuits:
                    ttaaii_non_routes[cir.id] = [item for item in matching_rows if item not in cir.routage.all()]
                envoi_new_message(messageExpressionDict, matching_rows, ttaaii_non_routes, compiled_regexes, circuit.id, True)
        else:
            print(entete_message_serializer.errors)
    
    if (circuit.type_circuit == "fichier" or circuit.type_circuit == "mixed") and fichier and not_gts :
        csn_max = int("9".zfill(circuit.taille_csn).replace("0","9"))
        circuits = Circuit.objects.filter(
            Q(type_circuit="fichier") | 
            Q(type_circuit="mixed")
        ).exclude(
            Q(id=circuit.id) |
            Q(mode_voie="reception") |
            Q(type_voie="telechargement_http")|
            Q(type_voie="telechargement_ftp")
        ).prefetch_related(
            "documents",
            Prefetch("copie_tx", queryset=Circuit.objects.all()),
            Prefetch("circuit_deroutement", queryset=Circuit.objects.all())
        )
        nom_fichier = fichier.split('/')[-1]
        repertoire = datetime.now().strftime("%Y_%m_%d")+"/"
        if not os.path.exists(FICHIER_ARCHIVE):
            os.mkdir(FICHIER_ARCHIVE)
        if not os.path.exists(FICHIER_ARCHIVE + repertoire):
            os.mkdir(FICHIER_ARCHIVE + repertoire)
        chemin_fichier = repertoire + nom_fichier
        csn_max = int("9".zfill(circuit.taille_csn).replace("0","9")) + 1
        try:
            #reception_document = ReceptionDocument.objects.filter(circuit=circuit.id).order_by("-created_at")[0]
            csn = "1".zfill(circuit.taille_csn)
        except Exception as e:
            print(e)
            csn = "1".zfill(circuit.taille_csn)
        data_reception_document = {
            "nom": nom_fichier,
            "chemin": chemin_fichier,
            "csn": csn,
            "circuit": circuit.id
        }
        reception_document_serializer = ReceptionDocumentSerializer(data=data_reception_document)
        if reception_document_serializer.is_valid():
            reception_document_serializer.save()
            shutil.move(fichier, FICHIER_ARCHIVE + chemin_fichier)
        else:
            print(reception_document_serializer.errors, flush=True)
        routage_fichier_copie_rx(reception_document_serializer.data, circuit.copie_rx)
        routage_fichier(reception_document_serializer.data, circuits)
    try:
        if fichier:
            os.remove(fichier)
        return ifbreak
    except:
        return ifbreak

def source_autorisee(message, circuits_autorises):
    for circuit_autorise in circuits_autorises:
        expression = circuit_autorise.ttaaii.expression.replace("/",".")
        if re.search("^"+expression, message['entete']):
            if message['circuit'].id not in [circuit.id for circuit in circuit_autorise.circuits.all()]:
                return False
    return True

# def routage_message(message, circuits, to_copie=False):
#     for circuit in circuits:
#         for ttaaii in circuit.routage.all():
#             expression = ttaaii.expression.replace("/",".")
#             if re.search("^"+expression+"$", message['entete']):
#                 message["priorite"] = ttaaii.priorite
#                 envoi_message(message, circuit, to_copie)
#                 break

# def routage_message(message, circuits, to_copie=False):
#     for circuit in circuits:
#         ttaaii_found = 0
#         for ttaaii in circuit.routage.all():
#             expression = ttaaii.expression.replace("/",".")
#             if re.search("^"+expression+"$", message['entete']):
#                 ttaaii_found = ttaaii_found + 1
#                 if ttaaii_found > 1:
#                     break
#         if ttaaii_found == 1:
#             message["priorite"] = ttaaii.priorite
#             envoi_message(message, circuit, to_copie)

def routage_message2(message, circuits, to_copie=False):
    from ttaaii.models import TTAAii

    for circuit in circuits:
        ttaaii_a_router = False
        ttaaiis_routes = [ttaaii.id for ttaaii in circuit.routage.all()]
        ttaaiis_non_routes = TTAAii.objects.all().exclude(id__in=ttaaiis_routes)
        for ttaaii_route in circuit.routage.all():
            expression_route = ttaaii_route.expression.replace("/",".")
            if re.search("^"+expression_route+"$", message['entete']):
                ttaaii_a_router = True
                message["priorite"] = ttaaii_route.priorite
                for ttaaii_non_route in ttaaiis_non_routes:
                    expression_non_route = ttaaii_non_route.expression.replace("/",".")
                    if re.search("^"+expression_non_route+"$", message['entete']) and re.search(expression_route,expression_non_route):
                        ttaaii_a_router = False
                        break
                if ttaaii_a_router:
                    break
        if ttaaii_a_router:
            envoi_message(message, circuit, to_copie)

def routage_message(messages, circuits, to_copie=False):
    from ttaaii.models import TTAAii

    for message in messages:
        for circuit in circuits:
            envoi_message(message, circuit, to_copie)
        #ii_routes = TTAAii.objects.annotate(
        #                value=Value(message['entete'], output_field=CharField())
        #            ).filter(
        #                value__regex=F('expression2')
        #            ).values('expression2', 'priorite', 'circuit__id')
        #ii_routes_dict = {}
        #pted_circuits = []
        #ttaaii in ttaaii_routes:
        #accepted_circuits.append(str(ttaaii['circuit__id']))
        #if str(ttaaii['circuit__id']) in ttaaii_routes_dict:
        #    ttaaii_routes_dict[str(ttaaii['circuit__id'])].append(ttaaii)
        #else:
        #    ttaaii_routes_dict[str(ttaaii['circuit__id'])] = [ttaaii]
        #
        #circuit in circuits:
        #if str(circuit.id) not in accepted_circuits:
        #    continue
        #ttaaii_a_router = False
        #ttaaii_routes = ttaaii_routes_dict[str(circuit.id)]
        #ttaaii_non_route =  TTAAii.objects.annotate(
        #                value=Value(message['entete'], output_field=CharField())
        #            ).filter(
        #                value__regex=F('expression2')
        #            ).exclude(circuit=circuit.id).values('expression2', 'priorite')

        #
        #if len(ttaaii_non_route) == 0:
        #    ttaaii_a_router = True
        #    message["priorite"] = ttaaii_routes[0]['priorite']
        #else:
        #    for route in ttaaii_routes:
        #        ttaaii_a_router = True
        #        message["priorite"] = route['priorite']
        #        for non_route in ttaaii_non_route:
        #            if re.search(route['expression2'],non_route['expression2']):
        #                ttaaii_a_router = False
        #                break
        #        if ttaaii_a_router:
        #            break   
        #if ttaaii_a_router:

def routage_message_solo(message, circuits, to_copie=False):
    from ttaaii.models import TTAAii
    
    ttaaii_routes = TTAAii.objects.annotate(
                        value=Value(message['entete'], output_field=CharField())
                    ).filter(
                        value__regex=F('expression2')
                    ).values('expression2', 'priorite', 'circuit__id')
    
                
    if len(ttaaii_routes) == 0:
        return
    ttaaii_routes_dict = {}
    accepted_circuits = set()
    for ttaaii in ttaaii_routes:
        accepted_circuits.add(str(ttaaii['circuit__id']))

        if str(ttaaii['circuit__id']) in ttaaii_routes_dict:
            ttaaii_routes_dict[str(ttaaii['circuit__id'])].append(ttaaii)
        else:
            ttaaii_routes_dict[str(ttaaii['circuit__id'])] = [ttaaii]
    for circuit in circuits:
        if str(circuit.id) not in accepted_circuits:
            continue
        
        ttaaii_a_router = False
        ttaaii_routes = ttaaii_routes_dict[str(circuit.id)]
        ttaaii_non_route =  TTAAii.objects.annotate(
                        value=Value(message['entete'], output_field=CharField())
                    ).filter(
                        value__regex=F('expression2')
                    ).exclude(circuit=circuit.id).values('expression2', 'priorite')
        if len(ttaaii_non_route) == 0:
            ttaaii_a_router = True
            message["priorite"] = ttaaii_routes[0]['priorite']
        else:
            for route in ttaaii_routes:
                ttaaii_a_router = True
                message["priorite"] = route['priorite']
                for non_route in ttaaii_non_route:
                    if re.search(route['expression2'],non_route['expression2']):
                        ttaaii_a_router = False
                        break
                if ttaaii_a_router:
                    break   
        if ttaaii_a_router:
            envoi_message(message, circuit, to_copie)
    
def routage_planification(message, planifications):
    from planification.serializers import PlanificationSetSerializer
    now = timezone.now()
    for planification in planifications:
        expression = planification.ttaaii.expression.replace("/",".")
        if re.search("^"+expression+"$", message['entete']) and \
           planification.prochain_envoi <= now <= planification.prochain_envoi + timedelta(minutes=5):
           message["priorite"] = planification.ttaaii.priorite
           for circuit in planification.circuits.all():
               envoi_message(message, circuit)
        if planification.prochain_envoi < now:
            try:
                data_planification = {
                    "prochain_envoi": croniter(planification.expression_cron, datetime.now()).get_next(datetime)
                }
                planification_serializer = PlanificationSetSerializer(planification, data=data_planification, partial=True)
                if planification_serializer.is_valid():
                    planification_serializer.save()
                else:
                    print(planification_serializer.errors, flush=True)
            except Exception as e:
                print(e, flush=True)

def routage_message_copie_rx(message, circuits):
    message["priorite"] = 1
    for circuit in circuits.all():
        envoi_message(message, circuit, True)

def routage_fichier(fichier, circuits, to_copie=False):
    for circuit in circuits:
        for document in circuit.documents.all():
            regex = document.nom.replace("+","\+").replace("/",".").replace("*",".*")
            if re.search("^"+regex+"$", fichier["nom"], re.IGNORECASE):
                envoi_fichier(fichier, circuit, document.priorite, to_copie)
                break

def routage_fichier_copie_rx(fichier, circuits):
    for circuit in circuits.all():
        envoi_fichier(fichier, circuit, 1, True)

def verification_message_service(message, liste_ttaaii):
    from message_service.serializers import MessageServiceSerializer
    for ttaaii in liste_ttaaii:
        #expression = ttaaii.expression.replace("/",".")
        #if re.match(expression, message['entete']):
            message_service_serializer = MessageServiceSerializer(data={"message": message["id"]})
            if message_service_serializer.is_valid():
                message_service_serializer.save()
            else:
                print(message_service_serializer.errors, flush=True)
            return

def extract_messages_before_sending(message) :
    from utils.ttaaii_type import get_type_ttaaii

    regex_entete = '(([A-Z]{2})([A-Z]{2})([0-9]{2})) [A-Z]{4} ([0-9]{6})( [A-Z]{3})?'
    pattern_regex_entete = re.compile(regex_entete)
    yesterday = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0) - timedelta(days=1)
    today = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0)
    tomorrow = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0) + timedelta(days=1)
    message_objet = None
    ttaaii_found = False
    messages = []
   
    for line in message.split('\n'):
        matcher = pattern_regex_entete.search(line)
        if matcher:
            ttaaii_found = True
            if message_objet:
                messages.append(message_objet)
            try:
                time = datetime.now().replace(day=int(matcher.group(5)[0:2]), hour=int(matcher.group(5)[2:4]), minute=int(matcher.group(5)[4:]), second=0, microsecond=0)
                if tomorrow.day == time.day:
                    time = time.replace(month=tomorrow.month, year=tomorrow.year)
                elif yesterday.day == time.day:
                    time = time.replace(month=yesterday.month, year=yesterday.year)
                elif today.day != time.day:
                    time = today
            except:
                time = today
            message_objet = {
                'binaire': get_type_ttaaii(matcher.group(2)),
                'entete': matcher.group(0),
                'contenu': "",
                'date': time,
            }
        if ttaaii_found:
            message_objet["contenu"] = message_objet["contenu"] + "\n" + line
    if message_objet:
        messages.append(message_objet)
    return messages

# def control_message_before_sending (message) :
#     msgs = extract_messages_before_sending(message)
#     for msg in msgs :
#         modified_content, errors = control_message(msg["contenu"]) 
#         if errors :
#             returned_error = {
#                 "message" : "Impossible d'envoyer un message erroné", 
#                 "erreur" : errors[0]["message_erreurs"][0],
#                 "position" : errors[0]["position"]
#             }
#             return returned_error 
#     return []

# def control_message(message) :
#     msg_match = re.search("[A-Z]{4}[0-9]{2} [A-Z]{4} ([0-9]{6})( [A-Z]{3})?", message)
#     if msg_match :
#         entete = msg_match.group(0)
#         today = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0)
#         try:
#             yesterday = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0) - timedelta(days=1)
#             tomorrow = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0) + timedelta(days=1)
#             time = datetime.now().replace(day=int(msg_match.group(1)[0:2]), hour=int(msg_match.group(1)[2:4]), minute=int(msg_match.group(1)[4:]), second=0, microsecond=0)
#             if tomorrow.day == time.day:
#                 time = time.replace(month=tomorrow.month, year=tomorrow.year)
#             elif yesterday.day == time.day:
#                 time = time.replace(month=yesterday.month, year=yesterday.year)
#             elif today.day != time.day:
#                 time = today
#         except:
#             time = None
#     return message_validator(entete, message, time)


def message_validator(entete, message, entete_date, list_ttaaii_correction, validation_avance_retard = False, non_traitement_message = True, message_original=None) :
    # Vérifie si le message reçu doit être contrôlé ou non à partir de son entête 
    # Vérifie si le message a été reçu à temps 
    # vérifie, dans le cas des messages d’observation/prévision, si le message est correct syntaxiquement et logiquement en suivant les règles de cohérence interne
    from ttaaii.models import TTAAii
    if len(list_ttaaii_correction) == 0:
        return message, [], False
    modified_content = message
    if entete_date :
        entete_date = entete_date.replace(tzinfo=None)
    regex_entete = re.search("([A-Z]{4}[0-9]{2}) ([A-Z]{4}) ([0-9]{6})( [A-Z]{3})?", entete)
    ttaaii_exists = False
    for ttaaii in list_ttaaii_correction:
        ttaaii_ttaaii = ttaaii.ttaaii.replace("/",".")
        ttaaii_cccc = ttaaii.cccc.replace("/",".")
        if regex_entete and re.match(ttaaii_ttaaii,regex_entete.group(1)) and re.match(ttaaii_cccc,regex_entete.group(2)):
            ttaaii_exists = True
            if not entete_date :
                err = {
                    "message": modified_content,
                    "message_erreurs": ["La date du message est erronée"],
                    "position": 12
                }
                return modified_content, [err], ttaaii_exists
            validation_avance_retard = None
            if ttaaii.horaires_reception:
                validation_avance_retard = True
            if validation_avance_retard:
                modified_content = format_tac(entete[:2], modified_content)
                if not regex_entete.group(4):
                    now = datetime.now()
                    if ttaaii.horaires_reception != "" :
                        horaires = ttaaii.horaires_reception.split(",")
                        if regex_entete.group(3)[2:4] + ":" + regex_entete.group(3)[4:] in horaires:
                            if entete_date - timedelta(minutes= ttaaii.delais_avance) > now:
                                err = {
                                    "message": modified_content,
                                    "message_erreurs": ["Message transmis en avance."],
                                    "position": 0
                                }
                                return modified_content, [err], ttaaii_exists
                            if entete_date + timedelta(minutes= ttaaii.delais_retard) < now:
                                if not non_traitement_message:
                                    message_original['entete'] = entete + ' RRA'
                                    try:
                                        message_original['contenu'] = message_original['contenu'].replace(
                                            entete.encode("ISO-8859-1"), 
                                            message_original['entete'].encode("ISO-8859-1")
                                        )
                                        modified_content = message_original['contenu'].decode("ISO-8859-1")
                                    except Exception as e:
                                        print("Message reçu en retard sans RRA - erreur")
                                else:
                                    err = {
                                    "message": modified_content,
                                    "message_erreurs": ["Message transmis en retard."],
                                    "position": 0
                                    }
                                    return modified_content, [err], ttaaii_exists
                        else :
                            err = {
                                    "message": modified_content,
                                    "message_erreurs": ["Message envoyé/reçu en dehors de la plage horaire allouée."],
                                    "position": 0
                                }
                            return modified_content, [err], ttaaii_exists
            if validation_avance_retard == None or ttaaii.horaires_reception == "" :
                try:
                    now = datetime.now()
                    if now - entete_date > timedelta(hours=1) or entete_date - now > timedelta(hours=1):
                        err = {
                    "message": modified_content,
                    "message_erreurs": ["La date du message est erronée"],
                    "position": 12
                        }
                        return modified_content, [err], ttaaii_exists
                except Exception as e:
                    print(e)
                    pass
    if not ttaaii_exists:
        return message, [], ttaaii_exists
    msg_type = entete[:2]
    list_err = []
    if non_traitement_message:
        # try:
        if re.match("SA|SP", msg_type) :
            # Metar
            modified_content = format_tac(msg_type, message)
            to_str = modified_content
            wrong_msgs = correct_metar_message (to_str, entete_date)
            list_err = correct_apicorrection(wrong_msgs)
            list_err = formate_metar_bulletin_update_position_V2(to_str, entete, list_err)
        elif re.match("SI|SM|SN", msg_type) :
            # SYNOP
            modified_content = format_tac(msg_type, message)
            to_str = modified_content
            if "BBXX" in to_str or "OOXX" in to_str :
                list_err = []
            else :
                formated_content = from_Synop_bulletin_to_array(entete,to_str)
                wrong_msgs = correct_synop_message (formated_content)
                list_err = correct_apicorrection(wrong_msgs)
                list_err = formate_synop_bulletin_update_positionV2(to_str, entete, list_err)

        elif re.match("WS", msg_type) :
            # SIGMET
            modified_content = format_tac(msg_type, message)
            to_str = modified_content
            list_err = correct_sigmet_message(to_str)
        elif re.match("FC|FT", msg_type):
            # TAF
            modified_content = format_tac(msg_type, message)
            to_str = modified_content
            wrong_msgs = correct_taf_message(entete, to_str,entete_date )
            list_err = correct_api_correction_taf(wrong_msgs)
            list_err = formate_taf_bulletin_update_position(to_str, entete, list_err)
        elif re.match("CS", msg_type):
            # CLIMAT
            modified_content = format_tac(msg_type, message)
            to_str = modified_content
            formated_content = from_climat_bulletin_to_array(entete,to_str)
            list_decoded , list_err =  messages_decoder_corrector_climat (formated_content)
            list_err = formate_climat_bulletin_update_position(to_str, entete, list_err)
        elif re.match("CX", msg_type):
            # AGMET
            modified_content = format_tac(msg_type, message)
            to_str = modified_content
            formated_content = from_agmet_bulletin_to_array(entete,to_str)
            list_decoded , list_err =  messages_decoder_corrector_agmet (formated_content)
            list_err = formate_agmet_bulletin_update_position(to_str, entete, list_err)
        elif re.match("US", msg_type):
            # TEMP
            modified_content = format_tac(msg_type, message)
            to_str = modified_content
            list_err = []
        else :
            # Autre type de message TAC
            list_err = []
    return modified_content, list_err, ttaaii_exists
        # except Exception as e:
        #     return message, []


def observations_validator(entete, message, entete_date):
    # Vérifie si les observations reçues sont correctes
    # Retourne une chaine contenant toutes les observations valides
    msg_type = entete[:2]
    list_err = []
    correct_msgs = []
    if not isinstance(message, str) :
        content = message.decode("ISO-8859-1")
    else :
        content = message
    try:
        if re.match("SA|SP", msg_type) :          
            wrong_msgs = correct_metar_message(content, entete_date)
            list_err = correct_apicorrection(wrong_msgs)
            for msg in list_err :
                if not msg["message_erreurs"] :
                    correct_msgs.append(msg["message"])
        elif re.match("SI|SM|SN", msg_type) :
            formated_content = from_Synop_bulletin_to_array(entete,content)
            wrong_msgs = correct_synop_message (formated_content)
            list_err = correct_apicorrection(wrong_msgs)
            for msg in list_err :
                if not msg["message_erreurs"] :
                    correct_msgs.append(msg["message"])
        elif re.match("WS", msg_type) :
            list_err = correct_sigmet_message(content)
            if not list_err :
                correct_msgs.append(content)
        elif re.match("FC|FT", msg_type):
            wrong_msgs = correct_taf_message(entete, content,entete_date )
            list_err = correct_api_correction_taf(wrong_msgs)
            for msg in list_err :
                if not msg["message_erreurs"] :
                    correct_msgs.append(msg["message"])
        elif re.match("CS", msg_type):
            formated_content = from_climat_bulletin_to_array(entete,content)
            list_decoded , list_err =  messages_decoder_corrector_climat(formated_content)
            for msg in list_decoded :
                correct_msgs.append(msg["message"])
        elif re.match("CX", msg_type):
            formated_content = from_agmet_bulletin_to_array(entete,content)
            list_decoded , list_err =  messages_decoder_corrector_agmet(formated_content)
            for msg in list_decoded :
                correct_msgs.append(msg["message"])
        elif re.match("US|UK|UL|UE", msg_type):
            correct_msgs.append(content)
        else :
            correct_msgs = []
        if correct_msgs:
            final_list_error = []
            for msg in list_err:
                final_list_error = msg['message_erreurs'] + final_list_error
            return entete + "\r\r\n" + "\n".join(correct_msgs), final_list_error
        else :
            return "", list_err
    except Exception as e:
        print('correction')
        print(e)
        return "", []

def save_observations(message) :
    # Enregistre les observations valides reçues
    # message : (dict) contenant toutes les information du message
    from compilation.compilation_all_messages import create_RR_compilation
    from observation.serializers import ObservationGetSerializer
    from alarme_observation_attendue.models import AlarmeObservationAttendue

    if message["contenu"] and not message["binaire"]:
        content = message["contenu"]
        content  = " ".join(content.split())
    else :
        content = ""
    if content == "" and not message["binaire"] :
        return 0
    data_obs = []
    if message["entete"][:2] in ["SA", "SP"] :
        if "METAR" in content or "SPECI" in content:
            pos = re.search("METAR|SPECI", content).span()[0]
            content = content[pos:]
            msgs_match = re.finditer("((METAR|SPECI) )?(COR )?([A-Z]{4})[^=]*=", content)
            common_header = ""
            for msg in msgs_match :
                station = msg.group(4)
                if msg.group(1) and msg.group(1) != "" :
                    common_header = msg.group(1)
                    content = msg.group(0)
                else :
                    content = common_header + msg.group(0)

                data_obs.append({
                    "station": station,
                    "entete": message["entete"],
                    "type_message": message["entete"][:2] ,
                    "date": message["date"] ,
                    "contenu": content,
                    "binaire": message["binaire"],
                })            
    elif message["entete"][:2] in ["SI", "SM", "SN"] :
        if "AAXX" in content :
            pos = re.search("AAXX", content).span()[0]
            content = content[pos:]
            msgs_match = re.finditer("((AAXX) [0-9]{5} )?([0-9]{5})[^=]*=", content)
            common_header = ""
            for msg in msgs_match :
                station = msg.group(3)
                if msg.group(1) and msg.group(1) != "" :
                    common_header = msg.group(1)
                    content = msg.group(0)
                else :
                    content = common_header + msg.group(0)
                data_obs.append({
                    "station": station,
                    "entete": message["entete"],
                    "type_message": message["entete"][:2],
                    "date": message["date"] ,
                    "contenu": content,
                    "binaire": message["binaire"],
                })
        else :
            msgs_match = re.finditer("((BBXX|OOXX) )?([A-Z0-9]+) [0-9]{5} [0-9]{5}[^=]*=", content)
            common_header = "BBXX"
            if msgs_match :
                for msg in msgs_match :
                    station = msg.group(3)
                    if msg.group(1) and msg.group(1) != "" :
                        common_header = msg.group(1)
                        content = msg.group(0)
                    else :
                        content = common_header + msg.group(0)
                    data_obs.append({
                        "station": station,
                        "entete": message["entete"],
                        "type_message": message["entete"][:2],
                        "date": message["date"] ,
                        "contenu": content,
                        "binaire":message["binaire"],
                    })            
    elif message["entete"][:2] == "CS" :
        if "CLIMAT" in content :
            pos = re.search("CLIMAT", content).span()[0]
            content = content[pos:]
            msgs_match = re.finditer("((CLIMAT) [0-9]{5} )?([0-9]{5})[^=]*=",content)
            common_header = ""
            for msg in msgs_match :
                station = msg.group(3)
                if msg.group(1) and msg.group(1) != "" :
                    common_header = msg.group(1)
                    content = msg.group(0)
                else :
                    content = common_header + msg.group(0)
                data_obs.append({
                    "station": station,
                    "entete": message["entete"],
                    "type_message": message["entete"][:2],
                    "date": message["date"] ,
                    "contenu": content,
                    "binaire":message["binaire"],
                })
    elif message["entete"][:2] == "CX":
        if "AGMET" in content :
            pos = re.search("AGMET", content).span()[0]
            content = content[pos:]
            msgs_match = re.finditer("((AGMET) [0-9]{5} )?([0-9]{5})[^=]*=",content)
            common_header = ""
            for msg in msgs_match :
                station = msg.group(3)
                if msg.group(1) and msg.group(1) != "" :
                    common_header = msg.group(1)
                    content = msg.group(0)
                else :
                    content = common_header + msg.group(0)
                data_obs.append({
                    "station": station,
                    "entete": message["entete"],
                    "type_message": message["entete"][:2],
                    "date": message["date"] ,
                    "contenu": content,
                    "binaire":message["binaire"],
                })            
    elif message["entete"][:2] in ["WS", "WV", "WC"] :
        msgs_match = re.finditer(".*(([A-Z]{4}) SIGMET[^=]*=)", content)
        for msg in msgs_match :
            station = msg.group(2)
            content = msg.group(1)
            data_obs.append({
                "station": station,
                "entete": message["entete"],
                "type_message": message["entete"][:2],
                "date": message["date"] ,
                "contenu": content,
                "binaire":message["binaire"],
            })
           
    elif message["entete"][:2] in ["FC", "FT"] :
        msgs_match = re.finditer("TAF( AMD| COR)? ([A-Z]{4})[^=]*=", content)
        for msg in msgs_match :
            station = msg.group(2)
            content = msg.group(0)
            data_obs.append({
                "station": station,
                "entete": message["entete"],
                "type_message": message["entete"][:2],
                "date": message["date"] ,
                "contenu": content,
                "binaire":message["binaire"],
            })            
    elif message["entete"][:2] in ["US", "UK", "UL","UE"]:
        msgs_match = re.finditer("(TT|UU|XX|II)(AA|BB|CC|DD) [0-9/]{5} ([0-9]{5})[^=]*=", content)
        for msg in msgs_match :
            station = msg.group(3)
            content = msg.group(0)
            data_obs.append({
                "station": station,
                "entete": message["entete"],
                "type_message": message["entete"][:2],
                "date": message["date"] ,
                "contenu": content,
                "binaire":message["binaire"],
            })
    elif message["entete"][:2] in ["IS", "IU","LA", "LS"] :
        station_regex = re.search("[A-Z]{4}[0-9]{2} ([A-Z]{4}) [0-9]{6}", message["entete"])
        if station_regex :
            station = station_regex.group(1)
        else :
            station = "////" 
        data_obs.append({
                "station": station,
                "entete": message["entete"],
                "type_message": message["entete"][:2],
                "date": message["date"] ,
                "contenu": "",
                "binaire":message["binaire"],
                "chemin_fichier":message["chemin_fichier"],
            })      
    else:
        return 0    
    data_obs_serializer = ObservationGetSerializer(data=data_obs, many=True)
    if data_obs_serializer.is_valid():
        data_obs_serializer.save()
        matcher = re.search("[A-Z]{4}[0-9]{2} [A-Z]{4} [0-9]{6}( (RR|CC|AA)[A-Z])", message["entete"])
        if not matcher:
            create_RR_compilation_thread = threading.Thread(target=create_RR_compilation, args=(None,True,message))
            create_RR_compilation_thread.start()
        for observation in data_obs_serializer.data:
            AlarmeObservationAttendue.objects.filter(date=observation["date"],type_message=observation["type_message"], station__contains=observation["station"]).update(recu=True, acquitte=True)
    else :
        print(data_obs_serializer.errors)

def ajout_alerte_station(messages):
    from configuration_alerte_station.models import ConfigurationAlerteStation
    from alerte_station.serializers import AlerteStationSetSerializer
    configurations_alertes_station = ConfigurationAlerteStation.objects.select_related("ttaaii","user").all()
    compiled_regex = {}
    alertes = []
    for message in messages:
        for configuration_alerte_station in configurations_alertes_station:
            expression = configuration_alerte_station.ttaaii.expression.replace("/",".")
            if "^"+expression+"$" not in compiled_regex:
                compiled_regex["^"+expression+"$"] = re.compile("^"+expression+"$")
            if compiled_regex["^"+expression+"$"].search( message['entete']):
                alertes.append({
                "user": str(configuration_alerte_station.user.id),
                "message": message["id"],
            })
    serializer = AlerteStationSetSerializer(data=alertes, many=True)
    if serializer.is_valid():
        serializer.save()
    else:
        print(serializer.errors, flush=True)

def api_control_production(message):
    requests.post("https://ametcontrole.meteo.dz/api/message/messageapi", message)
