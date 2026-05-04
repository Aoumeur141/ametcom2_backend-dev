import re 
from synop_codes.decoder_fun import *
from synop_codes.utils import *
# from decoder_fun import *
# from utils import *


def from_Synop_bulletin_to_array(entete, content_all) :
    # Ajoute la section 0, transmise à part, à tous les messages d'un bulletin
    content_msgs_combined = ""
    content_all += "\r\r\n"
    content_bulletin = content_all 
    content_msgs_combined += re.search("(" +entete[:18] + ")(\r|\n|\s)+" , content_bulletin).group(1)
    content_bulletin = content_bulletin[content_bulletin.find(entete)+len(entete):]
    MiMiMiMi_match = re.search("AAXX", content_bulletin)
    if MiMiMiMi_match :
        common_factor = re.search("AAXX [0-9/]{5}", content_bulletin)
        if common_factor :
            common_factor = common_factor.group(0)
        else :
            common_factor = "AAXX"
        msg_match = re.finditer("("+common_factor+"|\r|\n|\s)+([0-9]{5}([^=])+=)", content_bulletin)
        for msg in msg_match :
            content_msgs_combined += "\r\r\n" + common_factor + " " + msg.group(2)
        return content_msgs_combined + "\r\r\n"
    else :
        return content_msgs_combined + "\r\r\n" + "NIL"


def correct_synop_message (message) :
    # Lancement de la correction d’un bulletin Synop/Speci
    # message : (str) entête + contenu
    # bulletin_date : (datetime) date du message
    # arr_metar : (array[str,array[str,int]]) tableau de message et tableau des erreurs avec leurs positions

    arr_synop = []
    error_msg = ""
    
    #TTAAii CCCC YYGGgg BBB
    #                         1         2         3          4          5         6         7         8
    entete_match = re.search("([A-Z]{2})([A-Z]{2})([0-9]{2}) ([A-Z]{4}) ([0-9]{2})([0-9]{2})([0-9]{2})( [A-Z]{3})?", message)
    if entete_match :
       
        entete_synop = Entete()
        entete_synop.T1T2 = entete_match.group(1) 
        entete_synop.A1A2 =  entete_match.group(2) 
        entete_synop.ii = entete_match.group(3) 
        entete_synop.CCCC =  entete_match.group(4) 
        entete_synop.YY =  entete_match.group(5) 
        entete_synop.GG =  entete_match.group(6) 
        entete_synop.gg =  entete_match.group(7) 
        entete_synop.BBB = entete_match.group(8)[1:] if entete_match.group(8) != None else False
        
        
    #Find all messages
    #Formate file of wrong messages to read
    msg = " ".join(message.split())
    if ' =' not in msg : 
        msg = str.replace(msg, "=", " =")
    
    messages = re.finditer("AAXX([^=])+ =", msg)
    exist = False
    for synop in messages :
        exist = True
        err =  check_synop_validity(entete_synop,synop.group(0))
        arr_synop.append([str.replace(synop.group(0) , " =", "="), err])
    if not exist :
        if not re.search("([A-Z]{4}[0-9]{2} [A-Z]{4} ([0-9]{6})( [A-Z]{3})?) NIL", msg) :
            error_msg =  "Message : <" + msg + ">\n"
            if re.search("AAXX", msg) :
                error_msg = error_msg + "Erreur : Message SYNOP invalide. Le caractère '=' de fin de message est manquant.\n"
                pos = 0
            elif re.search("=", msg) :
                error_msg = error_msg + "Erreur : Message SYNOP invalide. Le mot clé 'AAXX' manque avant le message.\n"
                pos = len(msg)
            else :
                error_msg = error_msg + "Erreur : Message SYNOP invalide. Message attendu commençant par le mot clé 'AAXX' et se terminant par le caractère '='.\n"
                pos = 0
            arr_synop.append( [msg , []])
            arr_synop[0][1].append([error_msg, pos])
    return arr_synop


def check_synop_validity (entete_synop, input_msg) :
    # Lancement de la correction d’un message Synop syntaxiquement et logiquement 
    
    from station.models import Station
    content = input_msg

    sec0 = None
    sec1 = None
    sec2 = None
    sec3 = None
    sec4 = None
    sec5 = None
    nil = False
    err = []
    pos = 0
    rest_content = content
    station_id = None
    if isvalid_section0_synop(content) :
        sec0, group0 = decode_section0_synop(content)
        pos = pos + len(group0)
        station_id = sec0.II + sec0.iii
        rest_content = str.replace(content, group0 ,"")
    else :
        err.append(["Erreur syntaxique dans la section 0 du message SYNOP.Ou un champ invalide ajouté", 5])     #'AAXX ' correct
        return err

    automatic_station = Station.objects.filter(code_omm = station_id)
    if automatic_station and automatic_station[0].automatique :
        # Ne pas vérifier si c'est une station automatique
        automatic_station = True
        return []
    else :
        automatic_station = False
    # automatic_station = False
    
    # sec2_content, sec3_content, sec4_content, sec5_content = divide_synop_to_sections(rest_content)
    if is_NIL(rest_content) :
        rest_content = str.replace(rest_content, "NIL " ,"")
        nil = True
        sec2_content = ""
        sec3_content = ""
        sec4_content = ""
        sec5_content = ""
    elif (isvalid_section1(rest_content)) :
        sec1, group1 = decode_section1(rest_content)
        pos = pos + len(group1)
        rest_content = str.replace(rest_content, group1 ,"")
        sec2_content, sec3_content, sec4_content, sec5_content = divide_synop_to_sections(" " + rest_content)
        
        if rest_content != sec2_content + sec3_content + sec4_content + sec5_content + "=" :
            err.append(["Erreur syntaxique dans la section 1 du message SYNOP.Ou un champ invalide ajouté.", pos- len(group1)])
            return err
    else :
        err.append(["Erreur syntaxique dans la section 1 du message SYNOP.Ou un champ invalide ajouté", pos])    
        return err 
    if sec2_content != "" :
        if (isvalid_section2(sec2_content)) and not nil :
            sec2, group2 = decode_section2(sec2_content)
            pos = pos + len(group2)
            rest_content = str.replace(rest_content, group2 ,"")
            if sec2_content != group2 :
                err.append(["Erreur syntaxique dans la section 2. Groupe invalide ou caractère invalide ajouté", pos - len(group2)])
                return err
        else :
            err.append(["Erreur syntaxique dans la section 2 du message SYNOP.Ou un champ invalide ajouté", pos])     
            return err
        
    if sec3_content != "" :
        if (isvalid_section3(sec3_content)) and not nil :
            sec3, group3 = decode_section3(sec3_content)
            pos = pos + len(group3)
            rest_content = str.replace(rest_content, group3 ,"")
            if sec3_content != group3 :
                err.append(["Erreur syntaxique dans la section 3. Groupe invalide ou caractère invalide ajouté", pos - len(group3)])
                return err
        
        else :
            err.append(["Erreur syntaxique dans la section 3 du message SYNOP.Ou un champ invalide ajouté", pos])   
            return err
        
        
    if sec4_content != "" :
        if (isvalid_section4(sec4_content)) and not nil :
            sec4, group4 = decode_section4(sec4_content)
            pos = pos + len(group4)
            rest_content = str.replace(rest_content, group4 ,"")
        else :
            err.append(["Erreur syntaxique dans la section 4 du message SYNOP.Ou un champ invalide ajouté", pos]) 
            return err  

    if sec5_content != "" :
        if (isvalid_section5(sec5_content)) and not nil :
            sec5, group5 = decode_section5(sec5_content)
            pos = pos + len(group5)
            rest_content = str.replace(rest_content, group5 ,"")
        else :
            err.append(["Erreur syntaxique dans la section 5 du message SYNOP.Ou un champ invalide ajouté", pos])   
            return err
    
    if rest_content == "=" or rest_content.split()[0] == "=":
        msg = Synop()
        msg.message = str.replace(content," =", "=")
        if sec0 :
            msg.section0 = sec0
        else :
            msg.section0 = Section0()
        if sec1 :
            msg.section1 = sec1
        elif nil :
            msg.nil = True
            msg.section1 = Section1()
        else :
            msg.section1 = Section1()
        if sec2 :
            msg.section2 = sec2
        else :
            msg.section2 = Section2()
        if sec3 :
            msg.section3 = sec3
        else :
            msg.section3 = Section3()
        if sec4 :
            msg.section4 = sec4
        else :
            msg.section4 = Section4()
        if sec5 :
            msg.section5 = sec5
        else :
            msg.section5 = Section5()
        
        logical_err = check_synop_groups_validity (entete_synop, msg, automatic_station)     
        for erreur in logical_err :
            err.append(erreur)
    else :
        if not " ".join(rest_content.replace("=", "").split()) == "" :
            err.append(["Erreur syntaxique détéctée! un ou plusieurs caractères invalides ajoutés. Le(s) groupe(s) '" + " ".join(rest_content.replace("=", "").split()) + "' inconnu(s).",-1])
    return err

