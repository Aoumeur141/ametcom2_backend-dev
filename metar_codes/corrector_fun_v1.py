import re
from .Metar import *
import datetime
import pandas as pd

class Entete :
    T1T2 = False
    A1A2 = False
    ii = False
    CCCC = False
    YY = False
    GG = False
    gg = False
    BBB = False


def get_date_from_str (dd,hh,mm, bulletin_date) :
    # Renvoie la date complète selon le jour du mois, l'heure et les minutes YYGGgg
    # year : l'année
    # month : le mois
    # dd : le jour du mois
    # hh : heure
    # mm : minute
    
    today = bulletin_date
    day = dd
    hour = hh
    minute = mm
    if ( (int(today.strftime("%d")) == 1) and (int(dd) != 1) ) :
        if (int(today.strftime("%m")) == 1) :
            year = str(int(today.strftime("%Y")) -1)
            month = "12"
        else :
            year = today.strftime("%Y")
            month = str(int(today.strftime("%m")) -1 )
    elif ((int(dd) == 1) and ((int(today.strftime("%d")) != 1))) :
        if (int(today.strftime("%m")) == 12) :
            year = str(int(today.strftime("%Y")) +1)
            month = "1"
        else :
            year = today.strftime("%Y")
            month = str(int(today.strftime("%m")) + 1)
    else :
        year = today.strftime("%Y")
        month = today.strftime("%m") 
    return year,month,day,hour,minute


def issue_time_bulletin_validaion (bulletin_date, year, month, dd, hh, mm) :
    # Vérifie la validité de la date du message par rapport à la date du bulletin (date de l'entête)
    # Renvoie True si la date est valide, False sinon

    today = bulletin_date.replace(tzinfo=datetime.timezone.utc)
    try :
        d = datetime.datetime( int(year), int(month), int(dd), hour = int(hh), minute = int(mm), second= 0, tzinfo=datetime.timezone.utc)
        minutes_15 = datetime.timedelta(minutes= 15)
        minutes_90 = datetime.timedelta(minutes= 90)
        if (d > today - minutes_15) and (d < today + minutes_90) : 
            return True
        else :
            return False
    except ValueError:
        return False


def correct_metar_message (message, bulletin_date) :
    # Correctionn d'un bulletin Metar 
    # message : str contenant le contenu du bulletin
    # bulletin_date : date du bulletin 
    # Renvoie un tableau [(message, [(erreur, position de l'erreur)])]
    if isinstance(message, str) :
        msg = " ".join(message.split())
    else :
        msg = str(b" ".join(message.split()))
    if ' =' not in msg :
        msg = str.replace(msg, "=", " =")
    error_msg = ""
    exist = False
    arr_metar = []

    #TTAAii CCCC YYGGgg BBB
    #                         1         2         3          4          5         6         7         8
    entete_match = re.search("([A-Z]{2})([A-Z]{2})([0-9]{2}) ([A-Z]{4}) ([0-9]{2})([0-9]{2})([0-9]{2})( (RR|CC|AA)[A-Z]{1})?", msg)
    if entete_match :
        entete_metar = Entete()
        entete_metar.T1T2 = entete_match.group(1) 
        entete_metar.A1A2 =  entete_match.group(2) 
        entete_metar.ii = entete_match.group(3) 
        entete_metar.CCCC =  entete_match.group(4) 
        entete_metar.YY =  entete_match.group(5) 
        entete_metar.GG =  entete_match.group(6) 
        entete_metar.gg =  entete_match.group(7) 
        entete_metar.BBB = entete_match.group(8)[1:] if entete_match.group(8) != None else False
        

    messages = re.finditer("(METAR|SPECI)([^=])* =", msg)
    for metar in messages :
        exist = True
        err =  correct_metar_speci_msg(entete_metar, metar.group(0) , bulletin_date)
        arr_metar.append([str.replace(metar.group(0) , " =", "="), err])
    # Aucun message trouvé
    if not exist :
        # Vérifier si c'est un bulletin NIL
        if not re.search("([A-Z]{4}[0-9]{2} [A-Z]{4} ([0-9]{6})( [A-Z]{3})?) NIL", msg) :
            error_msg =  "Message : <" + msg + ">\n"
            if re.search("METAR", msg) :
                error_msg = error_msg + "Erreur : Message METAR invalide. Le caractère '=' de fin de message est manquant.\n"
                pos = 0
            elif re.search("=", msg) :
                error_msg = error_msg + "Erreur : Message METAR invalide. Le mot clé 'METAR' ou 'SPECI' manque avant le message.\n"
                pos = 0
            else :
                error_msg = error_msg + "Erreur : Message METAR invalide. Message attendu commençant par le mot clé 'METAR' ou 'SPECI' et se terminant par le caractère '='.\n"
                pos = 0
            arr_metar.append( [msg , []])
            arr_metar[0][1].append([error_msg, pos])
    return arr_metar 


