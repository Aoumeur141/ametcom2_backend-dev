import re
import json
from .utils import *
import datetime


def isvalid_section0_synop (msg) :
    # Vérifie la validité syntaxique de la section 0 du message
    # Renvoie True si la section 0 du message SYNOP est valide, False sinon

    #        1      2         3         4       5   
    regEX = "(AAXX) ([0-9]{2})([0-9]{2})([0-9]) ([0-9]{5}) "
    # MiMiMjMj YYGGIw IIiii
    sec0_match = re.search(regEX, msg)
    if sec0_match :
        return True
    else :
        return False


def decode_section0_synop (msg) :
    # Décoder la section 0 du message SYNOP dans un objet Section0

    #        1      2         3         4       5   
    regEX = "(AAXX) ([0-9]{2})([0-9]{2})([0-9]) ([0-9]{5}) "
    sec0_match = re.search(regEX, msg)
    if sec0_match :
        sec0 = Section0()
        sec0.MiMiMjMj = sec0_match.group(1)
        yyyy, mm, dd, hh,min = get_date_from_str(sec0_match.group(2), sec0_match.group(3), "00")
        sec0.year = yyyy
        sec0.month = mm
        sec0.YY = dd
        sec0.GG = hh
        sec0.iw = sec0_match.group(4)
        sec0.II = sec0_match.group(5)[0:2]
        sec0.iii = sec0_match.group(5)[2:]
        return sec0, sec0_match.group(0)
    else :
        return None, ""




def isvalid_section0_ship (msg) :
    # Vérifie la validité syntaxique de la section 0 du message
    # Renvoie True si la section 0 du message SHIP est valide, False sinon


    #        1      23          4            5         6         7       8  9           10
    regEX = "(BBXX) (([0-9]{5})|([A-Z0-9]*)) ([0-9]{2})([0-9]{2})([0-9]) (99([0-9]{3})) ([0-9/]{5}) "
    sec0_match = re.search(regEX, msg)
    if sec0_match :
        return True
    else :
        return False


def decode_section0_ship (msg) :
    # Décoder la section 0 du message SHIP dans un objet Section0

    #        1      23          4            5         6         7       8  9           10
    regEX = "(BBXX) (([0-9]{5})|([A-Z0-9]*)) ([0-9]{2})([0-9]{2})([0-9]) (99([0-9]{3})) ([0-9/]{5}) "
    sec0_match = re.search(regEX, msg)
    if sec0_match :
        sec0 = Section0()
        sec0.MiMiMjMj = sec0_match.group(1)
        if sec0_match.group(3) :
            sec0.A1bwnbnbnb = sec0_match.group(3)
        if sec0_match.group(4) :
            sec0.DDDDD = sec0_match.group(4)
        yyyy, mm, dd, hh,min = get_date_from_str(sec0_match.group(5), sec0_match.group(6), "00")
        sec0.year = yyyy
        sec0.month = mm
        sec0.YY = dd
        sec0.GG = hh
        sec0.iw = sec0_match.group(7)
        sec0.LaLaLa = sec0_match.group(9)
        sec0.Qc = sec0_match.group(10)[0]
        sec0.LoLoLoLo = sec0_match.group(10)[1:]
        return sec0, sec0_match.group(0)
    else :
        return None,""




def isvalid_section0_synopmobil (msg) :
    # Vérifie la validité syntaxique de la section 0 du message
    # Renvoie True si la section 0 du message SYNOP MOBIL est valide, False sinon

    #        1      2           3         4         5       6  7            8           9           10
    regEX = "(OOXX) ([A-Z0-9]*) ([0-9]{2})([0-9]{2})([0-9]) (99([0-9/]{3})) ([0-9/]{5}) ([0-9/]{5}) ([0-9/]{5}) "
    sec0_match = re.search(regEX, msg)
    if sec0_match :
        return True
    else :
        return False


