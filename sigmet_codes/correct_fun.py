import re
import datetime




def sigmet_phenomenas () :
    # Renvoie l'expression régulière des phénomènes possibles présents dans un message SIGMET

    return "OBSC TSGR|OBSC TS|EMBD TSGR|EMBD TS|FRQ TSGR|FRQ TS|SQL TSGR|SQL TS|SEV TURB|SEV ICE FZRA|SEV ICE|SEV MTW|HVY DS|HVY SS|VA|TC|RDOACT CLD"


def correct_sigmet_message (message) :
    # Lancement de la correction d’un bulletin Sigmet
    # Renvoie une liste d'erreur et la position de la première erreur détectée 
    
    msg = " ".join(message.split())
    
    list_errors = {}

    error_msg = ""
    
    msg_type = "(WS|WC|WV)"
    car_final = "="

    list_errors["message"] = msg
    msg_ext_srch = re.search("(.*)(" + msg_type + ".*" + car_final + ")", msg, re.DOTALL)
    pos = 0
    if (msg_ext_srch) :
        pos = len(msg_ext_srch.group(1))
        content = msg_ext_srch.group(2)
        list_errors["message"] = content
        err, content, pos = verifier_entete (content,pos)
        if (err == "" ) :
            err, content, pos = verifier_premiere_ligne (content, pos)
            if (err == "" ) :
                if (msg_ext_srch.group(3) == "WS") :
                    err, content, pos = verifier_deuxieme_ligne_WS (content, pos)
                    if (err != "" ) :
                        error_msg = err 
                # else :
                #     error_msg = "Message WV ou WC.Pas de détecteur de faute pour ce type de message"
            else :
                error_msg = err
        else :
            error_msg = err 
    elif not re.search("([A-Z]{4}[0-9]{2} [A-Z]{4} ([0-9]{6})( [A-Z]{3})?) NIL", msg)  :
        if (re.search(msg_type,msg)):
            error_msg = "Caractère de fin de message '=' manquant"
            pos = -1
        else:
            error_msg ="Type de SIGMET invalide. les types valides sont WS, WV, WC" 
            pos = 0
    if error_msg == "" :
        list_errors = []
    else :
        list_errors["message_erreurs"] = [error_msg]
        if pos == -1 :
            list_errors["position"] = pos 
        else :
            list_regex = msg[:pos].split()
            list_regex.sort(key=len, reverse = True)
            regex_msg = "|".join(list_regex)
            if pos > 0 : 
                whitespace = re.search("("+regex_msg +"|\s|\r|\n)+"+msg[:pos-1].split()[-1], message)
            else:
                whitespace = re.search("("+regex_msg +"|\s|\r|\n)+", message)

            
            if whitespace :
                list_errors["position"] = len(whitespace.group(0))
            else :
                list_errors["position"] = 0
        list_errors = [list_errors]
    return list_errors


def valid_date_from_str (dd,hh,mm) :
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
                        int(today.strftime("%m")) -1 ,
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
                    int(today.strftime("%m")) + 1,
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
        return True
    except ValueError:
        return False


def verifier_entete (content,pos) :
    # Corriger l'entete d'un message SIGMET
    # Renvoie une erreur, le contenu du message et la position de la première erreur détectée
    
    #HEADER
    msg_type = "(WS|WC|WV)"
    a1a2 = "([A-Z]{2})"
    header_code = "([0-9]{2})"
    cccc_int = "([A-Z]{4})"
    day_hh_ss_time = "([0-3][0-9][0-2][0-9][0-5][0-9])"
    bbb = "([A-Z]{3} )?"

    err = ""
    type_match = re.match(msg_type , content)
    pos = pos + len(type_match.group(1))
    content = content.replace(type_match.group(1),"",1)
    a1a2_match = re.match(a1a2, content)
    if (a1a2_match) :
        pos = pos + len(a1a2_match.group(1))
        content = content.replace(a1a2_match.group(1),"",1)
        code_match = re.match(header_code , content)
        if (code_match) :
            pos = pos + len(code_match.group(1))
            content = content.replace(code_match.group(1) ,"",1)
            space_match = re.match("( )", content)
            if (space_match) :
                pos = pos + len(space_match.group(1))
                content = content.replace(space_match.group(1) ,"",1)
                cccc_match = re.match(cccc_int , content)
                if (cccc_match) :
                    pos = pos + len(cccc_match.group(1))
                    content = content.replace(cccc_match.group(1) ,"",1)
                    space_match = re.match("( )", content)
                    if (space_match) :
                        pos = pos + len(space_match.group(1))
                        content = content.replace(space_match.group(1) ,"",1)
                        date_match = re.match(day_hh_ss_time, content)
                        if (date_match) :
                            if (valid_date_from_str(date_match.group(1)[:2],date_match.group(1)[2:4], date_match.group(1)[4:])) :
                                pos = pos + len(date_match.group(1))
                                content = content.replace(date_match.group(1) ,"",1)
                                space_match = re.match("( )", content)
                                if (space_match) :
                                    pos = pos + len(space_match.group(1))
                                    content = content.replace(space_match.group(1) ,"",1)
                                    bbb_match= re.match(bbb, content)
                                    if bbb_match.group(0) != "" :
                                        pos = pos + len(bbb_match.group(0))
                                        content = content.replace(bbb_match.group(0)  ,"",1)
                                else :
                                    err = "Espace manquant après la date du message dans l'entête ou champ invalide ajoutée"
                            else :
                                err = "Invalide date du sigmet. Un champs de date/heure déterminé par le groupe [DDHHMM] attendu.\n"
                        else :
                            err = "Invalide date du sigmet [DDHHMM] dans l'entête ou champ invalide ajouté"
                            err = err + "\nOu période trop longue entre l'heure de transmission du SIGMET et l'heure de début de la période de validité."
                    else :
                        err = "Espace manquant après le code oaci (CCCC) dans l'entête ou champ invalide ajouté"
                else :
                    err = "Code oaci (CCCC) invalid CCCC au niveau de l'entete"
            else :
                err = "Espace manquant après le numéro du bulletin [nn] dans l'entête ou champ invalide ajouté"               
        else :
            err = "Numéro du bulletin [nn] invalide"
    else :
        err = "Indicateur de pays/territoire incorrect.\nOu champ invalide ajouté"
    
    return err, content, pos


