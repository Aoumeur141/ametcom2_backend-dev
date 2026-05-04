from django.utils import timezone
from django.db.models import Prefetch
from datetime import datetime, timedelta
from croniter import croniter


def message_attendu_cron():
    from message_attendu.models import MessageAttendu
    from message_attendu.serializers import MessageAttenduSetSerializer
    from alarme_message_attendu.serializers import AlarmeMessageAttenduSetSerializer
    from alarme_message_attendu.models import AlarmeMessageAttendu

    now = timezone.now()
    date_limite = now - timedelta(hours=24)
    AlarmeMessageAttendu.objects.filter(date__lte=date_limite).delete()
    messages_attendus = MessageAttendu.objects.filter(next_iter__lte=now)
    for message_attendu in messages_attendus:
        date_debut = message_attendu.next_iter - timedelta(minutes=int(message_attendu.delais_avance))
        if now > date_debut:
            data = {
                'ttaaii': message_attendu.ttaaii.ttaaii + " " + message_attendu.ttaaii.cccc + " " + str(message_attendu.next_iter.day) + str(message_attendu.next_iter.hour) + str(message_attendu.next_iter.minute),
                'date': message_attendu.next_iter,
                'date_affichage': message_attendu.next_iter + timedelta(minutes=int(message_attendu.delais_avant_alarme))
            }
            alarme_serializer = AlarmeMessageAttenduSetSerializer(data=data)
            if alarme_serializer.is_valid():
                alarme_serializer.save()
            else:
                print(alarme_serializer.errors, flush=True)
            message_attendu_serializer = MessageAttenduSetSerializer(
                message_attendu,
                data = {
                    "next_iter": croniter(message_attendu.expression_cron, now).get_next(datetime)
                },
                partial=True
            )
            if message_attendu_serializer.is_valid():
                message_attendu_serializer.save()
            else:
                print(message_attendu_serializer.errors, flush=True)

def observation_attendue_cron():
    from observation_attendue.models import ObservationAttendue
    from observation_attendue.serializers import ObservationAttendueSetSerializer
    from alarme_observation_attendue.serializers import AlarmeObservationAttendueSetSerializer
    from alarme_observation_attendue.models import AlarmeObservationAttendue

    now = timezone.now()
    date_limite = now - timedelta(hours=24)
    AlarmeObservationAttendue.objects.filter(date__lte=date_limite).delete()
    observation_attendues = ObservationAttendue.objects.filter(
        next_iter__lte=now
    ).select_related("groupe_stations").prefetch_related("groupe_stations__stations")
    for observation_attendue in observation_attendues:
        date_debut = observation_attendue.next_iter - \
            timedelta(minutes=int(observation_attendue.delais_avance))
        if now > date_debut:
            # observation_attendu_serializer = ObservationAttendueSetSerializer(
            #     observation_attendue,
            #     data={
            #         "next_iter":croniter(observation_attendue.expression_cron, now).get_next(datetime)
            #     },
            #     partial=True
            # )
            # if observation_attendu_serializer.is_valid():
            #     observation_attendu_serializer.save()
            # else:
            #     print(observation_attendu_serializer.errors)
            observation_attendue.next_iter = croniter(observation_attendue.expression_cron, now).get_next(datetime)
            observation_attendue.save(update_fields=["next_iter"])
            for station in observation_attendue.groupe_stations.stations.all():
                alarme_observation_attendue_data = {
                    "type_message": observation_attendue.type_message,
                    "station": station.code_omm + " " + station.code_oaci,
                    "date": observation_attendue.next_iter,
                    'date_affichage': observation_attendue.next_iter + timedelta(minutes=int(observation_attendue.delais_avant_alarme))
                }
                alarme_observation_attendue_serializer = AlarmeObservationAttendueSetSerializer(
                    data=alarme_observation_attendue_data)
                if alarme_observation_attendue_serializer.is_valid():
                    alarme_observation_attendue_serializer.save()
                else:
                    print(alarme_observation_attendue_serializer.errors)
            
