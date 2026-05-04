from django.db.models import Prefetch
from django.utils import timezone
from ametcom2_backend.settings import FICHIER_RECPETION
from utils.traitement_messages import traitement_messages
from datetime import datetime, timedelta
import concurrent.futures as cf, threading
import xml.etree.ElementTree as ET
import requests

#APPLICATION_ID = 'V2R6amZ5eHhmZVhoQ3pyaTA1WG55Qm9mMmpBYTp2cHBSamZfTXZhVmFoNjNfOUNZVm9qOWlBWVVh'

class Client(object):
    def __init__(self, application_id):
        self.session = requests.Session()
        self.application_id = application_id
        self.token_url = "https://portail-api.meteofrance.fr/token"

    def request(self, method, url, **kwargs):
        if 'Authorization' not in self.session.headers:
            self.obtain_token()
        response = self.session.request(method, url, **kwargs)
        if self.token_has_expired(response):
            self.obtain_token()
            response = self.session.request(method, url, **kwargs)
        return response
    
    def token_has_expired(self, response):
        status = response.status_code
        content_type = response.headers['Content-Type']
        repJson = response.text
        if status == 401 and 'application/json' in content_type:
            repJson = response.text
            if 'Invalid JWT token' in repJson['description']:
                return True
        return False

    def obtain_token(self):
        data = {'grant_type': 'client_credentials'}
        headers = {'Authorization': 'Basic ' + self.application_id}
        access_token_response = requests.post(self.token_url, data=data, verify=False, allow_redirects=False, headers=headers)
        token = access_token_response.json()['access_token']
        self.session.headers.update({'Authorization': 'Bearer %s' % token})

def server_telechargement_mf():
    from circuit.models import Circuit
    from voie_telechargement_mf.models import VoieTelechargementMf
    from voie_email.models import VoieEmail
    voies_telechargement_mf = VoieTelechargementMf.objects.exclude(circuit__etat_reception="desactive").select_related("circuit").prefetch_related(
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
    with cf.ThreadPoolExecutor(max_workers=2) as executor:
        executor.map(thread_telechargement_mf, voies_telechargement_mf)

def thread_telechargement_mf(*args):
    from historique_activite_circuit.serializers import HistoriqueActiviteCircuitSerializer
    voie_telechargement_mf = args[0]
    circuit = voie_telechargement_mf.circuit
    modeles = []
    reseaux = []
    if voie_telechargement_mf.arpege01:
        modeles.append('arpege/1.0/wcs/MF-NWP-GLOBAL-ARPEGE-01-EUROPE-WCS')
    if voie_telechargement_mf.mfwam01:
        modeles.append('wavesmodels/1.0/wcs/MF-NWP-GLOBAL-MFWAM-01-EUROPE-WCS')
    
    if voie_telechargement_mf.reseau00:
        reseaux.append(0)
    if voie_telechargement_mf.reseau06:
        reseaux.append(6)
    if voie_telechargement_mf.reseau12:
        reseaux.append(12)
    if voie_telechargement_mf.reseau18:
        reseaux.append(18)
    for modele in modeles:
        client = Client(voie_telechargement_mf.application_id)
        client.session.headers.update({'Accept': 'application/json'})
        response = client.request('GET', f'https://public-api.meteofrance.fr/public/{modele}/GetCapabilities?service=WCS&version=2.0.1&language=eng', verify=False)
        coverage_time_found = False
        if response.status_code == 200:
            root = ET.fromstring(response.content)
            namespace = {'wcs': 'http://www.opengis.net/wcs/2.0'}
            coverage_ids = root.findall('.//wcs:CoverageId', namespace)
            coverage_id_list = [{'name': coverage_id.text, 'time': coverage_id.text.split('___')[1].replace('.', ':')} for coverage_id in coverage_ids]
            if modele.startswith('arpege'):
                prochain_reseau = voie_telechargement_mf.prochain_reseau_arpege01
            else:
                prochain_reseau = voie_telechargement_mf.prochain_reseau_mfwam01
            for coverage in coverage_id_list:
                if coverage["time"] == prochain_reseau.strftime("%Y-%m-%dT%H:%M:%SZ"):
                    coverage_time_found = True
                    lien_coverage = f'https://public-api.meteofrance.fr/public/{modele}/DescribeCoverage?service=WCS&version=2.0.1&coverageID={coverage["name"]}'
                    response = client.request('GET', lien_coverage, verify=False)
                    if response.status_code == 200:
                        root = ET.fromstring(response.content)
                        namespace = {'wcs': 'http://www.opengis.net/wcs/2.0', 'gml': 'http://www.opengis.net/gml/3.2'}
                        begin_position = root.findall('.//gml:beginPosition', namespace)[0].text
                        end_position = root.findall('.//gml:endPosition', namespace)[0].text
                        actualDate = datetime.strptime(begin_position, '%Y-%m-%dT%H:%M:%SZ')
                        end_date = datetime.strptime(end_position, '%Y-%m-%dT%H:%M:%SZ')
                        while actualDate != end_date + timedelta(hours=1):
                            actual_date_string = actualDate.strftime("%Y-%m-%dT%H:%M:%SZ")
                            lien_time = f'https://public-api.meteofrance.fr/public/{modele}/GetCoverage?service=WCS&version=2.0.1&coverageid={coverage["name"]}&subset=time({actual_date_string})&format=application/wmo-grib'
                            response = client.request('GET', lien_time, verify=False)
                            if response.status_code == 200:
                                circuit.date_derniere_reception = timezone.now()
                                circuit.etat_reception = "actif"
                                circuit.save(update_fields=["date_derniere_reception", "etat_reception"])
                                chemin = FICHIER_RECPETION + coverage["name"] + "_" + actual_date_string
                                with open(chemin, "wb") as output:
                                    message_recu = response.content
                                    output.write(message_recu)
                                thread_traitement_message = threading.Thread(target=traitement_messages, args=(message_recu, circuit, chemin))
                                thread_traitement_message.start()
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
                            actualDate = actualDate + timedelta(hours=1)
                        reseau_suivant_trouve = False
                        for reseau in reseaux:
                            if prochain_reseau.hour < reseau:
                                prochain_reseau = prochain_reseau.replace(hour=reseau)
                                reseau_suivant_trouve = True
                                break
                        if not reseau_suivant_trouve:
                            prochain_reseau = prochain_reseau.replace(hour=reseaux[0]) + timedelta(days=1)
                        if modele.startswith('arpege'):
                            voie_telechargement_mf.prochain_reseau_arpege01 = prochain_reseau
                        else:
                           voie_telechargement_mf.prochain_reseau_mfwam01 = prochain_reseau
        if modele.startswith('arpege') and not coverage_time_found and voie_telechargement_mf.prochain_reseau_arpege01.replace(hour=0) < timezone.now().replace(hour=0, minute=0, second=0, microsecond=0):
            voie_telechargement_mf.prochain_reseau_arpege01 = timezone.now().replace(hour=reseaux[0], minute=0, second=0, microsecond=0)
        if modele.startswith('wavesmodels') and not coverage_time_found and voie_telechargement_mf.prochain_reseau_mfwam01.replace(hour=0) < timezone.now().replace(hour=0, minute=0, second=0, microsecond=0):
            voie_telechargement_mf.prochain_reseau_mfwam01 = timezone.now().replace(hour=reseaux[0], minute=0, second=0, microsecond=0)
        voie_telechargement_mf.save(update_fields=["prochain_reseau_arpege01", "prochain_reseau_mfwam01"])