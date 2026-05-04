import re, datetime

def decodeCompilation(message) :
    # decoder un message SIGMET pour créer une compilation IWXXM
    msg = " ".join(message.split())
    return decode(msg)

def check_header (content, sigmet_json) :
    # Vérifier la validité de l'entête du message SIGMET et le décoder dans un dictionnaire
    # Renvoie Vrai si c'est valide, Faux sinon
    result_header = re.match(".*((WS|WC|WV)([A-Z]{2})([0-9]{2}) ([A-Z]{4}) ([0-3][0-9][0-2][0-9][0-5][0-9]))",content)
    if result_header:
        today = datetime.datetime.now(datetime.timezone.utc)
        sigmet_json["HEADER"] = {
        "T1T2" : result_header.group(2),
        "A1A2" : result_header.group(3),
        "NUMBER" : result_header.group(4),
        "CCCC" : result_header.group(5),
        "DATE" : {
            "YEAR" : today.strftime("%Y"),
            "MOUNTH" : today.strftime("%m"),
            "DAY" : result_header.group(6)[:2],
            "TIME" : {
                "HH" : result_header.group(6)[2:4] ,
                "MM" : result_header.group(6)[4:] ,
                }
            },
        }
        return True
    else :
        return False

def check_first_line (content, sigmet_json) :
    # Vérifier la validité de la première ligne du message SIGMET et la décoder dans un dictionnaire
    # Renvoie Vrai si c'est valide, Faux sinon
    result_first_line = re.match(".*(([A-Z]{4}) (SIGMET) ([1-9][0-9]|[A-Z1-9]|[A-Z0-9]{2,3}) VALID ([0-3][0-9][0-2][0-9][0-5][0-9])/([0-3][0-9][0-2][0-9][0-5][0-9]) ([A-Z]{4})-)" , content)
    if (result_first_line): 
        today = datetime.datetime.now(datetime.timezone.utc)
        sigmet_json["FIRST LINE"]= {
        "CCCC_ATS" : result_first_line.group(2),
        "TYPE" : sigmet_json["HEADER"]["T1T2"] + " " + result_first_line.group(3),
        "ORDER_NUMBER" : result_first_line.group(4) ,
        "VALIDITY" : {
            "FROM" : {
                "YEAR" : today.strftime("%Y"),
                "MOUNTH" : today.strftime("%m"),
                "DAY" : result_first_line.group(5)[:2],
                "TIME" : {
                    "HH" : result_first_line.group(5)[2:4] ,
                    "MM" : result_first_line.group(5)[4:] ,
                }
            },
            "TO" : {
                "YEAR" : today.strftime("%Y"),
                "MOUNTH" : today.strftime("%m"),
                "DAY" : result_first_line.group(6)[:2],
                "TIME" : {
                    "HH" : result_first_line.group(6)[2:4] ,
                    "MM" : result_first_line.group(6)[4:] ,
                }
            },
        } ,
        "CCCC_CVM" : result_first_line.group(7),
        }
        return True
    else :
        return False