def decode_section0_synopmobil (msg) :
    # Décoder la section 0 du message SYNOP MOBIL dans un object Section0

    #        1      2           3         4         5       6  7            8           9           10
    regEX = "(OOXX) ([A-Z0-9]*) ([0-9]{2})([0-9]{2})([0-9]) (99([0-9/]{3})) ([0-9/]{5}) ([0-9/]{5}) ([0-9/]{5}) "
    sec0_match = re.search(regEX, msg)
    if sec0_match :
        sec0 = Section0()
        sec0.MiMiMjMj = sec0_match.group(1)
        sec0.DDDDD = sec0_match.group(2)
        yyyy, mm, dd, hh,min = get_date_from_str(sec0_match.group(3), sec0_match.group(4), "00")
        sec0.year = yyyy
        sec0.month = mm
        sec0.YY = dd
        sec0.GG = hh
        sec0.iw = sec0_match.group(5)
        sec0.LaLaLa = sec0_match.group(7)
        sec0.Qc = sec0_match.group(8)[0]
        sec0.LoLoLoLo = sec0_match.group(8)[1:]
        sec0.MMMULaULo = sec0_match.group(9)
        sec0.h0h0h0h0im = sec0_match.group(10)
        return sec0, sec0_match.group(0)
    else :
        return None, ""


def is_NIL (msg) :
    # Renvoie True si le message SYNOP est NIL

    regEx = "NIL "
    result = re.search(regEx, msg)
    if result :
        return True
    else :
        return False


def isvalid_section1 (msg) :
    # Vérifie la validité syntaxique de la section 1 du message
    # Renvoie True si la section 1 du message SYNOP est valide, False sinon
    
    content = msg
    #        1           2           3             4                  5                   6             7                        8             9             10            11            12             
    regEX = "([0-9/]{5}) ([0-9/]{5}) (00[0-9]{3} )?(1[01/][0-9/]{3} )?(2[019/][0-9/]{3} )?(3[0-9/]{4} )?(4[012345678/][0-9/]{3} )?(5[0-9/]{4} )?(6[0-9/]{4} )?(7[0-9/]{4} )?(8[0-9/]{4} )?(9[0-9/]{4} )?"
    #IrRxhVV Nddff 00fff 1snTTT 2snTdTdTd 3P0P0P0P0 4PPPP 5appp 6RRRtR 7wwW1W2 8NhCLCMCH 9GGgg
    sec1_match = re.search(regEX, content)
    if sec1_match :
        return True
    else :
        return False


def decode_section1 (msg) : 
    # Décoder la section 1 du message SYNOP dans un objet Section1

    content = msg
    #        1           2           3             4                  5                   6             7                        8             9             10            11            12             
    regEX = "([0-9/]{5}) ([0-9/]{5}) (00[0-9]{3} )?(1[01/][0-9/]{3} )?(2[019/][0-9/]{3} )?(3[0-9/]{4} )?(4[012345678/][0-9/]{3} )?(5[0-9/]{4} )?(6[0-9/]{4} )?(7[0-9/]{4} )?(8[0-9/]{4} )?(9[0-9/]{4} )?"
    sec1_match = re.search(regEX, content)
    if sec1_match :
        sec1 = Section1()
        sec1.ir = sec1_match.group(1)[0]
        sec1.ix = sec1_match.group(1)[1]
        sec1.h = sec1_match.group(1)[2]
        sec1.VV = sec1_match.group(1)[3:]
        sec1.N = sec1_match.group(2)[0]
        sec1.dd = sec1_match.group(2)[1:3]
        sec1.ff = sec1_match.group(2)[3:]
        
        if sec1_match.group(3) :
            sec1.fff00 = sec1_match.group(3)[2:5]
        if sec1_match.group(4) :
            if "/" in sec1_match.group(4)[1:5] :
                sec1.TTT_temperature = sec1_match.group(4)[1:5]
            elif sec1_match.group(4)[1] == "0" :
                sec1.TTT_temperature = str(int(sec1_match.group(4)[2:5])/10)
            elif sec1_match.group(4)[1] == "1" :
                sec1.TTT_temperature = "-" + str(int(sec1_match.group(4)[2:5])/10)
            else :
                sec1.TTT_temperature = sec1_match.group(4)[1:5]
        
        if sec1_match.group(5) :
            if "/" in sec1_match.group(5)[1:5] :
                sec1.TTT_dewpoint= sec1_match.group(5)[1:5]
            elif sec1_match.group(5)[1] == "0"  :
                sec1.TTT_dewpoint = str(int(sec1_match.group(5)[2:5])/10)
            elif sec1_match.group(5)[1] == "1" :
                sec1.TTT_dewpoint= "-" + str(int(sec1_match.group(5)[2:5])/10)
            elif sec1_match.group(5)[1] == "9" :
                sec1.TTT_humidity= str(int(sec1_match.group(5)[2:5]))
            else :
                sec1.TTT_dewpoint= sec1_match.group(5)[1:5]
        
        if sec1_match.group(6) :
            sec1.P0P0P0P0 = sec1_match.group(6)[1:5]

        if sec1_match.group(7) :  
            sec1.PPPP = sec1_match.group(7)[1:5]
        
        if sec1_match.group(8) :  
            sec1.a5 = sec1_match.group(8)[1]
            sec1.ppp5 = sec1_match.group(8)[2:5]
        
        if sec1_match.group(9) :  
            sec1.RRR = sec1_match.group(9)[1:4]
            sec1.tr = sec1_match.group(9)[4]
        
        if sec1_match.group(10) :  
            sec1.ww = sec1_match.group(10)[1:3]
            sec1.W1 = sec1_match.group(10)[3]
            sec1.W2 = sec1_match.group(10)[4]
        
        if sec1_match.group(11) :
            sec1.Nh = sec1_match.group(11)[1]
            sec1.CL = sec1_match.group(11)[2]
            sec1.CM = sec1_match.group(11)[3]
            sec1.CH = sec1_match.group(11)[4]
        
        if sec1_match.group(12) :  
            sec1.RRR = sec1_match.group(12)[1:3]
            sec1.tr = sec1_match.group(12)[3:5]
        
        return sec1, sec1_match.group(0)
    else :
        return None, ""




