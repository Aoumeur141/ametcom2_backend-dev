import re
import datetime
from .Metar import Metar, previsionMetar, RDRDRDR, cloud



def decoderdddffGfmfm(metar, group):
    """
    Décodage du groupe dddffGfmfm
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
    regEx = "(([0-9/]{3})|(VRB))?([0-9/]{2})(G[0-9/]{2})?(KT|MPS)"
    result = re.search(regEx, group)
    if result :
        if result.group(3) :
            metar.VRB = True
        else: 
            if result.group(2) :
                metar.ddd = result.group(2)
        metar.ff = result.group(4)
        if result.group(5) :
            metar.Gfmfm = result.group(5)
        metar.unite_vent = result.group(6)


def decoderdndndnVdxdxdx(metar, group):
    """
    Décodage du groupe dndndnVdxdxdx
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
    tab = group.split("V")
    metar.dndndn = tab[0]
    metar.dxdxdx = tab[1].strip()


def decoderVVVV(metar, group):
    """
    Décodage du groupe VVVV ou CAVOK
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
    regEx = "(CAVOK)|(([0-9]{4})(NDV)?)"
    result = re.search(regEx, group)
    if result :
        if (result.group(1)) :
            metar.CAVOK = True
            metar.VVVV = 10000
        else :
            metar.VVVV = result.group(3)
            if result.group(4) :
                metar.NDV = True


def decoderVNVNVNVNDv(metar, group):
    """
    Décodage du groupe VNVNVNVNDv
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
    try:
        metar.VNVNVNVN = group[0:4]
    except:
        metar.VNVNVNVN = 99999
    res = re.search("(NE|NW|N|E|SW|SE|S|W)", group) 
    if res :
        metar.Dv = res.group(1)


def decoderVMVMVMVMDv(metar, group):
    """
    Décodage du groupe VMVMVMVMDv
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
    try:
        metar.VMVMVMVM = group[0:4]
    except:
        metar.VMVMVMVM = 99999
    res = re.search("(NE|NW|N|E|SW|SE|S|W)", group) 
    if res :
        metar.Dv_2 = res.group(1)


def decoderRDRDRVRVRVRVRi(metar, group):
    """
    Décodage du groupe RDRDRVRVRVRVRi
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
    #         1         2        34              5 67                8   
    regEx = "R([0-9]{2})(C|R|L)?/((M|P)?[0-9]{4})(V((M|P)?[0-9]{4}))?(U|D|N)?"
    tab_match = re.findall(regEx, group)
    tab = []
    metar.tabRVRVR = []

    for grp in tab_match :
        tab.append(grp)
    for i in range(len(tab)):
        x = RDRDRDR()
        x.RDRDR = tab[i][0]
        if tab[i][1] != '' :
            x.pos = tab[i][1]
        x.VRVRVRVR = tab[i][2]
        if tab[i][4] != '' :
            x.VVRVRVRVR = tab[i][5]
        if tab[i][7] != '' :
            x.i = tab[i][7]
        metar.tabRVRVR.append(x)


def decoderww_prime(metar, group):
    """
    Décodage du groupe W'W'
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
    metar.phenomen = []
    all_msg = group.split()
    for msg in all_msg :
        regEx = "((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){0,3})"
        ww_match = re.match(regEx, msg)
        if ww_match and ww_match.group(1) != "":
            metar.phenomen.append(ww_match.group(1))


def decoderVVhshshs(metar, group):
    """
    Décodage du groupe VVhshshs
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
    group = group.strip()
    try:
        if group[2:5] == "///":
            metar.VVhshshs = "///"
        else:
            metar.VVhshshs = str(int(group[2:5]) * 100)
    except:
        metar.VVhshshs = 99999