def check_second_line_WS (content, sigmet_json) :
    # Vérifier la validité de la deuxième ligne du message SIGMET WS et la décoder dans un dictionnaire
    # Renvoie Vrai si c'est valide, Faux sinon


    #Regular expressions
    cccc = "([A-Z]{4})"
    fir_name = "([A-Z\s\-]*) (FIR/UIR|FIR|CTA)"

    phenomenas = sigmet_phenomenas()
    phen = "(" + phenomenas + ")"

    indicator_type = "(OBS|FCST)"
    indicator_time = "((AT )?[0-2][0-9][0-5][0-9](Z)? )?"
    location_wi_polygone = "(WI ((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))"
    location_line = "((N|NE|E|SE|S|SW|W|NW) OF LINE (((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+(N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))"
    location_ver_and_hor_line = "((N|S) OF (N|S)[0-9]{2}([0-9]{2})? AND (E|W) OF (W|E)[0-9]{3}([0-9]{2})?)"
    location_ver_or_hor_line = "(((N|S) OF (N|S)[0-9]{2}([0-9]{2})?)|((E|W) OF (W|E)[0-9]{3}([0-9]{2})?))"
    location_point_circle = "((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?)"

    flight_level = "((SFC/FL[0-9]{3})|(SFC/[0-9]{1,4}M)|(SFC/[0-9]{1,4}FT)|(FL[0-9]{3}/[0-9]{3})|((TOP )?FL[0-9]{3})|(ABV FL[0-9]{3})|(TOP ABV FL[0-9]{3}))"

    directions = " N| NNE| NE| ENE| E| ESE| SE| SSE| S| SSW| SW| WSW| W| WNW| NW| NNW"
    movement = "((STNR)|(MOV(" + directions + ")?( [0-9]{2}K(MH|T))?))"

    intencity_chang = "(INTSF|WKN|NC)"
                                   
    result_second_line = re.match(".*(" + cccc + " " + fir_name + " "+                   #CCCC FIR/CTA NAME
                                    phen + " "+                                          #PHENOMENA
                                    indicator_type + " "+ indicator_time +""+            #OBS/FCST INDICATOR & time
                                    "("+                                                 #LOCATION
                                    location_wi_polygone +                               ###WI POLYGONE
                                    "|"+
                                    location_line +                                      ###LINE
                                    "|"+
                                    location_ver_and_hor_line +                          ###VERTICAL_AND_HORIZONTAL_LINE
                                    "|"+
                                    location_ver_or_hor_line +                           ###VERTICAL_OR_HORIZONTAL_LINE
                                    "|"+
                                    location_point_circle +                              ###POINTCircle
                                    ") "+
                                    "(" + flight_level + " )?" +                         #FLIGHT LEVEL
                                    movement + " " +                                     #MOVEMENT
                                    intencity_chang +                                    #INTENCITY CHANGES
                                    "( FCST " + indicator_time + ""+                     #INTENDED LOCATION
                                    "("+
                                    location_wi_polygone +                               ###WI POLYGONE
                                    "|"+
                                    location_line +                                      ###LINE
                                    "|"+
                                    location_ver_and_hor_line +                          ###VERTICAL_AND_HORIZONTAL_LINE
                                    "|"+
                                    location_ver_or_hor_line +                           ###VERTICAL_OR_HORIZONTAL_LINE
                                    "|"+
                                    location_point_circle +                              ###POINTCircle
                                    ")" + 
                                    "( AND)?)*"+
                                    "=)"                                                 #END OF SIGMET message
                                    ,content)
    if (result_second_line) : 
        scd_part = result_second_line.group(1)
        #CCCC FIR
        cccc_match = re.match("(" + cccc + ")",scd_part)           
        scd_part = scd_part.replace(cccc_match.group(1) + " ","")
        #FIR/CTA NAME
        fir_name_match = re.match("(" + fir_name + ")" ,scd_part)     
        scd_part = scd_part.replace(fir_name_match.group(1) + " ","")
        #PHENOMENA
        phen_match = re.match(phen ,scd_part)                          
        scd_part = scd_part.replace(phen_match.group(1) + " ","")
        #OBS/FCST INDICATOR
        indicator_match = re.match(indicator_type ,scd_part)                        
        scd_part = scd_part.replace(indicator_match.group(1) + " ","",1)
        at = re.match("(" + indicator_time + ")",scd_part)     #TIME
        scd_part = scd_part.replace(at.group(1),"")
        #LOCATION
        location_match = re.match("("+
                        location_wi_polygone +                               ###WI POLYGONE
                        "|"+
                        location_line +                                      ###LINE
                        "|"+
                        location_ver_and_hor_line +                          ###VERTICAL_AND_HORIZONTAL_LINE
                        "|"+
                        location_ver_or_hor_line +                           ###VERTICAL_OR_HORIZONTAL_LINE
                        "|"+
                        location_point_circle +                              ###POINTCircle
                        ")"
                        ,scd_part)                                                          
        scd_part = scd_part.replace(location_match.group(1) + " ","")
        #FLIGHT LEVEL
        if phen_match.group(1) != "HVY DS" and phen_match.group(1) != "HVY SS" :
            flight_level_match = re.match(flight_level ,scd_part)    
            scd_part = scd_part.replace(flight_level_match.group(1) + " ","")
            fl = flight_level_match.group(1)
        else :
            fl = ""
            if re.match(flight_level ,scd_part) :
                return False
        #MOVEMENT
        movement_match = re.match(movement + " " ,scd_part) 
        scd_part = scd_part.replace(movement_match.group(1) + " " ,"")
        #INTENCITY CHANGES
        chang_match = re.match(intencity_chang,scd_part)                                       
        scd_part = scd_part.replace(chang_match.group(1),"")
        #INTENDED LOCATION
        intended_loc_match = re.match("(( FCST " + indicator_time + ""+              #INTENDED LOCATION
                                "("+
                                location_wi_polygone +                               ###WI POLYGONE
                                "|"+
                                location_line +                                      ###LINE
                                "|"+
                                location_ver_and_hor_line +                          ###VERTICAL_AND_HORIZONTAL_LINE
                                "|"+
                                location_ver_or_hor_line +                           ###VERTICAL_OR_HORIZONTAL_LINE
                                "|"+
                                location_point_circle +                              ###POINTCircle
                                ")" + 
                                "( AND)?)*)"
                                ,scd_part)


        sigmet_json["SECOND LINE"] = {
            "CCCC" : cccc_match.group(1),
            "FIR/CTA NAME" : fir_name_match.group(2) ,
            "FIR/CTA TYPE" : fir_name_match.group(3),
            "PHENOMENA" : phen_match.group(1),
            "OBS/FCST INDICATOR" : indicator_match.group(1) ,
            "AT" : at.group(1) ,
            "LOCATION" : location_match.group(1),
            "FLIGHT LEVEL" : fl,
            "MOVEMENT" : movement_match.group(1),
            "INTENCITY CHANGES" : chang_match.group(1),
            "INTENDED LOCATION" : intended_loc_match.group(1),
        }
        return True
    else : 
        return False


