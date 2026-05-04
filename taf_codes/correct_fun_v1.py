import re
from taf_codes.decode_fun import *
from datetime import datetime, timedelta, timezone
import pandas as pd



def correct_taf_message(entete, message, bulletin_date = None) :
    # Lancement de la correction d’un bulletin TAF
    # entete : entête du message
    # message : (str) entête + contenu
    # bulletin_date : (datetime) date du message
    # arr_metar : (array[str,array[str,int]]) tableau de message et tableau des erreurs avec leurs positions


    error_msg = ""
    arr_taf = []
    errors = []
    exist = False 

    bulletin_decoded = {}
    if isinstance(message, str) :
        content = " ".join(message.split())
    else :
        content = str(b" ".join(message.split()))
    content = content.replace("=", " =")
    content = content.replace(entete, "")
    
    bulletin_decoded['bulletin'] = message
    bulletin_decoded['entete'] = check_entete(entete)
    bulletin_decoded['messages'] = []
    messages_match = re.finditer('TAF[^=]*=', content)
    for msg in messages_match :
        exist = True
        decoded_msg = decode_taf_msg(msg.group(0))
        # if decoded_msg :
        #     bulletin_decoded['messages'].append(decoded_msg)
        if not decoded_msg :
            errors = correct_taf_syntax_errors(msg.group(0))
        else :
            errors = correct_taf_logical_errors(bulletin_decoded['entete'], decoded_msg, bulletin_date)
        arr_taf.append([str.replace(msg.group(0) , " =", "="), errors])
    

    if not exist :
        if not re.search("([A-Z]{4}[0-9]{2} [A-Z]{4} ([0-9]{6})( [A-Z]{3})?) NIL", " ".join(message.split())) :
            error_msg =  "Message : <" + message + ">\n"
            if re.search("TAF", content) :
                error_msg = error_msg + "Erreur : Message TAF invalide. Le caractère '=' de fin de message est manquant.\n"
                pos = 0
            elif re.search("=", content) :
                error_msg = error_msg + "Erreur : Message TAF invalide. Le mot clé 'TAF' manque avant le message.\n"
                pos = 0
            else :
                error_msg = error_msg + "Erreur : Message TAF invalide. Message attendu commençant par le mot clé 'TAF' et se terminant par le caractère '='.\n"
                pos = 0
            arr_taf.append( [message , []])
            arr_taf[0][1].append([error_msg, pos])
    return arr_taf 


def issue_time_bulletin_validaion ( year, month, dd, hh, mm, type_taf, bulletin_date = None) :
    if bulletin_date :
        today = bulletin_date.replace(microsecond=0, second=0, tzinfo=timezone.utc)
    else :
        today = datetime.now(timezone.utc).replace(microsecond=0, second=0)

    try :
        d = datetime( int(year), int(month), int(dd), hour = int(hh), minute = int(mm), tzinfo=timezone.utc).replace(microsecond=0, second=0)
        
        if type_taf == 'FC' :
            hours_6 = timedelta(hours=6)
            hours_4 = timedelta(hours= 4)
            if (today - hours_6 <= d <= today + hours_4) : 
                return True
            else :
                return False
        else :
            hours_14 = timedelta(hours=14)
            hours_12 = timedelta(hours= 12)
            if (today - hours_14 <= d <= today + hours_12) : 
                return True
            else :
                return False
    except ValueError:
        return False


def check_validity_base(yyyy1,mm1,YY1,GG1,yyyy2,mm2,YY2,GG2,type_message, bbb = False ) :
    # Vérifie les dates de validité de la partie base du message
    try :
        date1 = datetime(int(yyyy1), int(mm1), int(YY1),int(GG1),0,0,0, tzinfo=timezone.utc)
        if GG2 == '24' :
            date2 = datetime(int(yyyy2), int(mm2), int(YY2),0,0,0,0, tzinfo=timezone.utc) + timedelta(days=1)
        else :
            date2 = datetime(int(yyyy2), int(mm2), int(YY2),int(GG2),0,0,0, tzinfo=timezone.utc) 
        if date1 > date2 :
            return False
        diff = ((abs(date2 - date1)).total_seconds())/60
        if type_message == 'FC' :
            if bbb : 
                if diff <= 540 : #Y2Y2G2G2 - Y1Y1G1G1 ≤ 9h
                    return True
                else :
                    return False
            else :
                if diff == 540 : #Y2Y2G2G2 - Y1Y1G1G1 = 9h
                    return True
                else :
                    return False
        else :
            if bbb :
                if diff <= 1440 : #Y2Y2G2G2 - Y1Y1G1G1 ≤24h
                    return True
                else :
                    return False
            else :
                if diff == 1440 : #Y2Y2G2G2 - Y1Y1G1G1 =24h
                    return True
                else :
                    return False

    except :
        return False


