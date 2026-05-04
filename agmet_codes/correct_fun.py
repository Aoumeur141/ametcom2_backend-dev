import re

checkings = [
    {
        "regex": "(AGMET)", "nom": "type_message", "nomCode": "AGMET"
    },
    {
        "regex": "([0-9]{count})", "nomCode": "dMMaa", "insides": [
            {"regex": "([1-3]{count})", "nomCode": "d", "nom": "Yd"},
            {"regex": "([0-9]{count})", "nomCode": "MM", "nom": "MM"},
            {"regex": "([0-9]{count})", "nomCode": "aa", "nom": "YaYa"},
        ]
    },
    {"regex": "([0-9]{count})", "nom": "station_omm", "nomCode": "IIiii"},
    {
        "regex": "([0-9/]{count})", "nomCode": "tttxd", "insides": [
            {"regex": "([0-9/]{count})", "nomCode": "ttt", "nom": "RtRtRt"},
            {"regex": "([0-9/]{count})", "nomCode": "x", "nom": "Rx"},
            {"regex": "([0-9/]{count})", "nomCode": "d", "nom": "Nd"},
        ]
    },
    {
        "regex": "([0-9/]{count})", "nomCode": "RRRRW", "insides": [
            {"regex": "([0-9/]{count})", "nomCode": "RRRR", "nom": "RcRcRcRc"},
            {"regex": "([0-9/]{count})", "nomCode": "W", "nom": "Wd"},
        ]
    },
    {
        "regex": "([0-9/]{count})", "nomCode": "xxxee", "insides": [
            {"regex": "([0-9/]{count})", "nomCode": "xxx", "nom": "TxTxTx"},
            {"regex": "([0-9/]{count})", "nomCode": "ee", "nom": "TeTe"},
        ]
    },
    {
        "regex": "([0-9/]{count})", "nomCode": "nnnee", "insides": [
            {"regex": "([0-9/]{count})", "nomCode": "nnn", "nom": "TnTnTn"},
            {"regex": "([0-9/]{count})", "nomCode": "ee", "nom": "TneTne"},
        ]
    },
    {
        "regex": "([0-9/]{count})", "nomCode": "EEESS", "insides": [
            {"regex": "([0-9/]{count})", "nomCode": "EEE", "nom": "EvEvEv"},
            {"regex": "([0-9/]{count})", "nomCode": "SS", "nom": "ShSh"},
        ]
    },
    {
        "regex": "([0-9/]{count})", "nomCode": "RRR12", "insides": [
            {"regex": "([0-9/]{count})", "nomCode": "RRR", "nom": "RmRmRm"},
            {"regex": "([0-9/]{count})", "nomCode": "1", "nom": "N1"},
            {"regex": "([0-9/]{count})", "nomCode": "2", "nom": "N2"},
        ]
    },
    {
        "regex": "([0-9/]{count})", "nomCode": "EEE34", "insides": [
            {"regex": "([0-9/]{count})", "nomCode": "EEE", "nom": "EwEwEw"},
            {"regex": "([0-9/]{count})", "nomCode": "3", "nom": "N3"},
            {"regex": "([0-9/]{count})", "nomCode": "4", "nom": "N4"},
        ]
    },
    {
        "regex": "([0-9/]{count})", "nomCode": "UU567", "insides": [
            {"regex": "([0-9/]{count})", "nomCode": "UU", "nom": "UU"},
            {"regex": "([0-9/]{count})", "nomCode": "5", "nom": "N5"},
            {"regex": "([0-9/]{count})", "nomCode": "6", "nom": "N6"},
            {"regex": "([0-9/]{count})", "nomCode": "7", "nom": "N7"},
        ]
    },
    {
        "regex": "([0-9/]{count})", "nomCode": "VVV89", "insides": [
            {"regex": "([0-9/]{count})", "nomCode": "VVV", "nom": "UU"},
            {"regex": "([0-9/]{count})", "nomCode": "8", "nom": "N8"},
            {"regex": "([0-9/]{count})", "nomCode": "9", "nom": "N9"},
        ]
    },
]