def check_second_line_CNL_WS (content, sigmet_json) :
    # Vérifier la validité de la deuxième ligne du message SIGMET CNL WS et la décoder dans un dictionnaire
    # Renvoie Vrai si c'est valide, Faux sinon
    #Regular expressions
    cccc = "([A-Z]{4})"
    fir_name = "([A-Z\s]*) (FIR/UIR|FIR|CTA)"
    code = "([A-Z1-9]|[A-Z0-9]{2,3})"
    time_date = "([0-3][0-9][0-2][0-9][0-5][0-9])"
    result_second_line = re.match( ".*(" + cccc + " " + fir_name + " "+                   #CCCC FIR/CTA NAME
                                    "CNL SIGMET " + code + " " + time_date + "/" + time_date + 
                                    "=)"
                                    ,content)
    
    if (result_second_line) : 
        today = datetime.datetime.now(datetime.timezone.utc)
        sigmet_json["FIRST LINE"]["TYPE"] = "WS CNL SIGMET"
        sigmet_json["SECOND LINE"] = {
            "CCCC" : result_second_line.group(2),
            "FIR/CTA NAME" : result_second_line.group(3) ,
            "FIR/CTA TYPE" : result_second_line.group(4),
            "SIGMET ORDER_NUMBER" : result_second_line.group(5),
            "VALIDITY" : {
                "FROM" : {
                    "YEAR" : today.strftime("%Y"),
                    "MOUNTH" : today.strftime("%m"),
                    "DAY" : result_second_line.group(6)[:2],
                    "TIME" : {
                        "HH" : result_second_line.group(6)[2:4] ,
                        "MM" : result_second_line.group(6)[4:] ,
                    }
                },
                "TO" : {
                    "YEAR" : today.strftime("%Y"),
                    "MOUNTH" : today.strftime("%m"),
                    "DAY" : result_second_line.group(7)[:2],
                    "TIME" : {
                        "HH" : result_second_line.group(7)[2:4] ,
                        "MM" : result_second_line.group(7)[4:] ,
                    }
                },
            } ,
        }
        return True
    else :
        return False


def check_second_line_WV (content, sigmet_json) :
    # Vérifier la validité de la deuxième ligne du message SIGMET WV et la décoder dans un dictionnaire
    # Renvoie Vrai si c'est valide, Faux sinon
    #Regular expressions
    cccc = "([A-Z]{4})"
    fir_name = "([A-Z\s]*) (FIR/UIR|FIR|CTA)"

    indicator_type = "(OBS|FCST)"
    indicator_time = "((AT )?[0-2][0-9][0-5][0-9](Z)? )?"

    location_wi_polygone = "((WI )?((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))"
    location_line = "((N|NE|E|SE|S|SW|W|NW) OF LINE (((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+(N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))"
    location_ver_and_hor_line = "((N|S) OF (N|S)[0-9]{2}([0-9]{2})? AND (E|W) OF (W|E)[0-9]{3}([0-9]{2})?)"
    location_ver_or_hor_line = "(((N|S) OF (N|S)[0-9]{2}([0-9]{2})?)|((E|W) OF (W|E)[0-9]{3}([0-9]{2})?))"
    location_point_circle = "((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?)"
    location_entire = "(ENTIRE (FIR|CTA))"

    flight_level = "((SFC/FL[0-9]{3})|(SFC/[0-9]{1,4}M)|(SFC/[0-9]{1,4}FT)|(FL[0-9]{3}/[0-9]{3})|((TOP )?FL[0-9]{3})|(ABV FL[0-9]{3})|(TOP ABV FL[0-9]{3}))"

    #directions = " N| NNE| NE| ENE| E| ESE| SE| SSE| S| SSW| SW| WSW| W| WNW| NW| NNW"
    directions = " NNE| ENE| ESE| SSE| SSW| WNW| WSW| NNW| NE| SW| SE| NW| N| E| S| W|"
    movement = "((STNR)|(MOV(" + directions + ")?( [0-9]{2}K(MH|T))?))"

    intencity_chang = "( INTSF| WKN| NC)?"

    loc_fcst_va = "(VA CLD APRX ([0-9]{2}(K|N)M )?((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))"
    wv_regex = ".*(" + cccc + " " + fir_name + " "+ \
                                    "((VA ERUPTION (MT [A-Z\s]+ )?(PSN (N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? )?VA CLD)|(VA CLD)|(RDOACT CLD))"+ " "+ \
                                    indicator_type + " "+ indicator_time + \
                                    "("+ \
                                    location_wi_polygone + \
                                    "|"+ \
                                    location_line + \
                                    "|"+ \
                                    location_ver_and_hor_line + \
                                    "|"+ \
                                    location_ver_or_hor_line + \
                                    "|"+ \
                                    location_point_circle + \
                                    "|"+ \
                                    location_entire + \
                                    ") "+ \
                                    flight_level + \
                                    "( [0-9]+(K|N)M WID LINE BTN ((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? (- )?)+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))?" + \
                                    "( " + movement + ")?" + \
                                    intencity_chang + \
                                    "( FCST " + indicator_time + \
                                    "(" + \
                                    location_entire + \
                                    "|" + \
                                    loc_fcst_va + \
                                    ")" + \
                                    "( AND)?)*" +  \
                                    "=)"
    #wv_regex = ".*(([A-Z]{4}) ([A-Z\s]*) (FIR/UIR|FIR|CTA) ((VA ERUPTION (MT [A-Z\s]+ )?(PSN (N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? )?VA CLD)|(VA CLD)|(RDOACT CLD)) (OBS|FCST) ((AT )?[0-2][0-9][0-5][0-9](Z)? )?(((WI )?((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))|((N|NE|E|SE|S|SW|W|NW) OF LINE (((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+(N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))|((N|S) OF (N|S)[0-9]{2}([0-9]{2})? AND (E|W) OF (W|E)[0-9]{3}([0-9]{2})?)|(((N|S) OF (N|S)[0-9]{2}([0-9]{2})?)|((E|W) OF (W|E)[0-9]{3}([0-9]{2})?))|((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?)|(ENTIRE (FIR|CTA))) ((SFC/FL[0-9]{3})|(SFC/[0-9]{1,4}M)|(SFC/[0-9]{1,4}FT)|(FL[0-9]{3}/[0-9]{3})|((TOP )?FL[0-9]{3})|(ABV FL[0-9]{3})|(TOP ABV FL[0-9]{3}))( [0-9]+(K|N)M WID LINE BTN ((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? (- )?)+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))?( ((STNR)|(MOV( NNE| ENE| ESE| SSE| SSW| WNW| WSW| NNW| NE| SW| SE| NW| N| E| S| W|)?( [0-9]{2}K(MH|T))?)))?( INTSF| WKN| NC)?( FCST ((AT )?[0-2][0-9][0-5][0-9](Z)? )?((VA CLD APRX ([0-9]{2}(K|N)M )?((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))|(ENTIRE (FIR|CTA)))( AND)?)*)="                                
    result_second_line = re.match(wv_regex, content)
    if (result_second_line) :
        scd_part = result_second_line.group(1)
        #CCCC FIR
        cccc_match = re.match("(" + cccc + ")",scd_part)           
        scd_part = scd_part.replace(cccc_match.group(1) + " ","")
        #FIR/CTA NAME
        fir_name_match = re.match("(" + fir_name + ")" ,scd_part)     
        scd_part = scd_part.replace(fir_name_match.group(1) + " ","")
        #VOLCANO NAME
        va_eruption_match = re.match("((VA ERUPTION (MT [A-Z\s]+ )?(PSN (N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? )?VA CLD)|(VA CLD)|(RDOACT CLD))",scd_part) 
        scd_part = scd_part.replace(va_eruption_match.group(1) + " ","")
        #OBS/FCST INDICATOR
        indicator_match = re.match(indicator_type ,scd_part)                        
        scd_part = scd_part.replace(indicator_match.group(1) + " ","",1)
        at = re.match("(" + indicator_time + ")",scd_part)     #TIME
        scd_part = scd_part.replace(at.group(1),"")
        #LOCATION
        location_match = re.match("("+                                                                                                                                         #LOCATION     
                        location_wi_polygone +                               ###WI POLYGONE
                        "|"+
                        location_line +                                      ###LINE
                        "|"+
                        location_ver_and_hor_line +                          ###VERTICAL_AND_HORIZONTAL_LINE
                        "|"+
                        location_ver_or_hor_line +                           ###VERTICAL_OR_HORIZONTAL_LINE
                        "|"+
                        location_point_circle +                              ###POINTCircle
                        "|"+
                        location_entire +                                    ###ENTIRE FIR/CTA
                        ")",scd_part )
        scd_part = scd_part.replace(location_match.group(1) + " ","")
        #FLIGHT LEVEL
        flight_level_match = re.match(  "("+ 
                                        flight_level + 
                                        "( [0-9]+(K|N)M WID LINE BTN ((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))?"+
                                        ")",
                                        scd_part) 
        scd_part = scd_part.replace(flight_level_match.group(1),"")
        #MOVEMENT
        movement_match = re.match("( " + movement + ")?",scd_part) #MOVEMENT
        if (movement_match.group(1)) : 
            scd_part = scd_part.replace(movement_match.group(1),"")
        #INTENCITY CHANGES
        chang_match = re.match(intencity_chang,scd_part)                                         
        if (chang_match.group(1)) :
            scd_part = scd_part.replace(chang_match.group(1),"") 
        #INTENDED LOCATION
        intended_loc_match = re.match("(( FCST " + indicator_time +                                                                                                        #INTENDED LOCATION         
                                        "(" +
                                        location_entire +
                                        "|" +
                                        loc_fcst_va +
                                        ")" +
                                        "( AND)?)*)"
                                        ,scd_part)
        
        #Write json structure
        sigmet_json["SECOND LINE"] = {
            "CCCC" : cccc_match.group(1),
            "FIR/CTA NAME" : fir_name_match.group(2),
            "FIR/CTA TYPE" : fir_name_match.group(3),
            "PHENOMENA" : "VA ERUPTION",
            "VOLCANO NAME" : va_eruption_match.group(2),
            "VOLCANO LOCATION" : va_eruption_match.group(3),
            "OBS/FCST INDICATOR" : indicator_match.group(1) ,
            "AT" : at.group(1),
            "LOCATION" : location_match.group(1),
            "FLIGHT LEVEL" : flight_level_match.group(1),
            "MOVEMENT" : movement_match.group(1),
            "INTENCITY CHANGES" : chang_match.group(1),
            "INTENDED LOCATION" : intended_loc_match.group(1),
        }
        return True
    else :
        return False