def check_validity_trend_BECMG(yyyy1,mm1,YY1,GG1,yyyy2,mm2,YY2,GG2) :
    # Vérifier la période de validité de la partie de tendance de prévision BECMG
    try :
        date1 = datetime(int(yyyy1), int(mm1), int(YY1),int(GG1),0,0,0, tzinfo=timezone.utc)
        if GG2 == '24' :
            date2 = datetime(int(yyyy2), int(mm2), int(YY2),0,0,0,0, tzinfo=timezone.utc) + timedelta(days=1)
        else :
            date2 = datetime(int(yyyy2), int(mm2), int(YY2),int(GG2),0,0,0, tzinfo=timezone.utc) 
        if date1 > date2 :
            return False
        diff = ((abs(date2 - date1)).total_seconds())/60
        if 60 <= diff <= 240 : # 1h ≤ Y2Y2G2G2 - Y1Y1G1G1 ≤ 4h
            return True
        else :
            return False
    except :
        return False


def check_date_start_date_end_validity(yyyy1,mm1,YY1,GG1,yyyy2,mm2,YY2,GG2) :
    # Comparer entre la date de début de validité et la date de fin de validité 
    try :
        date1 = datetime(int(yyyy1), int(mm1), int(YY1),int(GG1),0,0,0, tzinfo=timezone.utc)
        if GG2 == '24' :
            date2 = datetime(int(yyyy2), int(mm2), int(YY2),0,0,0,0, tzinfo=timezone.utc) + timedelta(days=1)
        else :
            date2 = datetime(int(yyyy2), int(mm2), int(YY2),int(GG2),0,0,0, tzinfo=timezone.utc) 
        if date1 > date2 :
            return False
        else :
            return True
    except :
        return False


def get_MMYYYY_from_dd( dd, bulletin_date = None): 
    try :
        if bulletin_date :
            today = bulletin_date.replace(tzinfo=timezone.utc)        
        else :
            today = datetime.now(timezone.utc)
        yesterday = today - timedelta(days=1)
        tomorrow = today + timedelta(days=1)
        afterTomorrow = today + timedelta(days=2)
        
        if int(dd) == today.day :
            MM = today.month
            YYYY = today.year
        elif int(dd) == yesterday.day :
            MM = yesterday.month
            YYYY = yesterday.year
        elif int(dd) == tomorrow.day :
            MM = tomorrow.month
            YYYY = tomorrow.year
        elif int(dd) == afterTomorrow.day :
            MM = afterTomorrow.month
            YYYY = afterTomorrow.year
        else: 
            MM = None
            YYYY = None   
    except :
        MM = None
        YYYY = None 
    return MM, YYYY