def correct_metar_speci_msg(entete, message_content, bulletin_date ) :
    # correction d'un message METAR/SPECI  
    # entete : str entête du bulletin contenant le message METAR/SPECI
    # message_content : str Contenu du message 
    # bulletin_date : date du bulletin 
    # Renvoie un tableau contenant les erreurs et leurs positions [erreur (str), position (int)]

    err =[]
    pos = 0
    content = message_content

    metar = Metar()
    metar.message = content

    # METAR
    result = re.match("(METAR|SPECI) (COR )?", content)
    if result :
        metar.type_message = result.group(1)
        metar.COR = True if result.group(2) else False

        pos = pos + len(result.group(0))
        content = content.replace(result.group(0) ,"",1)
    else :
        err.append(["Type du message invalide. Types attendus : 'METAR' ou 'SPECI'.", pos]) 
        return err

    # CCCC
    result = re.match("([A-Z]{4}) ", content)
    if result :
        metar.CCCC = result.group(1)

        pos = pos + len(result.group(0))
        content = content.replace(result.group(0) ,"",1)
    else :
        err.append(["Code CCCC invalide ou espace manquant après le code CCCC.", pos])  
        return err


    # YYGGggZ
    result = re.match("([0-9]{6})Z ", content)
    if result :
        metar.YY = result.group(1)[:2]
        metar.GG = result.group(1)[2:4]
        metar.ggZ = result.group(1)[4:6]

        pos = pos + len(result.group(0))
        content = content.replace(result.group(0) ,"",1)


        yy, mn, dd,hh, mm = get_date_from_str(metar.YY, metar.GG, metar.ggZ, bulletin_date)
        if not issue_time_bulletin_validaion(bulletin_date, yy, mn, dd,hh, mm) :
            err.append(["Le groupe date-heure du message, YYGGgg, doit se trouver entre deux valeurs configurables, 15 minutes et 90 minutes, définies avant et après l'heure du bulletin", pos - 8])
    else :
        err.append(["Groupe réprésentant la date et l'heure de l'observation invalide ou manquant. Attendu groupe [YYGGggZ] déterminé par le jour du mois et l'heure de l'observation en heures et minutes UTC.", pos])
        return err

    # NIL AUTO
    result = re.match("(NIL )?(AUTO )?", content)
    if result.group(1) != None :
        metar.NIL = True
    if result.group(2) != None :
        metar.AUTO = True
    pos = pos + len(result.group(0))
    content = content.replace(result.group(0) ,"",1)

    if metar.NIL :
        # RMK
        result = re.match("(RMK [A-Z0-9/\s.,]*)?=", content)
        pos = pos + len(result.group(0))
        content = content.replace(result.group(0) ,"",1)
        if result :
            metar.RMK = result.group(1) if result.group(1) else False
        else :
            err.append(["Message NIL incorrect", pos])
            if content.split() :
                err.append(["Groupe non reconnu. Erreur syntaxique au niveau de " + content.split()[0], pos])
            return err
    
    else :
        # dddffGfmfm
        #                  12           3       4            5            6     
        result = re.match("(([0-9/]{3})|(VRB))P?([0-9/]{2})(G[0-9/]{2})?(KT|MPS) ", content)
        if result :
            if result.group(2) :
                metar.ddd = result.group(2)
            else :
                metar.VRB = True
            metar.ff = result.group(4)
            if result.group(5) :
                metar.Gfmfm = result.group(5)[1:]
            metar.unite_vent = result.group(6)

            pos = pos + len(result.group(0))
            content = content.replace(result.group(0) ,"",1)
        else :
            err.append(["Groupe de direction et de force du vent dddff[Gfmfm]KT ou dddff[Gfmfm]MPS invalide", pos])
            if content.split() :
                err.append(["Groupe non reconnu. Erreur syntaxique au niveau de " + content.split()[0], pos])
            return err
        

        # dndndnVdxdxdx
        result = re.match("([0-9]{3})V([0-9]{3}) ", content) 
        if result :
            metar.dndndn = result.group(1)
            metar.dxdxdx = result.group(2)

            pos = pos + len(result.group(0))
            content = content.replace(result.group(0) ,"",1)

        # CAVOK
        #                   12        34           56         7
        result = re.match("((CAVOK )|(([0-9/]{4}) (([0-9]{4})(NE|NW|N|E|SW|SE|S|W)? )?))", content)
        if result :
            if result.group(2) :
                metar.CAVOK = True
            else :
                metar.VVVV = result.group(4)
                if result.group(5) :
                    metar.VNVNVNVN = result.group(6)
                    metar.Dv = result.group(7) if result.group(7) else False
            
            pos = pos + len(result.group(0))
            content = content.replace(result.group(0) ,"",1)
        else :
            err.append(["Groupe de visibilité horizontale dominante VVVV manquant ou invalide", pos])
            if content.split() :
                err.append(["Groupe non reconnu. Erreur syntaxique au niveau de " + content.split()[0], pos])
            return err

        # RDRDRDR
        result = re.finditer("R([0-9]{2})(C|R|L)?/((M|P)?[0-9]{4})(U|D|N)? ", content)
        rdr_str = ""
        for res in result :
            rdr = RDRDRDR()
            rdr.RDRDR = res.group(1)
            rdr.pos = res.group(2) if res.group(2) else False
            rdr.VRVRVRVR = res.group(3)
            rdr.i = res.group(5) if res.group(5) else False
            rdr_str = rdr_str + res.group(0)
            metar.tabRVRVR.append(rdr)
            
        if rdr_str != "" :
            pos = pos + len(rdr_str)
            content = content.replace(rdr_str,"",1)
        # else : 
        #     err.append(["Groupe portée visuelle de piste invalide [RDrDr/VrVrVrVri].", pos])   

        # w'w'
        #                  1234         5                         6     
        result = re.match("((((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){0,4}) ){1,3})", content)
        if result :
            metar.phenomen = result.group(0).split()
            pos = pos + len(result.group(0))
            content = content.replace(result.group(0) ,"",1)

        if metar.AUTO :
            result = re.match("(///////// )", content) 
            if result :
                metar.phenomen = result.group(0).split()
                pos = pos + len(result.group(0))
                content = content.replace(result.group(0),"",1)

        #NsNsNshshshs
        #                  123                             4                5              6      7
        result = re.match("(((FEW|SCT|BKN|OVC|///)[0-9/]{3}(CB|TCU)? ){1,6}|(VV[0-9/]{3} )|(NSC )|(NCD ))", content)
        if result :
            if result.group(2) :
                res = re.finditer("(FEW|SCT|BKN|OVC|///)([0-9/]{3})(CB|TCU)?", result.group(0))
                for r in res :
                    cld = cloud()
                    cld.NsNsNs = r.group(1)
                    cld.hshshs = r.group(2)
                    if r.group(3) :
                        if r.group(3) == 'CB' :
                            cld.CB = True
                        else :
                            cld.TCU = True
                    
                    metar.tableauNuages.append(cld)
                
            elif result.group(5) :
                cld = cloud()
                cld.VV = result.group(5)[2:]
                metar.tableauNuages.append(cld)
            elif result.group(6) :
                cld = cloud()
                cld.NSC = True
                metar.tableauNuages.append(cld)
            else :
                cld = cloud()
                cld.NCD = True
                metar.tableauNuages.append(cld)
            
            pos = pos + len(result.group(0))
            content = content.replace(result.group(0) ,"",1)

        # TT/TdTd
        result = re.match("(M?[0-9/]{2})/(M?[0-9/]{2}) ", content)
        if result :
            metar.TT_prime = result.group(1).replace('M', '-')
            metar.TdTd_prime = result.group(2).replace('M', '-')
            
            pos = pos + len(result.group(0))
            content = content.replace(result.group(0),"",1)
        else : 
            if content.split() :
                err.append(["Groupe non reconnu. Erreur syntaxique au niveau de " + content.split()[0], pos])
            err.append(["Groupe de température de l'air [T'T'/T'dT'd] manquant, invalide ou non reconnu à cause d'une erreur au niveau de w'w' ou l'état du ciel.", pos])
            
            return err

        # QPhPhPhPh
        result = re.match("Q([0-9/]{4}) ", content)
        if result :
            metar.PHPHPHPH = result.group(1)
            
            pos = pos + len(result.group(0))
            content = content.replace(result.group(0),"",1)
        else :
            err.append(["Groupe QNH [QPhPhPhPh] manquant ou invalide", pos])
            if content.split() :
                err.append(["Groupe non reconnu. Erreur syntaxique au niveau de " + content.split()[0], pos])
            return err

        #REw'w'
        result = re.match("(RE(DZ|RA|SN|PL|GR|GS|BC|SN|SS|DS|TS|FC|VA|RE|UP|SH){1,3} ){1,3}", content)
        if result :
            metar.REww_prime = result.group(0).split()
            pos = pos + len(result.group(0))
            content = content.replace(result.group(0),"",1)

        # RMK
        result = re.search("RMK [A-Z0-9/\s.,]*", content)
        if result :
            metar.RMK = result.group(0)

            pos = pos + len(result.group(0))
            content = content.replace(result.group(0),"",1)
        
        content = ''.join(content.split())
        result = re.match("=", content)
        if result :
            # Aucune erreur syntaxique détéctée
            return logical_errors(entete, metar)
        else :
            if content.split() :
                # Une suite de caractères non reconnue
                err.append(["Groupe non reconnu. Erreur syntaxique au niveau de " + content.split()[0], pos])

    if content and len(err) == 0 :
        # Une suite de caractères non reconnue
        err.append(["Erreur syntaxique", pos])

    return err