def check_second_line_CNL_WV (content, sigmet_json) :
    # Vérifier la validité de la deuxième ligne du message SIGMET CNL WV et la décoder dans un dictionnaire
    # Renvoie Vrai si c'est valide, Faux sinon


    #Regular expressions
    cccc = "([A-Z]{4})"
    fir_name = "([A-Z\s]*) (FIR/UIR|FIR|CTA)"
    code = "([A-Z1-9]|[A-Z0-9]{2,3})"
    time_date = "([0-3][0-9][0-2][0-9][0-5][0-9])"

    result_second_line = re.match( ".*(" + cccc + " " + fir_name + " "+ 
                                    "CNL SIGMET " + code + " " + time_date + "/" + time_date + 
                                    "( VA MOV TO [A-Z]{4} (FIR/UIR|FIR|CTA))?" +
                                    "=)"
                                    ,content)

    if (result_second_line) :
        today = datetime.datetime.now(datetime.timezone.utc)
        sigmet_json["FIRST LINE"]["TYPE"] = "WV CNL SIGMET"
        sigmet_json["SECOND LINE"] = {
            "CCCC" : result_second_line.group(2),
            "FIR/CTA NAME" : result_second_line.group(3) ,
            "FIR/CTA TYPE" : result_second_line.group(4),
            "SIGMET ORDER_NUMBER" : result_second_line.group(5),
            "VALIDITY" : {
                "FROM" : {
                    "YEAR" : today.strftime("%Y"),
                    "MOUNTH" : today.strftime("%m"),
                    "DAY" : result_second_line.group(6)[:2],
                    "TIME" : {
                        "HH" : result_second_line.group(6)[2:4] ,
                        "MM" : result_second_line.group(6)[4:] ,
                    }
                },
                "TO" : {
                    "YEAR" : today.strftime("%Y"),
                    "MOUNTH" : today.strftime("%m"),
                    "DAY" : result_second_line.group(7)[:2],
                    "TIME" : {
                        "HH" : result_second_line.group(7)[2:4] ,
                        "MM" : result_second_line.group(7)[4:] ,
                    }
                },
            } ,
            "MOVEMENT" : result_second_line.group(8)
        }
        return True
    else :
        return False