def check_synop_groups_validity (entete, synop, automatic_station = False) :
    err = []

    #Entete conditionnée avec les heures synoptiques
    if entete.T1T2 == "SM" and entete.GG not in ["00","06", "12", "18"] :
        err.append(["Synop principal T1T2 = SM, attendu les heures synoptiques principales au niveau de l'entete (GG=00,06,12,18)", -1])
    elif entete.T1T2 == "SI" and entete.GG not in ["03","09", "15", "21"] :
        err.append(["Synop intermédiaire T1T2 = SI, attendu les heures synoptiques intermédiaires au niveau de l'entete (GG=03,09,15,21)", -1])
    elif entete.T1T2 == "SN" and entete.GG in ["00","03","06","09","12","15","18","21"] :
        err.append(["Synop non standard T1T2 = SN, attendu les heures synoptiques non standards au niveau de l'entete (GG=01,02,04,05,07,08,10,11,13,14,16,17,19,20,22,23)", -2])
    
    if entete.T1T2 in ["SM", "SI"] and entete.gg != "00" :
        err.append(["Synop dans les heures standards, attendu la minute gg = 00 au niveau de l'entete", -1])

    #YYGGiw
    if synop.section0.YY and synop.section0.YY != entete.YY :
        err.append(["Incompatibilité des dates. Jour YY de l'entete YYGGgg ne correspond pas à YY du groupe YYGGiw de la section 0", 5])
    if synop.section0.GG and synop.section0.GG != entete.GG :
        err.append(["Incompatibilité des dates. Heure GG de l'entete YYGGgg ne correspond pas à GG du groupe YYGGiw de la section 0", 7])
    if synop.section0.iw and synop.section0.iw not in ["3", "4"] :
        err.append(["Groupe YYGGiw de la section 0 invalide. Attendu l'indicateur iw = 3 ou 4", 9])
    if synop.nil :
        return err
    #iiiII

    #irixhVV
    #ir avec T1T2
    if entete.T1T2 == "SM" and synop.section1.ir != "1" :
        err.append(["Groupe irixhVV de la section 1 invalide. Attendu l'indicateur ir = 1 pour un synop principal SM", 17])
    elif entete.T1T2 == "SI" and synop.section1.ir not in ["3","4"] :
        err.append(["Groupe irixhVV de la section 1 invalide. Attendu l'indicateur ir = 3 ou ir = 4 pour un synop " + entete.T1T2, 17])

    #ir avec 6RRRtr
    if synop.section1.ir == "0" : 
        if not synop.section1.RRR or not synop.section3.RRR :
            err.append(["L'indicateur ir = 0 donc les deux groupes 6RRRtr des sections 1 et 3 sont obligatoires", 17])
    elif synop.section1.ir == "1" :
        if not synop.section1.RRR  :
            err.append(["L'indicateur ir = 1 donc groupe 6RRRtr de la section 1 obligatoire", 17])
    elif synop.section1.ir == "2" :
        if not synop.section3.RRR  :
            err.append(["L'indicateur ir = 2 donc groupe 6RRRtr de la section 3 obligatoire", 17])
    elif synop.section1.ir == "3" or synop.section1.ir == "4" :
        if synop.section1.RRR or synop.section3.RRR:
            err.append(["L'indicateur ir = " + synop.section1.ir +" donc les deux groupes 6RRRtr des sections 1 et 3 sont omis obligatoirement", 17])
    else :
        err.append(["Groupe irixhVV de la section 1 invalide. Les valeurs possible de l'indicateur ir = 0,1,2,3,4", 17])

    #ir avec 7wwW1W2
    if synop.section1.ix == "1" : 
        if not synop.section1.ww:
            err.append(["L'indicateur ix = 1 donc le groupe 7wwW1W2 de la section 1 est obligatoire", 18])
        elif '/' in synop.section1.ww:
            err.append(["L'indicateur ix = 1 donc la valeur du temps présent ww du groupe 7wwW1W2 de la section 1 est obligatoire", 18])
    elif synop.section1.ix == "2" : 
        if synop.section1.ww :
            err.append(["L'indicateur ix = 2 donc le groupe 7wwW1W2 de la section 1 est omis obligatoirement", 18])
    elif synop.section1.ix == "3" : 
        if synop.section1.ww :
            err.append(["L'indicateur ix = 3 donc le groupe 7wwW1W2 de la section 1 est omis obligatoirement", 18])
    elif synop.section1.ix == "4" : 
        if not automatic_station :
            err.append(["L'indicateur ix = 4 n'est utilisé que lorsque la station est automatique", 18])
        if not synop.section1.ww :
            err.append(["L'indicateur ix = 4 donc le groupe 7wwW1W2 de la section 1 est obligatoire", 18]) 
    elif synop.section1.ix == "5" : 
        if not automatic_station :
            err.append(["L'indicateur ix = 5 n'est utilisé que lorsque la station est automatique", 18])
        if synop.section1.ww :
            err.append(["L'indicateur ix = 5 donc le groupe 7wwW1W2 de la section 1 est omis obligatoirement", 18]) 
    elif synop.section1.ix == "6" : 
        if not automatic_station :
            err.append(["L'indicateur ix = 6 n'est utilisé que lorsque la station est automatique", 18])
        if synop.section1.ww :
            err.append(["L'indicateur ix = 6 donc le groupe 7wwW1W2 de la section 1 est omis obligatoirement", 18]) 
    elif synop.section1.ix == "7" : 
        if not automatic_station :
            err.append(["L'indicateur ix = 7 n'est utilisé que lorsque la station est automatique", 18])
        if not synop.section1.ww :
            err.append(["L'indicateur ix = 7 donc le groupe 7wwW1W2 de la section 1 est obligatoire", 18]) 
    else :
        err.append(["Groupe irixhVV de la section 1 invalide. Les valeurs possible de l'indicateur ix = 1,2,3,4,5,6,7", 18])

    #h 
    if synop.section1.h == "/" :
        if synop.section1.N != "9" :
            err.append(["Groupe Nddff de la section 1 invalide. la hauteur de la base du nuage h = '/' donc la nébulosité N = 9 du groupe Nddff", 19])
        if not synop.section1.ww :
            err.append(["Incohérence entre les groupes irixhVV et 7www1w2. la hauteur de la base du nuage h = '/' donc le groupe 7www1w2 obligatoire", 19])
        if synop.section1.Nh :
            err.append(["La hauteur de la base du nuage h = '/' au niveau du groupe irixhVV donc le groupe 8NhCLCMCH est omis obligatoirement", 19])
        if len(synop.section3.NsChshs) != 1 or synop.section3.NsChshs[0].Ns != "9" or synop.section3.NsChshs[0].C != "/" or synop.section3.NsChshs[0].hshs != "//" :
            err.append(["La hauteur de la base du nuage h = '/' au niveau du groupe irixhVV donc le groupe 8NsChshs = 89/// ", 19])
    elif synop.section1.h == "9" :
        if synop.section1.N not in ["0","1","2","3","4","5","6","7","8"] :
            err.append(["La hauteur de la base du nuage h = '9' au niveau du groupe irixhVV donc la nébulosité N du groupe Nddff appartient à l'intervalle [0,8] ", 19])
    else :
        if synop.section1.N == "0" :
            err.append(["La hauteur de la base du nuage h appartient à [0,8] au niveau du groupe irixhVV donc la nébulosité N du groupe Nddff doit etre différente de 0 ", 19])
        if synop.section1.h in ['0','1'] and '/' not in synop.section1.VV and ( 70 <= int(synop.section1.VV) <= 89 or 98 <= int(synop.section1.VV) <= 99) :
            err.append(["Groupe irixhVV de la section 1 invalide. Si 0  ≤ h  ≤ 1 et {70 ≤ VV  ≤ 89 ou 98 ≤ VV  ≤ 99} alors erreur", 19])

    #Nddff 
    if synop.section1.N == "0" :
        if synop.section1.Nh or len(synop.section3.NsChshs) > 0 :
            err.append(["La nébulosité totale N = 0 au niveau du groupe Nddff donc les groupes 8NhCLCMCH et 8NsChshs sont omis obligatoirement", 23])
    elif synop.section1.N == "9" :
        if synop.section1.h != "/" :
            err.append(["Groupe Nddff de la section 1 invalide. La nébulosité N = 9 donc la hauteur de la base du nuage h = '/'", 23])
        if synop.section1.Nh :
            err.append(["La nébulosité totale N = 9 du groupe Nddff donc le groupe 8NhCLCMCH est omis obligatoirement", 23])
        if len(synop.section3.NsChshs) != 1 or synop.section3.NsChshs[0].Ns != "9" or synop.section3.NsChshs[0].C != "/" or synop.section3.NsChshs[0].hshs != "//" :
            err.append(["La nébulosité totale N = 9 du groupe Nddff donc le groupe 8NsChshs = 89/// ", 23])
    elif synop.section1.N == "/" :
        if synop.section1.Nh :
            err.append(["La nébulosité totale N = / du groupe Nddff donc le groupe 8NhCLCMCH est omis obligatoirement", 23])
        if not automatic_station :
            err.append(["La valeur de la nébulosité totale N = / du groupe Nddff n'est utilisée que lorsque il s'agit d'une station automatique", 23])
    else :
        if not synop.section1.Nh or len(synop.section3.NsChshs) == 0 or synop.section1.h == "/" :
            err.append(["La valeur de la nébulosité totale N appartient à [1-8] donc les groupes 8NhCLCMCH et 8NsChshs sont obligatoires et la hauteur de la base du nuage h est différente de '/'", 23])
    if int(synop.section1.dd) > 36 :
        err.append(["Groupe Nddff de la section 1 invalide. La direction du vent ne doit pas dépasser 36.", 23])
        
    if synop.section1.ff == "99" and( not synop.section1.fff00 or not synop.section1.ww ):
        err.append(["la vitesse du vent ff = 99 donc le groupe 00fff et le groupe 7wwW1W2 sont obligatoires", 26])

    #00fff
    pos = 28
    if synop.section1.fff00 and synop.section1.ff != "99" :
        err.append(["Le groupe 00fff est inclus lorsque la vitesse du vent ff = 99", 26])
    if synop.section1.fff00 :
        pos +=6

    #1SnTTT
    if not synop.section1.TTT_temperature :
        err.append(["La température de l'air 1SnTTT est obligatoire", pos])
    elif "/" in synop.section1.TTT_temperature and synop.section1.TTT_temperature != "////" :
        err.append(["La température de l'air 1SnTTT est invalide", pos])
    pos +=6

    #2SnTdTdTd
    if not synop.section1.TTT_dewpoint and not synop.section1.TTT_humidity :
        err.append(["La température du point de rosée 2SnTdTdTd est obligatoire", pos])
    elif "/" in synop.section1.TTT_dewpoint and synop.section1.TTT_dewpoint != "////" :
        err.append(["La température de l'air 1SnTTT est invalide", pos])
    elif synop.section1.TTT_dewpoint and synop.section1.TTT_temperature and "/" not in synop.section1.TTT_dewpoint and "/" not in synop.section1.TTT_temperature:
        if float(synop.section1.TTT_temperature) < float(synop.section1.TTT_dewpoint) :
            err.append(["La température de l’air TTT doit etre supérieure ou égale à la température du point de rosée TdTdTd ", pos])
        if synop.section1.ww and '/' not in synop.section1.ww :
            if float(synop.section1.TTT_temperature) - float(synop.section1.TTT_dewpoint) > 5 and 40 <= int(synop.section1.ww) <= 49 :
                err.append(["Incohérence entre les groupes des températures T et Td et le groupe 7wwW1W2. T - Td > 5°C alors ww ne doit pas correspondre à un brouillard", pos])
            if float(synop.section1.TTT_temperature) > 5 and (70 <= int(synop.section1.ww) <= 79 or 85 <= int(synop.section1.ww) <= 88):
                err.append(["Incohérence entre les groupes la température T et le groupe 7wwW1W2. ", pos])
            if float(synop.section1.TTT_temperature) < -2 and (50 <= int(synop.section1.ww) <= 55 or 58 <= int(synop.section1.ww) <= 65 or 80 <= int(synop.section1.ww) <= 82):
                err.append(["Incohérence entre les groupes la température T et le groupe 7wwW1W2. ", pos])
            if float(synop.section1.TTT_temperature) > 12 and int(synop.section1.ww) in [68,69,83,84]:
                err.append(["Incohérence entre les groupes la température T et le groupe 7wwW1W2. ", pos])
            if (float(synop.section1.TTT_temperature) > 3 or float(synop.section1.TTT_temperature) < -10) and  int(synop.section1.ww) in [56,57,66,67]:
                err.append(["Incohérence entre les groupes la température T et le groupe 7wwW1W2. ", pos])
            if float(synop.section1.TTT_temperature) > 3  and int(synop.section1.ww) in [48,49]:
                err.append(["Incohérence entre les groupes la température T et le groupe 7wwW1W2. ", pos])    
    pos += 6

    #3P0P0P0P0
    if synop.section1.P0P0P0P0 :
        pos += 6 
        if not synop.section1.PPPP :
            err.append(["Le groupe 3P0P0P0P0 n'est inclus que lorsque 4PPPP existe", pos])
        elif synop.section1.PPPP[0] != '8' :
            err.append(["Le groupe 3P0P0P0P0 existe alors le groupe 4a3hhh existe et a3 = 8", pos])
    #4PPPP
    if not automatic_station and not synop.section1.PPPP :
        err.append(["Le groupe de la pression atmosphérique au niveau moyen de la mer 4PPPP est obligatoire", pos])
    elif synop.section1.PPPP :
        pos += 6

    #5appp
    if not automatic_station :
        if not synop.section1.ppp5 :
            err.append(["Le groupe de la tendance barométrique 5appp est obligatoire", pos])
        elif synop.section1.a5 == "4" and synop.section1.ppp5 != "000" :
            err.append(["Le groupe de la tendance barométrique 5appp est invalide. Si a=0 donc ppp=000", pos])
        elif synop.section1.ppp5 == "000" and synop.section1.a5 not in ["0", "4", "5"]:
            err.append(["Le groupe de la tendance barométrique 5appp est invalide. Si ppp=000 donc les valeurs possibles de a sont 0,4,5", pos])
        elif synop.section1.a5 == "/" and synop.section1.ppp5 != "///" :
            err.append(["Le groupe de la tendance barométrique 5appp est invalide. Si a = / alors ppp = ///", pos])
        elif synop.section1.a5 != "/" and synop.section1.ppp5 == "///" :
            err.append(["Le groupe de la tendance barométrique 5appp est invalide. Si a ≠ / alors ppp ≠ ///", pos])
        pos += 6
    
    #6RRRtr
    if not automatic_station:
        if synop.section1.RRR == "000" and synop.section3.regional_data and synop.section3.regional_data[2:] != "00":
            err.append(["Au niveau du groupe 6RRRtr de la section 1, la quantité de précipitation RRR = 000 donc le groupe 0TgTgRcRt de la section 3 est obligatoire et RcRt = 00", pos])
        #-------------------------------------------- Règle Ajoutée TODO
        if synop.section1.RRR and synop.section3.regional_data and '/' not in synop.section1.RRR and int(synop.section1.RRR) > 0 and (synop.section3.regional_data[2:] == "00" or "/" in synop.section3.regional_data[2:]):
            err.append(["Au niveau du groupe 6RRRtr de la section 1, la quantité de précipitation RRR > 000 donc le groupe 0TgTgRcRt de la section 3 est obligatoire et RcRt ≠ 00 ≠ //", pos])
        #--------------------------------------------
        # elif synop.section1.RRR and synop.section1.RRR != "000" and synop.section1.RRR != "///":
        #     #Station 24h/24h
        #     if synop.section0.GG in ["00","12"] :
        #         if synop.section3.regional_data and synop.section3.regional_data[-1] not in ["1","2","3","4","5","6"]:
        #             err.append(["Incohérence entre les groupes 6RRRtr de la section 1 et 0TgTgRcRt. A 00h et 12h, si RRR ≠ 000 alors Rt =1,2,3,4,5,6", pos])
        #         if not synop.section1.ww :
        #             err.append(["Incohérence entre les groupes 6RRRtr de la section 1 et 7wwW1W2. A 00h et 12h, le groupe 7wwW1W2 est obligatoire", pos])
        #     elif synop.section0.GG == "06" :
        #         if synop.section3.regional_data and synop.section3.regional_data[-1] == '0':
        #             err.append(["Incohérence entre les groupes 6RRRtr de la section 1 et 0TgTgRcRt. A 06h , si RRR ≠ 000 alors Rt =1,2,3,4,5,6,7,8,9", pos])
        if synop.section0.GG in ["00","12"] and synop.section1.tr != "1" :
            err.append(["Au niveau du groupe 6RRRtr de la section 1, La valeur de tr = 1 au niveau des messages SYNOP des heures synoptiques GG=00 ou GG=12", pos+4])
        if synop.section0.GG == "06" and synop.section1.tr != "4" :
            err.append(["Au niveau du groupe 6RRRtr de la section 1, La valeur de tr = 4 au niveau des messages SYNOP de l'heure synoptique GG=06", pos+4])
        if synop.section0.GG == "18" and synop.section1.tr != "2" :
            err.append(["Au niveau du groupe 6RRRtr de la section 1, La valeur de tr = 2 au niveau des messages SYNOP de l'heure synoptique GG=18", pos+4])
        if entete.T1T2 == "SM" and not synop.section1.RRR :
            err.append(["Synop principal T1T2 = SM, Le groupe 6RRRtr de la section 1 est obligatoire", pos])
        elif entete.T1T2 == "SI" and synop.section1.RRR :
            err.append(["Synop intermédiaire T1T2 = SI, Le groupe 6RRRtr de la section 1 est omis obligatoirement", pos])
        
        if not synop.section1.RRR and synop.section3.regional_data :
            err.append(["Le groupe 6RRRtr de la section 1 est omis alors le groupe 0TgTgRcRt de la section 3 doit etre omis", pos])
        if synop.section1.RRR :
            pos += 6

    #7wwW1W2
    phen_c9 = False
    if not automatic_station and synop.section1.ww :
        if '/' not in synop.section1.VV and '/' not in synop.section1.ww:
            if 42 <= int(synop.section1.ww) <= 49 and (10 <= int(synop.section1.VV) <= 89 or 94 <= int(synop.section1.VV) <= 99) :
                err.append(["Incohérence entre les groupes irixhVV et 7wwW1W2. la présence d'un phénomène hydrométéore donc la visibilité doit etre inférieure à 1 km", pos])
            if int(synop.section1.VV) < 10 and (int(synop.section1.ww) < 4 or int(synop.section1.ww) == 4 or 10 <= int(synop.section1.ww) <= 16 or 20 <= int(synop.section1.ww) <= 29 or int(synop.section1.ww) == 40) :
                err.append(["Incohérence entre les groupes irixhVV et 7wwW1W2. Visibilité inférieure à 1 km alors que le temps présent n’indique aucun phénomène réduisant la visibilité", pos])
            # if (int(synop.section1.VV) < 60 or 90 <= int(synop.section1.VV) <= 96) and int(synop.section1.ww) <= 3 :
            #     err.append(["Incohérence entre les groupes irixhVV et 7wwW1W2. Visibilité inférieure à 10 km alors que le temps présent indique qu’il n’existe pas de météores excepté des photométéores", pos])
            if (60 <= int(synop.section1.VV) <= 89 or 97 <= int(synop.section1.VV) <= 99) and (4 <= int(synop.section1.ww) <= 7 or 38 <= int(synop.section1.ww) <= 39) :
                err.append(["Incohérence entre les groupes irixhVV et 7wwW1W2. Visibilité supérieure à 10 km alors que le temps présent indique la présence d’un phénomène réduisant la visibilité", pos])
            if (int(synop.section1.ww) == 11 or int(synop.section1.ww) == 12 or int(synop.section1.ww) == 28 or int(synop.section1.ww) == 40) and (0 <= int(synop.section1.VV) <= 9 or 90 <= int(synop.section1.VV) <= 93) :
                err.append(["Incohérence entre les groupes irixhVV et 7wwW1W2. Le temps présent indique la présence d’un phénomène réduisant la visibilité au cours de l'heure précédente alors que la visibilité inférieure à 1 km au moment de l'observation", pos])
            if int(synop.section1.ww) == 10 and (0 <= int(synop.section1.VV) < 10 or 50 < int(synop.section1.VV) <= 93 or int(synop.section1.VV) > 96) :
                err.append(["Incohérence entre les groupes irixhVV et 7wwW1W2. Le temps présent indique la présence d’un phénomène dont la visibilité est entre 1 km et 5 km au moment de l'observation", pos])

        
        if synop.section1.Nh and '/' not in synop.section1.ww :
            if synop.section1.Nh == '0' and (50 <= int(synop.section1.ww) <= 75 or 77 <= int(synop.section1.ww) <= 99) :
                err.append(["Incohérence entre les groupes 8NhCLCMCH et 7wwW1W2. Si Nh=0 et {50 ≤ ww ≤ 75 ou 77 ≤ ww ≤ 99} alors erreur", pos])

        if synop.section1.N == "9" and '/' not in synop.section1.ww and not(4 < int(synop.section1.ww ) < 9) and (  int(synop.section1.ww)<16 or 18 < int(synop.section1.ww ) < 29 or int(synop.section1.ww) in [36,37,40,41,42,44,46,48]):
            err.append(["Incohérence entre les groupes Nddff et 7wwW1W2. N = 9 donc le temps présent ww doit indiquer la présence d’un phénomène (16 ≤ ww ≤ 18 ou 30 ≤ ww ≤ 35 ou 38 ≤ ww ≤ 39 ou ww = 43 ou ww = 45 ou ww = 47 ou ww ≥ 49)", pos])
        elif synop.section1.N != "9" and '/' not in synop.section1.ww and int(synop.section1.ww) in [43,45,47,49]:
            err.append(["Incohérence entre les groupes Nddff et 7wwW1W2. N ≠ 9 donc le temps présent ww ne doit pas indiquer la présence d’un phénomène (ww = 43 ou ww = 45 ou ww = 47 ou ww = 49)", pos])
        elif synop.section1.N == "0" and '/' not in synop.section1.ww and (int(synop.section1.ww) == 3 or 14 <= int(synop.section1.ww ) <= 17 or 80 <= int(synop.section1.ww ) <= 99 ) :
            err.append(["Incohérence entre les groupes Nddff et 7wwW1W2. N = 0 donc le temps présent ww doit indiquer la présence d’un phénomène (00 ≤ ww ≤ 02 ou 04 ≤ ww ≤ 13 ou 18 ≤ ww ≤ 79)", pos])
        elif '/' not in synop.section1.N and int(synop.section1.N) < 5 and '/' not in synop.section1.ww and (50 <= int(synop.section1.ww) <= 59) :
            err.append(["Incohérence entre les groupes Nddff et 7wwW1W2. Si N < 5 et 50 ≤ ww ≤ 59 alors erreur", pos])
        elif '/' not in synop.section1.N and int(synop.section1.N) < 3 and '/' not in synop.section1.ww and (60 <= int(synop.section1.ww) <= 69 or 72 <= int(synop.section1.ww) <= 75 or 77 <= int(synop.section1.ww) <= 79  ) :
            err.append(["Incohérence entre les groupes Nddff et 7wwW1W2. Si N<3 et {60 ≤ ww ≤ 69 ou 72 ≤ ww ≤ 75 ou 77 ≤ ww ≤ 79} alors erreur", pos])
        if '/' not in synop.section1.ww and 95 <= int(synop.section1.ww ) <= 99 :
            phen_c9 = True
        elif '/' not in synop.section1.ww and 0 <= int(synop.section1.ww ) <= 3 and synop.section1.W1 in ['0','1','2'] :
            err.append(["Incohérence dans le groupe 7wwW1W2. Si 00 ≤ ww ≤ 03 alors W1 > 2", pos])
        if synop.section1.W1 != '/' and synop.section1.W2 != '/' and int(synop.section1.W1) < int(synop.section1.W2) :
            err.append(["Incohérence dans le groupe 7wwW1W2. La condition est W1 ≥ W2", pos])
        elif synop.section1.W1 != '/' and 0 <= int(synop.section1.W1) <= 2 and synop.section1.W1 != synop.section1.W2 :
            err.append(["Incohérence dans le groupe 7wwW1W2. La condition est la suivante : si 0 ≤ W1 ≤ 2 alors W1 = W2", pos])
        elif synop.section1.W1 and synop.section1.W1 in ['5','6','7','8'] and synop.section1.RRR and synop.section1.RRR == "000":
            err.append(["Incohérence entre les groupes 6RRRtr et 7wwW1W2. Vérfier la cohérence entre les précipitations RRR et le temps passé W1", pos])
        if synop.section1.W2 == '0' and synop.section1.N in ['5','6','7','8','/'] :
            err.append(["Incohérence entre les groupes Nddff et 7wwW1W2. Si W2 = 0 alors (N < 5 ou N = 9)", pos])
        #elif synop.section1.W2 == '2' and synop.section1.N in ['0','1','2','3','4','/'] :
        #    err.append(["Incohérence entre les groupes Nddff et 7wwW1W2. Si W2 = 2 alors (N > 4)", pos])
        if synop.section1.N and '/' not in synop.section1.N and synop.section1.W2 and '/' not in synop.section1.W2 and int(synop.section1.N) <= 4 and int(synop.section1.W2) == 2:
            err.append([" Incohérence entre les groupes Nddff et 7wwW1W2. Si W2 = 2 alors (N > 4).", pos])

        if synop.section1.RRR :
            if ((synop.section1.W1 in ['5','6','7','8'] or (synop.section1.W1 == '9' and synop.section1.W2 in ['5','6','7','8'])) and synop.section1.RRR == '000') :
                err.append(["Incohérence entre les groupes 6RRRtr et 7wwW1W2. Vérfier la cohérence entre les précipitations RRR et le temps passé W1, W2", pos])
        pos += 6        

    #8NhCLCMCH
    cb_exists = False
    if not automatic_station and synop.section1.Nh :
        if synop.section1.N != "/" and synop.section1.Nh != "/" and not int(synop.section1.Nh) <= int(synop.section1.N):
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, La valeur de Nh doit être inférieure à la nébulosité totale N du groupe Nddff", pos+1])
        if synop.section1.Nh == '0' and (synop.section1.CL != "0" or synop.section1.CM != "0" or synop.section1.h != "9") :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, La valeur de Nh est nulle donc CLCM = 00 et h = 9", pos+1])
        if synop.section1.Nh == '0' and synop.section1.CH in ["0","/"]  :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, La valeur de Nh est nulle donc CH ≠ 0 et CH ≠ /", pos+1])
        if synop.section1.CL == "0" and synop.section1.CM == "0" and synop.section1.Nh != "0" :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, La valeur de Nh doit être nulle car CLCM = 00 ", pos+1])
        if synop.section1.Nh != "/" and 1 <= int(synop.section1.Nh) <= 8 and synop.section1.CL == "0" and synop.section1.CM == "0" :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, La valeur de 1 ≤ Nh ≤ 8 alors qu'aucun nuage de type CL ou CM existe", pos+1])
        if synop.section1.N != "/" and int(synop.section1.N) >= 1 and synop.section1.Nh == "0" and synop.section1.CH == "0" :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, La valeur de N ≥ 1 et Nh = 0 alors qu'aucun nuage de type CH existe", pos+1])
        if synop.section1.N != "/" and 1 <= int(synop.section1.N) <= 8 and synop.section1.Nh == "/" :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, La valeur de 1 ≤ N ≤ 8 alors que Nh = /", pos+1])
        if synop.section1.Nh != "/" and 1 <= int(synop.section1.Nh) <= 8 and synop.section1.CL in ['0','/'] and synop.section1.CM == "0" :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, La valeur de 1 ≤ Nh ≤ 8 et CL = "+synop.section1.CL+" alors que CM = 0", pos+1])
        if synop.section1.Nh == "8" and synop.section1.CL not in ['/','0'] and (synop.section1.CM != '/' or synop.section1.CH != '/'):
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, La valeur de Nh = 8 et CL existe alors CM = / et CH = /", pos+1])
        if synop.section1.Nh == "8" and synop.section1.CL == '0' and synop.section1.CH != '/' :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, La valeur de Nh = 8 et CL = 0 alors CM existe et CH = /", pos+1])
        if synop.section1.N != "/" and 0 < int(synop.section1.N) < 9 and synop.section1.Nh == '0' and synop.section1.CL == '0' and synop.section1.CM == '0' and synop.section1.CH == '0' :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, Si 0 < N < 9 alors (Nh ≠ 0 ou CL ≠ 0 ou CM ≠ 0 ou CH ≠ 0)", pos+1])
        if synop.section1.CL == '0' and synop.section1.CH == '0' and synop.section1.N != synop.section1.Nh :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, CL = 0 et CH = 0 alors N = Nh", pos+1])
        if synop.section1.CM == '0' and synop.section1.CH == '0' and synop.section1.N != synop.section1.Nh :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, CM = 0 et CH = 0 alors N = Nh", pos+1])
        if synop.section1.CL not in ['0','/'] and synop.section1.Nh in ['0','/']:
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, CL existe alors Nh > 0", pos+1])
        if synop.section1.CM not in ['0','/'] and synop.section1.Nh in ['0','/']:
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, CM existe alors Nh > 0", pos+1])
        if synop.section1.CL == '0' and synop.section1.CM == '/':
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, CL = 0 alors CM ≠ /", pos+1])
        if synop.section1.CM == '0' and synop.section1.CH == '/':
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, CM = 0 alors CM ≠ /", pos+1])
        if synop.section1.CM == '/' and synop.section1.CH != '/':
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, CM = / alors CH = /", pos+1])
        if synop.section1.CL in ['3','9'] :
            cb_exists = True
        if synop.section1.CH == '7' and synop.section1.N != '8' :
            err.append(["Au niveau du groupe 8NhCLCMCH de la section 1, CM = 7 alors CH ≠ 8", pos+1])
        pos += 6

    #9GGgg
    if synop.section1.GG :
        pos += 6 
    
    if synop.section3.sec333 :
        pos +=4 

    if synop.section3.sec333 and not (synop.section3.regional_data and synop.section3.TxTxTx and synop.section3.TnTnTn and synop.section3.Ejjj
                                      and synop.section3.E_snow and synop.section3.sss_snow and synop.section3.j1j2j3j4
                                      and synop.section3.j5j6j7j8j9 and synop.section3.RRR and synop.section3.tr and synop.section3.R24R24R24R24
                                      and synop.section3.NsChshs and synop.section3.SPSPspsp and synop.section3.add8000):
        err.append(["La section 3 doit au moins contenir un groupe", 1])

    #0TgTgRcRt
    if synop.section3.regional_data :
        # if "/" not in synop.section3.regional_data[:2] :
        #     if "/" not in synop.section1.TTT_temperature and int(synop.section3.regional_data[:2] + "0") > float(synop.section1.TTT_temperature):
        #         err.append(["Incohérence entre les groupes 1SnTTT et 0TgTgRcRt. La température TgTg doit etre inférieure à TTT ", pos])
        #     if synop.section3.TnTnTn and "/" not in synop.section3.TnTnTn and int(synop.section3.regional_data[:2]  + "0") > int(synop.section3.TnTnTn):
        #         err.append(["Incohérence entre les groupes 2SnTnTnTn et 0TgTgRcRt. La température TgTg doit etre inférieure à TnTnTn ", pos])
        # if synop.section0.GG == "06" and "/" in synop.section3.regional_data[:2] :
        #     err.append(["La température TgTg du groupe 0TgTgRcRt doit etre calculé dans les messages de l'heure GG = 06", pos])
        if synop.section0.GG != "06" and synop.section3.regional_data[:2] != "//":
            err.append(["La température TgTg = // du groupe 0TgTgRcRt dans tous les messages sauf de l'heure GG = 06", pos])
        if synop.section0.GG in ["03","09","15","18","21"] :
            err.append(["Le groupe 0TgTgRcRt est omis obligatoirement dans les heures synoptiques GG = 03,09,15,21,18 ", pos])
        if "/" in synop.section3.regional_data[:2] and synop.section3.regional_data[:2] != "//":
            err.append(["La température TgTg du groupe 0TgTgRcRt ne peut pas contenir le caractère / associé avec un autre caractère", pos])
        if "/" not in synop.section3.regional_data[:2]:
            temperature_sol = int(synop.section3.regional_data[:2])
            if temperature_sol >= 50:
                temperature_sol = - (temperature_sol - 50)
            if synop.section3.TxTxTx and "/" not in synop.section3.TxTxTx:
                temperature_maximale = float(synop.section3.TxTxTx)
                if temperature_sol > temperature_maximale:
                    err.append(["La température du sol TgTg du groupe 0TgTgRcRt ne peut pas être supérieure à la température maximal TxTxTx du 1snTxTxTx", pos])
            if synop.section3.TnTnTn and "/" not in synop.section3.TnTnTn:
                temperature_minimale = float(synop.section3.TnTnTn)
                if temperature_sol > temperature_minimale:
                    err.append(["La température du sol TgTg du groupe 0TgTgRcRt ne peut pas être supérieure à la température minimal TnTnTn du 2snTnTnTn", pos])
            if synop.section1.TTT_temperature and '/' not in synop.section1.TTT_temperature and temperature_sol > float(synop.section1.TTT_temperature):
                err.append(["La température du sol TgTg du groupe 0TgTgRcRt ne peut pas être supérieure à la température du thermomètre sec 2snTTT", pos])
        if synop.section3.regional_data[-1] == "1":
            if not synop.section1.CL : 
                err.append(["L'indicateur Rt = 1 du groupe 0TgTgRcRt nécessite l'existance du groupe des nuages 8NhCLCMCH ", pos+4])
            if (synop.section1.CL == "/" or synop.section1.CL == "0") and (synop.section1.CM == "/" or synop.section1.CM == "0") :
                err.append(["L'indicateur Rt = 1 du groupe 0TgTgRcRt nécessite l'existance des nuages de type CL ou CM, au niveau du groupe 8NhCLCMCH ", pos+4])
        pos += 6 
    else :
        if synop.section0.GG == "06" :
            err.append(["Le groupe 0TgTgRcRt de la section 3 est obligtaoire et la température TgTg doit etre calculée dans les messages de l'heure GG = 06", pos])
        if synop.section0.GG in ["00","06","12"] and not automatic_station :
            err.append(["Le groupe 0TgTgRcRt de la section 3 est obligatoire pour les messages des heures synoptiques GG=00,06,12", pos])

    #1SnTxTxTx
    if synop.section3.TxTxTx :
        if "/" not in synop.section3.TxTxTx and "/" not in synop.section1.TTT_temperature and float(synop.section3.TxTxTx) < float(synop.section1.TTT_temperature) :
            err.append(["Incohérence entre les groupes 1SnTTT et 1SnTxTxTx. La température maximale TxTxTx doit etre supérieure à TTT ", pos])
        pos +=6
    else :
        if synop.section0.GG == "18" :
            err.append(["Le groupe de la température maximale 1SnTxTxTx est obligatoire dans les messages de l'heure GG = 18", pos])

    #2SnTnTnTn
    if synop.section3.TnTnTn :
        if "/" not in synop.section3.TnTnTn and "/" not in synop.section1.TTT_temperature and float(synop.section3.TnTnTn) > float(synop.section1.TTT_temperature) :
            err.append(["Incohérence entre les groupes 1SnTTT et 2SnTnTnTn. La température minimale TnTnTn doit etre inférieure à TTT ", pos])
        pos +=6
    else :
        if synop.section0.GG == "06" :
            err.append(["Le groupe de la température minimale 2SnTnTnTn est obligatoire dans les messages de l'heure GG = 06", pos])

    #3Ejjj
    if synop.section3.Ejjj :
        pos +=6
    
    #4E'sss
    if synop.section3.E_snow:
        #-------------------------------------------- Règle Ajoutée TODO
        if synop.section3.E_snow == "0000" or synop.section3.E_snow == "////":
            err.append(["Le groupe E'sss doit être omis s'il ne contient aucune information", pos])
        if synop.section3.E_snow[0] != "/" and synop.section3.regional_data and "/" not in synop.section3.regional_data[:2]:
            temperature_sol = int(synop.section3.regional_data[:2])
            if temperature_sol >= 50:
                temperature_sol = - (temperature_sol - 50)
            etat_sol = int(synop.section3.E_snow[0])
            if etat_sol == 0 and temperature_sol > 3:
                err.append(["Valeur de l'état du sol E' du groupe E'sss est incohérente avec la valeur de la température du sol TgTg du groupe 0TgTgRcRt", pos])
            if 5 <= etat_sol <= 8 and temperature_sol > 0:
                err.append(["Valeur de l'état du sol E' du groupe E'sss est incohérente avec la valeur de la température du sol TgTg du groupe 0TgTgRcRt", pos])
            if '/' not in synop.section3.E_snow[1:]:
                couche_neige = int(synop.section3.E_snow[1:])
                if (etat_sol == 1 or etat_sol == 5) and couche_neige != 998:
                    err.append(["Valeur de l'état du sol E' et celle de sss du groupe E'sss sont incohérentes entre elles", pos])
                if (2 <= etat_sol <= 4 or 6 <= etat_sol <= 8) and couche_neige == 998:
                    err.append(["Valeur de l'état du sol E' et celle de sss du groupe E'sss sont incohérentes entre elles", pos])
                if etat_sol == 9 and (couche_neige < 15 or couche_neige == 999 or couche_neige == 998 or couche_neige == 997):
                    err.append(["Valeur de l'état du sol E' et celle de sss du groupe E'sss sont incohérentes entre elles", pos])
        #-------------------------------------------- 
        pos +=6
    
    #5j1j2j3j4
    if synop.section3.j1j2j3j4:
        pos +=6
    
    #j5j6j7j8j9
    if synop.section3.j5j6j7j8j9:
        pos +=6
    
    #6RRRtr
    if synop.section3.RRR:
        pos +=6
    
    #7R24R24R24R24
    if synop.section3.R24R24R24R24:
        pos +=6
    
    #8NsChshs
    if synop.section3.NsChshs :
        if len(synop.section3.NsChshs) == 1 and synop.section3.NsChshs[0].Ns == "9" and synop.section3.NsChshs[0].C == "/" and synop.section3.NsChshs[0].hshs == "//" and synop.section1.N != "9":
            err.append(["Le groupe 8NsChshs = 89/// donc la nébulosité totale N = 9 du groupe Nddff et le groupe 8NhCLCMCH est omis", pos])
        elif len(synop.section3.NsChshs) == 1 and synop.section3.NsChshs[0].Ns == "9" and synop.section3.NsChshs[0].C == "/" and synop.section3.NsChshs[0].hshs == "//" :
            pass
        elif not synop.section1.Nh :
            err.append(["Le groupe 8NsChshs existe donc le groupe 8NhCLCMCH est obligatoire", pos])
        else :
            if synop.section3.NsChshs[0].C in ["0","1","2"] :
                if synop.section1.CH in ["/","0"] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si C = " + synop.section3.NsChshs[0].C +" alors CH appartient a l'intervalle [1,9]", pos+2])
                if synop.section1.h != "9" :
                    err.append(["Incohérence entre les groupes irixhVV et 8NsChshs. Si C = " + synop.section3.NsChshs[0].C +" alors h = 9", pos+2])
            elif synop.section3.NsChshs[0].C in ["3","4","5"] :
                if synop.section1.CM in ["/","0"] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si C = " + synop.section3.NsChshs[0].C +" alors CM appartient a l'intervalle [1,9]", pos+2])
                if synop.section1.h not in ["8","9"] :
                    err.append(["Incohérence entre les groupes irixhVV et 8NsChshs. Si C = " + synop.section3.NsChshs[0].C +" alors h = 8 ou h = 9", pos+2])
            elif synop.section3.NsChshs[0].C in ["6","7","8","9"] :
                if synop.section1.CL in ["/","0"] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si C = " + synop.section3.NsChshs[0].C +" alors CL appartient a l'intervalle [1,9] ", pos+2])
                if synop.section1.h != "/" and not (0 <= int(synop.section1.h) <= 7) :
                    err.append(["Incohérence entre les groupes irixhVV et 8NsChshs. Si C = " + synop.section3.NsChshs[0].C +" alors h appartient a l'intervalle [0,7]", pos+2])            
            if synop.section1.CL != "0" and synop.section1.CL != "/" :
                if synop.section3.NsChshs[0].C not in ["6","7","8","9"] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si un nuage de type CL existe alors les valeurs possibles de C= 6,7,8,9", pos+2])
            elif synop.section1.CM != "0" and synop.section1.CM != "/" :
                if synop.section3.NsChshs[0].C not in ["3","4","5"] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si un nuage de type CL n'existe pas et de type CM existe alors les valeurs possibles de C= 3,4,5", pos+2])
            elif synop.section1.CH != "0" and synop.section1.CH != "/" :
                if synop.section3.NsChshs[0].C not in ["0","1","2"] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si des nuages de type CL et CM n'existent pas et de type CH existe alors les valeurs possibles de C= 0,1,2", pos+2])
            cpt = 0 
            cb = False      # Cumulonimbus
            cb_exists_sec3 = False
            for nschshs in synop.section3.NsChshs :
                cpt = cpt + 1
                if nschshs.C == '9' :
                    cb_exists_sec3 = True
                if "/" not in nschshs.C and "/" not in nschshs.hshs and 6 <= int(nschshs.C) <= 9 and not ( int(nschshs.hshs) <= 56 or 90 <= int(nschshs.hshs) <= 97 ) :
                    err.append(["Incohérence entre les groupes 8NsChshs. Le genre de nuages C = " + nschshs.C + " ne correspond pas à la hauteur hshs = " + nschshs.hshs , pos])
                if "/" not in nschshs.C and "/" not in nschshs.hshs and 3 <= int(nschshs.C) <= 5 and not ( 56 < int(nschshs.hshs) < 70 or 98 <= int(nschshs.hshs) <= 99 ) :
                    err.append(["Incohérence entre les groupes 8NsChshs. Le genre de nuages C = " + nschshs.C + " ne correspond pas à la hauteur hshs = " + nschshs.hshs , pos])
                if "/" not in nschshs.C and "/" not in nschshs.hshs and 0 <= int(nschshs.C) <= 2 and not ( 70 <= int(nschshs.hshs) < 90 or  int(nschshs.hshs) == 99 ) :
                    err.append(["Incohérence entre les groupes 8NsChshs. Le genre de nuages C = " + nschshs.C + " ne correspond pas à la hauteur hshs = " + nschshs.hshs , pos])
                if nschshs.Ns == '9' and (nschshs.C != '/' or synop.section1.N != '9') :
                    err.append(["Incohérence dans le groupe 8NsChshs. Ns = 9 alors C = / et N = 9" , pos])
                if nschshs.Ns != '/' and  synop.section1.N != '/' and int(nschshs.Ns) > int(synop.section1.N) :
                    err.append(["Incohérence entre les groupes Nddff et 8NsChshs. Ns doit être inférieure ou égale à N", pos])
                if nschshs.Ns not in ['0','9','/'] and nschshs.C == '/' :
                    err.append(["Incohérence dans le groupe 8NsChshs. Si 1 ≤ Ns ≤ 8 alors C ≠ /" , pos])
                if nschshs.C in ['4','5'] and synop.section1.CM in ['3','4','5','6','8'] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si (3 ≤ CM ≤ 6 ou CM = 8) alors (C ≠ 4 et C ≠ 5)", pos])
                elif nschshs.C == '3' and synop.section1.CM in ['1','2'] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si (CM = 1 ou CM = 2) alors C ≠ 3", pos])
                elif nschshs.C =='2' and synop.section1.CH in ['1','2','3','4'] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si 1 ≤ CH ≤ 4 alors C ≠ 2", pos])
                elif nschshs.C =='0' and synop.section1.CH in ['7','8'] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si 7 ≤ CH ≤ 8 alors C ≠ 0", pos])
                elif nschshs.C =='1' and synop.section1.CH not in ['9','/'] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si 0 ≤ CH ≤ 8 alors C ≠ 1", pos])
                if nschshs.C =='5' and synop.section1.CM not in ['2','7'] :
                    err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. Si C = 5 alors (CM = 2 ou CM = 7)", pos])
                if cpt != 1 :
                    if not hshs_control (synop.section3.NsChshs[cpt-2].hshs, nschshs.hshs) :
                        err.append(["Incohérence entre les groupes 8NsChshs. L’ordre de transmission des groupes va des niveaux inférieurs vers les niveaux supérieurs", pos])
                if cpt == 2 :
                    if nschshs.Ns!="/" and  int(nschshs.Ns) < 3 :
                        if nschshs.C == "9" :
                            cb = True
                        else :
                            err.append(["Incohérence entre les groupes 8NsChshs. L'étendue de la deuxieme couche (masse) est plus petite que deux octas (Ns < 3)", pos])
                if cpt == 3 :
                    if cb :
                        if nschshs.Ns!="/" and  int(nschshs.Ns) < 3 :
                            err.append(["Incohérence entre les groupes 8NsChshs. L'étendue de la deuxieme couche (masse) sans compter celle de CB est plus petite que deux octas (Ns < 3)", pos])
                    elif nschshs.Ns!="/" and  int(nschshs.Ns) < 5 :
                        if nschshs.C == "9" :
                            cb = True
                        else :
                            err.append(["Incohérence entre les groupes 8NsChshs. L'étendue de la troisième couche (masse) est plus petite que quatre octas (Ns < 5)", pos])
                if cpt == 4 :
                    if nschshs.C == "9" :
                        cb = True
                    if not cb :
                        err.append(["Incohérence entre les groupes 8NsChshs. Le nombre maximale de couches sans la présence de CB est 3", pos])
                    elif nschshs.Ns!="/" and  int(nschshs.Ns) < 5 :
                        err.append(["Incohérence entre les groupes 8NsChshs. L'étendue de la troisième couche (masse) sans compter celle de CB est plus petite que quatre octas (Ns < 5)", pos])
            if (cb_exists and not cb_exists_sec3) or (not cb_exists and cb_exists_sec3) :
                err.append(["Incohérence entre les groupes 8NhCLCMCH et 8NsChshs. La présence de CB doit être dans les 2 groupes à la fois.", pos])
            if phen_c9 and not cb_exists_sec3 :
                err.append(["Incohérence entre les groupes 7wwW1W2 et 8NsChshs. La présence d'un phénomène 95 ≤ ww ≤ 99 alors C = 9 dans un des groupes 8NsChshs", pos])
        pos = pos + 6*len(synop.section3.NsChshs)   

    
    #9SPSPspsp
    if synop.section3.SPSPspsp :
        group9 = re.finditer("9[0-9/]{4}", synop.section3.SPSPspsp )
        for sp in group9 :
            if not re.match("(918[0-9/]{2})|(95[0-9/]{3})", sp.group(0)) :
                err.append(["Le groupe 9SPSPspsp de la section 3 est invalide. Il est possible d'inclure les 9SpSpspsp = 918SVs ou 9SpSpspsp = 95DaNmN3 ", pos])
    return err      
        