def verifier_premiere_ligne (content, pos) :
    # Corriger la premiere ligne d'un message SIGMET
    # Renvoie une erreur, le contenu du message et la position de la première erreur détectée

    cccc = "([A-Z]{4})"
    cccc_int = "([A-Z]{4})"
    sigmet_exp = "(SIGMET)"
    sigmet_code = "([A-Z0-9]{2,3}|[A-Z1-9])"
    valid_exp = "(VALID)"
    car_1st_line = "(/)"  
    day_hh_ss_time = "([0-3][0-9][0-2][0-9][0-5][0-9])"                   

    err = ""
    cccc_match = re.match(cccc , content)
    if (cccc_match) :
        pos = pos + len(cccc_match.group(1))
        content = content.replace(cccc_match.group(1),"",1)
        space_match = re.match("( )", content)
        if (space_match) :
            pos = pos + len(space_match.group(1))
            content = content.replace(space_match.group(1) ,"",1)
            sigmetexp_match = re.match(sigmet_exp , content)
            if (sigmetexp_match) :
                pos = pos + len(sigmetexp_match.group(1))
                content = content.replace(sigmetexp_match.group(1) ,"",1)
                space_match = re.match("( )", content)
                if (space_match) :
                    pos = pos + len(space_match.group(1))
                    content = content.replace(space_match.group(1) ,"",1)
                    sigmetcode_match = re.match( sigmet_code , content)
                    if (sigmetcode_match) :
                        pos = pos + len(sigmetcode_match.group(1))
                        content = content.replace(sigmetcode_match.group(1) ,"",1)
                        space_match = re.match("( )", content)
                        if (space_match) :
                            pos = pos + len(space_match.group(1))
                            content = content.replace(space_match.group(1) ,"",1)
                            validexp_match = re.match(valid_exp,content)
                            if(validexp_match) :
                                pos = pos + len(validexp_match.group(1))
                                content = content.replace(validexp_match.group(1) ,"",1)
                                space_match = re.match("( )", content)
                                if (space_match) :
                                    pos = pos + len(space_match.group(1))
                                    content = content.replace(space_match.group(1) ,"",1)
                                    validity_match = re.match("(" + day_hh_ss_time + car_1st_line + day_hh_ss_time +")", content)
                                    if (validity_match):
                                        if ((valid_date_from_str(validity_match.group(2)[:2],validity_match.group(2)[2:4], validity_match.group(2)[4:])) and (valid_date_from_str(validity_match.group(4)[:2],validity_match.group(4)[2:4], validity_match.group(4)[4:]))) :
                                            pos = pos + len(validity_match.group(1))
                                            content = content.replace(validity_match.group(1) ,"",1)
                                            space_match = re.match("( )", content)
                                            if (space_match) :
                                                pos = pos + len(space_match.group(1))
                                                content = content.replace(space_match.group(1) ,"",1)
                                                cccc_match = re.match(cccc_int , content)
                                                if (cccc_match) :
                                                    pos = pos + len(cccc_match.group(1))
                                                    content = content.replace(cccc_match.group(1),"",1)
                                                    space_match = re.match("(- )", content)
                                                    if (space_match) :
                                                        pos = pos + len(space_match.group(1))
                                                        content = content.replace(space_match.group(1) ,"",1)
                                                    else :
                                                        err = "Tiret '-' manquant à la fin de la première ligne ou champ invalide ajouté"
                                                else :
                                                    err = "Code oaci (CCCC) invalide (indicateur de localisation OACI du CVM qui a élaboré le SIGMET) dans la première ligne ou champ invalide ajouté"
                                            else :
                                                err = "Espace manquant après la période de validité dans la première ligne ou champ invalide ajouté"
                                        else :
                                            err = "Champ invalide dans la période de validité, attendu champ défini par le groupe de date/heure de début et le groupe de date/heure de fin [DDHHMM/DDHHMM]."
                                            err = err + "\nOu période trop longue entre l'heure de début et l'heure de fin de la période de validité."
                                    else :
                                        err = "La période de validité de SIGMET déterminée par le groupe de date/heure de début et le groupe de date/heure de fin est invalide [DDHHMM/DDHHMM]"
                                else :
                                    err = "Espace manquant après le mot clé VALID dans la première ligne ou champ invalide ajouté"
                            else:
                                err = "Le mot clé 'VALID' est manquant ou champ invalide ajouté"
                        else :
                            err = "Espace manquant après le numéro du SIGMET dans la première ligne ou champ invalide ajouté"
                    else :
                        err = "Code SIGMET invalide dans la première ligne ou champ invalide ajouté"
                else :
                    err = "Espace manquant après le mot-clé SIGMET dans la première ligne ou champ invalide ajouté"
            else :
                err = "Le mot clé 'SIGMET' est manquant ou champ invalide ajouté"             
        else :
            err = "Espace manquant après le code oaci (CCCC) dans la première ligne ou champ invalide ajouté"
    else :
        err = "Code oaci (CCCC) invalide (indicateur de localisation OACI de l'unité ATS desservant la FIR ou la CTA à laquelle le SIGMET se réfère) dans la première ligne ou champ invalide ajouté"

    return err, content, pos


