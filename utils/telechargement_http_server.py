from django.db.models import Prefetch
from django.utils import timezone
from ametcom2_backend.settings import FICHIER_RECPETION
from utils.traitement_messages import traitement_messages
from croniter import croniter
from datetime import datetime
import itertools, requests, re, threading, concurrent.futures as cf
from utils.extracteur_message import extraire

def server_telechargement_http():
    from circuit.models import Circuit
    from voie_telechargement_http.models import VoieTelechargementHTTP
    from lien.models import Lien
    from parametre.models import Parametre
    from voie_email.models import VoieEmail
    
    voies_telechargement_http = VoieTelechargementHTTP.objects.exclude(circuit__etat_reception="desactive")\
                                .prefetch_related(Prefetch('lien_set',queryset=Lien.objects.all()\
                                .prefetch_related(Prefetch('parametre_set',queryset=Parametre.objects.all().order_by('ordre')
                                , to_attr='parametres')), to_attr='liens'))\
                                .select_related('circuit').prefetch_related(
                                    Prefetch(
                                        "circuit__copie_rx",
                                        queryset=Circuit.objects.all().prefetch_related(
                                            Prefetch("voieftp", to_attr="voie_ftp"),
                                            Prefetch("voiehttp", to_attr="voie_http"),
                                            Prefetch("voiesocket", to_attr="voie_socket"),
                                            Prefetch("voieemail", queryset=VoieEmail.objects.all().prefetch_related(
                                                Prefetch("contactemail_set", to_attr="emails")),
                                                to_attr="voie_email"
                                            )
                                        ),
                                    )
                                )
    with cf.ThreadPoolExecutor(max_workers=12) as executor:
        executor.map(thread_telechargement_http, voies_telechargement_http)

def thread_telechargement_http(*args):
    from lien.serializers import LienSerializer
    from circuit.serializers import CircuitSetSerializer
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer

    voie_telechargement_http = args[0]
    circuit = voie_telechargement_http.circuit
    for lien in voie_telechargement_http.liens:
        if lien.next_iter <= timezone.now():
            #telechargement_http(lien, circuit)
            thread_telechargement_http = threading.Thread(target=telechargement_http, args=(lien, voie_telechargement_http))
            thread_telechargement_http.start()
            try:
                data_lien = {
                    "next_iter": croniter(lien.expression_cron, timezone.now()).get_next(datetime)
                }
                lien_serializer = LienSerializer(lien, data=data_lien, partial=True)
                if lien_serializer.is_valid():
                    lien_serializer.save()
                else:
                    print(lien_serializer.errors, flush=True)
            except Exception as e:
                print("Server telechargement HTTP erreur croniter\n", e, flush=True)
    circuit.etat_reception = "on"
    circuit.save(update_fields=["etat_reception"])
    data_historique_activite = {
        "circuit": circuit.id,
        "etat_transmission": circuit.etat_transmission,
        "etat_reception": "on"
    }
    historique_activite_circuit_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique_activite)
    if historique_activite_circuit_serializer.is_valid():
        historique_activite_circuit_serializer.save()
    else:
        print(historique_activite_circuit_serializer.errors, flush=True)

def telechargement_http(lien, voie_telechargement_http):
    from circuit.serializers import CircuitSetSerializer
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer

    cles = [parametre.cle for parametre in lien.parametres]
    valeurs = []
    circuit = voie_telechargement_http.circuit
    wifs = voie_telechargement_http.wifs
    try:
        lien_compose = ""
        for parametre in lien.parametres:
            lien_compose = lien_compose + "{" + parametre.cle + "}"
            if parametre.type_parametre != 'date':
                valeurs.append(parametre.valeur.split(','))
            elif parametre.type_parametre == 'date':
                valeurs.append([datetime.now(tz=timezone.utc).strftime(parametre.valeur)])
        combinaisons = set(itertools.product(*valeurs))
        liens = []
        for combinaison in combinaisons:
            lien_final = lien_compose
            for num, key in enumerate(cles):
                lien_final = lien_final.replace('{'+ key +'}', combinaison[num])
            liens.append(lien_final)
        for lien_final in liens:
            try:
                r = requests.get(lien_final, stream=True)
                if r.status_code == 200:
                    message_recu = r.content
                    if 'Content-Disposition' in r.headers:
                        matcher = re.search(r'filename=(.+)', r.headers['Content-Disposition'])
                        if matcher:
                            file_name = matcher.group(1)
                            file_name = file_name.replace('"','')
                            file_name = file_name.strip()
                        else:
                            file_name = lien_final.split('/')[-1]
                    else:
                        file_name = lien_final.split('/')[-1]
                    if wifs:
                        messages = extraire(message_recu, circuit)
                        if len(messages) == 0:
                            splitted = file_name.encode('ISO-8859-1').split(b'.')[0].split(b'_')
                            TTAAiiCCCC = splitted[2] + b' ' + splitted[3] + b' ' + splitted[0][-2:] + splitted[1] + b"\r\r\n"
                            message_recu = TTAAiiCCCC + message_recu
                    with open(FICHIER_RECPETION + file_name,'wb') as input_file:
                        input_file.write(message_recu)
                    thread_traitement_message = threading.Thread(target=traitement_messages, args=(message_recu, circuit, FICHIER_RECPETION + file_name))
                    thread_traitement_message.start()
                    circuit.date_derniere_reception = timezone.now()
                    circuit.etat_reception = "actif"
                    circuit.save(update_fields=["date_derniere_reception", "etat_reception"])
                    data_historique_activite = {
                        "circuit": circuit.id,
                        "etat_transmission": circuit.etat_transmission,
                        "etat_reception": "actif"
                    }
                    historique_activite_circuit_serializer = HistoriqueActiviteCircuitSerializer(data=data_historique_activite)
                    if historique_activite_circuit_serializer.is_valid():
                        historique_activite_circuit_serializer.save()
                    else:
                        print(historique_activite_circuit_serializer.errors, flush=True)
            except Exception as e:
                print(e, flush=True)
    except Exception as e:
        print(e, flush=True)
    