def check_second_line_WC (content, sigmet_json) :
    # Vérifier la validité de la deuxième ligne du message SIGMET WC et la décoder dans un dictionnaire
    # Renvoie Vrai si c'est valide, Faux sinon


    #Regular expressions
    cccc = "([A-Z]{4})"
    fir_name = "([A-Z\s]*) (FIR/UIR|FIR|CTA)"

    indicator_type = "(OBS|FCST)"
    indicator_time = "((AT )?[0-2][0-9][0-5][0-9](Z)? )?"

    flight_level = "((SFC/FL[0-9]{3})|(SFC/[0-9]{1,4}M)|(SFC/[0-9]{1,4}FT)|(FL[0-9]{3}/[0-9]{3})|((TOP )?FL[0-9]{3})|(ABV FL[0-9]{3})|(TOP ABV FL[0-9]{3}))"

    directions = " N| NNE| NE| ENE| E| ESE| SE| SSE| S| SSW| SW| WSW| W| WNW| NW| NNW"
    movement = "((STNR)|(MOV(" + directions + ")?( [0-9]{2}K(MH|T))?))"

    location_point_circle = "(N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?"

    intencity_chang = "( INTSF| WKN| NC)?"

    location_entire = "(ENTIRE (FIR|CTA))"

    result_second_line = re.match(  ".*(" + cccc + " " + fir_name + " "+                                            #FIR/CTA NAME  
                                    "TC [0-9A-Z\s]* "    +                                                          #TC NAME                                                                                                                         #PHENOMENA
                                    indicator_type + " "+ indicator_time +                                          #OBS/FCST INDICATOR & time
                                    location_point_circle + " " +                                                   #Location TC centre
                                    "((CB TOP ((ABV|BLW) )?FL[0-9]{3} WI [0-9]+(K|N)M OF CENTRE)" +                 #Location of CB CLOUD 
                                    "|" + flight_level + 
                                    "( [0-9]+(K|N)M WID LINE BTN ((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))?" +
                                    "( " + movement + ")?" +                                        #MOVEMENT
                                    intencity_chang +                                               #INTENCITY CHANGES     
                                    "( FCST " + indicator_time +                                    #INTENDED LOCATION         
                                    "(" +
                                    "(TC CENTRE (PSN )?(N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?)" +
                                    "|" +
                                    location_entire + 
                                    ")" +
                                    "( AND)?)*" +  
                                    "=)"                                                            #END OF SIGMET
                                    ,content)
    if (result_second_line) : 
        scd_part = result_second_line.group(1) 
        #CCCC FIR
        cccc_match = re.match("(" + cccc + ")",scd_part)           
        scd_part = scd_part.replace(cccc_match.group(1) + " ","")
        #FIR/CTA NAME
        fir_name_match = re.match("(" + fir_name + ")" ,scd_part)     
        scd_part = scd_part.replace(fir_name_match.group(1) + " ","")
        #TC NAME
        tc_name_match = re.match("((TC [0-9A-Z\s]*) " + indicator_type + " " + indicator_time + location_point_circle + " )",scd_part)
        #tc_name_match = re.match("((TC [0-9A-Z\s]* )(OBS|FCST) ((AT )?[0-2][0-9][0-5][0-9](Z)? )?(N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? )",scd_part)
        scd_part = scd_part.replace(tc_name_match.group(2) + " ","")  
        indicator_match = tc_name_match.group(3)                  
        scd_part = scd_part.replace(indicator_match + " ","")
        at = tc_name_match.group(4)
        if (at):
            scd_part = scd_part.replace(at,"")
        #TC CENTER
        tc_center_match = re.match("(" + location_point_circle + ") ",scd_part)
        scd_part = scd_part.replace(tc_center_match.group(1) + " ","")
        #Location of CB CLOUD    
        cloud_loc = re.match("(((CB TOP ((ABV|BLW) )?FL[0-9]{3} WI [0-9]+(K|N)M OF CENTRE)" +                                       
                            "|" + flight_level + ")" +
                            "( [0-9]+(K|N)M WID LINE BTN ((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))?)",scd_part)
        scd_part = scd_part.replace(cloud_loc.group(1),"")
        #MOVEMENT
        movement_match = re.match("( " + movement + ")?",scd_part) #MOVEMENT
        if (movement_match.group(1)) : 
            scd_part = scd_part.replace(movement_match.group(1),"")
        #INTENCITY CHANGES
        chang_match = re.match(intencity_chang,scd_part)                                         
        if (chang_match.group(1)) :
            scd_part = scd_part.replace(chang_match.group(1),"") 
        intended_loc = re.match(    "(( FCST " + indicator_time +                                              #INTENDED LOCATION         
                                    "(" +
                                    "(TC CENTRE (PSN )?(N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?)" +
                                    "|" +
                                    location_entire + 
                                    ")" +
                                    "( AND)?)*)"
                                    ,scd_part)
        
        #Write json structure
        sigmet_json["SECOND LINE"] = {
            "CCCC" : cccc_match.group(1),
            "FIR/CTA NAME" : fir_name_match.group(2),
            "FIR/CTA TYPE" : fir_name_match.group(3),
            "PHENOMENA" : "TC",
            "TC NAME" : tc_name_match.group(2),
            "TC CENTER" : tc_center_match.group(1),
            "OBS/FCST INDICATOR" : indicator_match ,
            "AT" : at ,
            "CB CLOUD" : cloud_loc.group(1),
            "MOVEMENT" : movement_match.group(1).group(1),
            "INTENCITY CHANGES" : chang_match.group(1).group(1),
            "INTENDED LOCATION" : intended_loc.group(1),
        }
        return True
    else : 
        return False


