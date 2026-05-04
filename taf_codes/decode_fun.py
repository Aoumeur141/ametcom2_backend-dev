import re


class Cloud:
    NsNsNs = False
    hshshs = False
    CB = False
    TCU = False
    NSC = False
    VV = False

    def __init__(self) :
        self.NsNsNs = False
        self.hshshs = False
        self.CB = False
        self.TCU = False
        self.NSC = False
        self.VV = False

class Tendance : 
    TTYYGGgg = False
    PROB = False
    TTTTT = False
    YYGG = False
    YeYeGeGe = False
    ddd = False
    ff = False
    fmfm = False
    uniteVent = False
    cavok = False
    VVVV = False
    ww = []
    nsw = False
    cloud = []

    def __init__(self) :
        self.TTYYGGgg = False
        self.PROB = False
        self.TTTTT = False
        self.YYGG = False
        self.YeYeGeGe = False
        self.ddd = False
        self.ff = False
        self.fmfm = False
        self.uniteVent = False
        self.cavok = False
        self.VVVV = False
        self.ww = []
        self.nsw = False
        self.cloud = []

class Entete :
    T1T2 = False
    A1A2 = False
    ii = False
    CCCC = False
    YY = False
    GG = False
    gg = False
    BBB = False

    def __init__(self) :
        self.T1T2 = False
        self.A1A2 = False
        self.ii = False
        self.CCCC = False
        self.YY = False
        self.GG = False
        self.gg = False
        self.BBB = False

class TAF :
    message = False
    type_message = False
    AMD = False
    COR = False
    cccc = False
    YYGGgg = False
    NIL = False
    Y1Y1G1G1 = False
    Y2Y2G2G2 = False
    CNL = False
    ddd = False
    ff = False
    fmfm = False
    uniteVent = False
    cavok = False
    VVVV = False
    ww = []
    cloud = []
    txtftf = False
    txyfyfgfgf = False
    tntftf = False
    tnyfyfgfgf = False
    tendance = []

    def __init__(self) :
        self.message = False
        self.type_message = False
        self.AMD = False
        self.COR = False
        self.cccc = False
        self.YYGGgg = False
        self.NIL = False
        self.Y1Y1G1G1 = False
        self.Y2Y2G2G2 = False
        self.CNL = False
        self.ddd = False
        self.ff = False
        self.fmfm = False
        self.uniteVent = False
        self.cavok = False
        self.VVVV = False
        self.ww = []
        self.cloud = []
        self.txtftf = False
        self.txyfyfgfgf = False
        self.tntftf = False
        self.tnyfyfgfgf = False
        self.tendance = []


def decode_GroupNuage(group):
    # Décodage de la partie représentant les nuages dans un message TAF
            #12                    3          4           5              6           
    regEx = "((FEW|SCT|BKN|OVC|///)([0-9/]{3})(CB|TCU)? )|(VV[0-9/]{3} )|(NSC )"
    cloud_match = re.finditer(regEx,group)
    clouds = []
    for cl in cloud_match :
        cloud = Cloud()
        if cl.group(1) :
            cloud.NsNsNs = cl.group(2)
            cloud.hshshs = cl.group(3)
            if cl.group(4) :
                if cl.group(4) == 'CB' :
                    cloud.CB = True
                else :
                    cloud.TCU = True
        elif cl.group(5) :
            cloud.VV = cl.group(5)[2:]
        else :
            cloud.NSC = True
        clouds.append(cloud.__dict__)
    # for i in clouds :
    #     print(i.__dict__)

    return clouds


