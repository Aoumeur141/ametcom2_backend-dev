import re
import pandas as pd


class TAF_decoder:

    def __init__(self):
        self.cccc_DA = pd.read_csv('taf_codes/cccc_DA__.csv')
        self.WW_names = pd.read_csv('taf_codes/WW_names.csv')
        #self.unit = r"FT|KT|M|HPA|C|MPS|KMH|SM|INHG"

        # identification and validity: CCCC YYGGggZ Y1Y1G1G1/Y2Y2G2G2  
        self.cccc = r"([A-Z]{4}) "
        self.issue_time = r"([0-9]{6}Z) "
        self.validity = r"([0-9]{4}/[0-9]{4}) " 
            
        # initial forecast conditions: wind, visibility, 
        self.wind_pattern = r"(([0-9]{3}|VRB)P?[0-9]{2}(GP?[0-9]{2})?(KT|MPS))"
 
        #self.visibility_pattern= r"(([0-9]{4} |(P?[0-9]SM ))*)"
        self.visibility_pattern = r"([0-9]{4} )"

        self.WW = r"((MI|PR|BC|DR|BL|SH|TS|FZ|DZ|RA|SN|SG|IC|PL|GR|GS|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS){1,4})" 
        self.weather_pattern = r"(((\+|\-|VC)?" + self.WW + r"( )?){0,3})" #VC: au voisinage
            
        self.nebulosity = r"(FEW|SCT|BKN|OVC)"
        self.cloud_pattern = r"(((" + self.nebulosity + r"[0-9]{3}(TCU|CB)?\s?){1,5}|(VV[0-9]{3})|(NSC))( )?)"

        
        # temperatures: [TX[M]TXTX/YXYXGXGXZ] [TN[M]TNTN/YNYNGNGNZ]
        self.temp_pattern = r"((TXM?[0-9]{2}/[0-9]{2}[0-9]{2}Z) (TNM?[0-9]{2}/[0-9]{2}[0-9]{2}Z)\s?)?" #the last whitespacen exists??????????

        # change in the weather: [PROBC2C2] TTTTT Y1Y1G1G1/Y2Y2G2G2 ou TTYYGGgg
        self.TTTTT = r"(TEMPO |BECMG )"
        self.change_pattern = r"(((((PROB(3|4)0 )|(PROB(3|4)0 (TEMPO ))|"+ self.TTTTT +r")"+ self.validity +\
                        r")|(FM"+ self.issue_time +r"))("+ self.wind_pattern +r")?( )?(("+ self.visibility_pattern + r"?("+ \
                            self.weather_pattern + "|(NSW)( )?)" + r"?"+ self.cloud_pattern +r"?)|(CAVOK( )?)))"

        self.pattern = r"(TAF (AMD |COR ){0,1})" +\
                        self.cccc +\
                        self.issue_time +\
                        r"((NIL)|("+ self.validity +\
                        r"((" + self.wind_pattern + r" "+\
                        "(("+ self.visibility_pattern + self.weather_pattern + r"?"+ self.cloud_pattern +\
                        r")" +r"|(CAVOK( )?)"+")"+ self.temp_pattern + r"(" + self.change_pattern + r"*)" + r")|(CNL))"+r")"+r")="

    def is_valid(self, msg_content):

        ''' checks if the msg is TAF?'''

        content_match = re.match(self.pattern , msg_content)

        if not content_match: 
            pass
            # print(msg_content, "doesnt match to TAF's pattern")
        return content_match    
    
    def decode_wind(self, wind):

        '''decodes wind field'''

        wind_matcher = re.match(r'([0-9]{3}|VRB)([0-9]{2})(G([0-9]{2}))?(KT|MPS)', wind)

        windDirection= wind_matcher.group(1)
        windSpeed = wind_matcher.group(2)
        windSpeedUnit =wind_matcher.group(5)
        gustSpeed = wind_matcher.group(4)


        return {'windDirection': windDirection, 'windSpeed': windSpeed, 'windSpeedUnit': windSpeedUnit, 'gustSpeed':gustSpeed}

    def decode_cloud(self, cloud): 

        '''decodes cloud field'''

        cloud_matcher = re.finditer(r"((" + r"(FEW|SCT|BKN|OVC)" + r"([0-9]{3})(TCU|CB)?)|((VV)([0-9]{3}))|(NSC))( )?", cloud) 
        nsc = False
        infos_cloud = []
        verticalVisibility = None

        if cloud_matcher:   
            for cloud_element in cloud_matcher:
                
                if cloud_element.group(1) == 'NSC':
                    nsc = True
                elif cloud_element.group(7) == 'VV':
                    verticalVisibility = cloud_element.group(8)
                else:
                    infos_cloud.append({"amount":cloud_element.group(3), "base":cloud_element.group(4), "cloudType":cloud_element.group(5)})
        return nsc, infos_cloud, verticalVisibility 

    def decode_TAF_msg(self, message): 

        ''' decodes a valid TAF msg, returns a dict of fields'''
        content_match = re.search(self.pattern, message)
        infos = {}
        infos_positions = {}
        
        infos['reportStatus'] = content_match.group(1)
        infos_positions['reportStatus'] = content_match.span(1)[0]

        infos["cccc"] = content_match.group(3)
        infos_positions['cccc'] = content_match.span(3)[0]

        infos["issue_time"] = content_match.group(4) 
        infos_positions['issue_time'] = content_match.span(4)[0]
        
        nil_var = content_match.group(6)        
        infos_positions['nil'] = content_match.span(6)[0]
        if nil_var == "NIL":
            infos["nil"] = True

        else:
            infos["nil"] = False

            validity_var = content_match.group(8)  # NIL or Y1Y1G1G1/Y2Y2G2G2
            infos["beginValidity"] = validity_var[0:4]
            infos_positions['beginValidity'] = content_match.span(8)[0]

            infos["endValidity"]= validity_var[5:9]
            infos_positions['endValidity'] = content_match.span(8)[0]

            cnl_var = content_match.group(9)
            infos_positions['cnl'] = content_match.span(9)[0]
            if cnl_var == "CNL":
                infos["cnl"] = True
                infos['reportStatus'] = 'TAF AMD '

            else:
                infos["cnl"] = False
                
                wind_var = content_match.group(11) #CNL or dddffGfmfm if (validity != Y1Y1G1G1/Y2Y2G2G2 )
                if wind_var:
                    infos['wind'] = self.decode_wind(wind_var)
                    infos_positions['wind'] = content_match.span(11)[0]

                cavok_var = content_match.group(15)
                infos_positions['cavok'] = content_match.span(15)[0]
                if cavok_var == r"CAVOK" or cavok_var == r"CAVOK ":
                    infos["cavok"] = 'true'
                    # end if CAVOK or change if CAVOK( )
                else:
                    infos["cavok"] = 'false'
                    infos["visibility"] = content_match.group(17) #there is a whitespace at the end of the string
                    infos_positions['visibility'] = content_match.span(17)[0]
                    weather_var = content_match.group(18)
                    if weather_var:
                        infos["weather"] = weather_var.split()
                        infos_positions['weather'] = content_match.span(18)[0]
                    cloud_var =content_match.group(24)

                    infos_positions['nsc'] = content_match.span(24)[0]
                    infos_positions['cloud'] = content_match.span(24)[0]
                    infos_positions['verticalVisibility'] = content_match.span(24)[0]

                    if cloud_var:
                        infos["nsc"], infos["cloud"], infos['verticalVisibility'] = self.decode_cloud(cloud_var)
                    
                temp = content_match.group(35)
                infos_positions['tempMAX'] = content_match.span(35)[0]
                if temp:
                    if temp[2] == 'M':
                        infos["tempMAX"] = {'mince': '-', 'value': temp[3:5], 'time':temp[6:11]}
                    else:
                        infos["tempMAX"] = {'mince': '', 'value': temp[2:4], 'time':temp[5:10]}

                temp = content_match.group(36)
                infos_positions['tempMIN'] = content_match.span(36)[0]
                if temp:
                    if temp[2] == 'M':
                        infos["tempMIN"] = {'mince': '-', 'value': temp[3:5], 'time':temp[6:11]}
                    else:
                        infos["tempMIN"] = {'mince': '', 'value':temp[2:4], 'time':temp[5:10]}

                change_var = content_match.group(37)                
                change_p = r"(((((PROB(3|4)0 )|(PROB(3|4)0 (TEMPO ))|"+ self.TTTTT +r")"+ self.validity +\
                            r")|(FM"+ self.issue_time +r"))("+ self.wind_pattern +r")?( )?((CAVOK( )?)|(([0-9]{4} )?("+ \
                                self.weather_pattern + "|(NSW)( )?)" + r"?" + self.cloud_pattern +r"?" +r"))?)( |$)"
                
                if change_var:
                    change_matcher = re.finditer(change_p, change_var)
                    
                    if change_matcher:
                        
                        infos["change"] = []
                        infos_positions['change'] = []
                        
                        for change_element in change_matcher:

                            dict = {}
                            dict_positions = {}
                            if change_element.group(4): #PROB | TEMPO | BECMG
                                dict['changeIndicator'] = change_element.group(4)[:-1]
                                dict['beginValidity'] = change_element.group(11)[0:4]
                                dict['endValidity'] =  change_element.group(11)[5:9]

                                dict_positions['changeIndicator'] = change_element.span(4)[0]
                                dict_positions['beginValidity'] = change_element.span(4)[0]
                                dict_positions['endValidity'] = change_element.span(4)[0]

                            else: #FM group

                                dict['changeIndicator'] = change_element.group(12)[:2]
                                dict['beginValidity'] = change_element.group(13)[:-3]
                                dict['endValidity'] =  infos["endValidity"]

                                dict_positions['changeIndicator'] = change_element.span(12)[0]
                                dict_positions['beginValidity'] = change_element.span(13)[0]
                                dict_positions['endValidity'] = infos_positions["endValidity"]
                        
                            if change_element.group(14):
                                dict['wind'] = self.decode_wind(change_element.group(14))
                                dict_positions['wind'] = change_element.span(14)[0]
                            
                            if  change_element.group(21) != None:
                                dict['cavok'] = 'true'
                                dict_positions['cavok'] = change_element.span(21)[0]
                            else:
                                dict['cavok'] = 'false'
                                dict_positions['cavok'] = change_element.span(21)[0]
                                dict["visibility"] = change_element.group(24)
                                dict_positions['visibility'] = change_element.span(24)[0]

                                weather_var = change_element.group(25)
                                dict_positions['weather'] = change_element.span(25)[0]
                                if weather_var:
                                    if weather_var == 'NSW':
                                        dict["weather"] = 'NSW'
                                    else:
                                        dict["weather"] = weather_var.split()

                                if change_element.group(34):
                                    dict["nsc"], dict["cloud"], dict['verticalVisibility'] = self.decode_cloud(change_element.group(35))
                                    dict_positions['nsc'] = change_element.span(34)[0]
                                    dict_positions['cloud'] = change_element.span(34)[0]
                                    dict_positions['verticalVisibility'] = change_element.span(34)[0]
                            infos['change'].append(dict)
                            infos_positions['change'].append(dict_positions)

        return {'TAF_content': content_match.group(0), 'fields': infos, 'fields_positions': infos_positions}

   