def check_second_line_CNL_WC (content, sigmet_json) :
    # Vérifier la validité de la deuxième ligne du message SIGMET CNL WC et la décoder dans un dictionnaire
    # Renvoie Vrai si c'est valide, Faux sinon


    #Regular expressions
    cccc = "([A-Z]{4})"
    fir_name = "([A-Z\s]*) (FIR/UIR|FIR|CTA)"
    code = "([A-Z1-9]|[A-Z0-9]{2,3})"
    time_date = "([0-3][0-9][0-2][0-9][0-5][0-9])"
    result_second_line = re.match( ".*(" + cccc + " " + fir_name + " "+                   #CCCC FIR/CTA NAME
                                    "CNL SIGMET " + code + " " + time_date + "/" + time_date + 
                                    "=)"
                                    ,content)
    
    if (result_second_line) : 
        #check validity of date
        date_val_from = get_date_from_str(result_second_line.group(6)[:2],result_second_line.group(6)[2:4], result_second_line.group(6)[4:])
        if (date_val_from == False) :
            return False
        date_val_to = get_date_from_str(result_second_line.group(7)[:2],result_second_line.group(7)[2:4], result_second_line.group(7)[4:])
        if (date_val_to) :
            return False
        sigmet_json["FIRST LINE"]["TYPE"] = "WS CNL SIGMET"
        sigmet_json["SECOND LINE"] = {
            "CCCC" : result_second_line.group(2),
            "FIR/CTA NAME" : result_second_line.group(3) ,
            "FIR/CTA TYPE" : result_second_line.group(4),
            "SIGMET ORDER_NUMBER" : result_second_line.group(5),
            "VALIDITY" : {
                "FROM" : {
                    "YEAR" : date_val_from.strftime("%Y"),
                    "MOUNTH" : date_val_from.strftime("%m"),
                    "DAY" : date_val_from.strftime("%d"),
                    "TIME" : {
                        "HH" : date_val_from.strftime("%H") ,
                        "MM" : date_val_from.strftime("%M") ,
                    }
                },
                "TO" : {
                    "YEAR" : date_val_to.strftime("%Y"),
                    "MOUNTH" : date_val_to.strftime("%m"),
                    "DAY" : date_val_to.strftime("%d"),
                    "TIME" : {
                        "HH" : date_val_to.strftime("%H") ,
                        "MM" : date_val_to.strftime("%M") ,
                    }
                },
            } ,
        }
        return True
    else :
        return False


def sigmet_phenomenas () :
    # Renvoie l'expression régulière des phénomènes possibles présents dans un message SIGMET

    return "OBSC TS|OBSC TSGR|EMBD TS|EMBD TSGR|FRQ TS|FRQ TSGR|SQL TS|SQL TSGR|SEV TURB|SEV ICE|SEV ICE FZRA|SEV MTW|HVY DS|HVY SS|VA|TC|RDOACT CLD"


def decode(msg) :
    # Décoder un message SIGMET
    # Renvoie, si le message sigmet est valide, le message décodé dans un dictionnaire 
    # Renvoie Faux si le message n'est pas valide
    #Create a dictionary for the decoded message
    sigmet_msg = {}
    sigmet_msg["HEADER"] = {}
    sigmet_msg["FIRST LINE"] = {}
    sigmet_msg["SECOND LINE"] = {}
    valid_second_line = False
    #Verify header validity
    valid_header = check_header(msg, sigmet_msg)
    if (valid_header) :
        #Verify first line validity
        valid_first_line = check_first_line (msg, sigmet_msg)
        if (valid_first_line) :
            if (sigmet_msg["HEADER"]["T1T2"] == "WS") :
                #Verify WS second line validity
                if (check_second_line_WS(msg,sigmet_msg )) :
                    valid_second_line = True
                else :
                    #Verify CNL WS second line validity
                    if (check_second_line_CNL_WS(msg, sigmet_msg)) :
                        
                        valid_second_line = True
                    else :
                        #Invalid message
                        valid_second_line = False
            elif (sigmet_msg["HEADER"]["T1T2"] == "WV") :
                #Verify WV second line validity
                if (check_second_line_WV(msg, sigmet_msg)) :
                    valid_second_line = True
                else :
                    #Verify CNL WV second line validity
                    if (check_second_line_CNL_WV(msg, sigmet_msg)) :
                        valid_second_line = True
                    else :
                        #Invalid message
                        valid_second_line = False        
            elif (sigmet_msg["HEADER"]["T1T2"] == "WC") :
                #Verify WC second line validity
                if (check_second_line_WV(msg,sigmet_msg )) :
                    valid_second_line = True
                else :
                    #Verify CNL WC second line validity
                    if (check_second_line_CNL_WV(msg, sigmet_msg)) :
                        valid_second_line = True
                    else :
                        #Invalid message
                        valid_second_line = False
        else :
            return False
    else : 
        return False
    
    if (valid_second_line) :
        #Write results into JSON file
        if (validate_date_time (sigmet_msg)):
            return sigmet_msg
            # jsonSIGMET = json.dumps(sigmet_msg)
            # jsonFile = open(output_path + ".json", "w")
            # jsonFile.write(jsonSIGMET)
            # jsonFile.close()
            # return True
        else :
            return False
    else :
        return False