def verifier_deuxieme_ligne_WS (content, pos) :
    # Corriger la deuxieme ligne d'un message SIGMET WS ou CNL WS
    # Renvoie une erreur, le contenu du message et la position de la première erreur détectée

    


    #Regular expression
    cccc = "([A-Z]{4})"
    fir_name = "([A-Z\s\-]*) (FIR/UIR|FIR|CTA)"
    

    cnlsigmet = "(CNL SIGMET)"
    code = "([A-Z0-9]{2,3}|[A-Z1-9])"
    time_date = "([0-3][0-9][0-2][0-9][0-5][0-9])"

    phenomenas = sigmet_phenomenas()
    phen = "(" + phenomenas + ")"

    indicator_type = "(OBS|FCST)"
    indicator_time = "((AT )?[0-2][0-9][0-5][0-9](Z)? )?"

    location_wi_polygone = "(WI ((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))"
    location_line = "((N|NE|E|SE|S|SW|W|NW) OF LINE ((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+(N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?)"
    location_ver_and_hor_line = "((N|S) OF (N|S)[0-9]{2}([0-9]{2})? AND (E|W) OF (W|E)[0-9]{3}([0-9]{2})?)"
    location_ver_or_hor_line = "(((N|S) OF (N|S)[0-9]{2}([0-9]{2})?)|((E|W) OF (W|E)[0-9]{3}([0-9]{2})?))"
    location_point_circle = "((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?)"

    flight_level = "((SFC/FL[0-9]{3})|(SFC/[0-9]{1,4}M)|(SFC/[0-9]{1,4}FT)|(FL[0-9]{3}/[0-9]{3})|(ABV FL[0-9]{3})|((TOP )?FL[0-9]{3})|(TOP ABV FL[0-9]{3}))"

    movement = "((STNR)|(MOV( (NE|NNE|NNW|NW|N|ESE|ENE|E|SE|SSE|SSW|SW|S|WSW|WNW|W))?( [0-9]{1,2}K(MH|T))?))"

    intencity_chang = "(INTSF|WKN|NC)"
    err = ""
    cccc_match = re.match("(" + cccc + " " + fir_name + ")", content)
    if (cccc_match) :
        entire_fir_verif = re.search(" (FIR/UIR|FIR|CTA)", content)
        if entire_fir_verif :
            fir_name_match_pos = content.find(entire_fir_verif.group(0))
            content = content[fir_name_match_pos + len(entire_fir_verif.group(0)):]
            pos = pos + len(content[:fir_name_match_pos + len(entire_fir_verif.group(0))])
        else :    
            pos = pos + len(cccc_match.group(1))
            content = content.replace(cccc_match.group(1),"",1)
        
        space_match = re.match("( )", content)
        if (space_match) :
            pos = pos + len(space_match.group(1))
            content = content.replace(space_match.group(1) ,"",1)
            phen_match = re.match(phen , content)
            if (phen_match) :
                pos = pos + len(phen_match.group(1))
                content = content.replace(phen_match.group(1) ,"",1)
                space_match = re.match("( )", content)
                if (space_match) :
                    pos = pos + len(space_match.group(1))
                    content = content.replace(space_match.group(1) ,"",1)
                    ind_match = re.match( indicator_type , content)
                    if (ind_match) :
                        pos = pos + len(ind_match.group(1))
                        content = content.replace(ind_match.group(1) ,"",1)
                        space_match = re.match("( )", content)
                        if (space_match) :
                            pos = pos + len(space_match.group(1))
                            content = content.replace(space_match.group(1) ,"",1)
                            indtime_match = re.match(indicator_time,content)
                            if(indtime_match) :
                                if(indtime_match.group(1) != None) :
                                    pos = pos + len(indtime_match.group(1))
                                    content = content.replace(indtime_match.group(1) ,"",1)
                                location_match = re.match("("+location_wi_polygone + "|"+location_line + "|"+location_ver_and_hor_line + "|"+location_ver_or_hor_line + "|"+location_point_circle + ")",content)
                                if (location_match) :
                                    pos = pos + len(location_match.group(1))
                                    content = content.replace(location_match.group(1) ,"",1)
                                    space_match = re.match("( )", content)
                                    if (space_match) :
                                        pos = pos + len(space_match.group(1))
                                        content = content.replace(space_match.group(1) ,"",1)
                                        if phen_match.group(1) != "HVY DS" and phen_match.group(1) !="HVY SS" :
                                            flight_level_match = re.match(flight_level, content)
                                            if (flight_level_match):
                                                pos = pos + len(flight_level_match.group(1))
                                                content = content.replace(flight_level_match.group(1) ,"",1)
                                                space_match = re.match("( )", content)
                                                if (space_match) :
                                                    pos = pos + len(space_match.group(1))
                                                    content = content.replace(space_match.group(1) ,"",1)
                                                else :
                                                    err = "Espace manquant après le niveau de vol ou champ invalide ajouté"
                                                    return err, content, pos
                                            else :
                                                err = "Champ du niveau de vol invalide \n"
                                                err = err + "ou champ de localisation invalide. Attendu d'une définition de la zone du phénomène spécifiée par l'une des propositions suivantes :\n"
                                                err = err + "\t- Un polygone : 'WI (N or S)nn<nn> (E or W)nnn<nn> - .... - (N or S)nn<nn> (E or W)nnn<nn>'\n"
                                                err = err + "\t- Un polygone avec une ligne : '<direction> OF LINE (N or S)nn<nn> (E or W)nnn<nn> - (N or S)nn<nn> (E or W)nnn<nn>'\n"
                                                err = err + "\t- Un polygone avec une ligne verticale et une ligne horizontale : '(N or S) OF (N or S)nn<nn> and (E or W) OF (E or W)nnn<nn>'\n"
                                                err = err + "\t- Un polygone avec une ligne verticale ou une ligne horizontale : '(N or S) OF (N or S)nn<nn>' or '(E or W) OF (E or W)nnn<nn>'\n"
                                                err = err + "\t- Un point central du cercle : '(N or S)nn<nn> (E or W)nnn<nn>'\n"
                                                err = err + "Ou champ invalide ajouté"
                                                return err, content, pos
                                        else :
                                            if re.match(flight_level, content) :
                                                err = "Le champ de niveau de vol ne correspond pas aux phénomènes 'HVY DS' et 'HVY SS'."
                                                return err, content, pos
                                        mov_match = re.match(movement , content)
                                        if (mov_match) :
                                            pos = pos + len(mov_match.group(1))
                                            content = content.replace(mov_match.group(1),"",1)
                                            space_match = re.match("( )", content)
                                            if (space_match) :
                                                pos = pos + len(space_match.group(1))
                                                content = content.replace(space_match.group(1) ,"",1)
                                                intencity_chang_match = re.match(intencity_chang, content)
                                                if (intencity_chang_match) :
                                                    pos = pos + len(intencity_chang_match.group(1))
                                                    content = content.replace(intencity_chang_match.group(1) ,"",1)
                                                    space_match = re.match("( )", content)
                                                    if (space_match) :
                                                        pos = pos + len(space_match.group(1))
                                                        content = content.replace(space_match.group(1) ,"",1)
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
                                                                                        ,content)
                                                        if (intended_loc_match) :
                                                            pos = pos + len(intended_loc_match.group(1))
                                                            content = content.replace(intended_loc_match.group(1) ,"",1)
                                                        else :
                                                            err = "Champ de la position prévu invalide ou champ invalide ajouté"
                                                    elif (re.match("(=)", content)) :
                                                        pos = pos + 1
                                                        content = content.replace("=" ,"",1)
                                                    else :
                                                        err = "Espace manquant après le champ de la variation d'intensité ('INTSF', 'WKN' ou 'NC') ou champ invalide ajouté"
                                                else :
                                                    err = "Variation d'intensité invalide ou champ invalide ajouté"
                                            else :
                                                err = "Espace manquant après le champ de mouvement ou champ invalide ajouté"
                                        else :
                                            err = "Champ de mouvement invalide, attendu 'STNR' ou 'MOV <direction> <nn(KMH ou KT)>'.Ou champ invalide ajouté"
                                    else :
                                        err = "Espace manquant après le champ de localisation \n"
                                        err = err + "ou champ de localisation invalide. Attendu d'une définition de la zone du phénomène spécifiée par l'une des propositions suivantes :\n"
                                        err = err + "\t- Un polygone : 'WI (N or S)nn<nn> (E or W)nnn<nn> - .... - (N or S)nn<nn> (E or W)nnn<nn>'\n"
                                        err = err + "\t- Un polygone avec une ligne : '<direction> OF LINE (N or S)nn<nn> (E or W)nnn<nn> - (N or S)nn<nn> (E or W)nnn<nn>'\n"
                                        err = err + "\t- Un polygone avec une ligne verticale et une ligne horizontale : '(N or S) OF (N or S)nn<nn> and (E or W) OF (E or W)nnn<nn>'\n"
                                        err = err + "\t- Un polygone avec une ligne verticale ou une ligne horizontale : '(N or S) OF (N or S)nn<nn>' or '(E or W) OF (E or W)nnn<nn>'\n"
                                        err = err + "\t- Un point central du cercle : '(N or S)nn<nn> (E or W)nnn<nn>'\n"
                                        err = err + "Ou champ invalide ajouté"
                                else :
                                    err = "Champ de localisation invalide. Attendu d'une définition de la zone du phénomène spécifiée par l'une des propositions suivantes :\n"
                                    err = err + "\t- Un polygone : 'WI (N or S)nn<nn> (E or W)nnn<nn> - .... - (N or S)nn<nn> (E or W)nnn<nn>'\n"
                                    err = err + "\t- Un polygone avec une ligne : '<direction> OF LINE (N or S)nn<nn> (E or W)nnn<nn> - (N or S)nn<nn> (E or W)nnn<nn>'\n"
                                    err = err + "\t- Un polygone avec une ligne verticale et une ligne horizontale : '(N or S) OF (N or S)nn<nn> and (E or W) OF (E or W)nnn<nn>'\n"
                                    err = err + "\t- Un polygone avec une ligne verticale ou une ligne horizontale : '(N or S) OF (N or S)nn<nn>' or '(E or W) OF (E or W)nnn<nn>'\n"
                                    err = err + "\t- Un point central du cercle : '(N or S)nn<nn> (E or W)nnn<nn>'\n"
                                    err = err + "Ou champ invalide ajouté"
                            else:
                                err = "Groupe horaire invalide de FCST/OBS [AT DDHHMMZ]. Ou champ invalide ajouté"
                        else :
                            err = "Espace manquant après l'indicateur du phénomène (OBS pour l'observation et FCST pour la prévision) ou champ invalide ajouté"
                    else :
                        err = "Indicateur invalide de l'observation/prévision du phénomène (OBS pour l'observation et FCST pour la prévision) ou champ invalide ajouté"
                else :
                    err = "Espace manquant après le phénomène observé ou prévu SIGMET ou champ invalide ajouté"
            else :
                cnlsigmet_match = re.match( cnlsigmet , content)
                if (cnlsigmet_match) :
                    pos = pos + len(cnlsigmet_match.group(1))
                    content = content.replace(cnlsigmet_match.group(1) ,"",1)
                    space_match = re.match("( )", content)
                    if (space_match) :
                        pos = pos + len(space_match.group(1))
                        content = content.replace(space_match.group(1) ,"",1)
                        code_match = re.match(code, content)
                        if (code_match) :
                            pos = pos + len(code_match.group(1))
                            content = content.replace(code_match.group(1) ,"",1)
                            space_match = re.match("( )", content)
                            if (space_match) :
                                pos = pos + len(space_match.group(1))
                                content = content.replace(space_match.group(1) ,"",1)
                                time_match = re.match("(" + time_date + "/" + time_date + ")", content)
                                if (time_match) :
                                    if ((valid_date_from_str(time_match.group(2)[:2],time_match.group(2)[2:4], time_match.group(2)[4:])) and (valid_date_from_str(time_match.group(4)[:2],time_match.group(4)[2:4], time_match.group(4)[4:]))) :
                                        pos = pos + len(time_match.group(1))
                                        content = content.replace(time_match.group(1),"",1)
                                        space_match = re.match("(=)", content)
                                        if (space_match) :
                                            pos = pos + len(space_match.group(1))
                                            content = content.replace(space_match.group(1) ,"",1)
                                        else :
                                            err = "Caractère '=' manquant à la fin du message ou champ invalide ajouté"
                                    else :
                                        err = "Champ invalide dans la période de validité, attendu champ défini par le groupe de date/heure de début et le groupe de date/heure de fin [DDHHMM/DDHHMM]."
                                        err = err + "\nOu période trop longue entre l'heure de début et l'heure de fin de la période de validité."
                                else :
                                    err = "Période de validité incorrecte dans la deuxième ligne [DDHHMM/DDHHMM] ou champ invalide ajouté"
                            else :
                                err = "Espace manquant après le code du message CNL SIGMET ou champ invalide ajouté"
                        else :
                            err = "Code de message d'annulation SIGMET invalide ou champ invalide ajouté"
                    else :
                        err = "Espace manquant après le mot clé 'CNL SIGMET' ou champ invalide ajouté"
                else :
                    err = "Phénomènes invalides du message SIGMET. \n\tPhénomènes attendus 'OBSC TS' ou 'OBSC TSGR' ou 'EMBD TS' ou 'EMBD TSGR' ou 'FRQ TS' ou 'FRQ TSGR' ou 'SQL TS' ou 'SQL TSGR' ou 'SEV TURB' ou 'SEV ICE' ou 'SEV ICE FZRA' ou 'SEV MTW' ou 'HVY DS' ou 'HVY SS' ou 'VA' ou 'TC' ou 'RDOACT CLD'. \nLe mot clé 'CNL SIGMET' n'a pas été utilisé pour annuler le message SIGMET.\nOu champ invalide ajouté"             
        else :
            err = "Espace manquant après le nom du FIR/CTA ou champ invalide ajouté"
    else :
        err = "Indicateur d'emplacement OACI/Nom de la FIR/CTA invalide dans la deuxième ligne ou champ invalide ajouté"

    return err, content, pos