def isvalid_section2 (msg) : 
    # Vérifie la validité syntaxique de la section 2 du message
    # Renvoie True si la section 2 du message SYNOP est valide, False sinon

    content = msg
    #        1              2                  3             4             5             6             7             8910           11                   12             13                 14   1516         17 
    regEX = "(222[0-9/]{2} )(0[01/][0-9/]{3} )?(1[0-9/]{4} )?(2[0-9/]{4} )?(3[0-9/]{4} )?(4[0-9/]{4} )?(5[0-9/]{4} )?(((6[0-9/]{4})|(ICING [A-Z0-9]*)) )?(70[0-9/]{3} )?(8[01/][0-9/]{3} )?(ICE (([0-9/]{5} )|([A-Z0-9]* ))?)?"
    #222Dsvs (0ssTwTwTw) (1PwaPwaHwaHwa) (2PwPwHwHw) ((3dw1dw1dw2dw2) (4Pw1Pw1Hw1Hw1) (5Pw2Pw2Hw2Hw2)) {(6IsEsEsRs) or (ICING LangageClair)} (70HwaHwaHwa) (8swTbTbTb) (ICE + {ciSibiDizi ou LangageClair})		
    sec2_match = re.search(regEX, content)
    if sec2_match :
        return True
    else :
        return False


def decode_section2 (msg) : 
    # Décoder la section 2 du message SYNOP dans un objet Section2

    content = msg
    #        1              2                  3             4             5             6             7             8910           11                   12             13                 14   1516         17 
    regEX = "(222[0-9/]{2} )(0[01/][0-9/]{3} )?(1[0-9/]{4} )?(2[0-9/]{4} )?(3[0-9/]{4} )?(4[0-9/]{4} )?(5[0-9/]{4} )?(((6[0-9/]{4})|(ICING [A-Z0-9]*)) )?(70[0-9/]{3} )?(8[01/][0-9/]{3} )?(ICE (([0-9/]{5} )|([A-Z0-9]* ))?)?"
    sec2_match = re.search(regEX, content)
    
    if sec2_match :
        sec2 = Section2()
        sec2.Ds = sec2_match.group(1)[3]
        sec2.Vs = sec2_match.group(1)[4]
        if sec2_match.group(2) :
            if sec2_match.group(2)[1] == "0" :
                sec2.TwTwTw = str(int(sec2_match.group(2)[2:5]))
            elif sec2_match.group(2)[1] == "1" :
                sec2.TwTwTw = "-" + str(int(sec2_match.group(2)[2:5]))
            else :
                sec2.TwTwTw = sec2_match.group(2)[1:5]
        if sec2_match.group(3) :  
            sec2.PwaPwa = sec2_match.group(3)[1:3]
            sec2.HwaHwa = sec2_match.group(3)[3:5]
        if sec2_match.group(4) :  
            sec2.PwPw = sec2_match.group(4)[1:3]
            sec2.HwHw = sec2_match.group(4)[3:5]
        if sec2_match.group(5) :  
            sec2.dw1dw1dw2dw2 = sec2_match.group(5)[1:5]
        if sec2_match.group(6) :  
            sec2.Pw1Pw1Hw1Hw1 = sec2_match.group(6)[1:5]
        if sec2_match.group(7) :  
            sec2.Pw2Pw2Hw2Hw2 = sec2_match.group(7)[1:5]
        if sec2_match.group(10) :  
            sec2.IsEsEsRs = sec2_match.group(10)[1:5]
        if sec2_match.group(11) :  
            sec2.ICING = sec2_match.group(11)[6:]
        if sec2_match.group(12) :  
            sec2.HwaHwaHwa = sec2_match.group(12)[2:5]
        
        if sec2_match.group(13) :
            if sec2_match.group(13)[1] == "0" :
                sec2.TbTbTb = str(int(sec2_match.group(13)[2:5]))
            elif sec2_match.group(13)[1] == "1" :
                sec2.TbTbTb = "-" + str(int(sec2_match.group(13)[2:5]))
            else :
                sec2.TbTbTb = sec2_match.group(13)[1:5]
        if sec2_match.group(14) :  
            if sec2_match.group(16) :
                sec2.ciSibiDizi = sec2_match.group(16)[0:5]
            if sec2_match.group(17) :
                sec2.ICE = sec2_match.group(17)
        return sec2, sec2_match.group(0)
    else :
        return None, ""




