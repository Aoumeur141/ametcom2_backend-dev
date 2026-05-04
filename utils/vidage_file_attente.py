from django.utils import timezone
from django.db.models import Prefetch
import concurrent.futures as cf

def vider_file_attente():
    from circuit.models import Circuit
    from transmission_message.models import TransmissionMessage
    from transmission_document.models import TransmissionDocument

    circuits = Circuit.objects.all().prefetch_related(
        Prefetch(
            "transmissionmessage_set",
            queryset=TransmissionMessage.objects.filter(
                etat_transmission='en_file_attente'
            ).order_by(
                "date_file_attente"
            ),
            to_attr="transmission_messages"
        ),
        Prefetch(
            "transmissiondocument_set",
            queryset=TransmissionDocument.objects.filter(
                etat_transmission='en_file_attente'
            ).order_by(
                "date_file_attente"
            ),
            to_attr="transmission_documents"
        ),
    )
    with cf.ThreadPoolExecutor(max_workers=24) as executor:
        executor.map(vider_file_attente_thread, circuits)

def vider_file_attente_thread(*args):
    from transmission_message.models import TransmissionMessage
    from transmission_document.models import TransmissionDocument
    
    circuit = args[0]
    transmission_document_count = len(circuit.transmission_documents)
    if transmission_document_count > circuit.taille_file_attente:
        ids_documents_a_purger = [
            document.id for document in circuit.transmission_documents[0:transmission_document_count - circuit.taille_file_attente]
        ]
        TransmissionDocument.objects.filter(
            id__in=ids_documents_a_purger
        ).update(
            etat_transmission='purge',
            date_purge=timezone.now()
        )
    transmission_message_count = len(circuit.transmission_messages)
    if transmission_message_count > circuit.taille_file_attente:
        ids_messages_a_purger = [
            message.id for message in circuit.transmission_messages[0:transmission_message_count - circuit.taille_file_attente]
        ]
        TransmissionMessage.objects.filter(
            id__in=ids_messages_a_purger
        ).update(
            etat_transmission='purge',
            date_purge=timezone.now()
        )