# def verifier_entete_correction (content, pos) :
#     # Corriger l'entete d'un message SIGMET
#     # Renvoie une erreur et la position de la première erreur détectée

#     msg_type = "WS|WC|WV"
#     a1a2 = "[0-9]{2}"
#     header_code = "[0-9]{2}"
#     cccc_int = "[A-Z]{4}"
#     day_hh_ss_time = "([0-3][0-9])([0-2][0-9])([0-5][0-9])"
#     bbb = "([A-Z]{3} )?"

#     err = ""

#     result = re.match(msg_type , content)
#     if result :
#         pos += len(result.group(0))
#         content = content.replace(result.group(0),"",1)
#     else :
#         err += "Type du sigmet invalide. Attendu 'WS' ou 'WV' ou 'WC'."
    
#     result = re.match(a1a2 , content)
#     if result :
#         pos += len(result.group(0))
#         content = content.replace(result.group(0),"",1)
#     else :
#         err += "Indicateur de pays/territoire incorrect."
    
#     result = re.match(header_code , content)
#     if result :
#         pos = pos + len(result.group(0)) +1 
#         content = content.replace(result.group(0) + " ","",1)
#     else :
#         err += "Numéro du bulletin [nn] invalide."

#     result = re.match(cccc_int , content)
#     if result :
#         pos += len(result.group(0))+1 
#         content = content.replace(result.group(0) + " ","",1)
#     else :
#         err += "Code oaci (CCCC) invalid CCCC au niveau de l'entete."
    