def decoder(msg, checkings):
    decoded = {}
    decoded['msg'] = msg
    i = 0
    ind = 0
    valid = True
    err = []
    pos = 0
    msg_decoded = {}
    try:
        for check in checkings:
            # if check['regex'] == '(=)':
            #     return decoded
            ind = ind + 1
            if i != 0:
                i = i - 1
                continue
            matchs = re.match(check['regex'].replace('count', str(
                len(check['nomCode']))), msg.split(' ')[0].replace('=', ''))
            if matchs and len(msg.split(' ')[0].replace('=', '')) == len(check['nomCode']):
                if 'insides' in check:
                    toCheck = matchs.group(1)
                    for inside in check['insides']:
                        insideMatch = re.match(inside['regex'].replace(
                            'count', str(len(inside['nomCode']))), toCheck)
                        if 'nom' in inside and 'nomCode' in inside:
                            if 'add' not in inside:
                                result = [
                                    i for i in decoded if i.startswith(inside['nom'])]
                                if len(result) == 0:
                                    decoded[inside['nom']] = {'value': insideMatch.group(
                                        1), 'nomCode': inside['nomCode']}
                                    if 'type' in inside:
                                        decoded[inside['nom']
                                                ]['type'] = inside['type']
                                else:
                                    decoded[inside['nom']+str(len(result)+1)] = {'value': insideMatch.group(
                                        1), 'nomCode': inside['nomCode']}
                                    if 'type' in inside:
                                        decoded[inside['nom'] +
                                                str(len(result)+1)]['type'] = inside['type']
                        if insideMatch:
                            toCheck = toCheck.replace(
                                insideMatch.group(1), '', 1)
                else:
                    if check['nom'] == 'type_message':
                        decoded['type_message'] = matchs.group(1)
                    else:
                        if 'add' not in check:
                            result = [
                                i for i in decoded if i.startswith(check['nom'])]
                            if len(result) == 0:
                                decoded[check['nom']] = {'value': matchs.group(
                                    1), 'nomCode': check['nomCode']}
                                if 'type' in check:
                                    decoded[check['nom']
                                            ]['type'] = check['type']
                            else:
                                decoded[check['nom']+str(len(result)+1)] = {'value': matchs.group(
                                    1), 'nomCode': check['nomCode']}
                                if 'type' in check:
                                    decoded[check['nom']
                                            ]['type'] = check['type']
                msg = msg.replace(matchs.group(1), '', 1)
                match_space = re.match('( )', msg)
                if match_space:
                    msg = msg.replace(match_space.group(1), '', 1)
                else:
                    return valid, msg_decoded, err, pos
            else:
                if 'facultative' in check and check['facultative']:
                    if 'numOfGroups' in check:
                        i = check['numOfGroups']
                    continue
                valid = False
                print(check)
                err.append('Message incorrect. Erreur syntaxique')
                return valid, msg_decoded, err, pos
    except Exception as e:
        print(e)
        valid = False
        err.append('Message incorrect. Erreur syntaxique')
    return valid, msg_decoded, err, pos

def from_agmet_bulletin_to_array(entete, content_all) :
    # Ajoute la section 0, transmise à part, à tous les messages d'un bulletin
    content_msgs_combined = ""
    content_all += "\r\r\n"
    content_bulletin = content_all 
    content_msgs_combined += re.search("(" +entete + ")(\r|\n|\s)+" , content_bulletin).group(1)
    content_bulletin = content_bulletin[content_bulletin.find(entete)+len(entete):]
    MiMiMiMi_match = re.search("AGMET", content_bulletin)
    if MiMiMiMi_match :
        common_factor = re.search("AGMET [0-9/]{5}", content_bulletin)
        if common_factor :
            common_factor = common_factor.group(0)
        else :
            common_factor = "AGMET"
        msg_match = re.finditer("("+common_factor+"|\r|\n|\s)+([0-9]{5}([^=])+=)", content_bulletin)
        for msg in msg_match :
            content_msgs_combined += "\r\r\n" + common_factor + " " + msg.group(2)
        return content_msgs_combined + "\r\r\n"
    else :
        return content_msgs_combined + "\r\r\n" + "NIL"