def isvalid_section3 (msg) : 
    # Vérifie la validité syntaxique de la section 3 du message
    # Renvoie True si la section 3 du message SYNOP est valide, False sinon

    content = msg
    #            1             2                  3                  4             5             6           7                          8             9             10                11               13                             
    regEX = "333 (0[0-9/]{4} )?(1[01/][0-9/]{3} )?(2[01/][0-9/]{3} )?(3[0-9/]{4} )?(4[0-9/]{4} )?(5[0-9/]{4} ([012345/][0-9/]{4} )?)?(6[0-9/]{4} )?(7[0-9/]{4} )?(8[0-9/]{4} ){0,4}((9[0-9/]{4} )+)?(8000 (0[0-9/]{4} )?(1[0-9/]{4} )?(2[0-9/]{4} )?(3[0-9/]{4} )?(4[0-9/]{4} )?(5[0-9/]{4} )?(6[0-9/]{4} )?(7[0-9/]{4} )?(8[0-9/]{4} )?(9[0-9/]{4} )?)?"
    #(0....) (1snTxTxTx) (2snTnTnTn) (3Ejjj) (4E´sss) (5j1j2j3j4 (j5j6j7j8j9)) (6RRRtR) (7R24R24R24R24) (8NsChshs) (9SPSPspsp)* (80000 (0....) (1....) .....)
    sec3_match = re.search(regEX, content)
    if sec3_match :
        return True
    else :
        return False