#     result = re.match(day_hh_ss_time , content)
#     if result :
#         if (valid_date_from_str(result.group(1),result.group(2), result.group(3))) :
#             pos += len(result.group(0))+1 
#             content = content.replace(result.group(0) + " ","",1)
#         else : 
#             err += "Période trop longue entre l'heure de transmission du SIGMET et l'heure de début de la période de validité."
#     else :
#         err += "Invalide date du sigmet [DDHHMM] dans l'entête ou champ invalide ajouté"
        
    
#     result = re.match(bbb , content)
#     if result.group(0) != "" :
#         pos += len(result.group(0))
#         content = content.replace(result.group(0) ,"",1)
    
#     return err, content, pos
    
    
# def verifier_premiere_ligne_correction (content, pos) :
#     # Corriger la premiere ligne d'un message SIGMET
#     # Renvoie une erreur et la position de la première erreur détectée

#     cccc = "[A-Z]{4}"
#     sigmet_exp = "SIGMET"
#     sigmet_code = "([A-Z0-9]{2,3}|[A-Z1-9])"
#     valid_exp = "VALID"
#     car_1st_line = "/"  
#     day_hh_ss_time = "([0-3][0-9])([0-2][0-9])([0-5][0-9])"

#     err = ""
    
#     result = re.match(cccc , content)
#     if result :
#         pos += len(result.group(0)) + 1 
#         content = content.replace(result.group(0) + " ","",1)
#     else :
#         err += "Code oaci (CCCC) invalide (indicateur de localisation OACI de l'unité ATS desservant la FIR ou la CTA à laquelle le SIGMET se réfère) dans la première ligne ou champ invalide ajouté."

#     result = re.match(sigmet_exp , content)
#     if result :
#         pos += len(result.group(0)) + 1 
#         content = content.replace(result.group(0) + " ","",1)
#     else :
#         err += "Le mot clé 'SIGMET' est manquant ou champ invalide ajouté." 

#     result = re.match(sigmet_code , content)
#     if result :
#         pos += len(result.group(0)) + 1 
#         content = content.replace(result.group(0) + " ","",1)
#     else :
#         err += "Code SIGMET invalide dans la première ligne ou champ invalide ajouté"
    
#     result = re.match(valid_exp , content)
#     if result :
#         pos += len(result.group(0)) + 1 
#         content = content.replace(result.group(0) + " ","",1)
#     else :
#         err += "Le mot clé 'VALID' est manquant ou champ invalide ajouté"

#     result = re.match( day_hh_ss_time + car_1st_line + day_hh_ss_time  , content)
#     if result :
#         if ((valid_date_from_str(result.group(1),result.group(2), result.group(3))) and (valid_date_from_str(result.group(4),result.group(5), result.group(6)))) :
#             pos += len(result.group(0)) + 1 
#             content = content.replace(result.group(0) + " ","",1)
#         else :
#             err += "Champ invalide dans la période de validité, attendu champ défini par le groupe de date/heure de début et le groupe de date/heure de fin [DDHHMM/DDHHMM]."
#             err += "Ou période trop longue entre l'heure de début et l'heure de fin de la période de validité."
#     else :
#         err += "La période de validité de SIGMET déterminée par le groupe de date/heure de début et le groupe de date/heure de fin est invalide [DDHHMM/DDHHMM]"
    
#     result = re.match(cccc , content)
#     if result :
#         pos += len(result.group(0))
#         content = content.replace(result.group(0),"",1)
#     else :
#         err += "Code oaci (CCCC) invalide (indicateur de localisation OACI du CVM qui a élaboré le SIGMET) dans la première ligne ou champ invalide ajouté"
    
#     result = re.match("- ", content)
#     if result :
#         pos += len(result.group(0))
#         content = content.replace(result.group(0),"",1)
#     else :
#         err += "Tiret '-' manquant à la fin de la première ligne ou champ invalide ajouté"


# def verify_header (content,pos) :
#     countries = "[A-Z]{2}"

#     #HEADER
#     msg_type = "(WS|WC|WV)"
#     a1a2 = "("+countries+")"
#     header_code = "([0-9]{2})"
#     cccc_int = "([A-Z]{4})"
#     day_hh_ss_time = "([0-3][0-9][0-2][0-9][0-5][0-9])"
#     bbb = "([A-Z]{3})?"

#     err = ""
#     type_match = re.match(msg_type , content)
#     pos = pos + len(type_match.group(1))
#     content = content.replace(type_match.group(1),"",1)
#     a1a2_match = re.match(a1a2, content)
#     if (a1a2_match) :
#         pos = pos + len(a1a2_match.group(1))
#         content = content.replace(a1a2_match.group(1),"",1)
#         code_match = re.match(header_code , content)
#         if (code_match) :
#             pos = pos + len(code_match.group(1))
#             content = content.replace(code_match.group(1) ,"",1)
#             space_match = re.match("( )", content)
#             if (space_match) :
#                 pos = pos + len(space_match.group(1))
#                 content = content.replace(space_match.group(1) ,"",1)
#                 cccc_match = re.match(cccc_int , content)
#                 if (cccc_match) :
#                     pos = pos + len(cccc_match.group(1))
#                     content = content.replace(cccc_match.group(1) ,"",1)
#                     space_match = re.match("( )", content)
#                     if (space_match) :
#                         pos = pos + len(space_match.group(1))
#                         content = content.replace(space_match.group(1) ,"",1)
#                         date_match = re.match(day_hh_ss_time, content)
#                         if (date_match) :
#                             if (valid_date_from_str(date_match.group(1)[:2],date_match.group(1)[2:4], date_match.group(1)[4:])) :
#                                 pos = pos + len(date_match.group(1))
#                                 content = content.replace(date_match.group(1) ,"",1)
#                                 space_match = re.match("( )", content)
#                                 if (space_match) :
#                                     pos = pos + len(space_match.group(1))
#                                     content = content.replace(space_match.group(1) ,"",1)
#                                     bbb_match= re.match(bbb, content)
#                                     if bbb_match.group(0) != "" :
#                                         pos = pos + len(space_match.group(0)) + 1 
#                                         content = content.replace(space_match.group(0) + " " ,"",1)
#                                 else :
#                                     err = "Missing space after date of message in header or an invalid field added"
#                             else :
#                                 err = "Invalid date of sigmet, expected date determined by the date/time group [DDHHMM]\n"
#                         else :
#                             err = "Invalid date of message in header [DDHHMM] or an invalid field added"
#                             err = err + "\nOr too long period between the time of transmission of the SIGMET and the start time of the validity period"
#                     else :
#                         err = "Missing space after CCCC code in header or an invalid field added"
#                 else :
#                     err = "Invalid CCCC code in header"
#             else :
#                 err = "Missing space after bulletin number or an invalid field added"               
#         else :
#             err = "Incorrect bulletin Number [nn]"
#     else :
#         err = "Incorrect country/territory indicator.\nValid indicators : " + countries + "\nOr an invalid field added"
    