def decoderTT_TdTd(metar, group):
    """
    Décodage du groupe TT et TdTd
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
    regEx = " (M)?([0-9/]{2})/(M)?([0-9/]{2}) "
    temp_match = re.search(regEx,group)
    if temp_match :
        if temp_match.group(1) :
            metar.TT_prime = "-" + temp_match.group(2)
        else :
            metar.TT_prime = temp_match.group(2)
        if temp_match.group(3) :
            metar.TdTd_prime = "-" + temp_match.group(4)
        else :
            metar.TdTd_prime = temp_match.group(4)


def decoderQPHPHPHPH(metar, group):
    """
    Décodage du groupe QPHPHPHPH
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
    regEx = " Q([0-9/]{4}) "
    ph_match = re.search(regEx, group)
    if ph_match :
        metar.PHPHPHPH = ph_match.group(1)


def decoderREww_prime(metar, group):
    """
    Décodage du groupe REW'W'
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
            # 12  3
    regEx = " ((RE(MI|BC|PR|DR|BL|SH|TS|FZ|DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){1,2} )" + \
            "(WS ((R[0-9]{2})|(ALL RWY)) )?((W[0-9]{2})/((S[0-9])|(H[0-9]{3})) )?" + \
            "(R[0-9/]{2}/(([0-9/]{6})|(CLRD[0-9/]{2})) )?)"
    result_match = re.search(regEx, group)
    if result_match :
        all_grp = result_match.group(1)
        metar.REww_prime = result_match.group(2)
        result = re.search("WS ((R[0-9]{2})|(ALL RWY))", all_grp )
        if result :
            if result.group(2) :
                metar.WSRDRDR = result.group(2)
            elif result.group(3) :
                metar.WSALLRWY = True
        
        result = re.search("(W[0-9]{2})/((S[0-9])|(H[0-9]{3}))", all_grp )
        if result :
            metar.WTSTS = result.group(1)
            if result.group(3) :
                metar.SS = result.group(3)
            else :
                metar.HHSHSHS
        
        result = re.search("(R[0-9/]{2}/(([0-9/]{6})|(CLRD[0-9/]{2})))", all_grp )
        if result :
            metar.RDRDR_ERCReReRBRBR = result.group(1)


def decoderGroupNuage(metar, group):
    """
    Décodage du groupe GroupNuage
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
            #123                        4          5          6             7     8      
    regEx = "(((FEW|SCT|BKN|OVC|///)([0-9/]{3})(CB|TCU)?)|(VV[0-9/]{3})|(NSC)|(NCD))"
    # regEx = "(((SKC|FEW|SCT|BKN|OVC|///)([0-9/]{3})(CB|TCU)?)|(VV[0-9/]{3})|(NSC)|(NCD))"
    cloud_match = re.findall(regEx,group)
    metar.tableauNuages = []
    if cloud_match :
        for nuage in cloud_match :
            x = cloud()
            if nuage[1]  :
                x.NsNsNs = nuage[2]
                x.hshshs = nuage[3]
                if nuage[3] :
                    if nuage[3] == "CB" :
                        x.CB = True
                    if nuage[3] == "TCU" :
                        x.TCU = True
            elif nuage[5]  :
                x.VV = nuage[5]
            elif nuage[6] :
                x.NSC = True
            else :
                x.NCD = True
            metar.tableauNuages.append(x)


def decoderww_prevision(prev, group):
    """
    Décodage du groupe WW du groupe prévision
    metar: objet contenant les valeurs décodées
    group: chaine du groupe à décoder
    """
    prev.phenomen = []
    all_msg = group.split()
    for msg in all_msg :
        regEx = "((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){0,3})"
        ww_match = re.match(regEx, msg)
        if ww_match and ww_match.group(1) != "":
            prev.phenomen.append(ww_match.group(1)) 


