from django.db.models import Count, Q, Sum, F, Prefetch
from django.db.models.functions import TruncHour, ExtractHour
from datetime import datetime, timedelta, timezone as tz

def calcul_statistiques_messages():
    from circuit.models import Circuit
    from statistique_message.serializers import StatistiqueMessageSetSerializer
    date_debut = (datetime.now() - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=tz.utc)
    date_fin = date_debut.replace(hour=23, minute=59, second=59, microsecond=999999, tzinfo=tz.utc)
    circuit_list = Circuit.objects.all()
    statistiques = []
    circuit_ids = circuit_list.values_list("id")
    reception_count = Circuit.objects.filter(id__in=circuit_ids).values('id',
        'entetemessage__type_message'
    ).annotate(
        reception_count=Count(
            'entetemessage__type_message',
            filter=Q(entetemessage__created_at__isnull=False, entetemessage__created_at__range=(date_debut, date_fin))
        )
    ).order_by(
        "id"
    )
    transmission_count = Circuit.objects.filter(id__in=circuit_ids).values('id',
        'transmissionmessage__message__type_message'
    ).annotate(
        transmission_count=Count(
            'transmissionmessage__message__type_message',
            filter=Q(transmissionmessage__date_transmission__isnull=False, 
            transmissionmessage__date_transmission__range=(date_debut, date_fin)))
    )
    circuit_message_duplique = Circuit.objects.filter(id__in=circuit_ids).values(
        'id',
    ).annotate(
        duplique=Count("entetemessage__duplique",
            filter=Q(entetemessage__created_at__isnull=False, entetemessage__created_at__range=(date_debut, date_fin), entetemessage__duplique=True)
        )
    )
    circuit_message_corrige = Circuit.objects.filter(id__in=circuit_ids).values(
        'id',
    ).annotate(
        corrige=Count("entetemessage__corrige",
            filter=Q(entetemessage__created_at__isnull=False, entetemessage__created_at__range=(date_debut, date_fin), entetemessage__corrige=True)
        )
    )
    taille_moyenne_reception = Circuit.objects.filter(id__in=circuit_ids).values(
        'id',
    ).annotate(
        moyenne_reception=Sum("entetemessage__taille",
            filter=Q(entetemessage__created_at__isnull=False, entetemessage__created_at__range=(date_debut, date_fin))
        )
    )
    taille_moyenne_transmission = Circuit.objects.filter(id__in=circuit_ids).values(
        'id',
    ).annotate(
        moyenne_transmission=Sum(
            'transmissionmessage__message__taille',
            filter=Q(transmissionmessage__date_transmission__isnull=False, 
            transmissionmessage__date_transmission__range=(date_debut, date_fin))
        )
    )
    circuits = { 
        circuit.id: {
            "reception": {"text": 0,"fichier": 0, "grib": 0, "bufr/t4": 0},
            "transmission": {"text": 0,"fichier": 0, "grib": 0, "bufr/t4": 0},
        } for circuit in circuit_list
    }
    for reception in reception_count:
        circuits[reception["id"]]["reception"][reception["entetemessage__type_message"]] = reception["reception_count"]
    for transmission in transmission_count:
        circuits[transmission["id"]]["transmission"][transmission["transmissionmessage__message__type_message"]] = transmission["transmission_count"]
    for duplique in circuit_message_duplique:
        circuits[duplique["id"]]["duplique"] = duplique["duplique"]
    for corrige in circuit_message_corrige:
        circuits[corrige["id"]]["corrige"] = corrige["corrige"]
    for moyenne_reception in taille_moyenne_reception:
        if moyenne_reception["moyenne_reception"]:
            circuits[moyenne_reception["id"]]["taille_moyenne_rx"] = moyenne_reception["moyenne_reception"] / (circuits[moyenne_reception["id"]]["reception"]["text"] + circuits[moyenne_reception["id"]]["reception"]["grib"] + circuits[moyenne_reception["id"]]["reception"]["bufr/t4"] + circuits[moyenne_reception["id"]]["reception"]["fichier"])
        else:
            circuits[moyenne_reception["id"]]["taille_moyenne_rx"] = 0
    for moyenne_transmission in taille_moyenne_transmission:
        if moyenne_transmission["moyenne_transmission"]:
            circuits[moyenne_transmission["id"]]["taille_moyenne_tx"] = moyenne_transmission["moyenne_transmission"] / (circuits[moyenne_transmission["id"]]["transmission"]["text"] + circuits[moyenne_transmission["id"]]["transmission"]["grib"] + circuits[moyenne_transmission["id"]]["transmission"]["bufr/t4"] + circuits[moyenne_transmission["id"]]["transmission"]["fichier"])
        else:
            circuits[moyenne_transmission["id"]]["taille_moyenne_tx"] = 0
    for circuit in circuits.keys():
        statistiques.append({
            "circuit": circuit,
            "reception": circuits[circuit]["reception"]["text"] + circuits[circuit]["reception"]["grib"] + circuits[circuit]["reception"]["bufr/t4"] + circuits[circuit]["reception"]["fichier"],
            "rx_alpha": circuits[circuit]["reception"]["text"],
            "rx_grib": circuits[circuit]["reception"]["grib"],
            "rx_bufr_t4": circuits[circuit]["reception"]["bufr/t4"],
            "rx_fichier": circuits[circuit]["reception"]["fichier"],
            "transmission":circuits[circuit]["transmission"]["text"] + circuits[circuit]["transmission"]["grib"] + circuits[circuit]["transmission"]["bufr/t4"] + circuits[circuit]["transmission"]["fichier"],
            "tx_alpha": circuits[circuit]["transmission"]["text"] ,
            "tx_grib": circuits[circuit]["transmission"]["grib"],
            "tx_bufr_t4": circuits[circuit]["transmission"]["bufr/t4"],
            "tx_fichier": circuits[circuit]["transmission"]["fichier"],
            "duplique": circuits[circuit]["duplique"],
            "corrige": circuits[circuit]["corrige"],
            "taille_moyenne_rx": circuits[circuit]["taille_moyenne_rx"],
            "taille_moyenne_tx": circuits[circuit]["taille_moyenne_tx"],
            "created_at": date_debut
        })
    statistique_message_serializer = StatistiqueMessageSetSerializer(data=statistiques, many=True)
    if statistique_message_serializer.is_valid():
        statistique_message_serializer.save()
    else:
        print(statistique_message_serializer.errors)