def decode_section3 (msg) : 
    # Décoder la section 3 du message SYNOP dans un objet Section3

    content = msg
    #            1             2                  3                  4             5             6           7                          8             9             10                               
    regEX = "333 (0[0-9/]{4} )?(1[01/][0-9/]{3} )?(2[01/][0-9/]{3} )?(3[0-9/]{4} )?(4[0-9/]{4} )?(5[0-9/]{4} ([012345/][0-9/]{4} )?)?(6[0-9/]{4} )?(7[0-9/]{4} )?((8[0-9/]{4} ){0,4})((9[0-9/]{4} )+)?(8000 (0[0-9/]{4} )?(1[0-9/]{4} )?(2[0-9/]{4} )?(3[0-9/]{4} )?(4[0-9/]{4} )?(5[0-9/]{4} )?(6[0-9/]{4} )?(7[0-9/]{4} )?(8[0-9/]{4} )?(9[0-9/]{4} )?)?"
    sec3_match = re.search(regEX, content)
    if sec3_match :
        sec3 = Section3()
        sec3.sec333 = True
        if sec3_match.group(1) :
            sec3.regional_data = sec3_match.group(1)[1:5]
        if sec3_match.group(2) :
            if "/" in sec3_match.group(2)[1:5] :
                sec3.TxTxTx = sec3_match.group(2)[1:5]
            elif sec3_match.group(2)[1] == "0" :
                sec3.TxTxTx = str(int(sec3_match.group(2)[2:5])/10)
            elif sec3_match.group(2)[1] == "1" :
                sec3.TxTxTx = "-" + str(int(sec3_match.group(2)[2:5])/10)
            else :
                sec3.TxTxTx = sec3_match.group(2)[1:5]
        if sec3_match.group(3) :
            if "/" in sec3_match.group(3)[1:5] :
                sec3.TnTnTn = sec3_match.group(3)[1:5]
            elif sec3_match.group(3)[1] == "0" :
                sec3.TnTnTn = str(int(sec3_match.group(3)[2:5])/10)
            elif sec3_match.group(3)[1] == "1" :
                sec3.TnTnTn = "-" + str(int(sec3_match.group(3)[2:5])/10)
            else :
                sec3.TnTnTn = sec3_match.group(3)[1:5]
        if sec3_match.group(4) :
            sec3.Ejjj = sec3_match.group(4)[1:5]
        if sec3_match.group(5) :
            sec3.E_snow = sec3_match.group(5)[1:5]
        if sec3_match.group(6) :
            sec3.j1j2j3j4 = sec3_match.group(6)[1:5]
            if sec3_match.group(7) :
                sec3.j5j6j7j8j9 = sec3_match.group(7)[0:5]
        if sec3_match.group(8) :
            sec3.RRR = sec3_match.group(8)[1:4]
            sec3.tr = sec3_match.group(8)[4]
        if sec3_match.group(9) :
            sec3.R24R24R24R24 = sec3_match.group(9)[1:5]
        nb = 0
        if sec3_match.group(10) :
            sec3.NsChshs = []
            nschshs = re.finditer("(8[0-9/]{4})", sec3_match.group(10) )
            for inschshs in nschshs :
                nschshs_item = NSCHSHS_item() 
                nschshs_item.Ns = inschshs.group(1)[1]
                nschshs_item.C = inschshs.group(1)[2]
                nschshs_item.hshs = inschshs.group(1)[3:5]
                sec3.NsChshs.append(nschshs_item)
                nb += 1
        if sec3_match.group(12) :
            sec3.SPSPspsp = sec3_match.group(12)
        if sec3_match.group(14) :
            sec3.add8000 = sec3_match.group(14)[5:]
        
        return sec3, sec3_match.group(0)
    else :
        return None, ""




def isvalid_section4 (msg) : 
    # Vérifie la validité syntaxique de la section 4 du message
    # Renvoie True si la section 4 du message SYNOP est valide, False sinon

    content = msg
    # 444 N´C´H´H´Ct             
    regEX = "444 ([0-9/]{5} )?"
    sec4_match = re.search(regEX, content)
    if sec4_match :
        return True
    else :
        return False


def decode_section4 (msg) : 
    # Décoder la section 4 du message SYNOP dans un objet Section4
    content = msg
    #            1             
    regEX = "444 ([0-9/]{5} )?"
    sec4_match = re.search(regEX, content)
    if sec4_match :
        sec4 = Section4()
        if sec4_match.group(1) :
            sec4.N = sec4_match.group(1)[0]
            sec4.C = sec4_match.group(1)[1]
            sec4.HH = sec4_match.group(1)[2:4]
            sec4.Ct = sec4_match.group(1)[4]

        return sec4, sec4_match.group(0)
    else :
        return None, ""




def isvalid_section5 (msg) :
    # Vérifie la validité syntaxique de la section 5 du message
    # Renvoie True si la section 5 du message SYNOP est valide, False sinon 

    content = msg          
    regEX = "555 (([0-9/]{5} )+)"
    # 555  Groupes à élaborer à l’échelon national
    sec5_match = re.search(regEX, content)
    if sec5_match :
        return True
    else :
        return False


def decode_section5 (msg) : 
    # Décoder la section 5 du message SYNOP dans un objet Section5
    content = msg         
    regEX = "555 (([0-9/]{5} )+)"
    sec5_match = re.search(regEX, content)
    if sec5_match :
        sec5 = Section5()
        sec5.national_section = sec5_match.group(1)
        return sec5, sec5_match.group(0)
    else :
        return None, ""



def get_date_from_str (dd,hh,mm) :
    # Renvoie la date selon le jour du mois, l'heure et les minutes YYGGgg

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