def decoderPrevision(group):
    prevision = previsionMetar()
    prev_result = re.match("(NOSIG|BECMG|TEMPO)", group)
    if prev_result:
        if prev_result.group(1) == "NOSIG" :
            prevision.NOSIG = True
            return prevision
        else :
            prevision.TTTTT = prev_result.group(1)
        msg = str.replace(group, prev_result.group(1) + " ", "" )
        time_result = re.match("((FM|TL|AT)([0-9/]{4})( (FM|TL|AT)([0-9/]{4}))?)", msg)
        if time_result:
            prevision.TT1 = time_result.group(2)
            prevision.GG1 = time_result.group(3)[0:2]
            prevision.gg1 = time_result.group(3)[2:4]
            if (time_result.group(4) != None) :
                prevision.TT2 = time_result.group(5)
                prevision.GG2 = time_result.group(6)[0:2]
                prevision.gg2 = time_result.group(6)[2:4]
            msg = str.replace(msg, time_result.group(1) + " ", "" )
        result = re.match("((([0-9/]{3})|(VRB))([0-9/]{2})(G[0-9/]{2})?(KT|MPS))", msg)
        if result:
            if result.group(3):
                prevision.ddd = result.group(3)
            if result.group(4):
                prevision.VRB = True
            prevision.ff = result.group(5)
            if result.group(6):
                prevision.fmfm = result.group(6)[1:]
            prevision.unite_vent = result.group(7)
            msg = str.replace(msg, result.group(1) + " ", "" )
        result = re.match("((CAVOK)|(([0-9]{4})(NDV)?))", msg)
        if result :
            if result.group(2) :
                prevision.CAVOK = True
            else :
                prevision.VVVV = result.group(4)
                if result.group(5) != "" :
                    prevision.NDV = True
            msg = str.replace(msg, result.group(1) + " ", "" )   
        result = re.match("((NSW)|(((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){0,3}( )?){0,3}))", msg)
        if result :
            if result.group(2) :
                prevision.NSW = True
                msg = str.replace(msg, result.group(1) + " ", "" )
            else :
                decoderww_prevision(prevision,result.group(3))
                msg = str.replace(msg, result.group(1) , "" )
        result = re.finditer("((SKC|FEW|SCT|BKN|OVC|///)([0-9/]{3})(CB|TCU)?)|(VV[0-9/]{3})|(NSC)|(NCD)", msg)
        if result :
            for res in result :
                cld = cloud()
                if (res.group(1)) :
                    cld.NsNsNs = res.group(2)
                    cld.hshshs = res.group(3)
                    if res.group(3) == "CB" :
                        cld.CB = True
                    elif res.group(3) == "TCU" :
                        cld.TCU = True
                elif res.group(5) :
                    cld.VV = res.group(5)[2:]
                elif res.group(6) :
                    cld.NSC = True
                elif res.group(7) :
                    cld.NCD = True
                prevision.cloud.append(cld)
    return prevision

def get_date_from_str(dd,hh,mm):
    """
    Décode le jour l'heure et les minutes à partir du message
    dd: jour (str)
    hh: heure (str)
    mm: minute (str)
    return: year (str), month (str), day (str), hour (str), minute (str)
    """
    today = datetime.datetime.now(datetime.timezone.utc)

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