def calcul_statistiques_voies():
    from circuit.models import Circuit
    from statistique_voie.serializers import StatistiqueVoieSetSerializer

    date_debut = (datetime.now() - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=tz.utc)
    date_fin = date_debut.replace(hour=23, minute=59, second=59, microsecond=999999, tzinfo=tz.utc)
    circuit_list = Circuit.objects.all()
    statistiques = []
    circuit_ids = circuit_list.values_list("id")
    tx_count_per_hour = Circuit.objects.filter(
        id__in=circuit_ids
    ).annotate(
        hour=TruncHour(
            "transmissionmessage__date_transmission"
        ),
    ).filter(
        hour__range=(
            date_debut,
            date_fin
        )
    ).annotate(
        tx_car=Sum('transmissionmessage__message__taille')
    ).values(
        "id",
        "hour",
        "tx_car"
    ).order_by(
        "id",
        "hour"
    )
    rx_count_per_hour = Circuit.objects.filter(
        id__in=circuit_ids
    ).annotate(
        hour=TruncHour(
            "entetemessage__created_at"
        ),
    ).filter(
        hour__range=(
            date_debut,
            date_fin
        )
    ).annotate(
        rx_car=Sum('entetemessage__taille')
    ).values(
        "id",
        "hour",
        "rx_car"
    ).order_by(
        "id",
        "hour"
    )
    rx_on_count = Circuit.objects.filter(
        id__in=circuit_ids
    ).annotate(
        rx_on=Count(
            "historiqueactivitecircuit__etat_reception",
            filter=Q(historiqueactivitecircuit__created_at__range=(date_debut,date_fin))&(Q(historiqueactivitecircuit__etat_reception="on")|Q(historiqueactivitecircuit__etat_reception="active"))
        ),
    ).values(
        "id",
        "rx_on"
    ).order_by(
        "id"
    )
    rx_off_count = Circuit.objects.filter(
        id__in=circuit_ids
    ).annotate(
        rx_off=Count(
            "historiqueactivitecircuit__etat_reception",
            filter=Q(historiqueactivitecircuit__created_at__range=(date_debut,date_fin))&(Q(historiqueactivitecircuit__etat_reception="off")|Q(historiqueactivitecircuit__etat_reception="desactive"))
        ),
    ).values(
        "id",
        "rx_off"
    ).order_by(
        "id"
    )
    tx_on_count = Circuit.objects.filter(
        id__in=circuit_ids
    ).annotate(
        tx_on=Count(
            "historiqueactivitecircuit__etat_transmission",
            filter=Q(historiqueactivitecircuit__created_at__range=(date_debut,date_fin))&(Q(historiqueactivitecircuit__etat_transmission="on")|Q(historiqueactivitecircuit__etat_transmission="active"))
        ),
    ).values(
        "id",
        "tx_on"
    ).order_by(
        "id"
    )
    tx_off_count = Circuit.objects.filter(
        id__in=circuit_ids
    ).annotate(
        tx_off=Count(
            "historiqueactivitecircuit__etat_transmission",
            filter=Q(historiqueactivitecircuit__created_at__range=(date_debut,date_fin))&(Q(historiqueactivitecircuit__etat_transmission="off")|Q(historiqueactivitecircuit__etat_transmission="desactive")|Q(historiqueactivitecircuit__etat_transmission="deroute"))
        ),
    ).values(
        "id",
        "tx_off"
    ).order_by(
        "id"
    )
    circuits = { 
        circuit.id: {
            "rx_pret":0,
            "rx_cars":0,
            "pic_rx_heure": None,
            "pic_rx_cars":0,
            "tx_pret":0,
            "tx_cars":0,
            "pic_tx_heure": None,
            "pic_tx_cars":0,
        } for circuit in circuit_list
    }
    for rx_on, rx_off, tx_on, tx_off in zip(rx_on_count, rx_off_count, tx_on_count, tx_off_count):
        if rx_on["rx_on"] != 0 or rx_off["rx_off"] !=0:  
            circuits[rx_on["id"]]["rx_pret"] = rx_on["rx_on"] / (rx_on["rx_on"] + rx_off["rx_off"])
        else:
            circuits[rx_on["id"]]["rx_pret"] = 0
        if tx_on["tx_on"] != 0 or tx_off["tx_off"] !=0:  
            circuits[tx_on["id"]]["tx_pret"] = tx_on["tx_on"] / (tx_on["tx_on"] + tx_off["tx_off"])
        else:
            circuits[tx_on["id"]]["tx_pret"] = 0
    for rx_per_hour in rx_count_per_hour:
        circuits[rx_per_hour["id"]]["rx_cars"] = circuits[rx_per_hour["id"]]["rx_cars"] + rx_per_hour["rx_car"]
        if circuits[rx_per_hour["id"]]["pic_rx_cars"] < rx_per_hour["rx_car"]:
            circuits[rx_per_hour["id"]]["pic_rx_cars"] = rx_per_hour["rx_car"]
            circuits[rx_per_hour["id"]]["pic_rx_heure"] = rx_per_hour["hour"]
    for tx_per_hour in tx_count_per_hour:
        circuits[tx_per_hour["id"]]["tx_cars"] = circuits[tx_per_hour["id"]]["tx_cars"] + tx_per_hour["tx_car"]
        if circuits[tx_per_hour["id"]]["pic_tx_cars"] < tx_per_hour["tx_car"]:
            circuits[tx_per_hour["id"]]["pic_tx_cars"] = tx_per_hour["tx_car"]
            circuits[tx_per_hour["id"]]["pic_tx_heure"] = tx_per_hour["hour"]
    for circuit in circuits.keys():
        statistiques.append({
            "circuit": circuit,
            "rx_pret": circuits[circuit]["rx_pret"] * 100,
            "rx_cars": circuits[circuit]["rx_cars"],
            "pic_rx_heure": circuits[circuit]["pic_rx_heure"],
            "pic_rx_cars": circuits[circuit]["pic_rx_cars"],
            "tx_pret": circuits[circuit]["tx_pret"] * 100,
            "tx_cars": circuits[circuit]["tx_cars"],
            "pic_tx_heure": circuits[circuit]["pic_tx_heure"],
            "pic_tx_cars": circuits[circuit]["pic_tx_cars"],
            "created_at": date_debut
        })
    statistique_voie_serializer = StatistiqueVoieSetSerializer(data=statistiques, many=True)
    if statistique_voie_serializer.is_valid():
        statistique_voie_serializer.save()
    else:
        print(statistique_voie_serializer.errors)