def correct_taf_syntax_errors( message) :
    # Lancement de la correction syntaxique d’un message TAF
    err =[]
    pos = 0
    content = message

    taf = TAF()
    taf.message = content
    result = re.match("(TAF) (AMD |COR )?", content)
    if result :
        taf.type_message = result.group(1)
        if result.group(2) :
            if 'AMD' in result.group(2) :
                taf.AMD = True
            else :
                taf.COR = True


        pos = pos + len(result.group(0))
        content = content.replace(result.group(0) ,"",1)
    else :
        err.append(["Erreur syntaxique, type du message invalide. Attendu message 'TAF'.", pos]) 
        return err
    
    result = re.match("([A-Z]{4}) ", content)
    if result :
        taf.CCCC = result.group(1)

        pos = pos + len(result.group(0))
        content = content.replace(result.group(0) ,"",1)
    else :
        err.append(["Erreur syntaxique, code CCCC invalide ou espace manquant après le code CCCC.", pos])  
        return err
    
    result = re.match("([0-9]{6})Z ", content)
    if result :
        taf.YYGGgg = result.group(1)

        pos = pos + len(result.group(0))
        content = content.replace(result.group(0) ,"",1)

    else :
        err.append(["Erreur syntaxique, groupe réprésentant la date et l'heure de l'observation invalide ou manquant. Attendu groupe [YYGGggZ] déterminé par le jour du mois et l'heure de l'observation en heures et minutes UTC.", pos])
        return err
    
    result = re.match("NIL ", content)
    if result :
        taf.NIL = True
    
        pos = pos + len(result.group(0))
        content = content.replace(result.group(0) ,"",1)
    else :
        result = re.match("([0-9]{4})/([0-9]{4}) ", content)
        if result :
            taf.Y1Y1G1G1 = result.group(1)
            taf.Y2Y2G2G2 = result.group(2)

            pos = pos + len(result.group(0))
            content = content.replace(result.group(0) ,"",1)
        else :
            err.append(["Erreur syntaxique, groupe réprésentant la période de validité du message est invalide. Attendu [Y1Y1G1G1/Y2Y2G2G2] déterminé par le jour du mois et l'heure de l'observation en UTC.", pos])
            return err


        result = re.match("CNL ", content)
        if result :
            taf.CNL = True

            pos = pos + len(result.group(0))
            content = content.replace(result.group(0) ,"",1)
        else :
            #                  12     3           4            5              6
            result = re.match("((VRB)|([0-9/]{3}))(P?[0-9/]{2})(GP?[0-9/]{2})?(MPS|KT) ", content)
            if result :
                taf.ddd = result.group(1)
                taf.ff = result.group(4)
                if result.group(5) :
                    taf.fmfm = result.group(5)[1:]
                taf.uniteVent = result.group(6)

                pos = pos + len(result.group(0))
                content = content.replace(result.group(0) ,"",1)

            else :
                err.append(["Erreur syntaxique, groupe de direction et de force du vent dddff[Gfmfm]KT ou dddff[Gfmfm]MPS invalide", pos])
                if content.split() :
                    err.append(["Groupe non reconnu. Erreur syntaxique au niveau de " + content.split()[0], pos])
                return err
            
            result = re.match('((CAVOK )|(([0-9/]{4})? ((((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){0,3}) ){0,3})((((FEW|SCT|BKN|OVC|///)[0-9/]{3}(CB|TCU)? ){1,6})|(VV[0-9/]{3} )|(NSC ))?))', content)
            if result :
                if result.group(2) :
                    taf.cavok = True
                else :
                    if result.group(4) :
                        taf.VVVV = result.group(4)
                    if result.group(5) :
                        taf.ww = result.group(5).split()
                    if result.group(11) :
                        taf.cloud = decode_GroupNuage(result.group(11))
                    
                    pos = pos + len(result.group(0))
                    content = content.replace(result.group(0) ,"",1)
            else :
                err.append(["Erreur syntaxique, le groupe représentant l'état du ciel invalide. Attendu CAVOK ou visibilité horizontale dominante VVVV, éventuellement le temps présent ww et le groupe des nuages ", pos])
                if content.split() :
                    if content.split()[0] == 'CAVOK' :
                        err.append(["Groupe non reconnu. Erreur syntaxique après '" + content.split()[0], pos]+ "'")
                    else :
                        err.append(["Groupe non reconnu. Erreur syntaxique au niveau de '" + content.split()[0] + "'", pos])
                return err

            result = re.match('TX(M?[0-9/]{2})/([0-9/]{4})Z TN(M?[0-9/]{2})/([0-9/]{4})Z ', content)
            if result :
                taf.txtftf = result.group(1)
                taf.txyfyfgfgf = result.group(2)
                taf.tntftf = result.group(3)
                taf.tnyfyfgfgf = result.group(4)
            
            result = re.finditer(   "((FM[0-9]{6} )|((PROB30 |PROB40 )?(BECMG |TEMPO )?(([0-9]{4})/([0-9]{4})) ))" + 
                                    #910     12          13           14             15
                                    "(((VRB)|([0-9/]{3}))(P?[0-9/]{2})(GP?[0-9/]{2})?(MPS|KT) )?" + 
                                    #16         19           20      22                                                                                                                 28
                                    "((CAVOK )|(([0-9/]{4} )?((NSW )|((((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){0,3}) ){0,3}))((((FEW|SCT|BKN|OVC|///)[0-9/]{3}(CB|TCU)? ){1,6})|(VV[0-9/]{3} )|(NSC ))?))?" , content
                                )
            if result :
                taf.tendance =decode_tendance(content)
                for r in result :
                    pos += len(r.group(0))
                    content = content.replace(r.group(0) ,"",1)
            else :
                err.append(["Erreur syntaxique produite au niveau des groupes d'évolution ", pos])
                return err
    
    if re.search("=", content) :
        content = content.replace("=" ,"")
    

    if content.split() :
        err.append(["Groupe non reconnu. Erreur syntaxique au niveau de " + content.split()[0], pos])

    return err


def VVVV_control(VVVV) :
    # Contrôler le groupe de visibilité 
    if '/' not in VVVV and VVVV != '9999':
        if int(VVVV) < 800 :
            if int(VVVV) % 50 != 0 :
                return 'VVVV doit etre multiple de 50'
        elif 800 <= int(VVVV) < 5000 :
            if int(VVVV) % 100 != 0 :
                return 'VVVV doit etre multiple de 100'
        else :
            if int(VVVV) % 1000 != 0 :
                return 'VVVV doit etre multiple de 1000'
    return None


# def control_ww(ww_list) :
#     precipitations_existe = False 
#     Obscurcissement_existe = False 
#     autres_existe = False 
#     for ww in ww_list :
#         if re.search('DZ|RA|SN|SG|PL|GR|GS', ww) :
#             precipitations_existe = True
#         if re.search('BR|FG|FU|VA|DU|SA|HZ', ww) :
#             Obscurcissement_existe = True
#         if re.search('PO|SQ|FC|SS|DS', ww) :
#             autres_existe = True


def hshshs_control (hshshs1, hshshs2) :
    # Vérifie l'ordre des hauteurs de transmission entre deux couches des nuages
    if "/" not in hshshs1 and "/" not in hshshs2 : 
        return int(hshshs1) <= int(hshshs2)
    else :
        return True