def decode_tendance(group) :
    # Décodage de la partie représentant la tendance message TAF
    #                        12             34                 5               67          8
    result = re.finditer(   "((FM[0-9]{6} )|((PROB30 |PROB40 )?(BECMG |TEMPO )?(([0-9]{4})/([0-9]{4})) ))" + 
                            #910     12          13           14             15
                            "(((VRB)|([0-9/]{3}))(P?[0-9/]{2})(GP?[0-9/]{2})?(MPS|KT) )?" + 
                            #16         19           20      22                                                                                                                 28
                            "((CAVOK )|(([0-9/]{4} )?((NSW )|((((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){1,3}) ){0,3}))((((FEW|SCT|BKN|OVC|///)[0-9/]{3}(CB|TCU)? ){1,6})|(VV[0-9/]{3} )|(NSC ))?))?" , group
                        )
    tendances =[]
    for tend in result :
        tendance = Tendance()
        if tend.group(2) : 
            tendance.TTYYGGgg = tend.group(2)
        else :
            if tend.group(4) :
                tendance.PROB = tend.group(4)[:-1]
            if  tend.group(5) :
                tendance.TTTTT = tend.group(5)[:-1]
            tendance.YYGG = tend.group(7)
            tendance.YeYeGeGe = tend.group(8)
        if tend.group(9): 
            tendance.ddd = tend.group(10)
            tendance.ff = tend.group(13)
            if tend.group(14) :
                tendance.fmfm = tend.group(14)[1:]
            tendance.uniteVent = tend.group(15)
        if tend.group(16) :
            if tend.group(17) :
                tendance.cavok = True
            else :
                if tend.group(19) :
                    tendance.VVVV = tend.group(19)[:-1]
                if tend.group(20) :
                    if tend.group(21) :
                        tendance.nsw = True
                    else :
                        if tend.group(22) :
                            tendance.ww = tend.group(22).split()
                if tend.group(28) :
                    tendance.cloud = decode_GroupNuage(tend.group(28))
        
        tendances.append(tendance.__dict__)
    # for i in tendances :
    #     print(i.__dict__)
    return tendances


def decode_taf_msg (message) :
    # Lancement du décodage du message TAF
    # message : (str) contenu du message à décoder
    # Retourne un dictionnaire contenant le message TAF décodé si le message est valide, None sinon

    #                    1     2           3          4           56      78
    result = re.search( '(TAF) (AMD |COR )?([A-Z]{4}) ([0-9]{6}Z) ((NIL )|(([0-9]{4}/[0-9]{4}) '+
                        #910     11       15          16           17             18
                        '((CNL )|((((VRB)|([0-9/]{3}))(P?[0-9/]{2})(GP?[0-9/]{2})?(MPS|KT)) '+
                        #19        21           23                                                                                                                29
                        '((CAVOK )|(([0-9/]{4}) ((((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){1,3}) ){0,3})((((FEW|SCT|BKN|OVC|///)[0-9/]{3}(CB|TCU)? ){1,6})|(VV[0-9/]{3} )|(NSC ))?))'+
                        #36  38            39            40 41            42
                        '((TX(M?[0-9/]{2})/([0-9/]{4})Z) (TN(M?[0-9/]{2})/([0-9/]{4})Z) )?'+
                        #43                                                  
                        '((((FM[0-9]{6} )|((PROB30 |PROB40 )?(BECMG |TEMPO )?([0-9]{4}/[0-9]{4}) ))(((VRB)|([0-9/]{3}))P?[0-9/]{2}(GP?[0-9/]{2})?(MPS|KT) )?((CAVOK )|(([0-9/]{4} )?((NSW )|((((\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){1,3}) ){0,3}))((((FEW|SCT|BKN|OVC|///)[0-9/]{3}(CB|TCU)? ){1,6})|(VV[0-9/]{3} )|(NSC ))?))?)*)'+

                        '))))=', message)
    if result :
        taf_decoded = TAF()
        taf_decoded.message = result.group(0)
        taf_decoded.type_message = result.group(1)
        if result.group(2) :
            if 'AMD' in result.group(2) :
                taf_decoded.AMD = True
            else :
                taf_decoded.COR = True
        taf_decoded.cccc = result.group(3)
        taf_decoded.YYGGgg = result.group(4)
        if result.group(6) :
            taf_decoded.NIL = True
        else :
            taf_decoded.Y1Y1G1G1 = result.group(8)[:4]
            taf_decoded.Y2Y2G2G2 = result.group(8)[5:]
        if result.group(10) :
            taf_decoded.CNL = True
        else :
            taf_decoded.ddd = result.group(13)
            taf_decoded.ff = result.group(16)
            if result.group(17) :
                taf_decoded.fmfm = result.group(17)[1:]
            taf_decoded.uniteVent = result.group(18)
            if result.group(20) :
                taf_decoded.cavok = True
            else :
                taf_decoded.VVVV = result.group(22)
                if result.group(23) :
                    taf_decoded.ww = result.group(23).split()
                if result.group(29) :
                    taf_decoded.cloud = decode_GroupNuage(result.group(29))
            
            if result.group(36) :
                taf_decoded.txtftf = result.group(38)
                taf_decoded.txyfyfgfgf = result.group(39)
                taf_decoded.tntftf = result.group(41)
                taf_decoded.tnyfyfgfgf = result.group(42)
            
            if result.group(43) :
                taf_decoded.tendance = decode_tendance(result.group(43))

            # print("----------------------------------------------------------------------------------")
            # print(taf_decoded.__dict__)  
            # print("----------------------------------------------------------------------------------")

            
            
        return taf_decoded.__dict__
    else :
        return None 