def calcul_statistiques_panne():
    from circuit.models import Circuit
    from historique_activite_circuit.models import HistoriqueActiviteCircuit
    from statistique_panne.serializers import StatistiquePanneSetSerializer

    date_debut = (datetime.now() - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=tz.utc)
    date_fin = date_debut.replace(hour=23, minute=59, second=59, microsecond=999999, tzinfo=tz.utc)
    circuit_list = Circuit.objects.all()
    statistiques = []
    circuit_ids = circuit_list.values_list("id")
    circuits = Circuit.objects.filter(
        id__in=circuit_ids
    ).prefetch_related(
        Prefetch(
            "historiqueactivitecircuit_set",
            queryset=HistoriqueActiviteCircuit.objects.filter(created_at__range=(date_debut,date_fin)).order_by("created_at"),
            to_attr="historiques_activite_circuit")
    )
    for circuit in circuits:
        etat_rx = {}
        etat_tx = {}
        for historique_activite_circuit in circuit.historiques_activite_circuit:
            if not etat_rx and (historique_activite_circuit.etat_reception == "off" or historique_activite_circuit.etat_reception == "desactive"):
                etat_rx = {
                    "direction": "Rx",
                    "raison": historique_activite_circuit.etat_reception,
                    "debut": historique_activite_circuit.created_at
                }
            if not etat_tx and (historique_activite_circuit.etat_transmission == "off" or historique_activite_circuit.etat_transmission == "desactive" or historique_activite_circuit.etat_transmission == "deroute"):
                etat_tx = {
                    "direction": "Tx",
                    "raison": historique_activite_circuit.etat_transmission,
                    "debut": historique_activite_circuit.created_at
                }
            if etat_rx and (historique_activite_circuit.etat_reception == "on" or historique_activite_circuit.etat_reception == "actif"):
                etat_rx["fin"] = historique_activite_circuit.created_at
                etat_rx["duree"] = round((etat_rx["fin"] - etat_rx["debut"]).total_seconds())
                statistiques.append({
                    "circuit": circuit.id,
                    "created_at": date_debut,
                    **etat_rx
                })
                etat_rx = {}
            if etat_tx and (historique_activite_circuit.etat_transmission == "on" or historique_activite_circuit.etat_transmission == "actif"):
                etat_tx["fin"] = historique_activite_circuit.created_at
                etat_tx["duree"] = round((etat_tx["fin"] - etat_tx["debut"]).total_seconds())
                statistiques.append({
                    "circuit": circuit.id,
                    "created_at": date_debut,
                    **etat_tx
                })
                etat_tx = {}
    statistique_panne_serializer = StatistiquePanneSetSerializer(data=statistiques, many=True)
    if statistique_panne_serializer.is_valid():
        statistique_panne_serializer.save()
    else:
        print(statistique_panne_serializer.errors)