def divide_synop_to_sections (msg) :
    # Diviser le message en sections (section2, section3, section4, section5)

    msg = msg.replace("=", "")
    if msg and msg[0] != " " :
        tmp_msg = " " +  msg
    else :
        tmp_msg = msg
    tmp = tmp_msg.split(" 555 ")
    if len(tmp) > 1 :
        section5 = "555 " + tmp[1]
        tmp_msg = tmp[0] + " "
    else :
        section5 = ""
    
    tmp = tmp_msg.split(" 444 ")
    if len(tmp) > 1 :
        section4 = "444 " + tmp[1]
        tmp_msg = tmp[0] + " "
    else :
        section4 = ""

    tmp = tmp_msg.split(" 333 ")
    if len(tmp) > 1 :
        section3 = "333 " + tmp[1]
        tmp_msg = tmp[0] + " "
    else :
        section3 = ""

    tmp = tmp_msg.split(" 222")
    if len(tmp) > 1 :
        section2 = "222" + tmp[1]
        tmp_msg = tmp[0] + " "
    else :
        section2 = ""
    
    return section2, section3, section4, section5



def create_dict_synop (synop) :
    # Créer un dictionnaire représentant le message décodé à partir d'un object Synop

    if isinstance(synop, Synop) : 
        synop_dict = {
            "message" : synop.message ,
            "section0" : {
                "MiMiMjMj" : synop.section0.MiMiMjMj ,
                "DDDDD" : synop.section0.DDDDD,
                "A1bwnbnbnb" : synop.section0.A1bwnbnbnb,
                "year" : synop.section0.year,
                "month" : synop.section0.month,
                "YY" : synop.section0.YY,
                "GG" : synop.section0.GG,
                "iw" : synop.section0.iw,
                "II" : synop.section0.II,
                "iii" : synop.section0.iii,
                "LaLaLa" : synop.section0.LaLaLa,
                "Qc" : synop.section0.Qc,
                "LoLoLoLo" : synop.section0.LoLoLoLo,
                "MMMULaULo" : synop.section0.MMMULaULo,
                "h0h0h0h0im" : synop.section0.h0h0h0h0im,
            },
            "nil" : synop.nil ,
            "section1" : {
                "ir" : synop.section1.ir ,
                "ix" : synop.section1.ix ,
                "h" : synop.section1.h ,
                "VV": synop.section1.VV ,
                "N" : synop.section1.N ,
                "dd" : synop.section1.dd ,
                "ff" : synop.section1.ff ,
                "fff00" : synop.section1.fff00 ,
                "TTT_temperature" : synop.section1.TTT_temperature ,
                "TTT_dewpoint": synop.section1.TTT_dewpoint ,
                "TTT_humidity": synop.section1.TTT_humidity ,
                "P0P0P0P0" : synop.section1.P0P0P0P0 ,
                "PPPP" : synop.section1.PPPP ,
                "a5" : synop.section1.a5 ,
                "ppp5" : synop.section1.ppp5 ,
                "RRR" : synop.section1.RRR ,
                "tr" : synop.section1.tr ,
                "ww" : synop.section1.ww ,
                "W1" : synop.section1.W1 ,
                "W2" : synop.section1.W2 ,
                "Nh" : synop.section1.Nh ,
                "CL" : synop.section1.CL ,
                "CM" : synop.section1.CM ,
                "CH" : synop.section1.CH ,
                "GG" : synop.section1.GG ,
                "gg" : synop.section1.gg ,
            },
            "section2" :{
                "Ds" : synop.section2.Ds ,
                "Vs" : synop.section2.Vs ,
                "TwTwTw" : synop.section2.TwTwTw ,
                "PwaPwa" : synop.section2.PwaPwa ,
                "HwaHwa" : synop.section2.HwaHwa ,
                "PwPw" : synop.section2.PwPw ,
                "HwHw" : synop.section2.HwHw ,
                "dw1dw1dw2dw2" : synop.section2.dw1dw1dw2dw2 ,
                "Pw1Pw1Hw1Hw1" : synop.section2.Pw1Pw1Hw1Hw1 ,
                "Pw2Pw2Hw2Hw2" : synop.section2.Pw2Pw2Hw2Hw2 ,
                "IsEsEsRs" : synop.section2.IsEsEsRs ,
                "ICING" : synop.section2.ICING ,
                "HwaHwaHwa" : synop.section2.HwaHwaHwa ,
                "TbTbTb" : synop.section2.TbTbTb ,
                "ICE" : synop.section2.ICE ,
                "ciSibiDizi" : synop.section2.ciSibiDizi ,
            },
            "section3" : {
                "regional_data" : synop.section3.regional_data ,
                "TxTxTx" : synop.section3.TxTxTx ,
                "TnTnTn" : synop.section3.TnTnTn ,
                "Ejjj" : synop.section3.Ejjj ,
                "E_snow": synop.section3.E_snow ,
                "sss_snow": synop.section3.sss_snow ,
                "j1j2j3j4" : synop.section3.j1j2j3j4 ,
                "j5j6j7j8j9" : synop.section3.j5j6j7j8j9 ,
                "RRR" : synop.section3.RRR ,
                "tr" : synop.section3.tr ,
                "R24R24R24R24" : synop.section3.R24R24R24R24 ,
                "NsChshs" : from_NsChshs_to_json(synop.section3.NsChshs),
                "SPSPspsp" : synop.section3.SPSPspsp ,
                "add8000" : synop.section3.add8000 ,
            },
            "section4" : {
                "N" : synop.section4.N ,
                "C" : synop.section4.C ,
                "HH" : synop.section4.HH ,
                "Ct" : synop.section4.Ct ,
            },
            "section5" : {
                "national_section" : synop.section5.national_section ,
            }
        }
        return synop_dict
    else :
        return None