def group_control (taf_decoded,err, pos, partie= 'base') :
    # Contrôle les groupes internes d’une prévision TAF décodée
    if '/' not in taf_decoded['ddd'] and taf_decoded['ddd'] != 'VRB' and not 0 <= int(taf_decoded['ddd']) <= 360 :
        err.append(["Erreur au niveau du groupe dddff[Gfmfm]KT de la partie "+ partie+".  Vérifiez la direction moyenne du vent ddd. ddd = '///' ou 'VRB' ou 0 <= ddd <= 360", pos]) 
    
    if taf_decoded['ff'] == '00' and taf_decoded['ddd'] != '000' :
        err.append(["Erreur au niveau du groupe dddff[Gfmfm]KT de la partie "+ partie+". la vitesse ff = 0KT alors ddd = '000' ", pos]) 

    # if '/' not in taf_decoded['ff'] and int(taf_decoded['ff'].replace('P','')) < 3 and taf_decoded['ddd'] != 'VRB' :
    #     err.append(["Erreur au niveau du groupe dddff[Gfmfm]KT de la partie base. ff = 3KT alors ddd= VRB", pos]) 
        
    if taf_decoded['fmfm'] and '/' not in taf_decoded['fmfm'] and int(taf_decoded['fmfm']) < int(taf_decoded['ff'].replace('P','')) +10 :
        err.append(["Erreur au niveau du groupe du vent dddff[Gfmfm]KT de la partie "+ partie+". la condition entre la vitesse moyenne et maximale fmfm ≥ ff + 10KT", pos])
    pos += 8
    if taf_decoded['fmfm'] :
        pos+= 3
    
    #CAVOK
    if taf_decoded['cavok'] :
        pos += 6

    else :
        vvvv_err = VVVV_control(taf_decoded['VVVV'])
        if vvvv_err  :
            err.append(["Erreur au niveau du groupe de visibilité VVVV de la partie "+ partie+"." + vvvv_err, pos])
            
        if taf_decoded['VVVV'] and not taf_decoded['cloud'] :
            err.append(["Incohérence entre les groupes VVVV et l'état du ciel de la partie "+ partie+". Si le groupe de visibilité VVVV existe alors l'état du ciel est obligatoire", 20])
        
        #VVVV
        pos += 5

        for phenomen in taf_decoded['ww'] :
            phenomenas = pd.read_csv('taf_codes/WW_names.csv')
            if phenomenas.loc[phenomenas['notation'] == phenomen,'name'].values.size == 0 :
                err.append(["Temps présent W'W' non reconnu au niveau de la partie "+ partie+". Voir 'http://codes.wmo.int/306/4678' pour les phénomènes possibles", pos]) 

            if phenomen == 'FG' and "/" not in taf_decoded['VVVV'] and int(taf_decoded['VVVV'])>= 1000 :
                err.append(["Erreur au niveau du groupe W'W' (partie "+ partie+"), si FG est utilisé seul alors VVVV < 1000m", pos]) 

            if phenomen in ["MIFG","PRFG","BCFG"] and "/" not in taf_decoded['VVVV'] and int(taf_decoded['VVVV'])< 1000 :
                err.append(["Erreur au niveau du groupe W'W' (partie "+ partie+"), si w’w’=MIFG, VCFG, BCFG alors VVVV ≥ 1000m ", pos]) 

            if re.search("BR|FG|FU|VA|DU|SA|HZ", phenomen) and not re.search("DR.*SA" , phenomen) and "/" not in taf_decoded['VVVV'] and int(taf_decoded['VVVV'])> 5000 :
                err.append(["Erreur au niveau du groupe W'W' (partie "+ partie+"), si  BR, FG, FU, VA, DU, SA ou HZ est utilisé seul alors VVVV <= 5000m", pos]) 

            if re.search("DZ|RA|SN|SG|PL|GR|GS|UP", phenomen) and not taf_decoded['cloud'] :
                err.append(["Incohérence entre les groupes W'W' et NSNSNShshshs au niveau de la partie "+ partie+", si w’w’ contient des précipitations alors NSNSNShshshs obligatoire ", pos]) 

            if phenomen in ['-RA', '-DZ'] and '/' not in taf_decoded['VVVV'] and int(taf_decoded['VVVV']) >= 5000 :
                err.append(["Erreur au niveau du groupe W'W' (partie "+ partie+"), si w’w’= -RA , -DZ alors VVVV < 5000m ", pos]) 


            pos += len(phenomen) +1

        hsCB = False
        hsTCU = False
        cpt = 0
        cond = 0
        NsNsNsprec = False
        if taf_decoded['cloud'] and len(taf_decoded['cloud'] ) > 1 :
            for nuage in taf_decoded['cloud'] :
                if cpt != 0 :   
                    if not hshshs_control(taf_decoded['cloud'][cpt-1]['hshshs'],nuage['hshshs']) :
                        err.append(["Incohérence entre les groupes NSNSNShshshs au niveau de la partie "+ partie+". L’ordre de transmission des couches des nuages va des niveaux inférieurs vers les niveaux supérieurs de hshshs", pos])
                
                    
                if not nuage['CB'] and not nuage['TCU'] :
                    if NsNsNsprec and not NsNsNs_control(NsNsNsprec,nuage['NsNsNs']) :
                        err.append(["Incohérence entre les groupes NSNSNShshshs au niveau de la partie "+ partie+". L’ordre de transmission des couches des nuages NsNsNs = FEW, SCT, BKN, OVC respectivement s'il ne s'agit pas de CB ou TCU", pos])

                    cond += 1
                    NsNsNsprec = nuage['NsNsNs']
                
                    if cond == 2 and nuage['NsNsNs'] == "FEW" :
                        err.append(["Incohérence entre les groupes NSNSNShshshs dans la partie "+ partie+". Au niveau de la deuxième couche de nuage sans compter les couches de CB et de TCU, NSNSNS ≠ 'FEW' ", pos])
                    elif cond == 3 and (nuage['NsNsNs'] == "FEW" or nuage['NsNsNs'] == "SCT") :
                        err.append(["Incohérence entre les groupes NSNSNShshshs dans la partie "+ partie+". Au niveau de la troisième couche de nuage sans compter les couches de CB et de TCU, NSNSNS ≠ 'FEW' et NSNSNS ≠ 'SCT'", pos])
                    elif cond > 3 :
                        err.append(["Incohérence entre les groupes NSNSNShshshs dans la partie "+ partie+". Le nombre de couches ne dépasse pas trois sans compter la couche du CB et du TCU", pos])
                else :
                    if nuage['CB'] :
                        pos += 3
                        hsCB = nuage['hshshs']
                    else :
                        pos += 4
                        hsTCU = nuage['hshshs']
                pos += 7
                cpt += 1
            
            if hsTCU and hsCB :
                if '/' not in hsCB and '/' not in hsTCU and hsTCU == hsCB :
                    err.append(["Incohérence entre les groupes NSNSNShshshs dans la partie "+ partie+". On ne doit pas déclarer les deux nuages CB et TCU s'ils sont dans la meme hauteur hshshs", pos])

        elif taf_decoded['cloud'] and taf_decoded['cloud'][0]["VV"] and not taf_decoded['ww'] :
            err.append(["Incohérence entre le groupe w'w' et VVhshshs dans la partie "+ partie+". le groupe w'w' est obligatoire lorsque VVhshshs est présent", pos])
        
    return err, pos