def calcul_statistiques_horaire():
    from circuit.models import Circuit
    from statistique_horaire.serializers import StatistiqueHoraireSetSerializer

    date_debut = (datetime.now() - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=tz.utc)
    date_fin = date_debut.replace(hour=23, minute=59, second=59, microsecond=999999, tzinfo=tz.utc)
    circuit_list = Circuit.objects.all()
    statistiques = []
    emptyTableHoraire = {}
    circuitDict = {}
    circuit_ids = circuit_list.values_list("id")
    resultatRec = Circuit.objects.filter(
        id__in=circuit_ids,
        entetemessage__created_at__range=(
            date_debut,
            date_fin
        )
    ).annotate(
        hour=ExtractHour(
            "entetemessage__created_at"
        ),
    ).annotate(
        count=Count('hour')
        ).values(
        "nom",
        "hour",
        "id",
        "count"
    ).order_by(
        "nom",
        "hour"
    )
    for resltrec in resultatRec:
        if str(resltrec['id']) not in circuitDict:
            circuitDict[str(resltrec['id'])] = {}
        if resltrec['hour'] == 23:
            t = 0
        else:
            t = resltrec['hour'] + 1
        circuitDict[str(resltrec['id'])]['rx_'+(str(resltrec['hour'])).zfill(2)+"_"+(str(t)).zfill(2)]  = resltrec['count']
    resultatTrans = Circuit.objects.filter(
        id__in=circuit_ids,
        transmissionmessage__date_transmission__range=(
            date_debut,
            date_fin
        )
    ).annotate(
        hour=ExtractHour(
            "transmissionmessage__date_transmission"
        ),
    ).annotate(
        count=Count('hour')
        ).values(
        "nom",
        "hour",
        "id",
        "count"
    ).order_by(
        "nom",
        "hour"
    )
    for reslttrans in resultatTrans:
        if str(reslttrans['id']) not in circuitDict:
            circuitDict[str(reslttrans['id'])] = {}
        if reslttrans['hour'] == 23:
            t = 0
        else:
            t = reslttrans['hour'] + 1
        circuitDict[str(reslttrans['id'])]['tx_'+(str(reslttrans['hour'])).zfill(2)+"_"+(str(t)).zfill(2)] = reslttrans['count']
    for n in range(24):
        if n == 23:
            t = 0
        else:
            t = n+1
        emptyTableHoraire['tx_'+(str(n)).zfill(2)+"_"+(str(t)).zfill(2)] = 0
        emptyTableHoraire['rx_'+(str(n)).zfill(2)+"_"+(str(t)).zfill(2)] = 0
    for circuit in circuit_list:
        tablehoraires = {}
        if str(circuit.id) in circuitDict:
            tablehoraires = circuitDict[str(circuit.id)]
            for rxtx in emptyTableHoraire:
                if rxtx not in tablehoraires:
                    tablehoraires[rxtx] = 0
        else:
            tablehoraires = emptyTableHoraire
        statistiques.append(
            {
                "circuit":circuit.id,
                "horaire_rx": [value for key, value in tablehoraires.items() if 'rx' in key],
                "horaire_tx": [value for key, value in tablehoraires.items() if 'tx' in key],
                "created_at": date_debut
            }
        )
    statistique_horaire_serializer = StatistiqueHoraireSetSerializer(data=statistiques, many=True)
    if statistique_horaire_serializer.is_valid():
        statistique_horaire_serializer.save()
    else:
        print(statistique_horaire_serializer.errors)