def hshs_control (hshs1, hshs2) :
    if "/" not in hshs1 and "/" not in hshs2 :
        if 0 <= int(hshs1) <= 89 and 0 <= int(hshs2) <= 89 :
            return int(hshs1) <= int(hshs2)
        elif 90 <= int(hshs1) <= 99 and 90 <= int(hshs2) <= 99 :
            return int(hshs1) <= int(hshs2)
        else :
            if 50 < int(hshs1) < 56 or 50 < int(hshs2) < 56 :
                return False
            hshs1_cor = hshs1
            hshs2_cor = hshs2
            for hauteur in hshs_correspondance_dict :
                if hshs_correspondance_dict[hauteur]["min"] <= int(hshs1) <= hshs_correspondance_dict[hauteur]["max"] :
                    hshs1_cor = hauteur
                if hshs_correspondance_dict[hauteur]["min"] <= int(hshs2) <= hshs_correspondance_dict[hauteur]["max"] :
                    hshs2_cor = hauteur
            return int(hshs1_cor) <= int(hshs2_cor)
    else :
        return True
          
def correct_apicorrection (arr_error) :
    errors = []
    for err in arr_error :
        err_msg = []
        for msg_err in err[1] :
            err_msg.append(msg_err[0])
        try :
            pos = err[1][0][1]
        except :
            pos = -1
        errors.append({"message" : err[0], "message_erreurs" : err_msg, "position" : pos})
    return errors

def formate_synop_bulletin_update_positionV2(originalcontent, entete, arr_msg ) :
    content = originalcontent
    msgs_len = 0
    entete_match = re.search(".*(" + entete + ")", content,flags=re.DOTALL)
    if entete_match :
        msgs_len += len(entete_match.group(0))
    else:
        entete_match = re.search(".*(" + entete[:18] + ")", content,flags=re.DOTALL)
        msgs_len += len(entete_match.group(0))
    first = True 
    msg_prec = entete_match.group(0)
    content = content.replace(msg_prec, "")
    for msg in arr_msg :
        regex_msg = "|".join(msg["message"].replace("=", "").split())
        if first :
            msg_match = re.search("(AAXX)(" + regex_msg + "|\n|\r|\s)+=", content)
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
                if msg["position"] > 0 and len(msg["message"][:msg["position"]-1].split()) != 1  : 
                    whitespace_count = re.search("(" + regex_msg_pos + "|\s|\r|\n)+"+msg["message"][:msg["position"]-1].split()[-1],msg_act )
                elif len(msg["message"][:msg["position"]-1].split()) == 1 :
                    whitespace_count = re.search("(\s|\r|\n)*"+msg["message"][:msg["position"]-1].split()[-1],msg_act )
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