def NsNsNs_control (NsNsNs1, NsNsNs2) :
    # Vérifie l'ordre de transmission de la nébulosité entre deux couches des nuages
    if "/" not in NsNsNs1 and "/" not in NsNsNs1 : 
        if NsNsNs1 == "FEW" :
            return True

        elif NsNsNs1 == "SCT":
            if NsNsNs2 == "FEW" :
                return False
            else :
                return True
        
        elif NsNsNs1 == "BKN":
            if NsNsNs2 == "FEW" or NsNsNs2 == "SCT" :
                return False
            else :
                return True
            
        elif NsNsNs1 == "OVC":
            if NsNsNs2 != "OVC":
                return False
            else :
                return True            
    else :
        return True


def control_ttttt_priority(tab) :
    # Contrôle la priorité d’insertion des groupes de tendances de prévision du message TAF
    priority = {
        "BECMG " : 1,
        "TEMPO " : 2,
        "PROB40 TEMPO " : 3,
        "PROB40 " : 3,
        "PROB30 TEMPO " : 4,
        "PROB30 " : 4,
    }
    for yygg in tab :
        pr = 0
        for evolution in tab[yygg] :
            if pr <= priority[evolution] :
                pr = priority[evolution]
            else :
                return False
    return True


def correct_taf_logical_errors(entete, taf_decoded, bulletin_date) :
    # Lancement de la correction logique d’un message TAF
    # entete : (dict) dictionnaire contenant l’entête décodé
    # taf_decoded : (dict) dictionnaire contenant le message TAF décodé
    # bulletin_date : (datetime) date du bulletin 
    # Retourne une liste d’erreurs avec leurs positions


    err = []
    pos = 0
    
    #Entete
    if not entete['BBB'] and entete['GG'] not in ['02','05','08','11','14','17','20','23'] :
       err.append(["Incohérence au niveau de l'entete. Message TAF est envoyé dans les heures GG = 02,05,08,11,14,17,20,23", -1]) 
    
    #TAF
    pos += 4
    #COR
    if taf_decoded['COR'] :
        if not entete['BBB'] or (entete['BBB'] and 'CC' not in entete['BBB']) :
            err.append(["Incohérence entre le message et l'entete. Prévision corrigée alors CCX obligatoire au niveau de l'entete", -1]) 

        pos += 4
    #AMD
    if taf_decoded['AMD'] :
        if not entete['BBB'] or (entete['BBB'] and 'AA' not in entete['BBB']) :
            err.append(["Incohérence entre le message et l'entete. Prévision modifiée alors AAX obligatoire au niveau de l'entete", -1]) 

        pos += 4
    #CCCC
    pos += 5

    #YYGGggZ
    mm,yyyy = get_MMYYYY_from_dd(taf_decoded['YYGGgg'][:2])
    if not mm or not 0 <= int(taf_decoded['YYGGgg'][2:4]) <= 23:
        err.append(["La date du message " + taf_decoded['YYGGgg'] + "Z est invalide. Essayez une date plus récente.", pos]) 
    
    pos += 8
    #NIL
    if taf_decoded['NIL'] :
        pos+= 3
    else :
        #Y1Y1G1G1/Y2Y2G2G2
        mm1,yyyy1 = get_MMYYYY_from_dd(taf_decoded['Y1Y1G1G1'][:2])
        mm2,yyyy2 = get_MMYYYY_from_dd(taf_decoded['Y2Y2G2G2'][:2])

        if not mm1 or not mm2 :
            err.append(["Le groupe de validité de la partie base est invalide.", pos])
        else :
            if not 0 <= int(taf_decoded['Y1Y1G1G1'][2:]) <= 23 :
                err.append(["La date de début de validité de la partie base est invalide. G1G1 = [00,23]", pos+2])
            if not 1 <= int(taf_decoded['Y2Y2G2G2'][2:]) <= 24 :
                err.append(["La date de fin de validité de la partie base est invalide. G2G2 = [01,24]", pos+7])

            if not check_validity_base(yyyy1,mm1,taf_decoded['Y1Y1G1G1'][:2],taf_decoded['Y1Y1G1G1'][2:],yyyy2,mm2,taf_decoded['Y2Y2G2G2'][:2],taf_decoded['Y2Y2G2G2'][2:],entete['T1T2'], taf_decoded['COR'] or taf_decoded['AMD']) :
                err.append(["La période de validité de la partie base Y1Y1G1G1/Y2Y2G2G2 est invalide. la période ne doit pas dépasser 9h pour FC et 24h pour FT", pos]) 
        
        pos += 10
        #CNL
        if not taf_decoded['CNL'] :
            erreur_group, pos = group_control(taf_decoded,err, pos, 'base')
            if erreur_group :
                return erreur_group
           
                
            cpt_tend = 0
            tab_priority = {}
            #ADDED BY MHAMED DEBUT
            tafVVVV = None
            if taf_decoded['VVVV']:
                tafVVVV = taf_decoded['VVVV']
            #ADDED BY MHAMED FIN
            for tend in taf_decoded['tendance'] :
                cpt_tend+=1
                if tend['TTYYGGgg'] :
                    mm1_tend,yyyy1_tend = get_MMYYYY_from_dd(tend['TTYYGGgg'][2:4])
                    if not check_date_start_date_end_validity(yyyy1,mm1,taf_decoded['Y1Y1G1G1'][:2],taf_decoded['Y1Y1G1G1'][2:],yyyy1_tend,mm1_tend,tend['YYGG'][:2],tend['YYGG'][2:]) :
                        err.append(["Le groupe de validité du groupe d'évolution "+ str(cpt_tend)+" est invalide. la date de validité du groupe d'évolution "+ str(cpt_tend)+" doit etre postérieure à celle de début de validité du message.", pos])

                    erreur_group, pos_tred = group_control(tend, err, pos, "évolution")
                    if erreur_group :
                        return erreur_group
                else :
                    #Controle des dates 
                    if tend['YYGG'] and tend['YeYeGeGe'] :
                        mm1_tend,yyyy1_tend = get_MMYYYY_from_dd(tend['YYGG'][:2])
                        mm2_tend,yyyy2_tend = get_MMYYYY_from_dd(tend['YeYeGeGe'][:2])

                        if not mm1_tend or not mm2_tend :
                            err.append(["Le groupe de validité du groupe d'évolution "+ str(cpt_tend)+" est invalide.", pos])
                        else :
                            if not 0 <= int(tend['YYGG'][2:]) <= 23 :
                                err.append(["La date de début de validité du groupe d'évolution "+ str(cpt_tend)+" est invalide. G1G1 = [00,23]", pos])
                            if not 1 <= int(tend['YeYeGeGe'][2:]) <= 24 :
                                err.append(["La date de fin de validité du groupe d'évolution "+ str(cpt_tend)+" est invalide. G2G2 = [01,24]", pos])
                        
                        if not check_date_start_date_end_validity(yyyy1_tend,mm1_tend,tend['YYGG'][:2],tend['YYGG'][2:],yyyy2_tend,mm2_tend,tend['YeYeGeGe'][:2],tend['YeYeGeGe'][2:]) :
                            err.append(["Le groupe de validité du groupe d'évolution "+ str(cpt_tend)+" est invalide.", pos])
                        if not check_date_start_date_end_validity(yyyy1,mm1,taf_decoded['Y1Y1G1G1'][:2],taf_decoded['Y1Y1G1G1'][2:],yyyy1_tend,mm1_tend,tend['YYGG'][:2],tend['YYGG'][2:]) :
                            err.append(["Le groupe de validité du groupe d'évolution "+ str(cpt_tend)+" est invalide. la date de validité du groupe d'évolution "+ str(cpt_tend)+" doit etre postérieure à celle de début de validité du message.", pos])


                    if tend['TTTTT'] == 'BECMG' :
                        if not check_validity_trend_BECMG(yyyy1_tend,mm1_tend,tend['YYGG'][:2],tend['YYGG'][2:],yyyy2_tend,mm2_tend,tend['YeYeGeGe'][:2],tend['YeYeGeGe'][2:]) :
                            err.append(["La période de validité du groupe d'évolution "+ str(cpt_tend)+" BECMG YYGG/YeYeGeGe est invalide. la plage horaire entre YYGG et YeYeGeGe varie entre 1h et 4h", pos]) 
        

                    #Controle dddffGfmfmKT 
                    if tend['ddd'] :
                        if '/' not in tend['ddd'] and tend['ddd'] != 'VRB' and not 0 <= int(tend['ddd']) <= 360 :
                            err.append(["Erreur au niveau du groupe dddff[Gfmfm]KT du groupe d'évolution "+ str(cpt_tend)+". Vérifiez la direction moyenne du vent ddd. ddd = '///' ou 'VRB' ou 0 <= ddd <= 360", -1]) 
                    
                        if tend['ff'] == '00' and tend['ddd'] != '000' :
                            err.append(["Erreur au niveau du groupe dddff[Gfmfm]KT du groupe d'évolution "+ str(cpt_tend)+". la vitesse ff = 0KT alors ddd = '000' ", pos]) 
                            
                        if tend['fmfm'] and '/' not in tend['fmfm'] and int(tend['fmfm']) < int(tend['ff'].replace('P','')) +10 :
                            err.append(["Erreur au niveau du groupe du vent dddff[Gfmfm]KT du groupe d'évolution "+ str(cpt_tend)+". la condition entre la vitesse moyenne et maximale fmfm ≥ ff + 10KT", pos])
                      

                    #Controle VVVV
                    if tend['VVVV'] :
                        vvvv_err = VVVV_control(tend['VVVV'])
                        if vvvv_err  :
                            err.append(["Erreur au niveau du groupe de visibilité VVVV du groupe d'évolution "+ str(cpt_tend)+". " + vvvv_err, pos])


                    #Controle w'w'
                    if tend['ww'] :
                        for phenomen in tend['ww'] :
                            phenomenas = pd.read_csv('taf_codes/WW_names.csv')
                            if phenomenas.loc[phenomenas['notation'] == phenomen,'name'].values.size == 0 :
                                err.append(["Temps présent W'W' non reconnu du groupe d'évolution "+ str(cpt_tend)+". Voir 'http://codes.wmo.int/306/4678' pour les phénomènes possibles", -1]) 
                            

                    hsCB = False
                    hsTCU = False
                    cpt = 0
                    cond = 0
                    NsNsNsprec = False
                    if tend['cloud'] and len(tend['cloud'] ) > 1 :
                        for nuage in tend['cloud'] :
                            if cpt != 0 :   
                                if not hshshs_control(tend['cloud'][cpt-1]['hshshs'],nuage['hshshs']) :
                                    err.append(["Incohérence entre les groupes NSNSNShshshs au niveau de la partie base. L’ordre de transmission des couches des nuages va des niveaux inférieurs vers les niveaux supérieurs de hshshs", pos])
                            
                                
                            if not nuage['CB'] and not nuage['TCU'] :
                                if NsNsNsprec and not NsNsNs_control(NsNsNsprec,nuage['NsNsNs']) :
                                    err.append(["Incohérence entre les groupes NSNSNShshshs au niveau de la partie base. L’ordre de transmission des couches des nuages NsNsNs = FEW, SCT, BKN, OVC respectivement s'il ne s'agit pas de CB ou TCU", pos])

                                cond += 1
                                NsNsNsprec = nuage['NsNsNs']
                            
                                if cond == 2 and nuage['NsNsNs'] == "FEW" :
                                    err.append(["Incohérence entre les groupes NSNSNShshshs dans la partie base. Au niveau de la deuxième couche de nuage sans compter les couches de CB et de TCU, NSNSNS ≠ 'FEW' ", pos])
                                elif cond == 3 and (nuage['NsNsNs'] == "FEW" or nuage['NsNsNs'] == "SCT") :
                                    err.append(["Incohérence entre les groupes NSNSNShshshs dans la partie base. Au niveau de la troisième couche de nuage sans compter les couches de CB et de TCU, NSNSNS ≠ 'FEW' et NSNSNS ≠ 'SCT'", pos])
                                elif cond > 3 :
                                    err.append(["Incohérence entre les groupes NSNSNShshshs dans la partie base. Le nombre de couches ne dépasse pas trois sans compter la couche du CB et du TCU", pos])
                            else :
                                if nuage['CB'] :
                                    pos += 3
                                    hsCB = nuage['hshshs']
                                else :
                                    pos += 4
                                    hsTCU = nuage['hshshs']
                            cpt += 1
                        if hsTCU and hsCB :
                            if '/' not in hsCB and '/' not in hsTCU and hsTCU == hsCB :
                                err.append(["Incohérence entre les groupes NSNSNShshshs dans la partie base. On ne doit pas déclarer les deux nuages CB et TCU s'ils sont dans la meme hauteur hshshs", pos])

                    
                    if tend['PROB'] and tend['TTTTT'] and tend['TTTTT'] == 'BECMG' :
                        err.append(["Groupe d'évolution "+ str(cpt_tend)+". PROBC2C2 BECMG n'est pas possible", -1])
                    
                    if tend['VVVV'] and tafVVVV and tend['VVVV'] == tafVVVV :
                        err.append(["Incohérence entre le groupe VVVV de base et le groupe d'évolution "+ str(cpt_tend)+". La même visibilité est signalée au niveau de la partie base", -1])
                    if tend['TTTTT'] == 'BECMG' and tend['VVVV']:
                        tafVVVV = tend['VVVV']
                    if tend['cavok'] and taf_decoded['cavok'] :
                        err.append(["Incohérence entre le groupe CAVOK de base et le groupe d'évolution "+ str(cpt_tend)+". CAVOK est signalé au niveau de la partie base", -1])
                    
                    if tend['ww'] and taf_decoded['ww'] :
                        for phen1 in taf_decoded['ww'] :
                            for phen2 in tend['ww'] :
                                if phen1 == phen2 :
                                    err.append(["Incohérence entre le groupe VVVV de base et le groupe d'évolution "+ str(cpt_tend)+". Le phénomène "+phen1+" est signalé au niveau de la partie base", -1])
                    if tend['nsw'] and not taf_decoded['ww'] :
                        err.append(["Incohérence entre la partie base et le groupe d'évolution "+ str(cpt_tend)+". Si NSW alors w’w’ de la partie base obligatoire", -1])

                    prob_ttttt = ''
                    
                    if tend['PROB'] :
                        prob_ttttt+= tend['PROB'] + ' '
                    if tend['TTTTT'] :
                        prob_ttttt+= tend['TTTTT'] + ' '
                    if tend['YYGG'] not in tab_priority :
                        tab_priority[tend['YYGG']] = []
                    tab_priority[tend['YYGG']].append(prob_ttttt)

            
            if not control_ttttt_priority(tab_priority) :
                err.append(["Incohérence entre les groupe d'évolution . Vérifiez la priorité pour les groupes commençant par la meme date YYGG", -1])

    return err