def logical_errors(entete, metar) :
    # Vérification de la cohérence entre les groupes d'un message METAR/SPECI  
    # entete : str entête du bulletin contenant le message METAR/SPECI
    # metar : objet Metar
    # Renvoie un tableau contenant les erreurs et leurs positions [erreur (str), position (int)]
    err = []
    if not entete.BBB and entete.T1T2 == "SA" and entete.gg not in ["00", "30"] :
        err.append(["Incohérence au niveau de l'entete. Message Metar SA est envoyé dans les minutes gg = 00 ou gg = 30", -1]) 
    
    if entete.T1T2 == "SA" and metar.type_message != "METAR" :
        err.append(["Incohérence de l'entete avec le message. T1T2 = 'SA' correspond à un message METAR", 0]) 

    if entete.T1T2 == "SP" and metar.type_message != "SPECI" :
        err.append(["Incohérence de l'entete avec le message. T1T2 = 'SP' correspond à un message SPECI", 0]) 
    
    if metar.ddd and "/" not in metar.ddd and int(metar.ddd) > 360:
        err.append(["Erreur au niveau du groupe du vent dddff[Gfmfm]KT, la direction du vent ne peut pas être supérieur à 360°", 20]) 
    
    if metar.Gfmfm and "/" not in metar.Gfmfm and "/" not in metar.ff and int(metar.Gfmfm) < int(metar.ff) + 10 :
        err.append(["Erreur au niveau du groupe du vent dddff[Gfmfm]KT . la condition entre la vitesse moyenne et maximale fmfm ≥ ff + 10KT", 20]) 
    
    if metar.dndndn and metar.VRB :
        err.append(["Incohérence entre les groupes dddff[Gfmfm]KT et dndndnVdxdxdx. Si le groupe dndndnVdxdxdx existe alors ddd ≠ VRB", 20])
    
    if metar.dndndn :
        if int(metar.dndndn) > int(metar.dxdxdx) :
            variation = (360 - int(metar.dndndn)) + int(metar.dxdxdx)
        else :
            variation = abs(int(metar.dxdxdx) - int(metar.dndndn))
        if "/" not in metar.ff and (int(metar.ff) < 3 or not  ( 60 <= variation < 180)) :
            err.append(["Incohérence entre les groupes dddff[Gfmfm]KT et dndndnVdxdxdx. Si le groupe dndndnVdxdxdx existe alors ff ≥ 3KT et 60 ≤ dxdxdx - dndndn < 180", 20]) 
    if metar.VVVV and not metar.tableauNuages :
        err.append(["Incohérence entre les groupes VVVV et l'état du ciel. Si le groupe de visibilité VVVV existe alors l'état du ciel est obligatoire", -1]) 
    if metar.CAVOK and (len(metar.tableauNuages) != 0  or len(metar.phenomen) != 0) :
        err.append(["Le groupe CAVOK 'Clouds And Visibility OK' est présent donc les groupes état du ciel et phénomènes du temps présent W'W' sont omis obligatoirement", -1])
    if len(metar.phenomen) == 0 and metar.VVVV and "/" not in metar.VVVV and int(metar.VVVV) < 5000:
        err.append(["Absence de phénomène alors que la visibilité VVVV < 5000", -1])
    if '/' not in metar.PHPHPHPH and (800 > int(metar.PHPHPHPH) or int(metar.PHPHPHPH) > 1100):
        err.append(["QNH Doit etre entre 1100 et 800", -1])
    if metar.VNVNVNVN and '/' not in metar.VVVV:
        if int(metar.VNVNVNVN) >= int(metar.VVVV) or int(metar.VNVNVNVN) >= 5000 :
            err.append(["Incohérence entre les groupes VVVV et VNVNVNVNDv. Les conditions VNVNVNVN < VVVV et VNVNVNVN < 5000 doivent etre vérifiées", -1]) 
        if (1500 <= int(metar.VNVNVNVN) < 5000) and (int(metar.VNVNVNVN) >= (1/2)*int(metar.VVVV)) :
            err.append(["Incohérence entre les groupes VVVV et VNVNVNVNDv. Les conditions 1500 ≤ VNVNVNVNDv < 5000 et VNVNVNVNDv < 1/2VVVV doivent etre vérifiées", -1]) 
    for rdrdr in metar.tabRVRVR :
        if rdrdr and "M" not in rdrdr.VRVRVRVR and "P" not in rdrdr.VRVRVRVR and not (50 <= int(rdrdr.VRVRVRVR) <= 2000) :
            err.append(["Erreur au niveau du groupe de la portée visuelle de la piste RDRDR/VRVRVRVR. les conditions de ce groupe : 50 ≤ VRVRVRVR ≤ 2000 , Si VRVRVRVR < 50m : VRVRVRVR = M0050 et Si VRVRVRVR > 2000m : VRVRVRVR = P2000", -1]) 
    if metar.phenomen and not metar.VVVV:
        err.append(["Incohérence entre les groupes VVVV et W'W'. Si le groupe W'W' existe alors la visibilité est obligatoire et CAVOK est omis", -1]) 
    ww_ts = False
    phenomenas = pd.read_csv('metar_codes/WW_names.csv')
    for phenomen in metar.phenomen:
        if phenomenas.loc[phenomenas['notation'] == phenomen,'name'].values.size == 0 :
            err.append(["Temps présent W'W' non reconnu. Voir 'http://codes.wmo.int/306/4678' pour les phénomènes possibles", -1])
        if phenomen == 'FG' and metar.VVVV and "/" not in metar.VVVV and int(metar.VVVV)>= 1000 :
            err.append(["Incohérence entre les groupes W'W' et VVVV, si FG est utilisé seul alors VVVV < 1000m", -1])

        if phenomen in ["MIFG","VCFG","BCFG"] and metar.VVVV and "/" not in metar.VVVV and int(metar.VVVV)< 1000:
            err.append(["Incohérence entre les groupes W'W' et VVVV, si w'w'=MIFG, VCFG, BCFG alors VVVV ≥ 1000m ", -1]) 
        
        if phenomen in ["DRSA"] and metar.VVVV and "/" not in metar.VVVV and int(metar.VVV) >= 9999:
            err.append(["Incohérence entre les groupes W'W' et VVVV, si w'w'=DRSA alors VVVV ≥ 9999m ", -1]) 

        if phenomen == "BCFG" and metar.VNVNVNVN and int(metar.VNVNVNVN)>= 1000 :
            err.append(["Erreur au niveau du groupe W'W', si w'w'= BCFG alors VNVNVNVN < 1000m ", -1]) 

        if re.search("DZ|RA|SN|SG|PL|GR|GS|UP", phenomen) and not metar.tableauNuages :
            err.append(["Incohérence entre les groupes W'W' et NSNSNShshshs, si w'w' contient des précipitations alors NSNSNShshshs obligatoire  ", -1]) 
        
        if 'TS' in phenomen : # Vérifier CB
            ww_ts = True
        
        if phenomen == 'BR' and metar.VVVV and "/" not in metar.VVVV and not 1000 <= int(metar.VVVV) <= 5000 :
            err.append(["Incohérence entre les groupes W'W' et VVVV, si BR est utilisé alors 1000m ≤ VVVV ≤ 5000m  ", -1]) 

        if phenomen in ['BR', 'FG', 'FU', 'VA', 'DU', 'SA', 'HZ'] and metar.VVVV and "/" not in metar.VVVV and metar.VVVV == '9999' :
            err.append(["Incohérence entre les groupes W'W' et VVVV, si BR, FG, FU, VA, DU, SA et HZ existent alors VVVV < 9999 ", -1])
        for REww in metar.REww_prime:
            if "+" in phenomen and REww[2:] in phenomen:
                err.append(["Incohérence entre les groupes W'W' et REw'w', le groupe REw'w' doit être omis car le phénomène décrit est le même et de plus faible intensité que celui dans le groupe W'W'", -1])
    phenomenas_reww = pd.read_csv('metar_codes/REWW_names.csv')
    for REww in metar.REww_prime:
        if phenomenas_reww.loc[phenomenas_reww['notation'] == REww,'name'].values.size == 0 :
            err.append(["Temps récent REW'W' non reconnu", -1])
    cloud_cb = False
    cpt = 0
    cond = 0
    NsNsNsprec = False
    #if metar.tableauNuages and len(metar.tableauNuages) > 0:
    for nuage in metar.tableauNuages:
        if cpt != 0 :   
            if not hshshs_control(metar.tableauNuages[cpt-1].hshshs,nuage.hshshs) :
                err.append(["Incohérence entre les groupes NSNSNShshshs. L'ordre de transmission des couches des nuages va des niveaux inférieurs vers les niveaux supérieurs de hshshs", -1]) 
        if not nuage.CB and not nuage.TCU :
            if cond == 1 and NsNsNsprec == 'OVC' :
                if NsNsNsprec and not NsNsNs_control(NsNsNsprec,nuage.NsNsNs) :
                    err.append(["Incohérence entre les groupes NSNSNShshshs. L'ordre de transmission des couches des nuages NsNsNs = FEW, SCT, BKN, OVC respectivement s'il ne s'agit pas de CB ou TCU", -1])
            else :
                if NsNsNsprec and cond > 1 and not NsNsNs_control(NsNsNsprec,nuage.NsNsNs) :
                    err.append(["Incohérence entre les groupes NSNSNShshshs. L'ordre de transmission des couches des nuages NsNsNs = FEW, SCT, BKN, OVC respectivement s'il ne s'agit pas de CB ou TCU", -1])
            cond += 1
            NsNsNsprec = nuage.NsNsNs
            if cond == 2 and nuage.NsNsNs == "FEW" :
                err.append(["Incohérence entre les groupes NSNSNShshshs. Au niveau de la deuxième couche de nuage sans compter les couches de CB et de TCU, NSNSNS ≠ 'FEW' ", -1])
            elif cond == 3 and (nuage.NsNsNs == "FEW" or nuage.NsNsNs == "SCT") :
                err.append(["Incohérence entre les groupes NSNSNShshshs. Au niveau de la troisième couche de nuage sans compter les couches de CB et de TCU, NSNSNS ≠ 'FEW' et NSNSNS ≠ 'SCT'", -1])
            elif cond > 3 :
                err.append(["Incohérence entre les groupes NSNSNShshshs. Le nombre de couches ne dépasse pas trois sans compter la couche du CB et du TCU", -1])
        elif nuage.CB :
            cloud_cb = True
        cpt += 1
    #elif len(metar.tableauNuages) == 1 and metar.tableauNuages[0].VV and not metar.phenomen:
    if len(metar.tableauNuages) == 1 and metar.tableauNuages[0].VV and not metar.phenomen:
        err.append(["Incohérence entre les groupes W'W' et VVhshshs, si VVhshshs existe alors w'w' obligatoire", -1]) 
    
    if ww_ts and not cloud_cb :
        err.append(["Incohérence entre les groupes W'W' et NSNSNShshshs, si w'w' contient TS alors NSNSNShshshsCB obligatoire ", -1]) 
    
    if "/" not in metar.TdTd_prime and "/" not in metar.TT_prime and int(metar.TdTd_prime.replace("M", "-")) > int(metar.TT_prime.replace("M", "-")) :
        err.append(["Erreur au niveau du groupe T'T'/T'dT'd. La condition T'dT'd ≤ T'T' doit etre vérifiée", -1]) 
    
    if metar.REww_prime :
        for ww in metar.REww_prime :
            if not re.search("DZ|RA|SN|SH|PL|GR|GS|BCSN|SS|DS|TS|FC|VA|REVA|REUP", ww[2:] )  :
                err.append(["Erreur au niveau du groupe REW'W'. Les phénomènes possibles sont : DZ, RA, SN, PL, GR, GS, BCSN, SS, DS, TS, FC, VA, REVA ou REUP", -1])
    return err