def decode_metar_msg(msg):
    """
    Est appelée par "get_decoded_metar_bulletin_json" 
    Lancement du décodage d'un messages METAR
    msg: contenu du message (le message METAR brut)
    return: Retourne le message brut et (un Objet Metar si le message est correct syntaxiquement sinon retourne une chaine vide)
    """
                              #1             2      3          4           5      6
    result_reg = re.search("((METAR|SPECI) (COR )?([A-Z]{4}) ([0-9]{6}Z) (NIL )?(AUTO )?" +  
                            #78                            11           12
                            "((([0-9/]{3})|(VRB))?[0-9/]{2}(G[0-9/]{2})?((KT )|(MPS )))?" +
                            #15                   16
                            "([0-9]{3}V[0-9]{3} )?((CAVOK )|([0-9/]{4}(NDV)? ))?" + 
                            #20                                22
                            "([0-9]{4}(NE|NW|N|E|SW|SE|S|W)? )?([0-9]{4}(NE|NW|N|E|SW|SE|S|W)? )?" +  
                            #24                                                             
                            "((R[0-9]{2}(C|R|L)?/(M|P)?[0-9]{4}(V(M|P)?[0-9]{4})?(U|D|N)? ){0,4})" + 
                            "((((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){0,3} ){0,3})|(/////////))" +  
                            "((((FEW|SCT|BKN|OVC|///)[0-9/]{3}(CB|TCU)? ){1,6})|(VV[0-9/]{3} )|(NSC )|(NCD ))?" + 
                            "(M?[0-9/]{2}/M?[0-9/]{2} )?"+ 
                            "(Q[0-9/]{4} )?" +  
                            "(RE(MI|BC|PR|DR|BL|SH|TS|FZ|DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){1,2} )?" + 
                            "((WS )((R[0-9]{2})|ALL RWY) )?((W[0-9]{2})/((S[0-9])|(H[0-9]{3})) )?" + 
                            "(R[0-9/]{2}/(([0-9/]{6})|(CLRD[0-9/]{2})) )?)" + 
                            "((NOSIG)|((BECMG |TEMPO )((FM|TL|AT)[0-9/]{4} ){0,2}))?" +  
                            "((([0-9/]{3})|(VRB))[0-9/]{2}(G[0-9/]{2})?(KT|MPS)( )?)?" + 
                            "((CAVOK( )?)|([0-9]{4}(NDV)?( )?))?" + 
                            "((((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){0,3}( )?){0,3})|(NSW( )?))" + 
                            "((((FEW|SCT|BKN|OVC|///)[0-9/]{3}(CB|TCU)?( )?){1,6})|(VV[0-9/]{3}( )?)|(NSC( )?)|(NCD( )?))?" + 
                            "(RMK [A-Z0-9/\s]*)?" +
                            "="
                            , msg)
    if result_reg:
        metar = Metar()
        metar.message = str.replace(result_reg.group(0), " =", "=")
        part1 = result_reg.group(1)
        metar.type_message = result_reg.group(2)
        if result_reg.group(3):
            metar.COR = True
        metar.CCCC = result_reg.group(4)
        yyyy, mm, dd, hh,min = get_date_from_str(result_reg.group(5)[0:2], result_reg.group(5)[2:4], result_reg.group(5)[4:6])
        metar.year = yyyy
        metar.month = mm
        metar.YY = dd
        metar.GG = hh
        metar.ggZ = min
        if result_reg.group(6) :
            metar.NIL = True
        if result_reg.group(7) :
            metar.AUTO = True
        if result_reg.group(8) :
            decoderdddffGfmfm(metar,result_reg.group(8))
        if result_reg.group(16) :
            decoderdndndnVdxdxdx(metar,result_reg.group(16))
        if result_reg.group(17) :    
            decoderVVVV(metar,result_reg.group(17))
        if result_reg.group(21) :
            decoderVNVNVNVNDv(metar, result_reg.group(21))
        if result_reg.group(23) :
            decoderVMVMVMVMDv(metar, result_reg.group(23))
        if result_reg.group(25) :
            decoderRDRDRVRVRVRVRi(metar, result_reg.group(25))   
        decoderww_prime(metar,part1)
        decoderGroupNuage(metar,part1)
        decoderTT_TdTd(metar,part1)
        decoderQPHPHPHPH(metar, part1)
        decoderREww_prime(metar, part1)
        part2 = str.replace(msg, part1, "")
        result_part2 =  re.search ("(((NOSIG)|((BECMG |TEMPO )((FM|TL|AT)[0-9/]{4} ){0,2}))" +  
                                    "((([0-9/]{3})|(VRB))[0-9/]{2}(G[0-9/]{2})?(KT|MPS)( )?)?" + 
                                    "((CAVOK( )?)|([0-9]{4}(NDV)?( )?))?" + 
                                    "((((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){0,3}( )?){0,3})|(NSW( )?))" + 
                                    "((((SKC|FEW|SCT|BKN|OVC|///)[0-9/]{3}(CB|TCU)?)|(VV[0-9/]{3})|(NSC)|(NCD))( )?){0,6})", part2)
        if (result_part2) :
            metar.listePrevision = decoderPrevision(result_part2.group(1))
        rmk = result_reg.groups()[-1]
        if rmk :
            metar.RMK = rmk
        return str.replace(result_reg.group(0), " =", "="), metar
    else:
        return str.replace(msg, " =", "="), ""

