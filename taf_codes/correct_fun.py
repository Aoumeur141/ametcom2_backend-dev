# from taf_codes.TAF_decoder import TAF_decoder
# from taf_codes.TAF_converter import TAF_converter
# from taf_codes.TAF_errors_detector_V2 import TAF_errors_detector
# import re

# def nbr_crlf_precedent(list_crlf, nbr):

#     nb = 0
#     for i in range(len(list_crlf)):
#         if list_crlf[i] <= nbr:
#             nb += 1 
#     return nb

# def correct_taf_message(message, msg_type, bulletin_date = None):
#     errors = []
#     """with open('input2.txt') as file:
#         bulletin = file.read()
#         content = bulletin.replace(r'\r\r\n', '')
#         content = " ".join(content.split())"""
    
#     content = " ".join(message.split())
   
#     TTAAii_CCCC_BBB_pattern = r"(F(T|C))([A-Z]{2})([0-9]{2}) ([A-Z]{4}) ([0-9]{6})( [A-Z]{3})?"
#     TTAAii_CCCC_BBB = re.search( TTAAii_CCCC_BBB_pattern , content)
    
#     if not TTAAii_CCCC_BBB:
#         errors.append({'TAF_content': content, 'errors': [{'error': ['Entete abregée invalide'], 'position': 0}]})
#     else:
#         tafs = re.finditer("TAF([^=])*=", content)
#         messages = []
#         if tafs :
#             for taf in tafs :
#                 messages.append(taf.group(0))
#         else :
#             bulletin_nil = re.search("(F(T|C))([A-Z]{2})([0-9]{2}) ([A-Z]{4}) ([0-9]{6})( [A-Z]{3})? NIL", content)
#             if not bulletin_nil :
#                 errors.append({'TAF_content': content, 'errors': [{'error': ['Message non reconnu'], 'position': len(TTAAii_CCCC_BBB.group(0)) }]})

#         '''current_position = TTAAii_CCCC_BBB.span(0)[1]
#         tafs = content[current_position:].split('TAF')

#         wrong_tafs = []
#         for taf in tafs:
#             if taf != '':
#                 wrong_tafs.append('TAF' + taf)'''

        
#         error_detector = TAF_errors_detector( msg_type)
#         errors = error_detector.detect_all_errors(messages, bulletin_date)

#         """crlf_positions_array = []
#         crlf_positions = re.finditer(r'\\r\\r\\n', message)
#         if crlf_positions:
#             for pos in crlf_positions:
#                 crlf_positions_array.append(pos.span(0)[1])

#         for error in errors:
#             print(error['TAF_content'])
#             match = SequenceMatcher(None, message, error['TAF_content']).find_longest_match(0,len(message), 0, len(error['TAF_content']))
#             new_position = match.a + error['errors'][0]['position'] + nbr_crlf_precedent(crlf_positions_array, match.a + error['errors'][0]['position']) * (len(r'\\r\\r\\n'))
#             error['errors'][0]['position'] = new_position"""
            
#     return errors

# def correct_api_correction_taf(list_err) :
#     erreurs = []
#     for msg_err in list_err :
#         errors = {}
#         errors["message"] = msg_err["TAF_content"]
#         errors["message_erreurs"] = []
        
#         for err in msg_err["errors"] :
#             for error in err["error"] :
#                 errors["message_erreurs"].append(error)

#         if msg_err["errors"] :
#             errors["position"] = msg_err["errors"][0]["position"]
        
#         erreurs.append(errors)
#     return erreurs

# def  formate_taf_bulletin_update_position(content, entete, arr_msg) :
#     msgs_len = 0
#     entete_match = re.search(".*(" + entete + ")", content,flags=re.DOTALL)

#     if entete_match :
#         msgs_len += len(entete_match.group(0))
        
#     first = True 
    
#     msg_prec = entete_match.group(0)
#     for msg in arr_msg :
#         msg["message"] = msg["message"].replace("+", "\+")

#         if first :
#             first = False
            
#         regex_msg = "|".join(msg["message"].replace("=", "").split())
#         msg_match = re.search("(TAF)(" + regex_msg + "|\n|\r|\s)+=", content)
        
#         if msg_match :
#             msg_act = msg_match.group(0).replace("+", "\+")
#         else :
#             msg_act = msg["message"]