#     return err, content, pos


# def verify_first_line (content, pos) :

#     #result_first_line = re.match(".*((" + OACI_list +") (SIGMET) ([A-Z1-9]|[A-Z0-9]{2,3}) VALID ([0-3][0-9][0-2][0-9][0-5][0-9])/([0-3][0-9][0-2][0-9][0-5][0-9]) ([A-Z]{4})-)" 
#     OACI_list = "[A-Z]{4}"

#     cccc = "(" + OACI_list + ")"
#     cccc_int = "([A-Z]{4})"
#     sigmet_exp = "(SIGMET)"
#     sigmet_code = "([A-Z0-9]{2,3}|[A-Z1-9])"
#     valid_exp = "(VALID)"
#     car_1st_line = "(/)"  
#     day_hh_ss_time = "([0-3][0-9][0-2][0-9][0-5][0-9])"                   

#     err = ""
#     cccc_match = re.match(cccc , content)
#     if (cccc_match) :
#         pos = pos + len(cccc_match.group(1))
#         content = content.replace(cccc_match.group(1),"",1)
#         space_match = re.match("( )", content)
#         if (space_match) :
#             pos = pos + len(space_match.group(1))
#             content = content.replace(space_match.group(1) ,"",1)
#             sigmetexp_match = re.match(sigmet_exp , content)
#             if (sigmetexp_match) :
#                 pos = pos + len(sigmetexp_match.group(1))
#                 content = content.replace(sigmetexp_match.group(1) ,"",1)
#                 space_match = re.match("( )", content)
#                 if (space_match) :
#                     pos = pos + len(space_match.group(1))
#                     content = content.replace(space_match.group(1) ,"",1)
#                     sigmetcode_match = re.match( sigmet_code , content)
#                     if (sigmetcode_match) :
#                         pos = pos + len(sigmetcode_match.group(1))
#                         content = content.replace(sigmetcode_match.group(1) ,"",1)
#                         space_match = re.match("( )", content)
#                         if (space_match) :
#                             pos = pos + len(space_match.group(1))
#                             content = content.replace(space_match.group(1) ,"",1)
#                             validexp_match = re.match(valid_exp,content)
#                             if(validexp_match) :
#                                 pos = pos + len(validexp_match.group(1))
#                                 content = content.replace(validexp_match.group(1) ,"",1)
#                                 space_match = re.match("( )", content)
#                                 if (space_match) :
#                                     pos = pos + len(space_match.group(1))
#                                     content = content.replace(space_match.group(1) ,"",1)
#                                     validity_match = re.match("(" + day_hh_ss_time + car_1st_line + day_hh_ss_time +")", content)
#                                     if (validity_match):
#                                         if ((valid_date_from_str(validity_match.group(2)[:2],validity_match.group(2)[2:4], validity_match.group(2)[4:])) and (valid_date_from_str(validity_match.group(4)[:2],validity_match.group(4)[2:4], validity_match.group(4)[4:]))) :
#                                             pos = pos + len(validity_match.group(1))
#                                             content = content.replace(validity_match.group(1) ,"",1)
#                                             space_match = re.match("( )", content)
#                                             if (space_match) :
#                                                 pos = pos + len(space_match.group(1))
#                                                 content = content.replace(space_match.group(1) ,"",1)
#                                                 cccc_match = re.match(cccc_int , content)
#                                                 if (cccc_match) :
#                                                     pos = pos + len(cccc_match.group(1))
#                                                     content = content.replace(cccc_match.group(1),"",1)
#                                                     space_match = re.match("(- )", content)
#                                                     if (space_match) :
#                                                         pos = pos + len(space_match.group(1))
#                                                         content = content.replace(space_match.group(1) ,"",1)
#                                                     else :
#                                                         err = "Missing hyphen at the end of the first line or an invalid field added"
#                                                 else :
#                                                     err = "Invalid CCCC code (ICAO location indicator of the CVM that developed the SIGMET) in the first line or an invalid field added"
#                                             else :
#                                                 err = "Missing space after the validity period in the first line or an invalid field added"
#                                         else :
#                                             err = "Invalid date in validity period, expected date determined by the start date/time group and the end date/time group [DDHHMM/DDHHMM]"
#                                             err = err + "\nOr too long period between the start time and the end time of the validity period"
#                                     else :
#                                         err = "The SIGMET validity period determined by the start date/time group and the end date/time group is invalid [DDHHMM/DDHHMM]"
#                                 else :
#                                     err = "Missing space after VALID keyword in the first line or an invalid field added"
#                             else:
#                                 err = "Missing \"VALID\" keyword or an invalid field added"
#                         else :
#                             err = "Missing space after SIGMET code in the first line or an invalid field added"
#                     else :
#                         err = "Invalid SIGMET code in the first line or an invalid field added"
#                 else :
#                     err = "Missing space after SIGMET keyword in the first line or an invalid field added"
#             else :
#                 err = "Missing \"SIGMET\" keyword or an invalid field added"             
#         else :
#             err = "Missing space after CCCC code or an invalid field added"
#     else :
#         err = "Invalid CCCC code (ICAO location indicator of the ATS unit serving the FIR or CTA to which the SIGMET refers) in first line or an invalid field added"

#     return err, content, pos


# def verify_second_line_WS (content, pos) :
#     phenomenas = sigmet_phenomenas()
#     OACI_list = "[A-Z]{4}"

#     #Regular expression
#     cccc = "(" + OACI_list + ")"
#     fir_name = "([A-Z\s\-]*) (FIR/UIR|FIR|CTA)"

#     cnlsigmet = "(CNL SIGMET)"
#     code = "([A-Z1-9]|[A-Z0-9]{2,3})"
#     time_date = "([0-3][0-9][0-2][0-9][0-5][0-9])"

#     phen = "(" + phenomenas + ")"

#     indicator_type = "(OBS|FCST)"
#     indicator_time = "((AT )?[0-2][0-9][0-5][0-9](Z)? )?"