def validate_date_time (sigmet_json) :
    # Vérifier la validité des dates du message SIGMET
    # Renvoie Vrai si les dates et la cohérence entre elles sont correctes 
    # Renvoie Faux si une erreur est détectée


    today = datetime.datetime.now(datetime.timezone.utc)
    try :
        # validity from
        if ( (int(today.strftime("%d")) == 1) and (int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["DAY"]) != 1) ) :
            if (int(today.strftime("%m")) == 1) :
                d1 = datetime.datetime(  int(today.strftime("%Y")) -1 ,
                    12,
                    int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["DAY"]), 
                    int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["HH"]), 
                    int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["MM"]),
                    00)
            else :
                d1 = datetime.datetime(  int(today.strftime("%Y")),
                        int(int(today.strftime("%m")) -1 ),
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["DAY"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["HH"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["MM"]),
                        00)
        elif ((int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["DAY"]) == 1) and ((int(today.strftime("%d")) != 1))) :
            if (int(today.strftime("%m")) == 12) :
                d1 = datetime.datetime(  int(today.strftime("%Y")) + 1,
                        1,
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["DAY"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["HH"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["MM"]),
                        00)
            else :
                d1 = datetime.datetime(  int(today.strftime("%Y")),
                    int(int(today.strftime("%m")) + 1),
                    int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["DAY"]), 
                    int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["HH"]), 
                    int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["MM"]),
                    00)
        else :
            d1 = datetime.datetime(  int(today.strftime("%Y")),
                int(today.strftime("%m")),
                int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["DAY"]), 
                int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["HH"]), 
                int(sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["MM"]),
                00)
        sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["YEAR"] = d1.strftime("%Y")
        sigmet_json["FIRST LINE"]["VALIDITY"]["FROM"]["MOUNTH"] = d1.strftime("%m")
        # validity to
        if ( (int(today.strftime("%d")) == 1) and (int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["DAY"]) != 1) ) :
            if (int(today.strftime("%m")) == 1) :
                d1 = datetime.datetime(  int(today.strftime("%Y")) -1 ,
                        12,
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["DAY"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["HH"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["MM"]),
                        00)
            else :
                d1 = datetime.datetime(  int(today.strftime("%Y")),
                        int(int(today.strftime("%m")) -1 ),
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["DAY"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["HH"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["MM"]),
                        00)
        elif ((int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["DAY"]) == 1) and ((int(today.strftime("%d")) != 1))) :
            if (int(today.strftime("%m")) == 12) :
                d2 = datetime.datetime(  int(today.strftime("%Y")) + 1,
                        1,
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["DAY"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["HH"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["MM"]),
                        00)
            else :
                d2 = datetime.datetime(  int(today.strftime("%Y")),
                        int(int(today.strftime("%m")) + 1),
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["DAY"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["HH"]), 
                        int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["MM"]),
                        00)
        else :
            d2 = datetime.datetime(  int(today.strftime("%Y")),
                    int(int(today.strftime("%m"))),
                    int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["DAY"]), 
                    int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["HH"]), 
                    int(sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["MM"]),
                    00)
        sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["YEAR"] = d2.strftime("%Y")
        sigmet_json["FIRST LINE"]["VALIDITY"]["TO"]["MOUNTH"] = d2.strftime("%m")
        # date msg
        if ( (int(today.strftime("%d")) == 1) and (int(sigmet_json["HEADER"]["DATE"]["DAY"]) != 1) ) :
            if (int(today.strftime("%m")) == 1) :
                msg_time= datetime.datetime( int(today.strftime("%Y")) - 1 , 
                            12,
                            int(sigmet_json["HEADER"]["DATE"]["DAY"]), 
                            int(sigmet_json["HEADER"]["DATE"]["TIME"]["HH"]), 
                            int(sigmet_json["HEADER"]["DATE"]["TIME"]["MM"]),
                            00)
            else :
                msg_time= datetime.datetime( int(today.strftime("%Y")), 
                            int(today.strftime("%m")) - 1 ,
                            int(sigmet_json["HEADER"]["DATE"]["DAY"]), 
                            int(sigmet_json["HEADER"]["DATE"]["TIME"]["HH"]), 
                            int(sigmet_json["HEADER"]["DATE"]["TIME"]["MM"]),
                            00)
        elif ((int(sigmet_json["HEADER"]["DATE"]["DAY"]) == 1) and ((int(today.strftime("%d")) != 1))) :
            if (int(today.strftime("%m")) == 12) :
                msg_time= datetime.datetime( int(today.strftime("%Y")) + 1 , 
                            1,
                            int(sigmet_json["HEADER"]["DATE"]["DAY"]), 
                            int(sigmet_json["HEADER"]["DATE"]["TIME"]["HH"]), 
                            int(sigmet_json["HEADER"]["DATE"]["TIME"]["MM"]),
                            00)
            else :
                msg_time= datetime.datetime( int(today.strftime("%Y")), 
                        int(today.strftime("%m")) + 1,
                        int(sigmet_json["HEADER"]["DATE"]["DAY"]), 
                        int(sigmet_json["HEADER"]["DATE"]["TIME"]["HH"]), 
                        int(sigmet_json["HEADER"]["DATE"]["TIME"]["MM"]),
                        00)
        else :
            msg_time= datetime.datetime( int(today.strftime("%Y")), 
                        int(today.strftime("%m")),
                        int(sigmet_json["HEADER"]["DATE"]["DAY"]), 
                        int(sigmet_json["HEADER"]["DATE"]["TIME"]["HH"]), 
                        int(sigmet_json["HEADER"]["DATE"]["TIME"]["MM"]),
                        00)
        sigmet_json["HEADER"]["DATE"]["YEAR"] = msg_time.strftime("%Y")
        sigmet_json["HEADER"]["DATE"]["MOUNTH"] = msg_time.strftime("%m")
        c = d2 - d1
        if (sigmet_json["HEADER"]["T1T2"] == "WS") :
            if (c.seconds/3600 <= 4) : # Max validity period = 4 hours
                if (d1 >= msg_time) :
                    dif = (d1- msg_time).seconds
                else :
                    dif = (msg_time - d1).seconds
                if (sigmet_json["FIRST LINE"]["TYPE"] == "WS CNL SIGMET") :
                    if(dif/3600 <= 4) :
                        return True
                    else :
                        return False
                else :
                    if (sigmet_json["SECOND LINE"]["OBS/FCST INDICATOR"] == "OBS") :
                        if(dif/60 <= 30) :
                            return True
                        else :
                            return False
                    else : #FCST
                        if(dif/3600 <= 4) :
                            return True
                        else :
                            return False
            else :
                return False
        else : #WV or WC
            if (c.seconds/3600 <= 6) : # Max validity period = 6 hours
                if (d1 >= msg_time) :
                    dif = (d1- msg_time).seconds
                else :
                    dif = (msg_time - d1).seconds
                # print(dif/3600)
                if ((sigmet_json["FIRST LINE"]["TYPE"] == "WV CNL SIGMET") or (sigmet_json["FIRST LINE"]["TYPE"] == "WC CNL SIGMET") ) :
                    if(dif/3600 <= 6) :
                        return True
                    else :
                        return False
                else :
                    if (sigmet_json["SECOND LINE"]["OBS/FCST INDICATOR"] == "OBS") :
                        if(dif/60 <= 30) :  #Max 30 minutes for obs
                            return True
                        else :
                            return False
                    else : #FCST
                        if(dif/3600 <= 12) : #Max 12 hours for fcst
                            return True
                        else :
                            return False
            else :
                return False
    except ValueError:
        return False