#         spaces_between_messages = re.search(msg_prec + "((\n|\r|\s)+)" + msg_act, content)
#         if spaces_between_messages :
#             msgs_len += len(spaces_between_messages.group(1))
        

#         if msg["message_erreurs"] :
#             if msg["position"] ==-1 :
#                 msg["position"] = msgs_len +1 
#             else :
#                 list_regex = msg["message"][:msg["position"]].split()
#                 list_regex.sort(key=len, reverse = True)
#                 regex_msg_pos = "|".join(list_regex)
#                 if msg["position"] > 0 : 
#                     whitespace_count = re.search("(" + regex_msg_pos + "|\s|\r|\n)+"+msg["message"][:msg["position"]-1].split()[-1],msg_act )
#                 else:
#                     whitespace_count = re.search("(" + regex_msg_pos + "|\s|\r|\n)+",msg_act )
                
#                 if whitespace_count:
#                     msg["position"] = msgs_len + len(whitespace_count.group(0))
#                 else :
#                     msg["position"] = msgs_len +1 
#         else :
#             msg["position"] = -1
        
#         msgs_len += len(msg_act)
#         msg["message"] = msg["message"].replace("\+", "+")
#         msg_prec = msg_act

#     x = []
#     for xxx in arr_msg :
#         if xxx["message_erreurs"] :
#             x.append(xxx)
#     return x
    
# def get_valid_tafs_to_compile(content) :
#     cccc = r"([A-Z]{4}) "
#     issue_time = r"([0-9]{6}Z) "
#     validity = r"([0-9]{4}/[0-9]{4}) " 
        
#     # initial forecast conditions: wind, visibility, 
#     wind_pattern = r"(([0-9]{3}|VRB)P?[0-9]{2}(GP?[0-9]{2})?(KT|MPS))"

#     #visibility_pattern= r"(([0-9]{4} |(P?[0-9]SM ))*)"
#     visibility_pattern = r"([0-9]{4} )"

#     WW = r"((MI|PR|BC|DR|BL|SH|TS|FZ|DZ|RA|SN|SG|IC|PL|GR|GS|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){1,4})" 
#     weather_pattern = r"(((\+|\-|VC)?" + WW + r"( )?){0,3})" #VC: au voisinage
        
#     nebulosity = r"(FEW|SCT|BKN|OVC)"
#     cloud_pattern = r"(((" + nebulosity + r"[0-9]{3}(TCU|CB)?\s?){1,5}|(VV[0-9]{3})|(NSC))( )?)"


#     # temperatures: [TX[M]TXTX/YXYXGXGXZ] [TN[M]TNTN/YNYNGNGNZ]
#     temp_pattern = r"((TXM?[0-9]{2}/[0-9]{2}[0-9]{2}Z) (TNM?[0-9]{2}/[0-9]{2}[0-9]{2}Z)\s?)?" #the last whitespacen exists??????????

#     # change in the weather: [PROBC2C2] TTTTT Y1Y1G1G1/Y2Y2G2G2 ou TTYYGGgg
#     TTTTT = r"(TEMPO |BECMG )"
#     change_pattern = r"(((((PROB(3|4)0 )|(PROB(3|4)0 (TEMPO ))|"+ TTTTT +r")"+ validity +\
#                     r")|(FM"+ issue_time +r"))("+ wind_pattern +r")?( )?(("+ visibility_pattern + r"?("+ \
#                         weather_pattern + "|(NSW)( )?)" + r"?"+ cloud_pattern +r"?)|(CAVOK( )?)))"

#     TAF_pattern = r"(TAF (AMD |COR ){0,1})" +\
#                     cccc +\
#                     issue_time +\
#                     r"((NIL)|("+ validity +\
#                     r"((" + wind_pattern + r" "+\
#                     "(("+ visibility_pattern + weather_pattern + r"?"+ cloud_pattern +\
#                     r")" +r"|(CAVOK( )?)"+")"+ temp_pattern + r"(" + change_pattern + r"*)" + r")|(CNL))"+r")"+r")="
    
    
#     tac_array = []
#     taf_tac_matcher = re.finditer(TAF_pattern, " ".join(content.split()))
#     if taf_tac_matcher:
#         for taf_tac_element in taf_tac_matcher:
#             tac_array.append(taf_tac_element.group(0))
    
#     return tac_array