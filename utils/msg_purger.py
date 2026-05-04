
from datetime import timedelta
from django.utils import timezone

def purge_auto():
    from transmission_message.models import TransmissionMessage
    from ttaaii.models import TTAAii

    now = timezone.now()
    ttaaii_avec_expiration = TTAAii.objects.filter(message_expire=True)
    transmission_messages = TransmissionMessage.objects.filter(
        etat_transmission='en_file_attente', circuit__purger_message_expire=True).select_related('message')
    for transmission_message in transmission_messages:
        for ttaaii in ttaaii_avec_expiration:
            if (transmission_message.message.entete[0:11] == (ttaaii.ttaaii + " " + ttaaii.cccc)):
                date_expiration = transmission_message.date_file_attente + \
                    timedelta(days=ttaaii.delais_avant_expiration)
                if date_expiration < now:
                    transmission_message.etat_transmission = "purge"
                    transmission_message.date_purge = now
                    transmission_message.save()
                    break