def correct_api_correction_taf(list_err) :
    # Formate le tableau des erreurs reçu de la fontion « correct_taf_message » sous forme d’un dictionnaire
    errors = []
    for err in list_err :
        err_msg = []
        for msg_err in err[1] :
            err_msg.append(msg_err[0])
        try :
            pos = err[1][0][1]
        except :
            pos = -1
        errors.append({"message" : err[0], "message_erreurs" : err_msg, "position" : pos})
    return errors


def  formate_taf_bulletin_update_position(content, entete, arr_msg) :
    # Met à jour la position des erreurs
    msgs_len = 0
    entete_match = re.search(".*(" + entete + ")", content,flags=re.DOTALL)

    if entete_match :
        msgs_len += len(entete_match.group(0))
        
    first = True 
    
    msg_prec = entete_match.group(0)
    for msg in arr_msg :
        msg["message"] = msg["message"].replace("+", "\+")

        if first :
            first = False
            
        regex_msg = "|".join(msg["message"].replace("=", "").split())
        msg_match = re.search("(TAF)(" + regex_msg + "|\n|\r|\s)+=", content)
        
        if msg_match :
            msg_act = msg_match.group(0).replace("+", "\+")
        else :
            msg_act = msg["message"]

        spaces_between_messages = re.search(msg_prec + "((\n|\r|\s)+)" + msg_act, content)
        if spaces_between_messages :
            msgs_len += len(spaces_between_messages.group(1))
        

        if msg["message_erreurs"] :
            if msg["position"] ==-1 :
                msg["position"] = msgs_len +1 
            else :
                list_regex = msg["message"][:msg["position"]].split()
                list_regex.sort(key=len, reverse = True)
                regex_msg_pos = "|".join(list_regex)
                if msg["position"] > 0 : 
                    whitespace_count = re.search("(" + regex_msg_pos + "|\s|\r|\n)+"+msg["message"][:msg["position"]-1].split()[-1],msg_act )
                else:
                    whitespace_count = re.search("(" + regex_msg_pos + "|\s|\r|\n)+",msg_act )
                
                if whitespace_count:
                    msg["position"] = msgs_len + len(whitespace_count.group(0))
                else :
                    msg["position"] = msgs_len +1 
        else :
            msg["position"] = -1
        
        msgs_len += len(msg_act)
        msg["message"] = msg["message"].replace("\+", "+")
        msg_prec = msg_act

    errors = []
    for msg_element in arr_msg :
        if msg_element["message_erreurs"] :
            errors.append(msg_element)
    return errors