def check_entete (message) :
    # Vérifier la validité et décode l'entête du message Taf
    entete_match = re.search("([A-Z]{2})([A-Z]{2})([0-9]{2}) ([A-Z]{4}) ([0-9]{2})([0-9]{2})([0-9]{2})( [A-Z]{3})?", message)
    if entete_match :
        entete_taf = Entete()
        entete_taf.T1T2 = entete_match.group(1) 
        entete_taf.A1A2 =  entete_match.group(2) 
        entete_taf.ii = entete_match.group(3) 
        entete_taf.CCCC =  entete_match.group(4) 
        entete_taf.YY =  entete_match.group(5) 
        entete_taf.GG =  entete_match.group(6) 
        entete_taf.gg =  entete_match.group(7) 
        entete_taf.BBB = entete_match.group(8)[1:] if entete_match.group(8) != None else False
        
        return entete_taf.__dict__
    else :
        return None


def decode_taf_bulletin(entete,message) :
    # Décodage d'un message TAF 
    # message : (str) contenu du message à décoder
    # Retourne un dictionnaire contenant le message TAF décodé si le message est valide, None sinon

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
        decoded_msg = decode_taf_msg(msg.group(0))
        if decoded_msg :
            bulletin_decoded['messages'].append(decoded_msg)
    

    if bulletin_decoded['messages'] :
        return message, bulletin_decoded
    else :
        return message, None

    

# message = 'FTAL40 DAMM 121100\r\r\nTAF DAAG 121100Z 1212/1312 30008KT 9999 FEW020 BKN080 TEMPO\r\r\n1212/1221 FEW026CB PROB40 TEMPO 1213/1218 -TSRA \r\r\nFEW033CB='+\
#             'TAF DAAT 121100Z 1212/1312 14018KT CAVOK=\r\r\nTAF DABB 121100Z 1212/1312 03008KT 9999 FEW020 SCT100 TEMPO \r\r\n1212/1224 30014KT FEW026CB PROB40 TEMPO 1213/1221 '+\
#              '\r\r\n4000 -TSRA FEW020CB BKN026 PROB40 TEMPO 1300/1310\r\r\n32014KT 4000 RA FEW020CB BKN030=\r\r\nTAF DABC 121100Z 1212/1312 24008KT 9999 FEW033 SCT100 TEMPO '+\
#             '1212/1224 30014KT FEW026CB PROB40 TEMPO 1214/1221\r\r\nVRB15G25KT 4000 -TSRA FEW020CB BKN030 PROB40 TEMPO \r\r\n 1302/1308 3000 BR BKN010='+\
#                 'TAF DABS 121100Z 1212/1312 26008KT 9999 FEW033 SCT100 TEMPO \r\r\n1212/1221 33013KT FEW030CB PROB40 TEMPO 1214/1220\r\r\nVRB15G25KT 4000 -TSRA FEW020CB BKN030='+\
#                 'TAF DAOI 121100Z 1212/1312 VRB02KT 9000 FEW023 SCT026 BECMG \r\r\n1213/1216 01012KT PROB40 TEMPO 1218/1306 5000 TSRA\r\r\nFEW026CB BECMG 1300/1303 VRB02KT='+\
#                     'TAF DABB 121110Z NIL='



# message, data_bulletin = decode_taf_bulletin("FTAL40 DAMM 121100",message)
# directory = 'test_xml/'
# fn = convertCompilation(data_bulletin, directory)




