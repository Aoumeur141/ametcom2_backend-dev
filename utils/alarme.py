def ajout_alarme(request, texte, type_evenement):
    from core.models import User
    from evenement.serializers import EvenementSerializer
    
    user = None
    if request:
        if request.user:
            try:
                user = User.objects.get(email=request.user)
            except User.DoesNotExist:
                pass
    if user:
        data_evenement = {
            "texte": texte,
            "user": user.id,
            "type_evenement": type_evenement,
        }
    else:
        data_evenement = {
            "texte": texte,
            "type_evenement": type_evenement,
        }
    evenement_serializer = EvenementSerializer(data=data_evenement)
    if evenement_serializer.is_valid():
        evenement_serializer.save()
    else:
        print(evenement_serializer.errors, flush=True)