def divide_into_messages (content) :
    all_msgs = ' '.join(content.split())
    list_msgs = []
    msgs_regex_match = re.finditer("AGMET[^=]*=", all_msgs)
    for msg in msgs_regex_match :
        list_msgs.append(msg.group(0))
    return list_msgs

def messages_decoder_corrector_agmet(msg_content):
    #   Lancer la correction et le décodage d’un bulletin Agmet 
    list_msgs = divide_into_messages(msg_content)
    list_err = []
    list_decoded = []
    if not list_msgs :
        content = ' '.join(msg_content.split())
        bulletin_nil = re.search("(CX)([A-Z]{2})([0-9]{2}) ([A-Z]{4}) ([0-9]{6})( [A-Z]{3})? NIL", content)
        if not bulletin_nil :
            err = {}
            err["message"] = msg_content
            err["message_erreurs"] = ["Message non reconnu. Message Attendu commençant par 'AGMET' et se terminant par '=' Ou un bulletin NIL."]
            err["position"] = 0
            list_err.append(err)
    for msg in list_msgs :
        err = {}
        err["message"] = msg
        valid, decoded_msg, erreurs, pos = decoder(msg, checkings)
        if valid :
            err["decoded_message"] = decoded_msg
            list_decoded.append(err)
            err["message_erreurs"] = []
            err["position"] = -1
            list_err.append(err)
        else :
            err["message_erreurs"] = erreurs
            err["position"] = pos
            list_err.append(err)
    return list_decoded, list_err

def formate_agmet_bulletin_update_position(originalcontent, entete, arr_msg ) :
    # Met à jour la position des erreurs
    content = originalcontent
    msgs_len = 0
    entete_match = re.search(".*(" + entete + ")", content,flags=re.DOTALL)

    if entete_match :
        msgs_len += len(entete_match.group(0))
        
    first = True 
    
    msg_prec = entete_match.group(0)
    content = content.replace(msg_prec, "")
    for msg in arr_msg :
        regex_msg = "|".join(msg["message"].replace("=", "").split())
        if first :
            msg_match = re.search("(CLIMAT)(" + regex_msg + "|\n|\r|\s)+=", content)
        else :
            msg_match = re.search("[0-9]{5}(" + regex_msg + "|\n|\r|\s)+=", content)
        
 
        if msg_match :
            msg_act = msg_match.group(0)
        else :
            msg_act = msg["message"]

        
        spaces_between_messages = re.search(msg_prec + "((\n|\r|\s)+)" + msg_act, originalcontent)
        if spaces_between_messages :
            msgs_len += len(spaces_between_messages.group(1))
        
        
        if msg["message_erreurs"] :
            if msg["position"] ==-1 :
                msg["position"] = msgs_len 
            else :
                list_regex = msg["message"][:msg["position"]].split()
                list_regex.sort(key=len, reverse = True)
                regex_msg_pos = "|".join(list_regex)
                if msg["position"] > 0 : 
                    whitespace_count = re.search("(" + regex_msg_pos + "|\s|\r|\n)+"+msg["message"][:msg["position"]-1].split()[-1],msg_act )
                else:
                    whitespace_count = re.search("(" + regex_msg_pos + "|\s|\r|\n)+",msg_act )

                if whitespace_count:
                    msg["position"] = msgs_len   + len(whitespace_count.group(0))
                else :
                    msg["position"] = msgs_len 
        else :
            msg["position"] = -1

        
        if first :
            first = False
        msgs_len += len(msg_act)
        msg_prec = msg_act
        content = content.replace(msg_prec, "")

    errors = []
    for msg_element in arr_msg :
        if msg_element["message_erreurs"] :
            errors.append(msg_element)
    return errors
