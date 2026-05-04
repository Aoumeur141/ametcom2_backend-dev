class Synop :
    message = False
    section0 = False
    section1 = False
    section2 = False
    section3 = False
    section4 = False
    section5 = False
    nil = False

class Entete :
    T1T2 = False
    A1A2 = False
    ii = False
    CCCC = False
    YY = False
    GG = False
    gg = False
    BBB = False

class Section0 :
    MiMiMjMj = False
    DDDDD = False
    A1bwnbnbnb = False
    year = False
    month = False
    YY = False
    GG = False
    iw = False
    II = False
    iii = False
    LaLaLa = False
    Qc = False
    LoLoLoLo = False
    MMMULaULo = False
    h0h0h0h0im = False

class Section1 :
    ir = False
    ix = False
    h = False
    VV = False
    N = False
    dd = False
    ff = False
    fff00 = False
    TTT_temperature = False
    TTT_dewpoint = False
    TTT_humidity = False
    P0P0P0P0 = False
    PPPP = False
    a5 = False
    ppp5 = False
    RRR = False
    tr = False
    ww = False
    W1 = False
    W2 = False
    Nh = False
    CL = False
    CM = False
    CH = False
    GG = False
    gg = False

class Section2 :
    Ds = False
    Vs = False
    TwTwTw = False
    PwaPwa = False
    HwaHwa = False
    PwPw = False
    HwHw = False
    dw1dw1dw2dw2 = False
    Pw1Pw1Hw1Hw1 = False
    Pw2Pw2Hw2Hw2 = False
    IsEsEsRs = False
    ICING = False
    HwaHwaHwa = False
    TbTbTb = False
    ICE = False
    ciSibiDizi = False

class Section3 :
    sec333 = False
    regional_data = False
    TxTxTx = False
    TnTnTn = False
    Ejjj = False
    E_snow = False
    sss_snow = False
    j1j2j3j4 = False
    j5j6j7j8j9 = False
    RRR = False
    tr = False
    R24R24R24R24 = False
    NsChshs = []
    SPSPspsp = False
    add8000 = False

class Section4 :
    N = False
    C = False
    HH = False
    Ct = False

class Section5 :
    national_section = False

class NSCHSHS_item :
    Ns = False
    C = False
    hshs = False

#CLOUD TYPE Code table (020012) 
CL_dict = {
    "0" : 30 ,
    "1" : 31 ,
    "2" : 32 ,
    "3" : 33 ,
    "4" : 34 ,
    "5" : 35 ,
    "6" : 36 ,
    "7" : 37 ,
    "8" : 38 ,
    "9" : 39 ,
    "/" : 62 ,
}

CM_dict = {
    "0" : 20 ,
    "1" : 21 ,
    "2" : 22 ,
    "3" : 23 ,
    "4" : 24 ,
    "5" : 25 ,
    "6" : 26 ,
    "7" : 27 ,
    "8" : 28 ,
    "9" : 29 ,
    "/" : 61 ,
}

CH_dict = {
    "0" : 10 ,
    "1" : 11 ,
    "2" : 12 ,
    "3" : 13 ,
    "4" : 14 ,
    "5" : 15 ,
    "6" : 16 ,
    "7" : 17 ,
    "8" : 18 ,
    "9" : 19 ,
    "/" : 60 ,
}

hshs_correspondance_dict = {
    "90": { "min" : 0 , "max" : 1}, 
    "91": { "min" : 2 , "max" : 3}, 
    "92": { "min" : 4 , "max" : 6}, 
    "93": { "min" : 7 , "max" : 10}, 
    "94": { "min" : 11 , "max" : 20}, 
    "95": { "min" : 21 , "max" : 33}, 
    "96": { "min" : 34 , "max" : 50}, 
    "97": { "min" : 56 , "max" : 56}, 
    "98": { "min" : 57, "max" : 58}, 
    "99": { "min" : 59 , "max" : 89}, 
}