def check_header (content, metar_json) :
    """
    Vérifie la validité de l'entête du message
    content: Message brut (entête + contenu)
    metar_json: dict contenant tous les messages décodés contenus dans le bulletin avec leur entête
    """
    #Regular expression
    result_header = re.match(".*((SA|SP)([A-Z]{2})([0-9]{2}) ([A-Z]{4}) ([0-3][0-9][0-2][0-9][0-5][0-9]))", content)
    if(result_header) : 
        year,month,day,hour,minute = get_date_from_str (result_header.group(6)[:2],result_header.group(6)[2:4],result_header.group(6)[4:])
        metar_json["HEADER"] = {
        "T1T2" : result_header.group(2),
        "A1A2" : result_header.group(3),
        "NUMBER" : result_header.group(4),
        "CCCC" : result_header.group(5),
        "DATE" : {
            "YEAR" : year,
            "MONTH" : month,
            "DAY" : day,
            "TIME" : {
                "HH" : hour ,
                "MM" : minute ,
                }
            },
        }
        return True
    else :
        return False

def from_metar_array_to_json (arr_metar, metar_json) :
    """
    Convertit un objet Metar en dictionnaire
    arr_metar: tableau contenant tous les objets
    metar_json: dict contenant tous les messages décodés contenus dans le bulletin
    """
    #Transform array to json struct
    for metar in arr_metar :
        metar_json["BULLETIN"].append({
            "MESSAGE" : metar.message,
            "TYPE" : metar.type_message,
            "COR" : metar.COR,
            "CCCC" : metar.CCCC,
            "year" : metar.year,
            "month" : metar.month,
            "YY" : metar.YY,
            "GG" : metar.GG,
            "ggZ" : metar.ggZ,
            "NIL" : metar.NIL,
            "AUTO" : metar.AUTO,
            "ddd" : metar.ddd,
            "ff" : metar.ff,
            "VRB" : metar.VRB,
            "Gfmfm" : metar.Gfmfm,
            "unite_vent" : metar.unite_vent,
            "dndndn" : metar.dndndn,
            "dxdxdx" : metar.dxdxdx,
            "VVVV" : metar.VVVV,
            "CAVOK" : metar.CAVOK,
            "NDV" : metar.NDV,
            "VNVNVNVN" : metar.VNVNVNVN,
            "Dv" : metar.Dv,
            "VMVMVMVM" : metar.VMVMVMVM,
            "Dv_2" : metar.Dv_2,
            "tabRVRVR" : from_tab_RDRDRDR_to_json(metar.tabRVRVR),
            "phenomen" : metar.phenomen,
            "tableauNuages" : from_tab_cloud_to_json(metar.tableauNuages),
            "TT_prime" : metar.TT_prime,
            "TdTd_prime" : metar.TdTd_prime,
            "PHPHPHPH" : metar.PHPHPHPH,
            "REww_prime" : metar.REww_prime,
            "WSRDRDR" : metar.WSRDRDR,
            "WSALLRWY" : metar.WSALLRWY,
            "WTSTS" : metar.WTSTS,
            "SS" : metar.SS,
            "HHSHSHS" : metar.HHSHSHS,
            "RDRDR_ERCReReRBRBR" : metar.RDRDR_ERCReReRBRBR,
            "listePrevision" : from_prev_to_json(metar.listePrevision),
            "RMK" : metar.RMK
        })