#     location_wi_polygone = "(WI ((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?))"
#     location_line = "((N|NE|E|SE|S|SW|W|NW) OF LINE ((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})? - )+(N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?)"
#     location_ver_and_hor_line = "((N|S) OF (N|S)[0-9]{2}([0-9]{2})? AND (E|W) OF (W|E)[0-9]{3}([0-9]{2})?)"
#     location_ver_or_hor_line = "(((N|S) OF (N|S)[0-9]{2}([0-9]{2})?)|((E|W) OF (W|E)[0-9]{3}([0-9]{2})?))"
#     location_point_circle = "((N|S)[0-9]{2}([0-9]{2})? (W|E)[0-9]{3}([0-9]{2})?)"

#     flight_level = "((SFC/FL[0-9]{3})|(SFC/[0-9]{1,4}M)|(SFC/[0-9]{1,4}FT)|(FL[0-9]{3}/[0-9]{3})|(ABV FL[0-9]{3})|((TOP )?FL[0-9]{3})|(TOP ABV FL[0-9]{3}))"

#     movement = "((STNR)|(MOV( (NE|NNE|NNW|NW|N|ESE|ENE|E|SE|SSE|SSW|SW|S|WSW|WNW|W))?( [0-9]{1,2}K(MH|T))?))"

#     intencity_chang = "(INTSF|WKN|NC)"
#     err = ""