def from_NsChshs_to_json(NsChshs) :
    # Créer un tableau de dictionnaire représentant la partie des nuages NsChshs décodée à partir d'un object NsChshs

    if (NsChshs) :
        list_NsChshs = []
        for i in NsChshs :
            item = {
                "Ns" : i.Ns ,
                "C" : i.C ,
                "hshs" : i.hshs,
            }
            list_NsChshs.append(item)
        return list_NsChshs
    else :
        return False


def decode_synop (msg) :
    # Renvoie une liste de messages SYNOP contenus dans un bulletin décodés
    
    content = " ".join(msg.split())
    content = str.replace(content, "=", " =")
    regEx = "(AAXX|BBXX|OOXX)([^=])+ ="
    msg_match = re.finditer(regEx, content)
    list_msgs = []
    for synop in msg_match :
        sec0 = None
        sec1 = None
        sec2 = None
        sec3 = None
        sec4 = None
        sec5 = None
        nil = False
        if isvalid_section0_synop(synop.group(0)) :
            sec0, group0 = decode_section0_synop(synop.group(0))
            sss = str.replace(synop.group(0), group0 ,"")
        elif isvalid_section0_ship(synop.group(0)) :
            sec0, group0 = decode_section0_ship(synop.group(0))
            sss = str.replace(synop.group(0), group0 ,"")
        elif isvalid_section0_synopmobil(synop.group(0)) :
            sec0, group0 = decode_section0_synopmobil(synop.group(0))
            sss = str.replace(synop.group(0), group0 ,"")
        else :
            list_msgs.append([str.replace(synop.group(0)," =", "="),None])
            continue
        
        if (isvalid_section1(sss)) :
            sec1, group1 = decode_section1(sss)
            sss = str.replace(sss, group1 ,"")
        elif is_NIL(sss) :
            sss = str.replace(sss, "NIL " ,"")
            nil = True
        else :
            list_msgs.append([str.replace(synop.group(0)," =", "="),None])
            continue

        sec2_content, sec3_content, sec4_content, sec5_content = divide_synop_to_sections(sss)
 

        if (isvalid_section2(sec2_content)) and not nil :
            sec2, group2 = decode_section2(sec2_content)
            sss = str.replace(sss, group2 ,"")
        if (isvalid_section3(sec3_content)) and not nil :
            sec3, group3 = decode_section3(sec3_content)
            sss = str.replace(sss, group3 ,"")
        if (isvalid_section4(sec4_content)) and not nil :
            sec4, group4 = decode_section4(sec4_content)
            sss = str.replace(sss, group4 ,"")
        if (isvalid_section5(sec5_content)) and not nil :
            sec5, group5 = decode_section4(sec5_content)
            sss = str.replace(sss, group5 ,"")
        if sss == "=" :
            msg = Synop()
            msg.message = str.replace(synop.group(0)," =", "=")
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
            list_msgs.append([str.replace(synop.group(0)," =", "="),msg])
        else :
            list_msgs.append([str.replace(synop.group(0)," =", "="),None])
    return list_msgs


def get_decoded_synop_bulletin_json(all_msgs_str) :
    # Lancement du décodage d'un bulletin SYNOP

    messages = decode_synop(all_msgs_str)
    list_json = []
    for msg in messages :
        if msg[1] :
            list_json.append(create_dict_synop(msg[1]))

    return list_json
