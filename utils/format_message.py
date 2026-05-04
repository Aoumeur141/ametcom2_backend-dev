import re

SP = " "
CR = "\r"
LF = "\n"

def format_tac(message_type, message):
    # Formater un message selon le format proposé au niveau du manuel de télécommunication des bulletins météorologiques
    if not isinstance(message, str) :
        message = message.decode("ISO-8859-1")
    tac = " ".join(message.split())
    new_tac = ""
    entete_regex = re.match('([A-Z]{4}[0-9]{2} [A-Z]{4} [0-9]{6}( [RCA]{2}[A-Z])?) ',tac)
    if entete_regex :
        new_tac += entete_regex.group(1) + CR + CR + LF
        tac = tac.replace(entete_regex.group(0), "")
    tac = tac.replace('= ', '=' + CR + CR + LF)

    if message_type in ['FC', 'FT'] :
        tac = tac.replace(' BECMG ', CR + CR + LF + '     BECMG ')
        tac = tac.replace(' FM ', CR + CR + LF + '     FM ')
        tac = tac.replace(' TEMPO ', CR + CR + LF + '     TEMPO ')

    if message_type in ['CS', 'SI', 'SM', 'SN'] :
        tac = tac.replace(' 222', CR + CR + LF + '     222')
        tac = tac.replace(' 333 ', CR + CR + LF + '    333 ')
        tac = tac.replace(' 444 ', CR + CR + LF + '    444 ')
        tac = tac.replace(' 555 ', CR + CR + LF + '    555 ')

    if message_type == 'CS' :
        tac = tac.replace(' 111', CR + CR + LF + '     111')
        res = re.search('(CLIMAT [0-9/]{5}) ', tac)
        if res :
            tac = tac.replace(res.group(1) + " ", res.group(1) + CR + CR + LF )
    if message_type in ['SI', 'SM', 'SN'] :
        res = re.search('(AAXX [0-9/]{5}) ', tac)
        if res :
            tac = tac.replace(res.group(1) + " ", res.group(1) + CR + CR + LF )
    if message_type in ['CX'] :
        res = re.search('(AGMET [0-9/]{5}) ', tac)
        if res :
            tac = tac.replace(res.group(1) + " ", res.group(1) + CR + CR + LF )
    if message_type in ['US'] :
        res = re.search('((TTAA|TTBB|TTCC|TTDD) [0-9/]{5} [0-9/]{5}) ', tac)
        if res :
            tac = tac.replace(res.group(1) + " ", res.group(1) + CR + CR + LF )
    for line in tac.splitlines():
        if len(line) > 68 :
            k = 0
            while k< len(line):
                if k + 68 > len(line) :
                    max = len(line)
                else :
                    max = k + 68
                try : 
                    whitespace_index = line.rindex(" ", k, max)
                except :
                    whitespace_index = max
                new_tac += line[k:whitespace_index] + CR + CR + LF
                k = whitespace_index+1
        elif len(line) == 0 :
            pass
        else :
            new_tac += line +CR + CR + LF
    return new_tac


# message = 'FTAL99 DAOO 240500 RRA                   TAF DAOO 240500Z 2406/2506 VRB02KT CAVOK BECMG 2407/2410 02008KT          BECMG 2410/2415 VRB02KT BECMG 2413/2415 31008KT  BECMG 2416/2419 VRB02KT BECMG 2419/2422 05008KT='


# new= format_tac('FT',message)

# print(new)
# print(new.replace("\r", '*').replace('\n','#'))