#     cccc_match = re.match("(" + cccc + " " + fir_name + ")", content)
#     if (cccc_match) :
#         pos = pos + len(cccc_match.group(1))
#         content = content.replace(cccc_match.group(1),"",1)
#         space_match = re.match("( )", content)
#         if (space_match) :
#             pos = pos + len(space_match.group(1))
#             content = content.replace(space_match.group(1) ,"",1)
#             phen_match = re.match(phen , content)
#             if (phen_match) :
#                 pos = pos + len(phen_match.group(1))
#                 content = content.replace(phen_match.group(1) ,"",1)
#                 space_match = re.match("( )", content)
#                 if (space_match) :
#                     pos = pos + len(space_match.group(1))
#                     content = content.replace(space_match.group(1) ,"",1)
#                     ind_match = re.match( indicator_type , content)
#                     if (ind_match) :
#                         pos = pos + len(ind_match.group(1))
#                         content = content.replace(ind_match.group(1) ,"",1)
#                         space_match = re.match("( )", content)
#                         if (space_match) :
#                             pos = pos + len(space_match.group(1))
#                             content = content.replace(space_match.group(1) ,"",1)
#                             indtime_match = re.match(indicator_time,content)
#                             if(indtime_match) :
#                                 if(indtime_match.group(1) != None) :
#                                     pos = pos + len(indtime_match.group(1))
#                                     content = content.replace(indtime_match.group(1) ,"",1)
#                                 location_match = re.match("("+location_wi_polygone + "|"+location_line + "|"+location_ver_and_hor_line + "|"+location_ver_or_hor_line + "|"+location_point_circle + ")",content)
#                                 if (location_match) :
#                                     pos = pos + len(location_match.group(1))
#                                     content = content.replace(location_match.group(1) ,"",1)
#                                     space_match = re.match("( )", content)
#                                     if (space_match) :
#                                         pos = pos + len(space_match.group(1))
#                                         content = content.replace(space_match.group(1) ,"",1)
#                                         if phen_match.group(1) != "HVY DS" and phen_match.group(1) !="HVY SS" :
#                                             flight_level_match = re.match(flight_level, content)
#                                             if (flight_level_match):
#                                                 pos = pos + len(flight_level_match.group(1))
#                                                 content = content.replace(flight_level_match.group(1) ,"",1)
#                                                 space_match = re.match("( )", content)
#                                                 if (space_match) :
#                                                     pos = pos + len(space_match.group(1))
#                                                     content = content.replace(space_match.group(1) ,"",1)
#                                                 else :
#                                                     err = "Missing space after the flight level or an invalid field added"
#                                                     return err, content, pos
#                                             else :
#                                                 err = "Invalid flight level field \n"
#                                                 err = err + "or invalid location field. Expected definition of the phenomenon area specified by one of the next propositions :\n"
#                                                 err = err + "\t- A polygon : 'WI (N or S)nn<nn> (E or W)nnn<nn> - .... - (N or S)nn<nn> (E or W)nnn<nn>'\n"
#                                                 err = err + "\t- A polygon with line : '<direction> OF LINE (N or S)nn<nn> (E or W)nnn<nn> - (N or S)nn<nn> (E or W)nnn<nn>'\n"
#                                                 err = err + "\t- A polygon with a vertical line and an horizontal line : '(N or S) OF (N or S)nn<nn> and (E or W) OF (E or W)nnn<nn>'\n"
#                                                 err = err + "\t- A polygon with a vertical line or an horizontal line : '(N or S) OF (N or S)nn<nn>' or '(E or W) OF (E or W)nnn<nn>'\n"
#                                                 err = err + "\t- A center point of circle : '(N or S)nn<nn> (E or W)nnn<nn>'\n"
#                                                 err = err + "Or an invalid field added"
#                                                 return err, content, pos
#                                         else :
#                                             if re.match(flight_level, content) :
#                                                 err = "Flight level field doesn't match with phenomenas 'HVY DS' and 'HVY SS'.\n"
#                                                 return err, content, pos
#                                         mov_match = re.match(movement , content)
#                                         if (mov_match) :
#                                             pos = pos + len(mov_match.group(1))
#                                             content = content.replace(mov_match.group(1),"",1)
#                                             space_match = re.match("( )", content)
#                                             if (space_match) :
#                                                 pos = pos + len(space_match.group(1))
#                                                 content = content.replace(space_match.group(1) ,"",1)
#                                                 intencity_chang_match = re.match(intencity_chang, content)
#                                                 if (intencity_chang_match) :
#                                                     pos = pos + len(intencity_chang_match.group(1))
#                                                     content = content.replace(intencity_chang_match.group(1) ,"",1)
#                                                     space_match = re.match("( )", content)
#                                                     if (space_match) :
#                                                         pos = pos + len(space_match.group(1))
#                                                         content = content.replace(space_match.group(1) ,"",1)
#                                                         intended_loc_match = re.match("(( FCST " + indicator_time + ""+              #INTENDED LOCATION
#                                                                                         "("+
#                                                                                         location_wi_polygone +                               ###WI POLYGONE
#                                                                                         "|"+
#                                                                                         location_line +                                      ###LINE
#                                                                                         "|"+
#                                                                                         location_ver_and_hor_line +                          ###VERTICAL_AND_HORIZONTAL_LINE
#                                                                                         "|"+
#                                                                                         location_ver_or_hor_line +                           ###VERTICAL_OR_HORIZONTAL_LINE
#                                                                                         "|"+
#                                                                                         location_point_circle +                              ###POINTCircle
#                                                                                         ")" + 
#                                                                                         "( AND)?)*)"
#                                                                                         ,content)
#                                                         if (intended_loc_match) :
#                                                             pos = pos + len(intended_loc_match.group(1))
#                                                             content = content.replace(intended_loc_match.group(1) ,"",1)
#                                                         else :
#                                                             err = "Invalid intended location field or an invalid field added"
#                                                     elif (re.match("(=)", content)) :
#                                                         pos = pos + 1
#                                                         content = content.replace("=" ,"",1)
#                                                     else :
#                                                         err = "Missing space after the intencity change field ('INTSF', 'WKN' or 'NC') or an invalid field added"
#                                                 else :
#                                                     err = "Invalid intencity change field  or an invalid field added"
#                                             else :
#                                                 err = "Missing space after the movement field or an invalid field added"
#                                         else :
#                                             err = "Invalid movement field, expected 'STNR' or 'MOV <direction> <nn(KMH or KT)>'\nOr an invalid field added"
#                                     else :
#                                         err = "Missing space after location field \n"
#                                         err = err + "or invalid location field. Expected definition of the phenomenon area specified by one of the next propositions :\n"
#                                         err = err + "\t- A polygon : 'WI (N or S)nn<nn> (E or W)nnn<nn> - .... - (N or S)nn<nn> (E or W)nnn<nn>'\n"
#                                         err = err + "\t- A polygon with line : '<direction> OF LINE (N or S)nn<nn> (E or W)nnn<nn> - (N or S)nn<nn> (E or W)nnn<nn>'\n"
#                                         err = err + "\t- A polygon with a vertical line and an horizontal line : '(N or S) OF (N or S)nn<nn> and (E or W)nnn<nn>'\n"
#                                         err = err + "\t- A polygon with a vertical line or an horizontal line : '(N or S) OF (N or S)nn<nn>' or '(E or W)nnn<nn>'\n"
#                                         err = err + "\t- A center point of circle : '(N or S)nn<nn> (E or W)nnn<nn>'\n"
#                                         err = err + "Or an invalid field added"
#                                 else :
#                                     err = "Invalid location field. Expected definition of the phenomenon area specified by one of the next propositions :\n"
#                                     err = err + "\t- A polygon : 'WI (N or S)nn<nn> (E or W)nnn<nn> - .... - (N or S)nn<nn> (E or W)nnn<nn>'\n"
#                                     err = err + "\t- A polygon with line : '<direction> OF LINE (N or S)nn<nn> (E or W)nnn<nn> - (N or S)nn<nn> (E or W)nnn<nn>'\n"
#                                     err = err + "\t- A polygon with a vertical line and an horizontal line : '(N or S) OF (N or S)nn<nn> and (E or W)nnn<nn>'\n"
#                                     err = err + "\t- A polygon with a vertical line or an horizontal line : '(N or S) OF (N or S)nn<nn>' or '(E or W)nnn<nn>'\n"
#                                     err = err + "\t- A center point of circle : '(N or S)nn<nn> (E or W)nnn<nn>'\n"
#                                     err = err + "Or an invalid field added"
#                             else:
#                                 err = "Invalid time group of FCST/OBS [AT DDHHMMZ] or an invalid field added"
#                         else :
#                             err = "Missing space after the indication of the phenomena or an invalid field added"
#                     else :
#                         err = "Invalid indication of the phenomena observation/forecast (OBS for observation and FCST for forecast) or an invalid field added"
#                 else :
#                     err = "Missing space after SIGMET phenomena or an invalid field added"
#             else :
#                 cnlsigmet_match = re.match( cnlsigmet , content)
#                 if (cnlsigmet_match) :
#                     pos = pos + len(cnlsigmet_match.group(1))
#                     content = content.replace(cnlsigmet_match.group(1) ,"",1)
#                     space_match = re.match("( )", content)
#                     if (space_match) :
#                         pos = pos + len(space_match.group(1))
#                         content = content.replace(space_match.group(1) ,"",1)
#                         code_match = re.match(code, content)
#                         if (code_match) :
#                             pos = pos + len(code_match.group(1))
#                             content = content.replace(code_match.group(1) ,"",1)
#                             space_match = re.match("( )", content)
#                             if (space_match) :
#                                 pos = pos + len(space_match.group(1))
#                                 content = content.replace(space_match.group(1) ,"",1)
#                                 time_match = re.match("(" + time_date + "/" + time_date + ")", content)
#                                 if (time_match) :
#                                     if ((valid_date_from_str(time_match.group(2)[:2],time_match.group(2)[2:4], time_match.group(2)[4:])) and (valid_date_from_str(time_match.group(4)[:2],time_match.group(4)[2:4], time_match.group(4)[4:]))) :
#                                         pos = pos + len(time_match.group(1))
#                                         content = content.replace(time_match.group(1),"",1)
#                                         space_match = re.match("(=)", content)
#                                         if (space_match) :
#                                             pos = pos + len(space_match.group(1))
#                                             content = content.replace(space_match.group(1) ,"",1)
#                                         else :
#                                             err = "Missing end of message character '=' or an invalid field added"
#                                     else :
#                                         err = "Invalid date in validity period, expected date determined by the start date/time group and the end date/time group [DDHHMM/DDHHMM]"
#                                         err = err + "\nOr too long period between the start time and the end time of the validity period"
#                                 else :
#                                     err = "Invalid validity period in the second line [DDHHMM/DDHHMM] or an invalid field added"
#                             else :
#                                 err = "Missing space after cancel SIGMET message code or an invalid field added"
#                         else :
#                             err = "Invalid cancel SIGMET message code or an invalid field added"
#                     else :
#                         err = "Missing space after \"CNL SIGMET\" keyword or an invalid field added"
#                 else :
#                     err = "Invalid phenomena of SIGMET message.\n\tExpected phenomena 'OBSC TS' or ' OBSC TSGR' or ' EMBD TS' or ' EMBD TSGR' or ' FRQ TS' or ' FRQ TSGR' or ' SQL TS' or ' SQL TSGR' or ' SEV TURB' or ' SEV ICE' or ' SEV ICE FZRA' or ' SEV MTW' or ' HVY DS' or ' HVY SS' or ' VA' or ' TC' or ' RDOACT CLD'\nOr \"CNL SIGMET\" keyword in cancel SIGMET message.\nor an invalid field added"             
#         else :
#             err = "Missing space after name of the FIR/CTA or an invalid field added"
#     else :
#         err = "Invalid ICAO location indicator/Name of the FIR/CTA in second line or an invalid field added"

#     return err, content, pos
