from utils.ttaaii_type import get_type_ttaaii
from datetime import timedelta, datetime, timezone
import re

def extraire(fichier, circuit):
    regex_line_num_fichier = b"^?[0-9]{10}.*\r\r$"
    pattern_line_num_fichier = re.compile(regex_line_num_fichier)
    regex_csn = b"^([0-9]{3,5})\r?\r?$"
    pattern_csn = re.compile(regex_csn)
    #                1 2         3        4                    5          6
    regex_entete = b'(([A-Z]{2})([A-Z]{2})([0-9]{2})) [A-Z]{4} ([0-9]{6})( [A-Z]{3})?'
    pattern_regex_entete = re.compile(regex_entete)
    yesterday = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0) - timedelta(days=1)
    today = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0)
    tomorrow = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0) + timedelta(days=1)
    message_objet = None
    messages = []
    for line in fichier.split(b'\n'):
        if pattern_line_num_fichier.search(line):
            if message_objet:
                message_objet["contenu"] = message_objet["contenu"].strip()
                messages.append(message_objet)
            message_objet = {
                'binaire': None,
                'entete': None,
                'contenu': b"",
                'circuit': circuit,
                'date': None,
                "csn": None
            }
        if message_objet:
            if not message_objet["csn"]:
                matcher_csn = pattern_csn.match(line)
                if matcher_csn:
                    message_objet["csn"] = matcher_csn.group(1).decode("utf-8")
                    #message_objet['contenu'] = message_objet['contenu'] + b"\n" +line
            else:
                matcher = pattern_regex_entete.match(line)
                if matcher and not message_objet["entete"]:
                    try:
                        time = datetime.now().replace(day=int(matcher.group(5)[0:2]), hour=int(matcher.group(5)[2:4]), minute=int(matcher.group(5)[4:]), second=0, microsecond=0, tzinfo=timezone.utc)
                        if tomorrow.day == time.day:
                            time = time.replace(month=tomorrow.month, year=tomorrow.year)
                        elif yesterday.day == time.day:
                            time = time.replace(month=yesterday.month, year=yesterday.year)
                        elif today.day != time.day:
                            time = None
                    except:
                        time = None
                    message_objet["binaire"] = get_type_ttaaii(matcher.group(2).decode("utf-8"))
                    message_objet["entete"] = matcher.group(0).decode("utf-8")
                    message_objet['contenu'] = message_objet['contenu'] + b"\n" +line
                    message_objet['date'] = time
                else:
                    message_objet["contenu"] = message_objet["contenu"] + b"\n" + line
    if message_objet:
        if not message_objet['binaire']:
            message_objet["contenu"] = message_objet["contenu"].replace(b"",b"",-1)
            message_objet["contenu"] = message_objet["contenu"].strip()
        messages.append(message_objet)
    return messages


def extraire_par_ttaaii(fichier, circuit, binaire=False):
    from entete_message.models import EnteteMessage

    regex_entete = '(([A-Z]{2})([A-Z]{2})([0-9]{2})) [A-Z]{4} ([0-9]{6})( [A-Z]{3})?'
    pattern_regex_entete = re.compile(regex_entete)
    regex_entete_b = b'(([A-Z]{2})([A-Z]{2})([0-9]{2})) [A-Z]{4} ([0-9]{6})( [A-Z]{3})?'
    pattern_regex_entete_b = re.compile(regex_entete_b)

    yesterday = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0) - timedelta(days=1)
    today = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0)
    tomorrow = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0) + timedelta(days=1)
    message_objet = None
    ttaaii_found = False
    messages = []
    csn_max = int("9".zfill(circuit.taille_csn).replace("0","9"))
    try:
        entete_message = EnteteMessage.objects.filter(circuit=circuit.id).order_by("-created_at")[0]
        csn = (int(entete_message.csn) + 1) % csn_max
    except:
        csn = 1
    if binaire:
        for line in fichier.split(b'\n'):
            matcher = pattern_regex_entete_b.search(line)
            if matcher:
                ttaaii_found = True
                if message_objet:
                    message_objet["contenu"] = message_objet["contenu"].strip()
                    messages.append(message_objet)
                try:
                    time = datetime.now().replace(day=int(matcher.group(5)[0:2]), hour=int(matcher.group(5)[2:4]), minute=int(matcher.group(5)[4:]), second=0, microsecond=0, tzinfo=timezone.utc)
                    if tomorrow.day == time.day:
                        time = time.replace(month=tomorrow.month, year=tomorrow.year)
                    elif yesterday.day == time.day:
                        time = time.replace(month=yesterday.month, year=yesterday.year)
                    elif today.day != time.day:
                        time = None
                except:
                    time = None
                message_objet = {
                    'binaire': get_type_ttaaii(matcher.group(2)),
                    'entete': matcher.group(0).decode('utf-8'),
                    'contenu': line,
                    'circuit': circuit,
                    'date': time,
                    'csn': str(csn).zfill(circuit.taille_csn)
                }
                csn = (csn + 1) % csn_max
            elif ttaaii_found:
                message_objet["contenu"] = message_objet["contenu"] + b"\n" + line
        if message_objet:
            #message_objet["contenu"] = message_objet["contenu"].replace(b"",b"",-1)
            #message_objet["contenu"] = message_objet["contenu"].strip()
            messages.append(message_objet)
        return messages
    for line in fichier.split('\n'):
        matcher = pattern_regex_entete.search(line)
        if matcher:
            ttaaii_found = True
            if message_objet:
                message_objet["contenu"] = message_objet["contenu"].strip()
                messages.append(message_objet)
            try:
                time = datetime.now().replace(day=int(matcher.group(5)[0:2]), hour=int(matcher.group(5)[2:4]), minute=int(matcher.group(5)[4:]), second=0, microsecond=0)
                if tomorrow.day == time.day:
                    time = time.replace(month=tomorrow.month, year=tomorrow.year)
                elif yesterday.day == time.day:
                    time = time.replace(month=yesterday.month, year=yesterday.year)
                elif today.day != time.day:
                    time = None
            except:
                time = None
            message_objet = {
                'binaire': get_type_ttaaii(matcher.group(2)),
                'entete': matcher.group(0),
                'contenu': line,
                'circuit': circuit.id,
                'date': time,
                'csn': str(csn).zfill(circuit.taille_csn)
            }
            csn = (csn + 1) % csn_max
        elif ttaaii_found:
            message_objet["contenu"] = message_objet["contenu"] + "\n" + line
    if message_objet:
        if not message_objet['binaire']:
            message_objet["contenu"] = message_objet["contenu"].strip()
            message_objet["contenu"] = message_objet["contenu"].replace("","",-1)
        messages.append(message_objet)
    return messages