def hshshs_control (hshshs1, hshshs2) :
    # Vérifie l'ordre des hauteurs de transmission entre deux couches des nuages
    # hshshs1 : hauteur de la couche inférieure
    # hshshs2 : hauteur de la couche supérieure
    # Renvoie True si l'ordre est correct, False sinon

    if "/" not in hshshs1 and "/" not in hshshs2 : 
        return int(hshshs1) <= int(hshshs2)
    else :
        return True


def NsNsNs_control (NsNsNs1, NsNsNs2) :
    # Vérifie l'ordre des nébulosité de transmission entre deux couches des nuages
    # NsNsNs1 : nébulosité de la couche inférieure
    # NsNsNs2 : nébulosité de la couche supérieure
    # Renvoie True si l'ordre est correct, False sinon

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
            # if NsNsNs2 != "OVC":
            #     return False
            # else :
            #     return True   
            return False         
    else :
        return True


def correct_apicorrection (arr_error) :
    # Mettre à jour le format du tableau d'erreur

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
    

def from_Speci_bulletin_to_array(entete, content_bulletin) :
    arr_content = ""
    content_bulletin += "\r\r\n"
    entete_match = re.search("(" +entete + ")\r\r\n" , content_bulletin)
    arr_content += entete_match.group(1)
    speci_match = re.search("SPECI", content_bulletin)
    if speci_match :
        common_factor = speci_match.group(0)
        msg_match = re.finditer("("+ common_factor +"|=)\r\r\n(([^=])+)", content_bulletin)
        for msg in msg_match :
            arr_content += "\r\r\n" + common_factor + "\r\r\n" + msg.group(2)+ "="
        return arr_content + "\r\r\n"
    else :
        return arr_content + "\r\r\n" + "NIL"