def get_date_from_str (dd,hh,mm) :
    # Renvoie la date selon le jour du mois, l'heure et les minutes YYGGgg
    
    today = datetime.datetime.now(datetime.timezone.utc)
    try :
        if ( (int(today.strftime("%d")) == 1) and (int(dd) != 1) ) :
            if (int(today.strftime("%m")) == 1) :
                d = datetime.datetime(  int(today.strftime("%Y")) -1 ,
                    12,
                    int(dd), 
                    int(hh), 
                    int(mm),
                    00)
            else :
                d = datetime.datetime(  int(today.strftime("%Y")),
                        int(today.strftime("%m") -1 ),
                        int(dd), 
                        int(hh), 
                        int(mm),
                        00)
        elif ((int(dd) == 1) and ((int(today.strftime("%d")) != 1))) :
            if (int(today.strftime("%m")) == 12) :
                d = datetime.datetime(  int(today.strftime("%Y")) + 1,
                    1,
                    int(dd), 
                    int(hh), 
                    int(mm),
                    00)
            else :
                d = datetime.datetime(  int(today.strftime("%Y")),
                    int(today.strftime("%m") + 1),
                    int(dd), 
                    int(hh), 
                    int(mm),
                    00)
        else :
            d = datetime.datetime(  int(today.strftime("%Y")),
                int(today.strftime("%m")),
                int(dd), 
                int(hh), 
                int(mm),
                00)
        return d
    except ValueError:
        return False



"""
sigmet_msg["HEADER"] = {
    "T1T2" : "",
    "A1A2" : "",
    "NUMBER" : "",
    "CCCC" : "",
    "DATE" : {
            "DAY" : "",
            "TIME" : "",
        },
},
sigmet_msg["FIRST LINE"] = {
    "CCCC_ATS" : "",
    "TYPE" : "SIGMET",
    "ORDER_NUMBER" : "" ,
    "VALIDITY" : {
        "FROM" : {
            "DAY" : "",
            "TIME" : "",
        },
        "TO" : {
            "DAY" : "",
            "TIME" : "",
        },
    } ,
    "CCCC_CVM" : "",
},
sigmet_msg["SECOND LINE"] = {
    "CCCC" : "",
    "FIR/CTA NAME" : "",
    "PHENOMENA" : "",
    "OBS/FCST INDICATOR" : "" ,
    "AT" : "" ,
    "LOCATION" : "",
    "FLIGHT LEVEL" : "",
    "MOVEMENT" : "",
    "INTENCITY CHANGES" : "",
    "INTENDED LOCATION" : "",
},
"""