def from_tab_RDRDRDR_to_json(tabRVRVR) :
    """
    Convertit un tableau d'objets RDRDRDR d'un objet Metar en un tableau de dictionnaire
    tabRVRVR: tableau contenant tous les objets RDRDRDR
    retunr: tableau de dictionnaire
    """
    p = []
    for rvrvr in tabRVRVR :
        p.append({
            "RDRDR" : rvrvr.RDRDR,
            "pos" : rvrvr.pos, 
            "VRVRVRVR" : rvrvr.VRVRVRVR,
            "VVRVRVRVR" : rvrvr.VVRVRVRVR,
            "i" : rvrvr.i
        })
    return p


def from_tab_cloud_to_json(tabcloud) :
    """
    Convertit un tableau d'objets Cloud d'un objet Metar en un tableau de dictionnaire
    tabRVRVR: tableau contenant tous les objets Cloud
    retunr: tableau de dictionnaire
    """
    p = []
    for cld in tabcloud :
        p.append({
            "NsNsNs" : cld.NsNsNs,
            "hshshs" : cld.hshshs,
            "CB" : cld.CB,
            "TCU" : cld.TCU,
            "NSC" : cld.NSC,
            "NCD" : cld.NCD,
            "VV" : cld.VV
        })
    return p


def from_prev_to_json (prev) :
    """
    Convertit un objet previsionMetar d'un objet Metar en un dictionnaire
    prev: objet previsionMetar
    return: un dictionnaire représentant la partie prévision du message Metar
    """
    p = {}
    p["PREVISION"] = {
        "NOSIG" : prev.NOSIG,
        "TTTTT" : prev.TTTTT,
        "TT1" : prev.TT1,
        "GG1" : prev.GG1,
        "gg1" : prev.gg1,
        "TT2" : prev.TT2,
        "GG2" : prev.GG2,
        "gg2" : prev.gg2,
        "ddd" : prev.ddd,
        "ff" : prev.ff,
        "VRB" : prev.VRB,
        "fmfm" : prev.fmfm,
        "unite_vent" : prev.unite_vent,
        "CAVOK" : prev.CAVOK,
        "VVVV" : prev.VVVV,
        "NDV" : prev.NDV,
        "NSW" : prev.NSW,
        "phenomen" : prev.phenomen,
        "cloud" : prev.cloud
    }
    return p["PREVISION"]


def issue_time_bulletin_validaion (year, month, dd, hh, mm) :
    """
    Vérifie la date du message et sa validité par rapport à l'heure actuelle
    year: l'année du message
    month: le mois du message
    dd: le jour du message
    hh: l'heure du message
    mm: la minute du message
    retourne True si la date est valide sinon False
    """
    today = datetime.datetime.now(datetime.timezone.utc)

    try :
        d = datetime.datetime( int(year), int(month), int(dd), int(hh), int(mm), 00, tzinfo=datetime.timezone.utc  )
        minutes_15 = datetime.timedelta(minutes= 15)
        minutes_90 = datetime.timedelta(minutes= 90)
        if (d > today - minutes_15) and (d < today + minutes_90) : 
            return True
        else :
            return False
    except ValueError:
        return False


def get_decoded_metar_bulletin_json(header, list_messages) :
    """
    Lancement du décodage d'un bulletin METAR ou SPECI (entête + messages)
    header: l'entête du message
    list_messages: chaine contenant les messages du bulletin (observations METAR/SPECI)
    return: un dictionnaire contenant tous les messages décodés
    """
    metar_json = {}
    metar_json["HEADER"] = {}
    metar_json["BULLETIN"] = []
    
    bulletin = " ".join(list_messages.split())
    bulletin = str.replace(bulletin, "=", " =")
    if check_header("S" + header[1:],metar_json) :
        messages = re.finditer("((METAR|SPECI)([^=])+ =)", bulletin)
        arr_metar = []
        for msg in messages:
            res, metar = decode_metar_msg(msg.group(1))
            if (metar != "") :
                arr_metar.append(metar)
        if arr_metar :
            from_metar_array_to_json(arr_metar, metar_json)
    return metar_json
    