def formate_metar_bulletin_update_position_V2(content, entete, arr_msg ) :
    # Mettre a jour la position de l'erreur par rapport au contenu initial du bulletin (avant la suppression des espaces et des sauts de lignes en plus)

    msgs_len = 0
    entete_match = re.search(".*(" + entete + ")", content,flags=re.DOTALL)
    if entete_match :
        msgs_len += len(entete_match.group(0))
        
    first = True 
    
    msg_prec = entete_match.group(0)
    for msg in arr_msg :
        msg["message"] = msg["message"].replace("+", "\+")
        msg["message"] = msg["message"].replace("?", "\?")
        msg["message"] = msg["message"].replace("$", "\$")
        msg["message"] = msg["message"].replace(".", "\.")

        if first :
            first = False
            
        regex_msg = "|".join(msg["message"].replace("=", "").split())
        
        msg_match = re.search("(METAR|SPECI)(" + regex_msg + "|\n|\r|\s)+=", content)
        
        if msg_match :
            msg_act = msg_match.group(0).replace("+", "\+")
            msg_act = msg_match.group(0).replace("?", "\?")
            msg_act = msg_match.group(0).replace("$", "\$")
            msg_act = msg_match.group(0).replace(".", "\.")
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
                #whitespace_count = re.search("(" + regex_msg_pos + "|\s|\r|\n)+",msg_act )
                if whitespace_count:
                    msg["position"] = msgs_len + len(whitespace_count.group(0))
                else :
                    msg["position"] = msgs_len +1 
        else :
            msg["position"] = -1
        
        msgs_len += len(msg_act)
        msg["message"] = msg["message"].replace("\+", "+")
        msg["message"] = msg["message"].replace("\?", "?")
        msg["message"] = msg["message"].replace("\$", "$")
        msg["message"] = msg["message"].replace("\.", ".")
        msg_prec = msg_act

    erreur = []
    for msg_element in arr_msg :
        if msg_element["message_erreurs"] :
            erreur.append(msg_element)
    return erreur

