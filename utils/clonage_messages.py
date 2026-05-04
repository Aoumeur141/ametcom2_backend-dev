import re

def clonage_messages(message_list):
    from ttaaii.models import TTAAii
    ttaaii_clonage = TTAAii.objects.exclude(clonage_entete="")
    message_clone = []
    for message in message_list:
        for ttaaii in ttaaii_clonage:
            ttaaii_pattern = ttaaii.ttaaii.replace("/", ".") + ' ' +ttaaii.cccc.replace("/", ".")
            if re.search(ttaaii_pattern, message["entete"]):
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
    return message_clone
